"""Catálogo, captura y publicación del Perfil Toxicológico de Serología."""
import unittest

from app.catalog.definitions import SEROLOGIA
from app.models.report import Informe
from app.reports.pdf import renderizar_html_informe
from tests.base import IntegrationTestCase
from tests.test_pdf_report import documento_aprobado


CODIGOS = ["TOX_AMP", "TOX_BZD", "TOX_COC", "TOX_M_AMP", "TOX_THC"]
NOMBRES = [
    "ANFETAMINAS (AMP)",
    "BENZODIACEPINAS (BZD)",
    "COCAINA (COC)",
    "METANFETAMINA (M-AMP)",
    "MARIHUANA (THC)",
]


class SerologiaToxicologicaDefinicionTests(unittest.TestCase):
    def test_definicion_y_tabla_oficial_conservan_orden_y_metadatos(self):
        self.assertEqual(SEROLOGIA.codigo, "SEROLOGIA")
        self.assertEqual([p.codigo for p in SEROLOGIA.parametros], CODIGOS)
        self.assertEqual([p.nombre for p in SEROLOGIA.parametros], NOMBRES)
        for parametro in SEROLOGIA.parametros:
            self.assertEqual(parametro.grupo, "PERFIL_TOXICOLOGICO")
            self.assertEqual(parametro.opciones, ["Negativo", "Positivo"])
            self.assertEqual(parametro.metodo, "Inmunocromatografico")
            self.assertEqual(parametro.muestra, "Orina")

        documento = documento_aprobado(False)
        documento["estudios"] = [{
            "codigo": "SEROLOGIA",
            "nombre": "Serología",
            "secciones": [{
                "grupo": "PERFIL_TOXICOLOGICO",
                "formato": "PERFIL_TOXICOLOGICO",
                "columnas": {"unidad": False, "referencia": False, "bandera": False,
                             "metodo": True, "muestra": True},
                "parametros": [{
                    "codigo": "TOX_AMP", "nombre": "ANFETAMINAS (AMP)",
                    "tipo_campo": "SELECCION", "valor": "Positivo",
                    "metodo": "Inmunocromatografico", "muestra": "Orina",
                }],
            }],
        }]
        html = renderizar_html_informe(documento)
        encabezados = [html.index(f">{texto}<") for texto in ("Parámetro", "Método", "Muestra", "Resultado")]
        self.assertEqual(encabezados, sorted(encabezados))
        self.assertIn("ANFETAMINAS (AMP)", html)
        self.assertIn("Inmunocromatografico", html)
        self.assertIn("Orina", html)
        self.assertIn("Positivo", html)


class SerologiaToxicologicaApiTests(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        bio = self.crear_usuario_test(usuario="bio_serologia_toxicologica", rol="BIOQUIMICO")
        token = self.client.post(
            "/api/auth/login",
            json={"usuario": bio.usuario, "password": "ClaveSegura123!"},
        ).json()["access_token"]
        self.headers = {"Authorization": f"Bearer {token}", "X-LIS-Client": "web"}
        paciente = self.crear_paciente_test(ci="FICTICIO-TOX-01", creado_por=bio.id_usuario)
        creada = self.client.post("/api/ordenes", headers=self.headers, json={
            "id_paciente": paciente.id_paciente,
            "edad_anios": 30,
            "estudios": [{"codigo": "SEROLOGIA"}],
        })
        self.assertEqual(creada.status_code, 201, creada.text)
        self.orden = creada.json()["orden"]["id"]

    def test_captura_parcial_publica_solo_resultados_utilizados(self):
        captura = self.client.get(f"/api/ordenes/{self.orden}/captura", headers=self.headers)
        self.assertEqual(captura.status_code, 200, captura.text)
        estudio = captura.json()["estudios"][0]
        self.assertEqual(estudio["codigo"], "SEROLOGIA")
        self.assertEqual(len(estudio["secciones"]), 1)
        seccion = estudio["secciones"][0]
        self.assertEqual(seccion["grupo"], "PERFIL_TOXICOLOGICO")
        self.assertEqual(seccion["formato"], "PERFIL_TOXICOLOGICO")
        self.assertEqual([p["codigo"] for p in seccion["parametros"]], CODIGOS)
        self.assertEqual(seccion["columnas"], {
            "unidad": False, "referencia": False, "bandera": False,
            "muestra": True, "metodo": True,
        })

        guardada = self.client.put(
            f"/api/ordenes/{self.orden}/resultados",
            headers=self.headers,
            json={"valores": {"TOX_AMP": "Positivo", "TOX_THC": "Negativo"}},
        )
        self.assertEqual(guardada.status_code, 200, guardada.text)
        self.assertTrue(guardada.json()["publicacion"]["publicable"])
        publicada = self.client.post(f"/api/ordenes/{self.orden}/publicar", headers=self.headers)
        self.assertEqual(publicada.status_code, 201, publicada.text)

        self.db.expire_all()
        informe = self.db.query(Informe).filter_by(folio=publicada.json()["folio"]).one()
        parametros = [
            parametro
            for estudio_snapshot in informe.snapshot_json["estudios"]
            for seccion_snapshot in estudio_snapshot["secciones"]
            for parametro in seccion_snapshot["parametros"]
        ]
        self.assertEqual([p["codigo"] for p in parametros], ["TOX_AMP", "TOX_THC"])
        self.assertEqual([p["valor_informe"] for p in parametros], ["Positivo", "Negativo"])
        pdf = self.client.get(f"/api/informes/{informe.folio}/pdf", headers=self.headers)
        self.assertEqual(pdf.status_code, 200, pdf.text[:200] if not pdf.content.startswith(b"%PDF-") else "")
        self.assertTrue(pdf.content.startswith(b"%PDF-"))
