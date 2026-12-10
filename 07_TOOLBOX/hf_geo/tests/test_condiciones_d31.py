"""Pruebas de hf_geo.condiciones_d31 (R4-C3-6, decisión 31; R4-C3-7, decisión 32).

HF_CN_CONDICIONES_D31.json v2.0 guarda solo criterios; el estado de (a)-(d) se calcula con evidencia:
(a) HF_FUENTES_CN; (b) tormenta_diseno.json presente / ausente / sin D o Δt de diseño; (c) sin eventos →
"pendiente: sin eventos registrados"; (d) con correspondencia (contraste y advertencias), sin correspondencia
demostrada y archivo alterado. Un archivo con estados declarados o editado sin regenerar el hash → error.
"""
from __future__ import annotations

import copy
import hashlib
import json

import geopandas as gpd
import pytest
from shapely.geometry import box

from hf_geo import catalogo_cn as cc
from hf_geo import condiciones_d31 as cd
from hf_geo import contraste_pomca as cp
from hf_geo import eventos_observados as eo

COB = "cobertura_amva_2022_2023"
CN = 69.1476
TRS = (2.33, 5, 10, 25, 50, 100)
QP_II = {2.33: 32.7, 5: 51.32, 10: 68.53, 25: 92.62, 50: 112.02, 100: 132.43}  # La Iguana, C3, R4-C4-3


@pytest.fixture(scope="module")
def doc():
    return cd.cargar()


@pytest.fixture(scope="module")
def fuentes():
    return cc.cargar_fuentes()


@pytest.fixture(scope="module")
def arc():
    return cd.cargar_arc()


@pytest.fixture(scope="module")
def pomca():
    return cp.cargar_pomca()


def tormenta(arc_doc, cn=CN) -> dict:
    """tormenta_diseno.json mínimo con la estructura del motor (hf_hydro_cli.cjs, R4-C4-3)."""
    def por_tr(f):
        return [{"Tr": t, "Ptotal_mm": 50.0, "Pe_total_mm": 10.0, "Qp_m3s": round(QP_II[t] * f, 2)} for t in TRS]
    conv = {"implementacion": "src/dominio/arcNeh630.js", "id": "HF_ARC_NEH630_T10_1",
            "sha256_contenido": arc_doc["sha256_contenido"],
            "verificacion_dato_gobernado": {"sha256_contenido": arc_doc["sha256_contenido"]}}
    t = {"duracion_min": 96.298, "duracion_origen": "tc", "dt_min": 1.504656, "dt_origen": "convergencia",
         "qp_diseno": [{"Tr": t, "Qp_m3s": QP_II[t]} for t in TRS],
         "arc": {"arc_corrida": "II", "arc_diseno": "II", "conversion": conv, "cn_base": cn,
                 "sensibilidad": [{"arc": "I", "es_diseno": False, "cn_efectivo": 50.1, "por_tr": por_tr(0.2)},
                                  {"arc": "II", "es_diseno": True, "cn_efectivo": 69.1, "por_tr": por_tr(1.0)},
                                  {"arc": "III", "es_diseno": False, "cn_efectivo": 84.1, "por_tr": por_tr(2.2)}]}}
    return t


def evid_tormenta(t: dict) -> dict:
    b = json.dumps(t).encode("utf-8")
    return {"archivo": "evidencia_b_tormenta_diseno.json", "sha256": hashlib.sha256(b).hexdigest(), "doc": t}


def _subcuencas(geoms_nombres):
    return gpd.GeoDataFrame({"NOMENCLAT": [n for _, n in geoms_nombres]}, geometry=[g for g, _ in geoms_nombres],
                            crs="EPSG:32618")


def corr(pomca, doc, frac_pomca=1.0, nombre="Q. LA IGUANA"):
    """Correspondencia calculada sobre geometrías sintéticas: la subcuenca contiene a la cuenca y la
    cuenca ocupa `frac_pomca` de ella."""
    cuenca = box(0, 0, 1000, 1000)
    sub = box(0, 0, 1000 / frac_pomca, 1000)
    return cp.correspondencia(cuenca, _subcuencas([(sub, nombre), (box(1000 / frac_pomca, 0, 5000, 1000),
                                                                   "Q. LA HUESO")]),
                              pomca, cd.criterio(doc, "d")["correspondencia"])


