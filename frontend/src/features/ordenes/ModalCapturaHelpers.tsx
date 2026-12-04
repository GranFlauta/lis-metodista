import { Icono } from "../../components/Icono";
import React, { useState, useEffect } from "react";
import { EstudioCatalogo } from "../../api/catalogo";
import { SeleccionSubestudios } from "../../components/EstudiosPerfil";

// --------------------------------------------------------------------------------
// 1. MODAL EDITAR RANGO DE REFERENCIA (Editable por orden en tiempo real)
// --------------------------------------------------------------------------------
interface ModalEditarRangoProps {
  abierto: boolean;
  parametro: {
    codigo: string;
    nombre: string;
    inf: string;
    sup: string;
    txt: string;
    modificada: boolean;
  } | null;
  onCerrar: () => void;
  onGuardar: (codigo: string, inf: string, sup: string, txt: string) => void;
  onReestablecer: (codigo: string) => void;
}

export const ModalEditarRango: React.FC<ModalEditarRangoProps> = ({
  abierto,
  parametro,
  onCerrar,
  onGuardar,
  onReestablecer,
}) => {
  const [inf, setInf] = useState("");
  const [sup, setSup] = useState("");
  const [txt, setTxt] = useState("");

  useEffect(() => {
    if (parametro) {
      setInf(parametro.inf || "");
      setSup(parametro.sup || "");
      setTxt(parametro.txt || "");
    }
  }, [parametro]);

  if (!abierto || !parametro) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onGuardar(parametro.codigo, inf.trim(), sup.trim(), txt.trim());
  };

  return (
    <div
      style={{
        position: "fixed",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: "rgba(0,0,0,0.5)",
        zIndex: 1000,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "16px",
      }}
      onClick={onCerrar}
    >
      <div
        style={{
          backgroundColor: "var(--bg-card)",
          borderRadius: "var(--radius, 8px)",
          padding: "20px",
          width: "100%",
          maxWidth: "480px",
          boxShadow: "0 10px 25px rgba(0,0,0,0.2)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
          <h3 style={{ margin: 0, fontSize: "16px", color: "var(--text-main)" }}>
            Editar Valor de Referencia
          </h3>
          <button
            type="button"
            onClick={onCerrar}
            style={{ border: "none", background: "none", fontSize: "18px", cursor: "pointer" }}
          >
            ✕
          </button>
        </div>

        <div style={{ fontSize: "13px", color: "var(--text-muted)", marginBottom: "16px" }}>
          Parámetro: <strong style={{ color: "var(--text-main)" }}>{parametro.nombre}</strong> ({parametro.codigo})
          <div style={{ fontSize: "12px", color: "var(--warning)", marginTop: "4px" }}>
            * Esta modificación aplica exclusivamente a esta orden sin alterar el catálogo general.
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px", marginBottom: "12px" }}>
            <div>
              <label style={{ display: "block", fontSize: "12px", fontWeight: 600, marginBottom: "4px" }}>
                Límite Inferior:
              </label>
              <input
                type="text"
                className="lis-captura-input"
                style={{ width: "100%" }}
                value={inf}
                onChange={(e) => setInf(e.target.value)}
                placeholder="Ej. 70"
              />
            </div>
            <div>
              <label style={{ display: "block", fontSize: "12px", fontWeight: 600, marginBottom: "4px" }}>
                Límite Superior:
              </label>
              <input
                type="text"
                className="lis-captura-input"
                style={{ width: "100%" }}
                value={sup}
                onChange={(e) => setSup(e.target.value)}
                placeholder="Ej. 100"
              />
            </div>
          </div>

          <div style={{ marginBottom: "16px" }}>
            <label style={{ display: "block", fontSize: "12px", fontWeight: 600, marginBottom: "4px" }}>
              Escribir unidad (opcional):
            </label>
            <input
              type="text"
              className="lis-captura-input"
              style={{ width: "100%" }}
              value={txt}
              onChange={(e) => setTxt(e.target.value)}
              placeholder="Ej. mg/dL"
            />
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px" }}>
            <button
              type="button"
              className="lis-btn lis-btn-secondary lis-btn-sm"
              onClick={() => onReestablecer(parametro.codigo)}
              title="Volver a los valores predeterminados del catálogo"
              style={{ color: "var(--warning)", borderColor: "var(--warning)", backgroundColor: "var(--warning-bg)" }}
            >
              ↺ Reestablecer al catálogo
            </button>

            <div style={{ display: "flex", gap: "8px" }}>
              <button type="button" className="lis-btn lis-btn-secondary lis-btn-sm" onClick={onCerrar}>
                Cancelar
              </button>
              <button type="submit" className="lis-btn lis-btn-primary lis-btn-sm">
                Guardar referencia
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};


// --------------------------------------------------------------------------------
// 2. MODAL SELECCIONAR SUBESTUDIOS DE INMUNOSEROLOGÍA (Casillas color rosa)
// --------------------------------------------------------------------------------
interface ModalSeleccionarInmunoseroProps {
  abierto: boolean;
  gruposSeleccionados: Set<string>;
  onToggleGrupo: (grupo: string) => void;
  onCerrar: () => void;
  onGuardar: () => void;
  estudioInmunoCatalogo?: EstudioCatalogo | null;
}

export const ModalSeleccionarInmunosero: React.FC<ModalSeleccionarInmunoseroProps> = ({
  abierto,
  gruposSeleccionados,
  onToggleGrupo,
  onCerrar,
  onGuardar,
  estudioInmunoCatalogo,
}) => {
  if (!abierto) return null;

  const grupos = estudioInmunoCatalogo?.grupos || [];

  return (
    <div
      style={{
        position: "fixed",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: "rgba(0,0,0,0.5)",
        zIndex: 1000,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "16px",
      }}
      onClick={onCerrar}
    >
      <div
        style={{
          backgroundColor: "var(--bg-card)",
          borderRadius: "var(--radius, 8px)",
          padding: "20px",
          width: "100%",
          maxWidth: "760px",
          maxHeight: "90vh",
          display: "flex",
          flexDirection: "column",
          boxShadow: "0 10px 25px rgba(0,0,0,0.2)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Icono nombre="ajustes" size={20} />
            <h3 style={{ margin: 0, fontSize: "17px", color: "var(--primary)" }}>
              Subestudios de Inmunoserología
            </h3>
          </div>
          <button
            type="button"
            onClick={onCerrar}
            style={{ border: "none", background: "none", fontSize: "18px", cursor: "pointer" }}
          >
            ✕
          </button>
        </div>

        <p style={{ margin: "0 0 12px 0", fontSize: "12.5px", color: "var(--text-muted)" }}>
          Marque o desmarque los subestudios analíticos que deben realizarse e imprimirse en esta orden:
        </p>

        {/* Casillas rosas (lis-inmunosero-dropdown y lis-inmunosero-grid) */}
        <div
          className="lis-inmunosero-dropdown"
          style={{ overflowY: "auto", flex: 1, maxHeight: "60vh", padding: "12px", border: "1px solid var(--primary)" }}
        >
          <SeleccionSubestudios grupos={grupos} seleccionados={gruposSeleccionados} onToggle={onToggleGrupo} />
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginTop: "16px",
            paddingTop: "12px",
            borderTop: "1px solid var(--border-light)",
          }}
        >
          <span style={{ fontSize: "12.5px", color: "var(--text-muted)" }}>
            {gruposSeleccionados.size} subestudio(s) seleccionado(s)
          </span>

          <div style={{ display: "flex", gap: "8px" }}>
            <button type="button" className="lis-btn lis-btn-secondary" onClick={onCerrar}>
              Cancelar
            </button>
            <button
              type="button"
              className="lis-btn lis-btn-primary"
              style={{ backgroundColor: "var(--action-bg)", borderColor: "var(--action-bg)" }}
              onClick={onGuardar}
            >
              Guardar Subestudios
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
