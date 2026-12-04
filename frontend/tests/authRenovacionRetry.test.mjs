import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

function transpileModule(source) {
  return ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.ES2022,
      target: ts.ScriptTarget.ES2020,
      jsx: ts.JsxEmit.React,
    },
  }).outputText;
}

function dataUrl(source) {
  return `data:text/javascript;base64,${Buffer.from(source).toString("base64")}`;
}

const raizApi = new URL("../src/api/", import.meta.url);
const generacionUrl = dataUrl(
  transpileModule(readFileSync(new URL("generacionSesion.ts", raizApi), "utf8")),
);
const urlApiUrl = dataUrl(
  transpileModule(readFileSync(new URL("urlApi.ts", raizApi), "utf8")),
);
const renovacionUrl = dataUrl(
  transpileModule(readFileSync(new URL("renovacionSesion.ts", raizApi), "utf8")),
);
const identidadUrl = dataUrl(
  transpileModule(readFileSync(new URL("identidadUsuario.ts", raizApi), "utf8")),
);
const clienteUrl = dataUrl(
  transpileModule(readFileSync(new URL("client.ts", raizApi), "utf8"))
    .replaceAll('"./generacionSesion"', JSON.stringify(generacionUrl))
    .replaceAll('"./urlApi"', JSON.stringify(urlApiUrl)),
);
const authUrl = dataUrl(
  transpileModule(readFileSync(new URL("auth.ts", raizApi), "utf8"))
    .replaceAll('"./client"', JSON.stringify(clienteUrl))
    .replaceAll('"./identidadUsuario"', JSON.stringify(identidadUrl))
    .replaceAll('"./generacionSesion"', JSON.stringify(generacionUrl))
    .replaceAll('"./renovacionSesion"', JSON.stringify(renovacionUrl)),
);

const reactMockUrl = dataUrl(`
  let hookIndex = 0;
  const states = [];
  const refs = [];
  export function resetHooks() {
    hookIndex = 0;
    states.length = 0;
    refs.length = 0;
  }
  export const Fragment = Symbol("Fragment");
  export function createContext(value) {
    return { Provider: { defaultValue: value } };
  }
  export function useState(initial) {
    const index = hookIndex++;
    states[index] ??= initial;
    return [states[index], (next) => {
      states[index] = typeof next === "function" ? next(states[index]) : next;
    }];
  }
  export function useRef(initial) {
    const index = hookIndex++;
    refs[index] ??= { current: initial };
    return refs[index];
  }
  export function useCallback(callback) {
    hookIndex++;
    return callback;
  }
  export function useEffect() {
    hookIndex++;
  }
  export function useContext(context) {
    hookIndex++;
    return context.defaultValue;
  }
  const React = {
    Fragment,
    createElement(type, props, ...children) {
      return { type, props: { ...(props ?? {}), children } };
    },
  };
  export default React;
`);
const authProviderUrl = dataUrl(
  transpileModule(
    readFileSync(new URL("../src/features/auth/AuthProvider.tsx", import.meta.url), "utf8"),
  )
    .replaceAll('"react"', JSON.stringify(reactMockUrl))
    .replaceAll('"../../api/auth"', JSON.stringify(authUrl))
    .replaceAll('"../../api/client"', JSON.stringify(clienteUrl))
    .replaceAll('"../../api/generacionSesion"', JSON.stringify(generacionUrl))
    .replaceAll('"../../api/renovacionSesion"', JSON.stringify(renovacionUrl)),
);

