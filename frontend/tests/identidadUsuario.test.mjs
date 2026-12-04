import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(new URL("../src/api/identidadUsuario.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const modulo = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

test("acepta un id numérico positivo", () => {
  const usuario = { id: 7, usuario: "bio" };
  assert.equal(modulo.validarIdentidadUsuario(usuario), usuario);
  assert.deepEqual(modulo.validarListaIdentidades([usuario]), [usuario]);
});

test("rechaza una respuesta que sólo trae id_usuario (sin fallback silencioso)", () => {
  assert.throws(
    () => modulo.validarIdentidadUsuario({ id_usuario: 7, usuario: "bio" }),
    /Contrato de identidad inválido/,
  );
});

test("rechaza id ausente, cero, negativo, decimal o tipo incorrecto", () => {
  for (const id of [undefined, null, 0, -1, 1.5, "7"]) {
    assert.throws(
      () => modulo.validarIdentidadUsuario({ id, usuario: "bio" }),
      /Contrato de identidad inválido/,
      `id=${String(id)} debía rechazarse`,
    );
  }
});

test("la lista también falla si un elemento incumple el contrato", () => {
  assert.throws(
    () => modulo.validarListaIdentidades([{ id: 1 }, { usuario: "sin-id" }]),
    /Contrato de identidad inválido/,
  );
});
