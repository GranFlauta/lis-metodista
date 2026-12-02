/**
 * Contexto y Proveedor de Autenticación para el sistema LIS.
 * Implementa estrictamente PROMPT_FASE_1.md §9 y PROMPT_FASE_3_5_CORRECCIONES.md T5:
 * - Token en memoria (sin storage).
 * - F5 restaura la sesión llamando a POST /api/auth/refresh.
 * - Latido según config_sesion (defecto 30 s).
 * - Detección de actividad real del usuario (pointerdown, keydown, wheel, touchstart, mousemove con throttle 5s).
 * - Envío inmediato de latido al volver la pestaña al primer plano (visibilitychange).
 * - Banner de aviso previo de inactividad (< 120 s) con botón "Seguir conectado".
 * - Ante 401 SESION_EXPIRADA o expiración de inactividad, vuelve al login con mensaje claro.
 */

import React, { createContext, useContext, useEffect, useRef, useState, useCallback } from "react";
import {
  getMeApi,
  heartbeatApi,
  loginApi,
  logoutApi,
  refreshApi,
  LoginPayload,
  TokenResponse,
  UsuarioAutenticado,
  ConfigSesionResumen,
} from "../../api/auth";
import {
  cancelarRefrescoEnCurso,
  setAccessToken,
  setIdentidadSesion,
  setOnMustChangePassword,
  setOnSessionExpired,
  ApiError,
} from "../../api/client";
import { avanzarGeneracionSesion } from "../../api/generacionSesion";
import { publicarEventoSesion, suscribirEventosSesion } from "./canalSesion";

interface AuthContextType {
  usuario: UsuarioAutenticado | null;
  cargando: boolean;
  errorSesion: string | null;
  configSesion: ConfigSesionResumen;
  segundosRestantesInactividad: number | null;
  login: (payload: LoginPayload) => Promise<TokenResponse>;
  logout: () => Promise<void>;
  marcarPasswordCambiado: () => void;
  limpiarErrorSesion: () => void;
  seguirConectado: () => Promise<void>;
}

