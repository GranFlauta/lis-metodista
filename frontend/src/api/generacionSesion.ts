/**
 * Generación de sesión del cliente LIS.
 *
 * Cada login explícito, logout explícito o cierre forzado incrementa la
 * generación. Las respuestas asíncronas (refresh, reintentos) capturan la
 * generación al iniciar y deben descartarse si la generación cambió, para no
 * aplicar un token de una sesión anterior sobre la identidad actual.
 *
 * Sin almacenamiento persistente: el valor vive sólo en memoria.
 */

let generacionActual = 0;

export function obtenerGeneracionSesion(): number {
  return generacionActual;
}

export function avanzarGeneracionSesion(): number {
  generacionActual += 1;
  return generacionActual;
}

export function generacionSesionVigente(generacion: number): boolean {
  return Number.isInteger(generacion) && generacion === generacionActual;
}
