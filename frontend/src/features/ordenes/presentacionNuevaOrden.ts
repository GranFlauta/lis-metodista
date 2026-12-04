import type { EstudioCatalogo } from "../../api/catalogo";

const ORDEN_CODIGOS_ESTUDIO = [
  "HEMOGRAMA",
  "COAGULOGRAMA",
  "QUIMICA_SANGUINEA",
  "ELECTROLITOS",
  "PERFIL_LIPIDICO",
  "HEPATOGRAMA",
  "PROTEINOGRAMA",
  "EGO",
  "PERFIL_CARDIACO",
  "PERFIL_PANCREATICO",
  "PARASITOLOGIA",
  "CURVA_TOLERANCIA",
  "SEROLOGIA",
  "INMUNOSEROLOGIA",
];

const PRIORIDAD_ESTUDIO = new Map(ORDEN_CODIGOS_ESTUDIO.map((codigo, index) => [codigo, index]));

const TICKERS_ESTUDIO: Record<string, string> = {
  HEMOGRAMA: "Glóbulos Blancos • Hematocrito • Glóbulos Rojos • Hemoglobina • V.E.S. • Plaquetas",
  COAGULOGRAMA: "T. coagulación • T. sangría • T. Protrombina • Actividad • INR • TPTA",
  QUIMICA_SANGUINEA: "Glicemia • Creatinina • Urea • NUS • Ácido úrico • HbA1c • Alcoholemia",
  ELECTROLITOS: "Sodio • Potasio • Cloro • Calcio • Magnesio • Fósforo",
  PERFIL_LIPIDICO: "Colesterol • Triglicéridos • HDL-COL • LDL-COL • VLDL-COL",
  HEPATOGRAMA: "Bilirrubina Total • Bilirrubina Directa • GOT / AST • GPT / ALT • F. Alcalina",
  PROTEINOGRAMA: "Proteínas Totales • Albúmina • Globulina • Relación A/G",
  EGO: "Cantidad • Color • Aspecto • Densidad • pH • Proteínas • Glucosa • Cetonas",
  PERFIL_CARDIACO: "Troponina • CPK • CK-MB • LDH",
  PERFIL_PANCREATICO: "Lipasa sérica • Amilasa sérica",
  PARASITOLOGIA: "Moco Fecal • COPROPARASITOLOGICO • HELICOBACTER PYLORI • SANGRE OCULTA",
  CURVA_TOLERANCIA: "Glucosa • Basa • 1era toma • 2da toma • 3ra toma • 4ta toma",
  SEROLOGIA: "Anfetaminas • Benzodiacepinas • Cocaína • Metanfetamina • Marihuana",
  INMUNOSEROLOGIA: "Hepatitis A • Hepatitis B • Hepatitis C • HCG • VIH • SARS COV2",
};

export function ordenarEstudiosNuevaOrden(estudios: EstudioCatalogo[]): EstudioCatalogo[] {
  return estudios
    .map((estudio, index) => ({ estudio, index }))
    .sort((a, b) => {
      const ordenA = PRIORIDAD_ESTUDIO.get(a.estudio.codigo) ?? Number.MAX_SAFE_INTEGER;
      const ordenB = PRIORIDAD_ESTUDIO.get(b.estudio.codigo) ?? Number.MAX_SAFE_INTEGER;
      return ordenA - ordenB || a.index - b.index;
    })
    .map(({ estudio }) => estudio);
}

export function textoTickerEstudio(estudio: EstudioCatalogo): string {
  const ticker = TICKERS_ESTUDIO[estudio.codigo];
  if (ticker) return ticker;
  const parametros = estudio.seleccion_parcial
    ? estudio.grupos?.flatMap((grupo) => grupo.parametros) ?? []
    : estudio.parametros ?? [];
  const nombres = parametros.map((parametro) => parametro.nombre).filter(Boolean);
  return nombres.length ? nombres.join(" • ") : estudio.nombre;
}
