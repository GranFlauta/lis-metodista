#!/bin/sh
# Único uso admitido:
# ./scripts/restaurar.sh --archive backups/lis_AAAAMMDD_HHMMSS.dump --target lis_recovery --confirm RESTORE_LIS_RECOVERY
set -eu

usage() {
  echo "Uso: $0 --archive backups/lis_AAAAMMDD_HHMMSS.dump --target lis_recovery --confirm RESTORE_LIS_RECOVERY" >&2
  exit 2
}

[ "$#" -eq 6 ] || usage
[ "$1" = "--archive" ] || usage
archive_input=$2
[ "$3" = "--target" ] || usage
[ "$4" = "lis_recovery" ] || { echo "Destino rechazado: sólo se admite lis_recovery." >&2; exit 2; }
[ "$5" = "--confirm" ] || usage
[ "$6" = "RESTORE_LIS_RECOVERY" ] || { echo "Confirmación de recuperación inválida." >&2; exit 2; }

project_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
backup_root="$project_root/backups"
[ -d "$backup_root" ] || { echo "No existe el directorio local de respaldos." >&2; exit 2; }
[ ! -L "$archive_input" ] || { echo "No se admiten enlaces simbólicos como respaldo." >&2; exit 2; }
archive=$(readlink -f -- "$archive_input")
case "$archive" in
  "$backup_root"/lis_[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]_[0-9][0-9][0-9][0-9][0-9][0-9].dump) ;;
  *) echo "El respaldo debe estar dentro de backups/ y respetar el nombre oficial." >&2; exit 2 ;;
esac
[ -f "$archive" ] && [ -s "$archive" ] || { echo "El respaldo no existe o está vacío." >&2; exit 2; }
[ -f "$project_root/.env.recovery" ] || { echo "Falta .env.recovery; créelo desde .env.recovery.example." >&2; exit 2; }

if command -v podman >/dev/null 2>&1; then
  container_cli=podman
elif command -v docker >/dev/null 2>&1; then
  container_cli=docker
else
  echo "Se requiere Podman o Docker con Compose." >&2
  exit 2
fi

archive_name=$(basename -- "$archive")
export RECOVERY_CONFIRM=RESTORE_LIS_RECOVERY
export RECOVERY_ARCHIVE="/backups/$archive_name"

"$container_cli" compose -p lis-recovery --env-file "$project_root/.env.recovery" -f "$project_root/compose.recovery.yml" up -d db_recovery
"$container_cli" compose -p lis-recovery --env-file "$project_root/.env.recovery" -f "$project_root/compose.recovery.yml" run --rm --build restore_recovery
