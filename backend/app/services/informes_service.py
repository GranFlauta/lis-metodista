"""
Servicio central de Informes Oficiales, Publicación, Versiones V1-V3 y Papelera Lógica Auditada.
Alineado con docs/DECISIONES.md §3, §4, §8 y db/init/001_schema.sql.
"""
from __future__ import annotations
from app.core.roles import JEFE_BIOQUIMICO, WORKING_ROLES, role_name


import hashlib
import json
from datetime import datetime
from typing import Any
from sqlalchemy import text, desc, or_
from sqlalchemy.orm import Session

from app.core.clock import ahora
from app.core.errors import (
    ConflictoError,
    NoEncontradoError,
    ProhibidoError,
    ValidacionError,
)
from app.models.catalog import Parametro
from app.models.order import Orden, OrdenEstudio
from app.models.report import EdicionInforme, Folio, Informe, InformeEvento, Delegacion
from app.models.result import LaboratorioConfig, ResultadoBorrador
from app.models.user import Usuario
from app.services.evaluacion_service import evaluar_captura_orden, guardar_resultados_orden
from app.reports.presentation import estudios_para_informe


def calcular_hash_snapshot(snapshot: dict[str, Any]) -> str:
    """Calcula el hash SHA-256 canónico del snapshot JSON (claves ordenadas, UTF-8)."""
    canon_bytes = json.dumps(snapshot, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canon_bytes).hexdigest()