def _fuentes_a(fuentes):
    f = copy.deepcopy(fuentes)
    cc.fuente(f, COB).update(admisible=True, estado="admisible", motivos_no_admisible=[])
    return f


def _estados(ev):
    return {c["id"]: c["estado"] for c in ev["condiciones"]}


# ---------------------------------------------------------------------------------------------
# Archivo de criterios (decisión 32)

def test_archivo_del_repo_solo_criterios(doc):
    assert doc["identificador"] == "HF_CN_CONDICIONES_D31" and doc["version"] == "2.1"
    assert doc["decision_44"]["numero"] == 44
    assert doc["decision"]["numero"] == 31 and doc["decision_32"]["numero"] == 32
    assert doc["estados_calculados"] == ["cumplida", "pendiente", "no_disponible_demostrado"]
    assert [c["id"] for c in doc["condiciones"]] == ["a", "b", "c", "d"]
    for c in doc["condiciones"]:
        assert not {"estado", "fecha", "aceptacion_no_disponible"} & set(c)      # nada se declara
        assert isinstance(c["criterios"], dict)
    assert {c["id"]: c["cuenta_como_cumplida"] for c in doc["condiciones"]} == {
        "a": ["cumplida"], "b": ["cumplida"], "c": ["cumplida"], "d": ["cumplida", "no_disponible_demostrado"]}
    kb = cd.criterio(doc, "b")
    assert kb["trs"] == ["2.33", "5", "10", "25", "50", "100"] and kb["arcs"] == ["I", "II", "III"]
    assert kb["duracion_origenes_diseno"] == ["tc"] and kb["dt_origenes_diseno"] == ["convergencia"]
    ka = cd.criterio(doc, "c")["criterios_aceptacion"]            # decisión 44, R4-C3-9
    assert (ka["decision"], ka["eventos_min"], ka["eventos_min_sobre_q_umbral"]) == (44, 5, 2)
    assert (ka["tr_umbral"], ka["arc_umbral"], ka["separacion"]["factor_tc"]) == ("2.33", "II", 2)
    assert (ka["sesgo_max_pct"], ka["nivel_confianza_pct"], ka["error_evento_max_pct"]) == (25, 90, 30)
    assert ka["ic_debe_contener_cero"] is True and ka["fraccion_min_eventos"] == {"numerador": 2, "denominador": 3}
    assert ka["simulacion"]["lluvia_origen"] == "observada" and ka["simulacion"]["arc_origen"] == "calculada"
    assert ka["incertidumbre_curva"]["regla_error_evento"] == "peor_caso_banda"
    assert not {"estado", "fecha", "cumple", "resultado"} & set(ka)                  # nadie declara el resultado
    kd = cd.criterio(doc, "d")
    assert kd["correspondencia"]["fraccion_min_cuenca_hidroflow_pct"] == 90
    assert kd["correspondencia"]["fraccion_min_subcuenca_pomca_pct"] == 90
    assert (kd["razon_advertencia_max_centesimas"], kd["razon_advertencia_min_centesimas"]) == (200, 50)


def test_sin_evidencias_faltan_las_cuatro(doc, fuentes):
    ev = cd.evaluar(doc, fuentes, COB)
    assert ev["estado"] == "provisional" and ev["faltantes"] == ["a", "b", "c", "d"]
    assert "no admisible" in ev["motivos"][0]
    assert all(c["evaluacion"] == "calculada" for c in ev["condiciones"])


def test_a_se_calcula_desde_hf_fuentes_cn(doc, fuentes):
    ev = cd.evaluar(doc, _fuentes_a(fuentes), COB)
    assert ev["faltantes"] == ["b", "c", "d"] and _estados(ev)["a"] == "cumplida"
    assert cd.evaluar(doc, _fuentes_a(fuentes), "cobertura_esri_io_lulc_2024")["faltantes"][0] == "a"


# ---------------------------------------------------------------------------------------------
# (b) sensibilidad ARC

def test_b_presente_cumplida_con_evidencia(doc, fuentes, arc):
    t = evid_tormenta(tormenta(arc))
    ev = cd.evaluar(doc, fuentes, COB, {"tormenta": t, "cn_4d": CN})
    b = ev["condiciones"][1]
    assert b["estado"] == "cumplida" and b["cumple"] and b["motivo"] is None
    assert b["evidencia"]["sha256"] == t["sha256"] and b["evidencia"]["archivo"] == t["archivo"]
    q = b["evidencia"]["q_por_arc"]
    assert set(q) == {"I", "II", "III"}
    assert q["II"] == {"cn_efectivo": 69.1, "q2_33_m3s": 32.7, "q100_m3s": 132.43}
    assert q["III"]["q100_m3s"] == round(132.43 * 2.2, 2)
    assert "b" not in ev["faltantes"]


