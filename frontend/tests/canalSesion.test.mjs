import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(
  new URL("../src/features/auth/canalSesion.ts", import.meta.url),
  "utf8",
);
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const modulo = await import(
  `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`
);

const esperar = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

test("validarEventoSesion acepta sólo el contrato {tipo, tabId, ts}", () => {
  assert.deepEqual(
    modulo.validarEventoSesion({ tipo: "login", tabId: "tab-1", ts: 123 }),
    { tipo: "login", tabId: "tab-1", ts: 123 },
  );
  assert.deepEqual(
    modulo.validarEventoSesion({ tipo: "logout", tabId: "tab-1", ts: 0 }),
    { tipo: "logout", tabId: "tab-1", ts: 0 },
  );

  for (const dato of [
    undefined,
    null,
    {},
    { tipo: "otro", tabId: "tab-1", ts: 1 },
    { tipo: "login", tabId: "", ts: 1 },
    { tipo: "login", tabId: 1, ts: 1 },
    { tipo: "login", tabId: "tab-1", ts: "1" },
    { tipo: "login", tabId: "tab-1", ts: NaN },
    { tipo: "login", tabId: "tab-1", ts: Infinity },
  ]) {
    assert.equal(
      modulo.validarEventoSesion(dato),
      null,
      `evento ${JSON.stringify(dato)} debía rechazarse`,
    );
  }
});

test("el canal se llama lis-auth y cada pestaña tiene un tabId estable", () => {
  assert.equal(modulo.NOMBRE_CANAL_SESION, "lis-auth");
  assert.equal(typeof modulo.obtenerTabIdSesion(), "string");
  assert.ok(modulo.obtenerTabIdSesion().length > 0);
  assert.equal(modulo.obtenerTabIdSesion(), modulo.obtenerTabIdSesion());
});

test("publicarEventoSesion emite {tipo, tabId, ts} sólo con el tipo pedido", async () => {
  const receptor = new BroadcastChannel(modulo.NOMBRE_CANAL_SESION);
  try {
    const recibido = new Promise((resolve, reject) => {
      const temporizador = setTimeout(
        () => reject(new Error("No llegó el evento de sesión")),
        2000,
      );
      receptor.addEventListener(
        "message",
        (mensaje) => {
          clearTimeout(temporizador);
          resolve(mensaje.data);
        },
        { once: true },
      );
    });

    modulo.publicarEventoSesion("login");
    const evento = await recibido;

    assert.equal(evento.tipo, "login");
    assert.equal(evento.tabId, modulo.obtenerTabIdSesion());
    assert.equal(typeof evento.ts, "number");
    assert.equal(Number.isFinite(evento.ts), true);
  } finally {
    receptor.close();
  }
});

test("suscribirEventosSesion ignora la propia pestaña y cierra ante otra", async () => {
  const recibidos = [];
  const desuscribir = modulo.suscribirEventosSesion((evento) => recibidos.push(evento));
  const emisor = new BroadcastChannel(modulo.NOMBRE_CANAL_SESION);

  try {
    // Evento de la propia pestaña: no debe notificarse.
    modulo.publicarEventoSesion("logout");
    await esperar(50);
    assert.equal(recibidos.length, 0);

    // Evento inválido: tampoco debe notificarse.
    emisor.postMessage({ tipo: "desconocido", tabId: "otra", ts: Date.now() });
    await esperar(50);
    assert.equal(recibidos.length, 0);

    // Evento de otra pestaña: dispara el manejador.
    emisor.postMessage({ tipo: "login", tabId: "otra-pestana", ts: Date.now() });
    await esperar(100);
    assert.equal(recibidos.length, 1);
    assert.equal(recibidos[0].tipo, "login");
    assert.equal(recibidos[0].tabId, "otra-pestana");
  } finally {
    desuscribir();
    emisor.close();
  }
});
