"""Pruebas del dato gobernado HF_MARCO_NORMATIVO_PROPOSITO (R4-NM-2): marco normativo del caudal de diseño por propósito.

Sin datos externos: hash del contenido, reproducibilidad del build (--comprobar), lista cerrada de propósitos y de campos,
cita o "no_establecido" en cada regla (cita de menos de 15 palabras), cobertura de todos los campos y referencia válida a
HF_REQUISITOS_NORMA_EPM. Con HIDROFLOW_DATA_ROOT: SHA-256 de cada fuente contra su manifiesto, cada cita en su página o
párrafo, una cita alterada se detecta y ningún texto del bloque de destinatarios, firmas o comentarios del docx pasa al
dato (datos personales).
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
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc

TOOLBOX = Path(__file__).resolve().parents[2]
BUILD = TOOLBOX / "datos_gobernados" / "build_marco_normativo_proposito.py"
RUTA = TOOLBOX / "datos_gobernados" / "HF_MARCO_NORMATIVO_PROPOSITO.json"
RUTA_EPM = TOOLBOX / "datos_gobernados" / "HF_REQUISITOS_NORMA_EPM.json"
NE = "no_establecido"
PROPOSITOS = ["ocupacion_cauce_natural", "acotamiento_ronda_hidrica", "alcantarillado_pluvial_epm"]
RAIZ = os.environ.get("HIDROFLOW_DATA_ROOT")
CON_FUENTES = pytest.mark.skipif(
    not (RAIZ and (Path(RAIZ) / "NORMAS_MADS_RONDAS").exists() and (Path(RAIZ) / "NORMAS_AMVA_RONDAS").exists()
         and (Path(RAIZ) / "NORMAS_AMVA_OCUPACION").exists()),
    reason="sin HIDROFLOW_DATA_ROOT con NORMAS_MADS_RONDAS, NORMAS_AMVA_RONDAS y NORMAS_AMVA_OCUPACION (las fuentes no "
           "están en el repo)")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _cargar_build():
    spec = importlib.util.spec_from_file_location("build_marco_normativo_proposito", BUILD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def doc():
    return json.loads(RUTA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def epm():
    return json.loads(RUTA_EPM.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def b():
    return _cargar_build()


def _reglas(doc):
    rs = [r for p in doc["propositos"] for r in p.get("reglas", [])]
    rs += [r for p in doc["propositos"] for j in p.get("autoridad_por_jurisdiccion", {}).get("jurisdicciones", [])
           for r in j.get("reglas", [])]
    rad = doc["criterios_amva_radicado_020738"]
    return rs + [rad["naturaleza"]] + rad["lo_que_si_establece"]


# ------------------------------------------------------------------------------------------------------------ hash

def test_hash_del_contenido(doc):
    """sha256_contenido = SHA-256 del JSON canónico sin ese campo (calculado aquí, no con el código del dato)."""
    cuerpo = {k: v for k, v in doc.items() if k != "sha256_contenido"}
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert doc["sha256_contenido"] == hashlib.sha256(canon.encode("utf-8")).hexdigest()
    assert doc["sha256_contenido"] == cc.sha256_contenido(doc)
    assert doc["identificador"] == "HF_MARCO_NORMATIVO_PROPOSITO"


def test_hash_detecta_alteracion(doc):
    d = copy.deepcopy(doc)
    d["propositos"][1]["reglas"][3]["regla"] += " "
    assert cc.sha256_contenido(d) != doc["sha256_contenido"]


def test_build_reproduce_el_archivo():
    """--comprobar sin fuentes: el documento construido es byte a byte el del repo."""
    env = {k: v for k, v in os.environ.items() if k != "HIDROFLOW_DATA_ROOT"}
    r = subprocess.run([sys.executable, str(BUILD), "--comprobar"], cwd=TOOLBOX, env=env, capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "igual" in r.stdout


def test_fuentes_selladas(doc):
    for k, f in {**doc["fuentes"], **doc["fuente_excluida"]}.items():
        assert re.fullmatch(r"[0-9a-f]{64}", f["sha256"]), k
        assert f["manifiesto"] == f"{f['carpeta']}/MANIFIESTO_SHA256.csv"
    assert set(doc["fuentes"]) == {"MADS_GUIA_RONDAS_2018", "MADS_RESOLUCION_957_2018", "DECRETO_2245_2017",
                                   "MADS_GUIA_MODELACION_2018", "AMVA_RADICADO_020738", "AMVA_F_GAA_11",
                                   "AMVA_HOJA_VIDA_2023", "AMVA_DIRECTRICES_2019", "AMVA_DIRECTRICES_2012_DOC",
                                   "AMVA_ACUERDO_009_2012", "AMVA_ACUERDO_009_2012_COPIA_ONEDRIVE"}
    assert set(doc["fuente_excluida"]) == {"AMVA_GUIA_RONDAS_CP_2017"}


# ---------------------------------------------------------------------------------------------- lista cerrada

def test_lista_cerrada_de_propositos(doc, b):
    assert [p["id"] for p in doc["propositos"]] == PROPOSITOS
    assert list(b.PROPOSITOS) == PROPOSITOS
    assert set(doc["resumen"]) == set(PROPOSITOS)


def test_proposito_fuera_de_lista_se_rechaza(doc, b, epm):
    d = copy.deepcopy(doc)
    d["propositos"].append({"id": "puente_vial", "descripcion": "x", "reglas": []})
    assert any("lista cerrada" in e for e in b.validar_forma(d, epm))


def test_campos_y_exigencias_cerrados(doc, b):
    for r in _reglas(doc):
        assert r["campo"] in doc["reglas_del_dato"]["campos"], r["id"]
        assert r["exigencia"] in doc["reglas_del_dato"]["exigencia"], r["id"]
    assert set(doc["reglas_del_dato"]["campos"]) == set(b.CAMPOS)


def test_cada_proposito_cubre_todos_los_campos(doc):
    campos = set(doc["reglas_del_dato"]["campos"])
    for p in doc["propositos"]:
        if "reglas" in p:
            assert {r["campo"] for r in p["reglas"]} == campos, p["id"]
        else:
            assert set(p["referencia"]["requisitos_por_campo"]) == campos, p["id"]


def test_ids_unicos(doc):
    ids = [r["id"] for r in _reglas(doc)]
    assert len(ids) == len(set(ids))


# ------------------------------------------------------------------------------------- cita o "no_establecido"

def test_cada_regla_tiene_cita_o_no_establecido(doc):
    fuentes = doc["fuentes"]
    for r in _reglas(doc):
        if r["cita"] == NE:
            assert r["exigencia"] == NE and r.get("razon"), r["id"]
            assert "citas_adicionales" not in r, r["id"]
            continue
        assert r["exigencia"] != NE, r["id"]
        for c in [r["cita"]] + r.get("citas_adicionales", []):
            f = fuentes[c["fuente"]]
            assert c["numeral"], r["id"]
            assert 1 <= len(c["cita_textual"].split()) < 15, (r["id"], c["cita_textual"])
            if f["tipo"] == "docx":
                assert isinstance(c["parrafo_docx"], int) and 1 <= c["parrafo_docx"] <= f["parrafos_docx"]
                assert "pagina_pdf" not in c
            else:
                assert isinstance(c["pagina_pdf"], int) and 1 <= c["pagina_pdf"] <= f["paginas_pdf"]


def test_regla_sin_cita_ni_razon_se_rechaza(doc, b, epm):
    d = copy.deepcopy(doc)
    r = d["propositos"][0]["reglas"][0]
    r["cita"], r["exigencia"] = NE, NE
    r.pop("razon", None)
    assert any(r["id"] in e for e in b.validar_forma(d, epm))
    d = copy.deepcopy(doc)
    d["propositos"][1]["reglas"][0]["cita"]["cita_textual"] = " ".join(["palabra"] * 15)
    assert any("15 palabras" in e for e in b.validar_forma(d, epm))


def test_validar_forma_del_archivo(doc, b, epm):
    assert b.validar_forma(doc, epm) == []


def test_valores_tr(doc):
    """Tr de las fuentes: 15 y 100 (ronda), 100 (estructuras hidráulicas) y 15 para la mancha (infraestructura lineal)."""
    res = doc["resumen"]
    assert res["acotamiento_ronda_hidrica"]["tr_diseno_anios"] == [15, 100]
    assert res["ocupacion_cauce_natural"]["tr_diseno_anios"] == [100]
    assert 15 in res["ocupacion_cauce_natural"]["tr_adicionales_anios"]
    for p in ("ocupacion_cauce_natural", "acotamiento_ronda_hidrica"):
        assert "numero_metodos_envolvente" in res[p]["campos_no_establecidos"]


def test_radicado_temas_no_establecidos(doc):
    rad = doc["criterios_amva_radicado_020738"]
    temas = {t["tema"]: t for t in rad["temas_pedidos"]}
    assert set(temas) == {"periodos_de_retorno", "metodos_hidrologicos", "numero_de_metodos", "envolvente",
                          "validacion_de_estudios_hidrologicos"}
    assert all(t["estado"] == NE and t["razon"] for t in temas.values())
    assert all(r["cita"]["fuente"] == "AMVA_RADICADO_020738" for r in [rad["naturaleza"]] + rad["lo_que_si_establece"])


# ---------------------------------------------------------------------------------------------- referencia EPM

def test_referencia_epm_valida(doc, epm):
    assert epm["sha256_contenido"] == cc.sha256_contenido(epm)
    p = next(p for p in doc["propositos"] if p["id"] == "alcantarillado_pluvial_epm")
    assert "reglas" not in p, "el propósito EPM no duplica requisitos: solo los referencia"
    ref = p["referencia"]
    assert ref["dato"] == "HF_REQUISITOS_NORMA_EPM"
    assert (TOOLBOX.parent / ref["archivo"]).resolve() == RUTA_EPM.resolve()
    assert (ref["version"], ref["sha256_contenido"]) == (epm["version"], epm["sha256_contenido"])
    ids = {r["id"] for r in epm["requisitos"]}
    for campo, v in ref["requisitos_por_campo"].items():
        assert v == NE or (v and set(v) <= ids), (campo, v)
    assert "R16" in ref["requisitos_por_campo"]["tr_diseno"] and "R47" in ref["requisitos_por_campo"]["tr_diseno"]


def test_referencia_epm_rota_se_detecta(doc, b, epm):
    d = copy.deepcopy(doc)
    d["propositos"][2]["referencia"]["requisitos_por_campo"]["tr_diseno"] = ["R99"]
    assert any("inexistentes" in e for e in b.validar_forma(d, epm))
    d = copy.deepcopy(doc)
    d["propositos"][2]["referencia"]["sha256_contenido"] = "0" * 64
    assert any("sha256_contenido de EPM" in e for e in b.validar_forma(d, epm))


# ------------------------------------------------------------------------------------------------- con fuentes

@CON_FUENTES
def test_fuentes_y_citas_verificadas(doc, b):
    assert b.verificar_fuentes(Path(RAIZ), doc) == []


@CON_FUENTES
def test_cita_alterada_se_detecta(doc, b):
    d = copy.deepcopy(doc)
    r = next(r for r in d["propositos"][1]["reglas"] if r["id"] == "AR-T4")
    r["cita"]["cita_textual"] = "al menos con 50 años de período de retorno"
    assert any("AR-T4" in e for e in b.verificar_fuentes(Path(RAIZ), d))
    d = copy.deepcopy(doc)
    rad = d["criterios_amva_radicado_020738"]["lo_que_si_establece"][1]
    rad["cita"]["parrafo_docx"] += 1
    assert any(rad["id"] in e for e in b.verificar_fuentes(Path(RAIZ), d))


@CON_FUENTES
def test_sin_datos_personales_del_radicado(doc):
    """Ningún párrafo de destinatario, firmas, copias ni comentarios del docx aparece en el dato."""
    f = doc["fuentes"]["AMVA_RADICADO_020738"]
    z = zipfile.ZipFile(Path(RAIZ) / f["carpeta"] / f["archivo"])

    def parrafos(n):
        return [re.sub(r"\s+", " ", "".join(t.text or "" for t in p.iter(W + "t"))).strip()
                for p in ET.fromstring(z.read(n)).iter(W + "p")]

    cuerpo = parrafos("word/document.xml")
    asunto = next(i for i, t in enumerate(cuerpo) if t.startswith("Asunto:"))
    cierre = next(i for i, t in enumerate(cuerpo) if t.startswith("Cordialmente"))
    sensibles = cuerpo[:asunto] + cuerpo[cierre:] + parrafos("word/comments.xml")
    texto = RUTA.read_text(encoding="utf-8")
    fuera = [t for t in sensibles if len(t) > 12 and t in texto]  # > 12: excluye rótulos como «Medellín,»
    assert fuera == []


# ------------------------------------------------------------------------------------- R4-NM-3: AMVA por jurisdicción

def _urbano(doc):
    oc = doc["propositos"][0]
    return next(j for j in oc["autoridad_por_jurisdiccion"]["jurisdicciones"] if j["id"] == "suelo_urbano_amva")


def test_version_e_historial(doc):
    assert doc["version"] == "1.1" and doc["unidad"] == "R4-NM-3"
    assert [c["version"] for c in doc["cambios"]] == ["1.0", "1.1"]


def test_amva_en_suelo_urbano_y_mads_fuera(doc):
    js = doc["propositos"][0]["autoridad_por_jurisdiccion"]["jurisdicciones"]
    assert [j["id"] for j in js] == ["suelo_urbano_amva", "fuera_del_perimetro_urbano"]
    u, fuera = js
    assert u["regla_de_jurisdiccion"] == "AMVA-17"
    assert next(r for r in u["reglas"] if r["id"] == "AMVA-17")["cita"]["fuente"] == "AMVA_RADICADO_020738"
    assert fuera["autoridad"] == NE and fuera["razon"]
    ids_mads = {r["id"] for r in doc["propositos"][0]["reglas"]}
    assert set(fuera["reglas_vigentes"]) <= ids_mads


def test_reglas_amva_citan_pagina_de_pdf_de_fuentes_amva(doc):
    for r in _urbano(doc)["reglas"]:
        assert r["cita"] != NE, r["id"]
        for c in [r["cita"]] + r.get("citas_adicionales", []):
            assert c["fuente"].startswith("AMVA_"), r["id"]
            assert ("parrafo_docx" in c) == (doc["fuentes"][c["fuente"]]["tipo"] == "docx"), r["id"]


def test_lista_de_tr_de_f_gaa_11_y_del_documento_tecnico(doc):
    reglas = {r["id"]: r for r in _urbano(doc)["reglas"]}
    assert reglas["AMVA-02"]["valores"]["tr_anios_lista"] == [2.33, 5, 10, 25, 50, 100]
    assert reglas["AMVA-02"]["cita"]["pagina_pdf"] == 3
    assert reglas["AMVA-07"]["valores"]["tr_anios_lista"] == [2.33, 10, 25, 50, 100, 500]
    assert reglas["AMVA-08"]["valores"]["metodos_minimos"] == 4
    assert reglas["AMVA-05"]["valores"]["mayoracion_porcentaje"] == 40


def test_las_reglas_amva_no_estan_en_reglas_mads(doc):
    """El motor lee reglas[] para los Tr del marco: las del AMVA van aparte y no los cambian."""
    assert not any(r["id"].startswith("AMVA-") for r in doc["propositos"][0]["reglas"])


def test_fuentes_amva_sin_hash_tecleado_en_el_build(b):
    """El código del build no trae SHA-256 de las fuentes de NORMAS_AMVA_OCUPACION: salen del manifiesto."""
    for k, f in b.FUENTES_AMVA.items():
        assert "sha256" not in f and "bytes" not in f, k
    texto = BUILD.read_text(encoding="utf-8")
    bloque = texto[texto.index("FUENTES_AMVA = {"): texto.index("FUENTES.update(FUENTES_AMVA)")]
    bloque += texto[texto.index("FUENTES_NO_NORMATIVAS = {"): texto.index("# ----", texto.index("FUENTES_NO_NORMATIVAS = {"))]
    assert not re.search(r"[0-9a-fA-F]{64}", bloque)


def test_fuentes_no_normativas_clasificadas(doc):
    ns = doc["fuentes_no_normativas_amva"]
    assert len(ns) == 6 and all(n["naturaleza"] == "interna" and re.fullmatch(r"[0-9a-f]{64}", n["sha256"]) for n in ns)
    assert all(f["naturaleza"] in ("normativa", "historica") for k, f in doc["fuentes"].items() if k.startswith("AMVA_")
               and k != "AMVA_RADICADO_020738")


def test_oficio_con_datos_personales_no_se_cita(doc):
    assert not any("Documentacion" in k for k in doc["fuentes"])
    assert not any(r["cita"] != NE and "Documentacion" in str(r["cita"]) for r in _reglas(doc))


def test_cita_amva_alterada_se_detecta_sin_fuentes_en_la_forma(doc, b, epm):
    d = copy.deepcopy(doc)
    r = _urbano(d)["reglas"][0]
    r["cita"]["cita_textual"] = " ".join(["palabra"] * 15)
    assert any(r["id"] in e for e in b.validar_forma(d, epm))


@CON_FUENTES
def test_amva_hash_recalculado_contra_manifiesto(doc, b):
    for k, f in doc["fuentes"].items():
        if not k.startswith("AMVA_") or k == "AMVA_RADICADO_020738":
            continue
        ruta = Path(RAIZ) / f["carpeta"] / f["archivo"]
        assert hashlib.sha256(ruta.read_bytes()).hexdigest() == f["sha256"], k
        assert ruta.stat().st_size == f["bytes"], k
    assert b.verificar_fuentes(Path(RAIZ), doc) == []


@CON_FUENTES
def test_cita_amva_alterada_se_detecta(doc, b):
    d = copy.deepcopy(doc)
    _urbano(d)["reglas"][1]["cita"]["cita_textual"] = "crecientes con períodos de retorno de 2.33, 10 y 100 años"
    assert any("AMVA-02" in e for e in b.verificar_fuentes(Path(RAIZ), d))
