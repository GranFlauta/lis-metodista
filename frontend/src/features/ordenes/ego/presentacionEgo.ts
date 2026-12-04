export const PREFIJO_OBSERVACION_EGO = "OTRO:";

export function etiquetaOpcionQuimicaEgo(opcion: string): string {
  const cuantitativa = opcion.match(/^(\+{1,4})\s+(\d+(?:[.,]\d+)?)\s+(.+)$/u);
  if (cuantitativa) {
    const [, cruces, numero, unidad] = cuantitativa;
    return `${numero} ${unidad} (${cruces})`;
  }
  const trazas = opcion.match(/^Trazas\s+\((.+)\)$/iu);
  return trazas ? `${trazas[1]} (Trazas)` : opcion;
}

export function opcionSeleccionadaQuimicaEgo(valor: string, opciones: string[]): string {
  const etiqueta = etiquetaOpcionQuimicaEgo(valor);
  return opciones.find((opcion) => etiquetaOpcionQuimicaEgo(opcion) === etiqueta) || "";
}

export function valorResultadoQuimicaEgo(texto: string, opciones: string[]): string {
  return opciones.find((opcion) => etiquetaOpcionQuimicaEgo(opcion) === texto) || texto;
}

export function esSeccionEgo(codigoEstudio: string | undefined, grupo: string | null): boolean {
  return codigoEstudio === "EGO" && ["FISICO", "QUIMICO", "MICROSCOPICO"].includes(grupo ?? "");
}

export function tituloSeccionEgo(grupo: string | null): string {
  return ({
    FISICO: "FÍSICO",
    QUIMICO: "QUÍMICA",
    MICROSCOPICO: "MICROSCÓPICO",
  } as Record<string, string>)[grupo ?? ""] ?? (grupo ?? "EGO");
}

export function esSoloPrefijoObservacionEgo(texto: string): boolean {
  return texto.trim().toLocaleUpperCase("es") === PREFIJO_OBSERVACION_EGO;
}

export function iniciarObservacionEgo(texto: string): string {
  return texto.trim() === "" ? `${PREFIJO_OBSERVACION_EGO} ` : texto;
}