def publicar_orden(
    db: Session,
    id_orden: int,
    current_user: Usuario,
    justificativo_urgencia: str | None = None,
) -> Informe:
    """
    Publica la proyección no vacía de una orden con folio oficial secuencial inmutable.
    - Valida permisos (autor, colaborador delegado o urgencia justificada).
    - Las observaciones finales son opcionales; no se inventan textos para publicar.
    - Publica la misma proyección no vacía de la vista previa; los campos no utilizados se omiten.
    - Reserva folio atómicamente con `siguiente_folio()`.
    - Congela snapshot JSON inmutable y registra evento append-only PUBLICACION / URGENCIA.
    """
    es_admin = role_name(current_user) not in WORKING_ROLES
    if es_admin:
        raise ProhibidoError("El administrador no puede publicar órdenes clínicas.")

    orden = db.query(Orden).filter(Orden.id_orden == id_orden).with_for_update().first()
    if not orden:
        raise NoEncontradoError(f"Orden con id {id_orden} no encontrada.")

    if orden.bloqueada:
        raise ConflictoError("La orden se encuentra bloqueada por otra operación o concurrencia.")

    if orden.estado_trabajo == "PUBLICADA":
        raise ConflictoError("Esta orden ya ha sido publicada oficialmente.")

    # 1. Comprobar permisos
    es_autor = (orden.id_usuario_autor == current_user.id_usuario)
    es_urgencia = False

    if not es_autor:
        if role_name(current_user) == JEFE_BIOQUIMICO:
            raise ProhibidoError(
                "El/la encargado/a puede supervisar esta orden, pero sólo puede publicar sus propias órdenes."
            )
        # Verificar si es colaborador con delegación aceptada
        delegacion = (
            db.query(Delegacion)
            .filter(
                Delegacion.id_orden == id_orden,
                Delegacion.id_usuario_colaborador == current_user.id_usuario,
                Delegacion.estado == "ACEPTADA",
            )
            .first()
        )
        if not delegacion:
            # Si no es autor ni colaborador delegado, solo puede publicar bajo modalidad de urgencia con justificativo
            if not justificativo_urgencia or len(justificativo_urgencia.strip()) < 5:
                raise ProhibidoError(
                    "Solo el autor original o un colaborador con delegación aceptada puede publicar la orden. "
                    "Para publicar por urgencia debe incluir un justificativo de al menos 5 caracteres."
                )
            es_urgencia = True

    # 2. Comprobar que tenga estudios
    if not orden.estudios or len(orden.estudios) == 0:
        raise ValidacionError("La orden no tiene estudios a realizar.")

    # 4. Construir y validar captura de resultados
    captura = evaluar_captura_orden(orden)
    completitud = captura["completitud"]
    publicacion = captura["publicacion"]

    if publicacion["errores_bloqueantes"]:
        nombres_err = ", ".join(publicacion["errores_bloqueantes"])
        raise ValidacionError(f"Existen errores de validación en los resultados: {nombres_err}.")
    estudios_publicados = estudios_para_informe(captura["estudios"])
    if not estudios_publicados:
        raise ValidacionError("Registre al menos un resultado antes de publicar el informe.")

    # 5. Generar Snapshot inmutable
    now = ahora()
    paciente = orden.paciente
    firmante = orden.autor
    publicador = current_user
    config_decimal = db.query(LaboratorioConfig).filter(LaboratorioConfig.clave == "separador_decimal").first()

    snapshot: dict[str, Any] = {
        "version_schema": 1,
        "separador_decimal": config_decimal.valor if config_decimal else ",",
        "fecha_publicacion": now.isoformat(),
        "paciente": {
            "id_paciente": paciente.id_paciente,
            "ci": paciente.ci,
            "nombres": paciente.nombres,
            "apellido_paterno": paciente.apellido_paterno,
            "apellido_materno": paciente.apellido_materno,
            "sexo": paciente.sexo,
            "fecha_nacimiento": paciente.fecha_nacimiento.isoformat() if paciente.fecha_nacimiento else None,
            "edad_anios": orden.edad_anios,
            "edad_meses": orden.edad_meses,
        },
        "orden": {
            "id_orden": orden.id_orden,
            "numero_orden_paciente": orden.numero_orden_paciente,
            "fecha_solicitud": orden.fecha_solicitud.isoformat() if orden.fecha_solicitud else None,
            "creado_en": orden.creado_en.isoformat() if orden.creado_en else None,
            "fecha_hora_toma_muestra": orden.fecha_hora_toma_muestra.isoformat() if orden.fecha_hora_toma_muestra else None,
            "medico_solicitante": orden.medico_solicitante,
            "origen_solicitud": orden.origen_solicitud,
            "pieza": orden.pieza,
            "observaciones": orden.observaciones,
        },
        "firmante": {
            "id_usuario": firmante.id_usuario,
            "usuario": firmante.usuario,
            "nombres": firmante.nombres,
            "apellido_paterno": firmante.apellido_paterno,
            "apellido_materno": firmante.apellido_materno,
            "matricula_profesional": firmante.matricula_profesional,
        },
        "publicador": {
            "id_usuario": publicador.id_usuario,
            "usuario": publicador.usuario,
            "nombres": publicador.nombres,
            "apellido_paterno": publicador.apellido_paterno,
        },
        "estudios": estudios_publicados,
        "es_urgencia": es_urgencia,
        "justificativo": justificativo_urgencia.strip() if (es_urgencia and justificativo_urgencia) else None,
    }

    snapshot_sha256 = calcular_hash_snapshot(snapshot)

    # 6. Reservar folio atómico de PostgreSQL
    folio = db.execute(text("SELECT siguiente_folio()")).scalar_one()

    # 7. Crear fila de informe oficial
    informe = Informe(
        folio=folio,
        numero_version=1,
        id_orden=orden.id_orden,
        estado="VIGENTE",
        id_usuario_firmante=firmante.id_usuario,
        id_usuario_publicador=publicador.id_usuario,
        es_urgencia=es_urgencia,
        justificativo=justificativo_urgencia.strip() if (es_urgencia and justificativo_urgencia) else None,
        snapshot_json=snapshot,
        snapshot_sha256=snapshot_sha256,
        publicado_en=now,
    )
    db.add(informe)
    db.flush()

    # 8. Registrar evento de auditoría append-only
    accion_evento = "URGENCIA" if es_urgencia else "PUBLICACION"
    evento = InformeEvento(
        folio=folio,
        numero_version=1,
        id_usuario=publicador.id_usuario,
        accion=accion_evento,
        justificativo=justificativo_urgencia.strip() if (es_urgencia and justificativo_urgencia) else None,
        detalle={
            "id_orden": orden.id_orden,
            "numero_version": 1,
            "publicacion_parcial": not completitud["completo"],
            "resultados_incluidos": publicacion["resultados_incluidos"],
            "estudios_incluidos": publicacion["estudios_incluidos"],
            "estudios_omitidos": publicacion["estudios_omitidos"],
        },
        creado_en=now,
    )
    db.add(evento)

    # 9. Actualizar estado de la orden
    orden.estado_trabajo = "PUBLICADA"
    orden.actualizado_en = now

    db.commit()
    db.refresh(informe)
    return informe


