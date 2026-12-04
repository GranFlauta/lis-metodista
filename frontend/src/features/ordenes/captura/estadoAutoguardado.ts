import type { RangoOverrideItem } from "../../../api/resultados";

export interface FuentesAutoguardadoCaptura {
  valores: Record<string, string | null>;
  rangos: Record<string, RangoOverrideItem>;
  observacionesEstudios: Record<string, string | null>;
  observacionOrden: string | null;
  etiquetasEstudios: Record<string, string | null>;
  unidades: Record<string, string | null>;
}

export type LoteAutoguardadoCaptura = FuentesAutoguardadoCaptura;

/**
 * Congela el lote que se enviará en un PUT. Las ediciones posteriores quedan
 * en las fuentes y sólo se eliminan cuando todavía coinciden con este lote.
 */
export function crearLoteAutoguardado(
  fuentes: FuentesAutoguardadoCaptura,
): LoteAutoguardadoCaptura {
  return {
    valores: { ...fuentes.valores },
    rangos: { ...fuentes.rangos },
    observacionesEstudios: { ...fuentes.observacionesEstudios },
    observacionOrden: fuentes.observacionOrden,
    etiquetasEstudios: { ...fuentes.etiquetasEstudios },
    unidades: { ...fuentes.unidades },
  };
}

export function loteAutoguardadoTieneCambios(
  lote: FuentesAutoguardadoCaptura,
): boolean {
  return Object.keys(lote.valores).length > 0
    || Object.keys(lote.rangos).length > 0
    || Object.keys(lote.observacionesEstudios).length > 0
    || lote.observacionOrden !== null
    || Object.keys(lote.etiquetasEstudios).length > 0
    || Object.keys(lote.unidades).length > 0;
}