def test_b_ausente_pendiente(doc, fuentes):
    b = cd.evaluar(doc, fuentes, COB, {"cn_4d": CN})["condiciones"][1]
    assert b["estado"] == "pendiente" and "sin tormenta_diseno.json" in b["motivo"] and b["evidencia"] is None


@pytest.mark.parametrize("mutar,mensaje", [
    (lambda t: t.update(duracion_origen="usuario"), "D de origen 'usuario'"),
    (lambda t: t.update(dt_origen="usuario"), "Δt de origen 'usuario'"),
    (lambda t: t["arc"].update(cn_base=88), "la corrida usó CN 88"),
    (lambda t: t["arc"]["sensibilidad"].pop(), "falta la sensibilidad ARC III"),
    (lambda t: t["arc"]["sensibilidad"][0]["por_tr"].pop(3), "ARC I: faltan los Tr ['25']"),
    (lambda t: t["arc"]["conversion"].update(sha256_contenido="0" * 64), "no verifica el dato gobernado"),
    (lambda t: t["arc"]["sensibilidad"][1].update(es_diseno=False), "ARC II: es_diseno"),
])
def test_b_sin_d_o_dt_de_diseno_u_otra_corrida_es_pendiente(doc, fuentes, arc, mutar, mensaje):
    t = tormenta(arc)
    mutar(t)
    b = cd.evaluar(doc, fuentes, COB, {"tormenta": evid_tormenta(t), "cn_4d": CN})["condiciones"][1]
    assert b["estado"] == "pendiente" and mensaje in b["motivo"]


# ---------------------------------------------------------------------------------------------
# (c) validación con caudales observados

def test_c_sin_eventos(doc, fuentes):
    c = cd.evaluar(doc, fuentes, COB, {"cuenca_sha256": "a" * 64})["condiciones"][2]
    assert c["estado"] == "pendiente" and c["motivo"] == "pendiente: sin eventos registrados"
    assert c["evidencia"]["n_eventos_cuenca"] == 0 and c["evidencia"]["criterios_aceptacion_decision"] == 44


# Eventos sintéticos de La Iguana (Tc = D de diseño = 96,298 min; Q2,33 ARC II = 32,7 m³/s). Banda ±10 %.
# (Qobs, Qsim) en m³/s: errores +5, −5, +10, −8, +3 y 0 %; dos con Qobs ≥ 32,7.
PARES = [(40.0, 42.0), (20.0, 19.0), (55.0, 60.5), (12.5, 11.5), (25.0, 25.75), (18.0, 18.0)]


def evento_c(i, qobs, qsim, inicio=None, fin=None, banda=0.10, **extra):
    q = round(qobs * 1000)
    e = {"id": f"E{i}", "cuenca_sha256": "a" * 64, "estacion": "Q. La Iguana - Los Colores (SIATA 754)",
         "fuente": "SIATA", "ot": "OT-0022", "inicio": inicio or f"2025-{i + 1:02d}-10T14:00",
         "fin": fin or f"2025-{i + 1:02d}-10T20:00", "qp_observado_milesimas_m3s": q,
         "qp_observado_min_milesimas_m3s": round(q * (1 - banda)), "qp_observado_max_milesimas_m3s": round(q * (1 + banda)),
         "metodo_caudal": "curva construida (sintética de prueba)", "lluvia": "pluviómetros SIATA",
         "archivo": "registro.csv", "sha256": "b" * 64,
         "simulacion": {"qp_simulado_milesimas_m3s": round(qsim * 1000), "lluvia_origen": "observada",
                        "arc_origen": "calculada", "arc_antecedente": "II", "archivo": "sim.json", "sha256": "d" * 64}}
    e.update(extra)
    return e


def doc_eventos(eventos):
    d = copy.deepcopy(eo.cargar())
    d["eventos"] = eventos
    eo.validar(d)
    return d


def _c(doc, fuentes, arc, eventos, con_b=True):
    evid = {"cuenca_sha256": "a" * 64, "eventos": doc_eventos(eventos), "cn_4d": CN}
    if con_b:
        evid["tormenta"] = evid_tormenta(tormenta(arc))
    return cd.evaluar(doc, fuentes, COB, evid)["condiciones"][2]


