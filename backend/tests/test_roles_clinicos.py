"""Matriz de los cuatro roles y canal de consulta de informes vigentes."""
from __future__ import annotations

from unittest.mock import patch

from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.models.order import Orden
from app.models.report import Folio, Informe
from app.models.result import ResultadoBorrador
from app.models.session import LogSeguridad
from app.models.user import Rol
from app.reports.pdf import renderizar_html_informe
from tests.base import IntegrationTestCase, get_test_engine


class TestRolesClinicos(IntegrationTestCase):
    PASSWORD = "ClaveRoles123!"

    def setUp(self) -> None:
        super().setUp()
        self.admin = self.crear_usuario_test("admin_roles", self.PASSWORD, "ADMIN", "CI-R-01")
        self.bio = self.crear_usuario_test("bio_roles", self.PASSWORD, "BIOQUIMICO", "CI-R-02")
        self.jefe = self.crear_usuario_test("jefe_roles", self.PASSWORD, "JEFE_BIOQUIMICO", "CI-R-03")
        self.visitante = self.crear_usuario_test("visor_roles", self.PASSWORD, "VISITANTE", "CI-R-04")
        self.headers = {name: self._login(name) for name in
                        ("admin_roles", "bio_roles", "jefe_roles", "visor_roles")}
        self.paciente = self.crear_paciente_test(
            ci="CI-PAC-FICTICIO", nombres="Paciente", apellido_paterno="Ficticio",
            creado_por=self.bio.id_usuario,
        )

    def _login(self, username: str) -> dict[str, str]:
        response = self.client.post("/api/auth/login", json={"usuario": username, "password": self.PASSWORD})
        self.assertEqual(response.status_code, 200, response.text)
        return {"Authorization": f"Bearer {response.json()['access_token']}", "X-LIS-Client": "web"}

    def _crear_orden(self, headers: dict[str, str], estudio: str = "HEPATOGRAMA") -> int:
        response = self.client.post("/api/ordenes", headers=headers, json={
            "id_paciente": self.paciente.id_paciente,
            "estudios": [{"codigo": estudio}],
            "edad_anios": 40,
            "edad_meses": 0,
        })
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["orden"]["id"]

    def _crear_informe(self, folio: str, estado: str = "VIGENTE") -> None:
        id_orden = self._crear_orden(self.headers["bio_roles"])
        self.db.expire_all()
        orden = self.db.get(Orden, id_orden)
        assert orden is not None
        orden.estado_trabajo = "PUBLICADA"
        self.db.add(Folio(folio=folio, anio=2026, correlativo=int(folio.rsplit("-", 1)[1])))
        self.db.flush()
        snapshot = {
            "version_schema": 1,
            "paciente": {"nombres": "Paciente", "apellido_paterno": "Ficticio", "ci": "CI-PAC-FICTICIO", "sexo": "M"},
            "orden": {"id_orden": orden.id_orden, "creado_en": "2026-11-26T10:00:00-04:00"},
            "firmante": {"nombre_completo": "Test Usuario"},
            "estudios": [{"codigo": "HEPATOGRAMA", "nombre": "Hepatograma", "secciones": []}],
        }
        self.db.add(Informe(
            folio=folio, numero_version=1, id_orden=orden.id_orden, estado=estado,
            id_usuario_firmante=self.bio.id_usuario, id_usuario_publicador=self.bio.id_usuario,
            es_urgencia=False, snapshot_json=snapshot, snapshot_sha256="0" * 64,
        ))
        self.db.commit()

    def test_migracion_deja_exactamente_cuatro_roles(self) -> None:
        roles = {row[0] for row in self.db.query(Rol.nombre).all()}
        self.assertEqual(roles, {"ADMIN", "BIOQUIMICO", "JEFE_BIOQUIMICO", "VISITANTE"})
        response = self.client.post("/api/usuarios", headers=self.headers["admin_roles"], json={
            "usuario": "visor_nuevo", "ci": "CI-R-05", "nombres": "Visor", "apellido_paterno": "Prueba",
            "rol": "VISITANTE",
        })
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["rol"], "VISITANTE")
        self.assertTrue(response.json()["password_temporal"])
    def test_jefatura_trabaja_en_lo_propio_y_solo_supervisa_lo_ajeno(self) -> None:
        orden_bio = self._crear_orden(self.headers["bio_roles"])
        lectura = self.client.get(f"/api/ordenes/{orden_bio}/captura", headers=self.headers["jefe_roles"])
        self.assertEqual(lectura.status_code, 200, lectura.text)
        self.assertTrue(lectura.json()["orden"]["solo_lectura"])
        escritura = self.client.put(f"/api/ordenes/{orden_bio}/resultados", headers=self.headers["jefe_roles"],
                                    json={"valores": {"GOT_AST": "20"}})
        self.assertIn(escritura.status_code, (403, 404), escritura.text)

        orden_jefe = self._crear_orden(self.headers["jefe_roles"], "QUIMICA_SANGUINEA")
        propia = self.client.get(f"/api/ordenes/{orden_jefe}/captura", headers=self.headers["jefe_roles"])
        self.assertEqual(propia.status_code, 200, propia.text)
        self.assertFalse(propia.json()["orden"]["solo_lectura"])
        self.assertEqual(self.client.get("/api/trazabilidad", headers=self.headers["jefe_roles"]).status_code, 200)
        self.assertEqual(self.client.get("/api/admin/configuracion/sesion", headers=self.headers["jefe_roles"]).status_code, 403)
        self.assertEqual(self.client.get("/api/usuarios", headers=self.headers["jefe_roles"]).status_code, 200)

    def test_encargado_restringe_escritura_sin_cerrar_lectura_del_bioquimico(self) -> None:
        orden = self._crear_orden(self.headers["bio_roles"])
        restringir = self.client.put(
            f"/api/usuarios/{self.bio.id_usuario}/acceso-escritura",
            headers=self.headers["jefe_roles"],
            json={"habilitada": False, "motivo": "Supervisión operativa ficticia"},
        )
        self.assertEqual(restringir.status_code, 200, restringir.text)
        self.assertFalse(restringir.json()["escritura_habilitada"])
        self.assertEqual(self.client.get(f"/api/ordenes/{orden}/captura", headers=self.headers["bio_roles"]).status_code, 200)
        bloqueado = self.client.put(
            f"/api/ordenes/{orden}/resultados",
            headers=self.headers["bio_roles"],
            json={"valores": {"GOT_AST": "20"}},
        )
        self.assertEqual(bloqueado.status_code, 403, bloqueado.text)
        self.assertEqual(self.client.post("/api/auth/heartbeat", headers=self.headers["bio_roles"]).status_code, 200)

        calculo = self.client.post(
            f"/api/ordenes/{orden}/calcular",
            headers=self.headers["bio_roles"],
            json={"valores": {"GOT_AST": "20"}},
        )
        self.assertEqual(calculo.status_code, 200, calculo.text)
        previa = self.client.post(
            f"/api/ordenes/{orden}/vista-previa",
            headers=self.headers["bio_roles"],
            json={"valores": {}},
        )
        self.assertEqual(previa.status_code, 200, previa.text[:200])

        self.db.refresh(self.bio)
        filas_antes = self.db.query(ResultadoBorrador).count()
        bloqueado = self.client.put(
            f"/api/ordenes/{orden}/resultados",
            headers=self.headers["bio_roles"],
            json={"valores": {"GOT_AST": "20"}},
        )
        self.assertEqual(bloqueado.status_code, 403, bloqueado.text)
        self.db.expire_all()
        self.assertEqual(self.db.query(ResultadoBorrador).count(), filas_antes)

        habilitar = self.client.put(
            f"/api/usuarios/{self.bio.id_usuario}/acceso-escritura",
            headers=self.headers["jefe_roles"],
            json={"habilitada": True, "motivo": "Fin de supervisión ficticia"},
        )
        self.assertEqual(habilitar.status_code, 200, habilitar.text)
        self.assertTrue(habilitar.json()["escritura_habilitada"])
        self.assertEqual(
            self.client.put(
                f"/api/ordenes/{orden}/resultados",
                headers=self.headers["bio_roles"],
                json={"valores": {"GOT_AST": "20"}},
            ).status_code,
            200,
        )

    def test_health_aliases_require_database_and_current_schema(self) -> None:
        for ruta in ("/health", "/api/health"):
            with self.subTest(ruta=ruta):
                response = self.client.get(ruta)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json(), {"status": "ok"})

    def test_origen_externo_se_rechaza_en_metodos_mutantes(self) -> None:
        response = self.client.post(
            "/api/auth/login",
            headers={"Origin": "https://externo.invalid"},
            json={"usuario": "desconocido", "password": "no-es-una-clave"},
        )
        self.assertEqual(response.status_code, 403, response.text)
        self.assertEqual(response.json()["codigo"], "PROHIBIDO")

    def test_admin_no_puede_mutar_cuentas_admin_desde_gestion_ordinaria(self) -> None:
        crear_admin = self.client.post("/api/usuarios", headers=self.headers["admin_roles"], json={
            "usuario": "admin_no_permitido", "ci": "CI-R-ADMIN", "nombres": "Admin",
            "apellido_paterno": "Protegido", "rol": "ADMIN",
        })
        self.assertEqual(crear_admin.status_code, 403, crear_admin.text)
        for method, path, body in (
            ("patch", f"/api/usuarios/{self.admin.id_usuario}", {"nombres": "Cambio"}),
            ("post", f"/api/usuarios/{self.admin.id_usuario}/desactivar", None),
            ("post", f"/api/usuarios/{self.admin.id_usuario}/reactivar", None),
            ("post", f"/api/usuarios/{self.admin.id_usuario}/reset-password", None),
        ):
            response = getattr(self.client, method)(path, headers=self.headers["admin_roles"], json=body)
            self.assertEqual(response.status_code, 403, response.text)

    def test_admin_lee_clinica_y_gestiona_usuarios_pero_no_escribe_clinica(self) -> None:
        orden = self._crear_orden(self.headers["bio_roles"])
        self.assertEqual(self.client.get("/api/pacientes", headers=self.headers["admin_roles"]).status_code, 200)
        self.assertEqual(self.client.get(f"/api/ordenes/{orden}", headers=self.headers["admin_roles"]).status_code, 200)
        self.assertEqual(self.client.get("/api/usuarios", headers=self.headers["admin_roles"]).status_code, 200)
        self.assertEqual(self.client.post("/api/ordenes", headers=self.headers["admin_roles"], json={}).status_code, 403)
        cambio = self.client.put(f"/api/ordenes/{orden}/resultados", headers=self.headers["admin_roles"],
                                 json={"valores": {"GOT_AST": "20"}})
        self.assertEqual(cambio.status_code, 403, cambio.text)

    def test_visitante_queda_fuera_de_apis_clinicas_heredadas(self) -> None:
        headers = self.headers["visor_roles"]
        rutas = [
            "/api/pacientes", "/api/ordenes", "/api/catalogo/estudios", "/api/informes",
            "/api/estadisticas?desde=2026-11-01&hasta=2026-11-26", "/api/usuarios",
            "/api/admin/configuracion/sesion", "/api/trazabilidad",
        ]
        for ruta in rutas:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(ruta, headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/consulta-informes", headers=headers).status_code, 200)

    def test_consulta_expone_solo_vigente_y_registra_apertura_sin_pdf(self) -> None:
        self._crear_informe("2026-000001", "VIGENTE")
        self._crear_informe("2026-000002", "PAPELERA")
        headers = self.headers["visor_roles"]
        listado = self.client.get("/api/consulta-informes?q=Ficticio&estudio=HEPATOGRAMA", headers=headers)
        self.assertEqual(listado.status_code, 200, listado.text)
        self.assertEqual([item["folio"] for item in listado.json()["items"]], ["2026-000001"])
        self.assertNotIn("snapshot_json", listado.text)
        self.assertNotIn("snapshot_sha256", listado.text)
        self.assertEqual(self.client.get("/api/informes/2026-000001/pdf", headers=headers).status_code, 403)

        fake_pages = {"formato": "Carta", "paginas": [{"numero": 1, "ancho": 10, "alto": 10, "imagen": "data:image/png;base64,AA=="}]}
        with patch("app.api.consulta.generar_paginas_informe", return_value=fake_pages):
            pages = self.client.get("/api/consulta-informes/2026-000001/paginas", headers=headers)
        self.assertEqual(pages.status_code, 200, pages.text)
        self.assertEqual(pages.json(), fake_pages)
        self.db.expire_all()
        self.assertIsNotNone(self.db.query(LogSeguridad).filter(LogSeguridad.accion == "CONSULTA_INFORME").first())

    def test_cuenta_de_aplicacion_no_puede_elevar_privilegios(self) -> None:
        with get_test_engine().connect() as connection:
            identity = connection.execute(text("SELECT current_database(), current_user")).one()
            self.assertEqual(tuple(identity), ("lis_test", "lis_test_app"))
            with self.assertRaises(ProgrammingError):
                connection.execute(text("SET session_replication_role = 'replica'"))


class TestMarcaConsulta(IntegrationTestCase):
    def test_marca_de_consulta_se_autoescapa_y_no_altera_el_informe_oficial(self) -> None:
        base = {
            "folio": "2026-000999", "aprobado": True,
            "paciente": {"nombre_completo": "Paciente Ficticio", "sexo_texto": "—", "edad": "—"},
            "orden": {}, "firmante": {}, "estudios": [],
        }
        oficial = renderizar_html_informe(base)
        consulta = renderizar_html_informe({**base, "consulta": "visor<script>"})
        self.assertNotIn("SOLO CONSULTA", oficial)
        self.assertIn("SOLO CONSULTA", consulta)
        self.assertIn("visor&lt;script&gt;", consulta)

