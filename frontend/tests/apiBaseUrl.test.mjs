import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

function transpileModule(source) {
  return ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.ES2022,
      target: ts.ScriptTarget.ES2020,
    },
  }).outputText;
}

const raizApi = new URL("../src/api/", import.meta.url);
const urlApi = await import(
  `data:text/javascript;base64,${Buffer.from(
    transpileModule(readFileSync(new URL("urlApi.ts", raizApi), "utf8")),
  ).toString("base64")}`
);

test("S9: VITE_API_BASE_URL compone el endpoint sin duplicar barras", () => {
  assert.equal(urlApi.componerUrlApi("/api/health", undefined), "/api/health");
  assert.equal(urlApi.componerUrlApi("/api/health", ""), "/api/health");
  assert.equal(
    urlApi.componerUrlApi("/api/health", "https://api.example.com"),
    "https://api.example.com/api/health",
  );
  assert.equal(
    urlApi.componerUrlApi("/api/informes/F-1/pdf?version=2", "https://api.example.com///"),
    "https://api.example.com/api/informes/F-1/pdf?version=2",
  );
  assert.equal(
    urlApi.componerUrlApi("api/pacientes", "https://api.example.com/"),
    "https://api.example.com/api/pacientes",
  );
});

test("S9: una URL absoluta no se reescribe y el cliente usa la variable de Vite", () => {
  assert.equal(
    urlApi.componerUrlApi("https://otro.example.com/api/x", "https://api.example.com"),
    "https://otro.example.com/api/x",
  );
  const cliente = readFileSync(new URL("client.ts", raizApi), "utf8");
  assert.match(cliente, /import\.meta\.env\?\.VITE_API_BASE_URL/);
  assert.match(cliente, /componerUrlApi\(endpoint,/);
});