def referencia(pares, banda=0.10, t=None):
    """Cálculo independiente de la decisión 44 (sin importar condiciones_d31)."""
    n = len(pares)
    e = [(s - o) / o for o, s in pares]
    lo = [(s - o * (1 + banda)) / (o * (1 + banda)) for o, s in pares]
    hi = [(s - o * (1 - banda)) / (o * (1 - banda)) for o, s in pares]
    m = sum(e) / n
    s = (sum((x - m) ** 2 for x in e) / (n - 1)) ** 0.5
    u = sum((h - l) / 2 for l, h in zip(lo, hi)) / n
    semi = ((t * s / n ** 0.5) ** 2 + u ** 2) ** 0.5
    return m, s, u, (m - semi, m + semi), sum(max(abs(l), abs(h)) <= 0.30 for l, h in zip(lo, hi))


def test_c_con_eventos_completos_cumplida_y_calculada(doc, fuentes, arc):
    c = _c(doc, fuentes, arc, [evento_c(i, o, s) for i, (o, s) in enumerate(PARES)])
    assert c["estado"] == "cumplida" and c["cumple"] and c["motivo"] is None
    r = c["evidencia"]["aceptacion"]
    met = r["metricas"]
    assert met["n_eventos_independientes"] == 6 and met["n_sobre_q_umbral"] == 2 and met["q_umbral_m3s"] == 32.7
    assert met["tc_min"] == 96.298 and met["t"] == 2.015                      # t(0,95; 5 gl)
    m, s, u, ic, n_ok = referencia(PARES, t=2.015)
    assert met["sesgo_medio"] == pytest.approx(m, abs=1e-6) and met["desviacion"] == pytest.approx(s, abs=1e-6)
    assert met["semiancho_curva"] == pytest.approx(u, abs=1e-6) and met["n_dentro_umbral"] == n_ok == 6
    assert met["ic"] == pytest.approx(list(ic), abs=1e-6) and ic[0] < 0 < ic[1]
    assert [f["id"] for f in r["eventos"]] == ["E0", "E1", "E2", "E3", "E4", "E5"]


def test_c_eventos_sin_evidencia_b_o_incompletos_pendiente(doc, fuentes, arc):
    ev = [evento_c(i, o, s) for i, (o, s) in enumerate(PARES)]
    c = _c(doc, fuentes, arc, ev, con_b=False)
    assert c["estado"] == "pendiente" and "falta la evidencia de (b)" in c["motivo"]
    viejo = {k: v for k, v in ev[0].items() if k not in ("simulacion", "qp_observado_min_milesimas_m3s")}
    c = _c(doc, fuentes, arc, [viejo] + ev[1:])
    assert c["estado"] == "pendiente" and "E0: falta banda de la curva nivel-caudal" in c["motivo"]
    assert "simulación del motor" in c["motivo"]
    sup = copy.deepcopy(ev)
    sup[1]["simulacion"].update(arc_origen="supuesta")
    sup[2]["simulacion"].update(lluvia_origen="diseño")
    c = _c(doc, fuentes, arc, sup)
    assert "E1: falta ARC antecedente calculada" in c["motivo"] and "E2: falta simulacion.lluvia_origen" in c["motivo"]
    # El evento de otra cuenca no cuenta
    otro = [dict(e, cuenca_sha256="c" * 64) for e in ev]
    assert _c(doc, fuentes, arc, otro)["motivo"] == "pendiente: sin eventos registrados"


