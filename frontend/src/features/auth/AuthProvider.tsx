/**
 * Contexto y Proveedor de Autenticación (Fase 2B: sesión por pestaña).
 *
 * - El token vive sólo en memoria; no se restaura desde storage ni cookies.
 * - El arranque siempre muestra /login (no hay refresh ni /me inicial).
 * - Cualquier 401 autenticado cierra la sesión local y avisa al usuario.
 * - La renovación se programa al ~50% de `expires_in` y se descarta si la
 *   generación de sesión cambió.
 * - El latido usa el Bearer en memoria, es abortable y descarta respuestas de
 *   una generación anterior.
 * - El logout limpia el estado local de inmediato y envía /logout en segundo
 *   plano (con timeout de 5 s en `logoutApi`).
 */

import React, { createContext, useContext, useEffect, useRef, useState, useCallback } from "react";
import {
  heartbeatApi,
  loginApi,
  logoutApi,
  renovarApi,
  LoginPayload,
  TokenResponse,
  UsuarioAutenticado,
  ConfigSesionResumen,
} from "../../api/auth";
import {
  getAccessToken,
  setAccessToken,
  setIdentidadSesion,
  setOnMustChangePassword,
  setOnSessionExpired,
  ApiError,
} from "../../api/client";
import {
  avanzarGeneracionSesion,
  generacionSesionVigente,
  obtenerGeneracionSesion,
} from "../../api/generacionSesion";
import {
  calcularRetrasoRenovacionMs,
  calcularRetrasoReintentoRenovacionMs,
} from "../../api/renovacionSesion";

