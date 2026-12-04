"""Validación sin conexiones del entorno exclusivo de pruebas."""
from __future__ import annotations

from collections.abc import Mapping
from urllib.parse import urlsplit


def validate_test_environment(env: Mapping[str, str], *, administrative: bool = False) -> str:
    """Rechaza destinos ajenos antes de importar la aplicación o construir motores."""
    if env.get("LIS_ENV") != "test":
        raise ValueError("Se requiere LIS_ENV=test para ejecutar herramientas de prueba.")
    expected = "lis_test_admin" if administrative else "lis_test_app"
    key = "TEST_ADMIN_DATABASE_URL" if administrative else "TEST_DATABASE_URL"
    url = env.get(key, "").strip()
    if not url:
        raise ValueError(f"{key} no está definida.")
    try:
        parsed = urlsplit(url)
        valid = (
            parsed.scheme == "postgresql+psycopg"
            and parsed.hostname == "db_test"
            and parsed.port in (None, 5432)
            and parsed.path == "/lis_test"
            and parsed.username == expected
            and bool(parsed.password)
            and not parsed.query and not parsed.fragment
        )
    except ValueError:
        valid = False
    if not valid:
        raise ValueError(f"{key}: destino no autorizado; se requiere la instancia aislada db_test/lis_test y su rol exclusivo.")
    if not administrative and env.get("DATABASE_URL", "").strip() != url:
        raise ValueError("DATABASE_URL y TEST_DATABASE_URL deben coincidir en la conexión de aplicación de pruebas.")
    return url


def redact_database_url(url: str) -> str:
    """Sólo metadatos seguros; nunca devuelve usuario, contraseña ni parámetros."""
    try:
        parsed = urlsplit(url)
        return f"{parsed.scheme}://{parsed.hostname}:{parsed.port or 5432}{parsed.path}"
    except ValueError:
        return "(destino inválido)"
