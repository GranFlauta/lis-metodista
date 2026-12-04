"""Añade Serología con el Perfil Toxicológico cualitativo en orina."""
import json

from alembic import op
import sqlalchemy as sa

from app.catalog.definitions import SEROLOGIA

revision = "0026_serologia_toxicologica"
down_revision = "0025_presentacion_ego"
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()
    id_estudio = connection.execute(sa.text("""
        INSERT INTO laboratorio.estudios (
            codigo, nombre, categoria, seleccion_parcial, activo
        )
        VALUES (:codigo, :nombre, :categoria, :parcial, TRUE)
        ON CONFLICT (codigo) DO UPDATE
        SET nombre = EXCLUDED.nombre,
            categoria = EXCLUDED.categoria,
            seleccion_parcial = EXCLUDED.seleccion_parcial,
            activo = TRUE
        RETURNING id_estudio
    """), {
        "codigo": SEROLOGIA.codigo,
        "nombre": SEROLOGIA.nombre,
        "categoria": SEROLOGIA.categoria,
        "parcial": SEROLOGIA.seleccion_parcial,
    }).scalar_one()

    configuracion = json.dumps({
        "reglas": list(SEROLOGIA.reglas),
        "captura": SEROLOGIA.captura,
        "seleccion_campos": SEROLOGIA.seleccion_campos,
        "revision_catalogo": revision,
    }, ensure_ascii=False)
    id_version = connection.execute(sa.text("""
        SELECT id_estudio_version
        FROM laboratorio.estudio_versiones
        WHERE id_estudio = :estudio AND activa
        ORDER BY numero_version DESC
        LIMIT 1
        FOR UPDATE
    """), {"estudio": id_estudio}).scalar_one_or_none()
    if id_version is None:
        numero = connection.execute(sa.text("""
            SELECT COALESCE(MAX(numero_version), 0) + 1
            FROM laboratorio.estudio_versiones
            WHERE id_estudio = :estudio
        """), {"estudio": id_estudio}).scalar_one()
        id_version = connection.execute(sa.text("""
            INSERT INTO laboratorio.estudio_versiones (
                id_estudio, numero_version, configuracion_json, activa
            )
            VALUES (:estudio, :numero, CAST(:configuracion AS jsonb), TRUE)
            RETURNING id_estudio_version
        """), {
            "estudio": id_estudio,
            "numero": numero,
            "configuracion": configuracion,
        }).scalar_one()
    else:
        connection.execute(sa.text("""
            UPDATE laboratorio.estudio_versiones
            SET configuracion_json = CAST(:configuracion AS jsonb)
            WHERE id_estudio_version = :version
        """), {"version": id_version, "configuracion": configuracion})

    for orden, parametro in enumerate(SEROLOGIA.parametros, start=1):
        connection.execute(sa.text("""
            INSERT INTO laboratorio.parametros (
                id_estudio_version, codigo, nombre, grupo, tipo_campo,
                unidad_medida, decimales, formula_expresion, opciones,
                valor_defecto, requiere_confirmacion, metodo, muestra,
                obligatorio, orden_visualizacion
            )
            VALUES (
                :version, :codigo, :nombre, :grupo, :tipo,
                :unidad, :decimales, :formula, CAST(:opciones AS jsonb),
                :defecto, :confirmar, :metodo, :muestra,
                :obligatorio, :orden
            )
            ON CONFLICT (id_estudio_version, codigo) DO UPDATE
            SET nombre = EXCLUDED.nombre,
                grupo = EXCLUDED.grupo,
                tipo_campo = EXCLUDED.tipo_campo,
                unidad_medida = EXCLUDED.unidad_medida,
                decimales = EXCLUDED.decimales,
                formula_expresion = EXCLUDED.formula_expresion,
                opciones = EXCLUDED.opciones,
                valor_defecto = EXCLUDED.valor_defecto,
                requiere_confirmacion = EXCLUDED.requiere_confirmacion,
                metodo = EXCLUDED.metodo,
                muestra = EXCLUDED.muestra,
                obligatorio = EXCLUDED.obligatorio,
                orden_visualizacion = EXCLUDED.orden_visualizacion
        """), {
            "version": id_version,
            "codigo": parametro.codigo,
            "nombre": parametro.nombre,
            "grupo": parametro.grupo,
            "tipo": parametro.tipo,
            "unidad": parametro.unidad,
            "decimales": parametro.decimales,
            "formula": parametro.formula,
            "opciones": json.dumps(parametro.opciones, ensure_ascii=False),
            "defecto": parametro.defecto,
            "confirmar": parametro.confirmar,
            "metodo": parametro.metodo,
            "muestra": parametro.muestra,
            "obligatorio": parametro.obligatorio,
            "orden": orden,
        })


def downgrade() -> None:
    raise NotImplementedError(
        "No se elimina un estudio clínico que puede estar asociado a órdenes o informes."
    )
