"""condiciones_d31.py — condiciones para que el CN de C3 deje de ser provisional (R4-C3-6, decisión 31).

docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (decisión 31, Ingeniería BIAR, 2026-12-07). Tabla gobernada
07_TOOLBOX/datos_gobernados/HF_CN_CONDICIONES_D31.json (con sha256_contenido):

  (a) cobertura principal o de respaldo admisible   → se evalúa en cada corrida desde HF_FUENTES_CN
  (b) sensibilidad ARC I / II / III de Qp en C4      → registro: cumplida / pendiente / no_disponible
  (c) validación de Qp con caudales observados       → registro
  (d) contraste con el componente de hidrología del POMCA → registro; "no_disponible" cuenta como
      cumplida SOLO si Ingeniería BIAR lo acepta en `aceptacion_no_disponible` (decisión, fecha, responsable)

El CN de C3 es "admisible" solo si se cumplen las cuatro; si no, "provisional", con la lista de las
condiciones que faltan. Lo usan hf_geo.producir_cn (estado de cn.json) y hidroflow_cli.py (--cn-c3).
`proxy/cn_origen.cjs` repite la evaluación de (b)-(d) y la de (a) desde los archivos que verifica por SHA-256.

Uso: python -m hf_geo.condiciones_d31 [--cobertura-id cobertura_amva_2022_2023]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from hf_geo import catalogo_cn as cc

IDENTIFICADOR = "HF_CN_CONDICIONES_D31"
RUTA_CONDICIONES = cc.DIR_DATOS / f"{IDENTIFICADOR}.json"
IDS = ("a", "b", "c", "d")
ESTADOS = ("cumplida", "pendiente", "no_disponible")
RX_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class CondicionesD31Error(ValueError):
    """HF_CN_CONDICIONES_D31.json no válido (estructura, estados, evidencia o sha256_contenido)."""


def _texto(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validar(doc: dict) -> None:
    conds = doc.get("condiciones")
    if not isinstance(conds, list) or tuple(c.get("id") for c in conds) != IDS:
        raise CondicionesD31Error(f"condiciones: se esperaban los ids {IDS} en ese orden")
    if (doc.get("decision") or {}).get("numero") != 31:
        raise CondicionesD31Error("decision.numero debe ser 31")
    for c in conds:
        cid = c["id"]
        if not _texto(c.get("descripcion")):
            raise CondicionesD31Error(f"({cid}): falta descripcion")
        if cid == "a":
            if c.get("evaluacion") != "automatica" or c.get("estado") is not None:
                raise CondicionesD31Error("(a): se evalúa automáticamente desde HF_FUENTES_CN "
                                          "(evaluacion 'automatica', estado null)")
            if not c.get("coberturas_validas") or not all(_texto(x) for x in c["coberturas_validas"]):
                raise CondicionesD31Error("(a): coberturas_validas vacía")
            continue
        if c.get("evaluacion") != "registro":
            raise CondicionesD31Error(f"({cid}): evaluacion debe ser 'registro'")
        if c.get("estado") not in ESTADOS:
            raise CondicionesD31Error(f"({cid}): estado {c.get('estado')!r} no válido {ESTADOS}")
        if not (_texto(c.get("fecha")) and RX_FECHA.match(c["fecha"])):
            raise CondicionesD31Error(f"({cid}): fecha {c.get('fecha')!r} no es AAAA-MM-DD")
        if c["estado"] == "cumplida" and not _texto(c.get("evidencia")):
            raise CondicionesD31Error(f"({cid}): cumplida sin evidencia (ruta o commit)")
        ac = c.get("aceptacion_no_disponible")
        if ac is not None:
            if cid != "d":
                raise CondicionesD31Error(f"({cid}): solo (d) admite aceptacion_no_disponible")
            if not (isinstance(ac, dict) and all(_texto(ac.get(k)) for k in ("decision", "fecha", "responsable"))
                    and RX_FECHA.match(ac["fecha"])):
                raise CondicionesD31Error("(d): aceptacion_no_disponible necesita decision, fecha (AAAA-MM-DD) "
                                          "y responsable")


def cargar(ruta: Path | str = RUTA_CONDICIONES) -> dict:
    doc = cc._leer_json(Path(ruta), IDENTIFICADOR, CondicionesD31Error)
    validar(doc)
    return doc


def _cumple_registro(c: dict) -> tuple[bool, str]:
    if c["estado"] == "cumplida":
        return True, ""
    if c["id"] == "d" and c["estado"] == "no_disponible" and c.get("aceptacion_no_disponible"):
        return True, ""
    if c["id"] == "d" and c["estado"] == "no_disponible":
        return False, "no_disponible sin aceptación registrada por Ingeniería BIAR"
    return False, c["estado"]


def evaluar(doc: dict, fuentes: dict, cobertura_id: str) -> dict:
    """Estado del CN de C3 por la decisión 31 y condiciones que faltan."""
    out = []
    for c in doc["condiciones"]:
        r = {"id": c["id"], "clave": c["clave"], "descripcion": c["descripcion"]}
        if c["id"] == "a":
            if cobertura_id not in c["coberturas_validas"]:
                ok, motivo = False, f"la cobertura {cobertura_id!r} no es una de {c['coberturas_validas']}"
            else:
                f = cc.fuente(fuentes, cobertura_id)
                ok = bool(f["admisible"]) and f["rol"] in ("principal", "respaldo")
                motivo = "" if ok else (f"cobertura {cobertura_id!r} no admisible ({f['estado']}): "
                                        + "; ".join(f["motivos_no_admisible"]) + " (decisión 7)")
            r.update(estado="cumplida" if ok else "pendiente",
                     evidencia=f"HF_FUENTES_CN v{fuentes['version']} ({cobertura_id})",
                     fecha=fuentes.get("fecha"), evaluacion="automatica")
        else:
            ok, motivo = _cumple_registro(c)
            r.update(estado=c["estado"], evidencia=c.get("evidencia"), fecha=c["fecha"], evaluacion="registro")
            if c["id"] == "d":
                r["aceptacion_no_disponible"] = c.get("aceptacion_no_disponible")
        r["cumple"] = ok
        r["motivo"] = motivo or None
        out.append(r)
    faltan = [r for r in out if not r["cumple"]]
    return {
        "estado": "provisional" if faltan else "admisible",
        "condiciones": out,
        "faltantes": [r["id"] for r in faltan],
        "motivos": [f"decisión 31 ({r['id']}) {r['descripcion']}: {r['motivo']}" for r in faltan],
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m hf_geo.condiciones_d31", description=__doc__.splitlines()[0])
    p.add_argument("--cobertura-id", default="cobertura_amva_2022_2023")
    a = p.parse_args(argv)
    try:
        doc = cargar()
        ev = evaluar(doc, cc.cargar_fuentes(), a.cobertura_id)
    except (CondicionesD31Error, cc.FuentesCNError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{RUTA_CONDICIONES.name} v{doc['version']} · sha256_contenido {doc['sha256_contenido']}")
    for r in ev["condiciones"]:
        print(f"  ({r['id']}) {r['estado']:13s} {'✓' if r['cumple'] else '✗'} {r['descripcion']}")
    print(f"CN de C3: {ev['estado']}" + (f" (faltan {', '.join(ev['faltantes'])})" if ev["faltantes"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
