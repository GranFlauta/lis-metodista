import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(new URL("../src/features/ordenes/ego/presentacionEgo.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const modulo = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

test("química EGO presenta número, unidad y cruces, conservando las opciones cualitativas", () => {
  assert.equal(modulo.etiquetaOpcionQuimicaEgo("+ 30 mg/dL"), "30 mg/dL (+)");
  assert.equal(modulo.etiquetaOpcionQuimicaEgo("++++ 1000 mg/dL"), "1000 mg/dL (++++)");
  assert.equal(modulo.etiquetaOpcionQuimicaEgo("++ 125 Leu/µL"), "125 Leu/µL (++)");
  assert.equal(modulo.etiquetaOpcionQuimicaEgo("+++ 200 Eri/µL"), "200 Eri/µL (+++)");
  assert.equal(modulo.etiquetaOpcionQuimicaEgo("Trazas (15 mg/dL)"), "15 mg/dL (Trazas)");
  for (const opcion of ["Negativo", "Normal", "Aumentado", "Positivo"]) {
    assert.equal(modulo.etiquetaOpcionQuimicaEgo(opcion), opcion);
  }
});

test("captura química EGO selecciona opciones y conserva texto libre editable", () => {
  const opciones = ["Negativo", "Trazas (15 mg/dL)", "+ 30 mg/dL"];
  assert.equal(modulo.opcionSeleccionadaQuimicaEgo("+ 30 mg/dL", opciones), "+ 30 mg/dL");
  assert.equal(modulo.opcionSeleccionadaQuimicaEgo("Resultado propio", opciones), "");
  assert.equal(modulo.valorResultadoQuimicaEgo("30 mg/dL (+)", opciones), "+ 30 mg/dL");
  assert.equal(modulo.valorResultadoQuimicaEgo("Mi resultado", opciones), "Mi resultado");
});

test("la presentación especializada se limita a las tres secciones de EGO", () => {
  for (const grupo of ["FISICO", "QUIMICO", "MICROSCOPICO"]) {
    assert.equal(modulo.esSeccionEgo("EGO", grupo), true);
  }
  assert.equal(modulo.esSeccionEgo("EGO", "OTRO_GRUPO"), false);
  assert.equal(modulo.esSeccionEgo("HEMOGRAMA", "FISICO"), false);
});

test("OTRO es una sugerencia de escritura y no un resultado inventado", () => {
  assert.equal(modulo.iniciarObservacionEgo(""), "OTRO: ");
  assert.equal(modulo.iniciarObservacionEgo("Nota existente"), "Nota existente");
  assert.equal(modulo.esSoloPrefijoObservacionEgo("OTRO: "), true);
  assert.equal(modulo.esSoloPrefijoObservacionEgo("OTRO: Levaduras"), false);
});
