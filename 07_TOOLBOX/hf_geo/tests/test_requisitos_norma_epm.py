"""Pruebas del dato gobernado HF_REQUISITOS_NORMA_EPM (R4-NM-1): requisitos de caudal de diseño pluvial de EPM GD-AS002.

Sin datos externos: hash del contenido, reproducibilidad del build (--comprobar) y forma de cada requisito (página y
numeral, o "no_establecido"; cita de menos de 15 palabras). Con HIDROFLOW_DATA_ROOT/NORMAS_EPM: SHA-256 del PDF contra
el manifiesto y cada cita en su página; una cita alterada se detecta.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc

TOOLBOX = Path(__file__).resolve().parents[2]
BUILD = TOOLBOX / "datos_gobernados" / "build_requisitos_norma_epm.py"
RUTA = TOOLBOX / "datos_gobernados" / "HF_REQUISITOS_NORMA_EPM.json"
NE = "no_establecido"
RAIZ = os.environ.get("HIDROFLOW_DATA_ROOT")
DIR_PDF = Path(RAIZ) / "NORMAS_EPM" if RAIZ else None
CON_PDF = pytest.mark.skipif(not (DIR_PDF and (DIR_PDF / "GD-AS002-NormaDisenoAlcantarillado_RevB.pdf").exists()),
                             reason="sin HIDROFLOW_DATA_ROOT/NORMAS_EPM (el PDF no está en el repo)")


def _cargar_build():
    spec = importlib.util.spec_from_file_location("build_requisitos_norma_epm", BUILD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def doc():
    return json.loads(RUTA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def b():
    return _cargar_build()


def test_hash_del_contenido(doc):
    """sha256_contenido = SHA-256 del JSON canónico sin ese campo (calculado aquí, no con el código del dato)."""
    cuerpo = {k: v for k, v in doc.items() if k != "sha256_contenido"}
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert doc["sha256_contenido"] == hashlib.sha256(canon.encode("utf-8")).hexdigest()
    assert doc["sha256_contenido"] == cc.sha256_contenido(doc)
    assert doc["identificador"] == "HF_REQUISITOS_NORMA_EPM"


def test_hash_del_pdf_registrado(doc):
    f = doc["fuente"]
    assert f["sha256"] == "f2d6f9e3428015ebc3b39b4181fcb2bcfbcc9c06edc34d051329389cac30147f"
    assert re.fullmatch(r"[0-9a-f]{64}", f["sha256"])
    assert f["bytes"] == 3316415 and f["paginas_pdf"] == 204
    assert f["codigo"] == "GD-AS002"
    assert f["control_de_cambios"][-1] == {"version": 2, "revision": 0, "fecha": "2025-02-14",
                                           "naturaleza": "Actualización Anexo 6.1 y capítulo 8.6"}


def test_comprobar_reproduce_el_archivo_del_repo():
    entorno = {k: v for k, v in os.environ.items() if k != "HIDROFLOW_DATA_ROOT"}
    r = subprocess.run([sys.executable, str(BUILD), "--comprobar"], capture_output=True, text=True, check=False,
                       env=entorno)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "igual" in r.stdout


def test_comprobar_detecta_un_archivo_alterado(tmp_path):
    alterado = tmp_path / "x.json"
    alterado.write_text(RUTA.read_text(encoding="utf-8").replace("\"R04\"", "\"R4\"", 1), encoding="utf-8")
    entorno = {k: v for k, v in os.environ.items() if k != "HIDROFLOW_DATA_ROOT"}
    r = subprocess.run([sys.executable, str(BUILD), "--comprobar", "--salida", str(alterado)], capture_output=True,
                       text=True, check=False, env=entorno)
    assert r.returncode == 1
    assert "DISTINTO" in r.stdout


def test_cada_requisito_tiene_pagina_y_numeral_o_no_establecido(doc):
    """Regla de la unidad, comprobada aquí sin el código del build."""
    assert len(doc["requisitos"]) >= 40
    ids = [r["id"] for r in doc["requisitos"]]
    assert len(ids) == len(set(ids))
    for r in doc["requisitos"]:
        campos = (r["numeral"], r["pagina_pdf"], r["pagina_impresa"])
        if NE in campos:
            assert campos == (NE, NE, NE), r["id"]
            assert r["exigencia"] == NE and r["cita_textual"] is None, r["id"]
            continue
        assert isinstance(r["numeral"], str) and r["numeral"].strip(), r["id"]
        assert isinstance(r["pagina_pdf"], int) and 1 <= r["pagina_pdf"] <= 204, r["id"]
        assert re.fullmatch(r"\d{1,2}-\d{2,3}", r["pagina_impresa"]), r["id"]
        assert r["exigencia"] in {"exige", "permite", "informa"}, r["id"]
        assert r["cita_textual"] and len(r["cita_textual"].split()) < 15, r["id"]


def test_no_establecidos_esperados(doc):
    """Lo que la norma no trata queda como no_establecido: envolvente, área > 2500 ha, Tc de cuencas naturales, ARC de
    diseño, factor de seguridad del caudal pluvial y cuencas rurales."""
    ne = {r["tema"] for r in doc["requisitos"] if r["exigencia"] == NE}
    assert ne == {"envolvente", "area_mayor_2500_ha", "tc_cuencas_naturales", "cn", "factor_seguridad",
                  "cuencas_rurales"}


def test_valores_clave(doc):
    por_id = {r["id"]: r for r in doc["requisitos"]}
    assert por_id["R04"]["valores"]["area_max_ha"] == 80
    assert por_id["R09"]["valores"]["area_max_ha"] == 2500 and por_id["R09"]["valores"]["area_min_centesimas_ha"] == 50
    assert [f["tr_anios"] for f in por_id["R16"]["valores"]["tabla_6_1"]] == [5, 10, 100, 100]
    assert por_id["R29"]["valores"]["tc_minimo_min"] == 3 and por_id["R30"]["valores"]["tc_maximo_min"] == 15
    assert por_id["R22"]["valores"]["tr_centesimas_anio"] == [233, 500, 1000, 2500, 5000, 10000]
    assert len(por_id["R22"]["valores"]["estaciones"]) == 14


def test_dominio_de_cada_requisito(doc):
    dominios = {"alcantarillado_urbano", "canal", "cuenca_natural", "general"}
    assert set(doc["dominios"]) == dominios
    por_id = {r["id"]: r for r in doc["requisitos"]}
    assert all(r["dominio"] in dominios for r in doc["requisitos"])
    assert {i for i, r in por_id.items() if r["dominio"] == "canal"} == {"R17", "R47"}
    for i in ("R03", "R04", "R23", "R25", "R26", "R28", "R29", "R30", "R33", "R34", "R35"):
        assert por_id[i]["dominio"] == "alcantarillado_urbano", i
    for i in ("R06", "R09", "R14", "R32", "R36", "R37", "R38", "R46"):
        assert por_id[i]["dominio"] == "cuenca_natural", i


def test_borde_del_racional_con_dos_citas(doc):
    r04 = next(r for r in doc["requisitos"] if r["id"] == "R04")
    assert r04["valores"]["dominio_racional"] == "A < 80 ha" and r04["valores"]["borde"] == "menor_que"
    assert "menor que 80" in r04["cita_textual"] and r04["pagina_pdf"] == 92
    [adic] = r04["citas_adicionales"]
    assert "máximo 80" in adic["cita_textual"] and adic["pagina_pdf"] == 93 and adic["numeral"] == "6.3"
    assert len(adic["cita_textual"].split()) < 15
    assert "ambas coinciden" in r04["notas"]


def test_cotejo_cn_con_el_catalogo_del_motor(doc):
    """Valores de la tabla A.6-2 escritos aquí a mano desde la página 107 del PDF; los del motor, leídos del catálogo."""
    cot = next(r for r in doc["requisitos"] if r["id"] == "R37")["valores"]["cotejo_con_motor"]
    cat = json.loads((TOOLBOX / "datos_gobernados" / "HF_CN_CATALOGO_TR55.json").read_text(encoding="utf-8"))
    assert cot["catalogo"]["sha256_contenido"] == cat["sha256_contenido"]
    a62 = {"comercial_85": [89, 92, 94, 95], "industrial_72": [81, 88, 91, 93], "residencial_506": [77, 85, 90, 92],
           "calles_pavimentadas": [98] * 4, "parqueaderos_techos": [98] * 4, "bosque_buena": [25, 55, 70, 77],
           "pastizales_optimas": [39, 61, 74, 80], "pastizales_pobres": [68, 79, 86, 89],
           "cultivada_sin_conservacion": [72, 81, 88, 91], "cultivada_con_conservacion": [62, 71, 78, 81]}
    for f in cot["filas"]:
        motor = [cat["filas"][f["fila_motor"]]["cn"][g] for g in "ABCD"]
        if f["fila_a_6_2"] is None:
            assert f["estado"] == "sin_fila_en_a_6_2"
            continue
        norma = a62[f["fila_a_6_2"]]
        assert f["estado"] == ("coincide" if motor == norma else "difiere"), f["fila_motor"]
    dif = {f["fila_motor"]: f["diferencias"] for f in cot["filas"] if f["estado"] == "difiere"}
    assert dif["bosque_buena"] == [{"grupo": "A", "motor": 30, "norma": 25}]
    assert len(dif["cultivos_hilera_recta_buena"]) == 4
    assert cot["estado"] == "no_cumple"


def test_solo_enteros(doc):
    """Forma canónica de los datos gobernados: ningún número no entero."""
    def recorrer(x):
        if isinstance(x, float):
            raise AssertionError(f"número no entero: {x}")
        if isinstance(x, dict):
            for v in x.values():
                recorrer(v)
        if isinstance(x, list):
            for v in x:
                recorrer(v)
    recorrer(doc)


def test_validar_forma_rechaza_requisitos_mal_formados(b, doc):
    malo = copy.deepcopy(doc)
    malo["requisitos"][0]["pagina_pdf"] = NE
    malo["requisitos"][1]["cita_textual"] = " ".join(["palabra"] * 15)
    malo["requisitos"][12]["numeral"] = "6.2.4"  # R13 no_establecido con numeral
    errores = b.validar_forma(malo)
    assert any(e.startswith("R01") for e in errores)
    assert any(e.startswith("R02") for e in errores)
    assert any(e.startswith("R13") for e in errores)
    assert b.validar_forma(doc) == []


@CON_PDF
def test_pdf_hash_y_citas_en_su_pagina(b, doc):
    man = b.leer_manifiesto(DIR_PDF)
    sha = hashlib.sha256((DIR_PDF / b.ARCHIVO_PDF).read_bytes()).hexdigest()
    assert sha == man[b.ARCHIVO_PDF]["sha256"] == doc["fuente"]["sha256"]
    assert b.verificar_pdf(DIR_PDF, doc) == []


@CON_PDF
def test_pdf_detecta_cita_alterada(b, doc):
    malo = copy.deepcopy(doc)
    malo["requisitos"][3]["cita_textual"] = "el área de la cuenca de drenaje sea menor que 90 hectáreas"
    malo["requisitos"][3]["citas_adicionales"][0]["cita_textual"] = "áreas de máximo 90 hectáreas"
    malo["requisitos"][4]["pagina_pdf"] = 94
    errores = b.verificar_pdf(DIR_PDF, malo)
    assert any(e.startswith("R04: la cita no está en la página 92") for e in errores)
    assert any(e.startswith("R04: la cita no está en la página 93") for e in errores)
    assert any(e.startswith("R05:") for e in errores)
