#!/bin/sh
# Respaldo PostgreSQL con rotación.
#
# Fuente preferida (externa, p. ej. Supabase):
#   BACKUP_DATABASE_URL=postgresql://usuario:clave@host:5432/db?sslmode=require
# Compatibilidad local: si no existe BACKUP_DATABASE_URL se usan PGHOST,
# PGDATABASE, PGUSER y PGPASSWORD del servicio `backup` de docker-compose.
#
# Uso:
#   sh scripts/backup.sh            # ejecuta pg_dump y rota
#   sh scripts/backup.sh --dry-run  # sólo describe el plan; no conecta ni escribe
#
# Copiar ./backups a un disco/NAS EXTERNO: un respaldo en el mismo equipo no
# protege contra falla de disco, robo o incendio.
set -eu

DESTINO="${BACKUP_DIR:-/backups}"
RETENCION="${BACKUP_RETENTION_DAYS:-30}"
DRY_RUN=0

for argumento in "$@"; do
    case "$argumento" in
        --dry-run) DRY_RUN=1 ;;
        -h|--help)
            echo "Uso: sh scripts/backup.sh [--dry-run]"
            exit 0
            ;;
        *)
            echo "[backup] Argumento no reconocido: $argumento" >&2
            exit 2
            ;;
    esac
done

case "$RETENCION" in
    ''|*[!0-9]*)
        echo "[backup] BACKUP_RETENTION_DAYS debe ser un entero no negativo." >&2
        exit 2
        ;;
esac

if [ -n "${BACKUP_DATABASE_URL:-}" ]; then
    case "$BACKUP_DATABASE_URL" in
        postgresql://*|postgres://*) ;;
        *)
            echo "[backup] BACKUP_DATABASE_URL debe usar el esquema postgresql:// (sin +psycopg)." >&2
            exit 2
            ;;
    esac
    MODO="url-externa"
elif [ -n "${PGHOST:-}" ] && [ -n "${PGDATABASE:-}" ]; then
    MODO="variables-pg"
else
    echo "[backup] Falta BACKUP_DATABASE_URL o las variables PGHOST/PGDATABASE." >&2
    exit 2
fi

ARCHIVO="$DESTINO/lis_$(date +%Y%m%d_%H%M%S).dump"

if [ "$DRY_RUN" = "1" ]; then
    # No se imprime la URL: puede contener la clave de la base externa.
    echo "[backup] DRY-RUN modo=$MODO destino=$DESTINO archivo=$ARCHIVO retencion=${RETENCION}d"
    echo "[backup] DRY-RUN sin conexión ni escritura."
    exit 0
fi

mkdir -p "$DESTINO"
chmod 700 "$DESTINO"

if [ "$MODO" = "url-externa" ]; then
    pg_dump --format=custom --file="$ARCHIVO" "$BACKUP_DATABASE_URL"
else
    pg_dump --format=custom --file="$ARCHIVO"
fi

chmod 600 "$ARCHIVO"
echo "[backup] OK $ARCHIVO ($(du -h "$ARCHIVO" | cut -f1))"
find "$DESTINO" -name 'lis_*.dump' -mtime +"$RETENCION" -delete