def mover_informe_a_papelera(
    db: Session,
    folio: str,
    current_user: Usuario,
    justificativo: str,
) -> Informe:
    """
    Envía un informe oficial a la papelera lógica con justificación obligatoria.
    - Cumple regla de negocio D-73: 'solo el firmante, justificativo obligatorio. El folio se va con el informe y no se reasigna.'
    - Cumple inmutabilidad: el trigger de BD permite cambiar estado a PAPELERA sin tocar el snapshot.
    """
    if role_name(current_user) not in WORKING_ROLES:
        raise ProhibidoError("Sólo un bioquímico puede modificar sus informes.")

    if not justificativo or len(justificativo.strip()) < 5:
        raise ValidacionError("El justificativo para enviar el informe a la papelera es obligatorio (mínimo 5 caracteres).")

    informe = (
        db.query(Informe)
        .filter(Informe.folio == folio, Informe.estado == "VIGENTE")
        .first()
    )
    if not informe:
        # Verificar si ya está en papelera
        inf_pap = db.query(Informe).filter(Informe.folio == folio, Informe.estado == "PAPELERA").first()
        if inf_pap:
            raise ConflictoError(f"El informe {folio} ya se encuentra en la papelera.")
        raise NoEncontradoError(f"Informe {folio} no encontrado o no está en un estado elegible para papelera.")

    if informe.id_usuario_firmante != current_user.id_usuario:
        raise ProhibidoError("Solo el bioquímico firmante original del informe puede enviarlo a la papelera.")

    now = ahora()
    estado_anterior = informe.estado
    informe.estado = "PAPELERA"

    # Registrar evento de auditoría obligatorio
    evento = InformeEvento(
        folio=folio,
        numero_version=informe.numero_version,
        id_usuario=current_user.id_usuario,
        accion="PAPELERA",
        justificativo=justificativo.strip(),
        detalle={"estado_anterior": estado_anterior, "numero_version": informe.numero_version},
        creado_en=now,
    )
    db.add(evento)
    db.commit()
    db.refresh(informe)
    return informe


def restaurar_informe_de_papelera(
    db: Session,
    folio: str,
    current_user: Usuario,
    justificativo: str,
    numero_version: int | None = None,
) -> Informe:
    """
    Mueve un informe de Papelera a Reciclaje de forma permanente.
    Solo el firmante puede hacerlo, con justificativo obligatorio.
    """
    if role_name(current_user) not in WORKING_ROLES:
        raise ProhibidoError("Sólo un bioquímico puede modificar sus informes.")

    if not justificativo or len(justificativo.strip()) < 5:
        raise ValidacionError("El justificativo para mover el informe a Reciclaje es obligatorio (mínimo 5 caracteres).")

    consulta = db.query(Informe).filter(
        Informe.folio == folio,
        Informe.estado == "PAPELERA",
    )
    if numero_version is not None:
        consulta = consulta.filter(Informe.numero_version == numero_version)
    else:
        consulta = consulta.order_by(Informe.numero_version.desc())
    informe = consulta.with_for_update().first()
    if not informe:
        raise NoEncontradoError(f"Informe {folio} no encontrado en la papelera.")

    if informe.id_usuario_firmante != current_user.id_usuario:
        raise ProhibidoError("Solo el bioquímico firmante original del informe puede moverlo a Reciclaje.")

    now = ahora()
    informe.estado = "RECICLAJE"

    evento = InformeEvento(
        folio=folio,
        numero_version=informe.numero_version,
        id_usuario=current_user.id_usuario,
        accion="RESTAURACION",
        justificativo=justificativo.strip(),
        detalle={"numero_version": informe.numero_version},
        creado_en=now,
    )
    db.add(evento)
    db.commit()
    db.refresh(informe)
    return informe


