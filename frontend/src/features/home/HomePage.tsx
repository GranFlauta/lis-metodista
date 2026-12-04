/**
 * Pantalla de Inicio (Acciones rápidas y panel horizontal de Recientes).
 * PROMPT_FASE_3_6_UX.md §6.2, docs/UX_GUIDE.md §2.
 */

import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listarOrdenesApi, obtenerResumenOrdenesApi, OrdenListItem } from "../../api/ordenes";
import { useAuth } from "../auth/AuthProvider";
import { MarcaLaboratorio, CargaLaboratorio } from "../../components/MarcaLaboratorio";
import { esRolSupervisor } from "../../utils/roles";

// Iconos SVG en línea sobrios
const IconPlus = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <line x1="12" y1="5" x2="12" y2="19" />
    <line x1="5" y1="12" x2="19" y2="12" />
  </svg>
);

const IconSearch = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="8" />
    <line x1="21" y1="21" x2="16.65" y2="16.65" />
  </svg>
);

const IconClock = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <circle cx="12" cy="12" r="10" />
    <polyline points="12 6 12 12 16 14" />
  </svg>
);

const IconUsers = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
    <circle cx="9" cy="7" r="4" />
    <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
    <path d="M16 3.13a4 4 0 0 1 0 7.75" />
  </svg>
);

const IconList = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <line x1="8" y1="6" x2="21" y2="6" />
    <line x1="8" y1="12" x2="21" y2="12" />
    <line x1="8" y1="18" x2="21" y2="18" />
    <line x1="3" y1="6" x2="3.01" y2="6" />
    <line x1="3" y1="12" x2="3.01" y2="12" />
    <line x1="3" y1="18" x2="3.01" y2="18" />
  </svg>
);

const IconClipboard = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
    <rect x="8" y="2" width="8" height="4" rx="1" ry="1" />
  </svg>
);

const IconTrash2 = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <polyline points="3 6 5 6 21 6" />
    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
    <line x1="10" y1="11" x2="10" y2="17" />
    <line x1="14" y1="11" x2="14" y2="17" />
  </svg>
);

function formatearHora(isoString: string | null | undefined): string {
  if (!isoString) return "—";
  try {
    const fecha = new Date(isoString);
    if (isNaN(fecha.getTime())) return "—";
    const horas = String(fecha.getHours()).padStart(2, "0");
    const minutos = String(fecha.getMinutes()).padStart(2, "0");
    return `${horas}:${minutos}`;
  } catch {
    return "—";
  }
}

function combinarOrdenesRecientes(grupos: OrdenListItem[][]): OrdenListItem[] {
  const ordenesPorId = new Map<number, OrdenListItem>();
  grupos.flat().forEach((orden) => ordenesPorId.set(orden.id, orden));

  return Array.from(ordenesPorId.values())
    .sort((a, b) => {
      const fechaB = Date.parse(b.creado_en) || 0;
      const fechaA = Date.parse(a.creado_en) || 0;
      return fechaB - fechaA || b.id - a.id;
    })
    .slice(0, 15);
}

