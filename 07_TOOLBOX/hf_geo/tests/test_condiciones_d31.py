"""Pruebas de hf_geo.condiciones_d31 (R4-C3-6, decisión 31): tabla gobernada HF_CN_CONDICIONES_D31.json.

(a) se evalúa desde HF_FUENTES_CN; (b)-(d) se registran con estado, evidencia y fecha; (d) "no_disponible"
solo cuenta con aceptación de Ingeniería BIAR. Archivo alterado → error.
"""
from __future__ import annotations

import copy
import json

import pytest

from hf_geo import catalogo_cn as cc
from hf_geo import condiciones_d31 as cd

COB = "cobertura_amva_2022_2023"


@pytest.fixture(scope="module")
def doc():
    return cd.cargar()


@pytest.fixture(scope="module")
def fuentes():
    return cc.cargar_fuentes()


def test_archivo_del_repo_b_c_d_pendientes(doc):
    assert doc["identificador"] == "HF_CN_CONDICIONES_D31" and doc["decision"]["numero"] == 31
    assert [c["id"] for c in doc["condiciones"]] == ["a", "b", "c", "d"]
    a, *resto = doc["condiciones"]
    assert a["evaluacion"] == "automatica" and a["estado"] is None and a["fuente_evaluacion"] == "HF_FUENTES_CN"
    assert set(a["coberturas_validas"]) == {"cobertura_amva_2022_2023", "cobertura_ideam_clc_2024"}
    for c in resto:
        assert c["estado"] == "pendiente" and c["fecha"] == "2026-12-07" and c["evidencia"] is None
    assert doc["condiciones"][3]["aceptacion_no_disponible"] is None


def test_hoy_faltan_las_cuatro(doc, fuentes):
    ev = cd.evaluar(doc, fuentes, COB)
    assert ev["estado"] == "provisional" and ev["faltantes"] == ["a", "b", "c", "d"]
    assert "no admisible" in ev["motivos"][0]


def test_a_se_evalua_desde_hf_fuentes_cn(doc, fuentes):
    f = copy.deepcopy(fuentes)
    cc.fuente(f, COB).update(admisible=True, estado="admisible", motivos_no_admisible=[])
    ev = cd.evaluar(doc, f, COB)
    assert ev["faltantes"] == ["b", "c", "d"] and ev["condiciones"][0]["estado"] == "cumplida"
    # Una cobertura de contraste no cumple (a) aunque sea admisible
    assert cd.evaluar(doc, f, "cobertura_esri_io_lulc_2024")["faltantes"][0] == "a"


def test_archivo_alterado_da_error(tmp_path):
    t = cd.RUTA_CONDICIONES.read_text(encoding="utf-8").replace('"estado": "pendiente"', '"estado": "cumplida"', 1)
    p = tmp_path / "HF_CN_CONDICIONES_D31.json"
    p.write_text(t, encoding="utf-8")
    with pytest.raises(cd.CondicionesD31Error, match="sha256_contenido no coincide"):
        cd.cargar(p)


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda d: d["condiciones"][1].update(estado="cumplida", evidencia=None), r"\(b\): cumplida sin evidencia"),
    (lambda d: d["condiciones"][2].update(estado="hecha"), r"\(c\): estado 'hecha' no válido"),
    (lambda d: d["condiciones"][2].update(fecha="7/12/2026"), r"\(c\): fecha"),
    (lambda d: d["condiciones"][0].update(estado="cumplida"), r"\(a\): se evalúa automáticamente"),
    (lambda d: d["condiciones"][1].update(aceptacion_no_disponible={"decision": "x", "fecha": "2026-12-07",
                                                                     "responsable": "BIAR"}),
     r"\(b\): solo \(d\) admite"),
    (lambda d: d["condiciones"][3].update(aceptacion_no_disponible={"decision": "x"}), r"\(d\): aceptacion"),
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
    assert "CN de C3: provisional (faltan a, b, c, d)" in capsys.readouterr().out