def crear_edicion_informe(
    db: Session,
    folio: str,
    current_user: Usuario,
    justificativo: str,
) -> tuple[EdicionInforme, dict[str, Any]]:
    if role_name(current_user) not in WORKING_ROLES:
        raise ProhibidoError("Sólo un bioquímico puede modificar sus informes.")

    if not justificativo or len(justificativo.strip()) < 5:
        raise ValidacionError("El justificativo para editar el informe es obligatorio (mínimo 5 caracteres).")

    informe_actual = (
        db.query(Informe)
        .filter(Informe.folio == folio, Informe.estado == "VIGENTE")
        .with_for_update()
        .first()
    )
    if not informe_actual:
        raise NoEncontradoError(f"No se encontró una versión VIGENTE para el folio {folio}.")

    if informe_actual.id_usuario_firmante != current_user.id_usuario:
        raise ProhibidoError("Solo el bioquímico firmante original puede editar este informe.")

    if informe_actual.numero_version >= 3:
        raise ConflictoError(
            "Se ha alcanzado el límite máximo de 3 versiones para este folio. Cree una orden nueva."
        )

    edicion = (
        db.query(EdicionInforme)
        .filter(
            EdicionInforme.id_informe_base == informe_actual.id_informe,
            EdicionInforme.publicada_en.is_(None),
        )
        .with_for_update()
        .first()
    )
    if edicion:
        if edicion.id_usuario != current_user.id_usuario or edicion.justificativo != justificativo.strip():
            raise ConflictoError("Ya existe una edición abierta para este informe.")
        return edicion, evaluar_captura_orden(informe_actual.orden, id_edicion=edicion.id_edicion)

    edicion_previa = None
    if informe_actual.numero_version > 1:
        edicion_previa = (
            db.query(EdicionInforme)
            .filter(EdicionInforme.id_informe_resultado == informe_actual.id_informe)
            .first()
        )
        if not edicion_previa:
            raise ConflictoError(
                "Esta versión no tiene una edición de captura vinculada; no se puede continuar el versionado de forma segura."
            )

    filas_origen = (
        db.query(ResultadoBorrador)
        .join(OrdenEstudio)
        .filter(
            OrdenEstudio.id_orden == informe_actual.id_orden,
            ResultadoBorrador.id_edicion == (edicion_previa.id_edicion if edicion_previa else None),
        )
        .all()
    )
    if not filas_origen:
        raise ConflictoError("No hay resultados de captura vinculados para iniciar una edición segura.")

    edicion = EdicionInforme(
        id_informe_base=informe_actual.id_informe,
        id_usuario=current_user.id_usuario,
        justificativo=justificativo.strip(),
        creada_en=ahora(),
    )
    db.add(edicion)
    db.flush()

    for fila in filas_origen:
        db.add(ResultadoBorrador(
            id_orden_estudio=fila.id_orden_estudio,
            id_edicion=edicion.id_edicion,
            id_parametro=fila.id_parametro,
            valor_numerico=fila.valor_numerico,
            valor_texto=fila.valor_texto,
            unidad_override=fila.unidad_override,
            es_calculado=fila.es_calculado,
            calculable=fila.calculable,
            confirmado=fila.confirmado,
            ref_inferior_override=fila.ref_inferior_override,
            ref_superior_override=fila.ref_superior_override,
            ref_texto_override=fila.ref_texto_override,
            ref_modificada=fila.ref_modificada,
            actualizado_por=current_user.id_usuario,
            actualizado_en=ahora(),
        ))

    db.flush()
    captura = evaluar_captura_orden(informe_actual.orden, id_edicion=edicion.id_edicion)
    db.commit()
    db.refresh(edicion)
    return edicion, captura


