#!/bin/sh
# Sólo prepara el proyecto independiente lis-audit-test; nunca usa el servicio db activo.
set -eu
CONTAINER_CLI="${CONTAINER_CLI:-podman}"
case "$CONTAINER_CLI" in podman|docker) ;; *) echo "CONTAINER_CLI debe ser podman o docker." >&2; exit 2 ;; esac
case "${TEST_POSTGRES_DB:-lis_test}" in lis_test) ;; *) echo "Destino test no autorizado." >&2; exit 2 ;; esac
if [ "$#" -ne 0 ]; then echo "Este preparador no acepta destinos como argumentos." >&2; exit 2; fi
LIS_TEST_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
if [ ! -f "$LIS_TEST_ROOT/.env.test" ]; then echo "Falta .env.test con credenciales exclusivas de pruebas." >&2; exit 2; fi
"$CONTAINER_CLI" compose -p lis-audit-test --env-file "$LIS_TEST_ROOT/.env.test" -f "$LIS_TEST_ROOT/compose.test.yml" up -d db_test
"$CONTAINER_CLI" compose -p lis-audit-test --env-file "$LIS_TEST_ROOT/.env.test" -f "$LIS_TEST_ROOT/compose.test.yml" run --rm --build bootstrap_test