def test_c_independencia_por_2tc_o_flujo_base(doc, fuentes, arc):
    ev = [evento_c(i, o, s) for i, (o, s) in enumerate(PARES)]
    # E0 termina 2025-01-10 20:00. E1 (22:00) y E2 (23:00) empiezan < 2·Tc = 192,6 min después → no cuentan
    ev[1].update(inicio="2025-01-10T22:00", fin="2025-01-10T22:30")
    ev[2].update(inicio="2025-01-10T23:00", fin="2025-01-11T01:00")
    c = _c(doc, fuentes, arc, ev)
    met = c["evidencia"]["aceptacion"]["metricas"]
    assert met["no_independientes"] == ["E1", "E2"] and met["n_eventos_independientes"] == 4
    assert c["estado"] == "pendiente" and "4 eventos independientes < 5" in c["motivo"]
    # E1 a 193 min (≥ 192,596) sí es independiente; E2 (23:00, 180 min tras E0) sigue sin contar
    ev[1].update(inicio="2025-01-10T23:13", fin="2025-01-10T23:40")
    assert _c(doc, fuentes, arc, ev)["evidencia"]["aceptacion"]["metricas"]["no_independientes"] == ["E2"]
    # Retorno a flujo base comprobado con los caudales del evento: E2 cuenta y E1 queda dentro de E2
    ev[2]["separacion"] = {"criterio": "flujo_base", "q_inicio_milesimas_m3s": 900, "q_base_previo_milesimas_m3s": 950}
    c = _c(doc, fuentes, arc, ev)
    assert c["evidencia"]["aceptacion"]["metricas"]["no_independientes"] == ["E1"] and c["estado"] == "cumplida"
    ev[2]["separacion"]["q_inicio_milesimas_m3s"] = 1200                     # no volvió al flujo base
    c = _c(doc, fuentes, arc, ev)
    assert c["evidencia"]["aceptacion"]["metricas"]["no_independientes"] == ["E2"]
    assert c["estado"] == "pendiente" and "1 eventos con Qp ≥ Q2.33" in c["motivo"]


def test_c_umbrales_sesgo_ic_fraccion_y_q233(doc, fuentes, arc):
    # Sesgo +40 % sistemático: |ē| > 25 %, IC sin 0 y ningún evento con |e| ≤ 30 % en la banda
    c = _c(doc, fuentes, arc, [evento_c(i, o, o * 1.4) for i, (o, _) in enumerate(PARES)])
    assert c["estado"] == "pendiente" and "no cumple la decisión 44" in c["motivo"]
    assert "|sesgo medio| 40.0 % > 25 %" in c["motivo"] and "no contiene 0" in c["motivo"]
    assert "0/6 eventos con |error| ≤ 30 %" in c["motivo"]
    # Ningún pico observado ≥ Q2,33 de diseño (32,7 m³/s)
    bajos = [(o * 0.5, s * 0.5) for o, s in PARES]
    c = _c(doc, fuentes, arc, [evento_c(i, o, s) for i, (o, s) in enumerate(bajos)])
    assert "0 eventos con Qp ≥ Q2.33 (32.7 m³/s) < 2" in c["motivo"]


def test_c_banda_de_la_curva_entra_en_el_error(doc, fuentes, arc):
    """+25 % cumple sin banda, pero no con banda ±10 % (peor caso 38,9 %); −20 % cumple con las dos (peor 27,3 %)."""
    pares = [(o, o * 1.25) if i < 3 else (o, o * 0.8) for i, (o, _) in enumerate(PARES)]
    sin = _c(doc, fuentes, arc, [evento_c(i, o, s, banda=0.0) for i, (o, s) in enumerate(pares)])
    con = _c(doc, fuentes, arc, [evento_c(i, o, s, banda=0.10) for i, (o, s) in enumerate(pares)])
    assert sin["evidencia"]["aceptacion"]["metricas"]["n_dentro_umbral"] == 6
    assert con["evidencia"]["aceptacion"]["metricas"]["n_dentro_umbral"] == 3
    assert "3/6 eventos con |error| ≤ 30 %" in con["motivo"]
    assert con["evidencia"]["aceptacion"]["eventos"][0]["error_peor_caso"] == pytest.approx(1.25 / 0.9 - 1)
    ic_sin = sin["evidencia"]["aceptacion"]["metricas"]["ic"]
    ic_con = con["evidencia"]["aceptacion"]["metricas"]["ic"]
    assert ic_con[1] - ic_con[0] > ic_sin[1] - ic_sin[0]                      # la curva ensancha el IC


def test_t_student_tabla_y_cornish_fisher(doc):
    ka = cd.criterio(doc, "c")["criterios_aceptacion"]
    assert cd.t_student(ka, 1) == 6.314 and cd.t_student(ka, 4) == 2.132 and cd.t_student(ka, 30) == 1.697
    assert cd.t_student(ka, 31) == pytest.approx(1.6955, abs=5e-4)            # continuidad con la tabla
    assert cd.t_student(ka, 120) == pytest.approx(1.6577, abs=5e-4)
    with pytest.raises(cd.CondicionesD31Error):
        cd.t_student(ka, 0)


