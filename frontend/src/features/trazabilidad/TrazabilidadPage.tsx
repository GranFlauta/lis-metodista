import React, { useEffect, useState } from "react";
import { listarProfesionalesTrazaApi, listarTrazabilidadApi, type ProfesionalTraza, type Traza } from "../../api/consulta";
import { ApiError } from "../../api/client";
import { CargaLaboratorio } from "../../components/MarcaLaboratorio";

export const TrazabilidadPage: React.FC = () => {
  const [profesionales, setProfesionales] = useState<ProfesionalTraza[]>([]);
  const [idUsuario, setIdUsuario] = useState("");
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");
  const [filtros, setFiltros] = useState({ id_usuario: undefined as number | undefined, desde: "", hasta: "" });
  const [items, setItems] = useState<Traza[]>([]);
  const [total, setTotal] = useState(0);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => { listarProfesionalesTrazaApi().then(setProfesionales).catch(() => setProfesionales([])); }, []);
  useEffect(() => {
    let activo = true;
    setCargando(true);
    setError("");
    listarTrazabilidadApi({ ...filtros, limit: 200 }).then((respuesta) => {
      if (activo) { setItems(respuesta.items); setTotal(respuesta.total); }
    }).catch((err) => activo && setError(err instanceof ApiError ? err.message : "No se pudo consultar la trazabilidad."))
      .finally(() => activo && setCargando(false));
    return () => { activo = false; };
  }, [filtros]);

  return <div className="lis-page-container">
    <div className="lis-page-header"><div><h2>Trazabilidad</h2><p className="lis-page-sub">Actividad registrada de usuarios, informes y colaboración. No muestra resultados clínicos ni credenciales.</p></div></div>
    <form className="lis-filter-bar" onSubmit={(e) => { e.preventDefault(); setFiltros({ id_usuario: idUsuario ? Number(idUsuario) : undefined, desde, hasta }); }}>
      <div className="lis-filter-group"><label htmlFor="traza-profesional">Profesional</label><select id="traza-profesional" value={idUsuario} onChange={(e) => setIdUsuario(e.target.value)}><option value="">Todos</option>{profesionales.map((p) => <option key={p.id} value={p.id}>{p.nombre} · {p.rol}{p.activo ? "" : " (inactivo)"}</option>)}</select></div>
      <div className="lis-filter-group"><label htmlFor="traza-desde">Desde</label><input id="traza-desde" type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></div>
      <div className="lis-filter-group"><label htmlFor="traza-hasta">Hasta</label><input id="traza-hasta" type="date" min={desde || undefined} value={hasta} onChange={(e) => setHasta(e.target.value)} /></div>
      <button type="submit" className="lis-btn lis-btn-primary">Aplicar</button>
    </form>
    {error && <div className="lis-alert lis-alert-error" role="alert">{error}</div>}
    {cargando ? <CargaLaboratorio mensaje="Consultando eventos registrados…" /> : <div className="lis-table-card"><table className="lis-table"><thead><tr><th>Fecha</th><th>Usuario</th><th>Acción</th><th>Origen</th><th>Folio</th></tr></thead><tbody>{items.map((item) => <tr key={item.id}><td>{new Intl.DateTimeFormat("es-BO", { dateStyle: "short", timeStyle: "medium", timeZone: "America/La_Paz" }).format(new Date(item.creado_en))}</td><td>{item.usuario_nombre}</td><td>{item.accion}</td><td>{item.origen}</td><td>{item.folio || "—"}</td></tr>)}</tbody></table></div>}
    {!cargando && <p className="lis-page-sub">Mostrando {items.length} de {total} eventos.</p>}
  </div>;
};
