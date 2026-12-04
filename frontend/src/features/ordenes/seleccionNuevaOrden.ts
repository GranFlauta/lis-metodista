import type { EstudioItemCreate } from "../../api/ordenes";

export function hayEstudiosValidosParaOrden(
  estudiosSeleccionados: ReadonlySet<string>,
  gruposInmunosero: ReadonlySet<string>,
): boolean {
  return Array.from(estudiosSeleccionados).some(
    (codigo) => codigo !== "INMUNOSEROLOGIA" || gruposInmunosero.size > 0,
  );
}

export function construirEstudiosPayload(
  estudiosSeleccionados: ReadonlySet<string>,
  gruposInmunosero: ReadonlySet<string>,
  compatibilidadParasitologiaLegada: boolean,
): EstudioItemCreate[] {
  const parasitologiaLegadaSeleccionada =
    compatibilidadParasitologiaLegada && estudiosSeleccionados.has("PARASITOLOGIA");
  const codigosPayload = Array.from(estudiosSeleccionados).filter(
    (codigo) =>
      !(codigo === "PARASITOLOGIA" && compatibilidadParasitologiaLegada) &&
      !(codigo === "INMUNOSEROLOGIA" && gruposInmunosero.size === 0 && !parasitologiaLegadaSeleccionada),
  );
  const estudiosPayload = codigosPayload.map((codigo) => {
    if (codigo === "INMUNOSEROLOGIA") {
      const grupos = new Set(gruposInmunosero);
      if (parasitologiaLegadaSeleccionada) grupos.add("PARASITOLOGIA");
      return { codigo, grupos: Array.from(grupos) };
    }
    return { codigo };
  });

  if (
    parasitologiaLegadaSeleccionada &&
    !estudiosSeleccionados.has("INMUNOSEROLOGIA")
  ) {
    estudiosPayload.push({ codigo: "INMUNOSEROLOGIA", grupos: ["PARASITOLOGIA"] });
  }

  return estudiosPayload;
}
