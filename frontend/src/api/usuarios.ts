/**
 * Funciones de API para administración de usuarios (solo ADMIN).
 * PROMPT_FASE_1.md §6.3.
 */

import { apiClient } from "./client";
import { validarIdentidadUsuario, validarListaIdentidades } from "./identidadUsuario";
import type { RolUsuario } from "../utils/roles";

export interface UsuarioDetalle {
  id: number;
  usuario: string;
  ci: string;
  nombres: string;
  apellido_paterno: string;
  apellido_materno: string | null;
  nombre_completo: string;
  correo: string | null;
  matricula_profesional: string | null;
  rol: RolUsuario;
  debe_cambiar_password: boolean;
  activo: boolean;
  escritura_habilitada: boolean;
  ultimo_login: string | null;
  creado_en: string;
}

export interface UsuarioCreatePayload {
  usuario: string;
  ci: string;
  nombres: string;
  apellido_paterno: string;
  apellido_materno?: string | null;
  correo?: string | null;
  matricula_profesional?: string | null;
  rol: RolUsuario;
}

export interface UsuarioUpdatePayload {
  nombres?: string;
  apellido_paterno?: string;
  apellido_materno?: string | null;
  correo?: string | null;
  matricula_profesional?: string | null;
  rol?: RolUsuario;
  ci?: string;
}

export interface UsuarioCreadoResponse extends UsuarioDetalle {
  password_temporal: string;
}

export interface ResetPasswordResponse {
  password_temporal: string;
}

export interface ListarUsuariosParams {
  activo?: boolean;
  rol?: string;
  q?: string;
}

export async function listarUsuariosApi(params: ListarUsuariosParams = {}): Promise<UsuarioDetalle[]> {
  const query = new URLSearchParams();
  if (params.activo !== undefined) {
    query.set("activo", String(params.activo));
  }
  if (params.rol) {
    query.set("rol", params.rol);
  }
  if (params.q) {
    query.set("q", params.q);
  }

  const endpoint = `/api/usuarios${query.toString() ? `?${query.toString()}` : ""}`;
  const usuarios = await apiClient<UsuarioDetalle[]>(endpoint, { method: "GET" });
  return validarListaIdentidades(usuarios);
}

export async function crearUsuarioApi(payload: UsuarioCreatePayload): Promise<UsuarioCreadoResponse> {
  const usuario = await apiClient<UsuarioCreadoResponse>("/api/usuarios", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return validarIdentidadUsuario(usuario);
}

export async function obtenerUsuarioApi(id: number): Promise<UsuarioDetalle> {
  const usuario = await apiClient<UsuarioDetalle>(`/api/usuarios/${id}`, {
    method: "GET",
  });
  return validarIdentidadUsuario(usuario);
}

export async function editarUsuarioApi(id: number, payload: UsuarioUpdatePayload): Promise<UsuarioDetalle> {
  const usuario = await apiClient<UsuarioDetalle>(`/api/usuarios/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
  return validarIdentidadUsuario(usuario);
}

export async function desactivarUsuarioApi(id: number): Promise<void> {
  await apiClient<void>(`/api/usuarios/${id}/desactivar`, {
    method: "POST",
  });
}

export async function reactivarUsuarioApi(id: number): Promise<void> {
  await apiClient<void>(`/api/usuarios/${id}/reactivar`, {
    method: "POST",
  });
}

export async function resetPasswordUsuarioApi(id: number): Promise<ResetPasswordResponse> {
  return apiClient<ResetPasswordResponse>(`/api/usuarios/${id}/reset-password`, {
    method: "POST",
  });
}

export async function cambiarAccesoEscrituraApi(
  id: number,
  habilitada: boolean,
  motivo: string,
): Promise<UsuarioDetalle> {
  const usuario = await apiClient<UsuarioDetalle>(`/api/usuarios/${id}/acceso-escritura`, {
    method: "PUT",
    body: JSON.stringify({ habilitada, motivo }),
  });
  return validarIdentidadUsuario(usuario);
}
