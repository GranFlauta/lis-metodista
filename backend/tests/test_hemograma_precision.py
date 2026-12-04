"""Precisión de Hemoglobina estimada y conservación de historia clínica."""
from decimal import Decimal
import importlib.util
from pathlib import Path
import unittest

from alembic.migration import MigrationContext
from alembic.operations import Operations
import pypdfium2 as pdfium
from sqlalchemy import text

from app.calculation.engine import calcular
from app.catalog.definitions import HEMOGRAMA
from app.models.catalog import Parametro
from app.models.order import OrdenEstudio
from app.models.result import ResultadoBorrador
from tests.base import IntegrationTestCase


DEFINICION = next(p for p in HEMOGRAMA.parametros if p.codigo == "HEMOGLOBINA")


class PrecisionHemoglobinaTests(unittest.TestCase):
    def test_catalogo_y_motor_conservan_12_48(self) -> None:
        self.assertEqual(DEFINICION.formula, "0.32 * hematocrito")
        self.assertEqual(DEFINICION.decimales, 2)
        calculada = calcular(DEFINICION.formula, {"hematocrito": Decimal("39")}, DEFINICION.decimales)
        self.assertTrue(calculada.calculable)
        self.assertEqual(calculada.valor, Decimal("12.48"))


class PrecisionHemoglobinaApiTests(IntegrationTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.bio = self.crear_usuario_test(usuario="hemograma_precision", rol="BIOQUIMICO")
        login = self.client.post(
            "/api/auth/login",
            json={"usuario": self.bio.usuario, "password": "ClaveSegura123!"},
        )
        self.headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        self.paciente = self.crear_paciente_test(
            ci="FICTICIO-HEMOGRAMA-PRECISION",
            creado_por=self.bio.id_usuario,
        )

    def crear_orden(self) -> int:
        respuesta = self.client.post("/api/ordenes", headers=self.headers, json={
            "id_paciente": self.paciente.id_paciente,
            "edad_anios": 30,
            "estudios": [{"codigo": "HEMOGRAMA"}],
        })
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()["orden"]["id"]

    def guardar_caso(self, orden: int):
        respuesta = self.client.put(
            f"/api/ordenes/{orden}/resultados",
            headers=self.headers,
            json={"valores": {"GLOBULOS_BLANCOS": "5000", "HEMATOCRITO": "39"}},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        return respuesta

    @staticmethod
    def parametros(respuesta) -> dict:
        return {
            parametro["codigo"]: parametro
            for estudio in respuesta.json()["estudios"]
            for seccion in estudio["secciones"]
            for parametro in seccion["parametros"]
        }

    def fila_hemoglobina(self, orden: int) -> ResultadoBorrador:
        return (
            self.db.query(ResultadoBorrador)
            .join(OrdenEstudio, ResultadoBorrador.id_orden_estudio == OrdenEstudio.id_orden_estudio)
            .join(Parametro, ResultadoBorrador.id_parametro == Parametro.id_parametro)
            .filter(OrdenEstudio.id_orden == orden, Parametro.codigo == "HEMOGLOBINA")
            .one()
        )

    def test_api_y_persistencia_conservan_12_48(self) -> None:
        orden = self.crear_orden()
        guardada = self.guardar_caso(orden)
        hemoglobina = self.parametros(guardada)["HEMOGLOBINA"]
        self.assertEqual(hemoglobina["valor"], "12.48")
        self.assertEqual(hemoglobina["decimales"], 2)
        self.db.expire_all()
        self.assertEqual(self.fila_hemoglobina(orden).valor_numerico, Decimal("12.48"))

        publicada = self.client.post(f"/api/ordenes/{orden}/publicar", headers=self.headers)
        self.assertEqual(publicada.status_code, 201, publicada.text)
        folio = publicada.json()["folio"]
        informe = self.client.get(f"/api/informes/{folio}", headers=self.headers)
        self.assertEqual(informe.status_code, 200, informe.text)
        parametros_snapshot = {
            parametro["codigo"]: parametro
            for estudio in informe.json()["snapshot_json"]["estudios"]
            for seccion in estudio["secciones"]
            for parametro in seccion["parametros"]
        }
        self.assertEqual(parametros_snapshot["HEMOGLOBINA"]["valor"], "12.48")

        pdf = self.client.get(f"/api/informes/{folio}/pdf", headers=self.headers)
        self.assertEqual(pdf.status_code, 200, pdf.text if pdf.status_code != 200 else "")
        with pdfium.PdfDocument(pdf.content) as documento:
            contenido = ""
            for pagina in documento:
                texto = pagina.get_textpage()
                contenido += texto.get_text_range()
                texto.close()
                pagina.close()
        self.assertIn("12,48", contenido)

    def test_migracion_preserva_filas_y_snapshot_y_recalcula_el_borrador_al_usarlo(self) -> None:
        ruta = Path(__file__).parents[1] / "alembic/versions/0024_precision_hemoglobina.py"
        spec = importlib.util.spec_from_file_location("migracion_precision_hemoglobina", ruta)
        migracion = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migracion)

        def aplicar() -> None:
            with Operations.context(MigrationContext.configure(self.db.connection())):
                migracion.upgrade()
            self.db.commit()

        try:
            self.db.execute(text("""
                UPDATE laboratorio.parametros AS p
                SET decimales = 1
                FROM laboratorio.estudio_versiones AS ev
                JOIN laboratorio.estudios AS e USING (id_estudio)
                WHERE p.id_estudio_version = ev.id_estudio_version
                  AND e.codigo = 'HEMOGRAMA' AND p.codigo = 'HEMOGLOBINA'
            """))
            self.db.commit()

            oficial = self.crear_orden()
            respuesta_oficial = self.guardar_caso(oficial)
            self.assertEqual(self.parametros(respuesta_oficial)["HEMOGLOBINA"]["valor"], "12.5")
            publicada = self.client.post(f"/api/ordenes/{oficial}/publicar", headers=self.headers)
            self.assertEqual(publicada.status_code, 201, publicada.text)
            folio = publicada.json()["folio"]
            informe_antes = self.client.get(f"/api/informes/{folio}", headers=self.headers).json()

            borrador = self.crear_orden()
            respuesta_borrador = self.guardar_caso(borrador)
            self.assertEqual(self.parametros(respuesta_borrador)["HEMOGLOBINA"]["valor"], "12.5")
            self.db.expire_all()
            fila_antes = self.fila_hemoglobina(borrador)
            identidad_y_valor = (fila_antes.id_resultado, fila_antes.valor_numerico)

            aplicar()
            aplicar()
            self.db.expire_all()
            fila_sin_reescritura = self.fila_hemoglobina(borrador)
            self.assertEqual(
                (fila_sin_reescritura.id_resultado, fila_sin_reescritura.valor_numerico),
                identidad_y_valor,
            )

            captura = self.client.get(f"/api/ordenes/{borrador}/captura", headers=self.headers)
            self.assertEqual(captura.status_code, 200, captura.text)
            self.assertEqual(self.parametros(captura)["HEMOGLOBINA"]["valor"], "12.48")
            self.assertEqual(self.parametros(captura)["HEMOGLOBINA"]["decimales"], 2)

            recalculada = self.client.put(
                f"/api/ordenes/{borrador}/resultados",
                headers=self.headers,
                json={"valores": {}},
            )
            self.assertEqual(recalculada.status_code, 200, recalculada.text)
            self.db.expire_all()
            self.assertEqual(self.fila_hemoglobina(borrador).valor_numerico, Decimal("12.48"))

            informe_despues = self.client.get(f"/api/informes/{folio}", headers=self.headers).json()
            self.assertEqual(informe_despues["snapshot_json"], informe_antes["snapshot_json"])
            self.assertEqual(informe_despues["snapshot_sha256"], informe_antes["snapshot_sha256"])
        finally:
            self.db.rollback()
            aplicar()