# ---------------------------------------------------------------------------------------------
# (d) contraste con el POMCA

def test_d_con_correspondencia_y_corrida_cumplida_con_contraste(doc, fuentes, arc, pomca):
    t = evid_tormenta(tormenta(arc))
    ev = cd.evaluar(doc, fuentes, COB, {"tormenta": t, "cn_4d": CN, "correspondencia": corr(pomca, doc)})
    d = ev["condiciones"][3]
    assert d["estado"] == "cumplida" and d["cumple"]
    con = d["evidencia"]["contraste"]
    assert con["subcuenca"] == {"codigo_nss": "2701-01-076", "nombre": "Q. LA IGUANÁ", "consecutivo": 20}
    assert [f["tr"] for f in con["filas"]] == [2.33, 5, 10, 50, 100]          # Tr comunes
    assert con["tr_sin_valor_pomca"] == [25]
    f100 = con["filas"][-1]
    assert f100["q_pomca_m3s"] == 20.37 and f100["q_hidroflow_m3s"] == 132.43
    assert f100["razon"] == round(132.43 / 20.37, 3) and f100["diferencia_pct"] == round(100 * (132.43 / 20.37 - 1), 1)
    assert all(f["advertencia"] for f in con["filas"])                         # razón > 2 en todos
    assert any("Tr 100: Q HidroFlow 132.43" in a and "fuera de 0.5-2" in a for a in ev["advertencias"])
    assert d["evidencia"]["dato_pomca"]["sha256_contenido"] == pomca["sha256_contenido"]
    assert d["evidencia"]["contraste"]["q_hidroflow"]["sha256"] == t["sha256"]


def test_d_con_correspondencia_sin_corrida_es_pendiente(doc, fuentes, pomca):
    d = cd.evaluar(doc, fuentes, COB, {"cn_4d": CN, "correspondencia": corr(pomca, doc)})["condiciones"][3]
    assert d["estado"] == "pendiente" and "corresponde a 2701-01-076" in d["motivo"]
    assert "falta el Q de diseño de HidroFlow" in d["motivo"]


def test_d_sin_correspondencia_demostrada_cuenta_como_cumplida(doc, fuentes, pomca):
    c = corr(pomca, doc, frac_pomca=0.78, nombre="Q. SANTA ELENA")      # como V2: 78 % de Santa Elena
    assert not c["corresponde"] and c["subcuenca"] is None
    assert c["candidatos"][0]["fraccion_cuenca_hidroflow_pct"] == 100
    assert c["candidatos"][0]["fraccion_subcuenca_pomca_pct"] == 78
    ev = cd.evaluar(doc, fuentes, COB, {"correspondencia": c})
    d = ev["condiciones"][3]
    assert d["estado"] == "no_disponible_demostrado" and d["cumple"] and "d" not in ev["faltantes"]
    assert "no corresponde a ninguna subcuenca del POMCA" in d["motivo"] and "Q. SANTA ELENA" in d["motivo"]
    assert d["evidencia"]["correspondencia"]["candidatos"][0]["codigo_nss"] == "2701-01-136"


def test_d_correspondencia_con_otro_criterio_da_error(doc, fuentes, pomca):
    c = corr(pomca, doc)
    c["criterio"] = {"fraccion_min_cuenca_hidroflow_pct": 50, "fraccion_min_subcuenca_pomca_pct": 50}
    with pytest.raises(cd.CondicionesD31Error, match="otro criterio"):
        cd.evaluar(doc, fuentes, COB, {"correspondencia": c})


def test_d_dato_pomca_alterado_da_error(tmp_path):
    t = cp.RUTA_POMCA.read_text(encoding="utf-8").replace('"q_centesimas_m3s": [\n        845',
                                                            '"q_centesimas_m3s": [\n        846', 1)
    assert t != cp.RUTA_POMCA.read_text(encoding="utf-8")
    p = tmp_path / "HF_POMCA_CAUDALES_MAX.json"
    p.write_text(t, encoding="utf-8")
    with pytest.raises(cp.ContrastePOMCAError, match="sha256_contenido no coincide"):
        cp.cargar_pomca(p)


# ---------------------------------------------------------------------------------------------
# Estado agregado

