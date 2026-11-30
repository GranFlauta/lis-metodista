"""
Endpoints para Informes vigentes, correcciones versionadas, auditoría y Papelera/Reciclaje (Fase 4).
docs/DECISIONES.md §3, §4, §8:
- GET /api/informes (búsqueda por q de informes vigentes)
- GET /api/informes/papelera (búsqueda por q de Papelera y Reciclaje)
- GET /api/informes/{folio} (visualización de informe oficial inmutable)
- GET /api/informes/{folio}/historial (traza de auditoría append-only)
- GET /api/informes/{folio}/versiones (historial de versiones V1..V3)
- POST /api/informes/{folio}/papelera (mover a papelera con justificativo auditado)
- POST /api/informes/{folio}/reciclaje (movimiento permanente por versión)
- POST /api/informes/{folio}/ediciones (abrir corrección V2/V3)
- POST /api/informes/{folio}/ediciones/{id}/publicar (desplazar la base y publicar atómicamente)
"""
from __future__ import annotations
from app.api.deps import require_clinical

from datetime import datetime
from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_auth
from app.core.clock import ahora
from app.core.database import get_db
from app.core.errors import ConflictoError, NoEncontradoError, ProhibidoError, ValidacionError
from app.models.report import Informe, InformeEvento
from app.models.user import Usuario
from app.reports.pdf import generar_informe_pdf, generar_paginas_informe
from app.reports.presentation import estudios_para_informe
from app.schemas.resultado import (
    CalcularRequest,
    CapturaOrdenResponse,
    ResultadosUpdateRequest,
    VistaPreviaResponse,
)
from app.schemas.informe import (
    EdicionInformeResponse,
    InformeDetalleResponse,
    InformeEventoResponse,
    InformeItemResponse,
    JustificativoRequest,
    NuevaVersionRequest,
    PapeleraItemResponse,
)
from app.services.informes_service import (
    calcular_captura_edicion,
    cancelar_edicion_informe,
    crear_edicion_informe,
    guardar_captura_edicion,
    listar_informes,
    listar_papelera,
    mover_informe_a_papelera,
    obtener_eventos_folio,
    obtener_informe_por_folio,
    obtener_captura_edicion,
    publicar_edicion_informe,
    restaurar_informe_de_papelera,
)

router = APIRouter(prefix="/api/informes", tags=["Informes"], dependencies=[Depends(require_clinical)])


def _documento_informe(informe: Informe) -> dict[str, Any]:
    """Proyecta el snapshot sin modificarlo ni sustituir al responsable original."""
    snapshot = informe.snapshot_json
    paciente = snapshot.get("paciente") or {}
    orden = dict(snapshot.get("orden") or {})
    if not orden.get("creado_en") and informe.orden and informe.orden.creado_en:
        orden["creado_en"] = informe.orden.creado_en.isoformat()
    firmante = snapshot.get("firmante") or {}
    paciente_nombre = " ".join(filter(None, [paciente.get("nombres"), paciente.get("apellido_paterno"), paciente.get("apellido_materno")]))
    edad = f"{paciente['edad_anios']} años" if paciente.get("edad_anios") is not None else (f"{paciente['edad_meses']} meses" if paciente.get("edad_meses") else "")
    firmado_nombre = " ".join(filter(None, [firmante.get("nombres"), firmante.get("apellido_paterno"), firmante.get("apellido_materno")]))
    return {
        "aprobado": informe.estado == "VIGENTE",
        "folio": informe.folio,
        "numero_orden": orden.get("numero_orden_paciente"),
        "numero_version": informe.numero_version,
        "publicado_en": informe.publicado_en.isoformat(),
        "snapshot_sha256": informe.snapshot_sha256,
        "separador_decimal": snapshot.get("separador_decimal", ","),
        "paciente": {
            "nombre_completo": paciente_nombre,
            "ci": paciente.get("ci"),
            "sexo_texto": "Masculino" if paciente.get("sexo") == "M" else "Femenino" if paciente.get("sexo") == "F" else "—",
            "edad": edad,
        },
        "orden": orden,
        "firmante": {"nombre_completo": firmado_nombre, "matricula": firmante.get("matricula_profesional")},
        "estudios": snapshot.get("estudios") or [],
    }


