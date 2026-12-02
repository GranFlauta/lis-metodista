import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(
  new URL("../src/api/evaluarRefresco.ts", import.meta.url),
  "utf8",
);
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const modulo = await import(
  `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`
);

const base = {
  generacionSolicitud: 3,
  generacionActual: 3,
  idAnterior: 7,
  respuesta: { id: 7 },
};

test("acepta la misma identidad en la misma generación", () => {
  assert.deepEqual(modulo.evaluarRefresco(base), { valido: true, id: 7 });
});

test("descarta cualquier respuesta de una generación anterior", () => {
  assert.deepEqual(
    modulo.evaluarRefresco({ ...base, generacionSolicitud: 2 }),
    { valido: false, motivo: "GENERACION_OBSOLETA" },
  );
  // Aunque la identidad coincida, la generación manda.
  assert.deepEqual(
    modulo.evaluarRefresco({ ...base, generacionSolicitud: 4 }),
    { valido: false, motivo: "GENERACION_OBSOLETA" },
  );
});

test("rechaza identities ausentes, nulas, no enteras o no positivas", () => {
  for (const respuesta of [
    undefined,
    null,
    {},
    { id: undefined },
    { id: null },
    { id: "7" },
    { id: 0 },
    { id: -7 },
    { id: 7.5 },
  ]) {
    assert.deepEqual(
      modulo.evaluarRefresco({ ...base, respuesta }),
      { valido: false, motivo: "IDENTIDAD_INVALIDA" },
      `respuesta ${JSON.stringify(respuesta)} debía rechazarse`,
    );
  }
});

test("rechaza la identidad anterior si no es un entero positivo", () => {
  for (const idAnterior of [undefined, null, 0, -1, 1.5, "7"]) {
    assert.deepEqual(
      modulo.evaluarRefresco({ ...base, idAnterior }),
      { valido: false, motivo: "IDENTIDAD_INVALIDA" },
      `idAnterior=${String(idAnterior)} debía rechazarse`,
    );
  }
});

test("una identidad distinta fuerza el cierre y nunca se considera válida", () => {
  assert.deepEqual(
    modulo.evaluarRefresco({ ...base, respuesta: { id: 8 } }),
    { valido: false, motivo: "IDENTIDAD_DISTINTA" },
  );
});

test("undefined y null nunca equivalen a una identidad previa ausente", () => {
  assert.deepEqual(
    modulo.evaluarRefresco({ ...base, idAnterior: undefined, respuesta: { id: undefined } }),
    { valido: false, motivo: "IDENTIDAD_INVALIDA" },
  );
  assert.deepEqual(
    modulo.evaluarRefresco({ ...base, idAnterior: null, respuesta: { id: null } }),
    { valido: false, motivo: "IDENTIDAD_INVALIDA" },
  );
});

test("extraerIdUsuario sólo publica enteros positivos", () => {
  assert.equal(modulo.extraerIdUsuario({ id: 12 }), 12);
  for (const valor of [undefined, null, {}, { id: 0 }, { id: -1 }, { id: 1.2 }, { id: "12" }]) {
    assert.equal(modulo.extraerIdUsuario(valor), null);
  }
});
