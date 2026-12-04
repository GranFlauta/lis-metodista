import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(
  new URL("../src/features/ordenes/captura/controlSolicitudes.ts", import.meta.url),
  "utf8",
);
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const { ControlUltimaRespuesta } = await import(
  `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`
);

test("una respuesta anterior no puede sobrescribir la solicitud más reciente", () => {
  const control = new ControlUltimaRespuesta();
  const primera = control.iniciar();
  const segunda = control.iniciar();

  assert.equal(control.esVigente(segunda), true);
  assert.equal(control.esVigente(primera), false);
});

test("una edición local invalida el cálculo que todavía está en vuelo", () => {
  const control = new ControlUltimaRespuesta();
  const calculo = control.iniciar();

  control.invalidar();

  assert.equal(control.esVigente(calculo), false);
});

test("un guardado confirmado invalida cálculos iniciados con el estado anterior", () => {
  const control = new ControlUltimaRespuesta();
  const calculoAntesDeGuardar = control.iniciar();

  control.invalidar();
  const calculoPosterior = control.iniciar();

  assert.equal(control.esVigente(calculoAntesDeGuardar), false);
  assert.equal(control.esVigente(calculoPosterior), true);
});
