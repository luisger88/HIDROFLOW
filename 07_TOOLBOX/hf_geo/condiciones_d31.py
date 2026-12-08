"""condiciones_d31.py — estado calculado de las condiciones de la decisión 31 (R4-C3-6; R4-C3-7, decisión 32).

docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (decisión 31: condiciones para que el CN de C3 deje de ser
provisional; decisión 32: el estado de cada condición se CALCULA, nunca se declara; la ingeniería solo fija de
antemano los criterios, versionados) y §7.8. Criterios en 07_TOOLBOX/datos_gobernados/HF_CN_CONDICIONES_D31.json
(v2.0, con sha256_contenido; sin campos de estado ni de aceptación humana):

  (a) cobertura principal o de respaldo admisible   → HF_FUENTES_CN (la cobertura del cruce de C3)
  (b) sensibilidad ARC I / II / III de Qp en C4      → tormenta_diseno.json de una corrida del motor con el CN de
      este cn.json: ARC I, II y III para los 6 Tr con la D y el Δt de diseño (decisiones 37 y 41), conversión que
      verifica HF_ARC_NEH630_T10_1. Evidencia: SHA-256 del archivo y Q2,33 / Q100 por ARC
  (c) validación de Qp con caudales observados       → HF_EVENTOS_QP_OBSERVADOS.json; hoy "pendiente: sin
      eventos registrados" (criterios de aceptación propuestos en §7.8, no adoptados)
  (d) contraste con el POMCA                         → hf_geo.contraste_pomca: si la cuenca corresponde a una
      subcuenca del POMCA, "cumplida" con la tabla Q POMCA / Q HidroFlow por Tr (advertencia si la razón sale de
      0,5-2); si se demuestra que no corresponde, "no_disponible_demostrado" con la evidencia

Estados calculados: "cumplida", "pendiente", "no_disponible_demostrado". El CN de C3 es "admisible" solo si el
estado de las cuatro está en su `cuenta_como_cumplida`. Lo usan hf_geo.producir_cn (estado de cn.json) e
hidroflow_cli.py (--cn-c3, comprobación previa sin evidencia de (b)-(d)). proxy/cn_origen.cjs repite el cálculo
con los mismos criterios y las evidencias que verifica por SHA-256.

Uso: python -m hf_geo.condiciones_d31 [--cobertura-id cobertura_amva_2022_2023]
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from hf_geo import catalogo_cn as cc
from hf_geo import contraste_pomca as cp
from hf_geo import eventos_observados as eo

IDENTIFICADOR = "HF_CN_CONDICIONES_D31"
RUTA_CONDICIONES = cc.DIR_DATOS / f"{IDENTIFICADOR}.json"
RUTA_ARC = cc.DIR_DATOS / "HF_ARC_NEH630_T10_1.json"
IDS = ("a", "b", "c", "d")
ESTADOS = ("cumplida", "pendiente", "no_disponible_demostrado")
# Decisión 32: ningún estado se declara en el archivo de criterios.
CAMPOS_PROHIBIDOS = ("estado", "fecha", "aceptacion_no_disponible")
CRITERIOS_REQUERIDOS = {
    "a": ("coberturas_validas", "roles_validos", "exige_admisible"),
    "b": ("archivo", "arcs", "arc_diseno", "trs", "duracion_origenes_diseno", "dt_origenes_diseno",
          "conversion_dato_gobernado", "cn_base_igual_a_cn_json_decimales"),
    "c": ("archivo_eventos", "clave_cuenca", "criterios_aceptacion"),
    "d": ("dato_pomca", "capa_subcuencas", "correspondencia", "razon_advertencia_max_centesimas",
          "razon_advertencia_min_centesimas"),
}
MOTIVO_C_SIN_EVENTOS = "pendiente: sin eventos registrados"


class CondicionesD31Error(ValueError):
    """HF_CN_CONDICIONES_D31.json no válido (estructura, criterios, campos de estado o sha256_contenido)."""


def _texto(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _entero(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def validar(doc: dict) -> None:
    conds = doc.get("condiciones")
    if not isinstance(conds, list) or tuple(c.get("id") for c in conds) != IDS:
        raise CondicionesD31Error(f"condiciones: se esperaban los ids {IDS} en ese orden")
    if (doc.get("decision") or {}).get("numero") != 31:
        raise CondicionesD31Error("decision.numero debe ser 31")
    if (doc.get("decision_32") or {}).get("numero") != 32:
        raise CondicionesD31Error("decision_32.numero debe ser 32 (los estados se calculan)")
    if tuple(doc.get("estados_calculados") or ()) != ESTADOS:
        raise CondicionesD31Error(f"estados_calculados debe ser {list(ESTADOS)}")
    for c in conds:
        cid = c["id"]
        if not _texto(c.get("descripcion")):
            raise CondicionesD31Error(f"({cid}): falta descripcion")
        prohibidos = [k for k in CAMPOS_PROHIBIDOS if k in c]
        if prohibidos:
            raise CondicionesD31Error(f"({cid}): el archivo solo guarda criterios; {prohibidos} no se declaran "
                                      "(decisión 32: el estado se calcula)")
        k = c.get("criterios")
        if not isinstance(k, dict) or any(x not in k for x in CRITERIOS_REQUERIDOS[cid]):
            raise CondicionesD31Error(f"({cid}): criterios incompletos (se esperan {CRITERIOS_REQUERIDOS[cid]})")
        cuenta = c.get("cuenta_como_cumplida")
        validos = ("cumplida", "no_disponible_demostrado") if cid == "d" else ("cumplida",)
        if not (isinstance(cuenta, list) and "cumplida" in cuenta and set(cuenta) <= set(validos)):
            raise CondicionesD31Error(f"({cid}): cuenta_como_cumplida {cuenta!r} no válida (permitido {list(validos)})")
    kb = criterio(doc, "b")
    if kb["arc_diseno"] not in kb["arcs"] or not kb["trs"] or not all(_texto(t) for t in kb["trs"]):
        raise CondicionesD31Error("(b): arc_diseno debe estar en arcs y trs debe ser una lista de textos")
    kc = criterio(doc, "c")
    if kc["criterios_aceptacion"] is not None:
        raise CondicionesD31Error("(c): criterios_aceptacion adoptados sin implementación de la validación "
                                  "(R4-C3-7 solo prepara la estructura; adoptarlos exige su propia unidad)")
    kd = criterio(doc, "d")
    co = kd["correspondencia"]
    for x in ("fraccion_min_cuenca_hidroflow_pct", "fraccion_min_subcuenca_pomca_pct"):
        if not (_entero(co.get(x)) and 50 <= co[x] <= 100):
            raise CondicionesD31Error(f"(d): correspondencia.{x} debe ser un entero entre 50 y 100")
    if not (_entero(kd["razon_advertencia_min_centesimas"]) and _entero(kd["razon_advertencia_max_centesimas"])
            and 0 < kd["razon_advertencia_min_centesimas"] < 100 < kd["razon_advertencia_max_centesimas"]):
        raise CondicionesD31Error("(d): razones de advertencia en centésimas enteras, mínima < 100 < máxima")


def cargar(ruta: Path | str = RUTA_CONDICIONES) -> dict:
    doc = cc._leer_json(Path(ruta), IDENTIFICADOR, CondicionesD31Error)
    validar(doc)
    return doc


def criterio(doc: dict, cid: str) -> dict:
    return next(c for c in doc["condiciones"] if c["id"] == cid)["criterios"]


criterios = criterio


def cargar_arc(ruta: Path | str = RUTA_ARC) -> dict:
    return cc._leer_json(Path(ruta), "HF_ARC_NEH630_T10_1", CondicionesD31Error)


def tr_txt(tr) -> str:
    """2.33 → '2.33', 5 → '5' (la forma de los Tr en los criterios)."""
    return f"{float(tr):g}"


# ---------------------------------------------------------------------------------------------
# Cálculo de cada condición (sin E/S: las evidencias llegan ya leídas)

def evaluar_a(k: dict, fuentes: dict, cobertura_id: str) -> tuple[str, str, dict]:
    ev = {"archivo": "HF_FUENTES_CN.json", "version": fuentes.get("version"),
          "sha256_contenido": fuentes.get("sha256_contenido"), "cobertura_id": cobertura_id}
    if cobertura_id not in k["coberturas_validas"]:
        return "pendiente", f"la cobertura {cobertura_id!r} no es una de {k['coberturas_validas']}", ev
    f = cc.fuente(fuentes, cobertura_id)
    ok = f["rol"] in k["roles_validos"] and (bool(f["admisible"]) or not k["exige_admisible"])
    ev.update(rol=f["rol"], admisible=bool(f["admisible"]), estado_fuente=f["estado"])
    if ok:
        return "cumplida", "", ev
    return "pendiente", (f"cobertura {cobertura_id!r} no admisible ({f['estado']}): "
                         + "; ".join(f["motivos_no_admisible"]) + " (decisión 7)"), ev


def evaluar_b(k: dict, tormenta: dict | None, cn_4d: float | None, arc: dict) -> tuple[str, str, dict]:
    """`tormenta`: {"archivo", "sha256", "doc"} (tormenta_diseno.json ya leído) o None."""
    if tormenta is None:
        return ("pendiente", f"sin {k['archivo']} de una corrida del motor con este CN "
                             "(hf_geo.producir_cn --tormenta)", None)
    t = tormenta["doc"]
    at = t.get("arc") or {}
    conv = at.get("conversion") or {}
    ver = conv.get("verificacion_dato_gobernado") or {}
    fallos = []
    if t.get("duracion_origen") not in k["duracion_origenes_diseno"]:
        fallos.append(f"D de origen {t.get('duracion_origen')!r}, no la de diseño {k['duracion_origenes_diseno']} "
                      "(decisión 34)")
    if t.get("dt_origen") not in k["dt_origenes_diseno"]:
        fallos.append(f"Δt de origen {t.get('dt_origen')!r}, no el de diseño {k['dt_origenes_diseno']} "
                      "(decisiones 35 y 43)")
    if at.get("arc_diseno") != k["arc_diseno"]:
        fallos.append(f"ARC de diseño {at.get('arc_diseno')!r}, se esperaba {k['arc_diseno']} (decisión 37)")
    if not (conv.get("id") == k["conversion_dato_gobernado"]
            and conv.get("sha256_contenido") == ver.get("sha256_contenido") == arc["sha256_contenido"]):
        fallos.append(f"la conversión ARC no verifica el dato gobernado {k['conversion_dato_gobernado']} "
                      f"(sha256_contenido {arc['sha256_contenido'][:12]}…)")
    nd = k["cn_base_igual_a_cn_json_decimales"]
    try:
        cn_t = float(at.get("cn_base"))
    except (TypeError, ValueError):
        cn_t = math.nan
    if cn_4d is None or not math.isfinite(cn_t) or round(cn_t, nd) != round(float(cn_4d), nd):
        fallos.append(f"la corrida usó CN {at.get('cn_base')}, no el de este cn.json ({cn_4d})")
    sens = {s.get("arc"): s for s in at.get("sensibilidad") or []}
    valores = {}
    for a in k["arcs"]:
        s = sens.get(a)
        if not s:
            fallos.append(f"falta la sensibilidad ARC {a}")
            continue
        q = {tr_txt(x.get("Tr")): x.get("Qp_m3s") for x in s.get("por_tr") or []}
        faltan = [tr for tr in k["trs"] if not (isinstance(q.get(tr), (int, float)) and math.isfinite(q[tr]))]
        if faltan:
            fallos.append(f"ARC {a}: faltan los Tr {faltan}")
            continue
        if (a == k["arc_diseno"]) != (s.get("es_diseno") is True):
            fallos.append(f"ARC {a}: es_diseno = {s.get('es_diseno')!r} (diseño = ARC {k['arc_diseno']})")
        valores[a] = {"cn_efectivo": s.get("cn_efectivo"), "q2_33_m3s": q["2.33"] if "2.33" in q else None,
                      "q100_m3s": q["100"] if "100" in q else None}
    ev = {"archivo": tormenta["archivo"], "sha256": tormenta["sha256"],
          "duracion_min": t.get("duracion_min"), "duracion_origen": t.get("duracion_origen"),
          "dt_min": t.get("dt_min"), "dt_origen": t.get("dt_origen"), "cn_base": at.get("cn_base"),
          "conversion_sha256_contenido": conv.get("sha256_contenido"), "q_por_arc": valores}
    if fallos:
        return "pendiente", f"{k['archivo']} (sha256 {tormenta['sha256'][:12]}…) no cumple: " + "; ".join(fallos), ev
    return "cumplida", "", ev


def evaluar_c(k: dict, eventos: dict, cuenca_sha256: str | None) -> tuple[str, str, dict]:
    ev_cuenca = eo.eventos_de(eventos, cuenca_sha256)
    ev = {"archivo": k["archivo_eventos"], "version": eventos["version"],
          "sha256_contenido": eventos["sha256_contenido"], "cuenca_sha256": cuenca_sha256,
          "n_eventos_cuenca": len(ev_cuenca), "eventos": [e["id"] for e in ev_cuenca],
          "criterios_aceptacion": k["criterios_aceptacion"]}
    if not ev_cuenca:
        return "pendiente", MOTIVO_C_SIN_EVENTOS, ev
    # validar() no deja adoptar criterios sin implementación: con eventos, sigue pendiente.
    return "pendiente", (f"pendiente: {len(ev_cuenca)} eventos registrados, pero los criterios de aceptación no "
                         "están adoptados"), ev


def evaluar_d(k: dict, corr: dict | None, pomca: dict, b: tuple[str, str, dict],
              tormenta: dict | None) -> tuple[str, str, dict, list[str]]:
    dato = {"archivo": cp.RUTA_POMCA.name, "version": pomca["version"],
            "sha256_contenido": pomca["sha256_contenido"], "sha256_pdf": pomca["fuente"]["sha256_pdf"],
            "sha256_hoja": pomca["fuente"]["sha256_hoja"], "metodo_pomca": pomca["metodo_pomca"]["tipo"],
            "usa_scs_cn": pomca["metodo_pomca"]["usa_scs_cn"]}
    if corr is None:
        return ("pendiente", "correspondencia con las subcuencas del POMCA no evaluada (falta la cuenca o la capa "
                             "CuencaHidrografica)", {"dato_pomca": dato}, [])
    co = k["correspondencia"]
    if corr["criterio"] != {"fraccion_min_cuenca_hidroflow_pct": co["fraccion_min_cuenca_hidroflow_pct"],
                            "fraccion_min_subcuenca_pomca_pct": co["fraccion_min_subcuenca_pomca_pct"]}:
        raise CondicionesD31Error("(d): la correspondencia se calculó con otro criterio que el de "
                                  "HF_CN_CONDICIONES_D31")
    ev = {"dato_pomca": dato, "correspondencia": corr}
    if not corr["corresponde"]:
        return "no_disponible_demostrado", corr["motivo"], ev, []
    if b[0] != "cumplida":
        return ("pendiente", f"{corr['motivo']}; falta el Q de diseño de HidroFlow: (b) no cumplida ({b[1]})",
                ev, [])
    tabla = cp.tabla_contraste(pomca, corr["subcuenca"]["codigo_nss"], tormenta["doc"]["qp_diseno"],
                               k["razon_advertencia_max_centesimas"] / 100,
                               k["razon_advertencia_min_centesimas"] / 100)
    ev["contraste"] = dict(tabla, q_hidroflow={"archivo": tormenta["archivo"], "sha256": tormenta["sha256"],
                                               "campo": "qp_diseno (ARC II, D y Δt de diseño)"})
    adv = [f"Contraste POMCA (d), {corr['subcuenca']['codigo_nss']} {corr['subcuenca']['nombre']}: {a}"
           for a in tabla["advertencias"]]
    return "cumplida", "", ev, adv


def evaluar(doc: dict, fuentes: dict, cobertura_id: str, evidencias: dict | None = None) -> dict:
    """Estado del CN de C3 por la decisión 31, calculado (decisión 32). `evidencias` (todas opcionales):
      tormenta: {"archivo", "sha256", "doc"} · cn_4d: CN de cn.json · cuenca_sha256 · correspondencia
      (contraste_pomca.evaluar_cuenca) · eventos, pomca, arc: documentos gobernados (por defecto, los del repo).
    Sin evidencias, (b) y (d) quedan pendientes y (c) se evalúa sin cuenca."""
    e = evidencias or {}
    eventos = e.get("eventos") or eo.cargar()
    pomca = e.get("pomca") or cp.cargar_pomca()
    arc = e.get("arc") or cargar_arc()
    k = {c["id"]: c["criterios"] for c in doc["condiciones"]}
    cuenta = {c["id"]: c["cuenta_como_cumplida"] for c in doc["condiciones"]}
    res = {"a": evaluar_a(k["a"], fuentes, cobertura_id)}
    res["b"] = evaluar_b(k["b"], e.get("tormenta"), e.get("cn_4d"), arc)
    res["c"] = evaluar_c(k["c"], eventos, e.get("cuenca_sha256"))
    *d, adv = evaluar_d(k["d"], e.get("correspondencia"), pomca, res["b"], e.get("tormenta"))
    res["d"] = tuple(d)
    out = []
    for c in doc["condiciones"]:
        estado, motivo, evidencia = res[c["id"]]
        cumple = estado in cuenta[c["id"]]
        out.append({"id": c["id"], "clave": c["clave"], "descripcion": c["descripcion"], "evaluacion": "calculada",
                    "estado": estado, "cumple": cumple, "motivo": motivo or None, "evidencia": evidencia})
    faltan = [r for r in out if not r["cumple"]]
    return {
        "estado": "provisional" if faltan else "admisible",
        "condiciones": out,
        "faltantes": [r["id"] for r in faltan],
        "motivos": [f"decisión 31 ({r['id']}) {r['descripcion']}: {r['motivo']}" for r in faltan],
        "advertencias": adv,
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m hf_geo.condiciones_d31", description=__doc__.splitlines()[0])
    p.add_argument("--cobertura-id", default="cobertura_amva_2022_2023")
    a = p.parse_args(argv)
    try:
        doc = cargar()
        ev = evaluar(doc, cc.cargar_fuentes(), a.cobertura_id)
    except (CondicionesD31Error, cc.FuentesCNError, cp.ContrastePOMCAError, eo.EventosError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{RUTA_CONDICIONES.name} v{doc['version']} (criterios) · sha256_contenido {doc['sha256_contenido']}")
    print("Estados calculados sin evidencia de cuenca ni de corrida (la evaluación completa la hace producir_cn):")
    for r in ev["condiciones"]:
        print(f"  ({r['id']}) {r['estado']:24s} {'✓' if r['cumple'] else '✗'} {r['descripcion']}"
              + (f" — {r['motivo']}" if r["motivo"] else ""))
    print(f"CN de C3: {ev['estado']}" + (f" (faltan {', '.join(ev['faltantes'])})" if ev["faltantes"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
