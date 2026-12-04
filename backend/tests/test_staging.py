"""
Pruebas de staging Fase 4 (S1–S8).

S1: proxy/Uvicorn (workers, FORWARDED_ALLOW_IPS, TRUSTED_PROXY_HOPS).
S2: frontera de origen y lista CORS explícita.
S3: PostgreSQL gestionado (SSL, search_path, roles separados).
S4: init_db_cloud.sh exige confirmación y rechaza destinos locales.
S5: backup.sh --dry-run no conecta y no filtra la URL.
S6: GET /api/health/ready informa disponibilidad real sin filtrar errores.
S7: el iframe del visor usa blob y la CSP Report-Only lo permite.
S8: smoke_staging.sh --dry-run y contrato de render.yaml.

No se ejecutan comandos destructivos contra ninguna base.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from starlette.requests import Request

from app.api.deps import obtener_ip_cliente
from app.core import database
from app.core.config import Settings, normalizar_origenes, settings
from app.core.database import construir_connect_args
from app.core.provision_runtime import validate_runtime_urls
from app.main import app, origen_permitido

PASSWORD_VALIDA = "ClaveSegura123!"


def buscar(*partes: str) -> Path:
    """Localiza un archivo tanto en el repo como dentro del contenedor de test."""
    raices = (Path(__file__).resolve().parents[1], Path(__file__).resolve().parents[2])
    for raiz in raices:
        candidato = raiz.joinpath(*partes)
        if candidato.exists():
            return candidato
    raise AssertionError(f"No se encontró {'/'.join(partes)}")


def peticion(xff: str | None, peer: str = "10.0.0.9") -> Request:
    headers = [(b"x-forwarded-for", xff.encode())] if xff else []
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/",
        "query_string": b"",
        "headers": headers,
        "client": (peer, 1234),
        "server": ("testserver", 80),
        "scheme": "http",
        "root_path": "",
    })


class _SettingsAislados(unittest.TestCase):
    def setUp(self) -> None:
        self._trust = settings.trust_proxy_headers
        self._hops = settings.trusted_proxy_hops

    def tearDown(self) -> None:
        settings.trust_proxy_headers = self._trust
        settings.trusted_proxy_hops = self._hops


class TestS1ProxyYUvicorn(_SettingsAislados):
    def test_dockerfile_no_fija_comodin_y_no_migra_al_arrancar(self) -> None:
        contenido = buscar("Dockerfile").read_text()
        self.assertIn('${FORWARDED_ALLOW_IPS:-127.0.0.1}', contenido)
        self.assertIn('${WEB_CONCURRENCY:-1}', contenido)
        self.assertNotIn("--forwarded-allow-ips=*", contenido)
        self.assertNotIn("alembic upgrade head", contenido)
        self.assertNotIn("provision_runtime", contenido)

        release = buscar("scripts", "release.sh").read_text()
        self.assertIn("alembic upgrade head", release)
        self.assertIn("provision_runtime", release)

    def test_xff_toma_la_entrada_del_proxy_propio(self) -> None:
        settings.trust_proxy_headers = True

        settings.trusted_proxy_hops = 1
        self.assertEqual(
            obtener_ip_cliente(peticion("198.51.100.7, 10.0.0.2")),
            "10.0.0.2",
        )

        settings.trusted_proxy_hops = 2
        self.assertEqual(
            obtener_ip_cliente(peticion("198.51.100.7, 10.0.0.2")),
            "198.51.100.7",
        )

        settings.trust_proxy_headers = False
        self.assertEqual(
            obtener_ip_cliente(peticion("198.51.100.7, 10.0.0.2")),
            "10.0.0.9",
        )


class TestS2OrigenCors(unittest.TestCase):
    def test_solo_origenes_exactos_y_sin_comodin(self) -> None:
        self.assertEqual(
            normalizar_origenes("https://web.example.com/, http://localhost:5173"),
            ("https://web.example.com", "http://localhost:5173"),
        )
        for invalido in ("*", "https://web.example.com/ruta", "ftp://web.example.com"):
            with self.subTest(invalido=invalido):
                with self.assertRaises(ValueError):
                    normalizar_origenes(invalido)

        permitidos = ("https://web.example.com",)
        self.assertTrue(origen_permitido("https://api.example.com", "api.example.com", permitidos))
        self.assertTrue(origen_permitido("https://web.example.com", "api.example.com", permitidos))
        self.assertFalse(origen_permitido("https://malo.example.com", "api.example.com", permitidos))
        self.assertFalse(origen_permitido("https://malo.example.com", "api.example.com"))

    def test_mutacion_cross_origin_sigue_rechazada(self) -> None:
        with TestClient(app) as cliente:
            externo = cliente.post(
                "/api/auth/login",
                headers={"Origin": "https://externo.invalid"},
                json={},
            )
            self.assertEqual(externo.status_code, 403, externo.text)

            mismo = cliente.post(
                "/api/auth/login",
                headers={"Origin": "http://testserver"},
                json={},
            )
            self.assertEqual(mismo.status_code, 400, mismo.text)


class TestS3PostgresGestionado(unittest.TestCase):
    def test_ssl_y_search_path_configurables(self) -> None:
        with patch.dict(
            os.environ,
            {"DB_SSLMODE": "require", "DB_SEARCH_PATH": "laboratorio,public"},
            clear=False,
        ):
            config = Settings(_env_file=None)  # type: ignore[call-arg]
            argumentos = construir_connect_args(config)
            self.assertEqual(argumentos["sslmode"], "require")
            self.assertEqual(argumentos["options"], "-csearch_path=laboratorio,public")

    def test_rechaza_ssl_o_search_path_inseguros(self) -> None:
        for variable, valor in (
            ("DB_SSLMODE", "inventado"),
            ("DB_SEARCH_PATH", "laboratorio,public;DROP SCHEMA public"),
        ):
            with self.subTest(variable=variable):
                with patch.dict(os.environ, {variable: valor}, clear=False):
                    with self.assertRaises(ValueError):
                        Settings(_env_file=None)  # type: ignore[call-arg]

    def test_roles_separados_en_host_gestionado(self) -> None:
        runtime = (
            "postgresql+psycopg://lis_runtime:runtime_ficticio"
            "@aws-0.example.supabase.com:5432/postgres?sslmode=require"
        )
        migration = (
            "postgresql+psycopg://postgres:admin_ficticio"
            "@aws-0.example.supabase.com:5432/postgres?sslmode=require"
        )
        password, admin, database_name = validate_runtime_urls(runtime, migration)
        self.assertEqual((password, admin, database_name), ("runtime_ficticio", "postgres", "postgres"))

        for invalido in (
            runtime.replace("aws-0.example.supabase.com", "otro.example.com"),
            migration.replace("sslmode=require", "sslmode=disable"),
            migration.replace("/postgres", "/otra"),
        ):
            with self.subTest(invalido=invalido):
                with self.assertRaises(ValueError):
                    validate_runtime_urls(runtime, invalido)


class TestS4InitCloud(unittest.TestCase):
    def _ejecutar(self, url: str, confirmacion: str | None, entorno_extra: dict | None = None):
        entorno = {**os.environ}
        for clave in ("LIS_ENV", "LIS_TEST_BOOTSTRAP", "CONFIRMAR_INIT_CLOUD"):
            entorno.pop(clave, None)
        entorno["DATABASE_URL"] = url
        if confirmacion is not None:
            entorno["CONFIRMAR_INIT_CLOUD"] = confirmacion
        entorno.update(entorno_extra or {})
        return subprocess.run(
            ["sh", str(buscar("scripts", "init_db_cloud.sh"))],
            capture_output=True,
            text=True,
            env=entorno,
            timeout=30,
        )

    def test_exige_confirmacion_exacta_sin_conectar(self) -> None:
        url = "postgresql://admin:secreto_ficticio@cloud.example.com:5432/lis_staging?sslmode=require"

        sin_confirmar = self._ejecutar(url, None)
        self.assertNotEqual(sin_confirmar.returncode, 0)
        self.assertIn("confirmación", sin_confirmar.stderr.lower())
        self.assertNotIn("secreto_ficticio", sin_confirmar.stdout + sin_confirmar.stderr)

        incorrecta = self._ejecutar(url, "otra_base")
        self.assertNotEqual(incorrecta.returncode, 0)
        self.assertIn("no coincide", incorrecta.stderr)
        self.assertNotIn("secreto_ficticio", incorrecta.stdout + incorrecta.stderr)

    def test_rechaza_destinos_locales(self) -> None:
        resultado = self._ejecutar("postgresql://admin:secreto_ficticio@db:5432/lis", "lis")
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("Destino local rechazado", resultado.stderr)
        self.assertNotIn("secreto_ficticio", resultado.stdout + resultado.stderr)


class TestS5Backup(unittest.TestCase):
    def _ejecutar(self, argumentos: list[str], entorno: dict):
        limpio = {**os.environ}
        for clave in ("BACKUP_DATABASE_URL", "PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD"):
            limpio.pop(clave, None)
        limpio.update(entorno)
        return subprocess.run(
            ["sh", str(buscar("scripts", "backup.sh")), *argumentos],
            capture_output=True,
            text=True,
            env=limpio,
            timeout=30,
        )

    def test_dry_run_no_conecta_ni_filtra_la_url(self) -> None:
        with tempfile.TemporaryDirectory() as destino:
            resultado = self._ejecutar(
                ["--dry-run"],
                {
                    "BACKUP_DATABASE_URL": (
                        "postgresql://respaldo:clave_ficticia@cloud.example.com:5432/postgres"
                        "?sslmode=require"
                    ),
                    "BACKUP_DIR": destino,
                    "BACKUP_RETENTION_DAYS": "7",
                },
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertIn("DRY-RUN", resultado.stdout)
            self.assertIn("retencion=7d", resultado.stdout)
            self.assertNotIn("clave_ficticia", resultado.stdout + resultado.stderr)
            self.assertEqual(list(Path(destino).iterdir()), [])

    def test_sin_fuente_falla_antes_de_tocar_disco(self) -> None:
        resultado = self._ejecutar([], {})
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("Falta BACKUP_DATABASE_URL", resultado.stderr)


class TestS6HealthReady(unittest.TestCase):
    def test_ready_consulta_la_base_y_no_filtra_errores(self) -> None:
        with TestClient(app) as cliente:
            listo = cliente.get("/api/health/ready")
            self.assertEqual(listo.status_code, 200, listo.text)
            self.assertEqual(listo.json(), {"status": "ready", "database": "ok"})
            self.assertEqual(listo.headers.get("cache-control"), "no-store")

            with patch.object(database.engine, "connect", side_effect=SQLAlchemyError("caido")):
                caido = cliente.get("/api/health/ready")
            self.assertEqual(caido.status_code, 503, caido.text)
            self.assertEqual(caido.json(), {"status": "not_ready", "database": "unavailable"})
            self.assertNotIn("caido", caido.text)


class TestS7FramesCsp(unittest.TestCase):
    def test_csp_report_only_permite_blob_del_visor(self) -> None:
        contenido = buscar("frontend", "Caddyfile").read_text()
        self.assertIn("Content-Security-Policy-Report-Only", contenido)
        self.assertIn("frame-src 'self' blob:", contenido)
        self.assertIn("object-src 'self' blob:", contenido)
        self.assertIn("frame-ancestors 'none'", contenido)
        self.assertNotRegex(contenido, r"(?m)^\s*Content-Security-Policy\s+\"")

        # No hay iframe directo contra /api: se descarga el PDF y se muestra
        # con una URL blob. Por eso el X-Frame-Options de la API sigue DENY.
        main = buscar("app", "main.py").read_text()
        self.assertIn('response.headers["X-Frame-Options"] = "DENY"', main)


class TestS8SmokeYRender(unittest.TestCase):
    def test_smoke_dry_run_no_usa_red(self) -> None:
        entorno = {**os.environ}
        entorno.pop("STAGING_BASE_URL", None)
        entorno.pop("STAGING_ORIGIN", None)
        entorno["STAGING_WEB_URL"] = "https://lis-web-staging.onrender.com/"
        resultado = subprocess.run(
            ["sh", str(buscar("scripts", "smoke_staging.sh")), "--dry-run"],
            capture_output=True,
            text=True,
            env=entorno,
            timeout=30,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("DRY-RUN sin red", resultado.stdout)
        # El API y el frontend estático son servicios distintos en Render.
        self.assertIn("https://lis-web-staging.onrender.com/", resultado.stdout)
        self.assertIn("GET /api/health/ready", resultado.stdout)

    def test_render_yaml_declara_salud_release_y_ssl(self) -> None:
        blueprint = yaml.safe_load(buscar("render.yaml").read_text())
        servicios = {servicio["name"]: servicio for servicio in blueprint["services"]}
        api = servicios["lis-api-staging"]
        self.assertEqual(api["healthCheckPath"], "/api/health/ready")
        self.assertEqual(api["preDeployCommand"], "sh scripts/release.sh")
        self.assertEqual(api["dockerfilePath"], "./backend/Dockerfile")
        variables = {item["key"]: item.get("value") for item in api["envVars"]}
        self.assertEqual(variables["WEB_CONCURRENCY"], "1")
        self.assertEqual(variables["DB_SSLMODE"], "require")
        self.assertEqual(variables["TRUSTED_PROXY_HOPS"], "1")

        web = servicios["lis-web-staging"]
        self.assertEqual(web["runtime"], "static")
        claves_web = {item["key"] for item in web["envVars"]}
        self.assertIn("VITE_API_BASE_URL", claves_web)
