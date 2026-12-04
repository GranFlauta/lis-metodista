"""Roles de aplicación y capacidades comunes; no son roles de PostgreSQL."""
ADMIN = "ADMIN"
BIOQUIMICO = "BIOQUIMICO"
JEFE_BIOQUIMICO = "JEFE_BIOQUIMICO"
VISITANTE = "VISITANTE"
ROLES = (ADMIN, BIOQUIMICO, JEFE_BIOQUIMICO, VISITANTE)
CLINICAL_ROLES = (ADMIN, BIOQUIMICO, JEFE_BIOQUIMICO)
WORKING_ROLES = (BIOQUIMICO, JEFE_BIOQUIMICO)
SUPERVISOR_ROLES = (ADMIN, JEFE_BIOQUIMICO)


def role_name(user) -> str:
    return getattr(getattr(user, "rol", None), "nombre", "")


def can_supervise(user) -> bool:
    return role_name(user) in SUPERVISOR_ROLES


def supervision_action(user) -> str:
    return "ADMIN_VE_PRIVADO" if role_name(user) == ADMIN else "SUPERVISION_CLINICA"
