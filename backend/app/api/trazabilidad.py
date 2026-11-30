"""Consulta de actividad registrada; no expone valores clínicos ni credenciales."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import obtener_ip_cliente, registrar_evento_seguridad, require_supervisor
from app.core.database import get_db
from app.core.errors import ValidacionError
from app.core.roles import supervision_action
from app.models.user import Usuario
from app.schemas.consulta import TrazaLista

router = APIRouter(prefix="/api/trazabilidad", tags=["Trazabilidad"], dependencies=[Depends(require_supervisor)])
ZONA = ZoneInfo("America/La_Paz")
UNION = """
    SELECT 'SEGURIDAD:' || l.id_log AS id, 'SEGURIDAD'::text AS origen, l.accion,
           l.creado_en, l.id_usuario, i.folio
    FROM laboratorio.log_seguridad l
    LEFT JOIN laboratorio.informes i ON i.id_informe::text = l.detalle->>'id_informe'
    UNION ALL
    SELECT 'INFORME:' || e.id_evento, 'INFORME', e.accion, e.creado_en, e.id_usuario, e.folio
    FROM laboratorio.informe_eventos e
    UNION ALL
    SELECT 'COLABORACION:' || c.id_cambio, 'COLABORACION', 'APORTE', c.creado_en, c.id_usuario, c.folio
    FROM laboratorio.colaboracion_cambios c
"""


@router.get("/profesionales")
def profesionales(db: Session = Depends(get_db), user: Usuario = Depends(require_supervisor)):
    return [{"id": person.id_usuario, "nombre": " ".join(filter(None, [person.nombres, person.apellido_paterno, person.apellido_materno])),
             "rol": person.rol.nombre, "activo": person.activo}
            for person in db.query(Usuario).order_by(Usuario.apellido_paterno, Usuario.nombres).all()]


@router.get("", response_model=TrazaLista)
def listar_trazabilidad(request: Request, response: Response,
    id_usuario: int | None = Query(None, ge=1), desde: date | None = None, hasta: date | None = None,
    limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), user: Usuario = Depends(require_supervisor)):
    if desde and hasta and hasta < desde:
        raise ValidacionError("La fecha final debe ser igual o posterior a la inicial.")
    params = {"user": id_usuario,
              "start": datetime.combine(desde, time.min, tzinfo=ZONA) if desde else None,
              "end": datetime.combine(hasta + timedelta(days=1), time.min, tzinfo=ZONA) if hasta else None,
              "limit": limit, "offset": offset}
    base = "WITH actividad AS (" + UNION + """), filtrada AS (
        SELECT a.*, COALESCE(NULLIF(concat_ws(' ', u.nombres, u.apellido_paterno, u.apellido_materno), ''), 'Sistema') AS usuario_nombre
        FROM actividad a LEFT JOIN laboratorio.usuarios u ON u.id_usuario = a.id_usuario
        WHERE (CAST(:user AS bigint) IS NULL OR a.id_usuario = :user)
          AND (CAST(:start AS timestamptz) IS NULL OR a.creado_en >= :start)
          AND (CAST(:end AS timestamptz) IS NULL OR a.creado_en < :end)
    ) """
    total = db.execute(text(base + "SELECT COUNT(*) FROM filtrada"), params).scalar_one()
    items = [dict(row) for row in db.execute(text(base + "SELECT * FROM filtrada ORDER BY creado_en DESC, id DESC LIMIT :limit OFFSET :offset"), params).mappings()]
    registrar_evento_seguridad(db, accion=supervision_action(user), id_usuario=user.id_usuario,
        ip=obtener_ip_cliente(request), detalle={"recurso": "trazabilidad", "cantidad": len(items)})
    db.commit()
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    return {"items": items, "total": total, "limit": limit, "offset": offset}
