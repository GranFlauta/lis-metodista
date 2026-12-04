"""
Endpoints de autenticación y gestión de sesiones para FastAPI (Fase 2B).
Contrato vigente:
- POST /api/auth/login: autentica, crea una sesión nueva y emite el access token.
  No emite cookie de refresh ni revoca sesiones anteriores.
- POST /api/auth/renovar: renueva el access token de la sesión del Bearer vigente.
- POST /api/auth/heartbeat: actualiza ultimo_latido y registra actividad solo si el usuario la reporta.
- POST /api/auth/logout: 204 No Content, revoca la sesión del Bearer y borra la cookie heredada.
- GET /api/auth/me: 200 con datos del usuario autenticado.
- POST /api/auth/cambiar-password: 204 No Content, valida clave actual, valida política clínica (422),
  revoca las demás sesiones del usuario y actualiza estado.
"""

from __future__ import annotations

import math
from datetime import timedelta

from fastapi import APIRouter, Body, Depends, Header, Request, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import (
    obtener_ip_cliente,
    registrar_evento_seguridad,
    require_admin,
    require_auth,
)
from app.core.clock import ahora
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import (
    ConflictoError,
    CredencialesInvalidasError,
    CuentaBloqueadaError,
    PasswordDebilError,
    SesionExpiradaError,
    ValidacionError,
)
from app.core.rate_limit import limitar_login, limitar_renovar
from app.core.security import (
    check_password_policy,
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    get_password_hash,
    TokenExpiredError,
    TokenInvalidError,
    verify_dummy_password,
    verify_password,
)
from app.models.session import Sesion
from app.models.user import Usuario
from app.schemas.auth import (
    CambiarPasswordRequest,
    ConfigSesionResumenResponse,
    HeartbeatRequest,
    HeartbeatResponse,
    LoginRequest,
    MeResponse,
    SesionConfigResponse,
    TokenResponse,
    UsuarioResumenResponse,
)
from app.services.sesion_config_service import (
    obtener_config_sesion,
)
from app.services.session_policy import registrar_actividad_humana

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/auth"


