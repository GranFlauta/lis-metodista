"""Guardas puras para restaurar sólo en la instancia efímera de recuperación."""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import PurePosixPath
import re


RECOVERY_DATABASE = "lis_recovery"
RECOVERY_HOST = "db_recovery"
RECOVERY_USER = "lis_recovery_admin"
RECOVERY_CONFIRMATION = "RESTORE_LIS_RECOVERY"
_ARCHIVE = re.compile(r"^lis_[0-9]{8}_[0-9]{6}\.dump$")


def validate_recovery_environment(env: Mapping[str, str], archive: str) -> str:
    """Valida destino e identificador del archivo sin abrir conexión ni ejecutar procesos."""
    required = {
        "RECOVERY_ENV": "recovery",
        "PGHOST": RECOVERY_HOST,
        "PGPORT": "5432",
        "PGDATABASE": RECOVERY_DATABASE,
        "PGUSER": RECOVERY_USER,
        "RECOVERY_CONFIRM": RECOVERY_CONFIRMATION,
    }
    for key, expected in required.items():
        if env.get(key) != expected:
            raise ValueError(f"{key}: valor no autorizado para recuperación aislada.")
    if not env.get("PGPASSWORD", ""):
        raise ValueError("PGPASSWORD no está definida para la identidad exclusiva de recuperación.")

    path = PurePosixPath(archive)
    if not path.is_absolute() or path.parent != PurePosixPath("/backups") or not _ARCHIVE.fullmatch(path.name):
        raise ValueError("RECOVERY_ARCHIVE debe ser un respaldo lis_AAAAMMDD_HHMMSS.dump dentro de /backups.")
    return str(path)
