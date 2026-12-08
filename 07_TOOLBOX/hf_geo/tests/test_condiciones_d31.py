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
    assert doc["identificador"] == "HF_CN_CONDICIONES_D31" and doc["version"] == "2.0"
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
    assert cd.criterio(doc, "c")["criterios_aceptacion"] is None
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
    assert c["evidencia"]["n_eventos_cuenca"] == 0 and c["evidencia"]["criterios_aceptacion"] is None


def test_c_con_eventos_sin_criterios_adoptados_sigue_pendiente(doc, fuentes):
    ev = copy.deepcopy(eo.cargar())
    ev["eventos"] = [{"id": "E1", "cuenca_sha256": "a" * 64, "estacion": "X", "fuente": "SIATA", "ot": "OT-0022",
                      "inicio": "2025-05-01T14:00", "fin": "2025-05-01T18:00", "qp_observado_milesimas_m3s": 41000,
                      "metodo_caudal": "curva de calibración v1", "lluvia": "pluviómetros SIATA",
                      "archivo": "registro.csv", "sha256": "b" * 64}]
    eo.validar(ev)
    c = cd.evaluar(doc, fuentes, COB, {"cuenca_sha256": "a" * 64, "eventos": ev})["condiciones"][2]
    assert c["estado"] == "pendiente" and "1 eventos registrados" in c["motivo"]
    assert "criterios de aceptación no están adoptados" in c["motivo"]
    # El evento de otra cuenca no cuenta
    assert cd.evaluar(doc, fuentes, COB, {"cuenca_sha256": "c" * 64, "eventos": ev})["condiciones"][2]["motivo"] \
        == "pendiente: sin eventos registrados"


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
    monkeypatch.setattr(cd, "evaluar_c", lambda k, e, s: ("cumplida", "", {}))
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
     r"\(c\): criterios_aceptacion adoptados"),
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
