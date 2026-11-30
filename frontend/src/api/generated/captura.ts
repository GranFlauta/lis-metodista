// Archivo generado por scripts/generar_tipos_captura.py. No editar a mano.
// openapi-captura-sha256: 0a68dd5392dac658b4c9c82ae443f7bff504f5c2472c4c59c647eed312253c63

export interface CapturaOrdenInfo {
  id: number;
  estado_trabajo: "INCOMPLETO" | "COMPLETO" | "PUBLICADA";
  bloqueada: boolean;
  paciente: PacienteCapturaInfo | null;
  edad_anios: number | null;
  edad_meses: number | null;
  observaciones: string | null;
  solo_lectura?: boolean;
}

export interface CapturaOrdenResponse {
  orden: CapturaOrdenInfo;
  estudios: Array<EstudioCaptura>;
  completitud: CompletitudCaptura;
  publicacion: PublicacionCaptura;
}

export interface ColumnasSeccionCaptura {
  unidad: boolean;
  referencia: boolean;
  bandera: boolean;
  muestra?: boolean | null;
  metodo?: boolean | null;
}

export interface CompletitudCaptura {
  completo: boolean;
  pendientes: Array<string>;
  sin_confirmar: Array<string>;
  errores: Array<string>;
}

export interface ConfigCapturaMuestras {
  muestras_iniciales: number;
  sugerencia: string;
}

export interface ConfigCapturaSerologia {
  modo: "CALCULO" | "TITULO";
  formula?: string | null;
  decimales?: number | null;
  diluciones: Array<string>;
  reactivos?: Array<ReactivoSerologia> | null;
  personalizable?: boolean | null;
  unidades?: Array<string> | null;
  sin_dilucion?: boolean | null;
}

export interface CurvaToleranciaCaptura {
  configuracion: CurvaToleranciaConfiguracion;
  fecha_estudio: string | null;
  filas: Array<CurvaToleranciaFila>;
}

export interface CurvaToleranciaConfiguracion {
  titulo: string;
  unidad: string;
  filas: Array<CurvaToleranciaFilaDefinicion>;
}

export interface CurvaToleranciaFila {
  id: string;
  etiqueta: string;
  hora: string;
  glucosa: string;
  fecha: string;
  hora_valor: string | null;
  glucosa_valor: string | null;
  fecha_valor: string | null;
  fecha_explicita: boolean;
  instante: string | null;
  minutos_desde_basal: string | null;
  utilizada: boolean;
  error: string | null;
}

export interface CurvaToleranciaFilaDefinicion {
  id: string;
  etiqueta: string;
  hora: string;
  glucosa: string;
  fecha: string;
}

export interface EntradaSerologia {
  reactividad: "" | "Negativo" | "Positivo";
  dilucion: string;
  reactivo: string;
  sensibilidad: string;
  unidad: string;
}

export interface EstudioCaptura {
  id_orden_estudio: number;
  id_estudio: number;
  codigo: string;
  nombre: string;
  observaciones: string | null;
  etiqueta_cayados: string | null;
  grupos_seleccionados: Array<string> | null;
  secciones: Array<SeccionCaptura>;
  validaciones: Array<ValidacionEstudio>;
  sumas: Array<SumaEstudio>;
  curva_tolerancia: CurvaToleranciaCaptura | null;
}

export interface MuestraSeriada {
  numero: number;
  fecha: string | null;
  hora: string | null;
  turno: string | null;
  resultado: string | null;
}

export interface PacienteCapturaInfo {
  id: number;
  sexo: string;
}

export interface ParametroCaptura {
  codigo: string;
  nombre: string;
  tipo_campo: "NUMERICO" | "SELECCION" | "TEXTO_LIBRE" | "RECUENTO_MICROSCOPICO" | "FECHA" | "CALCULADO";
  texto_sin_limite: boolean;
  unidad: string | null;
  unidad_editable?: boolean | null;
  unidad_modificada?: boolean | null;
  decimales: number;
  opciones: Array<string> | null;
  obligatorio: boolean;
  requiere_confirmacion: boolean;
  metodo: string | null;
  muestra: string | null;
  valor: string | null;
  es_calculado: boolean;
  calculable: boolean;
  motivo_no_calculable: string | null;
  codigo_motivo_no_calculable: string | null;
  confirmado: boolean;
  es_defecto: boolean;
  valor_defecto: string | null;
  referencia: RangoReferenciaInfo | null;
  bandera: "BAJO" | "NORMAL" | "ALTO" | null;
  captura_serologia: ConfigCapturaSerologia | null;
  serologia: PresentacionSerologia | null;
  captura_muestras: ConfigCapturaMuestras | null;
  muestras_seriadas: PresentacionMuestrasSeriadas | null;
}

export interface PresentacionMuestrasSeriadas {
  muestras: Array<MuestraSeriada>;
  resultado_anterior: string | null;
  utilizado: boolean;
  completo: boolean;
  pendientes: Array<number>;
  resultado: string | null;
}

export interface PresentacionSerologia {
  entrada: EntradaSerologia;
  resultado: string | null;
  unidad: string;
  referencia: string;
  completo: boolean;
  motivo: string | null;
}

export interface PublicacionCaptura {
  publicable: boolean;
  resultados_incluidos: number;
  estudios_incluidos: Array<string>;
  estudios_omitidos: Array<string>;
  errores_bloqueantes: Array<string>;
}

export interface RangoReferenciaInfo {
  texto: string | null;
  inferior: string | null;
  superior: string | null;
  modificada: boolean;
}

export interface ReactivoSerologia {
  nombre: string;
  sensibilidad: string;
  unidad: string;
}

export interface SeccionCaptura {
  grupo: string | null;
  parametros: Array<ParametroCaptura>;
  formato: "MUESTRAS_SERIADAS" | "LISTA_TEXTO" | "SELECCION_SIMPLE" | "PERFIL_TOXICOLOGICO" | null;
  columnas: ColumnasSeccionCaptura | null;
}

export interface SumaEstudio {
  parametros: Array<string>;
  valor: string | null;
  esperado: string;
  tolerancia: string;
  valida: boolean;
}

export interface ValidacionEstudio {
  severidad: "ERROR" | "ADVERTENCIA";
  mensaje: string;
  parametros: Array<string>;
}
