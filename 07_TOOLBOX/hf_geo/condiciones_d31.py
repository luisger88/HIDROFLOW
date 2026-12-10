"""condiciones_d31.py — estado calculado de las condiciones de la decisión 31 (R4-C3-6; R4-C3-7, decisión 32).

docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (decisión 31: condiciones para que el CN de C3 deje de ser
provisional; decisión 32: el estado de cada condición se CALCULA, nunca se declara; la ingeniería solo fija de
antemano los criterios, versionados) y §7.8. Criterios en 07_TOOLBOX/datos_gobernados/HF_CN_CONDICIONES_D31.json
(v2.0, con sha256_contenido; sin campos de estado ni de aceptación humana):

  (a) cobertura principal o de respaldo admisible   → HF_FUENTES_CN (la cobertura del cruce de C3)
  (b) sensibilidad ARC I / II / III de Qp en C4      → tormenta_diseno.json de una corrida del motor con el CN de
      este cn.json: ARC I, II y III para los 6 Tr con la D y el Δt de diseño (decisiones 37 y 41), conversión que
      verifica HF_ARC_NEH630_T10_1. Evidencia: SHA-256 del archivo y Q2,33 / Q100 por ARC
  (c) validación de Qp con caudales observados       → HF_EVENTOS_QP_OBSERVADOS.json con los criterios de
      aceptación de la decisión 44 (R4-C3-9, v2.1): eventos independientes (2·Tc o retorno a flujo base),
      cuántos superan Q2,33 de diseño, simulación del motor con lluvia observada y ARC antecedente calculada,
      sesgo medio e IC 90 % y fracción de eventos con error ≤ umbral; la banda de la curva nivel-caudal entra en
      el error (evaluar_aceptacion_c). Hoy "pendiente: sin eventos registrados"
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
# Decisión 44 (R4-C3-9): claves de criterios_aceptacion de (c), todas obligatorias.
CRITERIOS_ACEPTACION_C = ("decision", "eventos_min", "eventos_min_sobre_q_umbral", "tr_umbral", "arc_umbral",
                          "separacion", "simulacion", "sesgo_max_pct", "nivel_confianza_pct",
                          "ic_debe_contener_cero", "error_evento_max_pct", "fraccion_min_eventos",
                          "incertidumbre_curva", "t_student_milesimas")
Z_0_95 = 1.6448536269514722    # cuantil 0,95 de la normal estándar (IC bilateral del 90 %)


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
    validar_aceptacion_c(criterio(doc, "c")["criterios_aceptacion"])
    ka = criterio(doc, "c")["criterios_aceptacion"]
    if ka["tr_umbral"] not in kb["trs"] or ka["arc_umbral"] not in kb["arcs"]:
        raise CondicionesD31Error("(c): tr_umbral y arc_umbral deben estar en los trs y arcs de (b)")
    kd = criterio(doc, "d")
    co = kd["correspondencia"]
    for x in ("fraccion_min_cuenca_hidroflow_pct", "fraccion_min_subcuenca_pomca_pct"):
        if not (_entero(co.get(x)) and 50 <= co[x] <= 100):
            raise CondicionesD31Error(f"(d): correspondencia.{x} debe ser un entero entre 50 y 100")
    if not (_entero(kd["razon_advertencia_min_centesimas"]) and _entero(kd["razon_advertencia_max_centesimas"])
            and 0 < kd["razon_advertencia_min_centesimas"] < 100 < kd["razon_advertencia_max_centesimas"]):
        raise CondicionesD31Error("(d): razones de advertencia en centésimas enteras, mínima < 100 < máxima")


def _pct(v) -> bool:
    return _entero(v) and 0 < v <= 100


def validar_aceptacion_c(ka) -> None:
    """Criterios de aceptación de (c), decisión 44. Solo números y reglas; ningún resultado se declara."""
    err = CondicionesD31Error
    if not isinstance(ka, dict):
        raise err("(c): criterios_aceptacion debe ser el objeto de la decisión 44 (R4-C3-9)")
    falta = [x for x in CRITERIOS_ACEPTACION_C if x not in ka]
    if falta:
        raise err(f"(c): criterios_aceptacion incompletos, faltan {falta} (decisión 44)")
    prohibidos = [x for x in CAMPOS_PROHIBIDOS if x in ka]
    if prohibidos:
        raise err(f"(c): criterios_aceptacion no declara resultados {prohibidos} (decisión 32: el estado se calcula)")
    if ka["decision"] != 44:
        raise err("(c): criterios_aceptacion.decision debe ser 44")
    if not (_entero(ka["eventos_min"]) and ka["eventos_min"] >= 2):
        raise err("(c): eventos_min debe ser un entero ≥ 2 (el IC necesita al menos 2 eventos)")
    if not (_entero(ka["eventos_min_sobre_q_umbral"]) and 0 <= ka["eventos_min_sobre_q_umbral"] <= ka["eventos_min"]):
        raise err("(c): eventos_min_sobre_q_umbral debe ser un entero entre 0 y eventos_min")
    if not (_texto(ka["tr_umbral"]) and _texto(ka["arc_umbral"])):
        raise err("(c): tr_umbral y arc_umbral deben ser textos (Tr y ARC de la evidencia de (b))")
    sep = ka["separacion"]
    if not (isinstance(sep, dict) and _entero(sep.get("factor_tc")) and sep["factor_tc"] >= 1
            and sep.get("alternativa") == "flujo_base"):
        raise err("(c): separacion debe traer factor_tc (entero ≥ 1) y alternativa 'flujo_base'")
    sim = ka["simulacion"]
    if not (isinstance(sim, dict) and sim.get("lluvia_origen") == "observada" and sim.get("arc_origen") == "calculada"):
        raise err("(c): simulacion debe exigir lluvia_origen 'observada' y arc_origen 'calculada' (decisión 44)")
    for x in ("sesgo_max_pct", "error_evento_max_pct"):
        if not _pct(ka[x]):
            raise err(f"(c): {x} debe ser un entero entre 1 y 100")
    if ka["nivel_confianza_pct"] != 90:
        raise err("(c): nivel_confianza_pct: solo hay tabla t para el IC del 90 % (probabilidad 0,95)")
    if not isinstance(ka["ic_debe_contener_cero"], bool):
        raise err("(c): ic_debe_contener_cero debe ser booleano")
    fr = ka["fraccion_min_eventos"]
    if not (isinstance(fr, dict) and _entero(fr.get("numerador")) and _entero(fr.get("denominador"))
            and 0 < fr["numerador"] <= fr["denominador"]):
        raise err("(c): fraccion_min_eventos debe ser {numerador, denominador} enteros con 0 < num ≤ den")
    ic = ka["incertidumbre_curva"]
    if not (isinstance(ic, dict) and ic.get("nivel_banda_pct") == ka["nivel_confianza_pct"]
            and ic.get("regla_error_evento") == "peor_caso_banda" and ic.get("regla_sesgo") == "cuadratura_sistematica"):
        raise err("(c): incertidumbre_curva debe declarar nivel_banda_pct = nivel_confianza_pct, regla_error_evento "
                  "'peor_caso_banda' y regla_sesgo 'cuadratura_sistematica'")
    t = ka["t_student_milesimas"]
    tab = t.get("gl_1_a_30") if isinstance(t, dict) else None
    if not (isinstance(t, dict) and t.get("probabilidad") == "0.95" and isinstance(tab, list) and len(tab) == 30
            and all(_entero(v) and v > 1644 for v in tab) and tab == sorted(tab, reverse=True)
            and t.get("gl_mayor_30") == "cornish_fisher"):
        raise err("(c): t_student_milesimas debe traer probabilidad '0.95', gl_1_a_30 (30 enteros decrecientes "
                  "> 1644) y gl_mayor_30 'cornish_fisher'")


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


def t_student(ka: dict, gl: int) -> float:
    """Cuantil t(0,95; gl) para el IC bilateral del 90 %: tabla gobernada hasta 30 gl; Cornish-Fisher después."""
    if gl < 1:
        raise CondicionesD31Error(f"t de Student con {gl} grados de libertad")
    if gl <= 30:
        return ka["t_student_milesimas"]["gl_1_a_30"][gl - 1] / 1000
    z = Z_0_95
    return z + (z ** 3 + z) / (4 * gl) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * gl ** 2)


def _minutos(fecha_hora: str) -> int:
    """'AAAA-MM-DDTHH:MM' (hora local, sin zona) → minutos desde 1970 sin zona horaria (solo se usan diferencias)."""
    from datetime import datetime
    return int((datetime.strptime(fecha_hora, "%Y-%m-%dT%H:%M") - datetime(1970, 1, 1)).total_seconds() // 60)


def _faltas_evento_c(e: dict, ka: dict) -> list[str]:
    """Datos que la decisión 44 exige a cada evento (además del esquema de HF_EVENTOS_QP_OBSERVADOS)."""
    f = []
    qc, qmin, qmax = (e.get("qp_observado_milesimas_m3s"), e.get("qp_observado_min_milesimas_m3s"),
                      e.get("qp_observado_max_milesimas_m3s"))
    if not (_entero(qmin) and _entero(qmax) and 0 < qmin <= qc <= qmax):
        f.append("banda de la curva nivel-caudal (qp_observado_min/max_milesimas_m3s, 0 < min ≤ Qp ≤ max)")
    s = e.get("simulacion")
    if not isinstance(s, dict):
        return f + ["simulación del motor (simulacion)"]
    if not (_entero(s.get("qp_simulado_milesimas_m3s")) and s["qp_simulado_milesimas_m3s"] >= 0):
        f.append("simulacion.qp_simulado_milesimas_m3s")
    if s.get("lluvia_origen") != ka["simulacion"]["lluvia_origen"]:
        f.append(f"simulacion.lluvia_origen = {ka['simulacion']['lluvia_origen']!r}")
    if s.get("arc_origen") != ka["simulacion"]["arc_origen"] or s.get("arc_antecedente") not in ("I", "II", "III"):
        f.append(f"ARC antecedente calculada (simulacion.arc_origen = {ka['simulacion']['arc_origen']!r} y "
                 "arc_antecedente I/II/III)")
    if not (_texto(s.get("archivo")) and eo.RX_SHA.match(str(s.get("sha256", "")))):
        f.append("simulacion.archivo y simulacion.sha256 (salida del motor)")
    return f


def evaluar_aceptacion_c(ka: dict, eventos: list[dict], q_umbral_m3s: float, tc_min: float) -> dict:
    """Decisión 44 sobre eventos completos de una cuenca. Devuelve {cumple, fallos, metricas, eventos}.

    Independencia: en orden de inicio, un evento cuenta si empieza ≥ factor_tc·Tc después del fin del último
    evento contado, o si declara separacion 'flujo_base' con q_inicio ≤ q_base_previo. Error por evento con Qp
    observado central: eᵢ = (Qsim − Qobs)/Qobs. La banda de la curva (intervalo del 90 %) entra así: el evento
    cumple el umbral solo si el peor caso en la banda lo cumple; y el IC del sesgo suma en cuadratura t·s/√n y
    el semi-ancho medio de la banda en eᵢ (error sistemático de la curva, que no se reduce con n)."""
    orden = sorted(eventos, key=lambda e: (e["inicio"], e["id"]))
    contados, no_indep, fin_prev = [], [], None
    sep = ka["separacion"]
    for e in orden:
        indep = fin_prev is None or (_minutos(e["inicio"]) - fin_prev) >= sep["factor_tc"] * tc_min
        s = e.get("separacion")
        if not indep and isinstance(s, dict) and s.get("criterio") == sep["alternativa"]:
            qi, qb = s.get("q_inicio_milesimas_m3s"), s.get("q_base_previo_milesimas_m3s")
            indep = _entero(qi) and _entero(qb) and 0 <= qi <= qb
        if indep:
            contados.append(e)
            fin_prev = _minutos(e["fin"])
        else:
            no_indep.append(e["id"])
    filas = []
    for e in contados:
        sim = e["simulacion"]["qp_simulado_milesimas_m3s"]
        qc, qmin, qmax = (e["qp_observado_milesimas_m3s"], e["qp_observado_min_milesimas_m3s"],
                          e["qp_observado_max_milesimas_m3s"])
        ec, e_lo, e_hi = (sim - qc) / qc, (sim - qmax) / qmax, (sim - qmin) / qmin
        peor = max(abs(e_lo), abs(e_hi))
        filas.append({"id": e["id"], "qp_observado_m3s": qc / 1000, "qp_simulado_m3s": sim / 1000,
                      "arc_antecedente": e["simulacion"]["arc_antecedente"], "error": ec,
                      "error_banda": [e_lo, e_hi], "error_peor_caso": peor,
                      "sobre_q_umbral": qc / 1000 >= q_umbral_m3s,
                      "dentro_umbral": peor <= ka["error_evento_max_pct"] / 100})
    n = len(filas)
    fallos = []
    if n < ka["eventos_min"]:
        fallos.append(f"{n} eventos independientes < {ka['eventos_min']}")
    n_sobre = sum(f["sobre_q_umbral"] for f in filas)
    if n_sobre < ka["eventos_min_sobre_q_umbral"]:
        fallos.append(f"{n_sobre} eventos con Qp ≥ Q{ka['tr_umbral']} ({q_umbral_m3s:g} m³/s) < "
                      f"{ka['eventos_min_sobre_q_umbral']}")
    met = {"n_eventos_independientes": n, "no_independientes": no_indep, "n_sobre_q_umbral": n_sobre,
           "q_umbral_m3s": q_umbral_m3s, "tc_min": tc_min}
    if n >= 2:
        media = sum(f["error"] for f in filas) / n
        s = math.sqrt(sum((f["error"] - media) ** 2 for f in filas) / (n - 1))
        t = t_student(ka, n - 1)
        u_curva = sum((f["error_banda"][1] - f["error_banda"][0]) / 2 for f in filas) / n
        semi = math.sqrt((t * s / math.sqrt(n)) ** 2 + u_curva ** 2)
        ic = [media - semi, media + semi]
        n_ok = sum(f["dentro_umbral"] for f in filas)
        fr = ka["fraccion_min_eventos"]
        met.update(sesgo_medio=media, desviacion=s, t=t, semiancho_curva=u_curva, ic=ic, n_dentro_umbral=n_ok)
        if abs(media) > ka["sesgo_max_pct"] / 100:
            fallos.append(f"|sesgo medio| {abs(media) * 100:.1f} % > {ka['sesgo_max_pct']} %")
        if ka["ic_debe_contener_cero"] and not ic[0] <= 0 <= ic[1]:
            fallos.append(f"el IC {ka['nivel_confianza_pct']} % del sesgo [{ic[0] * 100:.1f} %; {ic[1] * 100:.1f} %] "
                          "no contiene 0")
        if n_ok * fr["denominador"] < fr["numerador"] * n:
            fallos.append(f"{n_ok}/{n} eventos con |error| ≤ {ka['error_evento_max_pct']} % en toda la banda de "
                          f"la curva (< {fr['numerador']}/{fr['denominador']})")
    return {"cumple": not fallos, "fallos": fallos, "metricas": met, "eventos": filas}


def evaluar_c(k: dict, eventos: dict, cuenca_sha256: str | None, b: tuple | None = None,
              tormenta: dict | None = None) -> tuple[str, str, dict]:
    """(c) con los criterios de la decisión 44. Tc (D de diseño = Tc) y Q2,33 vienen de la evidencia de (b)."""
    ka = k["criterios_aceptacion"]
    ev_cuenca = eo.eventos_de(eventos, cuenca_sha256)
    ev = {"archivo": k["archivo_eventos"], "version": eventos["version"],
          "sha256_contenido": eventos["sha256_contenido"], "cuenca_sha256": cuenca_sha256,
          "n_eventos_cuenca": len(ev_cuenca), "eventos": [e["id"] for e in ev_cuenca],
          "criterios_aceptacion_decision": ka["decision"]}
    if not ev_cuenca:
        return "pendiente", MOTIVO_C_SIN_EVENTOS, ev
    n = len(ev_cuenca)
    if b is None or b[0] != "cumplida" or tormenta is None:
        return "pendiente", (f"pendiente: {n} eventos registrados; falta la evidencia de (b) (Tc y "
                             f"Q{ka['tr_umbral']} de diseño de una corrida del motor con este CN)"), ev
    incompletos = {e["id"]: f for e in ev_cuenca if (f := _faltas_evento_c(e, ka))}
    if incompletos:
        ev["eventos_incompletos"] = incompletos
        return "pendiente", (f"pendiente: {n} eventos registrados; sin los datos que exige la decisión 44: "
                             + "; ".join(f"{i}: falta {', '.join(f)}" for i, f in incompletos.items())), ev
    sens = next(s for s in tormenta["doc"]["arc"]["sensibilidad"] if s.get("arc") == ka["arc_umbral"])
    q_umbral = next(float(x["Qp_m3s"]) for x in sens["por_tr"] if tr_txt(x["Tr"]) == ka["tr_umbral"])
    r = evaluar_aceptacion_c(ka, ev_cuenca, q_umbral, float(tormenta["doc"]["duracion_min"]))
    ev["aceptacion"] = r
    if r["cumple"]:
        return "cumplida", "", ev
    return "pendiente", "pendiente: no cumple la decisión 44: " + "; ".join(r["fallos"]), ev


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
    res["c"] = evaluar_c(k["c"], eventos, e.get("cuenca_sha256"), res["b"], e.get("tormenta"))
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
