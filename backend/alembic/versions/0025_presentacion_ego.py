"""Mueve OTROS de EGO a observaciones y activa su presentación especializada."""
import json

from alembic import op
import sqlalchemy as sa

from app.catalog.definitions import EGO

revision = "0025_presentacion_ego"
down_revision = "0024_precision_hemoglobina"
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(sa.text("""
        UPDATE laboratorio.estudio_versiones AS ev
        SET configuracion_json = jsonb_set(
            COALESCE(ev.configuracion_json, '{}'::jsonb),
            '{captura}',
            COALESCE(ev.configuracion_json->'captura', '{}'::jsonb) || CAST(:captura AS jsonb),
            TRUE
        )
        FROM laboratorio.estudios AS e
        WHERE ev.id_estudio = e.id_estudio AND e.codigo = :estudio
    """), {
        "captura": json.dumps(EGO.captura),
        "estudio": EGO.codigo,
    })

    # Los borradores editables conservan el texto anterior en el campo que lo
    # reemplaza. Las órdenes publicadas y sus snapshots no se modifican.
    connection.execute(sa.text("""
        WITH otros AS (
            SELECT rb.id_resultado, oe.id_orden_estudio, btrim(rb.valor_texto) AS valor
            FROM laboratorio.resultados_borrador AS rb
            JOIN laboratorio.orden_estudios AS oe
              ON oe.id_orden_estudio = rb.id_orden_estudio
            JOIN laboratorio.ordenes AS o
              ON o.id_orden = oe.id_orden
            JOIN laboratorio.parametros AS p
              ON p.id_parametro = rb.id_parametro
            JOIN laboratorio.estudio_versiones AS ev
              ON ev.id_estudio_version = p.id_estudio_version
            JOIN laboratorio.estudios AS e
              ON e.id_estudio = ev.id_estudio
            WHERE e.codigo = :estudio AND p.codigo = 'OTROS'
              AND rb.id_edicion IS NULL
              AND o.estado_trabajo IN ('INCOMPLETO', 'COMPLETO')
              AND rb.valor_texto IS NOT NULL AND btrim(rb.valor_texto) <> ''
        )
        UPDATE laboratorio.orden_estudios AS oe
        SET observaciones = CASE
            WHEN oe.observaciones IS NULL OR btrim(oe.observaciones) = ''
                THEN 'OTRO: ' || otros.valor
            ELSE rtrim(oe.observaciones) || E'\nOTRO: ' || otros.valor
        END
        FROM otros
        WHERE oe.id_orden_estudio = otros.id_orden_estudio
    """), {"estudio": EGO.codigo})

    connection.execute(sa.text("""
        DELETE FROM laboratorio.resultados_borrador AS rb
        USING laboratorio.orden_estudios AS oe,
              laboratorio.ordenes AS o,
              laboratorio.parametros AS p,
              laboratorio.estudio_versiones AS ev,
              laboratorio.estudios AS e
        WHERE rb.id_orden_estudio = oe.id_orden_estudio
          AND oe.id_orden = o.id_orden
          AND rb.id_parametro = p.id_parametro
          AND p.id_estudio_version = ev.id_estudio_version
          AND ev.id_estudio = e.id_estudio
          AND e.codigo = :estudio AND p.codigo = 'OTROS'
          AND rb.id_edicion IS NULL
          AND o.estado_trabajo IN ('INCOMPLETO', 'COMPLETO')
    """), {"estudio": EGO.codigo})


def downgrade() -> None:
    raise NotImplementedError("La migración de texto clínico a observaciones no se revierte automáticamente.")
