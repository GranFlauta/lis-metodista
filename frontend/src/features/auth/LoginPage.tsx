/**
 * Pantalla de Inicio de Sesión (Login).
 * PROMPT_FASE_1.md §9.
 *
 * Fase 2 (C11): el formulario de credenciales nunca se oculta por el hecho de
 * que exista una sesión en el contexto. Si hay sesión activa se ofrece cerrarla
 * y el formulario queda vacío al desmontarse por cambio de clave.
 */

import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "./AuthProvider";
import { ApiError } from "../../api/client";
import { MarcaLaboratorio, CargaLaboratorio } from "../../components/MarcaLaboratorio";
import { BotonTema } from "../../components/TemaProvider";
import { Icono } from "../../components/Icono";

const FormularioLogin: React.FC = () => {
  const { login, errorSesion, limpiarErrorSesion } = useAuth();
  const navigate = useNavigate();

  const [usuarioInput, setUsuarioInput] = useState<string>("");
  const [passwordInput, setPasswordInput] = useState<string>("");
  const [mostrarPassword, setMostrarPassword] = useState<boolean>(false);
  const [errorLocal, setErrorLocal] = useState<string | null>(null);
  const [enviando, setEnviando] = useState<boolean>(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorLocal(null);
    limpiarErrorSesion();

    if (!usuarioInput.trim() || !passwordInput) {
      setErrorLocal("Por favor, ingrese su usuario y contraseña.");
      return;
    }

    setEnviando(true);
    try {
      const resp = await login({
        usuario: usuarioInput.trim(),
        password: passwordInput,
      });

      if (resp.debe_cambiar_password) {
        navigate("/cambiar-password", { replace: true });
      } else {
        navigate("/", { replace: true });
      }
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setErrorLocal(err.message);
      } else {
        setErrorLocal("No fue posible comunicarse con el servidor.");
      }
    } finally {
      setEnviando(false);
    }
  };

  return (
    <>
      {errorSesion && (
        <div className="lis-alert lis-alert-warning" role="alert">
          <span>{errorSesion}</span>
        </div>
      )}

      {errorLocal && (
        <div className="lis-alert lis-alert-error" role="alert">
          <span>{errorLocal}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="lis-form" noValidate aria-busy={enviando}>
        <div className="lis-form-group">
          <label htmlFor="input-usuario"><Icono nombre="usuario" size={14} /> USUARIO</label>
          <input
            id="input-usuario"
            type="text"
            autoComplete="off"
            autoCapitalize="off"
            spellCheck={false}
            required
            disabled={enviando}
            value={usuarioInput}
            onChange={(e) => setUsuarioInput(e.target.value)}
            placeholder="Ingresa tu usuario"
          />
        </div>

        <div className="lis-form-group">
          <label htmlFor="input-password"><Icono nombre="candado" size={14} /> CONTRASEÑA</label>
          <div className="lis-password-field">
            <input
              id="input-password"
              type={mostrarPassword ? "text" : "password"}
              autoComplete="new-password"
              required
              disabled={enviando}
              value={passwordInput}
              onChange={(e) => setPasswordInput(e.target.value)}
              placeholder="••••••••••••"
            />
            <button
              type="button"
              onClick={() => setMostrarPassword((prev) => !prev)}
              title={mostrarPassword ? "Ocultar contraseña" : "Ver contraseña"}
              aria-label={mostrarPassword ? "Ocultar contraseña" : "Ver contraseña"}
              aria-pressed={mostrarPassword}
              disabled={enviando}
              className="lis-password-toggle"
            >
              <Icono nombre={mostrarPassword ? "ojo" : "ojoCerrado"} />
            </button>
          </div>
        </div>

        <button
          type="submit"
          className="lis-btn lis-btn-primary lis-btn-block"
          disabled={enviando}
        >
          {enviando ? "Verificando acceso…" : "INICIAR SESIÓN"}<Icono nombre="flecha" size={16} />
        </button>
      </form>

      {enviando && <CargaLaboratorio compacta mensaje="Verificando acceso…" />}
    </>
  );
};

export const LoginPage: React.FC = () => {
  const { usuario, logout, cargando } = useAuth();
  const [cerrandoSesion, setCerrandoSesion] = useState<boolean>(false);

  if (cargando) return <CargaLaboratorio pantalla mensaje="Preparando el acceso al laboratorio…" />;

  const handleCerrarSesionActiva = async () => {
    setCerrandoSesion(true);
    try {
      await logout();
    } finally {
      setCerrandoSesion(false);
    }
  };

  return (
    <div className="lis-login-container lis-login-screen">
      <header className="lis-login-topline lis-login-topline-icon"><BotonTema soloIcono /></header>
      <div className="lis-login-background" aria-hidden="true"><MarcaLaboratorio apariencia="tema" /></div>
      <div className="lis-login-card">
        <div className="lis-brand-header">
          <h1>BIENVENIDA</h1>
          <img className="lis-hospital-login-logo" src="/branding/logo-metodista.svg" alt="Hospital Metodista" />
        </div>

        {usuario && (
          <div className="lis-alert lis-alert-info" role="status">
            <span>
              Hay una sesión activa como {usuario.nombres} {usuario.apellido_paterno}.
            </span>
            <button
              type="button"
              className="lis-btn lis-btn-secondary lis-btn-sm"
              onClick={handleCerrarSesionActiva}
              disabled={cerrandoSesion}
            >
              {cerrandoSesion ? "Cerrando sesión…" : "Cerrar sesión"}
            </button>
          </div>
        )}

        {/* La clave cambia al pasar de sesión activa a sin sesión (y viceversa),
            de modo que el formulario se remonta vacío tras un logout. */}
        <FormularioLogin key={usuario ? `sesion-${usuario.id}` : "sin-sesion"} />

        <div className="lis-login-footer">
          <Icono nombre="candado" size={14} /><small>Acceso para personal autorizado del laboratorio</small>
        </div>
      </div>
    </div>
  );
};
