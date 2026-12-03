from urllib.parse import urlsplit
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import auth, catalogo, estadisticas, informes, ordenes, pacientes, resultados, usuarios
from app.api import consulta, trazabilidad
from app.core.config import docs_enabled_for_mode, settings
from app.core.errors import register_error_handlers
from app.core.timing import construir_server_timing

docs_enabled = docs_enabled_for_mode(settings.enable_docs, settings.modo_produccion)
METODOS_CON_ORIGEN = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def origen_coincide_con_host(origen: str, host: str) -> bool:
    """
    Verifica el mismo origen efectivo comparando host:puerto.
    El esquema no se compara porque Caddy termina TLS antes del backend.
    """
    if not origen or not host:
        return False
    try:
        return urlsplit(origen).netloc.lower() == host.strip().lower()
    except ValueError:
        return False


app = FastAPI(
    title="LIS Laboratorio Clínico",
    version="0.1.0",
    docs_url="/docs" if docs_enabled else None,
    redoc_url=None,
    openapi_url="/openapi.json" if docs_enabled else None,
)

register_error_handlers(app)


@app.middleware("http")
async def rechazar_origen_externo(request: Request, call_next):
    """
    Frontera CSRF para métodos mutantes: un navegador sólo puede escribir
    desde el mismo host que sirve la API. Los clientes sin Origin no son
    navegadores y conservan el contrato de API.
    """
    if request.method in METODOS_CON_ORIGEN:
        origen = request.headers.get("origin")
        if origen and not origen_coincide_con_host(origen, request.headers.get("host", "")):
            respuesta = JSONResponse(
                status_code=403,
                content={"codigo": "PROHIBIDO", "mensaje": "Origen de la petición no permitido."},
            )
            if request.url.path.startswith("/api/auth/"):
                respuesta.headers["Cache-Control"] = "no-store"
            return respuesta
    return await call_next(request)


@app.middleware("http")
async def agregar_mediciones(request: Request, call_next):
    inicio = perf_counter()
    response = await call_next(request)
    response.headers["Server-Timing"] = construir_server_timing(
        request, (perf_counter() - inicio) * 1000,
    )
    return response


@app.middleware("http")
async def encabezados_seguridad_api(request: Request, call_next):
    """
    Fase 3: cabeceras de seguridad acotadas a /api/*.

    Se declara después de los otros middleware para quedar en la capa externa y
    cubrir también los rechazos de origen y las respuestas de error 4xx/5xx
    generadas por los manejadores de la API. /health queda fuera del alcance.
    """
    response = await call_next(request)
    path = request.url.path
    if path == "/api" or path.startswith("/api/"):
        # Contrato Fase 3: ninguna respuesta de la API se almacena en caché.
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/health", include_in_schema=False)
@app.get("/api/health")
def health() -> dict:
    """Vitalidad del proceso; no certifica conectividad ni revisión de la BD."""
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(auth.admin_config_router)
app.include_router(usuarios.router)
app.include_router(catalogo.router)
app.include_router(pacientes.router)
app.include_router(ordenes.router)
app.include_router(resultados.router)
app.include_router(informes.router)
app.include_router(estadisticas.router)
app.include_router(consulta.router)
app.include_router(trazabilidad.router)
