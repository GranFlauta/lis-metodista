/**
 * Cliente de API para captura de resultados, cálculo en vivo y configuración.
 * - GET /api/ordenes/{id}/captura
 * - POST /api/ordenes/{id}/calcular
 * - PUT /api/ordenes/{id}/resultados
 * - POST /api/ordenes/{id}/resultados/confirmar-defectos
 * - GET /api/configuracion/laboratorio
 *
 * Utiliza estrictamente apiClient en memoria sin storage.
 */

import { apiClient } from "./client";
import type { CapturaOrdenResponse } from "./generated/captura";

export type {
  CapturaOrdenInfo,
  CapturaOrdenResponse,
  ColumnasSeccionCaptura,
  CompletitudCaptura,
  ConfigCapturaMuestras,
  ConfigCapturaSerologia,
  CurvaToleranciaCaptura,
  CurvaToleranciaConfiguracion,
  CurvaToleranciaFila,
  CurvaToleranciaFilaDefinicion,
  EntradaSerologia,
  EstudioCaptura,
  MuestraSeriada,
  PacienteCapturaInfo,
  ParametroCaptura,
  PresentacionMuestrasSeriadas,
  PresentacionSerologia,
  PublicacionCaptura,
  RangoReferenciaInfo,
  ReactivoSerologia,
  SeccionCaptura,
  SumaEstudio,
  ValidacionEstudio,
} from "./generated/captura";

export interface RangoOverrideItem {
  limite_inferior?: number | string | null;
  limite_superior?: number | string | null;
  texto?: string | null;
  reestablecer?: boolean;
}

export interface ConfiguracionLaboratorio {
  nombre_laboratorio: string;
  separador_decimal: string;
}

/**
 * Obtener captura completa con valores persistidos y virtuales.
 * BIOQUIMICO ajeno -> 404. ADMIN -> 200 y audita ADMIN_VE_PRIVADO.
 */
export async function getCapturaOrdenApi(id: number): Promise<CapturaOrdenResponse> {
  return apiClient<CapturaOrdenResponse>(`/api/ordenes/${id}/captura`);
}

/**
 * Vista previa síncrona sin persistencia en BD.
 * Envía todos los valores actuales del formulario y overrides simulados.
 */
export async function calcularResultadosApi(
  id: number,
  valores: Record<string, string | null>,
  rangos_override?: Record<string, RangoOverrideItem>,
  unidades_override?: Record<string, string | null>
): Promise<CapturaOrdenResponse> {
  return apiClient<CapturaOrdenResponse>(`/api/ordenes/${id}/calcular`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ valores, rangos_override, unidades_override }),
  });
}

export interface PaginaVistaPrevia {
  numero: number;
  ancho: number;
  alto: number;
  imagen: string;
}

export interface VistaPreviaInforme {
  formato: "Carta";
  paginas: PaginaVistaPrevia[];
}

export interface VistaPreviaPayload {
  valores: Record<string, string | null>;
  rangos_override?: Record<string, RangoOverrideItem>;
  observaciones_estudios?: Record<string, string | null>;
  observaciones_orden?: string | null;
  etiqueta_cayados?: string;
  unidades_override?: Record<string, string | null>;
}

export async function generarVistaPreviaApi(
  idOrden: number,
  payload: VistaPreviaPayload,
  signal?: AbortSignal,
): Promise<VistaPreviaInforme> {
  return apiClient<VistaPreviaInforme>(`/api/ordenes/${idOrden}/vista-previa`, {
    method: "POST",
    body: JSON.stringify(payload),
    signal,
  });
}

/**
 * Persistencia parcial de cambios y recálculo integral de calculados.
 * Clave ausente = sin cambio; null = borrar fila.
 */
export async function guardarResultadosApi(
  id: number,
  valores: Record<string, string | null>,
  rangos_override?: Record<string, RangoOverrideItem>,
  observaciones_estudios?: Record<string, string | null>,
  observaciones_orden?: string | null,
  etiquetas_estudios?: Record<string, string | null>,
  unidades_override?: Record<string, string | null>
): Promise<CapturaOrdenResponse> {
  return apiClient<CapturaOrdenResponse>(`/api/ordenes/${id}/resultados`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      valores,
      rangos_override,
      observaciones_estudios,
      observaciones_orden,
      etiquetas_estudios,
      unidades_override,
    }),
  });
}

/**
 * Persistir valores por defecto virtuales con confirmado = TRUE.
 */
export async function confirmarDefectosApi(
  id: number,
  parametros?: string[]
): Promise<CapturaOrdenResponse> {
  const body = parametros && parametros.length > 0 ? { parametros } : {};
  return apiClient<CapturaOrdenResponse>(`/api/ordenes/${id}/resultados/confirmar-defectos`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

/**
 * Obtener configuración del laboratorio (nombre y separador decimal).
 */
export async function getConfiguracionLaboratorioApi(): Promise<ConfiguracionLaboratorio> {
  return apiClient<ConfiguracionLaboratorio>(`/api/configuracion/laboratorio`);
}
