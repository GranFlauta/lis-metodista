"""Bootstrap y ejecutor limitados a la instancia PostgreSQL exclusiva de test."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core.test_safety import validate_test_environment  # noqa: E402


def bootstrap() -> None:
    import psycopg
    from psycopg import sql

    application_url = validate_test_environment(os.environ)
    admin_url = validate_test_environment(os.environ, administrative=True)
    from urllib.parse import unquote, urlsplit
    app_password = unquote(urlsplit(application_url).password or "")
    with psycopg.connect(admin_url.replace("postgresql+psycopg://", "postgresql://", 1), autocommit=True) as connection:
        identity = connection.execute("SELECT current_database(), current_user").fetchone()
        if identity != ("lis_test", "lis_test_admin"):
            raise ValueError("La identidad real del destino test no coincide.")
        connection.execute("DROP SCHEMA IF EXISTS laboratorio CASCADE")
        for name in ("001_schema.sql", "002_seed_catalogo.sql"):
            connection.execute((ROOT / "db/init" / name).read_text(), prepare=False)
        existing = connection.execute("SELECT 1 FROM pg_roles WHERE rolname = 'lis_test_app'").fetchone()
        if not existing:
            connection.execute(sql.SQL("CREATE ROLE lis_test_app LOGIN PASSWORD {}").format(sql.Literal(app_password)))
        else:
            connection.execute(sql.SQL("ALTER ROLE lis_test_app PASSWORD {}").format(sql.Literal(app_password)))

    migration_env = {**os.environ, "LIS_TEST_BOOTSTRAP": "1", "DATABASE_URL": admin_url}
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=migration_env, check=True)
    with psycopg.connect(admin_url.replace("postgresql+psycopg://", "postgresql://", 1), autocommit=True) as connection:
        connection.execute("GRANT USAGE ON SCHEMA laboratorio TO lis_test_app")
        connection.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA laboratorio TO lis_test_app")
        connection.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA laboratorio TO lis_test_app")
        privileged = connection.execute("SELECT rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname = 'lis_test_app'").fetchone()
        if privileged != (False, False, False):
            raise ValueError("El rol de aplicación de test tiene privilegios administrativos.")
    print("TEST_BOOTSTRAP_OK: esquema y migraciones en db_test/lis_test; API sin privilegios administrativos.")


def main() -> None:
    validate_test_environment(os.environ)
    if len(sys.argv) > 1 and sys.argv[1] == "bootstrap":
        bootstrap()
        return
    command = [sys.executable, "-m", "unittest"]
    command.extend(sys.argv[1:] or ["discover", "-s", "tests", "-v"])
    raise SystemExit(subprocess.run(command, cwd=ROOT).returncode)


if __name__ == "__main__":
    main()
