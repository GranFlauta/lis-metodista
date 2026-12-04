import type React from "react";
import type { SeccionCaptura } from "../../../api/resultados";
import {
  nombreVisiblePruebaParasitologia,
  opcionesConValorHistorico,
} from "./presentacionCualitativa";

interface Props {
  seccion: SeccionCaptura;
  valores: Record<string, string>;
  soloLectura: boolean;
  onChange: (codigo: string, valor: string) => void;
  onKeyDown: (event: React.KeyboardEvent<HTMLElement>) => void;
}

export function SeccionCualitativaParasitologia({
  seccion,
  valores,
  soloLectura,
  onChange,
  onKeyDown,
}: Props) {
  return (
    <section className="lis-serologia-section">
      <div className="lis-sheet-scroll">
        <table
          className="lis-captura-tabla lis-serologia-table"
          aria-label="Pruebas cualitativas de Parasitología"
        >
          <colgroup>
            <col style={{ width: "24%" }} />
            <col style={{ width: "13%" }} />
            <col style={{ width: "23%" }} />
            <col style={{ width: "24%" }} />
            <col style={{ width: "16%" }} />
          </colgroup>
          <thead>
            <tr>
              <th scope="col">Prueba</th>
              <th scope="col">Muestra</th>
              <th scope="col">Método</th>
              <th scope="col" className="lis-serologia-captura lis-sheet-entry-heading">Captura</th>
              <th scope="col" className="lis-serologia-resultado">Resultado</th>
            </tr>
          </thead>
          <tbody>
            {seccion.parametros.map((parametro) => {
              const valor = valores[parametro.codigo] ?? parametro.valor ?? "";
              const nombre = nombreVisiblePruebaParasitologia(parametro.codigo, parametro.nombre);
              const opciones = opcionesConValorHistorico(parametro.opciones, valor);
              return (
                <tr key={parametro.codigo}>
                  <td className="lis-sheet-parameter"><strong>{nombre}</strong></td>
                  <td>{parametro.muestra || ""}</td>
                  <td>{parametro.metodo || ""}</td>
                  <td className="lis-sheet-entry">
                    <select
                      id={`input-${parametro.codigo}`}
                      className="lis-captura-input"
                      aria-label={nombre}
                      value={valor}
                      onChange={(event) => onChange(parametro.codigo, event.target.value)}
                      disabled={soloLectura}
                      onKeyDown={onKeyDown}
                    >
                      <option value="">---</option>
                      {opciones.map((opcion) => (
                        <option key={opcion} value={opcion}>
                          {opcion}{valor === opcion && !parametro.opciones?.includes(opcion) ? " (valor histórico)" : ""}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="lis-serologia-resultado lis-sheet-output">
                    <output>{valor}</output>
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
