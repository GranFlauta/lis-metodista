"""Provisiona el rol PostgreSQL de ejecución sin exponer la identidad migradora a Uvicorn."""
from __future__ import annotations

import os
from urllib.parse import unquote, urlsplit

from psycopg import connect, sql


RUNTIME_USER = "lis_runtime"


def _puerto(url) -> int:
    return url.port or 5432


def validate_runtime_urls(runtime_url: str, migration_url: str) -> tuple[str, str, str]:
    """
    Comprueba identidad y destino compartido sin abrir conexiones.

    Fase 4 permite PostgreSQL gestionado (Supabase): el host ya no tiene que
    ser el servicio interno `db`, pero runtime y migración deben apuntar
    exactamente al mismo host, puerto, base y parámetros. Las credenciales
    siguen siendo distintas y la identidad runtime nunca puede ser la
    administrativa.
    """
    try:
        runtime = urlsplit(runtime_url)
        migration = urlsplit(migration_url)
        same_target = (
            runtime.scheme == migration.scheme == "postgresql+psycopg"
            and bool(runtime.hostname)
            and runtime.hostname == migration.hostname
            and _puerto(runtime) == _puerto(migration)
            and runtime.path == migration.path
            and bool(runtime.path and runtime.path != "/")
            and runtime.query == migration.query
        )
        valid = (
            same_target
            and runtime.username == RUNTIME_USER
            and migration.username not in (None, "", RUNTIME_USER)
            and bool(runtime.password)
            and bool(migration.password)
            and not runtime.fragment
            and not migration.fragment
        )
    except ValueError:
        valid = False
    if not valid:
        raise ValueError("Las conexiones runtime/migración no cumplen la separación de identidades y destino compartido.")
    return unquote(runtime.password or ""), unquote(migration.username or ""), runtime.path.lstrip("/")


def main() -> None:
    runtime_url = os.environ.get("DATABASE_URL", "").strip()
    migration_url = os.environ.get("MIGRATION_DATABASE_URL", "").strip()
    runtime_password, migration_user, database_name = validate_runtime_urls(runtime_url, migration_url)
    admin_dsn = migration_url.replace("postgresql+psycopg://", "postgresql://", 1)

    with connect(admin_dsn, autocommit=True) as connection:
        identity = connection.execute("SELECT current_database(), current_user").fetchone()
        if identity != (database_name, migration_user):
            raise ValueError("La identidad migradora real no coincide con la configuración validada.")
        existing = connection.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (RUNTIME_USER,)).fetchone()
        if existing:
            connection.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(RUNTIME_USER), sql.Literal(runtime_password)))
        else:
            connection.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(RUNTIME_USER), sql.Literal(runtime_password)))
        connection.execute(sql.SQL(
            "ALTER ROLE {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS"
        ).format(sql.Identifier(RUNTIME_USER)))
        connection.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
            sql.Identifier(database_name), sql.Identifier(RUNTIME_USER)))
        connection.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        connection.execute(sql.SQL("REVOKE ALL ON SCHEMA laboratorio FROM PUBLIC"))
        connection.execute(sql.SQL("GRANT USAGE ON SCHEMA laboratorio, public TO {}").format(
            sql.Identifier(RUNTIME_USER)))
        connection.execute(sql.SQL(
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA laboratorio TO {}"
        ).format(sql.Identifier(RUNTIME_USER)))
        connection.execute(sql.SQL(
            "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA laboratorio TO {}"
        ).format(sql.Identifier(RUNTIME_USER)))
        connection.execute(sql.SQL(
            "GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA laboratorio TO {}"
        ).format(sql.Identifier(RUNTIME_USER)))
        connection.execute(sql.SQL(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA laboratorio GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}"
        ).format(sql.Identifier(RUNTIME_USER)))
        connection.execute(sql.SQL(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA laboratorio GRANT USAGE, SELECT ON SEQUENCES TO {}"
        ).format(sql.Identifier(RUNTIME_USER)))
        connection.execute(sql.SQL(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA laboratorio GRANT EXECUTE ON FUNCTIONS TO {}"
        ).format(sql.Identifier(RUNTIME_USER)))

        flags = connection.execute(
            "SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname = %s", (RUNTIME_USER,)
        ).fetchone()
        if flags != (False, False, False, False, False):
            raise ValueError("La identidad runtime conserva privilegios administrativos.")
    print("RUNTIME_ROLE_OK: identidad de aplicación sin privilegios administrativos.")


if __name__ == "__main__":
    main()
