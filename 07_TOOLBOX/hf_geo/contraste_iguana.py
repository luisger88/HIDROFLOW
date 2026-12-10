"""contraste_iguana.py — contraste de La Iguaná con la nube de estimaciones publicadas (R4-C3-8).

docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (decisiones 45, 46 y 47) y §7.9. Dato gobernado:
07_TOOLBOX/datos_gobernados/HF_CONTRASTE_IGUANA.json (build_contraste_iguana.py, byte a byte desde los PDF).

  Decisión 45 — contraste con la nube completa: para cada Tr de HidroFlow, el percentil en la nube (rango medio:
      100·(n_menores + n_iguales/2)/n) y aviso si cae fuera del rango SCS-comparable (series con
      `scs_comparable`). Contraste NO es validación: la validación es la condición (c) con eventos observados.
  Decisión 46 — dos caudales separados:
      · estimación central: el Qp de HidroFlow (SCS con CN gobernado); es el que valida la condición (c).
      · caudal de diseño normativo: envolvente (máximo por Tr) SOLO de los métodos que el motor calcula con
        entradas gobernadas × factor del §3.6.2 según el nivel. La nube de terceros nunca entra (decisión 32: el
        motor calcula, no hereda cifras); es solo contraste (decisión 45). El nivel lo calcula el motor con los
        años de registro de caudal de la cuenca (0-9 → I; 10-25 → II; > 25 → III). Regla literal: nivel I ×1
        solo si los métodos del motor cubren ≥ 2 naturalezas distintas (catálogo gobernado) Y hay sensibilidad
        de parámetros registrada; si falta cualquiera, ×2. Nivel II ×1,5; nivel III ×1. Hoy el motor calcula una
        sola naturaleza (hidrograma sintético SCS) → nivel I ×2.
  Decisión 47 — árbol de subcuencas de la corrida 3 (tabla 2.15 anidada): hojas, restos de microcuenca
      ("Intermedia" de la figura 2.57) e intercuenca residual, con cierre de área.

Uso: python -m hf_geo.contraste_iguana [--tormenta tormenta_diseno.json] [--cuenca-sha256 SHA]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from hf_geo import catalogo_cn as cc
from hf_geo import eventos_observados as eo

IDENTIFICADOR = "HF_CONTRASTE_IGUANA"
RUTA = cc.DIR_DATOS / f"{IDENTIFICADOR}.json"
NATURALEZAS_SERIE = ("estimación central", "envolvente", "mayorado", "regional")
NATURALEZA_HIDROFLOW = "hidrograma_sintetico"
NIVELES = ("I", "II", "III")
TOL_CIERRE_AREA = 0.005   # ±0,5 % (decisión 47)


class ContrasteIguanaError(ValueError):
    """HF_CONTRASTE_IGUANA.json no válido o entrada del contraste no válida."""


def _entero(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def tr_txt(tr) -> str:
    return f"{float(tr):g}"


# ---------------------------------------------------------------------------------------------
# Dato gobernado

def validar(doc: dict) -> None:
    cat = (doc.get("catalogo_naturalezas") or {}).get("naturalezas") or {}
    if "no_declarada" not in cat or len(cat) < 3:
        raise ContrasteIguanaError("catalogo_naturalezas incompleto")
    ids = set()
    for s in doc.get("nube") or []:
        sid = s.get("id")
        if sid in ids:
            raise ContrasteIguanaError(f"serie repetida: {sid}")
        ids.add(sid)
        for k in ("documento", "tabla", "pagina", "metodo", "cn", "ia", "tormenta", "area", "tc"):
            if not isinstance(s.get(k), str) or not s[k].strip():
                raise ContrasteIguanaError(f"{sid}: falta {k} (si la fuente no lo declara, 'no declarado en la fuente')")
        if s.get("naturaleza_metodo") not in cat:
            raise ContrasteIguanaError(f"{sid}: naturaleza_metodo {s.get('naturaleza_metodo')!r} fuera del catálogo")
        if s.get("naturaleza") not in NATURALEZAS_SERIE:
            raise ContrasteIguanaError(f"{sid}: naturaleza {s.get('naturaleza')!r} no es una de {NATURALEZAS_SERIE}")
        if s.get("nivel_piom") not in NIVELES:
            raise ContrasteIguanaError(f"{sid}: nivel_piom no válido")
        q, trs = s.get("q_centesimas_m3s"), s.get("tr")
        if not (isinstance(trs, list) and isinstance(q, list) and len(q) == len(trs) and q
                and all(_entero(x) and x > 0 for x in q)):
            raise ContrasteIguanaError(f"{sid}: tr / q_centesimas_m3s no válidos")
        if s["naturaleza"] == "mayorado" and s["scs_comparable"]:
            raise ContrasteIguanaError(f"{sid}: un caudal mayorado no es SCS-comparable")
    if not ids:
        raise ContrasteIguanaError("nube vacía")
    niveles = (doc.get("regla_piom_362") or {}).get("niveles") or []
    if [n.get("nivel") for n in niveles] != list(NIVELES):
        raise ContrasteIguanaError("regla_piom_362.niveles debe tener I, II y III en orden")
    for n in niveles:
        if not (_entero(n.get("factor_seguridad_centesimas")) and n.get("cita")):
            raise ContrasteIguanaError(f"nivel {n.get('nivel')}: factor o cita faltante")
    for s in doc.get("subcuencas") or []:
        if s.get("cn") is None and not s.get("cn_motivo_null"):
            raise ContrasteIguanaError(f"{s.get('nombre')}: CN null sin motivo")


def cargar(ruta: Path | str = RUTA) -> dict:
    doc = cc._leer_json(Path(ruta), IDENTIFICADOR, ContrasteIguanaError)
    validar(doc)
    return doc


def valores_en_tr(doc: dict, tr, filtro=None) -> list[tuple[str, float]]:
    t = tr_txt(tr)
    out = []
    for s in doc["nube"]:
        if filtro is not None and not filtro(s):
            continue
        for x, q in zip(s["tr"], s["q_centesimas_m3s"]):
            if tr_txt(x) == t:
                out.append((s["id"], q / 100))
    return out


# ---------------------------------------------------------------------------------------------
# Decisión 45

def percentil(valores: list[float], q: float) -> float:
    n = len(valores)
    menores = sum(1 for v in valores if v < q)
    iguales = sum(1 for v in valores if v == q)
    return 100.0 * (menores + 0.5 * iguales) / n


def contraste_nube(doc: dict, qp_diseno: list[dict]) -> dict:
    """`qp_diseno`: [{"Tr", "Qp_m3s"}] (tormenta_diseno.json → qp_diseno). Contraste, no validación."""
    filas, avisos = [], []
    for r in qp_diseno:
        tr, qh = r["Tr"], float(r["Qp_m3s"])
        nube = valores_en_tr(doc, tr)
        scs = [v for _, v in valores_en_tr(doc, tr, lambda s: s["scs_comparable"])]
        if not nube:
            filas.append({"tr": tr_txt(tr), "q_hidroflow_m3s": round(qh, 2), "n_nube": 0, "percentil": None,
                          "rango_scs_comparable_m3s": None, "fuera_rango_scs": None})
            avisos.append(f"Tr {tr_txt(tr)}: sin valores en la nube")
            continue
        vals = [v for _, v in nube]
        p = percentil(vals, qh)
        rango = [min(scs), max(scs)] if scs else None
        fuera = None if rango is None else (qh < rango[0] or qh > rango[1])
        filas.append({"tr": tr_txt(tr), "q_hidroflow_m3s": round(qh, 2), "n_nube": len(vals),
                      "percentil": round(p, 1), "nube_min_m3s": min(vals), "nube_max_m3s": max(vals),
                      "rango_scs_comparable_m3s": rango, "n_scs_comparable": len(scs), "fuera_rango_scs": fuera})
        if rango is None:
            avisos.append(f"Tr {tr_txt(tr)}: sin series SCS-comparables en la nube")
        elif fuera:
            avisos.append(f"Tr {tr_txt(tr)}: Q HidroFlow {qh:.2f} m³/s fuera del rango SCS-comparable "
                          f"{rango[0]:.2f}-{rango[1]:.2f} m³/s (percentil {p:.1f} de la nube)")
    return {"decision": 45, "naturaleza_del_resultado": "contraste (no validación)", "filas": filas,
            "avisos": avisos,
            "definicion_percentil": "rango medio: 100·(n_menores + n_iguales/2)/n sobre la nube completa del Tr",
            "definicion_scs_comparable": "series con scs_comparable (pérdidas SCS-CN con tormenta de diseño)"}


# ---------------------------------------------------------------------------------------------
# Decisión 46

def anios_registro(eventos: dict, cuenca_sha256: str | None) -> int:
    """Años distintos con caudal observado registrado para la cuenca (HF_EVENTOS_QP_OBSERVADOS)."""
    return len({e["inicio"][:4] for e in eo.eventos_de(eventos, cuenca_sha256)})


def nivel_por_registros(doc: dict, anios: int) -> dict:
    if not (_entero(anios) and anios >= 0):
        raise ContrasteIguanaError(f"años de registro no válidos: {anios!r}")
    for n in doc["regla_piom_362"]["niveles"]:
        hi = n["anios_max_excl"]
        if anios >= n["anios_min"] and (hi is None or anios < hi):
            return n
    raise ContrasteIguanaError(f"sin nivel para {anios} años")  # pragma: no cover


def metodos_motor_scs(qp_central: list[dict]) -> list[dict]:
    """Único método que hoy calcula el motor con entradas gobernadas: SCS-CN con HU sintético (tormenta_diseno.json
    → qp_diseno). Cuando el motor calcule otro método (racional, regionalización) con fuentes gobernadas, se añade
    aquí como otra entrada con su naturaleza del catálogo."""
    return [{"id": "hidroflow_scs_cn", "metodo": "SCS-CN con hidrograma unitario sintético (motor HidroFlow)",
             "naturaleza": NATURALEZA_HIDROFLOW, "qp": qp_central}]


def diseno_normativo(doc: dict, metodos_motor: list[dict], anios: int, sensibilidad_registrada: bool) -> dict:
    """Decisión 46 (corregida): la envolvente se forma SOLO con métodos que el motor calcula con entradas gobernadas
    (`metodos_motor`: [{"id", "metodo", "naturaleza", "qp": [{"Tr", "Qp_m3s"}]}]). La nube de terceros (PIOM,
    EAFIT, Fluvial, IT AMVA) es solo para el contraste de la decisión 45 y nunca entra aquí (decisión 32: el motor
    calcula, no hereda cifras). Del dato gobernado solo se usan el catálogo de naturalezas y la regla del §3.6.2."""
    n = nivel_por_registros(doc, anios)
    cat = doc["catalogo_naturalezas"]["naturalezas"]
    if not metodos_motor:
        raise ContrasteIguanaError("sin métodos calculados por el motor")
    ids_nube = {s["id"] for s in doc["nube"]}
    for m in metodos_motor:
        if m.get("id") in ids_nube:
            raise ContrasteIguanaError(f"{m.get('id')}: es una serie de la nube de terceros; no entra en el normativo")
        if m.get("naturaleza") not in cat or m["naturaleza"] == "no_declarada":
            raise ContrasteIguanaError(f"{m.get('id')}: naturaleza {m.get('naturaleza')!r} fuera del catálogo")
    nats = sorted({m["naturaleza"] for m in metodos_motor})
    if n["nivel"] == "I":
        multi = len(nats) >= 2 and sensibilidad_registrada
        factor = 1.0 if multi else n["factor_seguridad_centesimas"] / 100
        falta = [x for x, ok in ((f"≥ 2 naturalezas calculadas por el motor (tiene {len(nats)})", len(nats) >= 2),
                                 ("sensibilidad registrada", sensibilidad_registrada)) if not ok]
        motivo = ("envolvente del motor con ≥ 2 naturalezas distintas y sensibilidad registrada: ×1 (p. 3-75)"
                  if multi else f"nivel I sin {' ni '.join(falta)}: ×{factor:g} (p. 3-75)")
    else:
        factor = n["factor_seguridad_centesimas"] / 100
        motivo = f"nivel {n['nivel']}: ×{factor:g}"
    trs = [tr_txt(r["Tr"]) for r in metodos_motor[0]["qp"]]
    filas = []
    for t in trs:
        cand = []
        for m in metodos_motor:
            for r in m["qp"]:
                if tr_txt(r["Tr"]) == t:
                    cand.append((m["id"], float(r["Qp_m3s"])))
        sid, env = max(cand, key=lambda x: (x[1], x[0]))
        central = next(float(r["Qp_m3s"]) for r in metodos_motor[0]["qp"] if tr_txt(r["Tr"]) == t)
        filas.append({"tr": t, "estimacion_central_m3s": round(central, 2), "envolvente_m3s": round(env, 2),
                      "envolvente_metodo": sid, "n_metodos": len(cand), "factor": factor,
                      "q_diseno_normativo_m3s": round(env * factor, 2)})
    return {"decision": 46, "nivel": n["nivel"], "anios_registro_caudal": anios,
            "criterio_nivel": n["criterio_registros"], "sensibilidad_registrada": sensibilidad_registrada,
            "metodos_motor": [{"id": m["id"], "metodo": m.get("metodo"), "naturaleza": m["naturaleza"]}
                              for m in metodos_motor],
            "naturalezas_motor": nats, "naturalezas_catalogo": sorted(cat),
            "factor": factor, "motivo_factor": motivo, "cita": n["cita"],
            "regla": doc["regla_piom_362"]["niveles"][0]["condicion_factor"],
            "nube_de_terceros_en_normativo": False,
            "origen_envolvente": "solo métodos calculados por el motor con entradas gobernadas (decisiones 32 y 46); "
                                 "la nube de terceros es solo contraste (decisión 45)",
            "filas": filas,
            "nota": "la estimación central valida la condición (c); el diseño normativo no se valida, se adopta"}


def sensibilidad_en_tormenta(torm: dict) -> bool:
    """Sensibilidad de parámetros registrada en tormenta_diseno.json: ARC I/II/III y D (decisiones 34 y 41)."""
    arcs = {s.get("arc") for s in (torm.get("arc") or {}).get("sensibilidad") or []}
    return {"I", "II", "III"} <= arcs and bool(torm.get("sensibilidad_duracion"))


# ---------------------------------------------------------------------------------------------
# Decisión 47: árbol de subcuencas de la corrida 3

def arbol_subcuencas(doc: dict) -> dict:
    """Árbol anidado de la tabla 2.15. Una fila cuyo nombre es el de su microcuenca es el padre de las demás filas
    de esa microcuenca; las de "Iguaná" cuelgan de la cuenca total. Resto de cada padre = área del padre − Σ
    hijos ("Intermedia" de la figura 2.57), con los parámetros de la fila del padre (interpretación declarada).
    Residual = 50,99 − Σ primer nivel (intercuenca del cauce principal, sin dato en la fuente)."""
    subs = doc["subcuencas"]
    total = doc["cuenca_total"]["area_centesimas_km2"]
    padres = {s["microcuenca"]: s for s in subs if s["nombre"] == s["microcuenca"]}
    hojas, grupos = [], []
    primer_nivel = [s for s in subs if padres.get(s["microcuenca"]) is s or s["microcuenca"] not in padres]
    for p in primer_nivel:
        es_padre = padres.get(p["microcuenca"]) is p
        hijos = [s for s in subs if es_padre and s["microcuenca"] == p["microcuenca"] and s is not p]
        if hijos:
            resto = p["area_centesimas_km2"] - sum(h["area_centesimas_km2"] for h in hijos)
            if resto < 0:
                raise ContrasteIguanaError(f"{p['nombre']}: la suma de sus subcuencas supera su área (no anidada)")
            miembros = [dict(h, tipo="hoja") for h in hijos] + [
                dict(p, nombre=f"{p['nombre']} (resto)", area_centesimas_km2=resto, tipo="resto_microcuenca")]
        else:
            miembros = [dict(p, tipo="hoja")]
        grupos.append({"microcuenca": p["nombre"], "area_centesimas_km2": p["area_centesimas_km2"],
                       "tc_centesimas_h": p["tc_centesimas_h"], "miembros": miembros})
        hojas += miembros
    suma_primer = sum(g["area_centesimas_km2"] for g in grupos)
    residual = total - suma_primer
    if residual < 0:
        raise ContrasteIguanaError("la suma del primer nivel supera la cuenca total")
    suma_hojas = sum(h["area_centesimas_km2"] for h in hojas)
    cierre = (suma_hojas + residual) / total - 1
    return {"grupos": grupos, "hojas": hojas, "residual_centesimas_km2": residual,
            "residual_fraccion": residual / total, "total_centesimas_km2": total,
            "suma_hojas_centesimas_km2": suma_hojas, "cierre_area_rel": cierre,
            "cierre_ok": abs(cierre) <= TOL_CIERRE_AREA}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m hf_geo.contraste_iguana", description=__doc__.splitlines()[0])
    p.add_argument("--tormenta", help="tormenta_diseno.json de una corrida del motor")
    p.add_argument("--cuenca-sha256")
    a = p.parse_args(argv)
    try:
        doc = cargar()
        arb = arbol_subcuencas(doc)
        print(f"{RUTA.name} v{doc['version']} · sha256_contenido {doc['sha256_contenido']} · {len(doc['nube'])} series")
        print(f"Árbol corrida 3: {len(arb['hojas'])} hojas, residual {arb['residual_centesimas_km2'] / 100:.2f} km² "
              f"({100 * arb['residual_fraccion']:.1f} %), cierre {100 * arb['cierre_area_rel']:+.3f} %")
        if a.tormenta:
            torm = json.loads(Path(a.tormenta).read_text(encoding="utf-8"))
            print(json.dumps(contraste_nube(doc, torm["qp_diseno"]), ensure_ascii=False, indent=1))
            anios = anios_registro(eo.cargar(), a.cuenca_sha256)
            print(json.dumps(diseno_normativo(doc, metodos_motor_scs(torm["qp_diseno"]), anios,
                                              sensibilidad_en_tormenta(torm)),
                             ensure_ascii=False, indent=1))
    except (ContrasteIguanaError, eo.EventosError, OSError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