const CONFIG_SESION_DEFECTO: ConfigSesionResumen = {
  intervalo_latido_seg: 30,
  inactividad_min: null,
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [usuario, setUsuario] = useState<UsuarioAutenticado | null>(null);
  const [cargando, setCargando] = useState<boolean>(true);
  const [errorSesion, setErrorSesion] = useState<string | null>(null);

  const [configSesion, setConfigSesion] = useState<ConfigSesionResumen>(CONFIG_SESION_DEFECTO);
  const [segundosRestantesInactividad, setSegundosRestantesInactividad] = useState<number | null>(null);

  const heartbeatIntervalRef = useRef<number | null>(null);
  const heartbeatInFlightRef = useRef<boolean>(false);
  const actividadPendienteRef = useRef<boolean>(false);
  const ultimoMouseMoveRef = useRef<number>(0);
  const ultimaVerificacionVisibilidadRef = useRef<number>(0);

  const detenerLatido = useCallback(() => {
    if (heartbeatIntervalRef.current !== null) {
      window.clearInterval(heartbeatIntervalRef.current);
      heartbeatIntervalRef.current = null;
    }
  }, []);

  const limpiarEstadoLocal = useCallback(() => {
    detenerLatido();
    setAccessToken(null);
    setIdentidadSesion(null);
    setUsuario(null);
    setSegundosRestantesInactividad(null);
    actividadPendienteRef.current = false;
  }, [detenerLatido]);

  // Cierre forzado local (expiración, cambio de identidad o evento de otra
  // pestaña). Nunca llama al logout del backend ni conserva la generación.
  const cerrarSesionLocal = useCallback((mensajeExpiracion?: string) => {
    avanzarGeneracionSesion();
    cancelarRefrescoEnCurso();
    limpiarEstadoLocal();
    if (mensajeExpiracion) {
      setErrorSesion(mensajeExpiracion);
    }
  }, [limpiarEstadoLocal]);

  // Serialize heartbeats so an activity signal is not lost behind an automatic ping.
  const ejecutarLatido = useCallback(async (forzarActividad: boolean = false) => {
    actividadPendienteRef.current = actividadPendienteRef.current || forzarActividad;
    if (heartbeatInFlightRef.current) return;

    heartbeatInFlightRef.current = true;
    try {
      do {
        const huboActividad = actividadPendienteRef.current;
        actividadPendienteRef.current = false;
        const resp = await heartbeatApi(huboActividad);
        setErrorSesion(null);
        setSegundosRestantesInactividad(resp.segundos_restantes_inactividad);
        if (resp.intervalo_latido_seg && resp.intervalo_latido_seg !== configSesion.intervalo_latido_seg) {
          setConfigSesion((prev) => ({
            ...prev,
            intervalo_latido_seg: resp.intervalo_latido_seg,
          }));
        }
      } while (actividadPendienteRef.current);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.codigo === "SESION_EXPIRADA") {
        cerrarSesionLocal("Tu sesión expiró por inactividad o cierre de la aplicación.");
      } else {
        setErrorSesion("No se pudo verificar la sesión. Comprueba la conexión e inténtalo de nuevo.");
      }
    } finally {
      heartbeatInFlightRef.current = false;
    }
  }, [configSesion.intervalo_latido_seg, cerrarSesionLocal]);

  // Iniciar ciclo de latidos periódicos
  const iniciarLatido = useCallback((intervaloSeg: number) => {
    detenerLatido();
    const ms = Math.max(10, intervaloSeg) * 1000;
    heartbeatIntervalRef.current = window.setInterval(() => {
      ejecutarLatido(false);
    }, ms);
  }, [detenerLatido, ejecutarLatido]);

  // Botón "Seguir conectado" del aviso de inactividad
  const seguirConectado = useCallback(async () => {
    await ejecutarLatido(true);
  }, [ejecutarLatido]);

  // 1. Reportar actividad humana al backend, con un mínimo entre señales.
  useEffect(() => {
    if (!usuario) return;

    const registrarActividad = () => {
      const ahoraMs = Date.now();
      if (ahoraMs - ultimoMouseMoveRef.current >= 1000) {
        ultimoMouseMoveRef.current = ahoraMs;
        void ejecutarLatido(true);
      }
    };

    const registrarMouseMove = () => {
      const ahoraMs = Date.now();
      if (ahoraMs - ultimoMouseMoveRef.current >= 1000) {
        ultimoMouseMoveRef.current = ahoraMs;
        void ejecutarLatido(true);
      }
    };

    window.addEventListener("pointerdown", registrarActividad, { passive: true });
    window.addEventListener("keydown", registrarActividad, { passive: true });
    window.addEventListener("wheel", registrarActividad, { passive: true });
    window.addEventListener("touchstart", registrarActividad, { passive: true });
    window.addEventListener("mousemove", registrarMouseMove, { passive: true });

    return () => {
      window.removeEventListener("pointerdown", registrarActividad);
      window.removeEventListener("keydown", registrarActividad);
      window.removeEventListener("wheel", registrarActividad);
      window.removeEventListener("touchstart", registrarActividad);
      window.removeEventListener("mousemove", registrarMouseMove);
    };
  }, [usuario, ejecutarLatido]);

  // 2. Al volver la pestaña a primer plano, verificar /me (máx. cada 5 s).
  //    El interceptor renueva ante 401 y fuerza el cierre ante un 409 de
  //    identidad, sin confiar en una respuesta de refresh aislada.
  useEffect(() => {
    if (!usuario) return;

    const manejarVisibilidad = () => {
      if (document.visibilityState !== "visible") return;
      const ahoraMs = Date.now();
      if (ahoraMs - ultimaVerificacionVisibilidadRef.current < 5000) return;
      ultimaVerificacionVisibilidadRef.current = ahoraMs;
      void getMeApi().catch(() => {
        // El interceptor HTTP ya cierra la sesión ante 401 definitivo o 409.
      });
    };

    document.addEventListener("visibilitychange", manejarVisibilidad);
    return () => {
      document.removeEventListener("visibilitychange", manejarVisibilidad);
    };
  }, [usuario]);

  // 3. Temporizador de latido reactivo al usuario y al intervalo configurado
  useEffect(() => {
    if (!usuario) {
      detenerLatido();
      return;
    }

    iniciarLatido(configSesion.intervalo_latido_seg);
    // Ejecutar un latido inicial al entrar
    ejecutarLatido(false);

    return () => {
      detenerLatido();
    };
  }, [usuario, configSesion.intervalo_latido_seg, iniciarLatido, ejecutarLatido, detenerLatido]);

  // 4. Cuenta regresiva basada en el tiempo restante informado por el backend.
  useEffect(() => {
    if (!usuario || segundosRestantesInactividad === null || segundosRestantesInactividad <= 0) return;
    const timer = window.setTimeout(() => {
      setSegundosRestantesInactividad((actual) =>
        actual === null ? null : Math.max(0, actual - 1)
      );
    }, 1000);
    return () => window.clearTimeout(timer);
  }, [usuario, segundosRestantesInactividad]);

  useEffect(() => {
    if (usuario && segundosRestantesInactividad === 0) {
      void ejecutarLatido(false);
    }
  }, [usuario, segundosRestantesInactividad, ejecutarLatido]);

  // 5. Inicialización de sesión: refresh + /me obligatorio. Si /me falla no se
  //    fabrica una sesión a partir de la respuesta de refresh (C10).
  useEffect(() => {
    let montado = true;

    async function inicializarSesion() {
      try {
        const tokenResp = await refreshApi();
        if (!montado) return;

        if (tokenResp.config_sesion) {
          setConfigSesion(tokenResp.config_sesion);
        }

        const perfil = await getMeApi();
        if (!montado) return;

        setIdentidadSesion(perfil.id);
        setUsuario(perfil);
      } catch {
        if (montado) {
          cerrarSesionLocal();
        }
      } finally {
        if (montado) {
          setCargando(false);
        }
      }
    }

    inicializarSesion();

    return () => {
      montado = false;
      detenerLatido();
    };
  }, [detenerLatido, cerrarSesionLocal]);

  // 6. Suscribir callbacks del interceptor del cliente HTTP
  useEffect(() => {
    setOnSessionExpired(() => {
      cerrarSesionLocal("Tu sesión expiró por inactividad o cierre de la aplicación.");
    });

    setOnMustChangePassword(() => {
      setUsuario((prev) => (prev ? { ...prev, debe_cambiar_password: true } : null));
    });
  }, [cerrarSesionLocal]);

  // 7. Canal de sesión entre pestañas. Sólo login/logout explícitos emiten.
  useEffect(() => {
    return suscribirEventosSesion((evento) => {
      cerrarSesionLocal(
        evento.tipo === "login"
          ? "La sesión se inició en otra pestaña. Vuelve a iniciar sesión."
          : "La sesión se cerró en otra pestaña.",
      );
    });
  }, [cerrarSesionLocal]);

  const login = async (payload: LoginPayload): Promise<TokenResponse> => {
    setErrorSesion(null);
    // Una nueva generación invalida cualquier refresh anterior en curso.
    avanzarGeneracionSesion();
    cancelarRefrescoEnCurso();
    const resp = await loginApi(payload);
    if (resp.config_sesion) {
      setConfigSesion(resp.config_sesion);
    }
    const usuarioAuth: UsuarioAutenticado = {
      ...resp.usuario,
      debe_cambiar_password: resp.debe_cambiar_password,
    };
    setUsuario(usuarioAuth);
    publicarEventoSesion("login");
    return resp;
  };

  const logout = async (): Promise<void> => {
    try {
      await logoutApi();
    } finally {
      avanzarGeneracionSesion();
      cancelarRefrescoEnCurso();
      limpiarEstadoLocal();
      publicarEventoSesion("logout");
    }
  };

  const marcarPasswordCambiado = () => {
    setUsuario((prev) => (prev ? { ...prev, debe_cambiar_password: false } : null));
  };

  const limpiarErrorSesion = () => {
    setErrorSesion(null);
  };

  // Cálculo de minutos restantes para el banner de aviso previo (< 120s)
  const mostrarAvisoInactividad =
    usuario !== null &&
    segundosRestantesInactividad !== null &&
    segundosRestantesInactividad < 120 &&
    segundosRestantesInactividad > 0;

  const minutosRestantesAviso =
    segundosRestantesInactividad !== null
      ? Math.max(1, Math.ceil(segundosRestantesInactividad / 60))
      : 1;

  return (
    <AuthContext.Provider
      value={{
        usuario,
        cargando,
        errorSesion,
        configSesion,
        segundosRestantesInactividad,
        login,
        logout,
        marcarPasswordCambiado,
        limpiarErrorSesion,
        seguirConectado,
      }}
    >
      {/* Banner de aviso previo de expiración por inactividad (T5 punto 7) */}
      {mostrarAvisoInactividad && (
        <aside
          role="alert"
          aria-live="assertive"
          className="lis-session-warning-banner"
          style={{
            position: "fixed",
            top: 0,
            left: 0,
            right: 0,
            zIndex: 9999,
            backgroundColor: "var(--warning-bg)",
            color: "var(--warning)",
            borderBottom: "1px solid #F59E0B",
            padding: "8px 16px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            fontSize: "14px",
            fontWeight: 500,
            boxShadow: "0 2px 4px rgba(0,0,0,0.08)",
          }}
        >
          <span>
            Tu sesión expirará por inactividad en {minutosRestantesAviso} min ({segundosRestantesInactividad} s).
          </span>
          <button
            type="button"
            onClick={seguirConectado}
            className="lis-btn lis-btn-sm"
            style={{
              backgroundColor: "var(--action-bg)",
              color: "#FFFFFF",
              border: "none",
              padding: "4px 12px",
              borderRadius: "4px",
              cursor: "pointer",
              fontWeight: 600,
            }}
          >
            Seguir conectado
          </button>
        </aside>
      )}

      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth debe ser utilizado dentro de un AuthProvider");
  }
  return context;
};
