from __future__ import annotations

import os
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.test_safety import validate_test_environment


def docs_enabled_for_mode(enable_docs: bool, modo_produccion: bool) -> bool:
    """D35-01: la documentación requiere habilitación explícita en ambos modos."""
    return enable_docs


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

