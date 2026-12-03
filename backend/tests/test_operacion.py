"""Contratos HTTP operativos, sin datos clínicos ni conexión PostgreSQL."""
import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class TestOperacionHTTP(unittest.TestCase):
    def test_documentacion_requiere_habilitacion_explicita_en_ambos_modos(self):
        # Cada arranque carga su propia configuración y aplicación; no recarga
        # módulos globales usados por las otras pruebas de integración.
        codigo = """
import json
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app) as client:
    print(json.dumps([client.get(path).status_code for path in ('/docs', '/openapi.json')]))
"""
        for produccion in (False, True):
            for habilitada in (False, True):
                with self.subTest(produccion=produccion, habilitada=habilitada):
                    entorno = {
                        **os.environ,
                        "MODO_PRODUCCION": str(produccion).lower(),
                        "COOKIE_SECURE": "true",
                        "ENABLE_DOCS": str(habilitada).lower(),
                    }
                    resultado = subprocess.run(
                        [sys.executable, "-c", codigo], env=entorno,
                        capture_output=True, text=True, check=True, timeout=30,
                    )
                    esperado = 200 if habilitada else 404
                    self.assertEqual(json.loads(resultado.stdout), [esperado, esperado])

    def test_health_es_vitalidad_y_no_abre_conexion_bd(self):
        with patch("app.core.database.engine.connect", side_effect=AssertionError("No conectar")):
            with TestClient(app) as client:
                for ruta in ("/health", "/api/health"):
                    with self.subTest(ruta=ruta):
                        respuesta = client.get(ruta)
                        self.assertEqual(respuesta.status_code, 200)
                        self.assertEqual(respuesta.json(), {"status": "ok"})

    def test_timing_en_exito_rechazo_auth_y_origen(self):
        with TestClient(app) as client:
            respuestas = (
                (client.get("/api/health"), 200, {"total"}),
                (client.get("/api/auth/me"), 401, {"auth", "total"}),
                (client.post("/api/auth/login", headers={"Origin": "https://externo.invalid"}),
                 403, {"total"}),
            )
        for respuesta, estado, fases in respuestas:
            with self.subTest(estado=estado):
                self.assertEqual(respuesta.status_code, estado)
                cabecera = respuesta.headers["server-timing"]
                mediciones = {}
                for parte in cabecera.split(", "):
                    self.assertRegex(parte, r"^[a-z]+;dur=\d+\.\d+$")
                    nombre, duracion = parte.split(";dur=")
                    self.assertNotIn(nombre, mediciones)
                    mediciones[nombre] = duracion
                self.assertEqual(set(mediciones), fases)

    def test_origen_local_y_cliente_sin_origin_llegan_a_validacion(self):
        with TestClient(app) as client:
            for cabeceras in ({}, {"Origin": "http://testserver"}):
                with self.subTest(origin=cabeceras.get("Origin")):
                    respuesta = client.post("/api/auth/login", json={}, headers=cabeceras)
                    self.assertEqual(respuesta.status_code, 400, respuesta.text)
                    self.assertIn("total;dur=", respuesta.headers["server-timing"])
