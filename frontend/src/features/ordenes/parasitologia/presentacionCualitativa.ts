export const CODIGOS_CUALITATIVOS_PARASITOLOGIA = new Set([
  "H_PYLORI_HECES",
  "SANGRE_OCULTA_HECES",
]);

export function esSeccionCualitativaParasitologia(
  codigoEstudio: string | undefined,
  formato: string | null | undefined,
  codigos: string[],
): boolean {
  return codigoEstudio === "PARASITOLOGIA"
    && formato === "SELECCION_SIMPLE"
    && codigos.length > 0
    && codigos.every((codigo) => CODIGOS_CUALITATIVOS_PARASITOLOGIA.has(codigo));
}

export function nombreVisiblePruebaParasitologia(codigo: string, nombreCatalogo: string): string {
  if (codigo === "H_PYLORI_HECES") return "HELICOBACTER PYLORI";
  if (codigo === "SANGRE_OCULTA_HECES") return "SANGRE OCULTA EN HECES";
  return nombreCatalogo;
}

export function opcionesConValorHistorico(opciones: string[] | null, valor: string): string[] {
  const vigentes = opciones ?? [];
  return valor && !vigentes.includes(valor) ? [valor, ...vigentes] : vigentes;
}
