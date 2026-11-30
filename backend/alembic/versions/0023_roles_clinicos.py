"""Cuatro roles y auditoría de supervisión/consulta, sin modificar historia clínica."""
from alembic import op
import sqlalchemy as sa

revision = "0023_roles_clinicos"
down_revision = "0022_referencias_hepatograma"
branch_labels = None
depends_on = None


def upgrade() -> None:
    descriptions = {
        "ADMIN": "Soporte y usuarios; lectura clínica y trazabilidad sin escritura clínica",
        "BIOQUIMICO": "Trabajo clínico y responsabilidad de sus órdenes e informes",
        "JEFE_BIOQUIMICO": "Trabajo bioquímico y supervisión clínica completa; sin configuración técnica",
        "VISITANTE": "Visor de informes oficiales vigentes; sin acceso al PDF ni a borradores",
    }
    connection = op.get_bind()
    for name, description in descriptions.items():
        connection.execute(sa.text("""
            INSERT INTO laboratorio.roles (nombre, descripcion) VALUES (:name, :description)
            ON CONFLICT (nombre) DO UPDATE SET descripcion = EXCLUDED.descripcion
        """), {"name": name, "description": description})
    op.create_check_constraint("ck_roles_definitivos", "roles",
        "nombre IN ('ADMIN', 'BIOQUIMICO', 'JEFE_BIOQUIMICO', 'VISITANTE')", schema="laboratorio")

    # Conservar todas las acciones admitidas por migraciones previas.
    checks = connection.execute(sa.text("""
        SELECT conname, pg_get_constraintdef(oid) AS definition
        FROM pg_constraint WHERE conrelid = 'laboratorio.log_seguridad'::regclass
          AND contype = 'c' AND pg_get_constraintdef(oid) LIKE '%accion%'
    """)).mappings().all()
    predicates = []
    for check in checks:
        definition = check["definition"]
        if not definition.startswith("CHECK (") or not definition.endswith(")"):
            raise RuntimeError("No se pudo preservar la restricción de acciones de auditoría.")
        predicates.append(definition[7:-1])
        op.drop_constraint(check["conname"], "log_seguridad", type_="check", schema="laboratorio")
    if predicates:
        predicate = " AND ".join(f"({item})" for item in predicates)
        op.create_check_constraint("ck_log_seguridad_roles", "log_seguridad",
            f"({predicate}) OR accion IN ('SUPERVISION_CLINICA', 'CONSULTA_INFORME')", schema="laboratorio")


def downgrade() -> None:
    raise NotImplementedError("Los roles con usuarios y trazabilidad requieren una migración correctiva explícita.")
