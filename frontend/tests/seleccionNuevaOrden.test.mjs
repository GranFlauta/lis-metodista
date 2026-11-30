import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(new URL("../src/features/ordenes/seleccionNuevaOrden.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const modulo = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

test("Inmunoserología vacía no bloquea ni se envía junto con otros estudios", () => {
  const seleccionados = new Set(["HEMOGRAMA", "INMUNOSEROLOGIA"]);
  const grupos = new Set();

  assert.equal(modulo.hayEstudiosValidosParaOrden(seleccionados, grupos), true);
  assert.deepEqual(modulo.construirEstudiosPayload(seleccionados, grupos, false), [
    { codigo: "HEMOGRAMA" },
  ]);
});

test("Inmunoserología sola requiere al menos un subestudio", () => {
  const seleccionados = new Set(["INMUNOSEROLOGIA"]);
  const grupos = new Set();

  assert.equal(modulo.hayEstudiosValidosParaOrden(seleccionados, grupos), false);
  assert.deepEqual(modulo.construirEstudiosPayload(seleccionados, grupos, false), []);
});

test("conserva los subestudios elegidos y la compatibilidad con Parasitología legada", () => {
  assert.deepEqual(
    modulo.construirEstudiosPayload(new Set(["INMUNOSEROLOGIA"]), new Set(["PCR"]), false),
    [{ codigo: "INMUNOSEROLOGIA", grupos: ["PCR"] }],
  );
  assert.deepEqual(
    modulo.construirEstudiosPayload(new Set(["PARASITOLOGIA"]), new Set(), true),
    [{ codigo: "INMUNOSEROLOGIA", grupos: ["PARASITOLOGIA"] }],
  );
});
