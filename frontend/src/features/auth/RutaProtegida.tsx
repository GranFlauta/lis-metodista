/**
 * Componente de protección de rutas según rol y estado de contraseña.
 * PROMPT_FASE_1.md §9.
 */

import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "./AuthProvider";
import { CargaLaboratorio } from "../../components/MarcaLaboratorio";
import { esRolTrabajo, type RolUsuario } from "../../utils/roles";

interface RutaProtegidaProps {
  children: React.ReactNode;
  rolRequerido?: RolUsuario;
  rolesPermitidos?: RolUsuario[];
}

export const RutaProtegida: React.FC<RutaProtegidaProps> = ({ children, rolRequerido, rolesPermitidos }) => {
  const { usuario, cargando } = useAuth();
  const location = useLocation();

  if (cargando) {
    return <CargaLaboratorio pantalla mensaje="Cargando sesión clínica…" />;
  }

  // 1. Sin autenticación -> ir a login
  if (!usuario) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // 2. Si debe cambiar contraseña y no está ya en la pantalla de cambio -> forzar cambio
  if (usuario.debe_cambiar_password && location.pathname !== "/cambiar-password") {
    return <Navigate to="/cambiar-password" replace />;
  }

  // 3. Control de rol (ej. ADMIN para /admin/usuarios)
  const cumpleRol = !rolRequerido || usuario.rol === rolRequerido ||
    (rolRequerido === "BIOQUIMICO" && esRolTrabajo(usuario.rol));
  if (!cumpleRol || (rolesPermitidos && !rolesPermitidos.includes(usuario.rol))) {
    return <Navigate to={usuario.rol === "VISITANTE" ? "/consulta-informes" : "/"} replace />;
  }

  return <>{children}</>;
};
