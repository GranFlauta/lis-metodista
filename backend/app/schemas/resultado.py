"""
Esquemas Pydantic para endpoints de captura, cálculo y resultados (Fase 3).
"""
from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class ContratoCapturaModel(BaseModel):
    """Base estricta para detectar campos de captura no declarados en OpenAPI."""

    model_config = ConfigDict(extra="forbid")


class RangoOverrideItem(BaseModel):
    limite_inferior: Optional[Any] = None
    limite_superior: Optional[Any] = None
    texto: Optional[str] = None
    reestablecer: bool = False


class CalcularRequest(BaseModel):
    valores: dict[str, Any] = Field(default_factory=dict, description="Conjunto completo de entradas actuales.")
    rangos_override: Optional[dict[str, RangoOverrideItem]] = Field(default=None, description="Overrides de rangos por código de parámetro.")
    unidades_override: dict[str, str | None] | None = None


class ResultadosUpdateRequest(BaseModel):
    valores: dict[str, Any] = Field(default_factory=dict, description="Cambios parciales a persistir.")
    rangos_override: Optional[dict[str, RangoOverrideItem]] = Field(default=None, description="Overrides de rangos por código de parámetro.")
    observaciones_estudios: Optional[dict[str, Optional[str]]] = Field(default=None, description="Observaciones por código de estudio.")
    observaciones_orden: Optional[str] = Field(default=None, description="Observaciones finales de la orden.")
    etiquetas_estudios: Optional[dict[str, str | None]] = Field(default=None, description="Etiquetas de presentación editables por estudio.")
    unidades_override: dict[str, str | None] | None = None


class VistaPreviaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    valores: dict[str, Any] = Field(default_factory=dict)
    rangos_override: Optional[dict[str, RangoOverrideItem]] = None
    observaciones_estudios: Optional[dict[str, Optional[str]]] = None
    observaciones_orden: Optional[str] = Field(default=None, max_length=10000)
    etiqueta_cayados: Optional[str] = Field(default=None, max_length=80)
    unidades_override: dict[str, str | None] | None = None


class PaginaVistaPrevia(BaseModel):
    numero: int
    ancho: int
    alto: int
    imagen: str


class VistaPreviaResponse(BaseModel):
    formato: str = "Carta"
    paginas: list[PaginaVistaPrevia]


class ConfirmarDefectosRequest(BaseModel):
    parametros: Optional[list[str]] = Field(default=None, description="Códigos de parámetros por defecto a confirmar.")


class ConfiguracionLaboratorioResponse(BaseModel):
    nombre_laboratorio: str
    separador_decimal: str


class PacienteCapturaInfo(ContratoCapturaModel):
    id: int
    sexo: str


class CapturaOrdenInfo(ContratoCapturaModel):
    id: int
    estado_trabajo: Literal["INCOMPLETO", "COMPLETO", "PUBLICADA"]
    bloqueada: bool
    paciente: PacienteCapturaInfo | None
    edad_anios: int | None
    edad_meses: int | None
    observaciones: str | None
    solo_lectura: bool = False


class RangoReferenciaInfo(ContratoCapturaModel):
    texto: str | None
    inferior: str | None
    superior: str | None
    modificada: bool


class ReactivoSerologia(ContratoCapturaModel):
    nombre: str
    sensibilidad: str
    unidad: str


class ConfigCapturaSerologia(ContratoCapturaModel):
    modo: Literal["CALCULO", "TITULO"]
    formula: str | None = None
    decimales: int | None = None
    diluciones: list[str]
    reactivos: list[ReactivoSerologia] | None = None
    personalizable: bool | None = None
    unidades: list[str] | None = None
    sin_dilucion: bool | None = None


class EntradaSerologia(ContratoCapturaModel):
    reactividad: Literal["", "Negativo", "Positivo"]
    dilucion: str
    reactivo: str
    sensibilidad: str
    unidad: str


class PresentacionSerologia(ContratoCapturaModel):
    entrada: EntradaSerologia
    resultado: str | None
    unidad: str
    referencia: str
    completo: bool
    motivo: str | None


class ConfigCapturaMuestras(ContratoCapturaModel):
    muestras_iniciales: int
    sugerencia: str


