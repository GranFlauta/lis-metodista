/**
 * Cliente HTTP del sistema LIS (Fase 2B: sesión por pestaña).
 * - Token JWT EXCLUSIVAMENTE en memoria; sin storage ni cookies propias.
 * - Sin cookie de refresh y sin reintentos automáticos.
 * - Cualquier 401 autenticado cierra la sesión local, sin reintentar.
 * - Las respuestas de una generación o identidad anterior se descartan.
 * - X-LIS-Client: web sólo en renovar y logout.
 */

import { generacionSesionVigente, obtenerGeneracionSesion } from "./generacionSesion";
import { componerUrlApi } from "./urlApi";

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

// Token de acceso estrictamente en memoria.
let inMemoryAccessToken: string | null = null;

// Identidad de la sesión actual (id entero publicado por el backend).
let identidadSesion: number | null = null;

// Callbacks para eventos globales del ciclo de sesión.
let onSessionExpiredCallback: (() => void) | null = null;
let onMustChangePasswordCallback: (() => void) | null = null;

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

export function setOnSessionExpired(callback: () => void): void {
  onSessionExpiredCallback = callback;
}

export function setOnMustChangePassword(callback: () => void): void {
  onMustChangePasswordCallback = callback;
}

interface RequestOptions extends RequestInit {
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

function necesitaCabeceraClienteWeb(endpoint: string): boolean {
  return (
    endpoint.includes("/api/auth/renovar") ||
    endpoint.includes("/api/auth/logout")
  );
}

function respuestaDeSesionObsoleta(): ApiError {
  return new ApiError(
    409,
    "SESION_GENERACION_OBSOLETA",
    "La respuesta pertenece a una sesión anterior.",
  );
}

export async function apiClient<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const generacionSolicitud = obtenerGeneracionSesion();
  const identidadSolicitud = identidadSesion;
  const esLogin = endpoint.includes("/api/auth/login");
  const esLogout = endpoint.includes("/api/auth/logout");
  const verificarSolicitudVigente = () => {
    if (
      !generacionSesionVigente(generacionSolicitud) ||
      identidadSesion !== identidadSolicitud
    ) {
      throw respuestaDeSesionObsoleta();
    }
  };

  notificarActividad(1);
  try {
    const { responseType = "json", ...fetchOptions } = options;
    const headers = new Headers(fetchOptions.headers || {});

    if (necesitaCabeceraClienteWeb(endpoint)) {
      headers.set("X-LIS-Client", "web");
    }

    if (inMemoryAccessToken && !headers.has("Authorization")) {
      headers.set("Authorization", `Bearer ${inMemoryAccessToken}`);
    }

    if (!headers.has("Content-Type") && !(fetchOptions.body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
    }

    // VITE_API_BASE_URL se fija en el build de staging; vacío conserva el
    // mismo origen del despliegue on-premise.
    const url = componerUrlApi(endpoint, import.meta.env?.VITE_API_BASE_URL);
    const response = await fetch(url, {
      ...fetchOptions,
      headers,
      credentials: "same-origin",
    });

    // Descarta respuestas que llegaron después de un login/logout/cierre. La
    // comprobación se hace antes de aplicar cualquier efecto sobre la sesión.
    verificarSolicitudVigente();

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

      verificarSolicitudVigente();

      // 403 DEBE_CAMBIAR_PASSWORD: sólo actúa sobre la sesión que originó la solicitud.
      if (response.status === 403 && errorData.codigo === "DEBE_CAMBIAR_PASSWORD") {
        onMustChangePasswordCallback?.();
        throw new ApiError(response.status, errorData.codigo, errorData.mensaje, errorData);
      }

      // Cualquier 401 autenticado cierra la sesión local, sin reintentos.
      // Un 401 de login son credenciales inválidas y no una sesión expirada;
      // un 401 de logout es irrelevante porque la sesión ya se cerró localmente.
      if (response.status === 401 && !esLogin && !esLogout) {
        setAccessToken(null);
        setIdentidadSesion(null);
        onSessionExpiredCallback?.();
      }

      throw new ApiError(response.status, errorData.codigo, errorData.mensaje, errorData);
    }

    const data = await (responseType === "blob" ? response.blob() : response.json()) as T;
    verificarSolicitudVigente();
    return data;
  } finally {
    notificarActividad(-1);
  }
}
