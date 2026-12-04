"""
Dependencias comunes de autenticación y autorización para la API.
Implementa estrictamente PROMPT_FASE_1.md §5 y §6.2:
- require_auth: Valida Bearer JWT, comprueba sesión viva (latido, inactividad, tope),
  actualiza ultima_actividad y bloquea con 403 DEBE_CAMBIAR_PASSWORD salvo en whitelist.
- require_admin: Restringe el acceso exclusivamente a usuarios con rol ADMIN (403 PROHIBIDO).
"""

from __future__ import annotations

from typing import Any
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.clock import ahora
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import (
    DebeCambiarPasswordError,
    ProhibidoError,
    SesionExpiradaError,
)
from app.core.security import decode_access_token, TokenExpiredError, TokenInvalidError
from app.core.roles import CLINICAL_ROLES, WORKING_ROLES, SUPERVISOR_ROLES, role_name
from app.models.session import LogSeguridad, Sesion
from app.models.user import Usuario
from app.services.session_policy import validar_sesion_vigente
from app.core.timing import iniciar_medicion, registrar_duracion

# Rutas exentas de bloqueo cuando debe_cambiar_password = TRUE (§6.1)
WHITELIST_CAMBIO_PASSWORD = (
    "/api/auth/me",
    "/api/auth/renovar",
    "/api/auth/cambiar-password",
    "/api/auth/logout",
    "/api/auth/heartbeat",
)

def obtener_ip_cliente(request: Request) -> str | None:
    """
    Obtiene la IP del cliente.

    Fase 3: la fuente normal es el peer de la conexión (request.client.host).
    X-Forwarded-For sólo se acepta cuando TRUST_PROXY_HEADERS=true, es decir,
    cuando la app está detrás de un proxy propio que sanea esa cabecera.

    Fase 4: TRUSTED_PROXY_HOPS indica cuántos proxies propios añaden entradas
    a X-Forwarded-For. Se toma la entrada situada a esa distancia desde la
    derecha; así un cliente no puede falsificar la IP anteponiendo valores.
    """
    ip_raw = request.client.host.strip() if request.client and request.client.host else None

    if settings.trust_proxy_headers:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            entradas = [parte.strip() for parte in xff.split(",") if parte.strip()]
            if entradas:
                indice = min(settings.trusted_proxy_hops, len(entradas))
                ip_raw = entradas[-indice]

    if not ip_raw:
        return None

    if "," in ip_raw:
        ip_raw = ip_raw.split(",")[0].strip()

    if ip_raw in ("testclient", "localhost", "::1"):
        return "127.0.0.1"

    try:
        import ipaddress
        ipaddress.ip_address(ip_raw)
        return ip_raw
    except ValueError:
        return None



def registrar_evento_seguridad(
    db: Session,
    accion: str,
    id_usuario: int | None = None,
    id_objetivo: int | None = None,
    ip: str | None = None,
    detalle: dict[str, Any] | None = None,
) -> None:
    """Inserta un registro auditable en la tabla log_seguridad."""
    evento = LogSeguridad(
        id_usuario=id_usuario,
        id_objetivo=id_objetivo,
        accion=accion,
        ip=ip,
        detalle=detalle,
        creado_en=ahora(),
    )
    db.add(evento)


def require_auth(
    request: Request,
    db: Session = Depends(get_db),
) -> Usuario:
    """
    Dependencia de autenticación principal según PROMPT_FASE_1.md §6.2:
    1. Decodificar el Bearer; error -> 401 SESION_EXPIRADA.
    2. Cargar sesión por sid; verificar regla de sesión viva; si no vive -> 401 SESION_EXPIRADA.
    3. Cargar usuario; si activo = FALSE -> 401 SESION_EXPIRADA.
    4. La actividad humana se registra únicamente mediante heartbeat autenticado.
    5. Si debe_cambiar_password y la ruta no está en whitelist -> 403 DEBE_CAMBIAR_PASSWORD.
    """
    inicio = iniciar_medicion()
    try:
        return _autenticar_usuario(request, db)
    finally:
        registrar_duracion(request, "auth", inicio)


