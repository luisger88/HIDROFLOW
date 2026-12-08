"""Pruebas del dato gobernado HF_DIST_EPM_GT_AS_004_T4.json (R4-C4-3, decisión 38).

Distribución temporal: EPM GT-AS-004, Versión 1, Revisión 0 (2026-01-07; «Control de cambios», página 1 del
PDF), SHA-256 2da7006c…27b66eb1, "Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil",
páginas 7 y 8 de 19, y Ecuación 2 (página 7). Se comprueba el sha256_contenido, los valores leídos del PDF, la
suma de la distribución y, si el PDF está en $HIDROFLOW_DATA_ROOT/NORMAS_EPM_GT_AS_004 (solo lectura), que el
builder reproduce el archivo byte a byte.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc

DATOS = Path(__file__).resolve().parents[2] / "datos_gobernados"
RUTA = DATOS / "HF_DIST_EPM_GT_AS_004_T4.json"
SHA_PDF = "2da7006cdb192201267e8eec8acbefb3c2b78994fc95a2d8a2006def27b66eb1"

# Tiempo (%) → Precipitación Acumulada (%) leídos de la tabla 4 del PDF.
PDF_T4 = {0: "0.00", 5: "17.45", 10: "26.64", 15: "35.74", 20: "44.18", 25: "51.62", 30: "57.39", 35: "62.21",
          40: "66.35", 45: "70.09", 50: "73.57", 55: "76.79", 60: "79.86", 65: "82.70", 70: "85.36", 75: "87.84",
          80: "90.11", 85: "92.16", 90: "93.90", 95: "95.32", 100: "100.00"}
PDF_EC2 = ["+3.820399E-8", "-1.104784E-5", "+1.278006E-3", "-7.958462E-2", "+3.400981"]


@pytest.fixture(scope="module")
def doc():
    return json.loads(RUTA.read_text(encoding="utf-8"))


def _builder():
    spec = importlib.util.spec_from_file_location("build_dist_epm_gt_as_004", DATOS / "build_dist_epm_gt_as_004.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hash_fuente_e_identidad(doc):
    assert doc["identificador"] == "HF_DIST_EPM_GT_AS_004_T4"
    assert doc["sha256_contenido"] == cc.sha256_contenido(doc)
    f = doc["fuente"]
    assert f["sha256"] == SHA_PDF
    assert f["control_de_cambios"] == {"version": 1, "revision": 0, "fecha": "2026-01-07", "naturaleza": "Creación"}
    assert f["control_de_cambios_pagina_pdf"] == 1
    assert "Versión 1, Revisión 0" in f["identidad"] and SHA_PDF in f["identidad"]
    assert f["observacion_nombre_archivo"] == ("El nombre del archivo dice «RevA»; la identidad del documento la fija "
                                               "el SHA-256, no el nombre.")
    assert f["tabla"] == "Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil"
    assert f["paginas_pdf"] == [7, 8]
    assert doc["decision"]["numero"] == 38


def test_valores_del_pdf_y_ecuacion_2(doc):
    b = _builder()
    assert {r[0]: r[1] for r in doc["tabla"]} == {t: b.centesimas(p) for t, p in PDF_T4.items()}
    assert [t["coeficiente"] for t in doc["ecuacion_2"]["terminos"]] == PDF_EC2


def test_distribucion_suma_uno_y_polinomio_no(doc):
    t = doc["tabla"]
    incrementos = [b[1] - a[1] for a, b in zip(t, t[1:])]
    assert sum(incrementos) == 10000 and all(x > 0 for x in incrementos)
    coef = [float(c["coeficiente"]) for c in doc["ecuacion_2"]["terminos"]]
    p100 = sum(c * 100 ** g for c, g in zip(coef, (5, 4, 3, 2, 1)))
    assert abs(p100 - 99.5138) < 1e-3          # el polinomio pierde el 0,49 % de P


def test_extraccion_rechaza_tabla_incompleta_o_formato():
    b = _builder()
    with pytest.raises(b.IngestaError):
        b.validar_filas([(0, 0), (5, 1745), (100, 10000)])
    with pytest.raises(b.IngestaError):
        b.validar_filas([(5 * k, 500 * k) for k in range(20)] + [(100, 9999)])
    with pytest.raises(b.IngestaError):
        b.centesimas("17,45")
    with pytest.raises(b.IngestaError):
        b.emparejar([(10.0, "5")], [(30.0, "17.45")], "prueba")


@pytest.mark.skipif(not os.environ.get("HIDROFLOW_DATA_ROOT")
                    or not (Path(os.environ.get("HIDROFLOW_DATA_ROOT", ".")) / "NORMAS_EPM_GT_AS_004").is_dir(),
                    reason="sin HIDROFLOW_DATA_ROOT/NORMAS_EPM_GT_AS_004 (el PDF no está en el repo)")
def test_builder_reproduce_el_archivo_desde_el_pdf(doc):
    pytest.importorskip("pymupdf")
    b = _builder()
    nuevo = b.construir(Path(os.environ["HIDROFLOW_DATA_ROOT"]) / "NORMAS_EPM_GT_AS_004")
    assert nuevo == doc
    texto = json.dumps(nuevo, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    assert texto.encode("utf-8") == RUTA.read_bytes()
