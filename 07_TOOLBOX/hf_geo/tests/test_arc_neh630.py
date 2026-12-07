"""Pruebas del dato gobernado HF_ARC_NEH630_T10_1.json (R4-C4-1, decisión 33).

Conversión ARC II → ARC I / III: NEH-630 cap. 10 (210-VI-NEH, julio 2004), tabla 10-1, página impresa
10-6. Se comprueba el sha256_contenido, valores leídos del PDF (varios CN y el ejemplo 10-2) y, si el
PDF está disponible en $HIDROFLOW_DATA_ROOT/NORMAS_NRCS_NEH630 (solo lectura), que el builder
reproduce el archivo del repo byte a byte.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc

DATOS = Path(__file__).resolve().parents[2] / "datos_gobernados"
RUTA = DATOS / "HF_ARC_NEH630_T10_1.json"
SHA_PDF = "e12fd20d3c813dc8f8150ab92a7f31c20bab8623a51818500300ffb6392fda21"

# CN II: (ARC I, ARC III) leídos de la tabla 10-1 del PDF.
PDF_T10_1 = {
    0: (0, 0), 5: (2, 13), 25: (12, 43), 30: (15, 50), 45: (26, 65), 50: (31, 70), 51: (31, 70),
    60: (40, 78), 69: (50, 84), 74: (55, 88), 80: (63, 91), 88: (75, 95), 89: (76, 96), 95: (87, 98),
    98: (94, 99), 100: (100, 100),
}


@pytest.fixture(scope="module")
def doc():
    return json.loads(RUTA.read_text(encoding="utf-8"))


def _builder():
    spec = importlib.util.spec_from_file_location("build_arc_neh630", DATOS / "build_arc_neh630.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hash_y_fuente(doc):
    assert doc["identificador"] == "HF_ARC_NEH630_T10_1"
    assert doc["sha256_contenido"] == cc.sha256_contenido(doc)
    f = doc["fuente"]
    assert f["sha256"] == SHA_PDF
    assert f["edicion"] == "210-VI-NEH, July 2004"
    assert f["pagina_impresa"] == "10-6" and f["pagina_pdf"] == 12
    assert f["tabla"].startswith("Table 10-1")
    assert doc["decision"]["numero"] == 33


def test_valores_del_pdf(doc):
    tabla = {r[0]: (r[1], r[2]) for r in doc["tabla"]}
    for cn, esperado in PDF_T10_1.items():
        assert tabla[cn] == esperado, cn
    assert len(tabla) == 77
    assert sorted(tabla) == [0, 5, 10, 15, 20, 25, *range(30, 101)]


def test_extraer_filas_rechaza_columna_incompleta():
    b = _builder()
    with pytest.raises(b.IngestaError):
        b.extraer_filas("Table 10–1\nCurve numbers (CN) and constants for the case Ia = 0.2S\n(in)\n"
                        "100 100 100 0 0\n* For CN in column 1.")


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