def _obtener_edicion_abierta(
    db: Session,
    folio: str,
    id_edicion: int,
    current_user: Usuario,
    bloquear: bool = False,
) -> tuple[EdicionInforme, Informe]:
    edicion_ref = (
        db.query(EdicionInforme)
        .join(Informe, Informe.id_informe == EdicionInforme.id_informe_base)
        .filter(EdicionInforme.id_edicion == id_edicion, Informe.folio == folio)
        .first()
    )
    if not edicion_ref:
        raise NoEncontradoError("No se encontró la edición solicitada.")

    informe_query = db.query(Informe).filter(Informe.id_informe == edicion_ref.id_informe_base)
    if bloquear:
        informe_query = informe_query.with_for_update()
    informe = informe_query.first()
    edicion_query = db.query(EdicionInforme).filter(EdicionInforme.id_edicion == id_edicion)
    if bloquear:
        edicion_query = edicion_query.with_for_update()
    edicion = edicion_query.first()
    if not informe or not edicion:
        raise NoEncontradoError("No se encontró la edición solicitada.")
    if informe.id_usuario_firmante != current_user.id_usuario:
        raise ProhibidoError("Solo el bioquímico firmante original puede consultar o modificar esta edición.")
    if edicion.publicada_en is not None or informe.estado != "VIGENTE":
        raise ConflictoError("La edición ya fue publicada o su informe base dejó de estar vigente.")
    return edicion, informe


def obtener_captura_edicion(
    db: Session,
    folio: str,
    id_edicion: int,
    current_user: Usuario,
) -> dict[str, Any]:
    edicion, informe = _obtener_edicion_abierta(db, folio, id_edicion, current_user)
    return evaluar_captura_orden(informe.orden, id_edicion=edicion.id_edicion)


