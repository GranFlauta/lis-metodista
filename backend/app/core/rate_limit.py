"""
Límite de intentos en memoria para endpoints de autenticación (Fase 3).

Diseño deliberadamente mínimo y sin dependencias externas:
- Ventana deslizante por IP sobre una cola de marcas de tiempo monotónicas.
- Estado en memoria del proceso. Es válido para un solo proceso; si la API se
  ejecuta con varios workers o réplicas, cada proceso aplica su propio límite.
- La IP sale del peer de la conexión. X-Forwarded-For sólo se usa cuando
  TRUST_PROXY_HEADERS=true, porque de lo contrario el cliente podría falsearla.
- El bloqueo por cuenta existente en el login se conserva: este límite es una
  capa adicional por IP antes de autenticar.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque

from fastapi import Request

from app.api.deps import obtener_ip_cliente
from app.core.config import settings
from app.core.errors import DemasiadasPeticionesError


class LimitadorDeslizante:
    """Ventana deslizante de intentos por clave (IP) para un único proceso."""

    def __init__(self, nombre: str) -> None:
        self.nombre = nombre
        self._eventos: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def reiniciar(self) -> None:
        """Vacía el estado; útil para pruebas y reinicios controlados."""
        with self._lock:
            self._eventos.clear()

    def consumir(self, clave: str, limite: int, ventana_segundos: int) -> int | None:
        """
        Registra un intento y devuelve None si está permitido.

        Si se excede el límite devuelve los segundos que faltan para que la
        ventana libere el intento más antiguo (mínimo 1 para Retry-After).
        """
        ahora = time.monotonic()
        with self._lock:
            cola = self._eventos.setdefault(clave, deque())
            limite_inferior = ahora - ventana_segundos
            while cola and cola[0] <= limite_inferior:
                cola.popleft()

            if len(cola) >= limite:
                return max(1, math.ceil(cola[0] + ventana_segundos - ahora))

            cola.append(ahora)
            return None


limitador_login = LimitadorDeslizante("login")
limitador_renovar = LimitadorDeslizante("renovar")


def reiniciar_limitadores() -> None:
    """Reinicia ambos limitadores (usado por pruebas)."""
    limitador_login.reiniciar()
    limitador_renovar.reiniciar()


def _verificar(limitador: LimitadorDeslizante, request: Request, limite: int) -> None:
    if not settings.rate_limit_enabled:
        return
    ip = obtener_ip_cliente(request) or "desconocida"
    retry_after = limitador.consumir(
        clave=ip,
        limite=limite,
        ventana_segundos=settings.auth_rate_window_seconds,
    )
    if retry_after is not None:
        raise DemasiadasPeticionesError(retry_after=retry_after)


def limitar_login(request: Request) -> None:
    """Dependencia de FastAPI: 10 intentos/min por IP por defecto."""
    _verificar(limitador_login, request, settings.auth_login_rate_limit)


def limitar_renovar(request: Request) -> None:
    """Dependencia de FastAPI: 30 renovaciones/min por IP por defecto."""
    _verificar(limitador_renovar, request, settings.auth_renovar_rate_limit)
