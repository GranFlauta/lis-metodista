/**
 * Canal de coordinación de sesión entre pestañas del mismo navegador.
 *
 * Sólo se publica en login y logout EXPLÍCITOS. El arranque y las renovaciones
 * de token no emiten eventos. Cada pestaña tiene un `tabId` propio y se ignora
 * a sí misma. Al recibir un evento de otra pestaña, el proveedor de
 * autenticación fuerza el cierre local (sin llamar al logout del backend).
 *
 * Sin almacenamiento persistente: el estado vive sólo en memoria.
 */

export const NOMBRE_CANAL_SESION = "lis-auth";

export type TipoEventoSesion = "login" | "logout";

export interface EventoSesion {
  tipo: TipoEventoSesion;
  tabId: string;
  ts: number;
}

function crearTabId(): string {
  const aleatorio = Math.random().toString(36).slice(2);
  return `tab-${Date.now().toString(36)}-${aleatorio}`;
}

const tabIdActual = crearTabId();

export function obtenerTabIdSesion(): string {
  return tabIdActual;
}

let canal: BroadcastChannel | null = null;

function obtenerCanal(): BroadcastChannel | null {
  if (canal) return canal;
  if (typeof BroadcastChannel === "undefined") return null;
  canal = new BroadcastChannel(NOMBRE_CANAL_SESION);
  // En Node el canal mantendría vivo el proceso; en el navegador no existe.
  (canal as unknown as { unref?: () => void }).unref?.();
  return canal;
}

export function validarEventoSesion(dato: unknown): EventoSesion | null {
  if (typeof dato !== "object" || dato === null) return null;
  const { tipo, tabId, ts } = dato as Record<string, unknown>;
  if (tipo !== "login" && tipo !== "logout") return null;
  if (typeof tabId !== "string" || tabId.length === 0) return null;
  if (typeof ts !== "number" || !Number.isFinite(ts)) return null;
  return { tipo, tabId, ts };
}

export function publicarEventoSesion(tipo: TipoEventoSesion): void {
  const destino = obtenerCanal();
  if (!destino) return;
  const evento: EventoSesion = { tipo, tabId: tabIdActual, ts: Date.now() };
  destino.postMessage(evento);
}

export function suscribirEventosSesion(
  manejador: (evento: EventoSesion) => void,
): () => void {
  const origen = obtenerCanal();
  if (!origen) return () => {};

  const escuchar = (mensaje: MessageEvent) => {
    const evento = validarEventoSesion(mensaje.data);
    if (!evento) return;
    if (evento.tabId === tabIdActual) return;
    manejador(evento);
  };

  origen.addEventListener("message", escuchar);
  return () => {
    origen.removeEventListener("message", escuchar);
  };
}
