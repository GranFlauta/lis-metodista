/**
 * Composición de la URL del API (Fase 4).
 *
 * En el despliegue on-premise el frontend y el API comparten origen y el
 * endpoint relativo `/api/...` funciona tal cual. En staging el frontend
 * puede publicarse aparte y VITE_API_BASE_URL aporta el origen del API.
 * La función es pura para poder probarla con `node --test`.
 */
export function componerUrlApi(endpoint: string, base: string | undefined): string {
  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(endpoint)) {
    return endpoint;
  }
  const origen = (base ?? "").trim().replace(/\/+$/, "");
  const ruta = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
  return `${origen}${ruta}`;
}
