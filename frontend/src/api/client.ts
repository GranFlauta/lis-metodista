/**
 * Cliente HTTP para el sistema LIS Laboratorio Clínico.
 * Implementa estrictamente PROMPT_FASE_1.md §5 y §9:
 * - Token JWT almacenado EXCLUSIVAMENTE en memoria (sin almacenamiento persistente en cliente).
 * - Envío automático de cabecera X-LIS-Client: web en refresh y logout.
 * - Credenciales (cookies) en include para la cookie refresh SameSite=Strict.
 * - Reintento automático ante 401 SESION_EXPIRADA (un intento con /api/auth/refresh).
 * - Manejo de 403 DEBE_CAMBIAR_PASSWORD redirigiendo a /cambiar-password.
 */

import { evaluarRefresco } from "./evaluarRefresco";
import { obtenerGeneracionSesion } from "./generacionSesion";

export interface ErrorResponse {
  codigo: string;
  mensaje: string;
  minutos_restantes?: number;
  [key: string]: unknown;
}

export class ApiError extends Error {
  public status: number;
  public codigo: string;
  public extra?: Record<string, unknown>;

  constructor(status: number, codigo: string, mensaje: string, extra?: Record<string, unknown>) {
    super(mensaje);
    this.name = "ApiError";
    this.status = status;
    this.codigo = codigo;
    this.extra = extra;
  }
}

// Token de acceso estrictamente en memoria (§5, §9)
let inMemoryAccessToken: string | null = null;

// Identidad de la sesión actual (id entero publicado por el backend).
let identidadSesion: number | null = null;

// Callbacks para eventos globales del ciclo de sesión
let onSessionExpiredCallback: (() => void) | null = null;
let onMustChangePasswordCallback: (() => void) | null = null;
let refreshInFlight: Promise<string> | null = null;

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function setIdentidadSesion(id: number | null): void {
  identidadSesion =
    typeof id === "number" && Number.isInteger(id) && id > 0 ? id : null;
}

export function getIdentidadSesion(): number | null {
  return identidadSesion;
}

/**
 * Invalida el refresh en curso. La respuesta que llegue después se descarta
 * porque su generación ya no coincidirá con la generación actual.
 */
export function cancelarRefrescoEnCurso(): void {
  refreshInFlight = null;
}

export function setOnSessionExpired(callback: () => void): void {
  onSessionExpiredCallback = callback;
}

export function setOnMustChangePassword(callback: () => void): void {
  onMustChangePasswordCallback = callback;
}

async function renewAccessToken(): Promise<string> {
  if (!refreshInFlight) {
    const generacionSolicitud = obtenerGeneracionSesion();
    const idAnterior = identidadSesion;
    const tokenEnMemoria = inMemoryAccessToken;

    const ejecucion = (async () => {
      const cabeceras: Record<string, string> = {
        "Content-Type": "application/json",
        "X-LIS-Client": "web",
      };
      // El Bearer vincula el refresh con la identidad local. Si la cookie ya
      // pertenece a otra identidad, el backend responde 409 y se fuerza el
      // cierre en lugar de reintentar con un token ajeno.
      if (tokenEnMemoria) {
        cabeceras["Authorization"] = `Bearer ${tokenEnMemoria}`;
      }

      const response = await fetch("/api/auth/refresh", {
        method: "POST",
        headers: cabeceras,
        credentials: "include",
      });

      if (!response.ok) {
        let errorData: ErrorResponse;
        try {
          errorData = await response.json();
        } catch {
          errorData = {
            codigo: "ERROR_DESCONOCIDO",
            mensaje: response.statusText || `Error HTTP ${response.status}`,
          };
        }
        throw new ApiError(response.status, errorData.codigo, errorData.mensaje, errorData);
      }

      const refreshData = (await response.json()) as {
        access_token: string;
        usuario?: { id?: unknown };
      };

      // Descarta respuestas de una generación ya superada.
      if (obtenerGeneracionSesion() !== generacionSolicitud) {
        throw new ApiError(
          409,
          "SESION_GENERACION_OBSOLETA",
          "La respuesta de refresh pertenece a una sesión anterior.",
        );
      }

      const evaluacion = evaluarRefresco({
        generacionSolicitud,
        generacionActual: obtenerGeneracionSesion(),
        idAnterior,
        respuesta: refreshData.usuario,
      });
      if (!evaluacion.valido) {
        throw new ApiError(
          409,
          "SESION_IDENTIDAD_DISTINTA",
          "La identidad de la sesión cambió durante la renovación.",
          { motivo: evaluacion.motivo },
        );
      }

      setAccessToken(refreshData.access_token);
      return refreshData.access_token;
    })();

    refreshInFlight = ejecucion;
    const limpiar = () => {
      // No pisar un refresh más nuevo iniciado tras un cierre forzado.
      if (refreshInFlight === ejecucion) {
        refreshInFlight = null;
      }
    };
    void ejecucion.then(limpiar, limpiar);
  }
  return refreshInFlight;
}

