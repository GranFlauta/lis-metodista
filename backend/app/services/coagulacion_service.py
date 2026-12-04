"""Unidades editables de captura; los valores y referencias no se convierten."""
from app.core.errors import ValidacionError
from app.reports.presentation import es_vacio


def unidad_captura_editable(estudio_codigo, parametro) -> bool:
    return (
        (
            estudio_codigo == "COAGULOGRAMA"
            and parametro.grupo == "COAGULACION"
            and parametro.tipo_campo == "NUMERICO"
        )
        or (
            estudio_codigo == "EGO"
            and parametro.grupo == "MICROSCOPICO"
            and parametro.tipo_campo != "CALCULADO"
        )
        or (
            estudio_codigo == "PROTEINOGRAMA"
            and parametro.unidad_medida is not None
            and parametro.tipo_campo in ("NUMERICO", "CALCULADO")
        )
    )


def normalizar_unidad_captura(valor) -> str | None:
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ValidacionError("La unidad debe ser texto.")
    unidad = valor.strip()
    if len(unidad) > 30:
        raise ValidacionError("La unidad no puede exceder 30 caracteres.")
    return "" if es_vacio(unidad) else unidad