@router.get("/{folio}/vista-previa", response_model=VistaPreviaResponse, summary="Consulta de pantalla del informe oficial")
def vista_previa_informe(
    folio: str,
    response: Response,
    version: Optional[int] = Query(None, ge=1, le=3),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    """Permite consultar versiones y restaurados sin habilitar PDF ni impresión."""
    informe = obtener_informe_por_folio(db, folio, numero_version=version)
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return generar_paginas_informe(_documento_informe(informe))


@router.get("/{folio}/pdf", response_class=Response, summary="Descargar o abrir PDF oficial")
def descargar_pdf_informe(
    folio: str,
    version: Optional[int] = Query(None, ge=1, le=3),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> Response:
    """Entrega exclusivamente la versión vigente y registra cada emisión para impresión."""
    if current_user.rol and current_user.rol.nombre == "VISITANTE":
        raise ProhibidoError("El rol visitante no tiene permiso para descargar o imprimir informes.")
    informe = obtener_informe_por_folio(db, folio, numero_version=version)
    if informe.estado != "VIGENTE":
        raise ProhibidoError("Solo se puede descargar o imprimir la versión vigente del informe.")
    documento = _documento_informe(informe)
    pdf = generar_informe_pdf(documento)
    db.add(InformeEvento(
        folio=informe.folio,
        numero_version=informe.numero_version,
        id_usuario=current_user.id_usuario,
        accion="IMPRESION",
        detalle={"formato": "PDF"},
        creado_en=ahora(),
    ))
    db.commit()
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="informe-{informe.folio}-v{informe.numero_version}.pdf"',
            "Cache-Control": "private, no-store, max-age=0",
            "Pragma": "no-cache",
        },
    )


def serializar_item_informe(inf: Informe) -> dict[str, Any]:
    pac = inf.orden.paciente if inf.orden else None
    pac_nombre = f"{pac.nombres} {pac.apellido_paterno}".strip() if pac else "Desconocido"
    firm = inf.firmante
    firm_nombre = f"{firm.nombres} {firm.apellido_paterno}".strip() if firm else "Desconocido"
    pub = inf.publicador
    pub_nombre = f"{pub.nombres} {pub.apellido_paterno}".strip() if pub else "Desconocido"

    return {
        "id_informe": inf.id_informe,
        "folio": inf.folio,
        "numero_version": inf.numero_version,
        "id_orden": inf.id_orden,
        "estado": inf.estado,
        "es_urgencia": inf.es_urgencia,
        "justificativo": inf.justificativo,
        "publicado_en": inf.publicado_en,
        "paciente_nombre": pac_nombre,
        "paciente_ci": pac.ci if pac else None,
        "firmante_nombre": firm_nombre,
        "publicador_nombre": pub_nombre,
        "snapshot_sha256": inf.snapshot_sha256,
    }


