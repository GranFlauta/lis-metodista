from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import auth, catalogo, estadisticas, informes, ordenes, pacientes, resultados, usuarios
from app.api import consulta, trazabilidad
from app.core.config import docs_enabled_for_mode, settings
from app.core.errors import register_error_handlers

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


@app.get("/api/health")
def health() -> dict:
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
