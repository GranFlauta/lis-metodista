import type React from "react";
import type { SeccionCaptura } from "../../../api/resultados";

interface Props {
  seccion: SeccionCaptura;
  valores: Record<string, string>;
  soloLectura: boolean;
  onChange: (codigo: string, valor: string) => void;
  onKeyDown: (event: React.KeyboardEvent<HTMLElement>) => void;
}

export function SeccionPerfilToxicologico({
  seccion,
  valores,
  soloLectura,
  onChange,
  onKeyDown,
}: Props) {
  const titulo = seccion.grupo?.replace(/_/g, " ") || "PERFIL TOXICOLOGICO";

  return (
    <section className="lis-serologia-section">
      <h4 className="lis-sheet-section-title">{titulo}</h4>
      <div className="lis-sheet-scroll">
        <table className="lis-captura-tabla lis-serologia-table" aria-label={titulo}>
          <colgroup>
            <col style={{ width: "34%" }} />
            <col style={{ width: "30%" }} />
            <col style={{ width: "14%" }} />
            <col style={{ width: "22%" }} />
          </colgroup>
          <thead>
            <tr>
              <th scope="col">Prueba</th>
              <th scope="col">Método</th>
              <th scope="col">Muestra</th>
              <th scope="col" className="lis-serologia-resultado lis-sheet-entry-heading">Resultado</th>
            </tr>
          </thead>
          <tbody>
            {seccion.parametros.map((parametro) => {
              const valor = valores[parametro.codigo] ?? parametro.valor ?? "";
              const opciones = parametro.opciones ?? [];
              const opcionesVisibles = valor && !opciones.includes(valor) ? [valor, ...opciones] : opciones;
              return (
                <tr key={parametro.codigo}>
                  <td className="lis-sheet-parameter"><strong>{parametro.nombre}</strong></td>
                  <td>{parametro.metodo || ""}</td>
                  <td>{parametro.muestra || ""}</td>
                  <td className="lis-sheet-entry">
                    <select
                      id={`input-${parametro.codigo}`}
                      className="lis-captura-input"
                      aria-label={`${parametro.nombre}: resultado`}
                      value={valor}
                      onChange={(event) => onChange(parametro.codigo, event.target.value)}
                      onKeyDown={onKeyDown}
                      disabled={soloLectura}
                    >
                      <option value="">---</option>
                      {opcionesVisibles.map((opcion) => (
                        <option key={opcion} value={opcion}>
                          {opcion}{valor === opcion && !opciones.includes(opcion) ? " (valor histórico)" : ""}
                        </option>
                      ))}
                    </select>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
