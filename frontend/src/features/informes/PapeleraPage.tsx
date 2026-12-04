/**
 * Vista de Papelera y Reciclaje de Informes Oficiales (Fase 4).
 * Permite auditar qué informes fueron descartados, quién lo hizo, cuándo y por qué motivo.
 * Permite el movimiento permanente a Reciclaje con justificativo.
 */
import React, { useEffect, useState } from "react";
import { Icono } from "../../components/Icono";
import { CargaLaboratorio } from "../../components/MarcaLaboratorio";
import { Link, useNavigate } from "react-router-dom";
import { BotonTema } from "../../components/TemaProvider";
import { getPapelera, moverAReciclaje, PapeleraItem } from "../../api/informes";

export const PapeleraPage: React.FC = () => {
  const navigate = useNavigate();
  const [items, setItems] = useState<PapeleraItem[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Búsqueda
  const [busqueda, setBusqueda] = useState("");

  // Modal para el movimiento permanente a Reciclaje
  const [itemAReciclar, setItemAReciclar] = useState<PapeleraItem | null>(null);
  const [motivoReciclaje, setMotivoReciclaje] = useState("");
  const [guardando, setGuardando] = useState(false);
  const [errorModal, setErrorModal] = useState<string | null>(null);

  const cargarPapelera = async () => {
    setCargando(true);
    setError(null);
    try {
      const data = await getPapelera({ q: busqueda.trim() || undefined });
      setItems(data);
    } catch (err: any) {
      setError(err?.mensaje || "Error al cargar la papelera.");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargarPapelera();
  }, []);

  const handleBuscar = (e: React.FormEvent) => {
    e.preventDefault();
    cargarPapelera();
  };

  const handleAbrirReciclaje = (item: PapeleraItem) => {
    setItemAReciclar(item);
    setMotivoReciclaje("");
    setErrorModal(null);
  };

  const handleEjecutarReciclaje = async () => {
    if (!itemAReciclar) return;
    if (motivoReciclaje.trim().length < 5) {
      setErrorModal("El justificativo debe tener al menos 5 caracteres.");
      return;
    }

    setGuardando(true);
    setErrorModal(null);
    try {
      await moverAReciclaje(
        itemAReciclar.folio,
        itemAReciclar.numero_version,
        motivoReciclaje.trim(),
      );
      setItemAReciclar(null);
      cargarPapelera();
    } catch (err: any) {
      setErrorModal(err?.mensaje || "Error al mover el informe a Reciclaje.");
    } finally {
      setGuardando(false);
    }
  };

  return (
    <div className="lis-page-container lis-trash-page">
      <header className="lis-trash-page-header">
        <button type="button" className="lis-new-order-back" onClick={() => navigate(-1)}>
          <Icono nombre="flecha" size={16} />
          ATRÁS
        </button>
        <h1>PAPELERA Y RECICLAJE</h1>
        <div className="lis-trash-page-theme"><BotonTema soloIcono /></div>
      </header>

      <section className="lis-trash-policy" aria-labelledby="lis-trash-policy-title">
        <Icono nombre="alerta" size={20} />
        <div>
          <h2 id="lis-trash-policy-title">TRAZABILIDAD E INMUTABILIDAD</h2>
          <p>
            Los informes con folio <strong>nunca se eliminan físicamente</strong>. Papelera y Reciclaje no los devuelven al historial vigente. Reciclaje es permanente; sus informes se consultan desde esta lista y se identifican como copias no oficiales.
          </p>
        </div>
      </section>

      <form onSubmit={handleBuscar} className="lis-trash-search">
        <label htmlFor="lis-trash-search-input">FILTRAR POR FOLIO, CI O NOMBRE DEL PACIENTE</label>
        <div className="lis-trash-search-controls">
          <input
            id="lis-trash-search-input"
            type="text"
            className="lis-input"
            placeholder="Filtrar papelera por Folio, CI o nombre de paciente…"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
          />
          <button type="submit" className="lis-btn lis-btn-primary">
            BUSCAR
          </button>
        </div>
      </form>

      {error && (
        <div className="lis-alert lis-alert-error" role="alert">
          {error}
        </div>
      )}

      <section className="lis-trash-results" aria-labelledby="lis-trash-results-title">
        <header className="lis-trash-results-header">
          <h2 id="lis-trash-results-title">INFORMES EN PAPELERA Y RECICLAJE</h2>
          <span>{items.length} INFORMES</span>
        </header>
        {cargando ? (
          <CargaLaboratorio mensaje="Cargando papelera…" />
        ) : items.length === 0 ? (
          <div className="lis-trash-empty">
            No hay informes en papelera ni en reciclaje actualmente.
          </div>
        ) : (
          <div className="lis-table-responsive lis-trash-table-wrap">
            <table className="lis-table lis-trash-table">
              <colgroup>
                <col style={{ width: "10%" }} />
                <col style={{ width: "5%" }} />
                <col style={{ width: "15%" }} />
                <col style={{ width: "7%" }} />
                <col style={{ width: "12%" }} />
                <col style={{ width: "12%" }} />
                <col style={{ width: "19%" }} />
                <col style={{ width: "7%" }} />
                <col style={{ width: "13%" }} />
              </colgroup>
              <thead>
                <tr>
                  <th>FOLIO</th>
                  <th>VERSIÓN</th>
                  <th>PACIENTE</th>
                  <th>CI</th>
                  <th>FECHA MODIFICACIÓN</th>
                  <th>FIRMANTE ORIGINAL</th>
                  <th>MOTIVO AUDITADO (JUSTIFICACIÓN)</th>
                  <th>ESTADO</th>
                  <th>ACCIONES</th>
                </tr>
              </thead>
              <tbody>
                {items.map((it) => (
                  <tr key={it.id_informe}>
                    <td className="lis-trash-folio">{it.folio}</td>
                    <td>V{it.numero_version}</td>
                    <td className="lis-trash-patient">{it.paciente_nombre}</td>
                    <td>{it.paciente_ci || "S/CI"}</td>
                    <td>
                      {new Date(it.fecha_papelera).toLocaleDateString("es-BO", {
                        day: "2-digit",
                        month: "2-digit",
                        year: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </td>
                    <td>{it.firmante_nombre}</td>
                    <td>
                      <div className="lis-trash-reason" title={it.motivo_papelera || ""}>
                        {it.motivo_papelera || "Sin justificación registrada"}
                      </div>
                    </td>
                    <td className="lis-trash-state-cell" data-state={it.estado}>
                      {it.estado === "PAPELERA" ? "PAPELERA" : "RECICLAJE"}
                    </td>
                    <td className="lis-trash-action-cell">
                      <div className="lis-trash-actions">
                        <Link
                          to={`/informes/${it.folio}?version=${it.numero_version}`}
                          className="lis-btn lis-btn-sm lis-btn-outline"
                          title="Ver detalle del informe"
                        >
                          <Icono nombre="ojo" size={14} /> VER
                        </Link>

                        {it.estado === "PAPELERA" && (
                          <button
                            type="button"
                            className="lis-btn lis-btn-sm lis-trash-move-btn"
                            onClick={() => handleAbrirReciclaje(it)}
                            title="Mover permanentemente a Reciclaje con justificativo"
                          >
                            MOVER A RECICLAJE
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Modal para mover a Reciclaje */}
      {itemAReciclar && (
        <div className="lis-modal-overlay" role="dialog" aria-modal="true" aria-labelledby="lis-trash-modal-title">
          <div className="lis-modal-card lis-trash-modal-card">
            <div className="lis-modal-header lis-trash-modal-header">
              <h3 className="lis-modal-title" id="lis-trash-modal-title">
                Mover Informe {itemAReciclar.folio} V{itemAReciclar.numero_version} a RECICLAJE
              </h3>
              <button
                type="button"
                className="lis-btn-icon"
                onClick={() => setItemAReciclar(null)}
                disabled={guardando}
                aria-label="Cerrar"
              >
                ✕
              </button>
            </div>

            <div className="lis-modal-body">
              <p className="lis-trash-modal-note">
                El informe pasará permanentemente a <code>RECICLAJE</code>. No volverá al historial vigente ni podrá ser base de una corrección.
              </p>

              {errorModal && (
                <div className="lis-alert lis-alert-error lis-trash-modal-error" role="alert">
                  {errorModal}
                </div>
              )}

              <div className="lis-form-group">
                <label className="lis-label" htmlFor="motivo-reciclaje-input">
                  Justificativo obligatorio <span style={{ color: "var(--error)" }}>*</span>:
                </label>
                <textarea
                  id="motivo-reciclaje-input"
                  className="lis-textarea lis-trash-reason-input"
                  rows={4}
                  placeholder="Explique el motivo para moverlo a Reciclaje (mínimo 5 caracteres)…"
                  value={motivoReciclaje}
                  onChange={(e) => setMotivoReciclaje(e.target.value)}
                  disabled={guardando}
                />
              </div>
            </div>

            <div className="lis-modal-footer">
              <button
                type="button"
                className="lis-btn lis-btn-outline"
                onClick={() => setItemAReciclar(null)}
                disabled={guardando}
              >
                Cancelar
              </button>
              <button
                type="button"
                className="lis-btn lis-btn-primary"
                onClick={handleEjecutarReciclaje}
                disabled={guardando || motivoReciclaje.trim().length < 5}
              >
                {guardando ? "Moviendo…" : "Confirmar movimiento"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
