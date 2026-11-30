"""Presentación de EGO y migración segura del antiguo campo OTROS."""
import importlib.util
from pathlib import Path
import unittest

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import text

from app.catalog.definitions import EGO
from app.core.errors import ValidacionError
from app.models.catalog import Parametro
from app.models.order import OrdenEstudio
from app.models.result import ResultadoBorrador
from app.services.evaluacion_service import normalizar_y_validar_valor_entrada
from tests.base import IntegrationTestCase


class PresentacionEgoCatalogoTests(unittest.TestCase):
    def test_otros_se_declara_como_observacion(self) -> None:
        self.assertEqual(EGO.captura["parametros_observacion"], ["OTROS"])
        self.assertEqual(EGO.captura["observacion_prefijo"], "OTRO:")

    def test_quimica_ego_admite_texto_editado_sin_abrir_otras_selecciones(self) -> None:
        proteinas = Parametro(
            codigo="PROTEINAS",
            grupo="QUIMICO",
            tipo_campo="SELECCION",
            opciones=["Negativo", "+ 30 mg/dL"],
        )
        self.assertEqual(
            normalizar_y_validar_valor_entrada(proteinas, "35 mg/dL (+)"),
            (None, "35 mg/dL (+)"),
        )
        with self.assertRaises(ValidacionError):
            normalizar_y_validar_valor_entrada(proteinas, "x" * 501)

        otra_seleccion = Parametro(
            codigo="VIH",
            grupo="VIH",
            tipo_campo="SELECCION",
            opciones=["Negativo", "Positivo"],
        )
        with self.assertRaises(ValidacionError):
            normalizar_y_validar_valor_entrada(otra_seleccion, "Positivo modificado")


