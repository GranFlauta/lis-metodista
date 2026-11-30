"""Conserva dos decimales en la Hemoglobina estimada del Hemograma."""
from alembic import op
import sqlalchemy as sa

from app.catalog.definitions import HEMOGRAMA

revision = "0024_precision_hemoglobina"
down_revision = "0023_roles_clinicos"
branch_labels = None
depends_on = None


def upgrade() -> None:
    parametro = next(p for p in HEMOGRAMA.parametros if p.codigo == "HEMOGLOBINA")
    resultado = op.get_bind().execute(sa.text("""
        UPDATE laboratorio.parametros AS p
        SET decimales = :decimales
        FROM laboratorio.estudio_versiones AS ev
        JOIN laboratorio.estudios AS e USING (id_estudio)
        WHERE p.id_estudio_version = ev.id_estudio_version
          AND e.codigo = :estudio
          AND p.codigo = :parametro
    """), {
        "decimales": parametro.decimales,
        "estudio": HEMOGRAMA.codigo,
        "parametro": parametro.codigo,
    })
    if resultado.rowcount < 1:
        raise RuntimeError("No se encontró HEMOGRAMA/HEMOGLOBINA para actualizar su precisión.")
    # No se reescriben resultados borrador ni snapshots publicados. Los borradores
    # se recalculan con la precisión vigente al evaluarse y en su siguiente guardado.


def downgrade() -> None:
    raise NotImplementedError("La precisión clínica corregida requiere una migración explícita posterior.")
