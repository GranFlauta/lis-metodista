import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(
  new URL("../src/api/generacionSesion.ts", import.meta.url),
  "utf8",
);
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const modulo = await import(
  `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`
);

test("la generación inicial es un entero no negativo", () => {
  const generacion = modulo.obtenerGeneracionSesion();
  assert.equal(Number.isInteger(generacion), true);
  assert.ok(generacion >= 0);
});

test("avanzar incrementa exactamente una unidad y devuelve la nueva generación", () => {
  const antes = modulo.obtenerGeneracionSesion();
  const nueva = modulo.avanzarGeneracionSesion();
  assert.equal(nueva, antes + 1);
  assert.equal(modulo.obtenerGeneracionSesion(), nueva);
});

test("una generación vigente se reconoce y una anterior deja de serlo", () => {
  const anterior = modulo.obtenerGeneracionSesion();
  const vigente = modulo.avanzarGeneracionSesion();
  assert.equal(modulo.generacionSesionVigente(vigente), true);
  assert.equal(modulo.generacionSesionVigente(anterior), false);
});

test("valores no enteros nunca se consideran vigentes", () => {
  const vigente = modulo.obtenerGeneracionSesion();
  for (const valor of [undefined, null, "1", 1.5, NaN, Infinity, -1]) {
    assert.equal(
      modulo.generacionSesionVigente(valor),
      false,
      `generación ${String(valor)} no debía ser vigente`,
    );
  }
  assert.equal(modulo.generacionSesionVigente(vigente), true);
});
