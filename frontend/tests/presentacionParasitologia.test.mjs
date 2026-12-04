import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(
  new URL("../src/features/ordenes/parasitologia/presentacionCualitativa.ts", import.meta.url),
  "utf8",
);
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const {
  esSeccionCualitativaParasitologia,
  nombreVisiblePruebaParasitologia,
  opcionesConValorHistorico,
} = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

test("sólo los dos campos cualitativos de Parasitología usan la tabla especializada", () => {
  const codigos = ["H_PYLORI_HECES", "SANGRE_OCULTA_HECES"];
  assert.equal(esSeccionCualitativaParasitologia("PARASITOLOGIA", "SELECCION_SIMPLE", codigos), true);
  assert.equal(esSeccionCualitativaParasitologia("INMUNOSEROLOGIA", "SELECCION_SIMPLE", codigos), false);
  assert.equal(esSeccionCualitativaParasitologia("PARASITOLOGIA", "LISTA_TEXTO", codigos), false);
  assert.equal(esSeccionCualitativaParasitologia("PARASITOLOGIA", "SELECCION_SIMPLE", [...codigos, "OTRO"]), false);
});

test("presenta nombres compactos porque Muestra ya identifica heces", () => {
  assert.equal(nombreVisiblePruebaParasitologia("H_PYLORI_HECES", "Helicobacter pylori (heces)"), "HELICOBACTER PYLORI");
  assert.equal(nombreVisiblePruebaParasitologia("SANGRE_OCULTA_HECES", "Sangre oculta en heces"), "SANGRE OCULTA EN HECES");
});

test("conserva visible un valor histórico sin convertirlo en opción de catálogo", () => {
  assert.deepEqual(opcionesConValorHistorico(["Negativo", "Positivo"], "Positivo"), ["Negativo", "Positivo"]);
  assert.deepEqual(opcionesConValorHistorico(["Negativo", "Positivo"], "Anterior"), ["Anterior", "Negativo", "Positivo"]);
});