export const HomePage: React.FC = () => {
  const { usuario } = useAuth();
  const esAdmin = usuario?.rol === "ADMIN";
  const esSupervisor = esRolSupervisor(usuario?.rol);
  const puedeEscribir = usuario?.escritura_habilitada !== false;

  const [recientes, setRecientes] = useState<OrdenListItem[]>([]);
  const [pendientesCount, setPendientesCount] = useState<number | null>(null);
  const [cargando, setCargando] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let montado = true;

    async function cargarDatos() {
      setCargando(true);
      setError(null);
      try {
        const consultasOrdenes = [
          listarOrdenesApi({ limit: 15, id_autor: esAdmin ? undefined : usuario?.id }),
        ];
        if (!esSupervisor) {
          consultasOrdenes.push(
            listarOrdenesApi({
              estado: "PUBLICADA",
              limit: 15,
              id_autor: usuario?.id,
            }),
          );
        }

        const [ordenesRespuestas, resumenResp] = await Promise.all([
          Promise.all(consultasOrdenes),
          obtenerResumenOrdenesApi().catch(() => null),
        ]);

        if (!montado) return;
        setRecientes(combinarOrdenesRecientes(ordenesRespuestas.map((respuesta) => respuesta.items)));
        if (resumenResp) {
          setPendientesCount(resumenResp.pendientes);
        }
      } catch (err: unknown) {
        if (montado) {
          setError("No se pudieron cargar los trabajos recientes.");
        }
      } finally {
        if (montado) {
          setCargando(false);
        }
      }
    }

    cargarDatos();

    return () => {
      montado = false;
    };
  }, [esAdmin, esSupervisor, usuario?.id]);

  return (
    <div className="lis-home-container">
      <section className="lis-home-cover" aria-label="Bienvenida LABMET">
        <div className="lis-home-cover-copy">
          <h2>BIENVENIDA</h2>
          <p className="lis-home-cover-name">
            {usuario
              ? `LIC. ${[usuario.nombres, usuario.apellido_paterno, usuario.apellido_materno].filter(Boolean).join(" ")}`
              : ""}
          </p>
          <p className="lis-home-cover-tagline">TU ESPACIO DE TRABAJO</p>
        </div>
        <MarcaLaboratorio className="lis-home-cover-logo" apariencia="tema" />
        <div className="lis-home-cover-meta"><span>Tu jornada</span><strong>{new Intl.DateTimeFormat("es-BO", { weekday: "long", day: "numeric", month: "long", timeZone: "America/La_Paz" }).format(new Date())}</strong></div>
      </section>
      {/* 1. Fila de acciones rápidas (botones grandes) */}
      <div className="lis-quick-actions" role="region" aria-label="Acciones rápidas">
        {!esAdmin && puedeEscribir && (
          <Link to="/ordenes/nueva" className="lis-btn-quick lis-btn-quick-primary">
            <IconPlus />
            <span>Nueva orden</span>
          </Link>
        )}

        <Link to="/pacientes" className="lis-btn-quick lis-btn-quick-search">
          <IconSearch />
          <span>Buscar paciente</span>
        </Link>

        {!esAdmin && (
          <Link to="/ordenes" className="lis-btn-quick lis-btn-quick-pending">
            <IconClock />
            <span>
              Mis pendientes {pendientesCount !== null ? `(${pendientesCount})` : ""}
            </span>
          </Link>
        )}

        {esAdmin && (
          <>
            <Link to="/ordenes" className="lis-btn-quick lis-btn-quick-orders">
              <IconList />
              <span>Órdenes</span>
            </Link>
            <Link to="/admin/usuarios" className="lis-btn-quick lis-btn-quick-users">
              <IconUsers />
              <span>Usuarios</span>
            </Link>
          </>
        )}
        <Link to="/informes" className="lis-btn-quick lis-btn-quick-reports">
          <IconClipboard />
          <span>Informes</span>
        </Link>
        <Link to="/papelera" className="lis-btn-quick lis-btn-quick-trash">
          <IconTrash2 />
          <span>Papelera y reciclaje</span>
        </Link>
      </div>

      {/* 2. Panel horizontal 'Recientes' a todo el ancho (últimos 15 trabajos) */}
      <section className="lis-recientes-panel" aria-label="Trabajos recientes">
        <div className="lis-recientes-header">
          <h2 className="lis-recientes-title">Recientes</h2>
          <span className="lis-text-muted" style={{ fontSize: "13px" }}>
            Últimos 15 trabajos
          </span>
        </div>

        {cargando && (
          <CargaLaboratorio mensaje="Cargando trabajos recientes…" />
        )}

        {error && (
          <div className="lis-alert lis-alert-error" role="alert">
            {error}
          </div>
        )}

        {!cargando && !error && recientes.length === 0 && (
          <div className="lis-empty-state">
            <p className="lis-empty-state-message">Aún no hay trabajos hoy</p>
            {!esAdmin && puedeEscribir && (
              <Link to="/ordenes/nueva" className="lis-btn lis-btn-primary">
                Nueva orden
              </Link>
            )}
          </div>
        )}

        {!cargando && !error && recientes.length > 0 && (
          <div className="lis-table-responsive">
            <table className="lis-table lis-table-dense lis-home-recientes-table">
              <thead>
                <tr>
                  <th style={{ minWidth: "220px" }}>Paciente</th>
                  <th>Estudios</th>
                  <th style={{ width: "120px" }}>Estado</th>
                  <th style={{ width: "110px" }}>Hora de inicio</th>
                  {esAdmin && <th style={{ width: "160px" }}>Autor</th>}
                  <th className="lis-text-right" style={{ width: "110px" }}>
                    Acción
                  </th>
                </tr>
              </thead>
              <tbody>
                {recientes.map((orden) => (
                  <tr key={orden.id}>
                    <td>
                      <div className="lis-cell-paciente">
                        <span className="lis-paciente-nombre">
                          {orden.paciente.apellido_paterno}{" "}
                          {orden.paciente.apellido_materno || ""}{" "}
                          {orden.paciente.nombres}
                        </span>
                        <span className="lis-paciente-ci">
                          {orden.paciente.ci ? `CI ${orden.paciente.ci}` : "Sin CI"}
                        </span>
                      </div>
                    </td>
                    <td>
                      <div className="lis-chips-container">
                        {orden.estudios_detalle && orden.estudios_detalle.length > 0
                          ? orden.estudios_detalle.map((ed) => (
                              <span
                                key={ed.codigo}
                                className="lis-chip lis-study-color-chip"
                                data-study-code={ed.codigo}
                                title={ed.nombre}
                              >
                                {ed.codigo}
                              </span>
                            ))
                          : orden.estudios.map((cod) => (
                              <span key={cod} className="lis-chip lis-study-color-chip" data-study-code={cod}>
                                {cod}
                              </span>
                            ))}
                      </div>
                    </td>
                    <td className="lis-home-status-cell" data-state={orden.estado_trabajo.toUpperCase()}>
                      {orden.estado_trabajo}
                    </td>
                    <td>
                      {formatearHora(orden.fecha_hora_toma_muestra || orden.creado_en)}
                    </td>
                    {esAdmin && (
                      <td>
                        {orden.autor
                          ? `${orden.autor.nombres} ${orden.autor.apellido_paterno}`
                          : "—"}
                      </td>
                    )}
                    <td className="lis-text-right lis-home-action-cell">
                      <Link
                        to={`/ordenes/${orden.id}/captura`}
                        className="lis-btn lis-btn-primary lis-btn-sm lis-home-action-btn"
                        title="Continuar captura de resultados"
                      >
                        Continuar
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
};
