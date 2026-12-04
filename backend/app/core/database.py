"""
Configuración de la base de datos con SQLAlchemy (FastAPI + PostgreSQL).
Provee engine, SessionLocal, Base declarativa y dependencia get_db.

Fase 3: el pool es configurable por entorno. Variables (valores por defecto):
- DB_POOL_SIZE=5
- DB_MAX_OVERFLOW=5
- DB_POOL_RECYCLE=1800 (segundos)
- DB_CONNECT_TIMEOUT=10 (segundos para abrir una conexión)
- DB_POOL_TIMEOUT=10 (segundos de espera por una conexión libre del pool)
El pre-ping queda siempre activo para descartar conexiones muertas.

Fase 4: para PostgreSQL gestionado se puede fijar DB_SSLMODE
(por ejemplo `require` en Supabase) y DB_SEARCH_PATH. En local ambos
valores conservan el comportamiento anterior.
"""

from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

from app.core.config import Settings, settings


def construir_opciones_pool(config: Settings) -> dict[str, Any]:
    """Opciones del pool derivadas de la configuración efectiva."""
    return {
        "pool_size": config.db_pool_size,
        "max_overflow": config.db_max_overflow,
        "pool_pre_ping": True,
        "pool_recycle": config.db_pool_recycle,
        "pool_timeout": config.db_pool_timeout,
    }


def construir_connect_args(config: Settings) -> dict[str, Any]:
    """Argumentos de conexión derivados de la configuración efectiva."""
    connect_args: dict[str, Any] = {}
    if "postgresql" in config.database_url:
        connect_args["options"] = f"-csearch_path={config.db_search_path}"
        connect_args["connect_timeout"] = config.db_connect_timeout
        if config.db_sslmode:
            connect_args["sslmode"] = config.db_sslmode
    return connect_args


def crear_engine(config: Settings | None = None):
    """Crea el engine con el pool configurado (sin abrir conexiones todavía)."""
    config_efectiva = config or settings
    return create_engine(
        config_efectiva.database_url,
        echo=False,
        connect_args=construir_connect_args(config_efectiva),
        **construir_opciones_pool(config_efectiva),
    )


engine = crear_engine()

# Fábrica de sesiones
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# Base declarativa para todos los modelos ORM
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependencia FastAPI que proporciona una sesión de base de datos por petición
    y garantiza su cierre automático al finalizar.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