class MuestraSeriada(ContratoCapturaModel):
    numero: int
    fecha: str | None
    hora: str | None
    turno: str | None
    resultado: str | None


class PresentacionMuestrasSeriadas(ContratoCapturaModel):
    muestras: list[MuestraSeriada]
    resultado_anterior: str | None
    utilizado: bool
    completo: bool
    pendientes: list[int]
    resultado: str | None


class ParametroCaptura(ContratoCapturaModel):
    codigo: str
    nombre: str
    tipo_campo: Literal[
        "NUMERICO",
        "SELECCION",
        "TEXTO_LIBRE",
        "RECUENTO_MICROSCOPICO",
        "FECHA",
        "CALCULADO",
    ]
    texto_sin_limite: bool
    unidad: str | None
    unidad_editable: bool | None = None
    unidad_modificada: bool | None = None
    decimales: int
    opciones: list[str] | None
    obligatorio: bool
    requiere_confirmacion: bool
    metodo: str | None
    muestra: str | None
    valor: str | None
    es_calculado: bool
    calculable: bool
    motivo_no_calculable: str | None
    codigo_motivo_no_calculable: str | None
    confirmado: bool
    es_defecto: bool
    valor_defecto: str | None
    referencia: RangoReferenciaInfo | None
    bandera: Literal["BAJO", "NORMAL", "ALTO"] | None
    captura_serologia: ConfigCapturaSerologia | None
    serologia: PresentacionSerologia | None
    captura_muestras: ConfigCapturaMuestras | None
    muestras_seriadas: PresentacionMuestrasSeriadas | None


class ColumnasSeccionCaptura(ContratoCapturaModel):
    unidad: bool
    referencia: bool
    bandera: bool
    muestra: bool | None = None
    metodo: bool | None = None


class SeccionCaptura(ContratoCapturaModel):
    grupo: str | None
    parametros: list[ParametroCaptura]
    formato: Literal["MUESTRAS_SERIADAS", "LISTA_TEXTO", "SELECCION_SIMPLE", "PERFIL_TOXICOLOGICO"] | None
    columnas: ColumnasSeccionCaptura | None


class ValidacionEstudio(ContratoCapturaModel):
    severidad: Literal["ERROR", "ADVERTENCIA"]
    mensaje: str
    parametros: list[str]


class SumaEstudio(ContratoCapturaModel):
    parametros: list[str]
    valor: str | None
    esperado: str
    tolerancia: str
    valida: bool


class CurvaToleranciaFilaDefinicion(ContratoCapturaModel):
    id: str
    etiqueta: str
    hora: str
    glucosa: str
    fecha: str


class CurvaToleranciaConfiguracion(ContratoCapturaModel):
    titulo: str
    unidad: str
    filas: list[CurvaToleranciaFilaDefinicion]


class CurvaToleranciaFila(CurvaToleranciaFilaDefinicion):
    hora_valor: str | None
    glucosa_valor: str | None
    fecha_valor: str | None
    fecha_explicita: bool
    instante: str | None
    minutos_desde_basal: str | None
    utilizada: bool
    error: str | None


class CurvaToleranciaCaptura(ContratoCapturaModel):
    configuracion: CurvaToleranciaConfiguracion
    fecha_estudio: str | None
    filas: list[CurvaToleranciaFila]


class EstudioCaptura(ContratoCapturaModel):
    id_orden_estudio: int
    id_estudio: int
    codigo: str
    nombre: str
    observaciones: str | None
    etiqueta_cayados: str | None
    grupos_seleccionados: list[str] | None
    secciones: list[SeccionCaptura]
    validaciones: list[ValidacionEstudio]
    sumas: list[SumaEstudio]
    curva_tolerancia: CurvaToleranciaCaptura | None


class CompletitudCaptura(ContratoCapturaModel):
    completo: bool
    pendientes: list[str]
    sin_confirmar: list[str]
    errores: list[str]


class PublicacionCaptura(ContratoCapturaModel):
    publicable: bool
    resultados_incluidos: int
    estudios_incluidos: list[str]
    estudios_omitidos: list[str]
    errores_bloqueantes: list[str]


class CapturaOrdenResponse(ContratoCapturaModel):
    orden: CapturaOrdenInfo
    estudios: list[EstudioCaptura]
    completitud: CompletitudCaptura
    publicacion: PublicacionCaptura
