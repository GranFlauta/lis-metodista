/**
 * Consulta del catálogo y gestión de perfiles rápidos, con acceso propio.
 * PROMPT_FASE_2.md §8.1:
 * - Consulta GET /api/catalogo/estudios y GET /api/catalogo/perfiles.
 * - Muestra los estudios activos, sus grupos/parámetros y los 2 perfiles preconfigurados.
 */

import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CargaLaboratorio } from "../../components/MarcaLaboratorio";
import { EstudiosPerfil, nombrePerfilVisible, resumenEstudiosPerfil } from "../../components/EstudiosPerfil";
import { Icono } from "../../components/Icono";
import { BotonTema } from "../../components/TemaProvider";
import {
  EstudioCatalogo,
  obtenerEstudiosCatalogoApi,
  obtenerPerfilesCatalogoApi,
  PerfilCatalogo,
  PerfilRapido,
  listarPerfilesRapidosApi,
  crearPerfilRapidoApi,
  actualizarPerfilRapidoApi,
  eliminarPerfilRapidoApi,
} from "../../api/catalogo";
import { ApiError } from "../../api/client";

export const CatalogoPage: React.FC = () => {
  const navigate = useNavigate();
  const [pestana, setPestana] = useState<"estudios" | "perfiles">("estudios");
  const [estudios, setEstudios] = useState<EstudioCatalogo[]>([]);
  const [perfiles, setPerfiles] = useState<PerfilCatalogo[]>([]);
  const [perfilesRapidos, setPerfilesRapidos] = useState<PerfilRapido[]>([]);
  const [nombrePerfilRapido, setNombrePerfilRapido] = useState("");
  const [estudiosPerfilRapido, setEstudiosPerfilRapido] = useState<Record<string, string[]>>({});
  const [perfilRapidoEditando, setPerfilRapidoEditando] = useState<number | null>(null);
  const [perfilEditorAbierto, setPerfilEditorAbierto] = useState(false);
  const [cargando, setCargando] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);
  const [mensaje, setMensaje] = useState("");
  const [recarga, setRecarga] = useState(0);

  useEffect(() => {
    let activo = true;
    const cargar = async () => {
      setCargando(true);
      setError(null);
      try {
        const [estData, perfData, rapidos] = await Promise.all([
          obtenerEstudiosCatalogoApi(),
          obtenerPerfilesCatalogoApi(),
          listarPerfilesRapidosApi(),
        ]);
        if (!activo) return;
        setEstudios(estData);
        setPerfiles(perfData);
        setPerfilesRapidos(rapidos);
      } catch (err: unknown) {
        if (!activo) return;
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Error al cargar la información del catálogo clínico.");
        }
      } finally {
        if (activo) setCargando(false);
      }
    };

    cargar();
    return () => { activo = false; };
  }, [recarga]);

  const cargarEditorPerfil = (perfil?: PerfilRapido) => {
    setNombrePerfilRapido(perfil?.nombre || "");
    setPerfilRapidoEditando(perfil?.id ?? null);
    setEstudiosPerfilRapido(Object.fromEntries((perfil?.estudios || []).map((item) => [item.codigo, item.grupos || []])));
    setPerfilEditorAbierto(true);
    setError(null);
    setMensaje("");
  };

  const handleAtrasCatalogo = () => {
    if (perfilEditorAbierto) {
      setPerfilEditorAbierto(false);
      return;
    }
    navigate(-1);
  };

  const guardarPerfilRapido = async () => {
    if (guardando) return;
    setGuardando(true);
    setMensaje("");
    const payload = {
      nombre: nombrePerfilRapido,
      estudios: Object.entries(estudiosPerfilRapido).map(([codigo, grupos]) => ({ codigo, grupos: grupos.length ? grupos : null })),
    };
    try {
      const saved = perfilRapidoEditando
        ? await actualizarPerfilRapidoApi(perfilRapidoEditando, payload)
        : await crearPerfilRapidoApi(payload);
      setPerfilesRapidos((prev) => perfilRapidoEditando ? prev.map((item) => item.id === saved.id ? saved : item) : [...prev, saved]);
      setPerfilRapidoEditando(null);
      setNombrePerfilRapido("");
      setEstudiosPerfilRapido({});
      setPerfilEditorAbierto(false);
      setError(null);
      setMensaje(`“${nombrePerfilVisible(saved.nombre)}” guardado con ${saved.estudios.length} estudios.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo guardar el perfil rápido.");
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div className="lis-catalog-page">
      <header className="lis-catalog-page-header">
        <button type="button" className="lis-new-order-back" onClick={handleAtrasCatalogo}>
          <Icono nombre="flecha" size={16} />
          ATRÁS
        </button>
        <h1>{perfilEditorAbierto ? (perfilRapidoEditando ? "EDITAR PERFIL" : "CREAR PERFIL") : "CATÁLOGO CLÍNICO"}</h1>
        <div className="lis-catalog-page-theme"><BotonTema soloIcono /></div>
      </header>
      {!perfilEditorAbierto && <>
        <div className="lis-catalog-tabs" aria-label="Secciones del catálogo">
          <button
            type="button"
            onClick={() => setPestana("estudios")}
            className={`lis-btn ${pestana === "estudios" ? "lis-btn-primary" : "lis-btn-text"}`}
            aria-pressed={pestana === "estudios"}
          >
            Estudios activos ({estudios.length})
          </button>
          <button
            type="button"
            onClick={() => setPestana("perfiles")}
            className={`lis-btn ${pestana === "perfiles" ? "lis-btn-primary" : "lis-btn-text"}`}
            aria-pressed={pestana === "perfiles"}
          >
            Perfiles y accesos rápidos ({perfiles.length + perfilesRapidos.length})
          </button>
        </div>
      </>}

      <div className="lis-catalog-body">
        {cargando && (
          <div className="lis-table-loading">
            <CargaLaboratorio mensaje="Cargando catálogo clínico…" />
          </div>
        )}

        {error && <div className="lis-alert lis-alert-error" role="alert">{error} {!estudios.length && <button type="button" className="lis-btn lis-btn-secondary" onClick={() => setRecarga((valor) => valor + 1)}>Reintentar</button>}</div>}
        {mensaje && <div className="lis-alert lis-alert-success" role="status">{mensaje}</div>}

        {!cargando && !perfilEditorAbierto && pestana === "estudios" && (
          <div className="lis-catalog-accordion" aria-label="Estudios por sección">
            {[...new Set(estudios.map((estudio) => estudio.categoria))].map((categoria) => {
              const items = estudios.filter((estudio) => estudio.categoria === categoria);
              return <details
                key={categoria}
                className="lis-catalog-category"
                data-study-code={items[0]?.codigo}
              >
                <summary>{categoria} · {items.length} {items.length === 1 ? "estudio" : "estudios"}</summary>
                <div className="lis-catalog-accordion-content">
                  {items.map((estudio) => {
                    const totalCampos = estudio.seleccion_parcial
                      ? (estudio.grupos || []).reduce((total, grupo) => total + grupo.parametros.length, 0)
                      : (estudio.parametros || []).length;
                    const totalGrupos = estudio.seleccion_parcial ? estudio.grupos?.length || 0 : 0;
                    return <details
                      key={estudio.codigo}
                      className="lis-catalog-study-fields"
                      data-study-code={estudio.codigo}
                    >
                      <summary>
                        <span className="lis-catalog-study-code">{estudio.codigo}</span>
                        <span className="lis-catalog-study-name">{estudio.nombre}</span>
                        <span className="lis-catalog-content-count">
                          {totalGrupos > 0 && `${totalGrupos} ${totalGrupos === 1 ? "subestudio" : "subestudios"} · `}
                          {totalCampos} {totalCampos === 1 ? "campo" : "campos"}
                        </span>
                      </summary>
                      {estudio.seleccion_parcial && estudio.grupos?.length ? <div className="lis-catalog-groups">
                        {estudio.grupos.map((grupo) => <details key={grupo.codigo}>
                          <summary>{grupo.codigo.replace(/_/g, " ")} · {grupo.parametros.length} campos</summary>
                          <ul>{grupo.parametros.map((parametro) => <li key={parametro.codigo}>{parametro.nombre}</li>)}</ul>
                        </details>)}
                      </div> : <ul className="lis-catalog-field-list">
                        {(estudio.parametros || []).map((parametro) => <li key={parametro.codigo}>{parametro.nombre}</li>)}
                      </ul>}
                    </details>;
                  })}
                </div>
              </details>;
            })}
          </div>
        )}

        {!cargando && !perfilEditorAbierto && pestana === "perfiles" && (
          <div className="lis-catalog-profile-directory">
            <section className="lis-catalog-profile-section" aria-labelledby="lis-default-profiles-heading">
              <header className="lis-catalog-profile-section-header is-default-profile">
                <h3 id="lis-default-profiles-heading">PERFILES PREDEFINIDOS</h3>
              </header>
              <div className="lis-catalog-accordion" aria-label="Perfiles predefinidos">
                {perfiles.map((perfil) => {
                  const nombre = nombrePerfilVisible(perfil.nombre);
                  const resumen = resumenEstudiosPerfil(perfil.estudios, estudios);
                  const cantidad = perfil.estudios.length;
                  return <details key={perfil.codigo} className="lis-catalog-default-profile">
                    <summary>
                      <span className="lis-catalog-profile-heading">
                        <strong>{nombre} ({cantidad} {cantidad === 1 ? "estudio" : "estudios"})</strong>
                        <span className="lis-catalog-profile-ticker" title={resumen}>
                          <span>{resumen}</span>
                        </span>
                      </span>
                    </summary>
                    <div className="lis-catalog-accordion-content">
                      <EstudiosPerfil items={perfil.estudios} catalogo={estudios} />
                    </div>
                  </details>;
                })}
              </div>
            </section>

            <section className="lis-catalog-profile-section" aria-labelledby="lis-custom-profiles-heading">
              <header className="lis-catalog-profile-section-header is-custom-profile">
                <h3 id="lis-custom-profiles-heading">PERFILES PERSONALIZADOS</h3>
                <button type="button" className="lis-btn lis-btn-primary" onClick={() => cargarEditorPerfil()}>
                  Crear perfil
                </button>
              </header>
              {!perfilesRapidos.length ? <p className="lis-text-muted">Aún no hay perfiles personalizados.</p> : (
                <div className="lis-catalog-profile-list" aria-label="Perfiles rápidos personalizados">
                  {perfilesRapidos.map((perfil) => {
                    const nombre = nombrePerfilVisible(perfil.nombre);
                    const resumen = resumenEstudiosPerfil(perfil.estudios, estudios);
                    return <article className="lis-catalog-profile-row" key={perfil.id}>
                      <button
                        type="button"
                        className="lis-catalog-profile-open is-custom-profile"
                        onClick={() => cargarEditorPerfil(perfil)}
                        title={resumen}
                        aria-label={`Editar ${nombre}`}
                      >
                        <span className="lis-catalog-profile-marker" aria-hidden="true" />
                        <span className="lis-catalog-profile-row-content">
                          <strong>{nombre} ({perfil.estudios.length} {perfil.estudios.length === 1 ? "estudio" : "estudios"})</strong>
                          <span className="lis-catalog-profile-ticker" title={resumen}>
                            <span>{resumen}</span>
                          </span>
                        </span>
                      </button>
                      <div className="lis-catalog-profile-actions">
                        <button
                          type="button"
                          className="lis-btn lis-btn-text lis-btn-sm"
                          onClick={async () => {
                            if (!window.confirm(`¿Eliminar el perfil “${nombre}”?`)) return;
                            try {
                              await eliminarPerfilRapidoApi(perfil.id);
                              setPerfilesRapidos((prev) => prev.filter((item) => item.id !== perfil.id));
                              if (perfilRapidoEditando === perfil.id) {
                                setPerfilRapidoEditando(null);
                                setNombrePerfilRapido("");
                                setEstudiosPerfilRapido({});
                              }
                              setMensaje("Perfil rápido eliminado.");
                              setError(null);
                            } catch (err) {
                              setError(err instanceof ApiError ? err.message : "No se pudo eliminar el perfil rápido.");
                            }
                          }}
                          title={`Eliminar ${nombre}`}
                          aria-label={`Eliminar ${nombre}`}
                        >
                          <Icono nombre="eliminar" size={16} />
                        </button>
                        <button
                          type="button"
                          className="lis-btn lis-btn-text lis-btn-sm"
                          onClick={() => cargarEditorPerfil(perfil)}
                          title={`Editar ${nombre}`}
                          aria-label={`Editar ${nombre}`}
                        >
                          <Icono nombre="editar" size={16} />
                        </button>
                      </div>
                    </article>;
                  })}
                </div>
              )}
            </section>
          </div>
        )}

        {!cargando && pestana === "perfiles" && perfilEditorAbierto && (
          <div className="lis-catalog-profile-editor-page">
            <section className="lis-catalog-profile-form-block" aria-labelledby="lis-profile-form-heading">
              <header className="lis-catalog-profile-form-header">
                <h3 id="lis-profile-form-heading">PERFIL RÁPIDO</h3>
              </header>
              <div className="lis-catalog-profile-form-content">
                <label className="lis-form-field">Nombre del perfil
                  <input value={nombrePerfilRapido} maxLength={100} onChange={(e) => setNombrePerfilRapido(e.target.value)} />
                </label>
                <h4>Estudios incluidos</h4>
                <div className="lis-catalog-accordion lis-catalog-profile-editor" aria-label="Seleccionar estudios y campos del perfil">
                  {[...new Set(estudios.map((estudio) => estudio.categoria))].map((categoria) => {
                    const items = estudios.filter((estudio) => estudio.categoria === categoria);
                    return <details
                      key={categoria}
                      className="lis-catalog-category"
                      data-study-code={items[0]?.codigo}
                    >
                      <summary>{categoria} · {items.length} {items.length === 1 ? "estudio" : "estudios"}</summary>
                      <div className="lis-catalog-accordion-content">
                        {items.map((estudio) => {
                          const gruposActuales = estudiosPerfilRapido[estudio.codigo];
                          const totalCampos = estudio.seleccion_parcial
                            ? (estudio.grupos || []).reduce((total, grupo) => total + grupo.parametros.length, 0)
                            : (estudio.parametros || []).length;
                          const totalGrupos = estudio.seleccion_parcial ? estudio.grupos?.length || 0 : 0;
                          return <div className="lis-catalog-study-row" key={estudio.codigo}>
                            <label className="lis-catalog-study-choice">
                              <input type="checkbox" checked={gruposActuales !== undefined} onChange={(e) => setEstudiosPerfilRapido((prev) => {
                                const next = { ...prev };
                                if (e.target.checked) next[estudio.codigo] = [];
                                else delete next[estudio.codigo];
                                return next;
                              })} />
                              <span className="lis-catalog-study-color-name" data-study-code={estudio.codigo}>{estudio.nombre}</span>
                            </label>
                            <details className="lis-catalog-study-fields" data-study-code={estudio.codigo}>
                              <summary>
                                {totalGrupos > 0 && `${totalGrupos} ${totalGrupos === 1 ? "subestudio" : "subestudios"} · `}
                                {totalCampos} {totalCampos === 1 ? "campo" : "campos"}
                              </summary>
                              {estudio.seleccion_parcial ? <div className="lis-catalog-groups">
                                {estudio.grupos?.map((grupo) => <details key={grupo.codigo}>
                                  <summary>{grupo.codigo.replace(/_/g, " ")} · {grupo.parametros.length} campos</summary>
                                  <div className="lis-catalog-group-choice">
                                    <label><input type="checkbox" checked={gruposActuales?.includes(grupo.codigo) || false} disabled={gruposActuales === undefined} onChange={(e) => setEstudiosPerfilRapido((prev) => ({
                                      ...prev,
                                      [estudio.codigo]: e.target.checked
                                        ? [...(prev[estudio.codigo] || []), grupo.codigo]
                                        : (prev[estudio.codigo] || []).filter((item) => item !== grupo.codigo),
                                    }))} /> Incluir subestudio</label>
                                    <ul>{grupo.parametros.map((parametro) => <li key={parametro.codigo}>{parametro.nombre}</li>)}</ul>
                                  </div>
                                </details>)}
                              </div> : <ul className="lis-catalog-field-list">
                                {(estudio.parametros || []).map((parametro) => <li key={parametro.codigo}>{parametro.nombre}</li>)}
                              </ul>}
                            </details>
                          </div>;
                        })}
                      </div>
                    </details>;
                  })}
                </div>
                <div className="lis-catalog-profile-form-actions">
                  <button
                    type="button"
                    className="lis-btn lis-btn-primary"
                    disabled={guardando || !nombrePerfilRapido.trim() || !Object.keys(estudiosPerfilRapido).length || Object.entries(estudiosPerfilRapido).some(([codigo, grupos]) => estudios.find((item) => item.codigo === codigo)?.seleccion_parcial && !grupos.length)}
                    onClick={guardarPerfilRapido}
                  >
                    {guardando ? "Guardando…" : perfilRapidoEditando ? "Guardar cambios" : "Crear perfil"}
                  </button>
                </div>
              </div>
            </section>
          </div>
        )}
      </div>
    </div>
  );
};