def _autenticar_usuario(request: Request, db: Session) -> Usuario:
    auth_header = request.headers.get("authorization")
    if not auth_header or not auth_header.lower().startswith("bearer "):
        raise SesionExpiradaError("Cabecera Authorization Bearer ausente o inválida.")

    token = auth_header.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token)
    except (TokenExpiredError, TokenInvalidError):
        raise SesionExpiradaError("Token de acceso expirado o malformado.")

    user_id_str = payload.get("sub")
    session_id_str = payload.get("sid")

    if not user_id_str or not session_id_str:
        raise SesionExpiradaError("Claims de token incompletos (sub o sid ausentes).")

    try:
        user_id = int(user_id_str)
    except ValueError:
        raise SesionExpiradaError("Identificador de usuario corrupto.")

    now = ahora()
    ip_cliente = obtener_ip_cliente(request)

    sesion = (
        db.query(Sesion)
        .filter(Sesion.id_sesion == session_id_str)
        .with_for_update()
        .first()
    )
    if not sesion:
        raise SesionExpiradaError("Sesión no encontrada.")

    # La firma válida no basta: la sesión debe pertenecer al sujeto del token.
    # No se revoca la sesión ajena por un token incongruente.
    if sesion.id_usuario != user_id:
        raise SesionExpiradaError("La sesión no corresponde al sujeto del token.")

    validar_sesion_vigente(db, sesion, ip_cliente, now)

    # 3. Cargar el usuario
    usuario = db.query(Usuario).filter(Usuario.id_usuario == user_id).first()
    if not usuario or not usuario.activo:
        if sesion.revocada_en is None:
            sesion.revocada_en = now
            db.commit()
        raise SesionExpiradaError("Usuario inactivo o no encontrado.")
    # Browser activity signals are recorded only by the heartbeat endpoint.
    path = request.url.path

    # 5. Si debe_cambiar_password y la ruta no está en la lista blanca -> 403 DEBE_CAMBIAR_PASSWORD
    if usuario.debe_cambiar_password:
        if not any(path.startswith(permitida) for permitida in WHITELIST_CAMBIO_PASSWORD):
            raise DebeCambiarPasswordError("Debe cambiar su contraseña antes de acceder a esta función.")

    # Inyectar sesión activa en request.state para uso en endpoints (ej. cambiar-password o logout)
    request.state.sesion_actual = sesion
    return usuario


def require_admin(
    current_user: Usuario = Depends(require_auth),
) -> Usuario:
    """Garantiza que el usuario autenticado posea rol ADMIN."""
    rol_nombre = current_user.rol.nombre if current_user.rol else ""
    if rol_nombre != "ADMIN":
        raise ProhibidoError("Acceso restringido: Se requieren privilegios de Administrador.")
    return current_user


def require_bioquimico(
    current_user: Usuario = Depends(require_auth),
) -> Usuario:
    """Garantiza que el usuario autenticado posea rol BIOQUIMICO."""
    rol_nombre = current_user.rol.nombre if current_user.rol else ""
    if rol_nombre not in WORKING_ROLES:
        raise ProhibidoError("Acceso restringido: Se requieren privilegios de Bioquímico.")
    if not current_user.escritura_habilitada:
        raise ProhibidoError("La cuenta se encuentra habilitada únicamente para lectura clínica.")
    return current_user


def require_clinical(current_user: Usuario = Depends(require_auth)) -> Usuario:
    if role_name(current_user) not in CLINICAL_ROLES:
        raise ProhibidoError("Este rol sólo puede consultar informes oficiales vigentes.")
    return current_user


def require_supervisor(current_user: Usuario = Depends(require_auth)) -> Usuario:
    if role_name(current_user) not in SUPERVISOR_ROLES:
        raise ProhibidoError("Se requiere acceso de supervisión.")
    return current_user
