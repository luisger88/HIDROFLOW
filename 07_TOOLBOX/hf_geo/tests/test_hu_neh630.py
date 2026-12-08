"""Pruebas del dato gobernado HF_HU_NEH630_T16_1.json (R4-C4-2, decisión 36).

HU adimensional curvilíneo: NEH-630 cap. 16 (210-VI-NEH, marzo 2007), tabla 16-1, página impresa 16-4, y
ecuaciones 16A-6, 16A-7, 16A-9 y 16A-13 del apéndice 16A. Se comprueba el sha256_contenido, valores leídos
del PDF, el área de la tabla (factor de pico 483,4 que declara el documento) y, si el PDF está en
$HIDROFLOW_DATA_ROOT/NORMAS_NRCS_NEH630 (solo lectura), que el builder reproduce el archivo byte a byte.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc

DATOS = Path(__file__).resolve().parents[2] / "datos_gobernados"
RUTA = DATOS / "HF_HU_NEH630_T16_1.json"
SHA_PDF = "315d67fd890d0b9213b925e3bb087fa4e87ccd2d9c90ab42f55be43b3bab7fc8"

# t/Tp: (q/qp, Qa/Q) leídos de la tabla 16-1 del PDF.
PDF_T16_1 = {
    "0": (".000", ".000"), ".1": (".030", ".001"), ".5": (".470", ".065"), "1.0": ("1.000", ".375"),
    "1.5": (".680", ".705"), "2.0": (".280", ".871"), "2.4": (".147", ".934"), "3.0": (".055", ".977"),
    "4.0": (".011", ".997"), "4.5": (".005", " .999"), "5.0": (".000", "1.000"),
}


@pytest.fixture(scope="module")
def doc():
    return json.loads(RUTA.read_text(encoding="utf-8"))


def _builder():
    spec = importlib.util.spec_from_file_location("build_hu_neh630", DATOS / "build_hu_neh630.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hash_y_fuente(doc):
    assert doc["identificador"] == "HF_HU_NEH630_T16_1"
    assert doc["sha256_contenido"] == cc.sha256_contenido(doc)
    f = doc["fuente"]
    assert f["sha256"] == SHA_PDF
    assert f["edicion"] == "210-VI-NEH, March 2007"
    assert f["pagina_impresa"] == "16-4" and f["pagina_pdf"] == 12
    assert f["tabla"].startswith("Table 16-1")
    e = doc["ecuaciones"]
    assert e["factor_pico"]["prf"] == 484 and e["factor_pico"]["pagina_impresa"] == "16A-2"
    assert e["tiempo_al_pico"]["lag_sobre_tc_milesimas"] == 600
    assert e["intervalo"]["dd_sobre_tc_milesimas"] == 133 and e["intervalo"]["pagina_impresa"] == "16A-3"
    assert doc["decision"]["numero"] == 36


def test_valores_del_pdf(doc):
    b = _builder()
    tabla = {r[0]: (r[1], r[2]) for r in doc["tabla"]}
    for t, (q, qa) in PDF_T16_1.items():
        assert tabla[b.milesimas(t)] == (b.milesimas(q), b.milesimas(qa.strip())), t
    assert [r[0] for r in doc["tabla"]] == b.secuencia_t_tp()
    assert len(tabla) == 33


def test_area_de_la_tabla_da_el_factor_de_pico_del_documento(doc):
    t = doc["tabla"]
    area = sum((b[0] - a[0]) / 1000 * (a[1] + b[1]) / 2000 for a, b in zip(t, t[1:]))
    # El documento (p. 16A-2): la tabla 16-1 tiene un factor de pico de 483,4 por redondeo (484 el triángulo).
    assert abs(645.33 / area - 483.4) < 0.5


def test_extraer_filas_rechaza_tabla_incompleta():
    b = _builder()
    with pytest.raises(b.IngestaError):
        b.extraer_filas("Table 16–1\nRatios for dimensionless unit hydrograph and\nmass curve\n(Qa/Q)\n"
                        "0 .000 .000\n .1 .030 .001")
    with pytest.raises(b.IngestaError):
        b.milesimas("1,5")


@pytest.mark.skipif(not os.environ.get("HIDROFLOW_DATA_ROOT")
                    or not (Path(os.environ.get("HIDROFLOW_DATA_ROOT", ".")) / "NORMAS_NRCS_NEH630").is_dir(),
                    reason="sin HIDROFLOW_DATA_ROOT/NORMAS_NRCS_NEH630 (el PDF no está en el repo)")
def test_builder_reproduce_el_archivo_desde_el_pdf(doc):
    pytest.importorskip("pymupdf")
    b = _builder()
    nuevo = b.construir(Path(os.environ["HIDROFLOW_DATA_ROOT"]) / "NORMAS_NRCS_NEH630")
    assert nuevo == doc
    texto = json.dumps(nuevo, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    assert texto.encode("utf-8") == RUTA.read_bytes()
