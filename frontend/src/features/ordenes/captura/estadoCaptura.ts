import type { CapturaOrdenResponse, RangoOverrideItem } from "../../../api/resultados";

export interface EstadoDerivadoCaptura {
  codigosParametros: Set<string>;
  valores: Record<string, string>;
  unidades: Record<string, string | null>;
  rangos: Record<string, RangoOverrideItem>;
  observacionesEstudios: Record<string, string>;
  observacionesOrden: string;
  etiquetaCayados: string;
  gruposInmunoserologia: Set<string>;
}

export function fusionarValoresCaptura(
  captura: CapturaOrdenResponse,
  valoresActuales: Record<string, string> = {},
): Record<string, string> {
  const valores = { ...valoresActuales };
  for (const estudio of captura.estudios) {
    for (const seccion of estudio.secciones) {
      for (const parametro of seccion.parametros) {
        if (
          valores[parametro.codigo] === undefined
          && !parametro.es_calculado
          && parametro.valor !== null
          && !(parametro.es_defecto && !parametro.confirmado)
        ) {
          valores[parametro.codigo] = parametro.valor;
        }
      }
    }
  }
  return valores;
}

export function obtenerCodigosParametros(captura: CapturaOrdenResponse): Set<string> {
  return new Set(
    captura.estudios.flatMap((estudio) =>
      estudio.secciones.flatMap((seccion) =>
        seccion.parametros.map((parametro) => parametro.codigo),
      ),
    ),
  );
}

export function construirEstadoDerivadoCaptura(captura: CapturaOrdenResponse): EstadoDerivadoCaptura {
  const unidades: Record<string, string | null> = {};
  const rangos: Record<string, RangoOverrideItem> = {};
  const observacionesEstudios: Record<string, string> = {};
  let etiquetaCayados = "Cayados";
  let gruposInmunoserologia = new Set<string>();

  for (const estudio of captura.estudios) {
    if (estudio.observaciones) observacionesEstudios[estudio.codigo] = estudio.observaciones;
    if (estudio.codigo === "HEMOGRAMA" && estudio.etiqueta_cayados) {
      etiquetaCayados = estudio.etiqueta_cayados;
    }
    if (estudio.codigo === "INMUNOSEROLOGIA" && estudio.grupos_seleccionados) {
      gruposInmunoserologia = new Set(estudio.grupos_seleccionados);
    }
    for (const seccion of estudio.secciones) {
      for (const parametro of seccion.parametros) {
        if (parametro.unidad_editable && parametro.unidad_modificada) {
          unidades[parametro.codigo] = parametro.unidad ?? "";
        }
        if (parametro.referencia?.modificada) {
          rangos[parametro.codigo] = {
            limite_inferior: parametro.referencia.inferior,
            limite_superior: parametro.referencia.superior,
            texto: parametro.referencia.texto,
            reestablecer: false,
          };
        }
      }
    }
  }

  return {
    codigosParametros: obtenerCodigosParametros(captura),
    valores: fusionarValoresCaptura(captura),
    unidades,
    rangos,
    observacionesEstudios,
    observacionesOrden: captura.orden.observaciones ?? "",
    etiquetaCayados,
    gruposInmunoserologia,
  };
}
