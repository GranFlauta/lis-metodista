#!/usr/bin/env python3
"""
Script de terminal para crear o restablecer un usuario con rol ADMIN.

Uso no interactivo:
    LIS_ADMIN_PASSWORD='ClaveSeguraDe12+' python scripts/crear_admin.py \
        --usuario admin --ci 1234567 --nombres 'Administrador' --apellido 'Sistema'

Uso interactivo:
    python scripts/crear_admin.py

Fase 3:
- La contraseña NUNCA se acepta por argumento de línea de comandos.
- Se toma de LIS_ADMIN_PASSWORD o de getpass (sin eco).
- Debe tener al menos 12 caracteres y no se imprime ni se registra.
- Si el admin ya existe, se revocan todas sus sesiones activas.
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

# Añadir carpeta backend al path de python. En la imagen de test el paquete
# `app` vive en /srv/app y la raíz del proyecto en /srv.
RAIZ = Path(__file__).resolve().parent.parent
for ruta in (str(RAIZ / "backend"), str(RAIZ)):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

from app.core.clock import ahora
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.session import Sesion
from app.models.user import Rol, Usuario

MIN_PASSWORD_LENGTH = 12


def _leer_password() -> str:
    """Obtiene la contraseña sin exponerla en argv ni en la salida."""
    password = os.environ.get("LIS_ADMIN_PASSWORD")
    if password is None:
        if not sys.stdin.isatty():
            print(
                "Error: Defina LIS_ADMIN_PASSWORD o ejecute el script en una terminal interactiva.",
                file=sys.stderr,
            )
            raise SystemExit(1)
        password = getpass.getpass("Contraseña para el administrador: ")
        confirmacion = getpass.getpass("Confirme la contraseña: ")
        if password != confirmacion:
            print("Error: Las contraseñas no coinciden.", file=sys.stderr)
            raise SystemExit(1)

    if len(password) < MIN_PASSWORD_LENGTH:
        print(
            f"Error: La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return password


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Crear o actualizar un usuario ADMIN en el LIS.")
    parser.add_argument("--usuario", "-u", help="Nombre de usuario (ej: admin)")
    parser.add_argument("--ci", help="Cédula de identidad (ej: 1234567)")
    parser.add_argument("--nombres", help="Nombres del administrador", default="Administrador")
    parser.add_argument("--apellido", help="Primer apellido", default="Principal")
    parser.add_argument("--correo", help="Correo electrónico (opcional)")
    # Se reconoce sólo para rechazarla con un mensaje genérico: si se dejara
    # como argumento desconocido, argparse imprimiría el valor en stderr.
    parser.add_argument("--password", "-p", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.password is not None:
        print(
            "Error: La contraseña no se acepta por argumento. Use LIS_ADMIN_PASSWORD o getpass.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    es_interactivo = sys.stdin.isatty()

    usuario = args.usuario or (input("Nombre de usuario [admin]: ").strip() if es_interactivo else "admin") or "admin"
    ci = args.ci or (input(f"C.I. para {usuario} [1234567]: ").strip() if es_interactivo else "1234567") or "1234567"
    nombres = args.nombres or "Administrador"
    apellido = args.apellido or "Principal"
    correo = args.correo or (input("Correo (opcional): ").strip() if es_interactivo else None) or None

    password = _leer_password()

    db = SessionLocal()
    try:
        rol_admin = db.query(Rol).filter(Rol.nombre == "ADMIN").first()
        if not rol_admin:
            print("Error: El rol ADMIN no existe en la base de datos.", file=sys.stderr)
            raise SystemExit(1)

        pass_hash = get_password_hash(password)

        # Verificar si el usuario ya existe para actualizarlo
        usuario_db = db.query(Usuario).filter(Usuario.usuario == usuario.lower().strip()).first()
        if usuario_db:
            print(f"El usuario '{usuario}' ya existe. Actualizando rol a ADMIN y restableciendo clave...")
            usuario_db.id_rol = rol_admin.id_rol
            usuario_db.hash_password = pass_hash
            usuario_db.activo = True
            usuario_db.debe_cambiar_password = False
            usuario_db.intentos_fallidos = 0
            usuario_db.bloqueado_hasta = None
            # Fase 3: un restablecimiento de clave invalida las sesiones previas.
            db.query(Sesion).filter(
                Sesion.id_usuario == usuario_db.id_usuario,
                Sesion.revocada_en.is_(None),
            ).update({Sesion.revocada_en: ahora()}, synchronize_session=False)
            db.commit()
            print(f"✓ Usuario ADMIN '{usuario}' actualizado exitosamente.")
            return

        # Verificar CI duplicado
        ci_existente = db.query(Usuario).filter(Usuario.ci == ci.strip()).first()
        if ci_existente:
            print(f"Error: El CI '{ci}' ya pertenece al usuario '{ci_existente.usuario}'.", file=sys.stderr)
            raise SystemExit(1)

        nuevo_admin = Usuario(
            id_rol=rol_admin.id_rol,
            usuario=usuario.lower().strip(),
            ci=ci.strip(),
            nombres=nombres.strip(),
            apellido_paterno=apellido.strip(),
            correo=correo.strip() if correo else None,
            hash_password=pass_hash,
            debe_cambiar_password=False,
            intentos_fallidos=0,
            bloqueado_hasta=None,
            activo=True,
        )
        db.add(nuevo_admin)
        db.commit()
        print(f"✓ Usuario ADMIN '{usuario}' creado exitosamente.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
