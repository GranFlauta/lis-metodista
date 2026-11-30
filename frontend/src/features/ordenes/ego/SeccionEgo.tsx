import React, { useEffect, useRef, useState } from "react";

import type { ParametroCaptura, SeccionCaptura } from "../../../api/resultados";
import { EntradaResultadoNumerico } from "../../../components/EntradaResultadoNumerico";
import { Icono } from "../../../components/Icono";
import {
  esSoloPrefijoObservacionEgo,
  etiquetaOpcionQuimicaEgo,
  iniciarObservacionEgo,
  PREFIJO_OBSERVACION_EGO,
  opcionSeleccionadaQuimicaEgo,
  tituloSeccionEgo,
  valorResultadoQuimicaEgo,
} from "./presentacionEgo";

interface SeccionEgoProps {
  seccion: SeccionCaptura;
  valores: Record<string, string>;
  unidades: Record<string, string | null>;
  soloLectura: boolean;
  separadorDecimal: string;
  onChange: (codigo: string, valor: string) => void;
  onChangeUnidad: (codigo: string, unidad: string) => void;
  onKeyDown: (evento: React.KeyboardEvent<HTMLElement>) => void;
}

function valorParametro(parametro: ParametroCaptura, valores: Record<string, string>): string {
  return valores[parametro.codigo] !== undefined ? valores[parametro.codigo] : parametro.valor ?? "";
}

