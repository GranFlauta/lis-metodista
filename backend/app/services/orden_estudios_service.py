"""Casos de uso para modificar los estudios de una orden en borrador."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.clock import ahora
from app.core.errors import (
    ConflictoError,
    NoEncontradoError,
    ProhibidoError,
    ValidacionError,
)
from app.models.catalog import Estudio, EstudioVersion
from app.models.order import BorradorDescartado, Orden, OrdenEstudio, OrdenEstudioGrupo
from app.models.user import Usuario


@dataclass(frozen=True)
class ResultadoEliminarEstudioBorrador:
    orden_descartada: bool
    orden: Orden | None


def agregar_estudio_borrador(
    *,
    db: Session,
    id_orden: int,
    codigo: str,
    grupos: list[str] | None,
    current_user: Usuario,
) -> Orden:
    """Agrega un estudio activo conservando la versión vigente del catálogo.

    La función mantiene permisos, validaciones y frontera transaccional del
    endpoint original. La serialización HTTP continúa perteneciendo a la API.
    """
    es_admin = current_user.rol and current_user.rol.nombre == "ADMIN"
    if es_admin:
        raise ProhibidoError("El administrador no puede modificar estudios de una orden.")

    orden = db.query(Orden).filter(Orden.id_orden == id_orden).first()
    if not orden or orden.id_usuario_autor != current_user.id_usuario:
        raise NoEncontradoError(f"Orden con id {id_orden} no encontrada.")

    if orden.bloqueada or orden.estado_trabajo == "PUBLICADA":
        raise ConflictoError("No se pueden añadir estudios a una orden bloqueada o publicada.")

    codigo_limpio = codigo.strip().upper()
    estudio = (
        db.query(Estudio)
        .filter(func.upper(Estudio.codigo) == codigo_limpio, Estudio.activo == True)
        .first()
    )
    if not estudio:
        raise ValidacionError(f"El estudio '{codigo}' no existe o está inactivo.")

    if any(oe.id_estudio == estudio.id_estudio for oe in orden.estudios):
        raise ConflictoError(f"El estudio '{estudio.nombre}' ya está incluido en la orden.")

    version = (
        db.query(EstudioVersion)
        .filter(
            EstudioVersion.id_estudio == estudio.id_estudio,
            EstudioVersion.activa == True,
        )
        .first()
    )
    if not version:
        raise ValidacionError(f"El estudio '{estudio.nombre}' no tiene versión de catálogo activa.")

    orden_estudio = OrdenEstudio(
        id_orden=orden.id_orden,
        id_estudio=estudio.id_estudio,
        id_estudio_version=version.id_estudio_version,
    )
    db.add(orden_estudio)
    db.flush()

    if estudio.seleccion_parcial:
        if not grupos or len(grupos) == 0:
            raise ValidacionError(
                f"El estudio '{estudio.nombre}' requiere seleccionar al menos un subestudio."
            )
        for grupo in grupos:
            grupo_limpio = grupo.strip()
            if grupo_limpio:
                db.add(
                    OrdenEstudioGrupo(
                        id_orden_estudio=orden_estudio.id_orden_estudio,
                        grupo=grupo_limpio,
                    )
                )

    orden.actualizado_en = ahora()
    db.commit()
    db.refresh(orden)
    return orden


def actualizar_grupos_estudio_borrador(
    *,
    db: Session,
    id_orden: int,
    id_estudio: int,
    grupos: list[str],
    current_user: Usuario,
) -> Orden:
    """Reemplaza los grupos de un estudio parcial en una orden editable."""
    es_admin = current_user.rol and current_user.rol.nombre == "ADMIN"
    if es_admin:
        raise ProhibidoError("El administrador no puede modificar estudios de una orden.")

    orden = db.query(Orden).filter(Orden.id_orden == id_orden).first()
    if not orden or orden.id_usuario_autor != current_user.id_usuario:
        raise NoEncontradoError(f"Orden con id {id_orden} no encontrada.")

    if orden.bloqueada or orden.estado_trabajo == "PUBLICADA":
        raise ConflictoError("No se pueden modificar estudios de una orden bloqueada o publicada.")

    orden_estudio = (
        db.query(OrdenEstudio)
        .filter(
            OrdenEstudio.id_orden == id_orden,
            OrdenEstudio.id_estudio == id_estudio,
        )
        .first()
    )
    if not orden_estudio:
        raise NoEncontradoError(
            f"El estudio con id {id_estudio} no forma parte de esta orden."
        )

    if not orden_estudio.estudio.seleccion_parcial:
        raise ValidacionError(
            "Solo los estudios de selección parcial permiten modificar subestudios."
        )

    grupos_nuevos = [grupo.strip() for grupo in grupos if grupo.strip()]
    if not grupos_nuevos:
        raise ValidacionError("Debe seleccionar al menos un subestudio.")

    db.query(OrdenEstudioGrupo).filter(
        OrdenEstudioGrupo.id_orden_estudio == orden_estudio.id_orden_estudio
    ).delete(synchronize_session=False)
    for grupo in grupos_nuevos:
        db.add(
            OrdenEstudioGrupo(
                id_orden_estudio=orden_estudio.id_orden_estudio,
                grupo=grupo,
            )
        )

    orden.actualizado_en = ahora()
    db.commit()
    db.refresh(orden)
    return orden


def eliminar_estudio_borrador(
    *,
    db: Session,
    id_orden: int,
    id_estudio: int,
    current_user: Usuario,
) -> ResultadoEliminarEstudioBorrador:
    """Elimina un estudio y descarta la orden si era su último estudio."""
    es_admin = current_user.rol and current_user.rol.nombre == "ADMIN"
    if es_admin:
        raise ProhibidoError("El administrador no puede eliminar estudios de una orden.")

    orden = db.query(Orden).filter(Orden.id_orden == id_orden).first()
    if not orden or orden.id_usuario_autor != current_user.id_usuario:
        raise NoEncontradoError(f"Orden con id {id_orden} no encontrada.")

    if orden.bloqueada or orden.estado_trabajo == "PUBLICADA":
        raise ConflictoError("No se pueden eliminar estudios de una orden bloqueada o publicada.")

    orden_estudio = (
        db.query(OrdenEstudio)
        .filter(
            OrdenEstudio.id_orden == id_orden,
            OrdenEstudio.id_estudio == id_estudio,
        )
        .first()
    )
    if not orden_estudio:
        raise NoEncontradoError(
            f"El estudio con id {id_estudio} no pertenece a esta orden."
        )

    db.delete(orden_estudio)
    db.flush()

    restantes = (
        db.query(OrdenEstudio)
        .filter(OrdenEstudio.id_orden == id_orden)
        .count()
    )
    if restantes == 0:
        db.add(
            BorradorDescartado(
                id_orden=orden.id_orden,
                id_paciente=orden.id_paciente,
                id_usuario=current_user.id_usuario,
                estado_trabajo=orden.estado_trabajo,
                estaba_bloqueada=orden.bloqueada,
                folio_causa=None,
                descartado_en=ahora(),
            )
        )
        db.delete(orden)
        db.commit()
        return ResultadoEliminarEstudioBorrador(
            orden_descartada=True,
            orden=None,
        )

    orden.actualizado_en = ahora()
    db.commit()
    db.refresh(orden)
    return ResultadoEliminarEstudioBorrador(
        orden_descartada=False,
        orden=orden,
    )