def _borrar_cookie_heredada(response: Response) -> None:
    """Elimina la cookie de refresh de versiones anteriores; ya no se emite."""
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión (Login)",
    description="Valida credenciales, aplica bloqueo temporal y emite tokens.",
    dependencies=[Depends(limitar_login)],
)
def login(
    login_data: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    # C4: las respuestas de autenticación no deben almacenarse en caché.
    response.headers["Cache-Control"] = "no-store"
    ip_cliente = obtener_ip_cliente(request)
    now = ahora()

    # 1. Normalizar usuario a minúsculas y sin espacios (§6.2)
    usuario_normalizado = login_data.usuario.strip().lower()

    # 2. Buscar usuario. Si no existe: ejecutar verificación dummy y responder 401
    usuario_db = (
        db.query(Usuario)
        .filter(func.lower(Usuario.usuario) == usuario_normalizado)
        .first()
    )

    if not usuario_db:
        verify_dummy_password(login_data.password)
        registrar_evento_seguridad(
            db=db,
            accion="LOGIN_FALLIDO",
            id_usuario=None,
            id_objetivo=None,
            ip=ip_cliente,
            detalle={"usuario_intentado": login_data.usuario},
        )
        db.commit()
        raise CredencialesInvalidasError()

    # 3. Si existe y bloqueado_hasta > ahora -> 423 CUENTA_BLOQUEADA (sin verificar clave)
    bloqueado_hasta = usuario_db.bloqueado_hasta
    if bloqueado_hasta:
        bloqueado_tz = bloqueado_hasta.replace(tzinfo=now.tzinfo) if bloqueado_hasta.tzinfo is None else bloqueado_hasta
        if bloqueado_tz > now:
            minutos_restantes = math.ceil((bloqueado_tz - now).total_seconds() / 60)
            registrar_evento_seguridad(
                db=db,
                accion="LOGIN_FALLIDO",
                id_usuario=usuario_db.id_usuario,
                id_objetivo=usuario_db.id_usuario,
                ip=ip_cliente,
                detalle={"motivo": f"Cuenta bloqueada hasta {bloqueado_tz.isoformat()}"},
            )
            db.commit()
            raise CuentaBloqueadaError(minutos_restantes=max(1, minutos_restantes))

    # 4. Si activo = FALSE -> 401 CREDENCIALES_INVALIDAS (mismo mensaje §6.1)
    if not usuario_db.activo:
        verify_dummy_password(login_data.password)
        registrar_evento_seguridad(
            db=db,
            accion="LOGIN_FALLIDO",
            id_usuario=usuario_db.id_usuario,
            id_objetivo=usuario_db.id_usuario,
            ip=ip_cliente,
            detalle={"motivo": "Usuario inactivo"},
        )
        db.commit()
        raise CredencialesInvalidasError()

    # 5. Verificar clave con Argon2id
    es_valida = verify_password(login_data.password, usuario_db.hash_password)

    if not es_valida:
        intentos = (usuario_db.intentos_fallidos or 0) + 1
        if intentos >= settings.max_login_attempts:
            usuario_db.bloqueado_hasta = now + timedelta(minutes=settings.lockout_minutes)
            usuario_db.intentos_fallidos = 0
            detalle = {
                "motivo": f"Máximo de intentos alcanzado ({settings.max_login_attempts}). Bloqueo de {settings.lockout_minutes} min.",
                "bloqueado_hasta": usuario_db.bloqueado_hasta.isoformat(),
            }
        else:
            usuario_db.intentos_fallidos = intentos
            detalle = {"intentos_fallidos": intentos}

        registrar_evento_seguridad(
            db=db,
            accion="LOGIN_FALLIDO",
            id_usuario=usuario_db.id_usuario,
            id_objetivo=usuario_db.id_usuario,
            ip=ip_cliente,
            detalle=detalle,
        )
        db.commit()
        raise CredencialesInvalidasError()

    # 6. Clave correcta
    usuario_db.intentos_fallidos = 0
    usuario_db.bloqueado_hasta = None
    usuario_db.ultimo_login = now

    registrar_evento_seguridad(
        db=db,
        accion="LOGIN_OK",
        id_usuario=usuario_db.id_usuario,
        id_objetivo=usuario_db.id_usuario,
        ip=ip_cliente,
        detalle={"user_agent": request.headers.get("user-agent")},
    )

    # Fase 2B: el login crea una sesión nueva y no revoca ninguna sesión
    # anterior. El refresh_hash satisface el esquema, pero el token opaco
    # generado no se emite ni se guarda en el navegador.
    _token_no_emitido, refresh_hash = generate_refresh_token()
    config_sesion = obtener_config_sesion(db)
    expira_en = now + timedelta(hours=settings.session_absolute_timeout_hours)

    sesion = Sesion(
        id_usuario=usuario_db.id_usuario,
        refresh_hash=refresh_hash,
        ip=ip_cliente,
        user_agent=request.headers.get("user-agent"),
        creada_en=now,
        ultimo_latido=now,
        ultima_actividad=now,
        expira_en=expira_en,
        revocada_en=None,
    )
    db.add(sesion)
    db.commit()
    db.refresh(sesion)
    db.refresh(usuario_db)

    # Emitir access token con claims requeridos: sub, sid, rol, iat, exp, typ="access"
    rol_nombre = usuario_db.rol.nombre if usuario_db.rol else "BIOQUIMICO"
    access_token = create_access_token(
        subject=str(usuario_db.id_usuario),
        session_id=str(sesion.id_sesion),
        role=rol_nombre,
    )

    # Cookie heredada: se borra siempre; el token vive sólo en memoria.
    _borrar_cookie_heredada(response)

    usuario_resumen = UsuarioResumenResponse(
        id_usuario=usuario_db.id_usuario,
        usuario=usuario_db.usuario,
        nombres=usuario_db.nombres,
        apellido_paterno=usuario_db.apellido_paterno,
        apellido_materno=usuario_db.apellido_materno,
        rol=rol_nombre,
        escritura_habilitada=usuario_db.escritura_habilitada,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_minutes * 60,
        debe_cambiar_password=usuario_db.debe_cambiar_password,
        usuario=usuario_resumen,
        config_sesion=ConfigSesionResumenResponse(
            intervalo_latido_seg=config_sesion.intervalo_latido_seg,
            inactividad_min=config_sesion.inactividad_min,
        ),
    )


@router.post(
    "/renovar",
    response_model=TokenResponse,
    summary="Renovar Access Token de la sesión vigente",
    description=(
        "Exige X-LIS-Client: web y un Bearer vigente. Conserva el mismo sub/sid, "
        "emite iat/exp nuevos y no emite ni modifica cookies."
    ),
    dependencies=[Depends(limitar_renovar)],
)
def renovar_access_token(
    request: Request,
    response: Response,
    x_lis_client: str | None = Header(default=None, alias="X-LIS-Client"),
    current_user: Usuario = Depends(require_auth),
    db: Session = Depends(get_db),
) -> TokenResponse:
    response.headers["Cache-Control"] = "no-store"

    if x_lis_client != "web":
        raise ValidacionError("Cabecera X-LIS-Client: web requerida.")

    sesion: Sesion | None = getattr(request.state, "sesion_actual", None)
    if not sesion:
        raise SesionExpiradaError("Sesión no encontrada.")

    # require_auth ya validó la firma, la vigencia de `exp`, la sesión y que
    # el `sub` del Bearer corresponda al dueño de la sesión (`sid`).
    rol_nombre = current_user.rol.nombre if current_user.rol else "BIOQUIMICO"
    nuevo_access_token = create_access_token(
        subject=str(current_user.id_usuario),
        session_id=str(sesion.id_sesion),
        role=rol_nombre,
    )

    usuario_resumen = UsuarioResumenResponse(
        id_usuario=current_user.id_usuario,
        usuario=current_user.usuario,
        nombres=current_user.nombres,
        apellido_paterno=current_user.apellido_paterno,
        apellido_materno=current_user.apellido_materno,
        rol=rol_nombre,
        escritura_habilitada=current_user.escritura_habilitada,
    )

    config_sesion = obtener_config_sesion(db)
    return TokenResponse(
        access_token=nuevo_access_token,
        token_type="bearer",
        expires_in=settings.access_token_minutes * 60,
        debe_cambiar_password=current_user.debe_cambiar_password,
        usuario=usuario_resumen,
        config_sesion=ConfigSesionResumenResponse(
            intervalo_latido_seg=config_sesion.intervalo_latido_seg,
            inactividad_min=config_sesion.inactividad_min,
        ),
    )


@router.post(
    "/heartbeat",
    response_model=HeartbeatResponse,
    status_code=status.HTTP_200_OK,
    summary="Registrar latido (Heartbeat)",
    description="Actualiza ultimo_latido y, si actividad=true, ultima_actividad. Responde 200 con intervalo y segundos restantes.",
)
def heartbeat(
    request: Request,
    body: HeartbeatRequest | None = Body(default=None),
    current_user: Usuario = Depends(require_auth),
    db: Session = Depends(get_db),
) -> HeartbeatResponse:
    # require_auth ya validó token y sesión viva
    sesion: Sesion | None = getattr(request.state, "sesion_actual", None)
    if not sesion:
        raise SesionExpiradaError("Sesión no encontrada.")

    now = ahora()
    actividad = body.actividad if body is not None else False

    sesion.ultimo_latido = now
    if actividad:
        registrar_actividad_humana(sesion, now)
    db.commit()

    config_sesion = obtener_config_sesion(db)
    segundos_restantes = None
    if config_sesion.inactividad_min is not None:
        limite_inactividad_seg = config_sesion.inactividad_min * 60
        ultima_act_tz = sesion.ultima_actividad.replace(tzinfo=now.tzinfo) if sesion.ultima_actividad.tzinfo is None else sesion.ultima_actividad
        segundos_inactivo = (now - ultima_act_tz).total_seconds()
        segundos_restantes = max(0, int(limite_inactividad_seg - segundos_inactivo))

    return HeartbeatResponse(
        intervalo_latido_seg=config_sesion.intervalo_latido_seg,
        segundos_restantes_inactividad=segundos_restantes,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cerrar sesión (Logout)",
    description="Revoca la sesión identificada por el Bearer y borra la cookie heredada. Idempotente (204).",
)
def logout(
    request: Request,
    response: Response,
    x_lis_client: str | None = Header(default=None, alias="X-LIS-Client"),
    db: Session = Depends(get_db),
) -> None:
    response.headers["Cache-Control"] = "no-store"

    if x_lis_client != "web":
        raise ValidacionError("Cabecera X-LIS-Client: web requerida.")

    # La cookie de refresh ya no autentica ni identifica sesiones: sólo se
    # elimina la cookie heredada de versiones anteriores.
    _borrar_cookie_heredada(response)

    auth_header = request.headers.get("authorization")
    if not auth_header or not auth_header.lower().startswith("bearer "):
        return

    token_bearer = auth_header.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token_bearer)
    except (TokenExpiredError, TokenInvalidError):
        # Logout idempotente: un Bearer vencido o inválido no produce error.
        return

    session_id = payload.get("sid")
    subject = payload.get("sub")
    if not isinstance(session_id, str) or not session_id:
        return
    try:
        user_id = int(subject)
    except (TypeError, ValueError):
        return

    sesion = (
        db.query(Sesion)
        .filter(Sesion.id_sesion == session_id)
        .with_for_update()
        .first()
    )
    if not sesion or sesion.id_usuario != user_id or sesion.revocada_en is not None:
        return

    now = ahora()
    sesion.revocada_en = now
    registrar_evento_seguridad(
        db=db,
        accion="LOGOUT",
        id_usuario=sesion.id_usuario,
        id_objetivo=sesion.id_usuario,
        ip=obtener_ip_cliente(request),
    )
    db.commit()


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Consultar usuario autenticado (/me)",
    description="Retorna el perfil del usuario activo en la sesión actual.",
)
def get_me(
    response: Response,
    current_user: Usuario = Depends(require_auth),
) -> MeResponse:
    # C4: /me no debe almacenarse en caché.
    response.headers["Cache-Control"] = "no-store"
    rol_nombre = current_user.rol.nombre if current_user.rol else "BIOQUIMICO"
    return MeResponse(
        id_usuario=current_user.id_usuario,
        usuario=current_user.usuario,
        nombres=current_user.nombres,
        apellido_paterno=current_user.apellido_paterno,
        apellido_materno=current_user.apellido_materno,
        rol=rol_nombre,
        debe_cambiar_password=current_user.debe_cambiar_password,
        escritura_habilitada=current_user.escritura_habilitada,
    )