interface RequestOptions extends RequestInit {
  retryOnSessionExpired?: boolean;
  responseType?: "json" | "blob";
}

let pendientesRed = 0;
const observadoresRed = new Set<(pendientes: number) => void>();
export function observarActividadRed(observador: (pendientes: number) => void) {
  observadoresRed.add(observador);
  observador(pendientesRed);
  return () => { observadoresRed.delete(observador); };
}
function notificarActividad(cambio: number) {
  pendientesRed += cambio;
  observadoresRed.forEach((observador) => observador(pendientesRed));
}

export async function apiClient<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  notificarActividad(1);
  try {
  const { retryOnSessionExpired = true, responseType = "json", ...fetchOptions } = options;

  const headers = new Headers(fetchOptions.headers || {});

  // Adjuntar cabecera CSRF requerida en refresh y logout (§5)
  if (endpoint.includes("/api/auth/refresh") || endpoint.includes("/api/auth/logout")) {
    headers.set("X-LIS-Client", "web");
  }

  // Adjuntar Bearer token si existe en memoria
  if (inMemoryAccessToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${inMemoryAccessToken}`);
  }

  if (!headers.has("Content-Type") && !(fetchOptions.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(endpoint, {
    ...fetchOptions,
    headers,
    credentials: "include", // Enviar cookie httpOnly refresh_token
  });

  // Manejo de respuestas 204 No Content
  if (response.status === 204) {
    return undefined as unknown as T;
  }

  if (!response.ok) {
    let errorData: ErrorResponse = {
      codigo: "ERROR_DESCONOCIDO",
      mensaje: "Ocurrió un error en el servidor.",
    };

    try {
      errorData = await response.json();
    } catch {
      errorData.mensaje = response.statusText || `Error HTTP ${response.status}`;
    }

    // Interceptor: 403 DEBE_CAMBIAR_PASSWORD (§9)
    if (response.status === 403 && errorData.codigo === "DEBE_CAMBIAR_PASSWORD") {
      if (onMustChangePasswordCallback) {
        onMustChangePasswordCallback();
      }
      throw new ApiError(response.status, errorData.codigo, errorData.mensaje, errorData);
    }

    // Interceptor: 401 SESION_EXPIRADA en petición normal -> reintentar un refresh (§9)
    if (
      response.status === 401 &&
      errorData.codigo === "SESION_EXPIRADA" &&
      retryOnSessionExpired &&
      inMemoryAccessToken &&
      !endpoint.includes("/api/auth/refresh") &&
      !endpoint.includes("/api/auth/login")
    ) {
      const generacionAntesDelRefresh = obtenerGeneracionSesion();
      const identidadAntesDelRefresh = identidadSesion;

      try {
        await renewAccessToken();
      } catch (refreshError: unknown) {
        if (
          refreshError instanceof ApiError &&
          ((refreshError.status === 401 && refreshError.codigo === "SESION_EXPIRADA") ||
            (refreshError.status === 409 &&
              refreshError.codigo === "SESION_IDENTIDAD_DISTINTA"))
        ) {
          setAccessToken(null);
          setIdentidadSesion(null);
          onSessionExpiredCallback?.();
        }
        throw refreshError;
      }

      // Nunca reintentar con el token de otra identidad ni tras un cambio de
      // generación (login/logout/cierre ocurrido durante la renovación).
      if (
        obtenerGeneracionSesion() !== generacionAntesDelRefresh ||
        identidadSesion !== identidadAntesDelRefresh
      ) {
        throw new ApiError(
          409,
          "SESION_GENERACION_OBSOLETA",
          "La sesión cambió mientras se renovaba el acceso.",
        );
      }

      // Retry the original request once, including heartbeat requests.
      return await apiClient<T>(endpoint, {
        ...options,
        retryOnSessionExpired: false,
      });
    }

    throw new ApiError(response.status, errorData.codigo, errorData.mensaje, errorData);
  }

  return await (responseType === "blob" ? response.blob() : response.json()) as T;
  } finally {
    notificarActividad(-1);
  }
}
