"""
Pruebas de endurecimiento de Fase 3 (R1–R7 y Caddyfile estático).

Cubren:
- R1/R2: límite en memoria por IP en login (10/min) y renovar (30/min).
- R3: confianza selectiva en X-Forwarded-For.
- R4: cabeceras de seguridad en respuestas /api (200/401/404/422).
- R5: /health y descarga de PDF siguen funcionando.
- R6: crear_admin.py no acepta la clave por argv, exige 12 caracteres,
      no la imprime y revoca sesiones al actualizar.
- R7: el pool de BD toma los valores de las variables de entorno.
- Caddyfile: CSP en modo Report-Only.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.config import Settings, settings
from app.core.database import construir_connect_args, construir_opciones_pool, crear_engine
from app.core.rate_limit import reiniciar_limitadores
from app.main import app
from app.models.patient import Paciente
from app.models.session import Sesion
from tests.base import IntegrationTestCase

PASSWORD_VALIDA = "ClaveSegura123!"
CABECERAS_SEGURIDAD = {
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
}


class _BaseEndurecimiento(IntegrationTestCase):
    """Activa explícitamente el limitador y restaura el estado al terminar."""

    def setUp(self) -> None:
        super().setUp()
        self._rate_limit_previo = settings.rate_limit_enabled
        self._trust_proxy_previo = settings.trust_proxy_headers
        settings.rate_limit_enabled = True
        settings.trust_proxy_headers = False
        reiniciar_limitadores()

    def tearDown(self) -> None:
        settings.rate_limit_enabled = self._rate_limit_previo
        settings.trust_proxy_headers = self._trust_proxy_previo
        reiniciar_limitadores()
        super().tearDown()

    def _login(self, cliente: TestClient, usuario: str, password: str, headers: dict | None = None):
        return cliente.post(
            "/api/auth/login",
            json={"usuario": usuario, "password": password},
            headers=headers,
        )


class TestLimiteAutenticacion(_BaseEndurecimiento):
    def test_r1_login_limita_por_ip_y_no_afecta_a_otra_ip(self) -> None:
        # 10 intentos permitidos desde la misma IP; el 11.º se rechaza.
        for i in range(10):
            respuesta = self._login(self.client, f"inexistente_{i}", "ClaveIncorrecta123!")
            self.assertEqual(respuesta.status_code, 401, respuesta.text)

        bloqueada = self._login(self.client, "inexistente_11", "ClaveIncorrecta123!")
        self.assertEqual(bloqueada.status_code, 429, bloqueada.text)
        self.assertEqual(bloqueada.json()["codigo"], "DEMASIADAS_PETICIONES")
        self.assertTrue(bloqueada.headers["retry-after"].isdigit())
        self.assertEqual(bloqueada.headers["cache-control"], "no-store")

        # Otra IP conserva su propia ventana.
        otro_cliente = TestClient(app, client=("198.51.100.23", 50000))
        otra_ip = self._login(otro_cliente, "inexistente_otra", "ClaveIncorrecta123!")
        self.assertEqual(otra_ip.status_code, 401, otra_ip.text)

    def test_r2_renovar_limita_a_treinta_por_minuto(self) -> None:
        self.crear_usuario_test(usuario="renovador", password=PASSWORD_VALIDA)
        login = self._login(self.client, "renovador", PASSWORD_VALIDA)
        self.assertEqual(login.status_code, 200, login.text)
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "X-LIS-Client": "web"}

        for _ in range(30):
            respuesta = self.client.post("/api/auth/renovar", headers=headers)
            self.assertEqual(respuesta.status_code, 200, respuesta.text)

        bloqueada = self.client.post("/api/auth/renovar", headers=headers)
        self.assertEqual(bloqueada.status_code, 429, bloqueada.text)
        self.assertEqual(bloqueada.json()["codigo"], "DEMASIADAS_PETICIONES")
        self.assertTrue(bloqueada.headers["retry-after"].isdigit())
        self.assertEqual(bloqueada.headers["cache-control"], "no-store")

    def test_r3_x_forwarded_for_solo_se_confia_si_esta_habilitado(self) -> None:
        # Desactivado: cabeceras distintas no crean ventanas distintas.
        settings.trust_proxy_headers = False
        for i in range(10):
            respuesta = self._login(
                self.client,
                f"xff_off_{i}",
                "ClaveIncorrecta123!",
                headers={"X-Forwarded-For": f"203.0.113.{i}"},
            )
            self.assertEqual(respuesta.status_code, 401, respuesta.text)
        bloqueada = self._login(
            self.client,
            "xff_off_11",
            "ClaveIncorrecta123!",
            headers={"X-Forwarded-For": "203.0.113.99"},
        )
        self.assertEqual(bloqueada.status_code, 429, bloqueada.text)

        # Activado: cada X-Forwarded-For tiene su propia ventana.
        settings.trust_proxy_headers = True
        reiniciar_limitadores()
        for i in range(10):
            respuesta = self._login(
                self.client,
                f"xff_on_{i}",
                "ClaveIncorrecta123!",
                headers={"X-Forwarded-For": "203.0.113.10"},
            )
            self.assertEqual(respuesta.status_code, 401, respuesta.text)
        otra = self._login(
            self.client,
            "xff_on_otra",
            "ClaveIncorrecta123!",
            headers={"X-Forwarded-For": "203.0.113.11"},
        )
        self.assertEqual(otra.status_code, 401, otra.text)


class TestCabecerasSeguridad(_BaseEndurecimiento):
    def _assert_cabeceras(self, respuesta) -> None:
        for nombre, valor in CABECERAS_SEGURIDAD.items():
            self.assertEqual(respuesta.headers.get(nombre), valor, f"{nombre}: {respuesta.text}")

    def test_r4_cabeceras_en_200_401_404_y_422(self) -> None:
        self.crear_usuario_test(usuario="cabeceras", password=PASSWORD_VALIDA)
        login = self._login(self.client, "cabeceras", PASSWORD_VALIDA)
        self.assertEqual(login.status_code, 200, login.text)
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        ok = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(ok.status_code, 200, ok.text)
        self._assert_cabeceras(ok)

        no_autorizado = self.client.get("/api/auth/me")
        self.assertEqual(no_autorizado.status_code, 401, no_autorizado.text)
        self._assert_cabeceras(no_autorizado)

        no_encontrado = self.client.get("/api/ruta-inexistente")
        self.assertEqual(no_encontrado.status_code, 404, no_encontrado.text)
        self._assert_cabeceras(no_encontrado)

        # password_nueva pasa la validación de esquema (min_length=10) pero
        # incumple la política clínica por contener el nombre de usuario.
        debil = self.client.post(
            "/api/auth/cambiar-password",
            headers=headers,
            json={
                "password_actual": PASSWORD_VALIDA,
                "password_nueva": "cabeceras1234",
            },
        )
        self.assertEqual(debil.status_code, 422, debil.text)
        self._assert_cabeceras(debil)

    def test_r5_health_y_descarga_de_informe_siguen_funcionando(self) -> None:
        salud = self.client.get("/health")
        self.assertEqual(salud.status_code, 200, salud.text)
        self.assertEqual(salud.json(), {"status": "ok"})

        salud_api = self.client.get("/api/health")
        self.assertEqual(salud_api.status_code, 200, salud_api.text)
        self._assert_cabeceras(salud_api)

        bio = self.crear_usuario_test(
            usuario="bioq_endurecer",
            password="PasswordBio123!",
            rol="BIOQUIMICO",
            ci="8400001",
        )
        login = self._login(self.client, "bioq_endurecer", "PasswordBio123!")
        self.assertEqual(login.status_code, 200, login.text)
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "X-LIS-Client": "web"}

        paciente = Paciente(
            ci="9400001",
            nombres="Ana",
            apellido_paterno="Prueba",
            sexo="F",
            creado_por=bio.id_usuario,
        )
        self.db.add(paciente)
        self.db.commit()

        orden = self.client.post(
            "/api/ordenes",
            headers=headers,
            json={
                "id_paciente": paciente.id_paciente,
                "estudios": [{"codigo": "ELECTROLITOS"}],
                "edad_anios": 28,
                "edad_meses": 0,
            },
        )
        self.assertEqual(orden.status_code, 201, orden.text)
        id_orden = orden.json()["orden"]["id"]

        guardado = self.client.put(
            f"/api/ordenes/{id_orden}/resultados",
            headers=headers,
            json={
                "valores": {
                    "SODIO": "140",
                    "POTASIO": "4.2",
                    "CLORO": "102",
                    "CALCIO": "9.5",
                    "MAGNESIO": "2.1",
                    "FOSFORO": "3.8",
                },
                "observaciones_orden": "Informe de prueba de endurecimiento.",
            },
        )
        self.assertEqual(guardado.status_code, 200, guardado.text)

        publicada = self.client.post(f"/api/ordenes/{id_orden}/publicar", headers=headers)
        self.assertEqual(publicada.status_code, 201, publicada.text)
        folio = publicada.json()["folio"]

        pdf = self.client.get(f"/api/informes/{folio}/pdf", headers=headers)
        self.assertEqual(pdf.status_code, 200, pdf.text)
        self.assertEqual(pdf.headers.get("content-type"), "application/pdf")
        self.assertGreater(len(pdf.content), 1000)
        self._assert_cabeceras(pdf)


class TestCrearAdmin(_BaseEndurecimiento):
    @staticmethod
    def _ruta_script() -> Path:
        # En el contenedor de test: /srv/scripts/crear_admin.py.
        # En desarrollo: <repo>/scripts/crear_admin.py.
        for base in (Path(__file__).resolve().parents[1], Path(__file__).resolve().parents[2]):
            candidato = base / "scripts" / "crear_admin.py"
            if candidato.exists():
                return candidato
        raise AssertionError("No se encontró scripts/crear_admin.py")

    def _ejecutar(self, argumentos: list[str], password: str | None) -> subprocess.CompletedProcess:
        entorno = dict(os.environ)
        entorno.pop("LIS_ADMIN_PASSWORD", None)
        if password is not None:
            entorno["LIS_ADMIN_PASSWORD"] = password
        return subprocess.run(
            [sys.executable, str(self._ruta_script()), *argumentos],
            capture_output=True,
            text=True,
            env=entorno,
            timeout=120,
        )

    def test_r6_crear_admin_endurecido(self) -> None:
        # Contraseña corta: rechazo sin exponerla.
        corta = "corta"
        resultado_corta = self._ejecutar(["--usuario", "admin_cli"], corta)
        self.assertNotEqual(resultado_corta.returncode, 0)
        self.assertIn("12", resultado_corta.stderr)
        self.assertNotIn(corta, resultado_corta.stdout + resultado_corta.stderr)

        # Contraseña por argv: rechazo genérico, sin volcar el valor.
        secreta_argv = "SecretoPorArgv123!"
        resultado_argv = self._ejecutar(
            ["--usuario", "admin_cli", "--password", secreta_argv],
            None,
        )
        self.assertNotEqual(resultado_argv.returncode, 0)
        self.assertNotIn(secreta_argv, resultado_argv.stdout + resultado_argv.stderr)

        # Actualización válida: no imprime la clave y revoca sesiones previas.
        admin = self.crear_usuario_test(usuario="admin_cli", password="ClaveVieja123!", rol="ADMIN")
        login = self._login(self.client, "admin_cli", "ClaveVieja123!")
        self.assertEqual(login.status_code, 200, login.text)
        sesiones_antes = self.db.query(Sesion).filter(Sesion.id_usuario == admin.id_usuario).all()
        self.assertTrue(sesiones_antes)
        self.assertTrue(all(s.revocada_en is None for s in sesiones_antes))

        nueva = "ClaveNuevaLarga123!"
        resultado_ok = self._ejecutar(["--usuario", "admin_cli"], nueva)
        self.assertEqual(resultado_ok.returncode, 0, resultado_ok.stderr)
        self.assertNotIn(nueva, resultado_ok.stdout + resultado_ok.stderr)

        self.db.expire_all()
        sesiones_despues = self.db.query(Sesion).filter(Sesion.id_usuario == admin.id_usuario).all()
        self.assertTrue(sesiones_despues)
        self.assertTrue(all(s.revocada_en is not None for s in sesiones_despues))


class TestPoolConfigurable(unittest.TestCase):
    def test_r7_pool_toma_valores_de_entorno(self) -> None:
        variables = {
            "DB_POOL_SIZE": "7",
            "DB_MAX_OVERFLOW": "3",
            "DB_POOL_RECYCLE": "99",
            "DB_CONNECT_TIMEOUT": "4",
            "DB_POOL_TIMEOUT": "6",
        }
        with patch.dict(os.environ, variables, clear=False):
            config = Settings(_env_file=None)  # type: ignore[call-arg]
            self.assertEqual(config.db_pool_size, 7)
            self.assertEqual(config.db_max_overflow, 3)
            self.assertEqual(config.db_pool_recycle, 99)
            self.assertEqual(config.db_connect_timeout, 4)
            self.assertEqual(config.db_pool_timeout, 6)

            opciones = construir_opciones_pool(config)
            self.assertEqual(opciones["pool_size"], 7)
            self.assertEqual(opciones["max_overflow"], 3)
            self.assertEqual(opciones["pool_recycle"], 99)
            self.assertEqual(opciones["pool_timeout"], 6)
            self.assertTrue(opciones["pool_pre_ping"])
            self.assertEqual(construir_connect_args(config)["connect_timeout"], 4)

            engine = crear_engine(config)
            try:
                self.assertEqual(engine.pool._pool.maxsize, 7)
                self.assertEqual(engine.pool._max_overflow, 3)
                self.assertEqual(engine.pool._recycle, 99)
                self.assertEqual(engine.pool._timeout, 6)
                self.assertTrue(engine.pool._pre_ping)
            finally:
                engine.dispose()


class TestCaddyfile(unittest.TestCase):
    @staticmethod
    def _ruta_caddyfile() -> Path:
        for base in (Path(__file__).resolve().parents[1], Path(__file__).resolve().parents[2]):
            candidato = base / "frontend" / "Caddyfile"
            if candidato.exists():
                return candidato
        raise AssertionError("No se encontró frontend/Caddyfile")

    def test_caddyfile_tiene_csp_report_only_y_cabeceras(self) -> None:
        contenido = self._ruta_caddyfile().read_text()
        self.assertRegex(contenido, r"Content-Security-Policy-Report-Only\s+\"")
        self.assertNotRegex(contenido, r"(?m)^\s*Content-Security-Policy\s+\"")
        self.assertIn("default-src 'self'", contenido)
        self.assertIn("img-src 'self' data: blob:", contenido)
        self.assertIn("style-src 'self' 'unsafe-inline'", contenido)
        self.assertIn("frame-ancestors 'none'", contenido)
        self.assertRegex(contenido, r"X-Content-Type-Options\s+nosniff")
        self.assertRegex(contenido, r"Referrer-Policy\s+no-referrer")
