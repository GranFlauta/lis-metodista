#!/bin/sh
# Verificación HTTP mínima de un despliegue staging (sin credenciales).
# Uso:
#   STAGING_BASE_URL=https://lis-api-staging.onrender.com sh scripts/smoke_staging.sh
#   sh scripts/smoke_staging.sh --dry-run
# Opcional:
#   STAGING_WEB_URL=https://lis-web-staging.onrender.com comprueba que el
#   frontend estático sirve el index.
#   STAGING_ORIGIN=https://lis-web-staging.onrender.com comprueba el preflight
#   CORS cuando el frontend está en otro dominio.
set -eu

DRY_RUN=0
for argumento in "$@"; do
    case "$argumento" in
        --dry-run) DRY_RUN=1 ;;
        -h|--help)
            echo "Uso: STAGING_BASE_URL=... sh scripts/smoke_staging.sh [--dry-run]"
            exit 0
            ;;
        *)
            echo "[smoke] Argumento no reconocido: $argumento" >&2
            exit 2
            ;;
    esac
done

BASE="${STAGING_BASE_URL:-}"
BASE="${BASE%/}"
if [ -z "$BASE" ]; then
    if [ "$DRY_RUN" = "1" ]; then
        BASE="https://staging.invalid"
    else
        echo "[smoke] Falta STAGING_BASE_URL." >&2
        exit 2
    fi
fi

comprobar_cuerpo() {
    ruta="$1"
    patron="$2"
    archivo=$(mktemp)
    codigo=$(curl -sS -o "$archivo" -w '%{http_code}' "$BASE$ruta")
    if [ "$codigo" != "200" ]; then
        echo "[smoke] FALLO $ruta -> HTTP $codigo" >&2
        rm -f "$archivo"
        exit 1
    fi
    if ! grep -Eq "$patron" "$archivo"; then
        echo "[smoke] FALLO $ruta: cuerpo inesperado." >&2
        rm -f "$archivo"
        exit 1
    fi
    rm -f "$archivo"
    echo "[smoke] OK $ruta"
}

comprobar_cabeceras() {
    ruta="$1"
    cabeceras=$(curl -sS -D - -o /dev/null "$BASE$ruta")
    for esperada in "x-content-type-options: nosniff" "cache-control: no-store" "x-frame-options: DENY"; do
        if ! printf '%s\n' "$cabeceras" | grep -iq "^$esperada"; then
            echo "[smoke] FALLO $ruta: falta cabecera '$esperada'." >&2
            exit 1
        fi
    done
    echo "[smoke] OK cabeceras $ruta"
}

comprobar_cors() {
    origen="$1"
    cabeceras=$(curl -sS -D - -o /dev/null -X OPTIONS \
        -H "Origin: $origen" \
        -H "Access-Control-Request-Method: POST" \
        -H "Access-Control-Request-Headers: authorization,content-type" \
        "$BASE/api/auth/login")
    if ! printf '%s\n' "$cabeceras" | grep -iq "^access-control-allow-origin: $origen"; then
        echo "[smoke] FALLO preflight CORS para $origen." >&2
        exit 1
    fi
    echo "[smoke] OK CORS $origen"
}

WEB="${STAGING_WEB_URL:-}"
WEB="${WEB%/}"

if [ "$DRY_RUN" = "1" ]; then
    echo "[smoke] DRY-RUN api=$BASE web=${WEB:-(no declarado)}"
    echo "[smoke] DRY-RUN comprobaría GET /api/health, GET /api/health/ready y cabeceras de /api/health."
    if [ -n "$WEB" ]; then
        echo "[smoke] DRY-RUN comprobaría GET $WEB/ con el index estático."
    fi
    if [ -n "${STAGING_ORIGIN:-}" ]; then
        echo "[smoke] DRY-RUN comprobaría preflight CORS desde ${STAGING_ORIGIN}."
    fi
    echo "[smoke] DRY-RUN sin red."
    exit 0
fi

if ! command -v curl >/dev/null 2>&1; then
    echo "[smoke] curl no está disponible." >&2
    exit 2
fi

comprobar_cuerpo "/api/health" '"status"[[:space:]]*:[[:space:]]*"ok"'
comprobar_cuerpo "/api/health/ready" '"status"[[:space:]]*:[[:space:]]*"ready"'
comprobar_cabeceras "/api/health"

# En Render el frontend es un servicio estático distinto del API. Sólo se
# comprueba si se declara explícitamente; el API no sirve el index.
if [ -n "$WEB" ]; then
    BASE_GUARDADA="$BASE"
    BASE="$WEB"
    comprobar_cuerpo "/" '<div id="root">'
    BASE="$BASE_GUARDADA"
fi

if [ -n "${STAGING_ORIGIN:-}" ]; then
    comprobar_cors "${STAGING_ORIGIN%/}"
fi

echo "[smoke] SMOKE_OK api=$BASE"
