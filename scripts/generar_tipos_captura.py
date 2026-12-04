#!/usr/bin/env python3
"""Genera el DTO TypeScript de captura desde el OpenAPI local de FastAPI.

No publica el esquema ni consulta la red. ``--check`` falla si el archivo
versionado dejó de representar el contrato backend.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


RAIZ = Path(__file__).resolve().parents[1]
BACKEND = RAIZ / "backend" if (RAIZ / "backend/app").is_dir() else RAIZ
SALIDA_PREDETERMINADA = RAIZ / "frontend/src/api/generated/captura.ts"
RAICES = ("CapturaOrdenResponse",)
IDENTIFICADOR = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")


def _nombre_referencia(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def _referencias(nodo: Any) -> set[str]:
    encontrados: set[str] = set()
    if isinstance(nodo, dict):
        ref = nodo.get("$ref")
        if isinstance(ref, str):
            encontrados.add(_nombre_referencia(ref))
        for valor in nodo.values():
            encontrados.update(_referencias(valor))
    elif isinstance(nodo, list):
        for valor in nodo:
            encontrados.update(_referencias(valor))
    return encontrados


def _esquemas_alcanzables(componentes: dict[str, Any]) -> dict[str, Any]:
    pendientes = list(RAICES)
    nombres: set[str] = set()
    while pendientes:
        nombre = pendientes.pop()
        if nombre in nombres:
            continue
        if nombre not in componentes:
            raise RuntimeError(f"OpenAPI no contiene el esquema requerido {nombre}.")
        nombres.add(nombre)
        pendientes.extend(_referencias(componentes[nombre]) - nombres)
    return {nombre: componentes[nombre] for nombre in sorted(nombres)}


def _literal(valor: Any) -> str:
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return json.dumps(valor, ensure_ascii=False)


def _propiedad(nombre: str) -> str:
    return nombre if IDENTIFICADOR.fullmatch(nombre) else json.dumps(nombre, ensure_ascii=False)


def _tipo(schema: dict[str, Any]) -> str:
    if "$ref" in schema:
        return _nombre_referencia(schema["$ref"])
    if "const" in schema:
        return _literal(schema["const"])
    if "enum" in schema:
        return " | ".join(_literal(valor) for valor in schema["enum"])
    if "anyOf" in schema or "oneOf" in schema:
        opciones = schema.get("anyOf", schema.get("oneOf", []))
        tipos = list(dict.fromkeys(_tipo(opcion) for opcion in opciones))
        return " | ".join(tipos)
    if "allOf" in schema:
        return " & ".join(_tipo(opcion) for opcion in schema["allOf"])

    tipo = schema.get("type")
    if isinstance(tipo, list):
        return " | ".join(_tipo({**schema, "type": item}) for item in tipo)
    if tipo == "string":
        return "string"
    if tipo in ("integer", "number"):
        return "number"
    if tipo == "boolean":
        return "boolean"
    if tipo == "null":
        return "null"
    if tipo == "array":
        elemento = _tipo(schema.get("items", {}))
        return f"Array<{elemento}>"
    if tipo == "object" or "properties" in schema or "additionalProperties" in schema:
        propiedades = schema.get("properties", {})
        requeridas = set(schema.get("required", []))
        if propiedades:
            campos = []
            for nombre, subschema in propiedades.items():
                opcional = "" if nombre in requeridas else "?"
                campos.append(f"{_propiedad(nombre)}{opcional}: {_tipo(subschema)};")
            return "{ " + " ".join(campos) + " }"
        adicionales = schema.get("additionalProperties")
        if isinstance(adicionales, dict):
            return f"Record<string, {_tipo(adicionales)}>"
        return "Record<string, unknown>"
    return "unknown"


def _declaracion(nombre: str, schema: dict[str, Any]) -> str:
    propiedades = schema.get("properties", {})
    if (schema.get("type") == "object" or propiedades) and "allOf" not in schema:
        requeridas = set(schema.get("required", []))
        lineas = [f"export interface {nombre} {{"]
        for propiedad, subschema in propiedades.items():
            opcional = "" if propiedad in requeridas else "?"
            lineas.append(f"  {_propiedad(propiedad)}{opcional}: {_tipo(subschema)};")
        lineas.append("}")
        return "\n".join(lineas)
    return f"export type {nombre} = {_tipo(schema)};"


def generar() -> str:
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    from app.main import app

    componentes = app.openapi().get("components", {}).get("schemas", {})
    esquemas = _esquemas_alcanzables(componentes)
    canonico = json.dumps(esquemas, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    huella = hashlib.sha256(canonico.encode("utf-8")).hexdigest()
    declaraciones = "\n\n".join(_declaracion(nombre, esquema) for nombre, esquema in esquemas.items())
    return (
        "// Archivo generado por scripts/generar_tipos_captura.py. No editar a mano.\n"
        f"// openapi-captura-sha256: {huella}\n\n"
        f"{declaraciones}\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="No escribe; falla si el archivo está desactualizado.")
    parser.add_argument("--output", type=Path, default=SALIDA_PREDETERMINADA)
    args = parser.parse_args()
    contenido = generar()
    salida = args.output.resolve()
    if args.check:
        existente = salida.read_text(encoding="utf-8") if salida.exists() else None
        if existente != contenido:
            print(f"Contrato TypeScript desactualizado: {salida}", file=sys.stderr)
            return 1
        print(f"Contrato TypeScript vigente: {salida}")
        return 0
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(contenido, encoding="utf-8")
    print(f"Contrato TypeScript generado: {salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
