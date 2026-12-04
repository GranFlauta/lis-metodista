"""
Pruebas del contrato Fase 2B: sesión por pestaña con token sólo en memoria (P1–P9).

Cubren:
- P1 login sin cookie de refresh y sin revocar sesiones;
- P2 sesiones simultáneas ilimitadas;
- P3 renovar exige X-LIS-Client y Bearer;
- P4 renovar no ignora `exp`;
- P5 renovar conserva sub/sid, emite iat/exp nuevos y no emite cookies;
- P6 renovar no registra actividad humana;
- P7 renovar con sesión revocada o vencida responde 401;
- P8 logout idempotente por Bearer, revoca sólo su sesión y borra cookie heredada;
- P9 Cache-Control: no-store sólo en login/renovar/logout/me.

Ejecutar contra PostgreSQL real con la base exclusiva de test.
"""

from __future__ import annotations

from datetime import timedelta

import jwt

from app.core.clock import ahora, set_simulated_time
from app.core.config import settings
from app.core.security import JWT_ALGORITHM, create_access_token, decode_access_token
from app.models.session import Sesion
from tests.base import IntegrationTestCase

PASSWORD = "PasswordSeguro123!"
X_CLIENT = {"X-LIS-Client": "web"}
CAMPOS_TOKEN = {
    "access_token",
    "token_type",
    "expires_in",
    "debe_cambiar_password",
    "usuario",
    "config_sesion",
}


