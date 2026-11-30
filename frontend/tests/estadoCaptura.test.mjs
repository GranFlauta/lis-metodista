import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(
  new URL("../src/features/ordenes/captura/estadoCaptura.ts", import.meta.url),
  "utf8",
);
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const { construirEstadoDerivadoCaptura, fusionarValoresCaptura, obtenerCodigosParametros } = await import(
  `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`
);

function parametro(codigo, cambios = {}) {
  return {
    codigo,
    es_calculado: false,
    valor: null,
    es_defecto: false,
    confirmado: true,
    unidad_editable: null,
    unidad_modificada: null,
    unidad: null,
    referencia: null,
    ...cambios,
  };
}

function capturaFicticia() {
  return {
    orden: { observaciones: "Observación ficticia" },
    estudios: [
      {
        codigo: "HEMOGRAMA",
        observaciones: "Revisar muestra ficticia",
        etiqueta_cayados: "Bandas",
        grupos_seleccionados: null,
        secciones: [{ parametros: [
          parametro("CERO", { valor: "0" }),
          parametro("CALCULADO", { es_calculado: true, valor: "20" }),
          parametro("DEFECTO", { valor: "Negativo", es_defecto: true, confirmado: false }),
          parametro("UNIDAD", { unidad_editable: true, unidad_modificada: true, unidad: "seg" }),
          parametro("RANGO", { referencia: { modificada: true, inferior: "1.2", superior: "3.4", texto: "1.2 - 3.4" } }),
        ] }],
      },
      {
        codigo: "INMUNOSEROLOGIA",
        observaciones: null,
        etiqueta_cayados: null,
        grupos_seleccionados: ["VIH", "VDRL"],
        secciones: [{ parametros: [parametro("VIH", { valor: "Negativo" })] }],
      },
    ],
  };
}

test("deriva valores utilizados sin convertir cero en vacío ni confirmar defectos", () => {
  const estado = construirEstadoDerivadoCaptura(capturaFicticia());

  assert.deepEqual(estado.valores, { CERO: "0", VIH: "Negativo" });
  assert.deepEqual(estado.unidades, { UNIDAD: "seg" });
  assert.equal(estado.rangos.RANGO.limite_inferior, "1.2");
  assert.equal(estado.observacionesEstudios.HEMOGRAMA, "Revisar muestra ficticia");
  assert.equal(estado.observacionesOrden, "Observación ficticia");
  assert.equal(estado.etiquetaCayados, "Bandas");
  assert.deepEqual([...estado.gruposInmunoserologia], ["VIH", "VDRL"]);
});

test("identifica el alcance completo, incluidos calculados y campos vacíos", () => {
  assert.deepEqual(
    [...obtenerCodigosParametros(capturaFicticia())],
    ["CERO", "CALCULADO", "DEFECTO", "UNIDAD", "RANGO", "VIH"],
  );
});

test("al cambiar estudios conserva la edición local y añade sólo valores nuevos", () => {
  const valores = fusionarValoresCaptura(capturaFicticia(), { CERO: "9.5", LOCAL: "texto" });
  assert.deepEqual(valores, { CERO: "9.5", LOCAL: "texto", VIH: "Negativo" });
});
