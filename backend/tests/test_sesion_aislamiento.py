"""
Pruebas de aislamiento de sesión por navegador (Fase 2, C1-C4).

Cubren T10-T19:
- login reemplaza la sesión previa del mismo navegador (C1);
- refresh con Bearer vencido, sin Bearer, con identidad distinta o inválida (C2);
- logout idempotente con Bearer coincidente, distinto o ausente (C3);
- Cache-Control: no-store sólo en login/refresh/logout/me (C4).

Ejecutar contra PostgreSQL real con la base exclusiva de test.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import jwt
from fastapi.testclient import TestClient

from app.core.clock import ahora
from app.core.config import settings
from app.core.security import JWT_ALGORITHM, create_access_token, decode_access_token, hash_token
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
        cliente = TestClient(app)
        cliente.cookies.clear()
        return cliente

    def _login(self, cliente: TestClient, usuario: str) -> Any:
        respuesta = cliente.post(
            "/api/auth/login",
            json={"usuario": usuario, "password": PASSWORD},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        return respuesta

    def _sesion_por_cookie(self, cookie: str) -> Sesion | None:
        self.db.expire_all()
        return (
            self.db.query(Sesion)
            .filter(Sesion.refresh_hash == hash_token(cookie))
            .first()
        )

    def _cookie_de(self, respuesta: Any) -> str:
        cookie = respuesta.cookies.get("refresh_token")
        self.assertIsNotNone(cookie)
        return cookie

    # ------------------------------------------------------------------
    # T10: login revoca la sesión previa del mismo navegador y crea un sid nuevo
    # ------------------------------------------------------------------
    def test_t10_login_reemplaza_sesion_previa_y_emite_sid_nuevo(self) -> None:
        self.crear_usuario_test(usuario="aislado", password=PASSWORD)
        cliente = self._cliente()

        login1 = self._login(cliente, "aislado")
        cookie1 = self._cookie_de(login1)
        token1 = login1.json()["access_token"]
        sesion1 = self._sesion_por_cookie(cookie1)
        self.assertIsNotNone(sesion1)
        assert sesion1 is not None
        self.assertIsNone(sesion1.revocada_en)
        sid1 = str(sesion1.id_sesion)

        # El mismo cliente reenvía la cookie1 al autenticarse de nuevo.
        login2 = self._login(cliente, "aislado")
        cookie2 = self._cookie_de(login2)
        token2 = login2.json()["access_token"]
        sesion2 = self._sesion_por_cookie(cookie2)
        self.assertIsNotNone(sesion2)
        assert sesion2 is not None
        sid2 = str(sesion2.id_sesion)

        self.assertNotEqual(cookie1, cookie2)
        self.assertNotEqual(sid1, sid2)
        self.assertIsNone(sesion2.revocada_en)

        self.db.refresh(sesion1)
        self.assertIsNotNone(sesion1.revocada_en, "La sesión previa debía quedar revocada.")

        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token1}"}).status_code,
            401,
        )
        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token2}"}).status_code,
            200,
        )

    # ------------------------------------------------------------------
    # T11: refresh acepta un Bearer vencido si la cookie es la misma sesión
    # ------------------------------------------------------------------
    def test_t11_refresh_acepta_bearer_vencido_de_la_misma_sesion(self) -> None:
        self.crear_usuario_test(usuario="refresh_vencido", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "refresh_vencido")
        cookie = self._cookie_de(login)
        sesion = self._sesion_por_cookie(cookie)
        self.assertIsNotNone(sesion)
        assert sesion is not None

        token_vencido = create_access_token(
            subject=str(sesion.id_usuario),
            session_id=str(sesion.id_sesion),
            role="BIOQUIMICO",
            expires_delta=timedelta(minutes=-1),
        )

        respuesta = cliente.post(
            "/api/auth/refresh",
            cookies={"refresh_token": cookie},
            headers={**X_CLIENT, "Authorization": f"Bearer {token_vencido}"},
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        self.assertIn("access_token", respuesta.json())
        # Sin rotación de refresh: el refresh no reemite cookie.
        self.assertNotIn("set-cookie", respuesta.headers)

    # ------------------------------------------------------------------
    # T12: Bearer y cookie de identidades distintas -> 409 sin efectos
    # ------------------------------------------------------------------
    def test_t12_refresh_con_identidades_distintas_responde_409_sin_filtrar(self) -> None:
        usuario_a = self.crear_usuario_test(usuario="identidad_a", password=PASSWORD, rol="BIOQUIMICO")
        usuario_b = self.crear_usuario_test(usuario="identidad_b", password=PASSWORD, rol="BIOQUIMICO")

        cliente_a = self._cliente()
        login_a = self._login(cliente_a, "identidad_a")
        cookie_a = self._cookie_de(login_a)
        sesion_a = self._sesion_por_cookie(cookie_a)
        self.assertIsNotNone(sesion_a)
        assert sesion_a is not None

        cliente_b = self._cliente()
        login_b = self._login(cliente_b, "identidad_b")
        token_b = login_b.json()["access_token"]
        cookie_b = self._cookie_de(login_b)
        sesion_b = self._sesion_por_cookie(cookie_b)
        self.assertIsNotNone(sesion_b)
        assert sesion_b is not None

        casos = {
            "sub_distinto": token_b,
            "sid_distinto": create_access_token(
                subject=str(usuario_a.id_usuario),
                session_id=str(sesion_b.id_sesion),
                role="BIOQUIMICO",
            ),
            "sub_y_sid_distintos": create_access_token(
                subject=str(usuario_b.id_usuario),
                session_id=str(sesion_b.id_sesion),
                role="BIOQUIMICO",
            ),
        }

        cliente = self._cliente()
        for nombre, token in casos.items():
            with self.subTest(caso=nombre):
                respuesta = cliente.post(
                    "/api/auth/refresh",
                    cookies={"refresh_token": cookie_a},
                    headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
                )
                self.assertEqual(respuesta.status_code, 409, respuesta.text)
                self.assertEqual(respuesta.json()["codigo"], "SESION_IDENTIDAD_DISTINTA")
                self.assertNotIn("access_token", respuesta.json())
                self.assertNotIn("set-cookie", respuesta.headers)

                cuerpo = respuesta.text
                self.assertNotIn(str(usuario_a.id_usuario), cuerpo)
                self.assertNotIn("identidad_a", cuerpo)
                self.assertNotIn(str(sesion_a.id_sesion), cuerpo)

                self.db.expire_all()
                self.db.refresh(sesion_a)
                self.assertIsNone(sesion_a.revocada_en, "El 409 no debe revocar la sesión de la cookie.")

    # ------------------------------------------------------------------
    # T13: refresh sin Bearer adopta la identidad de la cookie
    # ------------------------------------------------------------------
    def test_t13_refresh_sin_bearer_adopta_la_identidad_de_la_cookie(self) -> None:
        self.crear_usuario_test(usuario="solo_cookie", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "solo_cookie")
        cookie = self._cookie_de(login)
        sesion = self._sesion_por_cookie(cookie)
        self.assertIsNotNone(sesion)
        assert sesion is not None

        respuesta = cliente.post(
            "/api/auth/refresh",
            cookies={"refresh_token": cookie},
            headers=X_CLIENT,
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        datos = respuesta.json()
        claims = decode_access_token(datos["access_token"])
        self.assertEqual(int(claims["sub"]), sesion.id_usuario)
        self.assertEqual(str(claims["sid"]), str(sesion.id_sesion))
        self.assertEqual(datos["usuario"]["id"], sesion.id_usuario)

    # ------------------------------------------------------------------
    # T14: cookie ausente, inválida o revocada -> 401 sin crear sesión
    # ------------------------------------------------------------------
    def test_t14_refresh_con_cookie_ausente_invalida_o_revocada_responde_401(self) -> None:
        self.crear_usuario_test(usuario="cookie_mala", password=PASSWORD)
        cliente = self._cliente()

        # Ausente
        sin_cookie = cliente.post("/api/auth/refresh", headers=X_CLIENT)
        self.assertEqual(sin_cookie.status_code, 401)
        self.assertEqual(sin_cookie.json()["codigo"], "SESION_EXPIRADA")

        # Inválida (no corresponde a ninguna sesión)
        invalida = cliente.post(
            "/api/auth/refresh",
            cookies={"refresh_token": "cookie-que-no-existe"},
            headers=X_CLIENT,
        )
        self.assertEqual(invalida.status_code, 401)
        self.assertEqual(invalida.json()["codigo"], "SESION_EXPIRADA")

        # Revocada
        login = self._login(cliente, "cookie_mala")
        cookie = self._cookie_de(login)
        sesion = self._sesion_por_cookie(cookie)
        self.assertIsNotNone(sesion)
        assert sesion is not None
        sesion.revocada_en = ahora()
        self.db.commit()

        revocada = cliente.post(
            "/api/auth/refresh",
            cookies={"refresh_token": cookie},
            headers=X_CLIENT,
        )
        self.assertEqual(revocada.status_code, 401)
        self.assertEqual(revocada.json()["codigo"], "SESION_EXPIRADA")
        self.assertIn('refresh_token=""', revocada.headers.get("set-cookie", ""))

        # No se debe haber creado una sesión adicional por los intentos fallidos.
        self.db.expire_all()
        self.assertEqual(self.db.query(Sesion).filter(Sesion.id_usuario == sesion.id_usuario).count(), 1)

    # ------------------------------------------------------------------
    # T15: Bearer inválido con cookie válida -> 401 (no cae a la cookie)
    # ------------------------------------------------------------------
    def test_t15_refresh_con_bearer_invalido_responde_401(self) -> None:
        usuario = self.crear_usuario_test(usuario="bearer_malo", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "bearer_malo")
        cookie = self._cookie_de(login)
        sesion = self._sesion_por_cookie(cookie)
        self.assertIsNotNone(sesion)
        assert sesion is not None
        sid = str(sesion.id_sesion)
        iat = int(ahora().timestamp())
        exp = iat + 600

        firma_ajena = jwt.encode(
            {"sub": str(usuario.id_usuario), "sid": sid, "typ": "access", "iat": iat, "exp": exp},
            "secreto-ajeno-de-pruebas-que-no-coincide",
            algorithm=JWT_ALGORITHM,
        )
        typ_erroneo = jwt.encode(
            {"sub": str(usuario.id_usuario), "sid": sid, "typ": "refresh", "iat": iat, "exp": exp},
            settings.jwt_secret,
            algorithm=JWT_ALGORITHM,
        )
        sin_iat = jwt.encode(
            {"sub": str(usuario.id_usuario), "sid": sid, "typ": "access", "exp": exp},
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
            "typ_erroneo": typ_erroneo,
            "sin_iat": sin_iat,
            "sub_no_entero": sub_no_entero,
        }.items():
            with self.subTest(caso=nombre):
                respuesta = cliente.post(
                    "/api/auth/refresh",
                    cookies={"refresh_token": cookie},
                    headers={**X_CLIENT, "Authorization": f"Bearer {token}"},
                )
                self.assertEqual(respuesta.status_code, 401, respuesta.text)
                self.assertEqual(respuesta.json()["codigo"], "SESION_EXPIRADA")

        self.db.expire_all()
        self.db.refresh(sesion)
        self.assertIsNone(sesion.revocada_en, "Un Bearer inválido no debe revocar la cookie válida.")

    # ------------------------------------------------------------------
    # T16: logout con Bearer y cookie coincidentes revoca y borra cookie
    # ------------------------------------------------------------------
    def test_t16_logout_coincidente_revoca_sesion_y_borra_cookie(self) -> None:
        self.crear_usuario_test(usuario="logout_ok", password=PASSWORD)
        cliente = self._cliente()
        login = self._login(cliente, "logout_ok")
        cookie = self._cookie_de(login)
        token = login.json()["access_token"]
        sesion = self._sesion_por_cookie(cookie)
        self.assertIsNotNone(sesion)
        assert sesion is not None

        respuesta = cliente.post(
            "/api/auth/logout",
            cookies={"refresh_token": cookie},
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
    # T17: logout con Bearer de otra identidad revoca sólo esa sesión
    # ------------------------------------------------------------------
    def test_t17_logout_con_bearer_distinto_revoca_solo_esa_sesion(self) -> None:
        self.crear_usuario_test(usuario="logout_a", password=PASSWORD, rol="BIOQUIMICO")
        self.crear_usuario_test(usuario="logout_b", password=PASSWORD, rol="BIOQUIMICO")

        cliente_a = self._cliente()
        login_a = self._login(cliente_a, "logout_a")
        cookie_a = self._cookie_de(login_a)
        token_a = login_a.json()["access_token"]
        sesion_a = self._sesion_por_cookie(cookie_a)
        self.assertIsNotNone(sesion_a)
        assert sesion_a is not None

        cliente_b = self._cliente()
        login_b = self._login(cliente_b, "logout_b")
        cookie_b = self._cookie_de(login_b)
        token_b = login_b.json()["access_token"]
        sesion_b = self._sesion_por_cookie(cookie_b)
        self.assertIsNotNone(sesion_b)
        assert sesion_b is not None

        cliente = self._cliente()
        respuesta = cliente.post(
            "/api/auth/logout",
            cookies={"refresh_token": cookie_a},
            headers={**X_CLIENT, "Authorization": f"Bearer {token_b}"},
        )
        self.assertEqual(respuesta.status_code, 204, respuesta.text)
        # La cookie del navegador se conserva.
        self.assertNotIn('refresh_token=""', respuesta.headers.get("set-cookie", ""))

        self.db.expire_all()
        self.db.refresh(sesion_a)
        self.db.refresh(sesion_b)
        self.assertIsNone(sesion_a.revocada_en, "La sesión de la cookie no debía revocarse.")
        self.assertIsNotNone(sesion_b.revocada_en, "La sesión del Bearer debía revocarse.")

        # La cookie sigue siendo válida para refresh.
        refresco = cliente.post(
            "/api/auth/refresh",
            cookies={"refresh_token": cookie_a},
            headers=X_CLIENT,
        )
        self.assertEqual(refresco.status_code, 200, refresco.text)
        # El token de la sesión revocada ya no sirve.
        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token_b}"}).status_code,
            401,
        )
        # El token de la sesión conservada sigue sirviendo.
        self.assertEqual(
            cliente.get("/api/auth/me", headers={"Authorization": f"Bearer {token_a}"}).status_code,
            200,
        )

    # ------------------------------------------------------------------
    # T18: logout idempotente y sin 500
    # ------------------------------------------------------------------
    def test_t18_logout_idempotente_y_sin_500(self) -> None:
        cliente = self._cliente()

        # Sin cookie ni Bearer
        for _ in range(2):
            respuesta = cliente.post("/api/auth/logout", headers=X_CLIENT)
            self.assertEqual(respuesta.status_code, 204)
            self.assertEqual(respuesta.headers.get("cache-control"), "no-store")

        # Bearer inválido sin cookie
        invalido = cliente.post(
            "/api/auth/logout",
            headers={**X_CLIENT, "Authorization": "Bearer token-invalido"},
        )
        self.assertEqual(invalido.status_code, 204)

        # Cookie inválida
        cookie_invalida = cliente.post(
            "/api/auth/logout",
            cookies={"refresh_token": "no-existe"},
            headers=X_CLIENT,
        )
        self.assertEqual(cookie_invalida.status_code, 204)

        # Sin la cabecera X-LIS-Client se mantiene el 400 existente.
        sin_cabecera = cliente.post("/api/auth/logout")
        self.assertEqual(sin_cabecera.status_code, 400)
        self.assertEqual(sin_cabecera.json()["codigo"], "VALIDACION")

    # ------------------------------------------------------------------
    # T19: Cache-Control no-store sólo en las cuatro rutas de autenticación
    # ------------------------------------------------------------------
    def test_t19_cache_control_no_store_solo_en_rutas_de_autenticacion(self) -> None:
        self.crear_usuario_test(usuario="cache_usuario", password=PASSWORD)
        cliente = self._cliente()

        login = self._login(cliente, "cache_usuario")
        self.assertEqual(login.headers.get("cache-control"), "no-store")
        cookie = self._cookie_de(login)
        token = login.json()["access_token"]
        headers_auth = {"Authorization": f"Bearer {token}"}

        me = cliente.get("/api/auth/me", headers=headers_auth)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.headers.get("cache-control"), "no-store")

        refresh = cliente.post(
            "/api/auth/refresh",
            cookies={"refresh_token": cookie},
            headers={**X_CLIENT, **headers_auth},
        )
        self.assertEqual(refresh.status_code, 200)
        self.assertEqual(refresh.headers.get("cache-control"), "no-store")

        logout = cliente.post(
            "/api/auth/logout",
            cookies={"refresh_token": cookie},
            headers={**X_CLIENT, **headers_auth},
        )
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(logout.headers.get("cache-control"), "no-store")

        # Una ruta protegida distinta no debe heredar no-store.
        otro_login = self._login(self._cliente(), "cache_usuario")
        otro_token = otro_login.json()["access_token"]
        otro = cliente.get(
            "/api/catalogo/estudios",
            headers={"Authorization": f"Bearer {otro_token}"},
        )
        self.assertEqual(otro.status_code, 200, otro.text)
        self.assertNotEqual(otro.headers.get("cache-control"), "no-store")
