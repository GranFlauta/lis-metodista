/**
 * Evaluación de una respuesta de refresh contra la sesión local.
 *
 * Reglas (Fase 2, C5-C8):
 * - Una respuesta de una generación anterior se descarta.
 * - El `id` del usuario refrescado debe ser un entero positivo publicado por
 *   el backend (`usuario.id`). `undefined`, `null` o tipos incorrectos nunca
 *   se consideran equivalentes.
 * - Si la identidad anterior no es un entero positivo, la respuesta se rechaza
 *   (cierre seguro en lugar de adoptar una identidad desconocida).
 * - Si el `id` refrescado difiere del anterior, la sesión se considera
 *   reemplazada y debe forzarse el cierre local.
 */

export type MotivoRechazoRefresco =
  | "GENERACION_OBSOLETA"
  | "IDENTIDAD_INVALIDA"
  | "IDENTIDAD_DISTINTA";

export type ResultadoEvaluarRefresco =
  | { valido: true; id: number }
  | { valido: false; motivo: MotivoRechazoRefresco };

export interface EntradaEvaluarRefresco {
  generacionSolicitud: number;
  generacionActual: number;
  idAnterior: number | null | undefined;
  respuesta: unknown;
}

export function extraerIdUsuario(respuesta: unknown): number | null {
  if (typeof respuesta !== "object" || respuesta === null) return null;
  const id = (respuesta as { id?: unknown }).id;
  if (typeof id !== "number" || !Number.isInteger(id) || id <= 0) return null;
  return id;
}

export function evaluarRefresco(entrada: EntradaEvaluarRefresco): ResultadoEvaluarRefresco {
  const { generacionSolicitud, generacionActual, idAnterior, respuesta } = entrada;

  if (generacionSolicitud !== generacionActual) {
    return { valido: false, motivo: "GENERACION_OBSOLETA" };
  }

  const idNuevo = extraerIdUsuario(respuesta);
  if (idNuevo === null) {
    return { valido: false, motivo: "IDENTIDAD_INVALIDA" };
  }

  if (
    typeof idAnterior !== "number" ||
    !Number.isInteger(idAnterior) ||
    idAnterior <= 0
  ) {
    return { valido: false, motivo: "IDENTIDAD_INVALIDA" };
  }

  if (idAnterior !== idNuevo) {
    return { valido: false, motivo: "IDENTIDAD_DISTINTA" };
  }

  return { valido: true, id: idNuevo };
}