@router.get("", response_model=list[InformeItemResponse])
def listar_informes_endpoint(
    q: Optional[str] = Query(None, description="Buscar por folio, CI o nombre de paciente"),
    fecha_desde: Optional[datetime] = None,
    fecha_hasta: Optional[datetime] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> list[dict[str, Any]]:
    """Lista informes oficiales con filtros de búsqueda."""
    informes = listar_informes(
        db,
        q=q,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        limit=limit,
        offset=offset,
    )
    return [serializar_item_informe(inf) for inf in informes]


@router.get("/papelera", response_model=list[PapeleraItemResponse])
def listar_papelera_endpoint(
    q: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> list[dict[str, Any]]:
    """Lista todos los informes en papelera o reciclaje con su justificación."""
    return listar_papelera(db, q=q, limit=limit, offset=offset)


@router.get("/{folio}", response_model=InformeDetalleResponse)
def obtener_informe_endpoint(
    folio: str,
    version: Optional[int] = Query(None, ge=1, le=3),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    """Obtiene el detalle completo del informe oficial inmutable con snapshot JSON."""
    informe = obtener_informe_por_folio(db, folio, numero_version=version)
    eventos = obtener_eventos_folio(db, folio)

    # Buscar todas las versiones existentes del folio
    versiones_db = (
        db.query(Informe)
        .filter(Informe.folio == folio)
        .order_by(Informe.numero_version.asc())
        .all()
    )
    versiones_list = [
        {
            "id_informe": v.id_informe,
            "numero_version": v.numero_version,
            "estado": v.estado,
            "publicado_en": v.publicado_en.isoformat(),
            "snapshot_sha256": v.snapshot_sha256,
        }
        for v in versiones_db
    ]

    eventos_list = [
        {
            "id_evento": ev.id_evento,
            "folio": ev.folio,
            "numero_version": ev.numero_version,
            "accion": ev.accion,
            "justificativo": ev.justificativo,
            "detalle": ev.detalle,
            "id_usuario": ev.id_usuario,
            "usuario_nombre": f"{ev.usuario.nombres} {ev.usuario.apellido_paterno}".strip() if ev.usuario else "Sistema",
            "creado_en": ev.creado_en,
        }
        for ev in eventos
    ]

    firm = informe.firmante
    pub = informe.publicador

    return {
        "id_informe": informe.id_informe,
        "folio": informe.folio,
        "numero_version": informe.numero_version,
        "id_orden": informe.id_orden,
        "estado": informe.estado,
        "es_urgencia": informe.es_urgencia,
        "justificativo": informe.justificativo,
        "publicado_en": informe.publicado_en,
        "snapshot_json": informe.snapshot_json,
        "estudios_informe": estudios_para_informe(informe.snapshot_json.get("estudios") or []),
        "snapshot_sha256": informe.snapshot_sha256,
        "firmante": {
            "id_usuario": firm.id_usuario,
            "usuario": firm.usuario,
            "nombres": firm.nombres,
            "apellido_paterno": firm.apellido_paterno,
            "matricula_profesional": firm.matricula_profesional,
        } if firm else {},
        "publicador": {
            "id_usuario": pub.id_usuario,
            "usuario": pub.usuario,
            "nombres": pub.nombres,
            "apellido_paterno": pub.apellido_paterno,
        } if pub else {},
        "eventos": eventos_list,
        "versiones_disponibles": versiones_list,
    }


@router.get("/{folio}/historial", response_model=list[InformeEventoResponse])
def obtener_historial_endpoint(
    folio: str,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> list[dict[str, Any]]:
    """Obtiene la traza de auditoría append-only para el folio especificado."""
    # Verificar que el folio existe
    obtener_informe_por_folio(db, folio)
    eventos = obtener_eventos_folio(db, folio)
    return [
        {
            "id_evento": ev.id_evento,
            "folio": ev.folio,
            "numero_version": ev.numero_version,
            "accion": ev.accion,
            "justificativo": ev.justificativo,
            "detalle": ev.detalle,
            "id_usuario": ev.id_usuario,
            "usuario_nombre": f"{ev.usuario.nombres} {ev.usuario.apellido_paterno}".strip() if ev.usuario else "Sistema",
            "creado_en": ev.creado_en,
        }
        for ev in eventos
    ]


@router.post("/{folio}/papelera", response_model=InformeItemResponse)
def mover_a_papelera_endpoint(
    folio: str,
    body: JustificativoRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    """
    Envía un informe oficial a la papelera lógica (D-73).
    Solo el firmante original puede hacerlo, con justificativo obligatorio.
    """
    informe = mover_informe_a_papelera(
        db,
        folio=folio,
        current_user=current_user,
        justificativo=body.justificativo,
    )
    return serializar_item_informe(informe)


@router.post("/{folio}/restaurar", response_model=InformeItemResponse, deprecated=True)
@router.post("/{folio}/reciclaje", response_model=InformeItemResponse)
def mover_a_reciclaje_endpoint(
    folio: str,
    body: JustificativoRequest,
    version: Optional[int] = Query(None, ge=1, le=3),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    """Mueve permanentemente un informe de Papelera a Reciclaje."""
    informe = restaurar_informe_de_papelera(
        db,
        folio=folio,
        current_user=current_user,
        justificativo=body.justificativo,
        numero_version=version,
    )
    return serializar_item_informe(informe)


@router.post("/{folio}/ediciones", response_model=EdicionInformeResponse, status_code=status.HTTP_201_CREATED)
def crear_edicion_informe_endpoint(
    folio: str,
    body: NuevaVersionRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    """Abre un borrador de corrección basado en la versión vigente."""
    edicion, captura = crear_edicion_informe(
        db,
        folio=folio,
        current_user=current_user,
        justificativo=body.justificativo,
    )
    return {
        "id_edicion": edicion.id_edicion,
        "folio": folio,
        "id_informe_base": edicion.id_informe_base,
        "id_orden": edicion.informe_base.id_orden,
        "numero_version_base": edicion.informe_base.numero_version,
        "numero_version_siguiente": edicion.informe_base.numero_version + 1,
        "justificativo": edicion.justificativo,
        "captura": captura,
    }


@router.get(
    "/{folio}/ediciones/{id_edicion}/captura",
    response_model=CapturaOrdenResponse,
)
def obtener_captura_edicion_endpoint(
    folio: str,
    id_edicion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    return obtener_captura_edicion(db, folio, id_edicion, current_user)


@router.post(
    "/{folio}/ediciones/{id_edicion}/calcular",
    response_model=CapturaOrdenResponse,
)
def calcular_captura_edicion_endpoint(
    folio: str,
    id_edicion: int,
    body: CalcularRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    captura = calcular_captura_edicion(
        db,
        folio,
        id_edicion,
        current_user,
        valores=body.valores,
        rangos_override=body.rangos_override,
        unidades_override=body.unidades_override,
    )
    return captura


@router.post(
    "/{folio}/ediciones/{id_edicion}/vista-previa",
    response_model=VistaPreviaResponse,
    summary="Vista previa de una corrección sin publicar",
)
def vista_previa_edicion_informe_endpoint(
    folio: str,
    id_edicion: int,
    body: CalcularRequest,
    response: Response,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    captura = calcular_captura_edicion(
        db,
        folio,
        id_edicion,
        current_user,
        valores=body.valores,
        rangos_override=body.rangos_override,
        unidades_override=body.unidades_override,
    )
    informe_base = obtener_informe_por_folio(db, folio)
    documento = _documento_informe(informe_base)
    documento.update({
        "aprobado": False,
        "numero_version": informe_base.numero_version + 1,
        "publicado_en": None,
        "snapshot_sha256": None,
        "estudios": estudios_para_informe(captura["estudios"]),
    })
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    paginas = generar_paginas_informe(documento)
    return paginas


@router.put(
    "/{folio}/ediciones/{id_edicion}/resultados",
    response_model=CapturaOrdenResponse,
)
def guardar_captura_edicion_endpoint(
    folio: str,
    id_edicion: int,
    body: ResultadosUpdateRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    if body.observaciones_estudios is not None or body.observaciones_orden is not None or body.etiquetas_estudios is not None:
        raise ValidacionError("La edición de un informe solo admite correcciones de resultados y referencias.")
    captura = guardar_captura_edicion(
        db,
        folio,
        id_edicion,
        current_user,
        valores=body.valores,
        rangos_override=body.rangos_override,
        unidades_override=body.unidades_override,
    )
    return captura


@router.delete(
    "/{folio}/ediciones/{id_edicion}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def cancelar_edicion_informe_endpoint(
    folio: str,
    id_edicion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> Response:
    cancelar_edicion_informe(db, folio, id_edicion, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{folio}/ediciones/{id_edicion}/publicar",
    response_model=InformeItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def publicar_edicion_informe_endpoint(
    folio: str,
    id_edicion: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    informe = publicar_edicion_informe(db, folio, id_edicion, current_user)
    return serializar_item_informe(informe)


@router.post("/{folio}/versiones", response_model=InformeItemResponse, status_code=status.HTTP_201_CREATED)
def crear_nueva_version_endpoint(
    folio: str,
    body: NuevaVersionRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(require_auth),
) -> dict[str, Any]:
    raise ConflictoError(
        "La publicación directa de versiones está deshabilitada. Abra una edición, corrija los resultados y publíquela."
    )
