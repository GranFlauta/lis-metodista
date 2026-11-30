export const ROLES = ["ADMIN", "BIOQUIMICO", "JEFE_BIOQUIMICO", "VISITANTE"] as const;

export type RolUsuario = (typeof ROLES)[number];

export const esRolTrabajo = (rol?: RolUsuario | null) =>
  rol === "BIOQUIMICO" || rol === "JEFE_BIOQUIMICO";

export const esRolSupervisor = (rol?: RolUsuario | null) =>
  rol === "ADMIN" || rol === "JEFE_BIOQUIMICO";

export const etiquetaRol = (rol: RolUsuario) => ({
  ADMIN: "Administrador de soporte",
  BIOQUIMICO: "Bioquímico",
  JEFE_BIOQUIMICO: "Encargado/a",
  VISITANTE: "Visor clínico",
}[rol]);