@router.post(
    "/cambiar-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cambio de contraseña (obligatorio o voluntario)",
    description="Valida clave actual, política clínica (422), desactiva flag y revoca otras sesiones.",
)
def cambiar_password(
    body: CambiarPasswordRequest,
    request: Request,
    current_user: Usuario = Depends(require_auth),
    db: Session = Depends(get_db),
) -> None:
    ip_cliente = obtener_ip_cliente(request)
    now = ahora()

    # 1. Validar clave actual
    if not verify_password(body.password_actual, current_user.hash_password):
        raise ValidacionError("La contraseña actual es incorrecta.")

    # 2. Validar política clínica sobre la nueva contraseña (§5, §6.4)
    es_valida, error_msg = check_password_policy(
        new_password=body.password_nueva,
        username=current_user.usuario,
        ci=current_user.ci,
        current_password=body.password_actual,
        current_password_hash=current_user.hash_password,
    )
    if not es_valida:
        raise PasswordDebilError(error_msg or "La nueva contraseña no cumple con la política de seguridad.")

    # 3. Actualizar contraseña y quitar flag
    current_user.hash_password = get_password_hash(body.password_nueva)
    current_user.debe_cambiar_password = False

    # 4. Revocar las DEMÁS sesiones del usuario, manteniendo viva la actual (§6.2)
    sesion_actual: Sesion | None = getattr(request.state, "sesion_actual", None)
    id_sesion_actual = sesion_actual.id_sesion if sesion_actual else None

    sesiones_a_revocar = db.query(Sesion).filter(
        Sesion.id_usuario == current_user.id_usuario,
        Sesion.revocada_en.is_(None),
    )
    if id_sesion_actual:
        sesiones_a_revocar = sesiones_a_revocar.filter(Sesion.id_sesion != id_sesion_actual)

    sesiones_a_revocar.update({"revocada_en": now}, synchronize_session=False)

    # 5. Registrar evento CAMBIO_PASSWORD
    registrar_evento_seguridad(
        db=db,
        accion="CAMBIO_PASSWORD",
        id_usuario=current_user.id_usuario,
        id_objetivo=current_user.id_usuario,
        ip=ip_cliente,
        detalle={"motivo": "Cambio de contraseña exitoso"},
    )
    db.commit()


