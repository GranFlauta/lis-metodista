from __future__ import annotations

import os
import re
from urllib.parse import urlsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.test_safety import validate_test_environment

SSL_MODES = frozenset({"disable", "allow", "prefer", "require", "verify-ca", "verify-full"})
_SEARCH_PATH = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*$")


def docs_enabled_for_mode(enable_docs: bool, modo_produccion: bool) -> bool:
    """D35-01: la documentación requiere habilitación explícita en ambos modos."""
    return enable_docs


def normalizar_origenes(valor: str) -> tuple[str, ...]:
    """
    Convierte CORS_ALLOWED_ORIGINS en una lista de orígenes exactos.

    No se admite '*' ni rutas: el navegador envía un origen (esquema, host y
    puerto), nunca una URL completa. Un comodín abriría la frontera CSRF.
    """
    origenes: list[str] = []
    for bruto in valor.split(","):
        origen = bruto.strip().rstrip("/")
        if not origen:
            continue
        if origen == "*":
            raise ValueError("CORS_ALLOWED_ORIGINS no admite el comodín '*'.")
        partes = urlsplit(origen)
        if (
            partes.scheme not in ("http", "https")
            or not partes.netloc
            or partes.path
            or partes.query
            or partes.fragment
            or partes.username
            or partes.password
        ):
            raise ValueError(f"CORS_ALLOWED_ORIGINS contiene un origen inválido: {origen!r}.")
        # Esquema y host llegan en minúsculas desde el navegador.
        normalizado = f"{partes.scheme}://{partes.netloc.lower()}"
        if normalizado not in origenes:
            origenes.append(normalizado)
    return tuple(origenes)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "backend/.env", "../.env"), extra="ignore")

    database_url: str
    jwt_secret: str
    heartbeat_interval_seconds: int = 30
    access_token_minutes: int = 10
    modo_produccion: bool = False
    session_idle_timeout_minutes: int = 60
    session_absolute_timeout_hours: int = 24
    max_login_attempts: int = 5
    lockout_minutes: int = 15
    cookie_secure: bool = False
    enable_docs: bool = False

    # Fase 3: frontera de proxy y límites de autenticación.
    # TRUST_PROXY_HEADERS sólo debe activarse cuando la app está detrás de un
    # proxy propio que sane X-Forwarded-For.
    trust_proxy_headers: bool = False
    # Número de proxies propios entre el cliente y Uvicorn. Se usa para tomar
    # la IP real desde el extremo derecho de X-Forwarded-For.
    trusted_proxy_hops: int = 1
    # Orígenes adicionales autorizados para CORS (frontend separado del API).
    cors_allowed_origins: str = ""
    rate_limit_enabled: bool = True
    auth_login_rate_limit: int = 10
    auth_renovar_rate_limit: int = 30
    auth_rate_window_seconds: int = 60

    # Fase 3: pool de conexiones configurable (valores por defecto seguros).
    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_pool_recycle: int = 1800
    db_connect_timeout: int = 10
    db_pool_timeout: int = 10
    # Fase 4: PostgreSQL gestionado (Supabase) exige TLS y permite ajustar el
    # esquema visible. Vacío desactiva el parámetro y conserva el modo local.
    db_sslmode: str = ""
    db_search_path: str = "laboratorio,public"

    @property
    def origenes_cors(self) -> tuple[str, ...]:
        """Orígenes CORS ya normalizados y validados."""
        return normalizar_origenes(self.cors_allowed_origins)

    @model_validator(mode="after")
    def validate_jwt_secret(self) -> Settings:
        if len(self.jwt_secret) < 32 or self.jwt_secret.startswith("CAMBIAR"):
            raise ValueError(
                "JWT_SECRET inválido: debe tener al menos 32 caracteres y no comenzar con 'CAMBIAR'."
            )
        if not 1 <= self.session_idle_timeout_minutes <= 480:
            raise ValueError("SESSION_IDLE_TIMEOUT_MINUTES debe estar entre 1 y 480.")
        if not 1 <= self.session_absolute_timeout_hours <= 24:
            raise ValueError("SESSION_ABSOLUTE_TIMEOUT_HOURS debe estar entre 1 y 24.")
        if self.modo_produccion and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE debe ser true cuando MODO_PRODUCCION=true.")
        if self.auth_login_rate_limit < 1 or self.auth_renovar_rate_limit < 1:
            raise ValueError("Los límites de autenticación deben ser mayores que cero.")
        if self.auth_rate_window_seconds < 1:
            raise ValueError("AUTH_RATE_WINDOW_SECONDS debe ser mayor que cero.")
        if self.db_pool_size < 1 or self.db_max_overflow < 0:
            raise ValueError("DB_POOL_SIZE debe ser >= 1 y DB_MAX_OVERFLOW >= 0.")
        if self.db_pool_recycle < 0 or self.db_connect_timeout < 1 or self.db_pool_timeout < 1:
            raise ValueError("Los tiempos del pool de base de datos no son válidos.")
        if not 1 <= self.trusted_proxy_hops <= 10:
            raise ValueError("TRUSTED_PROXY_HOPS debe estar entre 1 y 10.")
        normalizar_origenes(self.cors_allowed_origins)
        if self.db_sslmode and self.db_sslmode not in SSL_MODES:
            raise ValueError("DB_SSLMODE no es un modo SSL válido.")
        if not _SEARCH_PATH.fullmatch(self.db_search_path):
            raise ValueError("DB_SEARCH_PATH debe ser una lista de identificadores separados por coma.")
        return self

if os.environ.get("LIS_ENV") == "test":
    bootstrap = os.environ.get("LIS_TEST_BOOTSTRAP") == "1"
    validate_test_environment(os.environ, administrative=bootstrap)
    if bootstrap and os.environ.get("DATABASE_URL") != os.environ.get("TEST_ADMIN_DATABASE_URL"):
        raise ValueError("La migración test requiere su conexión administrativa validada.")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    # En la suite de pruebas el limitador se desactiva por defecto para evitar
    # que cientos de logins de distintos módulos compartan la misma IP de
    # TestClient. Las pruebas de endurecimiento lo activan explícitamente.
    if "RATE_LIMIT_ENABLED" not in os.environ:
        settings.rate_limit_enabled = False
else:
    settings = Settings()  # type: ignore[call-arg]