def calcular_captura_edicion(
    db: Session,
    folio: str,
    id_edicion: int,
    current_user: Usuario,
    valores: dict[str, Any],
    rangos_override: dict[str, Any] | None = None,
    unidades_override: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    edicion, informe = _obtener_edicion_abierta(db, folio, id_edicion, current_user)
    return evaluar_captura_orden(
        informe.orden,
        valores_simulados=valores,
        overrides_simulados=rangos_override,
        unidades_simuladas=unidades_override,
        id_edicion=edicion.id_edicion,
    )


def guardar_captura_edicion(
    db: Session,
    folio: str,
    id_edicion: int,
    current_user: Usuario,
    valores: dict[str, Any],
    rangos_override: dict[str, Any] | None = None,
    unidades_override: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    edicion, informe = _obtener_edicion_abierta(db, folio, id_edicion, current_user, bloquear=True)
    return guardar_resultados_orden(
        db,
        informe.orden,
        valores,
        current_user,
        rangos_override=rangos_override,
        unidades_override=unidades_override,
        id_edicion=edicion.id_edicion,
    )


def cancelar_edicion_informe(
    db: Session,
    folio: str,
    id_edicion: int,
    current_user: Usuario,
) -> None:
    edicion, _ = _obtener_edicion_abierta(db, folio, id_edicion, current_user, bloquear=True)
    db.delete(edicion)
    db.commit()


def publicar_edicion_informe(
    db: Session,
    folio: str,
    id_edicion: int,
    current_user: Usuario,
) -> Informe:
    edicion_ref = (
        db.query(EdicionInforme)
        .join(Informe, Informe.id_informe == EdicionInforme.id_informe_base)
        .filter(EdicionInforme.id_edicion == id_edicion, Informe.folio == folio)
        .first()
    )
    if not edicion_ref:
        raise NoEncontradoError("No se encontró la edición solicitada.")

    informe_actual = (
        db.query(Informe)
        .filter(Informe.id_informe == edicion_ref.id_informe_base)
        .with_for_update()
        .first()
    )
    edicion = (
        db.query(EdicionInforme)
        .filter(EdicionInforme.id_edicion == id_edicion)
        .with_for_update()
        .first()
    )
    if not informe_actual or not edicion:
        raise NoEncontradoError("No se encontró la edición solicitada.")
    if informe_actual.id_usuario_firmante != current_user.id_usuario:
        raise ProhibidoError("Solo el bioquímico firmante original puede publicar esta edición.")
    if edicion.publicada_en is not None:
        informe_publicado = db.query(Informe).filter(
            Informe.id_informe == edicion.id_informe_resultado
        ).first()
        if informe_publicado:
            return informe_publicado
        raise ConflictoError("La edición está marcada como publicada, pero no se encontró el informe resultante.")
    if informe_actual.estado != "VIGENTE":
        raise ConflictoError("El informe base dejó de estar vigente.")
    if informe_actual.numero_version >= 3:
        raise ConflictoError("Se ha alcanzado el límite máximo de 3 versiones para este folio. Cree una orden nueva.")

    captura = evaluar_captura_orden(informe_actual.orden, id_edicion=edicion.id_edicion)
    if captura["publicacion"]["errores_bloqueantes"]:
        raise ValidacionError(
            "La edición contiene errores clínicos que deben corregirse antes de publicar: "
            + ", ".join(captura["publicacion"]["errores_bloqueantes"])
        )
    estudios_publicados = estudios_para_informe(captura["estudios"])
    if not estudios_publicados:
        raise ValidacionError("La edición no contiene resultados clínicos para publicar.")

    ahora_publicacion = ahora()
    nueva_version_num = informe_actual.numero_version + 1
    nuevo_snapshot = dict(informe_actual.snapshot_json)
    nuevo_snapshot.update({
        "numero_version": nueva_version_num,
        "fecha_edicion": ahora_publicacion.isoformat(),
        "justificativo_version": edicion.justificativo,
        "estudios": estudios_publicados,
    })
    nuevo_informe = Informe(
        folio=folio,
        numero_version=nueva_version_num,
        id_orden=informe_actual.id_orden,
        estado="VIGENTE",
        id_usuario_firmante=informe_actual.id_usuario_firmante,
        id_usuario_publicador=current_user.id_usuario,
        es_urgencia=False,
        justificativo=edicion.justificativo,
        snapshot_json=nuevo_snapshot,
        snapshot_sha256=calcular_hash_snapshot(nuevo_snapshot),
        publicado_en=ahora_publicacion,
    )

    informe_actual.estado = "PAPELERA"
    db.flush()
    db.add(nuevo_informe)
    db.flush()
    edicion.id_informe_resultado = nuevo_informe.id_informe
    edicion.publicada_en = ahora_publicacion

    db.add(InformeEvento(
        folio=folio,
        numero_version=informe_actual.numero_version,
        id_usuario=current_user.id_usuario,
        accion="PAPELERA",
        justificativo=edicion.justificativo,
        detalle={
            "estado_anterior": "VIGENTE",
            "numero_version": informe_actual.numero_version,
            "id_edicion": edicion.id_edicion,
        },
        creado_en=ahora_publicacion,
    ))
    db.add(InformeEvento(
        folio=folio,
        numero_version=nueva_version_num,
        id_usuario=current_user.id_usuario,
        accion=f"EDICION_V{nueva_version_num}",
        justificativo=edicion.justificativo,
        detalle={
            "version_previa": informe_actual.numero_version,
            "version_nueva": nueva_version_num,
            "id_edicion": edicion.id_edicion,
        },
        creado_en=ahora_publicacion,
    ))

    db.commit()
    db.refresh(nuevo_informe)
    return nuevo_informe


def listar_informes(
    db: Session,
    q: str | None = None,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Informe]:
    """Lista informes aplicando filtros de búsqueda por folio, paciente o fechas."""
    query = db.query(Informe).join(Informe.orden).join(Orden.paciente)
    query = query.filter(Informe.estado == "VIGENTE")

    if q and q.strip():
        term = f"%{q.strip().lower()}%"
        query = query.filter(
            or_(
                Informe.folio.ilike(term),
                Orden.paciente.has(text("LOWER(nombres) LIKE :t OR LOWER(apellido_paterno) LIKE :t OR ci LIKE :t").bindparams(t=term)),
            )
        )

    if fecha_desde:
        query = query.filter(Informe.publicado_en >= fecha_desde)
    if fecha_hasta:
        query = query.filter(Informe.publicado_en <= fecha_hasta)

    return query.order_by(desc(Informe.publicado_en)).offset(offset).limit(limit).all()


def listar_papelera(
    db: Session,
    q: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Devuelve los informes en PAPELERA o RECICLAJE con su último motivo y evento auditado."""
    query = (
        db.query(Informe)
        .join(Informe.orden)
        .join(Orden.paciente)
        .filter(Informe.estado.in_(["PAPELERA", "RECICLAJE"]))
    )
    if q and q.strip():
        term = f"%{q.strip().lower()}%"
        query = query.filter(
            or_(
                Informe.folio.ilike(term),
                Orden.paciente.has(text(
                    "LOWER(nombres) LIKE :t OR LOWER(apellido_paterno) LIKE :t "
                    "OR LOWER(COALESCE(apellido_materno, '')) LIKE :t OR LOWER(COALESCE(ci, '')) LIKE :t"
                ).bindparams(t=term)),
            )
        )
    informes = query.order_by(desc(Informe.publicado_en)).offset(offset).limit(limit).all()

    resultado = []
    for inf in informes:
        # Obtener el último evento de PAPELERA o RESTAURACION
        ultimo_ev = (
            db.query(InformeEvento)
            .filter(
                InformeEvento.folio == inf.folio,
                InformeEvento.numero_version == inf.numero_version,
                InformeEvento.accion.in_(["PAPELERA", "RESTAURACION"]),
            )
            .order_by(desc(InformeEvento.creado_en))
            .first()
        )

        pac = inf.orden.paciente if inf.orden else None
        pac_nombre = f"{pac.nombres} {pac.apellido_paterno}".strip() if pac else "Desconocido"
        firm = inf.firmante
        firm_nombre = f"{firm.nombres} {firm.apellido_paterno}".strip() if firm else "Desconocido"

        resultado.append({
            "id_informe": inf.id_informe,
            "folio": inf.folio,
            "numero_version": inf.numero_version,
            "id_orden": inf.id_orden,
            "estado": inf.estado,
            "paciente_nombre": pac_nombre,
            "paciente_ci": pac.ci if pac else None,
            "firmante_nombre": firm_nombre,
            "motivo_papelera": ultimo_ev.justificativo if ultimo_ev else inf.justificativo,
            "fecha_papelera": ultimo_ev.creado_en if ultimo_ev else inf.publicado_en,
        })

    return resultado


def obtener_informe_por_folio(
    db: Session,
    folio: str,
    numero_version: int | None = None,
) -> Informe:
    """Busca un informe por folio y versión (o la versión activa no desplazada si no se especifica)."""
    query = db.query(Informe).filter(Informe.folio == folio)
    if numero_version is not None:
        query = query.filter(Informe.numero_version == numero_version)
    else:
        # Preferir versión activa (VIGENTE, o la más reciente)
        query = query.order_by(desc(Informe.numero_version))

    informe = query.first()
    if not informe:
        raise NoEncontradoError(f"Informe con folio {folio} no encontrado.")
    return informe


def obtener_eventos_folio(
    db: Session,
    folio: str,
) -> list[InformeEvento]:
    """Obtiene la traza completa de auditoría para un folio en orden cronológico."""
    return (
        db.query(InformeEvento)
        .filter(InformeEvento.folio == folio)
        .order_by(InformeEvento.creado_en.asc())
        .all()
    )
