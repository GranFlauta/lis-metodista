/**
 * Vista Principal de Pacientes (Buscar y gestionar).
 * Implementa PROMPT_FASE_3_6_UX.md §6.6 y docs/UX_GUIDE.md:
 * - Buscador principal grande con debounce de 300 ms.
 * - Filtros en una fila: sexo, creado desde/hasta, casilla "Solo con pendientes".
 * - Tabla densa: CI, nombre completo, edad, sexo, teléfono, etiqueta "Pendiente (n)" (clic -> lista filtrada).
 * - Acciones por fila: Nueva orden (abre /ordenes/nueva?pacienteId=...), Editar y Ficha.
 * - Cabecera única y acciones en celdas completas según docs/UX_GUIDE.md.
 * - ADMIN: solo lectura (sin botones de creación ni edición).
 * - Cero emojis, cero textos de desarrollo, sin almacenamiento en navegador.
 */

import React, { useCallback, useEffect, useState } from "react";
import { CargaLaboratorio } from "../../components/MarcaLaboratorio";
import { useNavigate } from "react-router-dom";
import { listarPacientesApi, PacienteDetalle } from "../../api/pacientes";
import { ApiError } from "../../api/client";
import { useAuth } from "../auth/AuthProvider";
import { PacienteFormModal } from "./PacienteFormModal";
import { Icono } from "../../components/Icono";

