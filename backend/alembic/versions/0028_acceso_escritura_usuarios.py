"""Separa el acceso a la cuenta del permiso temporal de escritura clínica."""
from alembic import op
import sqlalchemy as sa

revision = "0028_acceso_escritura_usuarios"
down_revision = "0027_edicion_informe_papelera"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "usuarios",
        sa.Column("escritura_habilitada", sa.Boolean(), nullable=False, server_default=sa.true()),
        schema="laboratorio",
    )
    op.alter_column("usuarios", "escritura_habilitada", server_default=None, schema="laboratorio")


def downgrade() -> None:
    raise NotImplementedError(
        "La restricción de escritura tiene trazabilidad; su retiro requiere una migración correctiva explícita."
    )