test("reintenta la renovación en un nuevo tick tras un fallo de red", async () => {
  const { AuthProvider } = await import(authProviderUrl);
  const reactMock = await import(reactMockUrl);
  const cliente = await import(clienteUrl);
  reactMock.resetHooks();
  const fetchOriginal = globalThis.fetch;
  const windowOriginal = globalThis.window;
  const timers = new Map();
  let nextTimerId = 1;
  globalThis.window = {
    setTimeout(callback, delay) {
      const id = nextTimerId++;
      timers.set(id, { callback, delay });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id);
    },
    setInterval() {
      return nextTimerId++;
    },
    clearInterval() {},
  };
  globalThis.fetch = async (endpoint) => {
    if (endpoint === "/api/auth/login") {
      return new Response(JSON.stringify({
        access_token: "access-a",
        token_type: "bearer",
        expires_in: 600,
        debe_cambiar_password: false,
        usuario: {
          id: 8,
          usuario: "bio",
          nombres: "Bio",
          apellido_paterno: "Prueba",
          apellido_materno: null,
          rol: "BIOQUIMICO",
          escritura_habilitada: true,
        },
      }), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    throw new TypeError("network unavailable");
  };

  try {
    const tree = AuthProvider({ children: null });
    await tree.props.value.login({ usuario: "bio", password: "pass" });

    const [renovacion] = timers.values();
    assert.equal(renovacion.delay, 300_000);
    timers.clear();
    renovacion.callback();
    await new Promise((resolve) => setImmediate(resolve));

    const [reintento] = timers.values();
    assert.ok(reintento, "debe quedar programado un próximo intento");
    assert.equal(reintento.delay, 30_000);

    cliente.setAccessToken(null);
    cliente.setIdentidadSesion(null);
  } finally {
    globalThis.fetch = fetchOriginal;
    if (windowOriginal === undefined) delete globalThis.window;
    else globalThis.window = windowOriginal;
  }
});

test("un heartbeat obsoleto no libera el bloqueo del heartbeat vigente", async () => {
  const { AuthProvider } = await import(authProviderUrl);
  const reactMock = await import(reactMockUrl);
  const cliente = await import(clienteUrl);
  reactMock.resetHooks();

  const fetchOriginal = globalThis.fetch;
  const windowOriginal = globalThis.window;
  const pendientes = [];
  let tokenNumero = 0;
  let timerNumero = 0;
  globalThis.window = {
    setTimeout() {
      return ++timerNumero;
    },
    clearTimeout() {},
    setInterval() {
      return ++timerNumero;
    },
    clearInterval() {},
  };
  globalThis.fetch = async (endpoint) => {
    if (endpoint === "/api/auth/login") {
      tokenNumero += 1;
      return new Response(JSON.stringify({
        access_token: `access-${tokenNumero}`,
        token_type: "bearer",
        expires_in: 600,
        debe_cambiar_password: false,
        usuario: {
          id: 8,
          usuario: "bio",
          nombres: "Bio",
          apellido_paterno: "Prueba",
          apellido_materno: null,
          rol: "BIOQUIMICO",
          escritura_habilitada: true,
        },
      }), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    if (endpoint === "/api/auth/heartbeat") {
      return new Promise((resolve) => pendientes.push(resolve));
    }
    if (endpoint === "/api/auth/logout") {
      return new Response(null, { status: 204 });
    }
    throw new Error(`Unexpected endpoint: ${endpoint}`);
  };

  const respuestaLatido = () => new Response(JSON.stringify({
    segundos_restantes_inactividad: 3000,
    intervalo_latido_seg: 300,
  }), { status: 200, headers: { "Content-Type": "application/json" } });

  try {
    const tree = AuthProvider({ children: null });
    const auth = tree.props.value;
    await auth.login({ usuario: "bio", password: "pass" });
    const heartbeatViejo = auth.seguirConectado();
    assert.equal(pendientes.length, 1);

    await auth.logout();
    await auth.login({ usuario: "bio", password: "pass" });
    const heartbeatVigente = auth.seguirConectado();
    assert.equal(pendientes.length, 2);

    pendientes[0](respuestaLatido());
    await heartbeatViejo;
    await auth.seguirConectado();
    assert.equal(pendientes.length, 2, "el latido viejo no debe liberar el bloqueo nuevo");

    pendientes[1](respuestaLatido());
    await new Promise((resolve) => setImmediate(resolve));
    assert.equal(pendientes.length, 3, "la actividad pendiente se procesa al terminar el latido vigente");
    pendientes[2](respuestaLatido());
    await heartbeatVigente;

    cliente.setAccessToken(null);
    cliente.setIdentidadSesion(null);
  } finally {
    globalThis.fetch = fetchOriginal;
    if (windowOriginal === undefined) delete globalThis.window;
    else globalThis.window = windowOriginal;
  }
});
