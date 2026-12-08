"""Pruebas de hf_geo.contraste_pomca y del dato gobernado HF_POMCA_CAUDALES_MAX (R4-C3-7, decisión 32 (d)).

Dato del repo (hash, método del POMCA citado, La Iguana 2701-01-076); correspondencia por solape mutuo ≥ 90 %;
tabla de contraste con advertencia fuera de 0,5-2; archivo alterado → error. Con HIDROFLOW_DATA_ROOT: la GDB del
POMCA verificada por su manifiesto (una subcuenca contra sí misma corresponde; la mitad de una no) y el builder
reproduce el archivo del repo byte a byte desde el Tomo II y la hoja de cálculo.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import box

from hf_geo import catalogo_cn as cc
from hf_geo import condiciones_d31 as cd
from hf_geo import contraste_pomca as cp
from hf_geo import producir_hsg as ph

RAIZ = os.environ.get("HIDROFLOW_DATA_ROOT")
GDB = Path(RAIZ) / ph.GDB_POMCA if RAIZ else None
CON_DATOS = pytest.mark.skipif(not (GDB and GDB.exists()), reason="sin HIDROFLOW_DATA_ROOT con la GDB del POMCA")


@pytest.fixture(scope="module")
def pomca():
    return cp.cargar_pomca()


@pytest.fixture(scope="module")
def crit():
    return cd.criterio(cd.cargar(), "d")


def test_dato_del_repo(pomca):
    assert pomca["identificador"] == "HF_POMCA_CAUDALES_MAX" and pomca["sha256_contenido"] == cc.sha256_contenido(pomca)
    assert pomca["tr"] == ["2.33", "5", "10", "15", "20", "30", "50", "100", "500"]
    m = pomca["metodo_pomca"]
    assert m["usa_scs_cn"] is False and m["usa_idf"] is False and "Lognormal" in m["descripcion"]
    assert "páginas PDF 262-266" in m["cita"]
    # Tabla 81 (PDF 263-264): máximos instantáneos anuales; periodos de la tabla 53 (PDF 207)
    assert m["tipo_caudal"] == "maximo_instantaneo_anual" and "Tabla 81" in m["tipo_caudal_evidencia"]
    est = {e["nombre"]: (e["periodo"], e["n_maximos_anuales"], e["media_centesimas_m3s"]) for e in m["estaciones"]}
    assert est == {"Ancón Sur": ("1988-2000", 13, 1642), "Caldas": ("1980-1987", 8, 1765),
                   "Girardota": ("1995-2003", 9, 10661), "Hatillo": ("1981-2003", 23, 13223),
                   "La Salada": ("1972-1986", 15, 853), "Yarumito": ("1981-2003", 23, 17155)}
    assert len(pomca["subcuencas"]) == 68
    ig = cp.subcuenca_por_nombre(pomca, "Q. LA IGUANA")
    assert (ig["codigo_nss"], ig["consecutivo"], ig["codigo_hoja"]) == ("2701-01-076", 20, "2701-01-20")
    assert ig["q_centesimas_m3s"] == [845, 1109, 1328, 1453, 1541, 1665, 1822, 2037, 2553]
    assert pomca["fuente"]["sha256_pdf"] == "bc3f1ef5ce3d4733f98e683474b6463e03eaa0a29e4f7be885a5aeacb369ec40"
    assert pomca["fuente"]["sha256_hoja"] == "fe1a2b74b723b51b318330446cce868398016f919be717ef0c33abb8497b2aaa"


def test_nombre_sin_subcuenca_da_error(pomca):
    with pytest.raises(cp.ContrastePOMCAError, match="no está en la tabla 35"):
        cp.subcuenca_por_nombre(pomca, "Q. INVENTADA")
    assert cp.normalizar_nombre(" q.  la  iguaná ") == "Q. LA IGUANA"
    assert cp.normalizar_nombre("Q. DOÑA MARÍA") == "Q. DOÑA MARIA"


@pytest.mark.parametrize("ancho,corresponde", [(1000, True), (1100, True), (1112, False), (2000, False)])
def test_correspondencia_por_solape_mutuo(pomca, crit, ancho, corresponde):
    subs = gpd.GeoDataFrame({"NOMENCLAT": ["Q. LA IGUANÁ"]}, geometry=[box(0, 0, ancho, 1000)], crs="EPSG:32618")
    r = cp.correspondencia(box(0, 0, 1000, 1000), subs, pomca, crit["correspondencia"])
    assert r["corresponde"] is corresponde
    assert r["candidatos"][0]["fraccion_subcuenca_pomca_pct"] == round(100 * 1000 / ancho, 2)
    assert (r["subcuenca"] or {}).get("codigo_nss") == ("2701-01-076" if corresponde else None)


def test_correspondencia_sin_solape(pomca, crit):
    subs = gpd.GeoDataFrame({"NOMENCLAT": ["Q. LA IGUANÁ"]}, geometry=[box(5000, 0, 6000, 1000)], crs="EPSG:32618")
    r = cp.correspondencia(box(0, 0, 1000, 1000), subs, pomca, crit["correspondencia"])
    assert not r["corresponde"] and r["candidatos"] == [] and "no se solapa" in r["motivo"]


def test_tabla_contraste(pomca):
    q = [{"Tr": 2.33, "Qp_m3s": 16.0}, {"Tr": 10, "Qp_m3s": 13.28}, {"Tr": 25, "Qp_m3s": 20.0},
         {"Tr": 100, "Qp_m3s": 10.0}]
    t = cp.tabla_contraste(pomca, "2701-01-076", q, 2.0, 0.5)
    assert [(f["tr"], f["q_pomca_m3s"], f["razon"], f["advertencia"]) for f in t["filas"]] == [
        (2.33, 8.45, round(16 / 8.45, 3), False), (10, 13.28, 1.0, False), (100, 20.37, round(10 / 20.37, 3), True)]
    assert t["filas"][1]["diferencia_pct"] == 0 and t["tr_sin_valor_pomca"] == [25]
    assert len(t["advertencias"]) == 1 and "Tr 100" in t["advertencias"][0]
    assert t["tipo_caudal_pomca"] == "maximo_instantaneo_anual" and "sin conversión" in t["comparabilidad"]
    with pytest.raises(cp.ContrastePOMCAError, match="periodos de retorno comunes"):
        cp.tabla_contraste(pomca, "2701-01-076", [{"Tr": 25, "Qp_m3s": 1.0}], 2.0, 0.5)


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda d: d["subcuencas"][0].update(q_centesimas_m3s=[1, 2]), "q_centesimas_m3s"),
    (lambda d: d["subcuencas"][0].update(nombre_normalizado="OTRA"), "nombre_normalizado"),
    (lambda d: d["fuente"].update(sha256_pdf="x"), "sha256_pdf"),
    (lambda d: d["metodo_pomca"].pop("usa_scs_cn"), "metodo_pomca"),
    (lambda d: d["metodo_pomca"].update(tipo_caudal="otro"), "tipo_caudal"),
])
def test_validacion(tmp_path, pomca, cambio, mensaje):
    d = copy.deepcopy(pomca)
    cambio(d)
    p = tmp_path / "p.json"
    p.write_text(json.dumps(cc.con_hash(d), ensure_ascii=False), encoding="utf-8")
    with pytest.raises(cp.ContrastePOMCAError, match=mensaje):
        cp.cargar_pomca(p)


def test_archivo_alterado_da_error(tmp_path):
    t = cp.RUTA_POMCA.read_text(encoding="utf-8").replace('"Q. LA IGUANÁ"', '"Q. LA IGUANA"', 1)
    p = tmp_path / "HF_POMCA_CAUDALES_MAX.json"
    p.write_text(t, encoding="utf-8")
    with pytest.raises(cp.ContrastePOMCAError, match="sha256_contenido no coincide"):
        cp.cargar_pomca(p)


# ---------------------------------------------------------------------------------------------
# Con los datos (solo lectura)

@CON_DATOS
def test_gdb_real_subcuenca_contra_si_misma_y_la_mitad(tmp_path, pomca, crit):
    import pyogrio
    import shapely

    sub = pyogrio.read_dataframe(str(GDB), layer="CuencaHidrografica")
    sub = ph._crs_horizontal(sub)
    ig = sub[sub["NOMENCLAT"].map(cp.normalizar_nombre) == "Q. LA IGUANA"].to_crs(ph.CRS_TRABAJO)
    geom = shapely.make_valid(shapely.force_2d(ig.geometry.values[0]))
    entera, mitad = tmp_path / "entera.geojson", tmp_path / "mitad.geojson"
    gpd.GeoDataFrame({"id": [1]}, geometry=[geom], crs=ph.CRS_TRABAJO).to_crs("EPSG:4326").to_file(entera)
    x0, y0, x1, y1 = geom.bounds
    gpd.GeoDataFrame({"id": [1]}, geometry=[geom.intersection(box(x0, y0, (x0 + x1) / 2, y1))],
                     crs=ph.CRS_TRABAJO).to_crs("EPSG:4326").to_file(mitad)
    r = cp.evaluar_cuenca(entera, GDB, crit, pomca=pomca)           # verifica la capa con el manifiesto
    assert r["corresponde"] and r["subcuenca"]["codigo_nss"] == "2701-01-076"
    assert r["candidatos"][0]["fraccion_cuenca_hidroflow_pct"] >= 99.9
    v = r["evidencia"]["capa"]["verificacion_sha256"]
    assert v["manifiesto"]["archivo"] == "MANIFIESTO_SHA256.csv" and v["archivos"]
    r = cp.evaluar_cuenca(mitad, GDB, crit, pomca=pomca)
    assert not r["corresponde"] and r["candidatos"][0]["codigo_nss"] == "2701-01-076"
    assert r["candidatos"][0]["fraccion_subcuenca_pomca_pct"] < 90


@pytest.mark.skipif(not (RAIZ and (Path(RAIZ) / "HIDROLOGIA_POMCA_ABURRA").exists()),
                    reason="sin HIDROFLOW_DATA_ROOT con HIDROLOGIA_POMCA_ABURRA")
def test_builder_reproduce_el_archivo_del_repo(tmp_path):
    ruta = cc.DIR_DATOS / "build_pomca_caudales_max.py"
    spec = importlib.util.spec_from_file_location("build_pomca_caudales_max", ruta)
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    out = tmp_path / "HF_POMCA_CAUDALES_MAX.json"
    assert b.main(["--salida", str(out)]) == 0
    assert out.read_bytes() == cp.RUTA_POMCA.read_bytes()
