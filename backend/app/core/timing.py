"""Mediciones de latencia por petición sin datos clínicos ni identificadores."""
from __future__ import annotations

from time import perf_counter
from typing import Any


def iniciar_medicion() -> float:
    return perf_counter()


def registrar_duracion(request: Any, nombre: str, inicio: float) -> float:
    """Acumula una fase segura para exponerla mediante ``Server-Timing``."""
    duracion_ms = (perf_counter() - inicio) * 1000
    mediciones = getattr(request.state, "server_timings", None)
    if mediciones is None:
        mediciones = {}
        request.state.server_timings = mediciones
    mediciones[nombre] = mediciones.get(nombre, 0.0) + duracion_ms
    return duracion_ms


def construir_server_timing(request: Any, total_ms: float) -> str:
    mediciones = getattr(request.state, "server_timings", {})
    partes = [f"{nombre};dur={duracion:.1f}" for nombre, duracion in mediciones.items()]
    partes.append(f"total;dur={total_ms:.1f}")
    return ", ".join(partes)