class TestSesionPorPestana(IntegrationTestCase):
    def setUp(self) -> None:
        super().setUp()
        self._politica_previa = (
            settings.modo_produccion,
            settings.session_idle_timeout_minutes,
            settings.session_absolute_timeout_hours,
            settings.access_token_minutes,
        )
        settings.modo_produccion = True
        settings.session_idle_timeout_minutes = 60
        settings.session_absolute_timeout_hours = 24
        settings.access_token_minutes = 10

    def tearDown(self) -> None:
        (
            settings.modo_produccion,
            settings.session_idle_timeout_minutes,
            settings.session_absolute_timeout_hours,
            settings.access_token_minutes,
        ) = self._politica_previa
        super().tearDown()

    def _login(self, usuario: str):
        respuesta = self.client.post(
            "/api/auth/login",
            json={"usuario": usuario, "password": PASSWORD},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        return respuesta

    def _sesion_de(self, respuesta) -> Sesion:
        claims = decode_access_token(respuesta.json()["access_token"])
        self.db.expire_all()
        return (
            self.db.query(Sesion)
            .filter(Sesion.id_sesion == str(claims["sid"]))
            .one()
        )

    # P1 -----------------------------------------------------------------
    def test_p1_login_sin_cookie_y_sin_revocar_sesiones(self) -> None:
        self.crear_usuario_test(usuario="p1", password=PASSWORD)
        cliente = self.client

        login1 = self._login("p1")
        login2 = self._login("p1")
        sesion1 = self._sesion_de(login1)
        sesion2 = self._sesion_de(login2)

        for respuesta in (login1, login2):
            self.assertIsNone(respuesta.cookies.get("refresh_token"))
            self.assertIn('refresh_token=""', respuesta.headers.get("set-cookie", "").lower())

        self.db.refresh(sesion1)
        self.db.refresh(sesion2)
        self.assertIsNone(sesion1.revocada_en)
        self.assertIsNone(sesion2.revocada_en)

        token1 = login1.json()["access_token"]
        token2 = login2.json()["access_token"]
        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token1}"}).status_code,
            200,
        )
        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token2}"}).status_code,
            200,
        )

    # P2 -----------------------------------------------------------------
    def test_p2_sesiones_simultaneas_ilimitadas(self) -> None:
        self.crear_usuario_test(usuario="p2", password=PASSWORD)

        logins = [self._login("p2") for _ in range(3)]
        tokens = [login.json()["access_token"] for login in logins]
        sids = [decode_access_token(token)["sid"] for token in tokens]

        self.assertEqual(len(set(sids)), 3)
        self.assertEqual(self.db.query(Sesion).count(), 3)
        for token in tokens:
            self.assertEqual(
                self.client.get(
                    "/api/auth/me",
                    headers={"Authorization": f"Bearer {token}"},
                ).status_code,
                200,
            )

    # P3 -----------------------------------------------------------------
    def test_p3_renovar_exige_cabecera_y_bearer(self) -> None:
        self.crear_usuario_test(usuario="p3", password=PASSWORD)
        token = self._login("p3").json()["access_token"]

        sin_cabecera = self.client.post(
            "/api/auth/renovar",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(sin_cabecera.status_code, 400)
        self.assertEqual(sin_cabecera.json()["codigo"], "VALIDACION")

        sin_bearer = self.client.post("/api/auth/renovar", headers=X_CLIENT)
        self.assertEqual(sin_bearer.status_code, 401)
        self.assertEqual(sin_bearer.json()["codigo"], "SESION_EXPIRADA")

        sin_cabecera_ni_bearer = self.client.post("/api/auth/renovar")
        self.assertEqual(sin_cabecera_ni_bearer.status_code, 401)

    # P4 -----------------------------------------------------------------
    def test_p4_renovar_no_ignora_exp(self) -> None:
        self.crear_usuario_test(usuario="p4", password=PASSWORD)
        login = self._login("p4")
        sesion = self._sesion_de(login)

        vencido = create_access_token(
            subject=str(sesion.id_usuario),
            session_id=str(sesion.id_sesion),
            role="BIOQUIMICO",
            expires_delta=timedelta(minutes=-1),
        )
        respuesta = self.client.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {vencido}"},
        )
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.json()["codigo"], "SESION_EXPIRADA")
        self.assertNotIn("access_token", respuesta.json())
        self.assertNotIn("set-cookie", respuesta.headers)

    # P5 -----------------------------------------------------------------
    def test_p5_renovar_conserva_identidad_y_emite_fechas_nuevas(self) -> None:
        self.crear_usuario_test(usuario="p5", password=PASSWORD, rol="BIOQUIMICO")
        login = self._login("p5")
        token_anterior = login.json()["access_token"]
        sesion = self._sesion_de(login)
        claims_anterior = decode_access_token(token_anterior)

        set_simulated_time(ahora() + timedelta(seconds=2))
        respuesta = self.client.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {token_anterior}"},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        self.assertNotIn("set-cookie", respuesta.headers)

        data = respuesta.json()
        self.assertEqual(set(data), CAMPOS_TOKEN)
        self.assertEqual(data["token_type"], "bearer")
        self.assertEqual(data["expires_in"], settings.access_token_minutes * 60)
        self.assertEqual(data["usuario"]["id"], sesion.id_usuario)
        self.assertIn("intervalo_latido_seg", data["config_sesion"])

        claims_nuevo = decode_access_token(data["access_token"])
        self.assertEqual(claims_nuevo["sub"], claims_anterior["sub"])
        self.assertEqual(claims_nuevo["sid"], claims_anterior["sid"])
        self.assertGreater(claims_nuevo["iat"], claims_anterior["iat"])
        self.assertGreater(claims_nuevo["exp"], claims_anterior["exp"])
        self.assertEqual(claims_nuevo["typ"], "access")

    # P6 -----------------------------------------------------------------
    def test_p6_renovar_no_registra_actividad_humana(self) -> None:
        self.crear_usuario_test(usuario="p6", password=PASSWORD)
        login = self._login("p6")
        token = login.json()["access_token"]
        sesion = self._sesion_de(login)
        self.db.refresh(sesion)
        actividad_inicial = sesion.ultima_actividad
        latido_inicial = sesion.ultimo_latido

        set_simulated_time(ahora() + timedelta(seconds=10))
        respuesta = self.client.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)

        self.db.refresh(sesion)
        self.assertEqual(sesion.ultima_actividad, actividad_inicial)
        self.assertEqual(sesion.ultimo_latido, latido_inicial)

    # P7 -----------------------------------------------------------------
    def test_p7_renovar_con_sesion_revocada_o_vencida(self) -> None:
        self.crear_usuario_test(usuario="p7", password=PASSWORD)
        login = self._login("p7")
        token = login.json()["access_token"]
        sesion = self._sesion_de(login)

        sesion.revocada_en = ahora()
        self.db.commit()
        revocada = self.client.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
        )
        self.assertEqual(revocada.status_code, 401)
        self.assertEqual(revocada.json()["codigo"], "SESION_EXPIRADA")

        sesion.revocada_en = None
        sesion.expira_en = ahora() - timedelta(seconds=1)
        self.db.commit()
        vencida = self.client.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
        )
        self.assertEqual(vencida.status_code, 401)
        self.assertEqual(vencida.json()["codigo"], "SESION_EXPIRADA")

        self.db.expire_all()
        self.assertEqual(self.db.query(Sesion).count(), 1)

    # P8 -----------------------------------------------------------------
    def test_p8_logout_idempotente_por_bearer(self) -> None:
        self.crear_usuario_test(usuario="p8_a", password=PASSWORD, rol="BIOQUIMICO")
        self.crear_usuario_test(usuario="p8_b", password=PASSWORD, rol="BIOQUIMICO")
        login_a = self._login("p8_a")
        login_b = self._login("p8_b")
        token_a = login_a.json()["access_token"]
        token_b = login_b.json()["access_token"]
        sesion_a = self._sesion_de(login_a)
        sesion_b = self._sesion_de(login_b)

        primera = self.client.post(
            "/api/auth/logout",
            cookies={"refresh_token": "cookie-heredada"},
            headers={**X_CLIENT, "Authorization": f"Bearer {token_b}"},
        )
        self.assertEqual(primera.status_code, 204)
        self.assertEqual(primera.headers.get("cache-control"), "no-store")
        self.assertIn('refresh_token=""', primera.headers.get("set-cookie", ""))

        segunda = self.client.post(
            "/api/auth/logout",
            headers={**X_CLIENT, "Authorization": f"Bearer {token_b}"},
        )
        self.assertEqual(segunda.status_code, 204)

        token_sid_malformado = jwt.encode(
            {
                "sub": str(sesion_a.id_usuario),
                "sid": "not-a-uuid",
                "typ": "access",
                "iat": int(ahora().timestamp()),
                "exp": int((ahora() + timedelta(minutes=5)).timestamp()),
            },
            settings.jwt_secret,
            algorithm=JWT_ALGORITHM,
        )
        malformed = self.client.post(
            "/api/auth/logout",
            headers={**X_CLIENT, "Authorization": f"Bearer {token_sid_malformado}"},
        )
        self.assertEqual(malformed.status_code, 204)

        self.db.expire_all()
        self.db.refresh(sesion_a)
        self.db.refresh(sesion_b)
        self.assertIsNone(sesion_a.revocada_en)
        self.assertIsNotNone(sesion_b.revocada_en)

        self.assertEqual(
            self.client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {token_a}"},
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {token_b}"},
            ).status_code,
            401,
        )

    # P9 -----------------------------------------------------------------
    def test_p9_no_store_en_200_y_errores_de_rutas_de_sesion(self) -> None:
        self.crear_usuario_test(usuario="p9", password=PASSWORD)
        login = self._login("p9")
        token = login.json()["access_token"]
        auth = {"Authorization": f"Bearer {token}"}

        self.assertEqual(login.headers.get("cache-control"), "no-store")

        me = self.client.get("/api/auth/me", headers=auth)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.headers.get("cache-control"), "no-store")

        renovar = self.client.post("/api/auth/renovar", headers={**X_CLIENT, **auth})
        self.assertEqual(renovar.status_code, 200)
        self.assertEqual(renovar.headers.get("cache-control"), "no-store")

        error_login = self.client.post(
            "/api/auth/login",
            json={"usuario": "p9", "password": "ClaveIncorrecta!"},
        )
        self.assertEqual(error_login.status_code, 401)
        self.assertEqual(error_login.headers.get("cache-control"), "no-store")

        error_renovar = self.client.post("/api/auth/renovar", headers=auth)
        self.assertEqual(error_renovar.status_code, 400)
        self.assertEqual(error_renovar.headers.get("cache-control"), "no-store")

        # Logout con el Bearer todavía vigente (los errores previos no lo revocan).
        logout = self.client.post("/api/auth/logout", headers={**X_CLIENT, **auth})
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(logout.headers.get("cache-control"), "no-store")

        error_logout = self.client.post("/api/auth/logout")
        self.assertEqual(error_logout.status_code, 400)
        self.assertEqual(error_logout.headers.get("cache-control"), "no-store")

        error_origen = self.client.post(
            "/api/auth/renovar",
            headers={"Origin": "https://origen-externo.example"},
        )
        self.assertEqual(error_origen.status_code, 403)
        self.assertEqual(error_origen.headers.get("cache-control"), "no-store")

        otro_login = self._login("p9")
        otro_token = otro_login.json()["access_token"]
        otro = self.client.get(
            "/api/catalogo/estudios",
            headers={"Authorization": f"Bearer {otro_token}"},
        )
        self.assertEqual(otro.status_code, 200, otro.text)
        # Fase 3: toda respuesta /api/* es no-store, también las protegidas.
        self.assertEqual(otro.headers.get("cache-control"), "no-store")
