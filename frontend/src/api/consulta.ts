import { apiClient } from "./client";
import type { RolUsuario } from "../utils/roles";

export interface ConsultaInforme {
  folio: string;
  paciente_nombre: string;
  paciente_ci: string | null;
  publicado_en: string;
  estudios: string[];
}

export interface ConsultaInformeLista {
  items: ConsultaInforme[];
  total: number;
  limit: number;
  offset: number;
}

export interface PaginaInforme {
  numero: number;
  ancho: number;
  alto: number;
  imagen: string;
}

export interface PaginasInforme {
  formato: string;
  paginas: PaginaInforme[];
}

export interface FiltrosConsulta {
  q?: string;
  estudio?: string;
  desde?: string;
  hasta?: string;
  limit?: number;
  offset?: number;
}

export interface Traza {
  id: string;
  origen: string;
  accion: string;
  creado_en: string;
  id_usuario: number | null;
  usuario_nombre: string;
  folio: string | null;
}

export interface TrazaLista {
  items: Traza[];
  total: number;
  limit: number;
  offset: number;
}

export interface ProfesionalTraza {
  id: number;
  nombre: string;
  rol: RolUsuario;
  activo: boolean;
}

function queryString(params: object): string {
  const query = new URLSearchParams();
  Object.entries(params as Record<string, string | number | undefined>).forEach(([key, value]) => {
    if (value !== undefined && value !== "") query.set(key, String(value));
  });
  return query.toString() ? `?${query.toString()}` : "";
}

export function listarConsultaInformesApi(filtros: FiltrosConsulta): Promise<ConsultaInformeLista> {
  return apiClient(`/api/consulta-informes${queryString(filtros)}`, { method: "GET" });
}

export function obtenerPaginasConsultaApi(folio: string): Promise<PaginasInforme> {
  return apiClient(`/api/consulta-informes/${encodeURIComponent(folio)}/paginas`, { method: "GET" });
}

export function listarProfesionalesTrazaApi(): Promise<ProfesionalTraza[]> {
  return apiClient("/api/trazabilidad/profesionales", { method: "GET" });
}

export function listarTrazabilidadApi(params: {
  id_usuario?: number;
  desde?: string;
  hasta?: string;
  limit?: number;
  offset?: number;
}): Promise<TrazaLista> {
  return apiClient(`/api/trazabilidad${queryString(params)}`, { method: "GET" });
}
