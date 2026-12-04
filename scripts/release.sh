#!/bin/sh
# Paso de despliegue explícito: aplica migraciones y provisiona el rol runtime.
# NO se ejecuta al arrancar Uvicorn; el contenedor sólo sirve la API.
# Requiere DATABASE_URL (rol lis_runtime) y MIGRATION_DATABASE_URL (rol admin).
# RELEASE_SKIP_PROVISION=1 omite la creación del rol sólo si ya lo gestiona
# el proveedor; las migraciones nunca se omiten.
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
if [ -f "$ROOT/backend/alembic.ini" ]; then
    APP_DIR="$ROOT/backend"
elif [ -f "$ROOT/alembic.ini" ]; then
    APP_DIR="$ROOT"
else
    echo "[release] No se encontró alembic.ini." >&2
    exit 2
fi

: "${DATABASE_URL:?Falta DATABASE_URL del rol de ejecución.}"
: "${MIGRATION_DATABASE_URL:?Falta MIGRATION_DATABASE_URL del rol administrador.}"
if [ "$DATABASE_URL" = "$MIGRATION_DATABASE_URL" ]; then
    echo "[release] DATABASE_URL y MIGRATION_DATABASE_URL deben usar identidades distintas." >&2
    exit 2
fi

cd "$APP_DIR"
echo "[release] Aplicando migraciones Alembic..."
alembic upgrade head

if [ "${RELEASE_SKIP_PROVISION:-0}" = "1" ]; then
    echo "[release] Provisión de rol omitida por RELEASE_SKIP_PROVISION=1."
else
    echo "[release] Provisionando el rol lis_runtime..."
    python -m app.core.provision_runtime
fi

echo "[release] RELEASE_OK"
