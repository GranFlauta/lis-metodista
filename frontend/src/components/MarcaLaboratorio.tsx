import React, { useEffect, useRef, useState } from "react";
import { useTema } from "./TemaProvider";
import { observarActividadRed } from "../api/client";

/** Sólo anima imágenes visibles. Las variantes estáticas no consumen ciclos SVG. */
function ImagenLaboratorio({ recurso, className, animada = true }: { recurso: string; className: string; animada?: boolean }) {
  const imagen = useRef<HTMLImageElement>(null);
  const [enPantalla, setEnPantalla] = useState(true);
  const [permitida, setPermitida] = useState(() => !document.hidden && !window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  useEffect(() => {
    if (!animada) return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const actualizar = () => setPermitida(!document.hidden && !media.matches);
    document.addEventListener("visibilitychange", actualizar);
    media.addEventListener("change", actualizar);
    const observer = typeof IntersectionObserver !== "undefined" ? new IntersectionObserver(([entrada]) => setEnPantalla(entrada.isIntersecting)) : null;
    if (imagen.current) observer?.observe(imagen.current);
    return () => {
      document.removeEventListener("visibilitychange", actualizar);
      media.removeEventListener("change", actualizar);
      observer?.disconnect();
    };
  }, [animada]);
  const variante = animada && permitida && enPantalla ? "optimized" : "static";
  return <img ref={imagen} className={className} src={`/branding/${recurso}-${variante}.svg`} width={1155} height={1110} alt="" draggable={false} decoding="async" />;
}

/** Geometría original de LABMET, con recursos reutilizables entre rutas. */
export function MarcaLaboratorio({ className = "", apariencia = "roja", animada = true }: { className?: string; apariencia?: "roja" | "tema"; animada?: boolean }) {
  const { oscuro } = useTema();
  const recurso = apariencia === "roja" ? "labmet-loader" : `labmet-login-${oscuro ? "dark" : "light"}`;
  return <span className={`lis-lab-mark ${className}`} aria-hidden="true">
    <ImagenLaboratorio className="lis-lab-mark-image" recurso={recurso} animada={animada} />
  </span>;
}

/** Una única señal para peticiones lentas, canceladas o todavía pendientes. */
export function IndicadorActividad() {
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    let espera: ReturnType<typeof setTimeout> | undefined;
    const cancelar = observarActividadRed((pendientes) => {
      if (!pendientes) { clearTimeout(espera); espera = undefined; setVisible(false); }
      else if (!espera) espera = setTimeout(() => setVisible(true), 450);
    });
    return () => { cancelar(); clearTimeout(espera); };
  }, []);
  return visible ? <aside className="lis-network-activity"><CargaLaboratorio compacta mensaje="Procesando…" /></aside> : null;
}

export function CargaLaboratorio({ mensaje = "Cargando…", pantalla = false, compacta = false }: { mensaje?: string; pantalla?: boolean; compacta?: boolean }) {
  return <div className={`${pantalla ? "lis-loading-screen" : "lis-loading-inline"}${compacta ? " lis-loading-compact" : ""}`} role="status" aria-live="polite">
    <ImagenLaboratorio className="lis-loading-logo" recurso="labmet-loader" />
    <p>{mensaje}</p>
  </div>;
}
