#!/bin/sh
# Inicializa desde cero un PostgreSQL gestionado (Supabase) usando DATABASE_URL.
#
# El mismo procedimiento que usa el bootstrap de pruebas:
#   1) db/init/001_schema.sql
#   2) db/init/002_seed_catalogo.sql
#   3) alembic upgrade head
#
# DATABASE_URL debe ser la conexión ADMINISTRADORA temporal para esta carga
# inicial. Después del despliegue, la API usa una URL con el rol lis_runtime.
#
# Confirmación obligatoria: CONFIRMAR_INIT_CLOUD=<nombre_de_la_base>
# o --confirmar <nombre_de_la_base>. Sin coincidencia exacta no se conecta.
# Si el esquema ya tiene tablas, aborta; --recrear lo elimina explícitamente.
# Los destinos locales (db, db_test, localhost, base `lis`) sólo se permiten
# con LIS_ENV=test, para validar el procedimiento sin tocar datos reales.
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
CONFIRMAR="${CONFIRMAR_INIT_CLOUD:-}"
RECREAR=0

for argumento in "$@"; do
    case "$argumento" in
        --confirmar)
            echo "[init-db] Use --confirmar=<nombre> o CONFIRMAR_INIT_CLOUD." >&2
            exit 2
            ;;
        --confirmar=*)
            CONFIRMAR="${argumento#--confirmar=}"
            ;;
        --recrear)
            RECREAR=1
            ;;
        -h|--help)
            echo "Uso: CONFIRMAR_INIT_CLOUD=<db> sh scripts/init_db_cloud.sh [--recrear]"
            exit 0
            ;;
        *)
            echo "[init-db] Argumento no reconocido: $argumento" >&2
            exit 2
            ;;
    esac
done

: "${DATABASE_URL:?Falta DATABASE_URL con la conexión administradora.}"
case "$DATABASE_URL" in
    postgresql://*|postgresql+psycopg://*) ;;
    *)
        echo "[init-db] DATABASE_URL debe ser postgresql:// o postgresql+psycopg://." >&2
        exit 2
        ;;
esac

export CONFIRMAR INIT_DB_RECREAR="$RECREAR" INIT_DB_ROOT="$ROOT"
python - <<'PY'
import os
import sys
from urllib.parse import urlsplit

import psycopg

url = os.environ["DATABASE_URL"].strip()
confirmacion = os.environ.get("CONFIRMAR", "").strip()
recrear = os.environ.get("INIT_DB_RECREAR") == "1"
root = os.environ["INIT_DB_ROOT"]

try:
    partes = urlsplit(url)
    base = partes.path.lstrip("/")
except ValueError:
    raise SystemExit("[init-db] DATABASE_URL no es una URL válida.")

if not base or "/" in base or not partes.hostname:
    raise SystemExit("[init-db] DATABASE_URL debe incluir host y nombre de base.")
if partes.fragment:
    raise SystemExit("[init-db] DATABASE_URL no debe incluir fragmentos.")
if not confirmacion:
    raise SystemExit(
        "[init-db] Falta confirmación: use CONFIRMAR_INIT_CLOUD=<nombre de la base> "
        "o --confirmar=<nombre>."
    )
if confirmacion != base:
    raise SystemExit("[init-db] La confirmación no coincide con el nombre de la base.")

entorno = os.environ.get("LIS_ENV", "")
if entorno != "test":
    if partes.hostname in ("db", "db_test", "localhost", "127.0.0.1", "::1"):
        raise SystemExit("[init-db] Destino local rechazado; este script es para la nube.")
    if base in ("lis", "lis_test"):
        raise SystemExit("[init-db] Base local/de pruebas rechazada fuera de LIS_ENV=test.")

dsn = url.replace("postgresql+psycopg://", "postgresql://", 1)
sql_dir = os.path.join(root, "db", "init")
archivos = [os.path.join(sql_dir, "001_schema.sql"), os.path.join(sql_dir, "002_seed_catalogo.sql")]
for archivo in archivos:
    if not os.path.isfile(archivo):
        raise SystemExit(f"[init-db] Falta el SQL requerido: {archivo}")

with psycopg.connect(dsn, autocommit=True) as conexion:
    identidad = conexion.execute("SELECT current_database(), current_user").fetchone()
    if identidad[0] != base:
        raise SystemExit("[init-db] La base real no coincide con DATABASE_URL.")
    existentes = conexion.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'laboratorio'"
    ).fetchone()[0]
    if existentes and not recrear:
        raise SystemExit(
            "[init-db] El esquema laboratorio ya tiene tablas. Use --recrear sólo si "
            "confirma que puede eliminar su contenido."
        )
    if existentes:
        conexion.execute("DROP SCHEMA laboratorio CASCADE")
        print("[init-db] Esquema laboratorio eliminado por --recrear.")
    for archivo in archivos:
        conexion.execute(open(archivo, encoding="utf-8").read(), prepare=False)
        print(f"[init-db] Aplicado {os.path.basename(archivo)}")
    print(f"[init-db] INIT_CLOUD_SCHEMA_OK base={base} usuario={identidad[1]}")
PY

if [ -f "$ROOT/backend/alembic.ini" ]; then
    APP_DIR="$ROOT/backend"
elif [ -f "$ROOT/alembic.ini" ]; then
    APP_DIR="$ROOT"
else
    echo "[init-db] No se encontró alembic.ini." >&2
    exit 2
fi

# Alembic importa app.core.config y exige un JWT_SECRET válido aunque la
# migración no lo use. Sólo para este proceso: no se persiste ni se imprime.
if [ -z "${JWT_SECRET:-}" ]; then
    JWT_SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')
    export JWT_SECRET
    echo "[init-db] JWT_SECRET no definido; se usa uno efímero sólo para Alembic."
fi

# En la validación con la BD aislada, Alembic debe usar la conexión admin de
# test exactamente como lo hace scripts/test_runtime.py.
if [ "${LIS_ENV:-}" = "test" ]; then
    LIS_TEST_BOOTSTRAP=1
    export LIS_TEST_BOOTSTRAP
fi
export DATABASE_URL MIGRATION_DATABASE_URL="$DATABASE_URL"
cd "$APP_DIR"
alembic upgrade head

cd "$ROOT"
python - <<'PY'
import os
from urllib.parse import urlsplit

import psycopg

url = os.environ["DATABASE_URL"]
dsn = url.replace("postgresql+psycopg://", "postgresql://", 1)
with psycopg.connect(dsn, autocommit=True) as conexion:
    tablas = conexion.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'laboratorio'"
    ).fetchone()[0]
    version = conexion.execute(
        "SELECT version_num FROM laboratorio.alembic_version"
    ).fetchone()
if tablas < 1 or not version:
    raise SystemExit("[init-db] Verificación final fallida: esquema o versión incompletos.")
print(f"[init-db] INIT_CLOUD_OK tablas={tablas} version={version[0]}")
PY
