"""Vincula ediciones con sus informes publicados y limita la unicidad a vigentes."""
from alembic import op
import sqlalchemy as sa

revision = "0027_edicion_informe_papelera"
down_revision = "0026_serologia_toxicologica"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columnas_edicion = {
        columna["name"]
        for columna in inspector.get_columns("ediciones_informe", schema="laboratorio")
    }

    op.drop_index(
        "uq_informe_version_actual",
        table_name="informes",
        schema="laboratorio",
    )
    op.create_index(
        "uq_informe_version_actual",
        "informes",
        ["folio"],
        unique=True,
        schema="laboratorio",
        postgresql_where=sa.text("estado = 'VIGENTE'"),
    )

    if "id_informe_resultado" not in columnas_edicion:
        op.add_column(
            "ediciones_informe",
            sa.Column("id_informe_resultado", sa.BigInteger(), nullable=True),
            schema="laboratorio",
        )
    if "publicada_en" not in columnas_edicion:
        op.add_column(
            "ediciones_informe",
            sa.Column("publicada_en", sa.DateTime(timezone=True), nullable=True),
            schema="laboratorio",
        )

    fks_edicion = inspector.get_foreign_keys("ediciones_informe", schema="laboratorio")
    tiene_fk_resultado = any(
        fk["constrained_columns"] == ["id_informe_resultado"]
        and fk["referred_table"] == "informes"
        and fk["referred_schema"] == "laboratorio"
        for fk in fks_edicion
    )
    if not tiene_fk_resultado:
        op.create_foreign_key(
            "fk_edicion_resultado_informe",
            "ediciones_informe",
            "informes",
            ["id_informe_resultado"],
            ["id_informe"],
            source_schema="laboratorio",
            referent_schema="laboratorio",
        )

    op.drop_index(
        "uq_edicion_abierta",
        table_name="ediciones_informe",
        schema="laboratorio",
    )
    op.create_index(
        "uq_edicion_abierta",
        "ediciones_informe",
        ["id_informe_base"],
        unique=True,
        schema="laboratorio",
        postgresql_where=sa.text("publicada_en IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_edicion_abierta",
        table_name="ediciones_informe",
        schema="laboratorio",
    )
    op.create_index(
        "uq_edicion_abierta",
        "ediciones_informe",
        ["id_informe_base"],
        unique=True,
        schema="laboratorio",
    )
    op.drop_constraint(
        "fk_edicion_resultado_informe",
        "ediciones_informe",
        schema="laboratorio",
        type_="foreignkey",
    )
    op.drop_column("ediciones_informe", "publicada_en", schema="laboratorio")
    op.drop_column("ediciones_informe", "id_informe_resultado", schema="laboratorio")

    op.drop_index(
        "uq_informe_version_actual",
        table_name="informes",
        schema="laboratorio",
    )
    op.create_index(
        "uq_informe_version_actual",
        "informes",
        ["folio"],
        unique=True,
        schema="laboratorio",
        postgresql_where=sa.text("estado <> 'DESPLAZADO'"),
    )