export const SeccionEgo: React.FC<SeccionEgoProps> = ({
  seccion,
  valores,
  unidades,
  soloLectura,
  separadorDecimal,
  onChange,
  onChangeUnidad,
  onKeyDown,
}) => {
  const parametros = seccion.parametros.filter((parametro) => parametro.codigo !== "OTROS");
  const mostrarUnidad = seccion.columnas?.unidad ?? seccion.grupo === "MICROSCOPICO";
  const esQuimica = seccion.grupo === "QUIMICO";

  const renderizarEntrada = (parametro: ParametroCaptura) => {
    const valor = valorParametro(parametro, valores);
    if (parametro.tipo_campo === "NUMERICO") {
      return <EntradaResultadoNumerico
        id={`input-${parametro.codigo}`}
        className="lis-captura-input is-numeric"
        separadorDecimal={separadorDecimal}
        value={valor}
        onValueChange={(nuevoValor) => onChange(parametro.codigo, nuevoValor)}
        onKeyDown={onKeyDown}
        onFocus={(evento) => evento.target.select()}
        disabled={soloLectura}
        maxLength={40}
        aria-label={parametro.nombre}
      />;
    }
    if (parametro.tipo_campo === "SELECCION") {
      return <div className="lis-combo-seleccion lis-ego-seleccion">
        <select
          id={`input-${parametro.codigo}`}
          className="lis-captura-input"
          value={valor}
          onChange={(evento) => onChange(parametro.codigo, evento.target.value)}
          onKeyDown={onKeyDown}
          disabled={soloLectura}
          aria-label={parametro.nombre}
        >
          <option value="">---</option>
          {valor && !parametro.opciones?.includes(valor) && (
            <option value={valor}>{valor} (valor histórico)</option>
          )}
          {(parametro.opciones ?? []).map((opcion) => (
            <option key={opcion} value={opcion}>{etiquetaOpcionQuimicaEgo(opcion)}</option>
          ))}
        </select>
        {!soloLectura && !valor && parametro.valor_defecto && (
          <button
            type="button"
            className="lis-sheet-icon-btn lis-sample-accept"
            title={`Aceptar sugerencia: ${parametro.valor_defecto}`}
            aria-label={`Aceptar ${parametro.valor_defecto} para ${parametro.nombre}`}
            onClick={() => onChange(parametro.codigo, parametro.valor_defecto ?? "")}
          >
            <Icono nombre="correcto" size={14} />
          </button>
        )}
      </div>;
    }
    return <input
      id={`input-${parametro.codigo}`}
      type="text"
      className={`lis-captura-input${parametro.tipo_campo === "RECUENTO_MICROSCOPICO" ? " is-numeric" : ""}`}
      value={valor}
      onChange={(evento) => onChange(parametro.codigo, evento.target.value)}
      onKeyDown={onKeyDown}
      onFocus={(evento) => evento.target.select()}
      disabled={soloLectura}
      maxLength={parametro.tipo_campo === "RECUENTO_MICROSCOPICO" ? 50 : 500}
      aria-label={parametro.nombre}
      placeholder="Escribir…"
    />;
  };

  return <section className="lis-sheet-section lis-ego-seccion">
    <h4 className="lis-sheet-section-title">{tituloSeccionEgo(seccion.grupo)}</h4>
    <table className={`lis-captura-tabla lis-ego-tabla${esQuimica ? " is-chemical" : ""}`}
      aria-label={tituloSeccionEgo(seccion.grupo)}>
      <thead>
        <tr>
          <th scope="col">Parámetro</th>
          {esQuimica && <th scope="col" className="lis-sheet-entry-heading">Captura</th>}
          <th scope="col" className="lis-sheet-entry-heading">Resultado</th>
          {mostrarUnidad && <th scope="col">Unidad</th>}
        </tr>
      </thead>
      <tbody>{parametros.map((parametro) => {
        const valor = valorParametro(parametro, valores);
        const opciones = parametro.opciones ?? [];
        return <tr key={parametro.codigo}>
          <td className="lis-sheet-parameter"><span>{parametro.nombre}</span></td>
          {esQuimica && <td className="lis-sheet-entry">
            <select
              id={`captura-${parametro.codigo}`}
              className="lis-captura-input lis-ego-quimica-captura"
              value={opcionSeleccionadaQuimicaEgo(valor, opciones)}
              onChange={(evento) => onChange(parametro.codigo, evento.target.value)}
              onKeyDown={onKeyDown}
              disabled={soloLectura}
              aria-label={`${parametro.nombre}: captura`}
            >
              <option value="">---</option>
              {opciones.map((opcion) => (
                <option key={opcion} value={opcion}>{etiquetaOpcionQuimicaEgo(opcion)}</option>
              ))}
            </select>
          </td>}
          <td className="lis-sheet-entry">{esQuimica ? <input
            id={`input-${parametro.codigo}`}
            type="text"
            className="lis-captura-input lis-ego-quimica-resultado"
            value={etiquetaOpcionQuimicaEgo(valor)}
            onChange={(evento) => onChange(parametro.codigo, valorResultadoQuimicaEgo(evento.target.value, opciones))}
            onKeyDown={onKeyDown}
            onFocus={(evento) => evento.target.select()}
            disabled={soloLectura}
            maxLength={500}
            aria-label={`${parametro.nombre}: resultado`}
            placeholder="---"
          /> : renderizarEntrada(parametro)}</td>
          {mostrarUnidad && <td className="lis-ego-unidad">
            {parametro.unidad_editable ? (
              <input
                type="text"
                className="lis-captura-input"
                aria-label={`${parametro.nombre}: unidad`}
                value={unidades[parametro.codigo] ?? parametro.unidad ?? ""}
                maxLength={30}
                disabled={soloLectura}
                onChange={(evento) => onChangeUnidad(parametro.codigo, evento.target.value)}
                onKeyDown={onKeyDown}
              />
            ) : parametro.unidad || "---"}
          </td>}
        </tr>;
      })}</tbody>
    </table>
  </section>;
};

interface ObservacionEgoProps {
  value: string;
  disabled: boolean;
  onChange: (valor: string) => void;
}

export const ObservacionEgo: React.FC<ObservacionEgoProps> = ({ value, disabled, onChange }) => {
  const [textoLocal, setTextoLocal] = useState(value);
  const tieneFoco = useRef(false);

  useEffect(() => {
    if (!tieneFoco.current) setTextoLocal(value);
  }, [value]);

  return <textarea
    className={`lis-captura-input lis-ego-observacion${esSoloPrefijoObservacionEgo(textoLocal) ? " is-prefix" : ""}`}
    placeholder={PREFIJO_OBSERVACION_EGO}
    value={textoLocal}
    onFocus={() => {
      tieneFoco.current = true;
      if (textoLocal.trim() === "") setTextoLocal(iniciarObservacionEgo(textoLocal));
    }}
    onChange={(evento) => {
      setTextoLocal(evento.target.value);
      onChange(evento.target.value);
    }}
    onBlur={() => {
      tieneFoco.current = false;
      if (esSoloPrefijoObservacionEgo(textoLocal)) {
        setTextoLocal("");
        if (value.trim() !== "") onChange("");
      }
    }}
    disabled={disabled}
    aria-label="NOTAS SOBRE EL ESTUDIO"
  />;
};
