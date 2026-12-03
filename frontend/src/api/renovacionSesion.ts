/**
 * Cálculo del instante de renovación del access token.
 *
 * La Fase 2B renueva al ~50% de `expires_in`, no al final, para que el token
 * siga vigente mientras se envía la solicitud. Es una función pura para poder
 * verificarla sin navegador.
 */
export function calcularRetrasoRenovacionMs(expiresInSeg: number): number | null {
  if (!Number.isFinite(expiresInSeg) || expiresInSeg <= 0) return null;
  return Math.max(1000, Math.floor(expiresInSeg * 500));
}

export function calcularRetrasoReintentoRenovacionMs(): number {
  return 30_000;
}