def test_admisible_solo_si_las_cuatro_cuentan(doc, fuentes, arc, pomca, monkeypatch):
    evid = {"tormenta": evid_tormenta(tormenta(arc)), "cn_4d": CN, "correspondencia": corr(pomca, doc)}
    ev = cd.evaluar(doc, _fuentes_a(fuentes), COB, evid)
    assert ev["faltantes"] == ["c"] and ev["estado"] == "provisional"           # hoy (c) no puede cumplirse
    monkeypatch.setattr(cd, "evaluar_c", lambda *a: ("cumplida", "", {}))
    assert cd.evaluar(doc, _fuentes_a(fuentes), COB, evid)["estado"] == "admisible"
    evid["correspondencia"] = corr(pomca, doc, 0.5, "Q. SANTA ELENA")
    assert cd.evaluar(doc, _fuentes_a(fuentes), COB, evid)["estado"] == "admisible"   # (d) no disponible demostrado


def test_archivo_alterado_da_error(tmp_path):
    t = cd.RUTA_CONDICIONES.read_text(encoding="utf-8").replace('"fraccion_min_cuenca_hidroflow_pct": 90',
                                                                '"fraccion_min_cuenca_hidroflow_pct": 80', 1)
    p = tmp_path / "HF_CN_CONDICIONES_D31.json"
    p.write_text(t, encoding="utf-8")
    with pytest.raises(cd.CondicionesD31Error, match="sha256_contenido no coincide"):
        cd.cargar(p)


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda d: d["condiciones"][1].update(estado="cumplida"), r"\(b\): el archivo solo guarda criterios"),
    (lambda d: d["condiciones"][3].update(aceptacion_no_disponible={"decision": "x"}), r"\(d\): el archivo solo"),
    (lambda d: d["condiciones"][2].update(fecha="2026-12-07"), r"\(c\): el archivo solo guarda criterios"),
    (lambda d: d["condiciones"][1]["criterios"].pop("trs"), r"\(b\): criterios incompletos"),
    (lambda d: d["condiciones"][1].update(cuenta_como_cumplida=["cumplida", "no_disponible_demostrado"]),
     r"\(b\): cuenta_como_cumplida"),
    (lambda d: d["condiciones"][2]["criterios"].update(criterios_aceptacion={"n_min": 5}),
     r"\(c\): criterios_aceptacion incompletos"),
    (lambda d: d["condiciones"][2]["criterios"].update(criterios_aceptacion=None),
     r"\(c\): criterios_aceptacion debe ser el objeto de la decisión 44"),
    (lambda d: d["condiciones"][2]["criterios"]["criterios_aceptacion"].update(estado="cumplida"),
     r"\(c\): criterios_aceptacion no declara resultados"),
    (lambda d: d["condiciones"][2]["criterios"]["criterios_aceptacion"].update(sesgo_max_pct=0), r"sesgo_max_pct"),
    (lambda d: d["condiciones"][2]["criterios"]["criterios_aceptacion"].update(nivel_confianza_pct=95),
     r"nivel_confianza_pct"),
    (lambda d: d["condiciones"][2]["criterios"]["criterios_aceptacion"]["simulacion"].update(arc_origen="supuesta"),
     r"arc_origen 'calculada'"),
    (lambda d: d["condiciones"][2]["criterios"]["criterios_aceptacion"]["t_student_milesimas"]["gl_1_a_30"].pop(),
     r"t_student_milesimas"),
    (lambda d: d["condiciones"][2]["criterios"]["criterios_aceptacion"].update(tr_umbral="3"), r"tr_umbral"),
    (lambda d: d["condiciones"][3]["criterios"]["correspondencia"].update(fraccion_min_cuenca_hidroflow_pct=120),
     r"\(d\): correspondencia"),
    (lambda d: d["condiciones"][3]["criterios"].update(razon_advertencia_min_centesimas=150), r"\(d\): razones"),
    (lambda d: d.pop("decision_32"), r"decision_32"),
    (lambda d: d["condiciones"].pop(), r"ids"),
])
def test_validacion(tmp_path, doc, cambio, mensaje):
    d = copy.deepcopy(doc)
    cambio(d)
    p = tmp_path / "c.json"
    p.write_text(json.dumps(cc.con_hash(d), ensure_ascii=False), encoding="utf-8")
    with pytest.raises(cd.CondicionesD31Error, match=mensaje):
        cd.cargar(p)


def test_cli(capsys):
    assert cd.main([]) == 0
    out = capsys.readouterr().out
    assert "CN de C3: provisional (faltan a, b, c, d)" in out
    assert "pendiente: sin eventos registrados" in out
