"""Escritura y lectura de parametros.json."""

import json
import os
from datetime import datetime, timezone


def escribir_parametros(
    parametros: dict, ruta: str, indent: int = 2,
) -> str:
    """Escribe el diccionario de parametros como JSON."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(parametros, f, indent=indent, ensure_ascii=False)
    return ruta


def leer_parametros(ruta: str) -> dict:
    """Lee parametros.json y devuelve el diccionario."""
    with open(ruta, 'r', encoding='utf-8') as f:
        return json.load(f)
