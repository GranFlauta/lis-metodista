/**
 * Pruebas Q1–Q4 del contrato Fase 2B (sesión por pestaña, token en memoria).
 *
 * Mapa desde las pruebas de Fase 2:
 * - Q1 sustituye a clientIdentidadSesion.test.mjs: un 401 ya no reintenta con
 *   refresh; cierra la sesión local una sola vez.
 * - Q2 sustituye la parte generacional de clientIdentidadSesion.test.mjs y
 *   authGeneracionSesion.test.mjs: descarta respuestas de otra generación y
 *   verifica el instante de renovación al ~50%.
 * - Q3 sustituye authGeneracionSesion.test.mjs: renovar con el mismo sub/sid
 *   actualiza el token y descarta respuestas tardías; el latido es abortable.
 * - Q4 cubre el logout por Bearer capturado y su carácter best-effort.
 *
 * Los módulos se transpilan y se enlazan con data URLs, sin navegador.
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

function transpileModule(source) {
  return ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
  }).outputText;
}

function dataUrl(source) {
  return `data:text/javascript;base64,${Buffer.from(source).toString("base64")}`;
}

const raiz = new URL("../src/api/", import.meta.url);
const generacionUrl = dataUrl(
  transpileModule(readFileSync(new URL("generacionSesion.ts", raiz), "utf8")),
);
const urlApiUrl = dataUrl(
  transpileModule(readFileSync(new URL("urlApi.ts", raiz), "utf8")),
);
const renovacionUrl = dataUrl(
  transpileModule(readFileSync(new URL("renovacionSesion.ts", raiz), "utf8")),
);
const identidadUrl = dataUrl(
  transpileModule(readFileSync(new URL("identidadUsuario.ts", raiz), "utf8")),
);
const clienteUrl = dataUrl(
  transpileModule(readFileSync(new URL("client.ts", raiz), "utf8"))
    .replaceAll('"./generacionSesion"', JSON.stringify(generacionUrl))
    .replaceAll('"./urlApi"', JSON.stringify(urlApiUrl)),
);
const authUrl = dataUrl(
  transpileModule(readFileSync(new URL("auth.ts", raiz), "utf8"))
    .replaceAll('"./client"', JSON.stringify(clienteUrl))
    .replaceAll('"./identidadUsuario"', JSON.stringify(identidadUrl))
    .replaceAll('"./generacionSesion"', JSON.stringify(generacionUrl))
    .replaceAll('"./renovacionSesion"', JSON.stringify(renovacionUrl)),
);

const cliente = await import(clienteUrl);
const auth = await import(authUrl);
const generacion = await import(generacionUrl);
const renovacion = await import(renovacionUrl);

function aplazado() {
  let resolve;
  const promise = new Promise((resolver) => {
    resolve = resolver;
  });
  return { promise, resolve };
}

function respuestaJson(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function tokenResponse(id, accessToken, expiresIn = 600) {
  return {
    access_token: accessToken,
    token_type: "bearer",
    expires_in: expiresIn,
    debe_cambiar_password: false,
    usuario: {
      id,
      usuario: "bio",
      nombres: "Bio",
      apellido_paterno: "Prueba",
      apellido_materno: null,
      rol: "BIOQUIMICO",
      escritura_habilitada: true,
    },
  };
}

function limpiarSesionCliente() {
  cliente.setAccessToken(null);
  cliente.setIdentidadSesion(null);
  cliente.setOnSessionExpired(() => {});
  cliente.setOnMustChangePassword(() => {});
}

// Q1 -------------------------------------------------------------------------
test("Q1: un 401 autenticado cierra la sesión local una sola vez y no reintenta", async () => {
  const fetchOriginal = globalThis.fetch;
  const llamadas = [];
  let expiradas = 0;

  cliente.setOnSessionExpired(() => {
    expiradas += 1;
  });
  globalThis.fetch = async (url, opciones) => {
    llamadas.push({
      url,
      authorization: new Headers(opciones.headers).get("Authorization"),
    });
    return respuestaJson({ codigo: "SESION_EXPIRADA", mensaje: "Sesión vencida" }, 401);
  };

  try {
    cliente.setAccessToken("token-a");
    cliente.setIdentidadSesion(11);

    await assert.rejects(
      cliente.apiClient("/api/ordenes/1"),
      (error) => error instanceof cliente.ApiError && error.status === 401,
    );

    assert.equal(llamadas.length, 1, "no debe haber reintento ni refresh");
    assert.equal(llamadas[0].authorization, "Bearer token-a");
    assert.equal(cliente.getAccessToken(), null);
    assert.equal(cliente.getIdentidadSesion(), null);
    assert.equal(expiradas, 1);
  } finally {
    limpiarSesionCliente();
    globalThis.fetch = fetchOriginal;
  }
});

// Q2 -------------------------------------------------------------------------
test("Q2: descarta respuestas de una generación anterior y renueva al 50% de expires_in", async () => {
  const fetchOriginal = globalThis.fetch;
  const respuestaOriginal = aplazado();
  const solicitudIniciada = aplazado();
  let expiradas = 0;

  cliente.setOnSessionExpired(() => {
    expiradas += 1;
  });
  globalThis.fetch = async () => {
    solicitudIniciada.resolve();
    return respuestaOriginal.promise;
  };

  try {
    cliente.setAccessToken("token-sesion-a");
    cliente.setIdentidadSesion(41);

    const solicitud = cliente.apiClient("/api/ordenes/12", { method: "POST" });
    await solicitudIniciada.promise;

    generacion.avanzarGeneracionSesion();
    cliente.setAccessToken("token-sesion-b");
    cliente.setIdentidadSesion(42);
    respuestaOriginal.resolve(
      respuestaJson({ codigo: "SESION_EXPIRADA", mensaje: "Expirada" }, 401),
    );

    await assert.rejects(solicitud, (error) =>
      error.codigo === "SESION_GENERACION_OBSOLETA",
    );
    assert.equal(cliente.getAccessToken(), "token-sesion-b");
    assert.equal(cliente.getIdentidadSesion(), 42);
    assert.equal(expiradas, 0, "una respuesta obsoleta no debe cerrar la sesión nueva");
  } finally {
    limpiarSesionCliente();
    globalThis.fetch = fetchOriginal;
  }

  // ~50% de la vida del token, con mínimo de 1 s.
  assert.equal(renovacion.calcularRetrasoRenovacionMs(600), 300_000);
  assert.equal(renovacion.calcularRetrasoRenovacionMs(1), 1_000);
  assert.equal(renovacion.calcularRetrasoRenovacionMs(0), null);
  assert.equal(renovacion.calcularRetrasoRenovacionMs(-5), null);
  assert.equal(renovacion.calcularRetrasoRenovacionMs(NaN), null);
  assert.equal(renovacion.calcularRetrasoReintentoRenovacionMs(), 30_000);
});

test("Q5: descarta un 401 obsoleto cuyo cuerpo termina tras un nuevo login", async () => {
  const fetchOriginal = globalThis.fetch;
  const cuerpo = aplazado();
  const lecturaIniciada = aplazado();
  let expiradas = 0;
  cliente.setOnSessionExpired(() => {
    expiradas += 1;
  });
  globalThis.fetch = async () => ({
    status: 401,
    ok: false,
    statusText: "Unauthorized",
    json() {
      lecturaIniciada.resolve();
      return cuerpo.promise;
    },
  });

  try {
    cliente.setAccessToken("token-sesion-a");
    cliente.setIdentidadSesion(51);
    const solicitud = cliente.apiClient("/api/ordenes");
    await lecturaIniciada.promise;

    generacion.avanzarGeneracionSesion();
    cliente.setAccessToken("token-sesion-b");
    cliente.setIdentidadSesion(52);
    cuerpo.resolve({ codigo: "SESION_EXPIRADA", mensaje: "Vencida" });

    await assert.rejects(solicitud, (error) =>
      error.codigo === "SESION_GENERACION_OBSOLETA",
    );
    assert.equal(cliente.getAccessToken(), "token-sesion-b");
    assert.equal(cliente.getIdentidadSesion(), 52);
    assert.equal(expiradas, 0);
  } finally {
    limpiarSesionCliente();
    globalThis.fetch = fetchOriginal;
  }
});

// Q3 -------------------------------------------------------------------------
test("Q3: renovar conserva la sesión y descarta respuestas tardías; el latido es abortable", async () => {
  const fetchOriginal = globalThis.fetch;
  let expiradas = 0;
  cliente.setOnSessionExpired(() => {
    expiradas += 1;
  });

  try {
    cliente.setAccessToken("token-viejo");
    cliente.setIdentidadSesion(7);
    let llamadaRenovar;
    globalThis.fetch = async (url, opciones) => {
      llamadaRenovar = { url, headers: new Headers(opciones.headers) };
      return respuestaJson(tokenResponse(7, "token-renovado"));
    };

    const respuesta = await auth.renovarApi();
    assert.equal(respuesta.access_token, "token-renovado");
    assert.equal(cliente.getAccessToken(), "token-renovado");
    assert.equal(cliente.getIdentidadSesion(), 7);
    assert.equal(llamadaRenovar.url, "/api/auth/renovar");
    assert.equal(llamadaRenovar.headers.get("X-LIS-Client"), "web");
    assert.equal(llamadaRenovar.headers.get("Authorization"), "Bearer token-viejo");

    // Una renovación en vuelo que termina después de un login se descarta.
    const pendiente = aplazado();
    const iniciada = aplazado();
    globalThis.fetch = async (url, opciones) => {
      assert.equal(url, "/api/auth/renovar");
      assert.equal(new Headers(opciones.headers).get("Authorization"), "Bearer token-renovado");
      iniciada.resolve();
      return pendiente.promise;
    };
    const renovacionTardia = auth.renovarApi();
    await iniciada.promise;

    generacion.avanzarGeneracionSesion();
    cliente.setAccessToken("token-sesion-nueva");
    cliente.setIdentidadSesion(8);
    pendiente.resolve(respuestaJson(tokenResponse(7, "token-obsoleto")));

    await assert.rejects(renovacionTardia, (error) =>
      error.codigo === "SESION_GENERACION_OBSOLETA",
    );
    assert.equal(cliente.getAccessToken(), "token-sesion-nueva");
    assert.equal(cliente.getIdentidadSesion(), 8);

    // El latido envía el Bearer y se puede abortar sin cerrar la sesión.
    const controlador = new AbortController();
    const latidoIniciado = aplazado();
    let cabeceraLatido = null;
    globalThis.fetch = (url, opciones) => {
      cabeceraLatido = new Headers(opciones.headers).get("Authorization");
      assert.equal(url, "/api/auth/heartbeat");
      latidoIniciado.resolve();
      return new Promise((_resolver, rechazar) => {
        opciones.signal.addEventListener("abort", () => {
          rechazar(new DOMException("Aborted", "AbortError"));
        });
      });
    };

    const latido = auth.heartbeatApi(true, controlador.signal);
    await latidoIniciado.promise;
    assert.equal(cabeceraLatido, "Bearer token-sesion-nueva");
    controlador.abort();
    await assert.rejects(latido, (error) => error.name === "AbortError");
    assert.equal(cliente.getAccessToken(), "token-sesion-nueva");
    assert.equal(expiradas, 0, "abortar el latido no es un 401");
  } finally {
    limpiarSesionCliente();
    globalThis.fetch = fetchOriginal;
  }
});

// Q4 -------------------------------------------------------------------------
test("Q4: logout envía el Bearer capturado en segundo plano y nunca propaga errores", async () => {
  const fetchOriginal = globalThis.fetch;
  const llamadas = [];
  try {
    cliente.setAccessToken("token-de-la-sesion");
    globalThis.fetch = async (url, opciones) => {
      llamadas.push({
        url,
        method: opciones.method,
        authorization: new Headers(opciones.headers).get("Authorization"),
        cliente: new Headers(opciones.headers).get("X-LIS-Client"),
        tieneSignal: opciones.signal instanceof AbortSignal,
      });
      return new Response(null, { status: 204 });
    };

    // El estado local ya se limpió antes de que salga la petición.
    cliente.setAccessToken(null);
    await auth.logoutApi("token-de-la-sesion");

    assert.deepEqual(llamadas, [
      {
        url: "/api/auth/logout",
        method: "POST",
        authorization: "Bearer token-de-la-sesion",
        cliente: "web",
        tieneSignal: true,
      },
    ]);

    // Un fallo de red no debe romper el cierre local.
    globalThis.fetch = async () => {
      throw new TypeError("sin red");
    };
    await assert.doesNotReject(auth.logoutApi("token-de-la-sesion"));
  } finally {
    limpiarSesionCliente();
    globalThis.fetch = fetchOriginal;
  }
});
