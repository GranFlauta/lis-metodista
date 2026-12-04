import React, { useEffect, useState } from "react";
import { ApiError } from "../../api/client";
import {
  listarConsultaInformesApi,
  obtenerPaginasConsultaApi,
  type ConsultaInforme,
  type PaginasInforme,
} from "../../api/consulta";
import { CargaLaboratorio } from "../../components/MarcaLaboratorio";
import styles from "./ConsultaInformesPage.module.css";

const PAGE_SIZE = 25;

export const ConsultaInformesPage: React.FC = () => {
  const [q, setQ] = useState("");
  const [estudio, setEstudio] = useState("");
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");
  const [aplicados, setAplicados] = useState({ q: "", estudio: "", desde: "", hasta: "" });
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<ConsultaInforme[]>([]);
  const [total, setTotal] = useState(0);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [folioAbierto, setFolioAbierto] = useState<string | null>(null);
  const [paginas, setPaginas] = useState<PaginasInforme | null>(null);
  const [cargandoPaginas, setCargandoPaginas] = useState(false);

  useEffect(() => {
    let activo = true;
    setCargando(true);
    setError("");
    listarConsultaInformesApi({ ...aplicados, limit: PAGE_SIZE, offset })
      .then((respuesta) => {
        if (!activo) return;
        setItems(respuesta.items);
        setTotal(respuesta.total);
      })
      .catch((err) => activo && setError(err instanceof ApiError ? err.message : "No se pudieron consultar los informes."))
      .finally(() => activo && setCargando(false));
    return () => { activo = false; };
  }, [aplicados, offset]);

  const abrirInforme = async (folio: string) => {
    setFolioAbierto(folio);
    setPaginas(null);
    setCargandoPaginas(true);
    setError("");
    try {
      setPaginas(await obtenerPaginasConsultaApi(folio));
    } catch (err) {
      setFolioAbierto(null);
      setError(err instanceof ApiError ? err.message : "No se pudo abrir el informe vigente.");
    } finally {
      setCargandoPaginas(false);
    }
  };

  return <div className="lis-page-container">
    <div className="lis-page-header"><div>
      <h2>Consulta de informes oficiales</h2>
      <p className="lis-page-sub">Acceso de solo lectura a la versión vigente. Cada apertura queda registrada.</p>
    </div></div>

    <form className="lis-filter-bar" onSubmit={(event) => {
      event.preventDefault();
      setOffset(0);
      setAplicados({ q: q.trim(), estudio: estudio.trim(), desde, hasta });
    }}>
      <div className="lis-filter-group lis-search-input"><label htmlFor="consulta-q">Paciente, C.I. o folio</label><input id="consulta-q" type="search" value={q} onChange={(e) => setQ(e.target.value)} maxLength={100} /></div>
      <div className="lis-filter-group"><label htmlFor="consulta-estudio">Código de estudio</label><input id="consulta-estudio" value={estudio} onChange={(e) => setEstudio(e.target.value)} maxLength={80} placeholder="HEPATOGRAMA" /></div>
      <div className="lis-filter-group"><label htmlFor="consulta-desde">Desde</label><input id="consulta-desde" type="date" value={desde} onChange={(e) => setDesde(e.target.value)} /></div>
      <div className="lis-filter-group"><label htmlFor="consulta-hasta">Hasta</label><input id="consulta-hasta" type="date" min={desde || undefined} value={hasta} onChange={(e) => setHasta(e.target.value)} /></div>
      <button className="lis-btn lis-btn-primary" type="submit">Buscar</button>
    </form>

    <div className="lis-alert lis-alert-warning" role="note">La aplicación no ofrece descarga ni impresión para este canal. Ningún sitio web puede impedir una captura realizada por el sistema operativo.</div>
    {error && <div className="lis-alert lis-alert-error" role="alert">{error}</div>}
    {cargando ? <CargaLaboratorio mensaje="Consultando informes vigentes…" /> : <div className="lis-table-card"><table className="lis-table">
      <thead><tr><th>Folio</th><th>Paciente</th><th>C.I.</th><th>Estudios</th><th>Publicado</th><th>Acción</th></tr></thead>
      <tbody>{items.map((item) => <tr key={item.folio}>
        <td><strong>{item.folio}</strong></td><td>{item.paciente_nombre}</td><td>{item.paciente_ci || "—"}</td>
        <td>{item.estudios.filter(Boolean).join(", ") || "—"}</td>
        <td>{new Intl.DateTimeFormat("es-BO", { dateStyle: "short", timeStyle: "short", timeZone: "America/La_Paz" }).format(new Date(item.publicado_en))}</td>
        <td><button type="button" className="lis-btn lis-btn-secondary" onClick={() => void abrirInforme(item.folio)}>Ver</button></td>
      </tr>)}</tbody>
    </table>{items.length === 0 && <p className={styles.empty}>No hay informes vigentes que coincidan con los filtros.</p>}</div>}

    <div className={styles.pagination}><span>{total} informe{total === 1 ? "" : "s"}</span><div>
      <button className="lis-btn lis-btn-secondary" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>Anterior</button>
      <button className="lis-btn lis-btn-secondary" disabled={offset + PAGE_SIZE >= total} onClick={() => setOffset(offset + PAGE_SIZE)}>Siguiente</button>
    </div></div>

    {folioAbierto && <div className={styles.overlay} role="dialog" aria-modal="true" aria-label={`Informe ${folioAbierto}`}>
      <div className={styles.viewer}>
        <div className={styles.viewerHeader}><div><strong>Informe {folioAbierto}</strong><small>Vista autenticada y auditada</small></div><button type="button" className="lis-btn lis-btn-secondary" onClick={() => { setFolioAbierto(null); setPaginas(null); }}>Cerrar</button></div>
        {cargandoPaginas && <CargaLaboratorio mensaje="Preparando vista protegida…" />}
        {paginas?.paginas.map((pagina) => <img key={pagina.numero} src={pagina.imagen} width={pagina.ancho} height={pagina.alto} alt={`Página ${pagina.numero} del informe ${folioAbierto}`} draggable={false} />)}
      </div>
    </div>}
  </div>;
};
