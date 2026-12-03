/**
 * Funciones de API para autenticación y sesiones (Fase 2B).
 * El access token vive sólo en memoria; no hay cookie de refresh.
 */

import {
  apiClient,
  getAccessToken,
  getIdentidadSesion,
  setAccessToken,
  setIdentidadSesion,
  ApiError,
} from "./client";
import { validarIdentidadUsuario } from "./identidadUsuario";
import { generacionSesionVigente, obtenerGeneracionSesion } from "./generacionSesion";
import type { RolUsuario } from "../utils/roles";

export interface UsuarioResumen {
  id: number;
  usuario: string;
  nombres: string;
  apellido_paterno: string;
  apellido_materno: string | null;
  rol: RolUsuario;
  escritura_habilitada: boolean;
}

export interface UsuarioAutenticado extends UsuarioResumen {
  debe_cambiar_password: boolean;
}

export interface ConfigSesionResumen {
  intervalo_latido_seg: number;
  inactividad_min: number | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  debe_cambiar_password: boolean;
  rol?: string;
  usuario: UsuarioResumen;
  config_sesion?: ConfigSesionResumen;
}

export interface LoginPayload {
  usuario: string;
  password: string;
}

export interface CambiarPasswordPayload {
  password_actual: string;
  password_nueva: string;
}

export interface HeartbeatResponse {
  intervalo_latido_seg: number;
  segundos_restantes_inactividad: number | null;
}

export interface SesionConfig {
  modo_produccion: boolean;
  intervalo_latido_seg: number;
  inactividad_min: number | null;
  tope_absoluto_horas: number;
}

export async function loginApi(payload: LoginPayload): Promise<TokenResponse> {
  const generacionSolicitud = obtenerGeneracionSesion();
  const data = await apiClient<TokenResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!generacionSesionVigente(generacionSolicitud)) {
    throw new ApiError(
      409,
      "SESION_GENERACION_OBSOLETA",
      "La respuesta de login pertenece a una sesión anterior.",
    );
  }
  validarIdentidadUsuario(data.usuario);
  setAccessToken(data.access_token);
  setIdentidadSesion(data.usuario.id);
  return data;
}

/**
 * Renueva el access token de la sesión del Bearer vigente. No crea ni revoca
 * sesiones y no emite cookies. Descarta la respuesta si la generación o la
 * identidad cambiaron mientras la solicitud estaba en vuelo.
 */
export async function renovarApi(): Promise<TokenResponse> {
  const generacionSolicitud = obtenerGeneracionSesion();
  const identidadAnterior = getIdentidadSesion();
  const data = await apiClient<TokenResponse>("/api/auth/renovar", {
    method: "POST",
  });
  validarIdentidadUsuario(data.usuario);
  if (
    !generacionSesionVigente(generacionSolicitud) ||
    getIdentidadSesion() !== identidadAnterior
  ) {
    throw new ApiError(
      409,
      "SESION_GENERACION_OBSOLETA",
      "La respuesta de renovación pertenece a una sesión anterior.",
    );
  }
  if (identidadAnterior !== null && data.usuario.id !== identidadAnterior) {
    throw new ApiError(
      409,
      "SESION_IDENTIDAD_DISTINTA",
      "La identidad de la sesión cambió durante la renovación.",
    );
  }
  if (!data.access_token) {
    throw new ApiError(
      500,
      "CONTRATO_INVALIDO",
      "La respuesta de renovación no incluye un access token.",
    );
  }
  setAccessToken(data.access_token);
  setIdentidadSesion(data.usuario.id);
  return data;
}

export async function heartbeatApi(
  actividad: boolean = false,
  signal?: AbortSignal,
): Promise<HeartbeatResponse> {
  return apiClient<HeartbeatResponse>("/api/auth/heartbeat", {
    method: "POST",
    body: JSON.stringify({ actividad }),
    signal,
  });
}

export async function getSesionConfigApi(): Promise<SesionConfig> {
  return apiClient<SesionConfig>("/api/admin/configuracion/sesion", {
    method: "GET",
  });
}

/**
 * Logout en segundo plano. Envía el Bearer capturado antes de limpiar la
 * sesión local y se cancela a los 5 s. Nunca propaga errores.
 */
export async function logoutApi(token: string | null = getAccessToken()): Promise<void> {
  if (!token) return;

  const controller = new AbortController();
  const temporizador = setTimeout(() => controller.abort(), 5000);
  try {
    await apiClient<void>("/api/auth/logout", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    });
  } catch {
    // El cierre local ya ocurrió; el backend es best-effort.
  } finally {
    clearTimeout(temporizador);
  }
}

export async function cambiarPasswordApi(payload: CambiarPasswordPayload): Promise<void> {
  await apiClient<void>("/api/auth/cambiar-password", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
