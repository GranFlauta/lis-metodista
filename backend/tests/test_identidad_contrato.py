"""
Contrato único de identidad de usuario (H01).

Verifica que login, /me, listado, creación y edición publiquen el
identificador canónico `id` (entero positivo) y no dependan de `id_usuario`
en las respuestas HTTP. También cubre la distinción entre `null` explícito y
campo omitido en el PATCH de opcionales.
"""

from __future__ import annotations

import unittest

from app.main import app
from tests.base import IntegrationTestCase


class TestContratoIdentidad(IntegrationTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.admin = self.crear_usuario_test(
            usuario="admin_contrato",
            password="PasswordAdmin123!",
            rol="ADMIN",
            ci="9900001",
        )
        login = self.client.post(
            "/api/auth/login",
            json={"usuario": "admin_contrato", "password": "PasswordAdmin123!"},
        )
        self.assertEqual(login.status_code, 200)
        self.login_data = login.json()
        self.headers = {"Authorization": f"Bearer {self.login_data['access_token']}"}

    def _crear_usuario(self, usuario: str, ci: str) -> dict:
        respuesta = self.client.post(
            "/api/usuarios",
            json={
                "usuario": usuario,
                "ci": ci,
                "nombres": "María",
                "apellido_paterno": "López",
                "apellido_materno": "Gómez",
                "correo": f"{usuario}@laboratorio.com",
                "matricula_profesional": f"MP-{ci}",
                "rol": "BIOQUIMICO",
            },
            headers=self.headers,
        )
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()

    def test_login_y_me_publican_id_canonico(self) -> None:
        usuario_login = self.login_data["usuario"]
        self.assertIsInstance(usuario_login["id"], int)
        self.assertEqual(usuario_login["id"], self.admin.id_usuario)
        self.assertNotIn("id_usuario", usuario_login)

        me = self.client.get("/api/auth/me", headers=self.headers)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["id"], self.admin.id_usuario)
        self.assertNotIn("id_usuario", me.json())

    def test_listado_creacion_y_detalle_publican_id_canonico(self) -> None:
        creado = self._crear_usuario("bio_contrato", "9900002")
        self.assertIsInstance(creado["id"], int)
        self.assertNotIn("id_usuario", creado)

        detalle = self.client.get(f"/api/usuarios/{creado['id']}", headers=self.headers)
        self.assertEqual(detalle.status_code, 200)
        self.assertEqual(detalle.json()["id"], creado["id"])
        self.assertNotIn("id_usuario", detalle.json())

        listado = self.client.get("/api/usuarios", headers=self.headers)
        self.assertEqual(listado.status_code, 200)
        for usuario in listado.json():
            self.assertIsInstance(usuario["id"], int)
            self.assertGreater(usuario["id"], 0)
            self.assertNotIn("id_usuario", usuario)

    def test_editar_usa_el_id_publicado(self) -> None:
        creado = self._crear_usuario("bio_editar", "9900003")
        respuesta = self.client.patch(
            f"/api/usuarios/{creado['id']}",
            json={"nombres": "Nombre actualizado"},
            headers=self.headers,
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        self.assertEqual(respuesta.json()["id"], creado["id"])
        self.assertEqual(respuesta.json()["nombres"], "Nombre actualizado")
        self.assertNotIn("id_usuario", respuesta.json())

    def test_patch_distingue_null_explicito_de_campo_omitido(self) -> None:
        creado = self._crear_usuario("bio_opcionales", "9900004")
        id_usuario = creado["id"]

        # Omitir los opcionales debe conservarlos.
        omitido = self.client.patch(
            f"/api/usuarios/{id_usuario}",
            json={"nombres": "Solo cambia nombre"},
            headers=self.headers,
        )
        self.assertEqual(omitido.status_code, 200, omitido.text)
        self.assertEqual(omitido.json()["apellido_materno"], "Gómez")
        self.assertEqual(omitido.json()["correo"], "bio_opcionales@laboratorio.com")
        self.assertEqual(omitido.json()["matricula_profesional"], "MP-9900004")

        # Enviar null explícito debe borrar los opcionales.
        borrado = self.client.patch(
            f"/api/usuarios/{id_usuario}",
            json={
                "apellido_materno": None,
                "correo": None,
                "matricula_profesional": None,
            },
            headers=self.headers,
        )
        self.assertEqual(borrado.status_code, 200, borrado.text)
        self.assertIsNone(borrado.json()["apellido_materno"])
        self.assertIsNone(borrado.json()["correo"])
        self.assertIsNone(borrado.json()["matricula_profesional"])

        # Confirmar que el cambio persistió.
        detalle = self.client.get(f"/api/usuarios/{id_usuario}", headers=self.headers)
        self.assertEqual(detalle.status_code, 200)
        self.assertIsNone(detalle.json()["apellido_materno"])
        self.assertIsNone(detalle.json()["correo"])
        self.assertIsNone(detalle.json()["matricula_profesional"])


class TestEsquemasIdentidadOpenAPI(unittest.TestCase):
    def test_esquemas_usados_publican_id_y_no_id_usuario(self) -> None:
        esquemas = app.openapi()["components"]["schemas"]
        for nombre in ("UsuarioDetalleResponse", "UsuarioResumenResponse", "MeResponse"):
            with self.subTest(esquema=nombre):
                propiedades = esquemas[nombre]["properties"]
                self.assertIn("id", propiedades)
                self.assertNotIn("id_usuario", propiedades)
                self.assertEqual(propiedades["id"]["type"], "integer")


if __name__ == "__main__":
    unittest.main()
