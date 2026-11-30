"""Ejecutor interno: restaura sólo tras validar destino, archivo e identidad real."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, "/opt")
from recovery_safety import validate_recovery_environment  # noqa: E402


def run(*args: str, quiet: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        check=True,
        text=True,
        stdout=subprocess.DEVNULL if quiet else subprocess.PIPE,
    )


def main() -> None:
    archive = validate_recovery_environment(os.environ, os.environ.get("RECOVERY_ARCHIVE", ""))
    path = Path(archive)
    if not path.is_file() or path.is_symlink() or path.stat().st_size <= 0:
        raise ValueError("El respaldo autorizado no existe, es un enlace o está vacío.")

    run("pg_restore", "--list", archive, quiet=True)
    identity = run("psql", "-X", "-A", "-t", "-c", "SELECT current_database() || '/' || current_user").stdout.strip()
    if identity != "lis_recovery/lis_recovery_admin":
        raise ValueError("La identidad PostgreSQL real no coincide con el destino de recuperación.")

    started = time.monotonic()
    run(
        "pg_restore",
        "--exit-on-error",
        "--single-transaction",
        "--clean",
        "--if-exists",
        "--no-owner",
        "--no-privileges",
        "--dbname=lis_recovery",
        archive,
        quiet=True,
    )
    elapsed = time.monotonic() - started
    print(f"RECOVERY_RESTORE_OK duration_seconds={elapsed:.3f}")


if __name__ == "__main__":
    main()
