"""Canal de consulta de informes vigentes, sin snapshot crudo ni PDF descargable."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from app.api.deps import obtener_ip_cliente, registrar_evento_seguridad, require_auth
from app.api.informes import _documento_informe
from app.core.clock import ahora
from app.core.database import get_db
from app.core.errors import NoEncontradoError, ProhibidoError, ValidacionError
from app.core.roles import ROLES, role_name
from app.models.report import Informe
from app.models.user import Usuario
from app.reports.pdf import generar_paginas_informe
from app.schemas.consulta import ConsultaInformeLista
from app.schemas.resultado import VistaPreviaResponse

router = APIRouter(prefix="/api/consulta-informes", tags=["Consulta de informes"])
ZONA = ZoneInfo("America/La_Paz")


def require_reader(user: Usuario = Depends(require_auth)) -> Usuario:
    if role_name(user) not in ROLES:
        raise ProhibidoError()
    return user


@router.get("", response_model=ConsultaInformeLista)
def listar_consulta(
    response: Response,
    q: str | None = Query(None, max_length=100),
    estudio: str | None = Query(None, max_length=80),
    desde: date | None = None,
    hasta: date | None = None,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: Usuario = Depends(require_reader),
):
    if desde and hasta and hasta < desde:
        raise ValidacionError("La fecha final debe ser igual o posterior a la inicial.")
    query = db.query(Informe).filter(Informe.estado == "VIGENTE")
    if q and q.strip():
        term = f"%{q.strip()}%"
        patient = Informe.snapshot_json["paciente"]
        name = func.concat_ws(" ", patient["nombres"].astext, patient["apellido_paterno"].astext,
                              patient["apellido_materno"].astext)
        query = query.filter(or_(Informe.folio.ilike(term), name.ilike(term), patient["ci"].astext.ilike(term)))
    if estudio and estudio.strip():
        query = query.filter(Informe.snapshot_json["estudios"].contains([{"codigo": estudio.strip().upper()}]))
    if desde:
        query = query.filter(Informe.publicado_en >= datetime.combine(desde, time.min, tzinfo=ZONA))
    if hasta:
        query = query.filter(Informe.publicado_en < datetime.combine(hasta + timedelta(days=1), time.min, tzinfo=ZONA))
    total = query.count()
    rows = query.order_by(Informe.publicado_en.desc(), Informe.id_informe.desc()).offset(offset).limit(limit).all()
    items = []
    for report in rows:
        patient = report.snapshot_json.get("paciente") or {}
        items.append({"folio": report.folio,
            "paciente_nombre": " ".join(filter(None, [patient.get("nombres"), patient.get("apellido_paterno"), patient.get("apellido_materno")])),
            "paciente_ci": patient.get("ci"), "publicado_en": report.publicado_en,
            "estudios": [study.get("nombre") or study.get("codigo") or "" for study in report.snapshot_json.get("estudios", [])]})
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/estudios", response_model=list[dict[str, str]])
def estudios_consulta(db: Session = Depends(get_db), user: Usuario = Depends(require_reader)):
    return [dict(row) for row in db.execute(text("""
        SELECT item->>'codigo' AS codigo, MIN(item->>'nombre') AS nombre
        FROM laboratorio.informes i
        CROSS JOIN LATERAL jsonb_array_elements(i.snapshot_json->'estudios') item
        WHERE i.estado = 'VIGENTE' AND item->>'codigo' IS NOT NULL
        GROUP BY 1 ORDER BY 2
    """)).mappings()]


@router.get("/{folio}/paginas", response_model=VistaPreviaResponse)
def paginas_consulta(folio: str, request: Request, response: Response,
                     db: Session = Depends(get_db), user: Usuario = Depends(require_reader)):
    report = db.query(Informe).filter(Informe.folio == folio, Informe.estado == "VIGENTE").first()
    if report is None:
        raise NoEncontradoError("Informe vigente no encontrado.")
    document = _documento_informe(report)
    document["consulta"] = f"Consulta · {user.usuario} · {ahora().astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}"
    pages = generar_paginas_informe(document)
    registrar_evento_seguridad(db, accion="CONSULTA_INFORME", id_usuario=user.id_usuario,
        ip=obtener_ip_cliente(request), detalle={"id_informe": report.id_informe, "canal": "consulta"})
    db.commit()
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return pages
