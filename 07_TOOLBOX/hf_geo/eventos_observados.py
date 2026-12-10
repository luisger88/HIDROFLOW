"""eventos_observados.py — eventos de caudal observado para la condición (c) de la decisión 31 (R4-C3-7).

Archivo gobernado 07_TOOLBOX/datos_gobernados/HF_EVENTOS_QP_OBSERVADOS.json (con sha256_contenido). Cada evento
se asocia a una cuenca de HidroFlow por el SHA-256 de su cuenca.geojson (`cuenca_sha256`). Hoy no hay eventos.
SIATA está permitido para validar eventos (OT-0022 a OT-0030), no para justificar caudales de diseño.

Los criterios de aceptación de la validación están en HF_CN_CONDICIONES_D31.json v2.1 (decisión 44, R4-C3-9) y
los aplica hf_geo.condiciones_d31.evaluar_c. Además del esquema de abajo, la decisión 44 exige a cada evento la
banda de la curva nivel-caudal (qp_observado_min/max_milesimas_m3s), la simulación del motor con lluvia observada
y ARC antecedente calculada (simulacion) y, si no se separa por 2·Tc, el retorno a flujo base (separacion).
Diagnóstico de datos SIATA de R4-C3-9: hoy no hay caudal ni curva nivel-caudal publicados (§7.10).

Uso: python -m hf_geo.eventos_observados
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from hf_geo import catalogo_cn as cc

IDENTIFICADOR = "HF_EVENTOS_QP_OBSERVADOS"
RUTA_EVENTOS = cc.DIR_DATOS / f"{IDENTIFICADOR}.json"
RX_SHA = re.compile(r"^[0-9a-f]{64}$")
RX_FECHA_HORA = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")
CAMPOS_TEXTO = ("id", "estacion", "fuente", "ot", "metodo_caudal", "lluvia", "archivo")


class EventosError(ValueError):
    """HF_EVENTOS_QP_OBSERVADOS.json no válido (estructura, evento incompleto o sha256_contenido)."""


def _texto(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validar_evento(e: dict) -> None:
    eid = e.get("id", "?")
    for k in CAMPOS_TEXTO:
        if not _texto(e.get(k)):
            raise EventosError(f"evento {eid}: falta {k}")
    for k in ("cuenca_sha256", "sha256"):
        if not RX_SHA.match(str(e.get(k, ""))):
            raise EventosError(f"evento {eid}: {k} no es un SHA-256")
    for k in ("inicio", "fin"):
        if not RX_FECHA_HORA.match(str(e.get(k, ""))):
            raise EventosError(f"evento {eid}: {k} {e.get(k)!r} no es AAAA-MM-DDTHH:MM")
    if e["fin"] <= e["inicio"]:
        raise EventosError(f"evento {eid}: fin no es posterior a inicio")
    q = e.get("qp_observado_milesimas_m3s")
    if not (isinstance(q, int) and not isinstance(q, bool) and q > 0):
        raise EventosError(f"evento {eid}: qp_observado_milesimas_m3s debe ser un entero > 0")


def validar(doc: dict) -> None:
    if not isinstance(doc.get("esquema_evento"), dict):
        raise EventosError("falta esquema_evento")
    ev = doc.get("eventos")
    if not isinstance(ev, list):
        raise EventosError("eventos debe ser una lista")
    ids = [e.get("id") for e in ev]
    if len(set(ids)) != len(ids):
        raise EventosError("ids de eventos repetidos")
    for e in ev:
        validar_evento(e)


def cargar(ruta: Path | str = RUTA_EVENTOS) -> dict:
    doc = cc._leer_json(Path(ruta), IDENTIFICADOR, EventosError)
    validar(doc)
    return doc


def eventos_de(doc: dict, cuenca_sha256: str | None) -> list[dict]:
    return [e for e in doc["eventos"] if cuenca_sha256 and e["cuenca_sha256"] == cuenca_sha256]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m hf_geo.eventos_observados", description=__doc__.splitlines()[0])
    p.parse_args(argv)
    try:
        doc = cargar()
    except EventosError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{RUTA_EVENTOS.name} v{doc['version']} · {len(doc['eventos'])} eventos · "
          f"sha256_contenido {doc['sha256_contenido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
