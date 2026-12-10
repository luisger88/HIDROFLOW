"""Pruebas de R4-C3-8 (decisiones 45, 46 y 47): HF_CONTRASTE_IGUANA.json y hf_geo.contraste_iguana.

Sin datos externos: validación del dato gobernado, percentil en la nube y rango SCS-comparable (45), nivel y factor
del §3.6.2 del PIOM (46), árbol anidado de la corrida 3 y cierre de área (47), archivo alterado → error. Con
HIDROFLOW_DATA_ROOT (PIOM_IGUANA y AMVA_IT_10602_IGUANA): el constructor regenera el archivo del repo byte a byte
desde los PDF y comprueba en la imagen de la página 2-79 que las tres celdas de CN están vacías.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc
from hf_geo import contraste_iguana as ci

RAIZ = os.environ.get("HIDROFLOW_DATA_ROOT")
QP_C3 = [{"Tr": tr, "Qp_m3s": q} for tr, q in
         ((2.33, 32.69), (5, 51.84), (10, 69.59), (25, 94.46), (50, 114.5), (100, 135.6))]


@pytest.fixture(scope="module")
def doc():
    return ci.cargar()


def test_dato_valido_y_cifras_de_la_fuente(doc):
    s = {x["id"]: x for x in doc["nube"]}
    assert len(s) == 16
    c3 = s["piom_t217_corrida_3"]
    assert c3["tr"] == ["2.33", "5", "10", "25", "50", "100", "500"]
    assert c3["q_centesimas_m3s"] == [14116, 20356, 23726, 31519, 38994, 47356, 64490]   # tabla 2.17
    assert s["amva_it_10602"]["q_centesimas_m3s"] == [12439, 16550, 21339, 29001, 35910, 44285]
    assert s["amva_it_10602_mayorado"]["q_centesimas_m3s"] == [61999]
    assert "no está escrito" in s["amva_it_10602_mayorado"]["nota"]       # ×1,40 derivado, no declarado
    assert s["fluvial_2000_iguana"]["naturaleza_metodo"] == "no_declarada"
    assert s["eafit_q233_rio_medellin"]["tr"] == ["2.33"]
    assert [r["q_en_area_piom_centesimas_m3s"] for r in doc["tabla_220"]] == [14054, 23635, 31446, 38348]
    for x in doc["nube"]:
        assert x["nivel_piom"] == "I"          # sin registros de caudal (p. 2-77)
    vacios = [x["nombre"] for x in doc["subcuencas"] if x["cn"] is None]
    assert vacios == ["La Puerta", "Los Chorros", "La Merced"]
    assert all("vacío en la fuente" in x["cn_motivo_null"] for x in doc["subcuencas"] if x["cn"] is None)
    assert "Chow (1994) p. 464" in doc["corrida_3"]["tormenta"]["arf"]
    assert any("EEPPM, 1990" in f for f in doc["corrida_3"]["faltantes_47b"])
    # 47b cerrada (decisión 47): no ejecutable por diseño, con motivo y cita.
    e47b = doc["corrida_3"]["estado_47b"]
    assert e47b["estado"] == "cerrada_fuente_historica_no_disponible"
    assert "p. 2-74" in e47b["cita"] and "EEPPM, 1990" in e47b["cita"]
    assert "registro verificable" in e47b["motivo"]


def test_archivo_alterado_se_rechaza(tmp_path):
    d = json.loads(ci.RUTA.read_text(encoding="utf-8"))
    d["nube"][0]["q_centesimas_m3s"][0] += 1
    (tmp_path / "x.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ci.ContrasteIguanaError, match="sha256_contenido"):
        ci.cargar(tmp_path / "x.json")


def test_validacion_rechaza_naturaleza_fuera_del_catalogo(doc):
    d = copy.deepcopy(doc)
    d["nube"][0]["naturaleza_metodo"] = "inventada"
    with pytest.raises(ci.ContrasteIguanaError, match="fuera del catálogo"):
        ci.validar(d)
    d = copy.deepcopy(doc)
    d["nube"][-1]["scs_comparable"] = True        # el mayorado
    with pytest.raises(ci.ContrasteIguanaError, match="mayorado"):
        ci.validar(d)


def test_decision_45_percentil_y_rango_scs(doc):
    r = ci.contraste_nube(doc, QP_C3)
    assert r["naturaleza_del_resultado"] == "contraste (no validación)"
    f = {x["tr"]: x for x in r["filas"]}["100"]
    assert f["n_nube"] == 15 and f["percentil"] == 20.0
    assert f["rango_scs_comparable_m3s"] == [199.75, 473.56]
    assert f["fuera_rango_scs"] is True
    assert any(a.startswith("Tr 100: Q HidroFlow 135.60") for a in r["avisos"])
    assert ci.percentil([1, 2, 3, 4], 2) == 37.5


def test_decision_46_nivel_y_factor(doc):
    assert [ci.nivel_por_registros(doc, n)["nivel"] for n in (0, 9, 10, 25, 26)] == ["I", "I", "II", "II", "III"]
    scs = ci.metodos_motor_scs(QP_C3)
    # Hoy el motor calcula una sola naturaleza → nivel I ×2 aunque haya sensibilidad.
    dn = ci.diseno_normativo(doc, scs, 0, True)
    assert (dn["nivel"], dn["naturalezas_motor"], dn["factor"]) == ("I", ["hidrograma_sintetico"], 2.0)
    assert "tiene 1" in dn["motivo_factor"] and "p. 3-75" in dn["cita"]
    f = {x["tr"]: x for x in dn["filas"]}["100"]
    assert (f["estimacion_central_m3s"], f["envolvente_m3s"], f["q_diseno_normativo_m3s"]) == (135.6, 135.6, 271.2)
    assert all(x["q_diseno_normativo_m3s"] == round(2 * x["estimacion_central_m3s"], 2) for x in dn["filas"])
    assert ci.diseno_normativo(doc, scs, 0, False)["factor"] == 2.0
    assert ci.diseno_normativo(doc, scs, 15, True)["factor"] == 1.5
    assert ci.diseno_normativo(doc, scs, 30, False)["factor"] == 1.0
    # Caso futuro: dos naturalezas calculadas por el motor → ×1 solo con sensibilidad.
    dos = scs + [{"id": "motor_racional", "metodo": "racional (hipotético)", "naturaleza": "racional",
                  "qp": [{"Tr": r["Tr"], "Qp_m3s": r["Qp_m3s"] * 1.1} for r in QP_C3]}]
    assert ci.diseno_normativo(doc, dos, 0, True)["factor"] == 1.0
    assert ci.diseno_normativo(doc, dos, 0, False)["factor"] == 2.0
    assert ci.sensibilidad_en_tormenta({"arc": {"sensibilidad": [{"arc": a} for a in ("I", "II", "III")]},
                                        "sensibilidad_duracion": {"x": 1}})
    assert not ci.sensibilidad_en_tormenta({"arc": {"sensibilidad": [{"arc": "II"}]}})
    assert ci.anios_registro({"eventos": []}, "a" * 64) == 0


def test_decision_46_nube_no_entra_al_normativo(doc):
    scs = ci.metodos_motor_scs(QP_C3)
    dn = ci.diseno_normativo(doc, scs, 0, True)
    assert dn["nube_de_terceros_en_normativo"] is False
    ids_nube = {s["id"] for s in doc["nube"]}
    assert all(x["envolvente_metodo"] == "hidroflow_scs_cn" not in ids_nube for x in dn["filas"])
    valores_nube = {q / 100 for s in doc["nube"] for q in s["q_centesimas_m3s"]}
    assert not any(x["envolvente_m3s"] in valores_nube for x in dn["filas"])
    inflada = dict(doc, nube=[dict(s, q_centesimas_m3s=[10 * q for q in s["q_centesimas_m3s"]]) for s in doc["nube"]])
    assert ci.diseno_normativo(inflada, scs, 0, True)["filas"] == dn["filas"]
    assert ci.diseno_normativo(dict(doc, nube=[]), scs, 0, True)["filas"] == dn["filas"]
    c3 = next(s for s in doc["nube"] if s["id"] == "piom_t217_corrida_3")
    with pytest.raises(ci.ContrasteIguanaError, match="nube de terceros"):
        ci.diseno_normativo(doc, scs + [{"id": c3["id"], "naturaleza": "hidrograma_sintetico", "qp": []}], 0, True)
    with pytest.raises(ci.ContrasteIguanaError, match="sin métodos"):
        ci.diseno_normativo(doc, [], 0, True)


def test_decision_47_arbol_y_cierre(doc):
    a = ci.arbol_subcuencas(doc)
    assert a["total_centesimas_km2"] == 5099 and a["residual_centesimas_km2"] == 743
    assert len(a["hojas"]) == 27 and a["cierre_ok"] and a["cierre_area_rel"] == 0
    restos = {h["nombre"]: h["area_centesimas_km2"] for h in a["hojas"] if h["tipo"] == "resto_microcuenca"}
    assert restos == {"La Gómez (resto)": 67, "La García (resto)": 48, "La Puerta (resto)": 39,
                      "La Merced (resto)": 32, "El Hato (resto)": 117}
    d = copy.deepcopy(doc)
    next(s for s in d["subcuencas"] if s["nombre"] == "La Corcovada")["area_centesimas_km2"] = 400
    with pytest.raises(ci.ContrasteIguanaError, match="no anidada"):
        ci.arbol_subcuencas(d)


@pytest.mark.skipif(not (RAIZ and (Path(RAIZ) / "PIOM_IGUANA").exists() and (Path(RAIZ) / "AMVA_IT_10602_IGUANA").exists()),
                    reason="sin HIDROFLOW_DATA_ROOT con PIOM_IGUANA y AMVA_IT_10602_IGUANA")
def test_builder_reproduce_el_archivo_del_repo(tmp_path):
    ruta = cc.DIR_DATOS / "build_contraste_iguana.py"
    spec = importlib.util.spec_from_file_location("build_contraste_iguana", ruta)
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    out = tmp_path / "HF_CONTRASTE_IGUANA.json"
    assert b.main(["--salida", str(out)]) == 0
    assert out.read_bytes() == ci.RUTA.read_bytes()
    # Comprobación de la imagen: una celda de CN con número NO está vacía (el detector no da falsos vacíos).
    import pymupdf
    pdf = pymupdf.open(Path(RAIZ) / "PIOM_IGUANA" / "informe" / "aplicacion" / "parte2.pdf")
    pg = pdf[b.pagina_pdf(79) - 1]
    w = next(w for w in pg.get_text("words") if w[4] == "70" and 220 < w[0] < 250)
    assert not b._celda_vacia_en_imagen(pg, pymupdf.Rect(w[0] - 10, w[1] + 1, w[2] + 10, w[1] + 12))
