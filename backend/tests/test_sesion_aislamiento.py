"""
Pruebas de aislamiento de sesión bajo el contrato Fase 2B (sesión por pestaña).

La Fase 2 anterior usaba cookie de refresh y revocaba la sesión previa del
navegador. Fase 2B elimina ese contrato; este archivo se adapta para seguir
cubriendo los mismos riesgos sin debilitar las comprobaciones.

Mapa de reemplazo (Fase 2 -> Fase 2B):
- T10/T10b (login revoca sesión previa) -> test_t10_login_no_revoca_sesion_previa:
  S1 exige sesiones simultáneas ilimitadas; se comprueba que ambas siguen vivas.
- T11 (refresh acepta Bearer vencido) -> test_t11_renovar_rechaza_bearer_vencido:
  S2 exige Bearer vigente y prohíbe ignorar `exp`.
- T12 (Bearer/cookie de identidades distintas -> 409) -> test_t12_renovar_no_usa_cookie:
  ya no existe identidad de cookie; renovar sólo usa el Bearer y conserva sub/sid.
- T13 (refresh sin Bearer adopta la cookie) -> test_t12_renovar_no_usa_cookie:
  sin Bearer no hay renovación; la cookie heredada no autentica.
- T14 (cookie ausente/inválida/revocada) -> test_t14_renovar_sesion_revocada_o_inexistente:
  la sesión se identifica por el `sid` del Bearer, no por cookie.
- T15 (Bearer inválido) -> test_t15_renovar_bearer_invalido: mismo riesgo, nuevo endpoint.
- T16/T17/T18 (logout por cookie/Bearer) -> test_t16/test_t17/test_t18:
  logout revoca sólo la sesión del Bearer, es idempotente y borra la cookie heredada.
- T19 (no-store) -> test_t19_cache_control_no_store: se sustituye refresh por renovar.

Ejecutar contra PostgreSQL real con la base exclusiva de test.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import jwt
from fastapi.testclient import TestClient

from app.core.clock import ahora
from app.core.config import settings
from app.core.security import (
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
)
from app.main import app
from app.models.session import Sesion
from tests.base import IntegrationTestCase

PASSWORD = "PasswordSeguro123!"
X_CLIENT = {"X-LIS-Client": "web"}


class TestSesionAislamiento(IntegrationTestCase):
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

    # ------------------------------------------------------------------
    # Utilidades
    # ------------------------------------------------------------------

    def _cliente(self) -> TestClient:
        return TestClient(app)

    def _login(self, cliente: TestClient, usuario: str) -> Any:
        respuesta = cliente.post(
            "/api/auth/login",
            json={"usuario": usuario, "password": PASSWORD},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        return respuesta

    def _sesion_de(self, respuesta: Any) -> Sesion:
        claims = decode_access_token(respuesta.json()["access_token"])
        self.db.expire_all()
        sesion = (
            self.db.query(Sesion)
            .filter(Sesion.id_sesion == str(claims["sid"]))
            .one()
        )
        self.assertEqual(int(claims["sub"]), sesion.id_usuario)
        return sesion

    # ------------------------------------------------------------------
    # T10: el login ya no revoca la sesión previa del mismo navegador
    # ------------------------------------------------------------------
    def test_t10_login_no_revoca_sesion_previa_y_emite_sid_nuevo(self) -> None:
        self.crear_usuario_test(usuario="aislado", password=PASSWORD)
        cliente = self._cliente()

        login1 = self._login(cliente, "aislado")
        login2 = self._login(cliente, "aislado")
        token1 = login1.json()["access_token"]
        token2 = login2.json()["access_token"]

        claims1 = decode_access_token(token1)
        claims2 = decode_access_token(token2)
        self.assertEqual(claims1["sub"], claims2["sub"])
        self.assertNotEqual(claims1["sid"], claims2["sid"])

        sesion1 = self._sesion_de(login1)
        sesion2 = self._sesion_de(login2)
        self.db.refresh(sesion1)
        self.db.refresh(sesion2)
        self.assertIsNone(sesion1.revocada_en)
        self.assertIsNone(sesion2.revocada_en)

        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token1}"}).status_code,
            200,
        )
        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token2}"}).status_code,
            200,
        )

        # Ningún login emite cookie de refresh: sólo borra la heredada.
        for login in (login1, login2):
            self.assertIsNone(login.cookies.get("refresh_token"))
            self.assertIn('refresh_token=""', login.headers.get("set-cookie", "").lower())

    # ------------------------------------------------------------------
    # T11: renovar exige un Bearer con `exp` vigente
    # ------------------------------------------------------------------
    def test_t11_renovar_rechaza_bearer_vencido(self) -> None:
        self.crear_usuario_test(usuario="refresh_vencido", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "refresh_vencido")
        sesion = self._sesion_de(login)

        token_vencido = create_access_token(
            subject=str(sesion.id_usuario),
            session_id=str(sesion.id_sesion),
            role="BIOQUIMICO",
            expires_delta=timedelta(minutes=-1),
        )

        respuesta = cliente.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {token_vencido}"},
        )
        self.assertEqual(respuesta.status_code, 401, respuesta.text)
        self.assertEqual(respuesta.json()["codigo"], "SESION_EXPIRADA")
        self.assertNotIn("access_token", respuesta.json())
        self.assertNotIn("set-cookie", respuesta.headers)

    # ------------------------------------------------------------------
    # T12: renovar sólo usa el Bearer; la cookie heredada no autentica
    # ------------------------------------------------------------------
    def test_t12_renovar_no_usa_cookie_y_conserva_sub_sid(self) -> None:
        self.crear_usuario_test(usuario="solo_bearer", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "solo_bearer")
        token = login.json()["access_token"]
        sesion = self._sesion_de(login)

        # Cookie heredada sin Bearer: no renueva.
        sin_bearer = cliente.post(
            "/api/auth/renovar",
            cookies={"refresh_token": "cookie-heredada-que-no-autentica"},
            headers=X_CLIENT,
        )
        self.assertEqual(sin_bearer.status_code, 401)
        self.assertEqual(sin_bearer.json()["codigo"], "SESION_EXPIRADA")

        # Con Bearer, la cookie es irrelevante y no se reemite.
        respuesta = cliente.post(
            "/api/auth/renovar",
            cookies={"refresh_token": "cookie-heredada-que-no-autentica"},
            headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        self.assertNotIn("set-cookie", respuesta.headers)

        claims = decode_access_token(respuesta.json()["access_token"])
        self.assertEqual(int(claims["sub"]), sesion.id_usuario)
        self.assertEqual(str(claims["sid"]), str(sesion.id_sesion))

    # ------------------------------------------------------------------
    # T14: sesión revocada o inexistente -> 401 sin crear sesión
    # ------------------------------------------------------------------
    def test_t14_renovar_sesion_revocada_o_inexistente(self) -> None:
        self.crear_usuario_test(usuario="cookie_mala", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "cookie_mala")
        token = login.json()["access_token"]
        sesion = self._sesion_de(login)

        sesion.revocada_en = ahora()
        self.db.commit()

        revocada = cliente.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
        )
        self.assertEqual(revocada.status_code, 401)
        self.assertEqual(revocada.json()["codigo"], "SESION_EXPIRADA")

        # Un Bearer firmado para un sid inexistente tampoco crea sesión.
        inexistente = create_access_token(
            subject=str(sesion.id_usuario),
            session_id="00000000-0000-0000-0000-000000000000",
            role="BIOQUIMICO",
        )
        r_inexistente = cliente.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, "Authorization": f"Bearer {inexistente}"},
        )
        self.assertEqual(r_inexistente.status_code, 401)
        self.assertEqual(r_inexistente.json()["codigo"], "SESION_EXPIRADA")

        self.db.expire_all()
        self.assertEqual(
            self.db.query(Sesion).filter(Sesion.id_usuario == sesion.id_usuario).count(),
            1,
        )

    # ------------------------------------------------------------------
    # T15: Bearer inválido -> 401 sin revocar la sesión
    # ------------------------------------------------------------------
    def test_t15_renovar_bearer_invalido(self) -> None:
        usuario = self.crear_usuario_test(usuario="bearer_malo", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "bearer_malo")
        sesion = self._sesion_de(login)
        sid = str(sesion.id_sesion)
        iat = int(ahora().timestamp())
        exp = iat + 600

        firma_ajena = jwt.encode(
            {"sub": str(usuario.id_usuario), "sid": sid, "typ": "access", "iat": iat, "exp": exp},
            "secreto-ajeno-de-pruebas-que-no-coincide",
            algorithm=JWT_ALGORITHM,
        )
        sin_sid = jwt.encode(
            {"sub": str(usuario.id_usuario), "typ": "access", "iat": iat, "exp": exp},
            settings.jwt_secret,
            algorithm=JWT_ALGORITHM,
        )
        sin_sub = jwt.encode(
            {"sid": sid, "typ": "access", "iat": iat, "exp": exp},
            settings.jwt_secret,
            algorithm=JWT_ALGORITHM,
        )
        sub_no_entero = jwt.encode(
            {"sub": "abc", "sid": sid, "typ": "access", "iat": iat, "exp": exp},
            settings.jwt_secret,
            algorithm=JWT_ALGORITHM,
        )

        for nombre, token in {
            "firma_ajena": firma_ajena,
            "sin_sid": sin_sid,
            "sin_sub": sin_sub,
            "sub_no_entero": sub_no_entero,
        }.items():
            with self.subTest(caso=nombre):
                respuesta = cliente.post(
                    "/api/auth/renovar",
                    headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
                )
                self.assertEqual(respuesta.status_code, 401, respuesta.text)
                self.assertEqual(respuesta.json()["codigo"], "SESION_EXPIRADA")

        self.db.expire_all()
        self.db.refresh(sesion)
        self.assertIsNone(sesion.revocada_en, "Un Bearer inválido no debe revocar la sesión.")

    # ------------------------------------------------------------------
    # T16: logout por Bearer revoca y borra la cookie heredada
    # ------------------------------------------------------------------
    def test_t16_logout_por_bearer_revoca_y_borra_cookie_heredada(self) -> None:
        self.crear_usuario_test(usuario="logout_ok", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "logout_ok")
        token = login.json()["access_token"]
        sesion = self._sesion_de(login)

        respuesta = cliente.post(
            "/api/auth/logout",
            cookies={"refresh_token": "cookie-heredada"},
            headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
        )
        self.assertEqual(respuesta.status_code, 204, respuesta.text)
        self.assertEqual(respuesta.headers.get("cache-control"), "no-store")
        self.assertIn('refresh_token=""', respuesta.headers.get("set-cookie", ""))

        self.db.expire_all()
        self.db.refresh(sesion)
        self.assertIsNotNone(sesion.revocada_en)

        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code,
            401,
        )

    # ------------------------------------------------------------------
    # T17: logout sólo revoca la sesión del Bearer
    # ------------------------------------------------------------------
    def test_t17_logout_solo_revoca_la_sesion_del_bearer(self) -> None:
        self.crear_usuario_test(usuario="logout_a", password=PASSWORD, rol="BIOQUIMICO")
        self.crear_usuario_test(usuario="logout_b", password=PASSWORD, rol="BIOQUIMICO")

        cliente = self._cliente()
        login_a = self._login(cliente, "logout_a")
        login_b = self._login(cliente, "logout_b")
        token_a = login_a.json()["access_token"]
        token_b = login_b.json()["access_token"]
        sesion_a = self._sesion_de(login_a)
        sesion_b = self._sesion_de(login_b)

        respuesta = cliente.post(
            "/api/auth/logout",
            cookies={"refresh_token": "cookie-de-a"},
            headers={**X_CLIENT, "Authorization": f"Bearer {token_b}"},
        )
        self.assertEqual(respuesta.status_code, 204, respuesta.text)

        self.db.expire_all()
        self.db.refresh(sesion_a)
        self.db.refresh(sesion_b)
        self.assertIsNone(sesion_a.revocada_en)
        self.assertIsNotNone(sesion_b.revocada_en)

        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token_b}"}).status_code,
            401,
        )
        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token_a}"}).status_code,
            200,
        )

    # ------------------------------------------------------------------
    # T18: logout idempotente y sin 500
    # ------------------------------------------------------------------
    def test_t18_logout_idempotente_y_sin_500(self) -> None:
        cliente = self._cliente()

        # Sin Bearer
        for _ in range(2):
            respuesta = cliente.post("/api/auth/logout", headers=X_CLIENT)
            self.assertEqual(respuesta.status_code, 204)
            self.assertEqual(respuesta.headers.get("cache-control"), "no-store")
            self.assertIn('refresh_token=""', respuesta.headers.get("set-cookie", ""))

        # Bearer inválido
        invalido = cliente.post(
            "/api/auth/logout",
            headers={**X_CLIENT, "Authorization": "Bearer token-invalido"},
        )
        self.assertEqual(invalido.status_code, 204)

        # Bearer vencido
        self.crear_usuario_test(usuario="logout_vencido", password=PASSWORD)
        login = self._login(cliente, "logout_vencido")
        sesion = self._sesion_de(login)
        vencido = create_access_token(
            subject=str(sesion.id_usuario),
            session_id=str(sesion.id_sesion),
            role="BIOQUIMICO",
            expires_delta=timedelta(minutes=-1),
        )
        expirado = cliente.post(
            "/api/auth/logout",
            headers={**X_CLIENT, "Authorization": f"Bearer {vencido}"},
        )
        self.assertEqual(expirado.status_code, 204)

        # Sin la cabecera X-LIS-Client se mantiene el 400 existente.
        sin_cabecera = cliente.post("/api/auth/logout")
        self.assertEqual(sin_cabecera.status_code, 400)
        self.assertEqual(sin_cabecera.json()["codigo"], "VALIDACION")
        self.assertEqual(sin_cabecera.headers.get("cache-control"), "no-store")

    # ------------------------------------------------------------------
    # T19: Cache-Control no-store en todas las rutas /api (Fase 3)
    # ------------------------------------------------------------------
    def test_t19_cache_control_no_store(self) -> None:
        self.crear_usuario_test(usuario="cache_usuario", password=PASSWORD)
        cliente = self._cliente()

        login = self._login(cliente, "cache_usuario")
        self.assertEqual(login.headers.get("cache-control"), "no-store")
        token = login.json()["access_token"]
        headers_auth = {"Authorization": f"Bearer {token}"}

        me = cliente.get("/api/auth/me", headers=headers_auth)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.headers.get("cache-control"), "no-store")

        renovar = cliente.post(
            "/api/auth/renovar",
            headers={**X_CLIENT, **headers_auth},
        )
        self.assertEqual(renovar.status_code, 200)
        self.assertEqual(renovar.headers.get("cache-control"), "no-store")
        self.assertNotIn("set-cookie", renovar.headers)

        # Los errores de esas rutas tampoco se cachean.
        error_login = cliente.post(
            "/api/auth/login",
            json={"usuario": "cache_usuario", "password": "ClaveIncorrecta!"},
        )
        self.assertEqual(error_login.status_code, 401)
        self.assertEqual(error_login.headers.get("cache-control"), "no-store")

        error_renovar = cliente.post("/api/auth/renovar", headers=headers_auth)
        self.assertEqual(error_renovar.status_code, 400)
        self.assertEqual(error_renovar.headers.get("cache-control"), "no-store")

        # Logout con el Bearer todavía vigente (los errores previos no lo revocan).
        logout = cliente.post(
            "/api/auth/logout",
            headers={**X_CLIENT, **headers_auth},
        )
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(logout.headers.get("cache-control"), "no-store")

        # Fase 3: toda respuesta /api/* es no-store, también las protegidas.
        otro_login = self._login(self._cliente(), "cache_usuario")
        otro_token = otro_login.json()["access_token"]
        otro = cliente.get(
            "/api/catalogo/estudios",
            headers={"Authorization": f"Bearer {otro_token}"},
        )
        self.assertEqual(otro.status_code, 200, otro.text)
        self.assertEqual(otro.headers.get("cache-control"), "no-store")