class PresentacionEgoApiTests(IntegrationTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.bio = self.crear_usuario_test(usuario="ego_presentacion", rol="BIOQUIMICO")
        login = self.client.post(
            "/api/auth/login",
            json={"usuario": self.bio.usuario, "password": "ClaveSegura123!"},
        )
        self.headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        self.paciente = self.crear_paciente_test(
            ci="FICTICIO-EGO-PRESENTACION",
            creado_por=self.bio.id_usuario,
        )

    def crear_orden(self) -> int:
        respuesta = self.client.post("/api/ordenes", headers=self.headers, json={
            "id_paciente": self.paciente.id_paciente,
            "edad_anios": 30,
            "estudios": [{"codigo": "EGO"}],
        })
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()["orden"]["id"]

    def test_api_define_columnas_oculta_otros_y_conserva_valores_canonicos(self) -> None:
        orden = self.crear_orden()
        captura = self.client.get(f"/api/ordenes/{orden}/captura", headers=self.headers)
        self.assertEqual(captura.status_code, 200, captura.text)
        estudio = captura.json()["estudios"][0]
        secciones = {seccion["grupo"]: seccion for seccion in estudio["secciones"]}
        self.assertEqual(secciones["FISICO"]["columnas"], {
            "unidad": False, "referencia": False, "bandera": False,
        })
        self.assertEqual(secciones["QUIMICO"]["columnas"], {
            "unidad": False, "referencia": False, "bandera": False,
        })
        self.assertEqual(secciones["MICROSCOPICO"]["columnas"], {
            "unidad": True, "referencia": False, "bandera": False,
        })
        codigos = {
            parametro["codigo"]
            for seccion in estudio["secciones"]
            for parametro in seccion["parametros"]
        }
        self.assertNotIn("OTROS", codigos)

        guardada = self.client.put(f"/api/ordenes/{orden}/resultados", headers=self.headers, json={
            "valores": {
                "COLOR": "Amarillo",
                "DENSIDAD": "1015",
                "PROTEINAS": "+ 30 mg/dL",
                "HEMATIES": "2-4",
            },
        })
        self.assertEqual(guardada.status_code, 200, guardada.text)
        valores = {
            parametro["codigo"]: parametro["valor"]
            for seccion in guardada.json()["estudios"][0]["secciones"]
            for parametro in seccion["parametros"]
        }
        self.assertEqual(valores["COLOR"], "Amarillo")
        self.assertEqual(valores["DENSIDAD"], "1015")
        self.assertEqual(valores["PROTEINAS"], "+ 30 mg/dL")
        self.assertEqual(valores["HEMATIES"], "2-4")

        rechazada = self.client.put(
            f"/api/ordenes/{orden}/resultados",
            headers=self.headers,
            json={"valores": {"OTROS": "No debe aceptarse"}},
        )
        self.assertEqual(rechazada.status_code, 400, rechazada.text)

    def test_quimica_editable_y_unidad_microscopica_se_guardan_en_el_borrador(self) -> None:
        orden = self.crear_orden()
        guardada = self.client.put(
            f"/api/ordenes/{orden}/resultados",
            headers=self.headers,
            json={
                "valores": {
                    "PROTEINAS": "35 mg/dL (+)",
                    "HEMATIES": "2-4",
                },
                "unidades_override": {"HEMATIES": "por campo"},
            },
        )
        self.assertEqual(guardada.status_code, 200, guardada.text)
        captura = self.client.get(f"/api/ordenes/{orden}/captura", headers=self.headers)
        self.assertEqual(captura.status_code, 200, captura.text)
        parametros = {
            parametro["codigo"]: parametro
            for seccion in captura.json()["estudios"][0]["secciones"]
            for parametro in seccion["parametros"]
        }
        self.assertEqual(parametros["PROTEINAS"]["valor"], "35 mg/dL (+)")
        self.assertEqual(parametros["HEMATIES"]["unidad"], "por campo")
        self.assertTrue(parametros["HEMATIES"]["unidad_editable"])
        self.assertTrue(parametros["HEMATIES"]["unidad_modificada"])

        fila = (
            self.db.query(ResultadoBorrador)
            .join(OrdenEstudio, ResultadoBorrador.id_orden_estudio == OrdenEstudio.id_orden_estudio)
            .join(Parametro, ResultadoBorrador.id_parametro == Parametro.id_parametro)
            .filter(OrdenEstudio.id_orden == orden, Parametro.codigo == "HEMATIES")
            .one()
        )
        self.assertEqual(fila.unidad_override, "por campo")

    def test_migracion_traslada_borrador_y_preserva_informe_publicado(self) -> None:
        ruta = Path(__file__).parents[1] / "alembic/versions/0025_presentacion_ego.py"
        spec = importlib.util.spec_from_file_location("migracion_presentacion_ego", ruta)
        migracion = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migracion)

        def aplicar() -> None:
            with Operations.context(MigrationContext.configure(self.db.connection())):
                migracion.upgrade()
            self.db.commit()

        try:
            self.db.execute(text("""
                UPDATE laboratorio.estudio_versiones AS ev
                SET configuracion_json = jsonb_set(
                    configuracion_json, '{captura}',
                    (COALESCE(configuracion_json->'captura', '{}'::jsonb)
                     - 'parametros_observacion' - 'observacion_prefijo')
                )
                FROM laboratorio.estudios AS e
                WHERE ev.id_estudio = e.id_estudio AND e.codigo = 'EGO'
            """))
            self.db.commit()
            self.db.expire_all()

            oficial = self.crear_orden()
            resultado_oficial = self.client.put(
                f"/api/ordenes/{oficial}/resultados",
                headers=self.headers,
                json={"valores": {"OTROS": "Hallazgo oficial ficticio"}},
            )
            self.assertEqual(resultado_oficial.status_code, 200, resultado_oficial.text)
            publicada = self.client.post(f"/api/ordenes/{oficial}/publicar", headers=self.headers)
            self.assertEqual(publicada.status_code, 201, publicada.text)
            folio = publicada.json()["folio"]
            informe_antes = self.client.get(f"/api/informes/{folio}", headers=self.headers).json()

            borrador = self.crear_orden()
            resultado_borrador = self.client.put(
                f"/api/ordenes/{borrador}/resultados",
                headers=self.headers,
                json={
                    "valores": {"OTROS": "Levaduras escasas ficticias"},
                    "observaciones_estudios": {"EGO": "Nota previa ficticia"},
                },
            )
            self.assertEqual(resultado_borrador.status_code, 200, resultado_borrador.text)

            aplicar()
            aplicar()
            self.db.expire_all()

            captura = self.client.get(f"/api/ordenes/{borrador}/captura", headers=self.headers)
            self.assertEqual(captura.status_code, 200, captura.text)
            ego = captura.json()["estudios"][0]
            self.assertEqual(ego["observaciones"], "Nota previa ficticia\nOTRO: Levaduras escasas ficticias")
            self.assertNotIn(
                "OTROS",
                {p["codigo"] for seccion in ego["secciones"] for p in seccion["parametros"]},
            )

            filas_otros = (
                self.db.query(ResultadoBorrador)
                .join(OrdenEstudio, ResultadoBorrador.id_orden_estudio == OrdenEstudio.id_orden_estudio)
                .join(Parametro, ResultadoBorrador.id_parametro == Parametro.id_parametro)
                .filter(Parametro.codigo == "OTROS")
            )
            self.assertEqual(filas_otros.filter(OrdenEstudio.id_orden == borrador).count(), 0)
            self.assertEqual(filas_otros.filter(OrdenEstudio.id_orden == oficial).count(), 1)

            informe_despues = self.client.get(f"/api/informes/{folio}", headers=self.headers).json()
            self.assertEqual(informe_despues["snapshot_json"], informe_antes["snapshot_json"])
            self.assertEqual(informe_despues["snapshot_sha256"], informe_antes["snapshot_sha256"])
        finally:
            self.db.rollback()
            aplicar()