export const PacientesPage: React.FC = () => {
  const { usuario } = useAuth();
  const esAdmin = usuario?.rol === "ADMIN";
  const navigate = useNavigate();

  const [pacientes, setPacientes] = useState<PacienteDetalle[]>([]);
  const [total, setTotal] = useState<number>(0);
  const [limit, setLimit] = useState<number>(25);
  const [offset, setOffset] = useState<number>(0);

  // Filtros
  const [busqueda, setBusqueda] = useState<string>("");
  const [busquedaDebounced, setBusquedaDebounced] = useState<string>("");
  const [filtroSexo, setFiltroSexo] = useState<string>("TODOS");
  const [creadoDesde, setCreadoDesde] = useState<string>("");
  const [creadoHasta, setCreadoHasta] = useState<string>("");
  const [soloPendientes, setSoloPendientes] = useState<boolean>(false);

  const [cargando, setCargando] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Modales
  const [modalFormAbierto, setModalFormAbierto] = useState<boolean>(false);
  const [pacienteEditando, setPacienteEditando] = useState<PacienteDetalle | null>(null);

  // Debounce de 300 ms en el buscador (§6.6)
  useEffect(() => {
    const timer = setTimeout(() => {
      setBusquedaDebounced(busqueda);
      setOffset(0);
    }, 300);
    return () => clearTimeout(timer);
  }, [busqueda]);

  // Cargar lista de pacientes con filtros B1
  const cargarPacientes = useCallback(async () => {
    setCargando(true);
    setError(null);
    try {
      const data = await listarPacientesApi({
        q: busquedaDebounced || undefined,
        limit,
        offset,
        sexo: filtroSexo !== "TODOS" ? filtroSexo : undefined,
        creado_desde: creadoDesde || undefined,
        creado_hasta: creadoHasta || undefined,
        con_pendientes: soloPendientes ? true : undefined,
      });
      setPacientes(data.items);
      setTotal(data.total);
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Error al cargar la lista de pacientes.");
      }
    } finally {
      setCargando(false);
    }
  }, [busquedaDebounced, limit, offset, filtroSexo, creadoDesde, creadoHasta, soloPendientes]);

  useEffect(() => {
    cargarPacientes();
  }, [cargarPacientes]);

  const handleAbrirCrear = () => {
    setPacienteEditando(null);
    setModalFormAbierto(true);
  };

  const handleAbrirEditar = (paciente: PacienteDetalle) => {
    setPacienteEditando(paciente);
    setModalFormAbierto(true);
  };

  const handleGuardado = (pacienteGuardado: PacienteDetalle) => {
    setModalFormAbierto(false);
    cargarPacientes();
    if (!esAdmin && !pacienteEditando) {
      // Salto directo a la creación de orden analítica sin pantalla intermedia redundante
      navigate(`/ordenes/nueva?id_paciente=${pacienteGuardado.id}`);
    } else {
      navigate(`/pacientes/${pacienteGuardado.id}`);
    }
  };

  const handleNavegarExistente = (idPacienteExistente: number) => {
    setModalFormAbierto(false);
    if (!esAdmin) {
      navigate(`/ordenes/nueva?id_paciente=${idPacienteExistente}`);
    } else {
      navigate(`/pacientes/${idPacienteExistente}`);
    }
  };

  const calcularEdadTexto = (fn: string | null): string => {
    if (!fn) return "No registrada";
    const fecha = new Date(fn + "T00:00:00");
    const hoy = new Date();
    let anios = hoy.getFullYear() - fecha.getFullYear();
    const m = hoy.getMonth() - fecha.getMonth();
    if (m < 0 || (m === 0 && hoy.getDate() < fecha.getDate())) {
      anios--;
    }
    return `${Math.max(0, anios)} años`;
  };

  const limpiarFiltros = () => {
    setBusqueda("");
    setFiltroSexo("TODOS");
    setCreadoDesde("");
    setCreadoHasta("");
    setSoloPendientes(false);
    setOffset(0);
  };

  const hayFiltrosActivos =
    Boolean(busqueda) || filtroSexo !== "TODOS" || Boolean(creadoDesde) || Boolean(creadoHasta) || soloPendientes;

  return (
    <div className="lis-page-container lis-patients-page">
      <div className="lis-patients-toolbar">
        {!esAdmin && (
          <button
            type="button"
            className="lis-btn lis-patients-create"
            onClick={handleAbrirCrear}
            title="Registrar nuevo paciente"
          >
            <Icono nombre="mas" size={16} /> NUEVO PACIENTE
          </button>
        )}
      </div>

      {/* Alerta de error */}
      {error && <div className="lis-alert lis-alert-error">{error}</div>}

      {/* Barra de Filtros y Búsqueda en una fila (§6.6) */}
      <div
        className="lis-filter-bar"
        style={{
          display: "flex",
          gap: "8px",
          alignItems: "flex-end",
          flexWrap: "wrap",
          padding: "8px 12px",
        }}
      >
        <div className="lis-filter-group" style={{ flex: "1 1 240px", minWidth: "200px" }}>
          <label htmlFor="input-busqueda-pacientes">Buscador principal</label>
          <input
            id="input-busqueda-pacientes"
            type="search"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            placeholder="Buscar por CI, apellidos o nombres…"
            aria-label="Buscar pacientes por documento o nombre"
            className="lis-input"
            style={{ height: "32px", fontSize: "13.5px" }}
          />
        </div>

        <div className="lis-filter-group" style={{ width: "110px" }}>
          <label htmlFor="select-filtro-sexo">Sexo</label>
          <select
            id="select-filtro-sexo"
            value={filtroSexo}
            onChange={(e) => {
              setFiltroSexo(e.target.value);
              setOffset(0);
            }}
            className="lis-input"
            style={{ height: "32px", fontSize: "13px" }}
          >
            <option value="TODOS">Todos</option>
            <option value="M">Masculino</option>
            <option value="F">Femenino</option>
          </select>
        </div>

        <div className="lis-filter-group" style={{ width: "130px" }}>
          <label htmlFor="input-creado-desde">Creado desde</label>
          <input
            id="input-creado-desde"
            type="date"
            value={creadoDesde}
            onChange={(e) => {
              setCreadoDesde(e.target.value);
              setOffset(0);
            }}
            className="lis-input"
            style={{ height: "32px", fontSize: "12.5px" }}
          />
        </div>

        <div className="lis-filter-group" style={{ width: "130px" }}>
          <label htmlFor="input-creado-hasta">Creado hasta</label>
          <input
            id="input-creado-hasta"
            type="date"
            value={creadoHasta}
            onChange={(e) => {
              setCreadoHasta(e.target.value);
              setOffset(0);
            }}
            className="lis-input"
            style={{ height: "32px", fontSize: "12.5px" }}
          />
        </div>

        <div className="lis-patients-pending-filter">
          <label
            htmlFor="check-solo-pendientes"
          >
            <input
              id="check-solo-pendientes"
              type="checkbox"
              checked={soloPendientes}
              onChange={(e) => {
                setSoloPendientes(e.target.checked);
                setOffset(0);
              }}
            />
            SOLO CON PENDIENTES
          </label>
        </div>

        {hayFiltrosActivos && (
          <button
            type="button"
            className="lis-btn lis-btn-text"
            onClick={limpiarFiltros}
            style={{ height: "32px", fontSize: "12.5px" }}
          >
            Limpiar filtros
          </button>
        )}
      </div>

      {/* Tabla Densa de Pacientes */}
      <div className="lis-table-card">
        <div className="lis-table-responsive">
          <table className="lis-table lis-patients-table">
            <colgroup>
              <col className="lis-patients-ci-col" />
              <col className="lis-patients-name-col" />
              <col className="lis-patients-age-col" />
              <col className="lis-patients-sex-col" />
              <col className="lis-patients-phone-col" />
              <col className="lis-patients-pending-col" />
              {!esAdmin && <col className="lis-patients-order-col" />}
              {!esAdmin && <col className="lis-patients-edit-col" />}
              <col className="lis-patients-record-col" />
            </colgroup>
            <thead>
              <tr>
                <th className="lis-patients-ci-col" scope="col">CI</th>
                <th className="lis-patients-name-col" scope="col">Nombre completo</th>
                <th className="lis-patients-age-col" scope="col">Edad</th>
                <th className="lis-patients-sex-col" scope="col">Sexo</th>
                <th className="lis-patients-phone-col" scope="col">Teléfono</th>
                <th className="lis-patients-pending-col" scope="col">Pendientes</th>
                <th colSpan={esAdmin ? 1 : 3} scope={esAdmin ? "col" : "colgroup"}>ACCIONES</th>
              </tr>
            </thead>
            <tbody>
              {cargando ? (
                <tr>
                  <td colSpan={esAdmin ? 7 : 9} className="lis-table-loading">
                    <CargaLaboratorio mensaje="Consultando base de pacientes…" />
                  </td>
                </tr>
              ) : pacientes.length === 0 ? (
                <tr>
                  <td colSpan={esAdmin ? 7 : 9} className="lis-table-empty">
                    <p style={{ fontWeight: 600, fontSize: "1rem" }}>No se encontraron pacientes registrados.</p>
                    <p className="lis-text-muted" style={{ marginTop: "0.25rem" }}>
                      {hayFiltrosActivos
                        ? "Intente ajustando los filtros de búsqueda."
                        : "Use '+ Nuevo paciente' o inicie una 'Nueva orden' para registrar."}
                    </p>
                  </td>
                </tr>
              ) : (
                pacientes.map((p) => {
                  const cantPendientes = p.pendientes || 0;
                  return (
                    <tr key={p.id}>
                      <td>
                        {p.sin_ci ? (
                          <span className="lis-badge-sin-ci">Sin CI</span>
                        ) : (
                          <span style={{ letterSpacing: "0.02em" }}>
                            {p.ci}
                            {p.ci_complemento && (
                              <span style={{ color: "var(--primary)", marginLeft: "2px" }}>
                                -{p.ci_complemento}
                              </span>
                            )}
                          </span>
                        )}
                      </td>
                      <td>
                        {[p.apellido_paterno, p.apellido_materno, p.nombres].filter(Boolean).join(" ")}
                      </td>
                      <td>{calcularEdadTexto(p.fecha_nacimiento)}</td>
                      <td className="lis-patients-sex-cell" data-sex={p.sexo}>
                        {p.sexo}
                      </td>
                      <td>{p.telefono || "—"}</td>
                      <td>
                        {cantPendientes > 0 ? (
                          <button
                            type="button"
                            className="lis-flag-badge lis-flag-alto"
                            onClick={() => navigate(`/ordenes?id_paciente=${p.id}&estado=INCOMPLETO`)}
                            style={{ cursor: "pointer", border: "none", textDecoration: "none" }}
                            title={`Ver ${cantPendientes} orden(es) pendiente(s) de este paciente`}
                          >
                            Pendiente ({cantPendientes})
                          </button>
                        ) : (
                          <span style={{ color: "var(--text-muted)", fontSize: "12px" }}>0 pendientes</span>
                        )}
                      </td>
                      {!esAdmin && <td className="lis-patients-action-cell lis-patients-order-cell">
                        <button
                          type="button"
                          className="lis-patients-cell-button"
                          onClick={() => navigate(`/ordenes/nueva?pacienteId=${p.id}`)}
                          title="Crear nueva orden para este paciente"
                        >
                          <Icono nombre="mas" size={16} /> NUEVA ORDEN
                        </button>
                      </td>}
                      {!esAdmin && <td className="lis-patients-action-cell lis-patients-edit-cell">
                        <button
                          type="button"
                          className="lis-patients-cell-button"
                          onClick={() => handleAbrirEditar(p)}
                          title="Editar datos del paciente"
                        >
                          <Icono nombre="editar" size={16} /> EDITAR
                        </button>
                      </td>}
                      <td className="lis-patients-action-cell lis-patients-record-cell">
                        <button
                          type="button"
                          className="lis-patients-cell-button"
                          onClick={() => navigate(`/pacientes/${p.id}`)}
                          title="Ver ficha e historial de órdenes"
                        >
                          <Icono nombre="documento" size={16} /> FICHA ({p.total_ordenes ?? "—"})
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Barra de Paginación */}
        {!cargando && total > 0 && (
          <div className="lis-pagination-bar">
            <div className="lis-pagination-info">
              Mostrando <strong>{offset + 1}</strong> a{" "}
              <strong>{Math.min(offset + limit, total)}</strong> de <strong>{total}</strong> pacientes
            </div>

            <div className="lis-pagination-controls">
              <label htmlFor="select-limit-pacientes" style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                Por pág.:
              </label>
              <select
                id="select-limit-pacientes"
                className="lis-pagination-select"
                value={limit}
                onChange={(e) => {
                  setLimit(Number(e.target.value));
                  setOffset(0);
                }}
              >
                <option value={10}>10</option>
                <option value={25}>25</option>
                <option value={50}>50</option>
              </select>

              <button
                type="button"
                className="lis-btn lis-btn-outline lis-btn-sm"
                onClick={() => setOffset(Math.max(0, offset - limit))}
                disabled={offset === 0}
              >
                ← Anterior
              </button>

              <button
                type="button"
                className="lis-btn lis-btn-outline lis-btn-sm"
                onClick={() => setOffset(offset + limit)}
                disabled={offset + limit >= total}
              >
                Siguiente →
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Modal de Alta / Edición de Paciente */}
      <PacienteFormModal
        abierto={modalFormAbierto}
        pacienteEditando={pacienteEditando}
        onCerrar={() => setModalFormAbierto(false)}
        onGuardado={handleGuardado}
        onVerPacienteExistente={handleNavegarExistente}
      />

    </div>
  );
};

export default PacientesPage;
