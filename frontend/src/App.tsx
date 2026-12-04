/**
 * Aplicación principal LIS Laboratorio Clínico.
 * PROMPT_FASE_1.md §9:
 * Rutas: /login, /cambiar-password, / (inicio), /admin/usuarios (solo ADMIN).
 */

import React from "react";
import {
  Navigate,
  Outlet,
  Route,
  RouterProvider,
  createBrowserRouter,
  createRoutesFromElements,
} from "react-router-dom";
import { AuthProvider } from "./features/auth/AuthProvider";
import { RutaProtegida } from "./features/auth/RutaProtegida";
import { LoginPage } from "./features/auth/LoginPage";
import { CambiarPasswordPage } from "./features/auth/CambiarPasswordPage";
import { HomePage } from "./features/home/HomePage";
import { UsuariosPage } from "./features/admin/UsuariosPage";
import { ConfiguracionSesionPage } from "./features/admin/ConfiguracionSesionPage";
import { PacientesPage } from "./features/pacientes/PacientesPage";
import { CatalogoPage } from "./features/catalogo/CatalogoPage";
import { EstadisticasPage } from "./features/estadisticas/EstadisticasPage";
import { PacienteDetallePage } from "./features/pacientes/PacienteDetallePage";
import { OrdenesPage } from "./features/ordenes/OrdenesPage";
import { NuevaOrdenPage } from "./features/ordenes/NuevaOrdenPage";
import { OrdenDetallePage } from "./features/ordenes/OrdenDetallePage";
import { CapturaResultadosPage } from "./features/ordenes/CapturaResultadosPage";
import { InformesPage } from "./features/informes/InformesPage";
import { InformeDetallePage } from "./features/informes/InformeDetallePage";
import { PapeleraPage } from "./features/informes/PapeleraPage";
import { Layout } from "./components/Layout";
import { ConsultaInformesPage } from "./features/consulta/ConsultaInformesPage";
import { TrazabilidadPage } from "./features/trazabilidad/TrazabilidadPage";
import { useAuth } from "./features/auth/AuthProvider";
import type { RolUsuario } from "./utils/roles";
import "./index.css";

const ROLES_CLINICOS: RolUsuario[] = ["ADMIN", "BIOQUIMICO", "JEFE_BIOQUIMICO"];
const ROLES_SUPERVISION: RolUsuario[] = ["ADMIN", "JEFE_BIOQUIMICO"];

function InicioSegunRol() {
  const { usuario } = useAuth();
  return usuario?.rol === "VISITANTE" ? <Navigate to="/consulta-informes" replace /> : <HomePage />;
}

const soloClinico = (elemento: React.ReactNode) =>
  <RutaProtegida rolesPermitidos={ROLES_CLINICOS}>{elemento}</RutaProtegida>;

const router = createBrowserRouter(
  createRoutesFromElements(
    <Route element={<Outlet />}>
          {/* Ruta pública de login */}
          <Route path="/login" element={<LoginPage />} />

          {/* Cambio de contraseña (protegida para usuarios autenticados) */}
          <Route
            path="/cambiar-password"
            element={
              <RutaProtegida>
                <CambiarPasswordPage />
              </RutaProtegida>
            }
          />

          {/* Rutas con Layout clínico */}
          <Route
            path="/"
            element={
              <RutaProtegida>
                <Layout />
              </RutaProtegida>
            }
          >
            <Route index element={<InicioSegunRol />} />
            <Route path="consulta-informes" element={<ConsultaInformesPage />} />
            <Route path="pacientes" element={soloClinico(<PacientesPage />)} />
            <Route path="catalogo" element={soloClinico(<CatalogoPage />)} />
            <Route path="estadisticas" element={soloClinico(<EstadisticasPage />)} />
            <Route path="pacientes/:id" element={soloClinico(<PacienteDetallePage />)} />
            <Route path="ordenes" element={soloClinico(<OrdenesPage />)} />
            <Route
              path="ordenes/nueva"
              element={
                <RutaProtegida rolRequerido="BIOQUIMICO">
                  <NuevaOrdenPage />
                </RutaProtegida>
              }
            />
            <Route path="ordenes/:id" element={soloClinico(<OrdenDetallePage />)} />
            <Route path="ordenes/:id/captura" element={soloClinico(<CapturaResultadosPage />)} />
            <Route path="informes" element={soloClinico(<InformesPage />)} />
            <Route path="informes/:folio" element={soloClinico(<InformeDetallePage />)} />
            <Route path="papelera" element={soloClinico(<PapeleraPage />)} />
            <Route path="trazabilidad" element={<RutaProtegida rolesPermitidos={ROLES_SUPERVISION}><TrazabilidadPage /></RutaProtegida>} />
            <Route
              path="admin/usuarios"
              element={
                <RutaProtegida rolesPermitidos={ROLES_SUPERVISION}>
                  <UsuariosPage />
                </RutaProtegida>
              }
            />
            <Route
              path="admin/configuracion"
              element={
                <RutaProtegida rolRequerido="ADMIN">
                  <ConfiguracionSesionPage />
                </RutaProtegida>
              }
            />
          </Route>

          {/* Redirección por defecto */}
          <Route path="*" element={<Navigate to="/" replace />} />
    </Route>,
  ),
);

export default function App() {
  return (
    <AuthProvider>
      <RouterProvider router={router} />
    </AuthProvider>
  );
}