const MENSAJE_SESION_CERRADA = "Sesión cerrada o expirada.";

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
  // Sin restauración al arrancar: nunca se consulta /me ni se refresca.
  const cargando = false;
  const [errorSesion, setErrorSesion] = useState<string | null>(null);

  const [configSesion, setConfigSesion] = useState<ConfigSesionResumen>(CONFIG_SESION_DEFECTO);
  const [segundosRestantesInactividad, setSegundosRestantesInactividad] = useState<number | null>(null);

  const heartbeatIntervalRef = useRef<number | null>(null);
  const heartbeatInFlightRef = useRef<boolean>(false);
  const heartbeatAbortRef = useRef<AbortController | null>(null);
  const actividadPendienteRef = useRef<boolean>(false);
  const ultimoMouseMoveRef = useRef<number>(0);
  const renovacionTimerRef = useRef<number | null>(null);
  const renovarSesionRef = useRef<(generacion: number) => Promise<void>>(async () => {});

  const detenerRenovacion = useCallback(() => {
    if (renovacionTimerRef.current !== null) {
      window.clearTimeout(renovacionTimerRef.current);
      renovacionTimerRef.current = null;
    }
  }, []);

  const detenerLatido = useCallback(() => {
    if (heartbeatIntervalRef.current !== null) {
      window.clearInterval(heartbeatIntervalRef.current);
      heartbeatIntervalRef.current = null;
    }
    if (heartbeatAbortRef.current) {
      heartbeatAbortRef.current.abort();
      heartbeatAbortRef.current = null;
    }
    heartbeatInFlightRef.current = false;
  }, []);

  const limpiarEstadoLocal = useCallback(() => {
    detenerRenovacion();
    detenerLatido();
    setAccessToken(null);
    setIdentidadSesion(null);
    setUsuario(null);
    setSegundosRestantesInactividad(null);
    actividadPendienteRef.current = false;
  }, [detenerRenovacion, detenerLatido]);

  // Cierre forzado local: incrementa la generación para invalidar respuestas
  // en vuelo y nunca llama al logout del backend.
  const cerrarSesionLocal = useCallback((mensajeExpiracion?: string) => {
    avanzarGeneracionSesion();
    limpiarEstadoLocal();
    if (mensajeExpiracion) {
      setErrorSesion(mensajeExpiracion);
    }
  }, [limpiarEstadoLocal]);

  const programarRenovacion = useCallback((expiresInSeg: number, generacion: number) => {
    detenerRenovacion();
    const ms = calcularRetrasoRenovacionMs(expiresInSeg);
    if (ms === null) return;

    renovacionTimerRef.current = window.setTimeout(() => {
      renovacionTimerRef.current = null;
      if (!generacionSesionVigente(generacion)) return;
      void renovarSesionRef.current(generacion);
    }, ms);
  }, [detenerRenovacion]);

  const programarReintentoRenovacion = useCallback((generacion: number) => {
    detenerRenovacion();
    renovacionTimerRef.current = window.setTimeout(() => {
      renovacionTimerRef.current = null;
      if (!generacionSesionVigente(generacion)) return;
      void renovarSesionRef.current(generacion);
    }, calcularRetrasoReintentoRenovacionMs());
  }, [detenerRenovacion]);

  const renovarSesion = useCallback(async (generacionEsperada: number) => {
    try {
      const resp = await renovarApi();
      if (!generacionSesionVigente(generacionEsperada)) return;
      if (resp.config_sesion) {
        setConfigSesion(resp.config_sesion);
      }
      programarRenovacion(resp.expires_in, generacionEsperada);
    } catch (err: unknown) {
      if (
        err instanceof ApiError &&
        (err.codigo === "SESION_GENERACION_OBSOLETA" ||
          err.codigo === "SESION_IDENTIDAD_DISTINTA")
      ) {
        return;
      }
      if (!generacionSesionVigente(generacionEsperada)) return;
      // En un 401 el cliente HTTP ya cerró la sesión y avisó al usuario; no
      // hay reintento de renovación.
      if (err instanceof ApiError && err.status === 401) return;
      setErrorSesion("No se pudo renovar la sesión. Comprueba la conexión e inténtalo de nuevo.");
      if (err instanceof TypeError) {
        programarReintentoRenovacion(generacionEsperada);
      }
    }
  }, [programarRenovacion, programarReintentoRenovacion]);

  renovarSesionRef.current = renovarSesion;

  // Latido serializado: una señal de actividad no se pierde detrás del ping
  // automático, y cada respuesta se descarta si cambió la generación.
  const ejecutarLatido = useCallback(async (forzarActividad: boolean = false) => {
    actividadPendienteRef.current = actividadPendienteRef.current || forzarActividad;
    if (heartbeatInFlightRef.current) return;

    const generacion = obtenerGeneracionSesion();
    const controller = new AbortController();
    heartbeatAbortRef.current = controller;
    heartbeatInFlightRef.current = true;

    try {
      do {
        const huboActividad = actividadPendienteRef.current;
        actividadPendienteRef.current = false;
        const resp = await heartbeatApi(huboActividad, controller.signal);
        if (!generacionSesionVigente(generacion)) return;
        setErrorSesion(null);
        setSegundosRestantesInactividad(resp.segundos_restantes_inactividad);
        if (resp.intervalo_latido_seg) {
          setConfigSesion((prev) =>
            prev.intervalo_latido_seg === resp.intervalo_latido_seg
              ? prev
              : { ...prev, intervalo_latido_seg: resp.intervalo_latido_seg },
          );
        }
      } while (actividadPendienteRef.current && generacionSesionVigente(generacion));
    } catch (err: unknown) {
      if (controller.signal.aborted) return;
      if (!generacionSesionVigente(generacion)) return;
      if (err instanceof ApiError && err.codigo === "SESION_EXPIRADA") {
        cerrarSesionLocal(MENSAJE_SESION_CERRADA);
      } else if (!(err instanceof ApiError && err.status === 401)) {
        setErrorSesion("No se pudo verificar la sesión. Comprueba la conexión e inténtalo de nuevo.");
      }
    } finally {
      if (heartbeatAbortRef.current === controller) {
        heartbeatAbortRef.current = null;
        heartbeatInFlightRef.current = false;
      }
    }
  }, [cerrarSesionLocal]);

  const iniciarLatido = useCallback((intervaloSeg: number, generacion: number) => {
    detenerLatido();
    const ms = Math.max(10, intervaloSeg) * 1000;
    heartbeatIntervalRef.current = window.setInterval(() => {
      if (!generacionSesionVigente(generacion)) return;
      void ejecutarLatido(false);
    }, ms);
  }, [detenerLatido, ejecutarLatido]);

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

    window.addEventListener("pointerdown", registrarActividad, { passive: true });
    window.addEventListener("keydown", registrarActividad, { passive: true });
    window.addEventListener("wheel", registrarActividad, { passive: true });
    window.addEventListener("touchstart", registrarActividad, { passive: true });
    window.addEventListener("mousemove", registrarActividad, { passive: true });

    return () => {
      window.removeEventListener("pointerdown", registrarActividad);
      window.removeEventListener("keydown", registrarActividad);
      window.removeEventListener("wheel", registrarActividad);
      window.removeEventListener("touchstart", registrarActividad);
      window.removeEventListener("mousemove", registrarActividad);
    };
  }, [usuario, ejecutarLatido]);

  // 2. Temporizador de latido reactivo al usuario y al intervalo configurado.
  useEffect(() => {
    if (!usuario) {
      detenerLatido();
      return;
    }

    const generacion = obtenerGeneracionSesion();
    iniciarLatido(configSesion.intervalo_latido_seg, generacion);
    void ejecutarLatido(false);

    return () => {
      detenerLatido();
    };
  }, [usuario, configSesion.intervalo_latido_seg, iniciarLatido, ejecutarLatido, detenerLatido]);

  // 3. Cuenta regresiva basada en el tiempo restante informado por el backend.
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

  // 4. Callbacks del cliente HTTP: 401 cierra local; 403 marca cambio de clave.
  useEffect(() => {
    setOnSessionExpired(() => {
      cerrarSesionLocal(MENSAJE_SESION_CERRADA);
    });

    setOnMustChangePassword(() => {
      setUsuario((prev) => (prev ? { ...prev, debe_cambiar_password: true } : null));
    });
  }, [cerrarSesionLocal]);

  // 5. Limpieza al desmontar el proveedor.
  useEffect(() => {
    return () => {
      detenerRenovacion();
      detenerLatido();
    };
  }, [detenerRenovacion, detenerLatido]);

  const login = async (payload: LoginPayload): Promise<TokenResponse> => {
    setErrorSesion(null);
    const generacionLogin = avanzarGeneracionSesion();
    detenerRenovacion();
    detenerLatido();

    const resp = await loginApi(payload);
    if (!generacionSesionVigente(generacionLogin)) {
      throw new ApiError(
        409,
        "SESION_GENERACION_OBSOLETA",
        "La respuesta de login pertenece a una sesión anterior.",
      );
    }
    if (resp.config_sesion) {
      setConfigSesion(resp.config_sesion);
    }
    const usuarioAuth: UsuarioAutenticado = {
      ...resp.usuario,
      debe_cambiar_password: resp.debe_cambiar_password,
    };
    setUsuario(usuarioAuth);
    programarRenovacion(resp.expires_in, generacionLogin);
    return resp;
  };

  const logout = useCallback(async (): Promise<void> => {
    const token = getAccessToken();
    // Limpieza y navegación inmediatas: no se espera al backend.
    avanzarGeneracionSesion();
    limpiarEstadoLocal();
    setErrorSesion(null);
    void logoutApi(token);
  }, [limpiarEstadoLocal]);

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