# -----------------------------------------------------------------------------
# Endpoints de Configuración de Sesión (solo ADMIN) (D35-02 / T5)
# -----------------------------------------------------------------------------

admin_config_router = APIRouter(prefix="/api/admin/configuracion", tags=["Configuración Admin"])


@admin_config_router.get(
    "/sesion",
    response_model=SesionConfigResponse,
    summary="Consultar configuración de sesión (solo ADMIN)",
    description="Devuelve la política efectiva de sesión configurada en el entorno del backend.",
)
def get_config_sesion(
    current_user: Usuario = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SesionConfigResponse:
    cfg = obtener_config_sesion(db)
    return SesionConfigResponse(
        modo_produccion=cfg.modo_produccion,
        intervalo_latido_seg=cfg.intervalo_latido_seg,
        inactividad_min=cfg.inactividad_min,
        tope_absoluto_horas=cfg.tope_absoluto_horas,
    )


@admin_config_router.put(
    "/sesion",
    summary="Rechazar modificación de política de sesión (solo ADMIN)",
    description="La política de sesión se configura mediante variables de entorno.",
)
def put_config_sesion(
    current_user: Usuario = Depends(require_admin),
) -> None:
    raise ConflictoError(
        "La política de sesión se configura en las variables de entorno del backend y requiere reiniciarlo."
    )
