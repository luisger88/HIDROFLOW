"""Pruebas de R4-C3-3: tabla UCS → HSG (hf_geo.hsg_ucs) y CN ponderado por cuenca (hf_geo.producir_hsg).

Ejecutar desde 07_TOOLBOX:
  python -m pytest -p no:cacheprovider hf_geo/tests

Datos de prueba: tests/datos/pomca_amva_piezas_cuencas.json (piezas del cruce AMVA × POMCA de La Iguana,
V1 y V2, sin geometría; 20 KB) y tests/datos/hsg_cn_cuencas_c3_3c.json (cifras de producir_hsg con la tabla
HF_HSG_UCS v1.1, decisiones 22-25). Las pruebas geométricas usan capas sintéticas en tmp_path. La GDB del
POMCA no se copia al repo: la prueba que la lee se omite si no está en disco.

C3-3c (decisión 22): MQB pasa a C (1 perfil distinto). La Iguana no cambia; V1 y V2 toman la cifra que en
C3-0b era la sensibilidad MQB = C (resultados_c3_0b.json → cn_MQB_C), y la base de C3-0b queda como la
sensibilidad MQB_B.
"""
import copy
import json
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import box

from hf_geo import catalogo_cn as cc
from hf_geo import hsg_ucs as hu
from hf_geo import mapeo_corine_n3 as mc
from hf_geo import producir_hsg as ph

DATOS = Path(__file__).resolve().parent / "datos"
REPO = Path(__file__).resolve().parents[3]
RES_C3_0B = REPO / "docs" / "hidrologia" / "R4_C3" / "salidas" / "c3_0b" / "resultados_c3_0b.json"
GDB_REAL = Path(r"D:\HidroFlow\01_DEM_HIDRO") / ph.GDB_POMCA
CUENCAS = ("IGUANA", "V1", "V2")
TAX_MKA = "tipic hapludands tipic fulvudands"
DESC_MKA = "modetadamente profundos, acidos desaturados tecxtras medias baja fertilidad"


@pytest.fixture(scope="module")
def cat():
    return cc.cargar_catalogo()


@pytest.fixture(scope="module")
def mapeo(cat):
    return mc.cargar_mapeo(cat=cat)


@pytest.fixture(scope="module")
def tabla():
    return hu.cargar_tabla()


@pytest.fixture(scope="module")
def fuentes():
    return cc.cargar_fuentes()


@pytest.fixture(scope="module")
def piezas():
    return json.loads((DATOS / "pomca_amva_piezas_cuencas.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def res_c3_0b():
    return json.loads(RES_C3_0B.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ref():
    """Cifras de R4-C3-3c (producir_hsg sobre las cuencas reales, dos corridas con el mismo SHA-256)."""
    return json.loads((DATOS / "hsg_cn_cuencas_c3_3c.json").read_text(encoding="utf-8"))


def _escribir(tmp_path, doc, nombre="tabla.json"):
    ruta = tmp_path / nombre
    ruta.write_text(json.dumps(cc.con_hash(doc), ensure_ascii=False), encoding="utf-8")
    return ruta


# ---------------------------------------------------------------------------------------------
# Tabla UCS → HSG (regla de §4.2.2 y decisiones de §7.1)

@pytest.mark.parametrize("uni, grupo, regla, dudoso, sens, n_perfiles", [
    ("MKA", "B", "5", False, [], 4),             # decisión 3
    ("AKB", "B", "5b", True, ["C", "D"], 2),     # decisión 10
    ("MQA", "B", "5b", True, ["C", "D"], 6),     # decisión 10 (7 filas → 6 perfiles)
    ("MQB", "C", "7", True, ["B", "D"], 1),      # decisión 22 (revisa la 4): 2 filas → 1 perfil
    ("MQD", "C", "7", True, ["B", "D"], 2),      # decisión 10
    ("MQE", "C", "7", True, ["B", "D"], 2),      # decisión 10
    ("MKB", "D", "2", False, [], 2),
    ("MKD", "D", "3", False, [], 5),             # decisión 1
    # decisión 24 (unidades que estaban sin asignar)
    ("AKA", "B", "5b", True, ["C", "D"], 3),
    ("AKC", "B", "5", False, ["C"], 2),
    ("AKD", "D", "7c", False, ["C"], 2),
    ("MKC", "B", "7b", True, ["C", "D"], 2),
    ("MLA", "B", "5b", False, ["C"], 2),
    ("MQC", "C", "7", True, ["B", "D"], 3),
    ("MQF", "D", "3", False, [], 1),
])
def test_regla_hsg_por_unidad(tabla, uni, grupo, regla, dudoso, sens, n_perfiles):
    x = hu.ficha_unidad(tabla, uni)
    assert (x["grupo"], x["regla"], x["dudoso"], x["sensibilidad"]) == (grupo, regla, dudoso, sens)
    assert x["decisiones"] and x["atributos"]["taxonomia"]["campo"] == "RES_TAX_UC"
    assert x["perfiles_distintos"]["n"] == len(x["perfiles_distintos"]["lista"]) == n_perfiles


def test_zona_urbana_d_con_sensibilidad_c(tabla):
    zu = hu.ficha_unidad(tabla, "ZU")
    assert (zu["grupo"], zu["regla"], zu["decisiones"], zu["sensibilidad"]) == ("D", "1", ["2"], ["C"])


def test_coincide_con_las_tablas_de_c3_0b_salvo_la_decision_22(tabla, res_c3_0b):
    """Grupo y marca de duda de cada unidad = POMCA_UCS de calcular_c3_0b.py, salvo MQB (decisión 22: B → C).
    Las unidades nuevas de la decisión 24 no estaban en C3-0b."""
    for uni, (g, dudoso, _) in res_c3_0b["hsg_ucs_pomca"].items():
        x = hu.ficha_unidad(tabla, uni)
        esperado = ("C", True) if uni == "MQB" else (g, dudoso)
        assert (x["grupo"], x["dudoso"]) == esperado, uni
    assert set(tabla["unidades"]) - set(res_c3_0b["hsg_ucs_pomca"]) == {"AKA", "AKC", "AKD", "MKC", "MLA", "MQC", "MQF"}
    assert tabla["unidades_sin_asignar"]["lista"] == []
    assert (tabla["zona_urbana"]["grupo"], tabla["zona_urbana"]["sensibilidad"]) == ("D", ["C"])
    esc = {k: v["cambios"] for k, v in tabla["escenarios"].items()}
    viejos = {k: v for k, v in res_c3_0b["escenarios_suelo"].items() if k not in ("base", "YA_NQ_D", "MQB_C")}
    assert esc == dict(viejos, MQB_B={"MQB": "B"})


# ---------------------------------------------------------------------------------------------
# Evidencia de perfiles distintos (decisión 22)

def _p(i, dren, prof):
    return {"id": i, "drenaje": dren, "profundidad": prof}


@pytest.mark.parametrize("perfiles, esperado", [
    ([_p("a", "Excesivo (E)", "Profunda, 100-150 cm")], {"n": 1, "sube_B": False, "baja_D": False}),  # MQB
    ([_p("a", "Moderado (M)", "Mod. profunda, 75-100 cm"), _p("b", "moderado Excesivo (mE)", "Profunda, 100-150 cm")],
     {"n": 2, "sube_B": True, "baja_D": False}),
    ([_p("a", "Bien drenado (B)", "Mod. profunda, 75-100 cm"), _p("b", "Bien drenado (B)", "Mod. superficial, 50-75 cm")],
     {"n": 2, "sube_B": False, "baja_D": False}),                                                       # MQC/SA-09
    ([_p("a", "Pobre (P)", "Muy superficial, <25cm"), _p("b", "Bien drenado (B)", "Muy superficial, <25cm")],
     {"n": 2, "sube_B": False, "baja_D": True}),                                                        # AKD
    ([_p("a", "Pobre (P)", "Profunda, 100-150 cm"), _p("b", "Bien drenado (B)", "Superficial, 25-50 cm")],
     {"n": 2, "sube_B": False, "baja_D": True}),                                                        # drenaje pobre
    ([_p("a", "Bien drenado (B)", "Superficial, 25-50 cm"), _p("b", "Bien drenado (B)", "Mod. superficial, 50-75 cm")],
     {"n": 2, "sube_B": False, "baja_D": False}),                                                       # MKB
    ([_p("a", "Bien drenado (B)", "Muy superficial, <25cm"), _p("b", "Bien drenado (B)", "Profunda, 100-150 cm"),
      _p("c", "Bien drenado (B)", "Superficial, 25-50 cm")], {"n": 3, "sube_B": False, "baja_D": False}),  # no todos
])
def test_evidencia_de_perfiles_simetrica(perfiles, esperado):
    assert hu.evidencia_perfiles(perfiles) == esperado


def test_perfil_repetido_no_cuenta_dos_veces():
    fg7 = _p("FG7", "Excesivo (E)", "Profunda, 100-150 cm")
    with pytest.raises(hu.HSGUCSError, match="repetido"):
        hu.evidencia_perfiles([fg7, dict(fg7)])


def test_la_tabla_documenta_la_deduplicacion(tabla):
    pe = tabla["perfiles"]
    assert (pe["filas"], pe["perfiles_distintos"]) == (46, 39)
    assert "ID_PER_SUE" in pe["clave_perfil_distinto"] and "geometría" in pe["clave_perfil_distinto"]
    assert set(pe["repetidos_id_fid"]) == {"FG1", "FG2", "FG3", "FG4", "FG7", "FG8", "FG9"}
    assert sum(x["perfiles_distintos"]["filas"] - x["perfiles_distintos"]["n"] for x in tabla["unidades"].values()) == 7
    for x in tabla["unidades"].values():
        assert x["perfiles_distintos"] == {"filas": x["perfiles_distintos"]["filas"],
                                           **hu.evidencia_perfiles(x["perfiles_distintos"]["lista"]),
                                           "lista": x["perfiles_distintos"]["lista"]}


def test_cl_hidrol_no_se_lee(tabla):
    assert "CL_HIDROL" in tabla["fuente_suelo"]["campos_no_leidos"]
    assert "CL_HIDROL" not in ph.COLUMNAS_SUELO


@pytest.mark.parametrize("uni", ["XYZ", "ABC"])
def test_error_unidad_sin_mapear(tabla, uni):
    with pytest.raises(hu.HSGUCSError, match=f"sin HSG en la tabla HF_HSG_UCS: '{uni}'"):
        hu.ficha_unidad(tabla, uni)
    with pytest.raises(hu.HSGUCSError, match=f"'{uni}'"):
        hu.distribucion(tabla, uni, "typic hapludands")


def test_unidad_de_poligono(tabla):
    assert hu.unidad_de_poligono(tabla, "ZU", None, " ") == "ZU"
    assert hu.unidad_de_poligono(tabla, "MSfv-2 a", "MKA ", TAX_MKA) == "MKA"
    with pytest.raises(hu.HSGUCSError, match="ZU con atributos de suelo"):
        hu.unidad_de_poligono(tabla, "ZU", "MKA", TAX_MKA)
    with pytest.raises(hu.HSGUCSError, match="sin unidad"):
        hu.unidad_de_poligono(tabla, "MSfv-2 a", "", TAX_MKA)


def test_atributos_distintos_de_la_tabla_dan_error(tabla):
    hu.verificar_atributos(tabla, "MKA", TAX_MKA, DESC_MKA)
    with pytest.raises(hu.HSGUCSError, match="no es el valor que respalda"):
        hu.verificar_atributos(tabla, "MKA", "typic endoaquepts", DESC_MKA)


@pytest.mark.parametrize("taxon, defecto, esperado", [
    ("typic hapludands", "B", "B"),
    ("lithic hapludands", "B", "D"),          # contacto lítico (criterio 1)
    ("typic haplfibrist", "B", "D"),          # orgánico
    ("typic placudands", "B", "D"),           # decisión 15
    ("typic endoaquepts", "B", "D"),          # gran grupo ácuico (decisión 1)
    ("aquic dystrudepts", "B", "C"),          # subgrupo ácuico: C como mínimo
    ("aquentic dystrudepts", "D", "D"),
    ("humic dystrudepts", "C", "C"),
])
def test_grupo_por_componente(taxon, defecto, esperado):
    assert hu.grupo_componente(taxon, defecto) == esperado


def test_taxones():
    assert hu.taxones("humic  dystrudepts oxic dystrudepts") == ["humic dystrudepts", "oxic dystrudepts"]
    assert hu.taxones("tipic hapludands tipic fulvudands") == ["typic hapludands", "typic fulvudands"]


def test_escenarios_y_advertencia_de_componente_dominante(tabla):
    assert hu.distribucion(tabla, "MKA", TAX_MKA) == (
        {"B": 1.0}, "POMCA MKA: sin PORCENTAJE; componente dominante 'typic hapludands' → B")
    d_D = hu.escenario(tabla, "dudosos_D")
    assert hu.distribucion(tabla, "MQD", "humic  dystrudepts oxic dystrudepts", d_D)[0] == {"D": 1.0}
    assert hu.distribucion(tabla, "MKA", TAX_MKA, d_D)[0] == {"B": 1.0}       # MKA no es dudosa
    assert hu.distribucion(tabla, "ZU", "", hu.escenario(tabla, "ZU_C")) == ({"C": 1.0}, None)
    assert hu.distribucion(tabla, "MQB", "typic dystrudepts humic dystrudepts")[0] == {"C": 1.0}
    assert hu.distribucion(tabla, "MQB", "typic dystrudepts humic dystrudepts",
                           hu.escenario(tabla, "MQB_B"))[0] == {"B": 1.0}
    # decisión 24: AKD (aquentic → C como mínimo) queda en D; MKC: el componente dominante lítico pasa a D
    assert hu.distribucion(tabla, "AKD", "aquentic dystrudepts")[0] == {"D": 1.0}
    assert hu.distribucion(tabla, "MKC", "lithic hapludands tipic haplfibrist")[0] == {"D": 1.0}
    with pytest.raises(hu.HSGUCSError, match="escenario de sensibilidad desconocido"):
        hu.escenario(tabla, "MQB_C")         # sustituido por MQB_B (decisión 22)
    with pytest.raises(hu.HSGUCSError, match="escenario de sensibilidad desconocido"):
        hu.escenario(tabla, "YA_NQ_D")       # IGAC: no es fuente dentro del POMCA


def test_tabla_editada_sin_hash_se_rechaza(tabla, tmp_path):
    doc = copy.deepcopy(tabla)
    doc["unidades"]["MKA"]["grupo"] = "C"
    ruta = tmp_path / "tabla.json"
    ruta.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(hu.HSGUCSError, match="sha256_contenido"):
        hu.cargar_tabla(ruta)


@pytest.mark.parametrize("mutar, mensaje", [
    (lambda d: d["unidades"]["MKA"].update(grupo="B/D"), "duales"),
    (lambda d: d["unidades"]["MKA"].update(regla="99"), "no es una regla"),
    (lambda d: d["unidades"]["MKA"].update(decisiones=[]), "decisiones"),
    (lambda d: d["unidades"]["MQD"].update(sensibilidad=["B"]), "sensibilidad B y D"),
    (lambda d: d["unidades"]["MKA"].update(sensibilidad=["B"]), "sensibilidad"),
    (lambda d: d["unidades"]["MKA"].pop("dudoso"), "dudoso"),
    (lambda d: d["unidades"]["MKA"]["atributos"].pop("taxonomia"), "taxonomia"),
    (lambda d: d["fuente_suelo"].update(campos_no_leidos={}), "CL_HIDROL"),
    (lambda d: d["escenarios"]["MQB_B"]["cambios"].update(XYZ="C"), "no está en la tabla"),
    (lambda d: d.update(unidades={}), "sin unidades"),
    # decisión 22: la evidencia de perfiles se recalcula al cargar
    (lambda d: d["unidades"]["MQB"].update(grupo="B", regla="7b", sensibilidad=["C", "D"]), "regla 7b sin 2"),
    (lambda d: d["unidades"]["MQB"]["perfiles_distintos"]["lista"].append(
        dict(d["unidades"]["MQB"]["perfiles_distintos"]["lista"][0])), "repetido"),
    (lambda d: d["unidades"]["MQB"]["perfiles_distintos"].update(n=2), "evidencia de perfiles declarada"),
    (lambda d: d["unidades"]["AKD"].update(grupo="C", regla="4", sensibilidad=["D"]), "cumple la regla 7c"),
    (lambda d: d["unidades"]["AKC"].update(grupo="C", regla="7", dudoso=True, sensibilidad=["B", "D"]),
     "cumple la regla 7b"),
    (lambda d: d["unidades"]["MKA"].pop("perfiles_distintos"), "faltan perfiles_distintos"),
])
def test_tabla_invalida_se_rechaza(tabla, tmp_path, mutar, mensaje):
    doc = copy.deepcopy(tabla)
    mutar(doc)
    ruta = _escribir(tmp_path, doc)
    with pytest.raises(hu.HSGUCSError, match=mensaje):
        hu.cargar_tabla(ruta)


def test_cli_hsg_ucs(capsys):
    assert hu.main([]) == 0
    assert "15 unidades + ZU" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------
# Reproducción de las cifras vigentes de §4.2.4 (AMVA × POMCA) con el fixture de piezas

def test_fixture_de_cuencas_es_la_linea_base(piezas):
    assert {k: piezas[k]["cuenca_geojson_sha256"] for k in CUENCAS} == {
        "IGUANA": "61e290d6ca6b27071d4a107c7ce6f498adb4107382ae21162a1223101eccf43e",
        "V1": "b4707a1f07fc98377cfa10b0620787bd820dde3c53f35991cdc2c551bc301d34",
        "V2": "26ccc5f5c35d8a5c8bc134c726984a9d85547fcc72fa3f4246634c243993a043",
    }
    assert piezas["cobertura_sha256"]["Coberturas_2022_2023.shp"].startswith("1b9f4262")
    assert piezas["suelo_sha256"]["tabla_gdb"] == "a0000023e"


def test_cifras_de_referencia_c3_3c(ref, tabla, piezas):
    """El archivo de referencia es de la tabla vigente y de las mismas cuencas que el fixture de piezas."""
    assert ref["tablas"]["HF_HSG_UCS"] == {"version": tabla["version"], "sha256_contenido": tabla["sha256_contenido"]}
    for k in CUENCAS:
        assert ref["cuencas"][k]["cuenca_geojson_sha256"] == piezas[k]["cuenca_geojson_sha256"]
        assert ref["cuencas"][k]["estado"] == "provisional"


@pytest.mark.parametrize("cuenca, cn", [("IGUANA", 68.82), ("V1", 67.39), ("V2", 68.11)])
def test_reproduce_cn_vigente(piezas, tabla, cat, mapeo, res_c3_0b, ref, cuenca, cn):
    """CN vigente de C3-3c (decisión 22). La Iguana no cambia; V1 y V2 = la sensibilidad MQB = C de C3-0b."""
    r = ph.calcular_cn(piezas[cuenca]["piezas"], tabla, cat, mapeo)
    assert ph._r(r["cn"]) == cn == ref["cuencas"][cuenca]["cn"]
    assert ph._r(r["cn"], 4) == ref["cuencas"][cuenca]["cn_4d"]
    assert cn == (res_c3_0b[cuenca]["POMCA"]["cn_base"] if cuenca == "IGUANA" else res_c3_0b[cuenca]["POMCA"]["cn_MQB_C"])
    assert {g: ph._r(v) for g, v in r["hsg_pct"].items()} == ref["cuencas"][cuenca]["hsg_pct_area_cruzada"]
    cruce = r["area_m2"] / piezas[cuenca]["area_cuenca_m2"] * 100
    assert ph._r(cruce) == res_c3_0b[cuenca]["POMCA"]["cruce_cubre_pct"]


def test_distribucion_de_grupos_c3_3c(piezas, tabla, cat, mapeo):
    """POMCA, grupo B: La Iguana 90,0 % (sin cambio); V1 45,4 % y V2 75,5 % (MQB pasa a C, decisión 22)."""
    for k, b in zip(CUENCAS, (90.0, 45.4, 75.5)):
        assert ph.calcular_cn(piezas[k]["piezas"], tabla, cat, mapeo)["hsg_pct"]["B"] == pytest.approx(b, abs=0.1)


@pytest.mark.parametrize("cuenca", CUENCAS)
def test_reproduce_sensibilidades(piezas, tabla, cat, mapeo, res_c3_0b, ref, cuenca):
    p = piezas[cuenca]["piezas"]
    base = ph.calcular_cn(p, tabla, cat, mapeo)["cn"]
    obtenido = {s["id"]: s["cn"] for s in ph.sensibilidades(p, tabla, cat, mapeo, base)}
    assert obtenido == ref["cuencas"][cuenca]["sensibilidades"]
    # MQB = B reproduce la base de C3-0b; los escenarios de dudosos no cambian (MQB era y sigue siendo dudosa)
    c3_0b = res_c3_0b[cuenca]["POMCA"]
    assert obtenido["MQB_B"] == c3_0b["cn_base"]
    for k in ("dudosos_B", "dudosos_C", "dudosos_D"):
        assert obtenido[k] == c3_0b["cn_" + k], k


def test_advertencias_de_componente_dominante(piezas, tabla, cat, mapeo, res_c3_0b):
    adv = set()
    for k in CUENCAS:
        adv |= set(ph.calcular_cn(piezas[k]["piezas"], tabla, cat, mapeo)["advertencias"])
    # las de C3-0b, con MQB en C (decisión 22)
    esperado = {a.replace("'typic dystrudepts' → B", "'typic dystrudepts' → C") if a.startswith("POMCA MQB:") else a
                for a in res_c3_0b["advertencias"]}
    assert "POMCA MQB: sin PORCENTAJE; componente dominante 'typic dystrudepts' → C" in esperado
    assert adv == esperado


def test_cifras_del_documento_con_un_decimal(piezas, tabla, cat, mapeo):
    """Diagnóstico §4.2.4: dudosos todo B / C / D, tal como están escritas (no cambian con la decisión 22:
    MQB era y sigue siendo dudosa)."""
    esperado = {"IGUANA": (68.82, 70.82, 71.77), "V1": (61.28, 67.39, 70.26), "V2": (66.31, 68.11, 68.95)}
    for k, v in esperado.items():
        p = piezas[k]["piezas"]
        assert tuple(ph._r(ph.calcular_cn(p, tabla, cat, mapeo, hu.escenario(tabla, e))["cn"])
                     for e in ("dudosos_B", "dudosos_C", "dudosos_D")) == v


# ---------------------------------------------------------------------------------------------
# Cruce espacial con capas sintéticas pequeñas (EPSG:32618)

CRS = ph.CRS_TRABAJO
CUENCA = box(0, 0, 1000, 1000)


def _cob(mapeo, cuenca=CUENCA, partes=None):
    partes = partes or [(box(0, 0, 500, 1000), "Tejido urbano continuo", "1.1.1 Tejido urbano continuo"),
                        (box(500, 0, 1000, 1000), "Bosque denso", "3.1.1 Bosque denso")]
    g = gpd.GeoDataFrame({"N3_COBERT": [p[1] for p in partes], "OBSERV": [p[2] for p in partes]},
                         geometry=[p[0] for p in partes], crs=CRS)
    return ph.asignar_codigos(g, "amva", mapeo)


def _suelo(partes=None, cl_hidrol=False):
    partes = partes or [(box(0, 0, 1000, 500), "MSfv-2 a", "MKA", TAX_MKA, DESC_MKA),
                        (box(0, 500, 1000, 1000), "ZU", None, " ", " ")]
    d = {"SIMB_U_CAR": [p[1] for p in partes], "OBSERV": [p[2] for p in partes],
         "RES_TAX_UC": [p[3] for p in partes], "CARACT_SUE": [p[4] for p in partes]}
    if cl_hidrol:
        d["CL_HIDROL"] = ["Suelos Tipo A"] * len(partes)
    return gpd.GeoDataFrame(d, geometry=[p[0] for p in partes], crs=CRS)


def test_cn_ponderado_sin_doble_conteo(tabla, cat, mapeo):
    """Cuatro cuartos iguales: urbano continuo × B (92), urbano × ZU-D (95), bosque × B (55), bosque × D (77).
    Las filas urbanas de TR-55 ya incluyen el impermeable: no hay mezcla adicional con CN 98."""
    r = ph.calcular(CUENCA, _cob(mapeo), _suelo(), tabla, cat, mapeo)
    assert r["cn"] == pytest.approx((92 + 95 + 55 + 77) / 4)
    assert r["hsg_pct_area_cruzada"] == {"B": 50.0, "D": 50.0}
    assert r["cruce_cubre_pct"] == r["suelo_cubre_pct"] == r["cobertura_cubre_pct"] == 100.0
    zu_c = {s["id"]: s["cn"] for s in r["sensibilidades"]}["ZU_C"]
    assert zu_c == pytest.approx((92 + 94 + 55 + 70) / 4)
    assert [u["unidad"] for u in r["unidades_suelo"]] == ["MKA", "ZU"]


def test_fuera_del_pomca_da_error(tabla, cat, mapeo):
    lejos = _suelo([(box(5000, 0, 6000, 1000), "MSfv-2 a", "MKA", TAX_MKA, DESC_MKA)])
    with pytest.raises(ph.ProducirHSGError, match="fuera de la cobertura del POMCA"):
        ph.calcular(CUENCA, _cob(mapeo), lejos, tabla, cat, mapeo)


def test_cuenca_parcialmente_fuera_del_pomca_da_error(tabla, cat, mapeo):
    parcial = _suelo([(box(0, 0, 1000, 900), "MSfv-2 a", "MKA", TAX_MKA, DESC_MKA)])
    with pytest.raises(ph.ProducirHSGError, match=r"parcialmente fuera .*90\.00 % cubierto"):
        ph.calcular(CUENCA, _cob(mapeo), parcial, tabla, cat, mapeo)


def test_cobertura_incompleta_da_error(tabla, cat, mapeo):
    cob = _cob(mapeo, partes=[(box(0, 0, 500, 1000), "Tejido urbano continuo", "")])
    with pytest.raises(ph.ProducirHSGError, match="fuera de la capa de cobertura"):
        ph.calcular(CUENCA, cob, _suelo(), tabla, cat, mapeo)


def test_unidad_sin_mapear_en_la_capa_da_error(tabla, cat, mapeo):
    s = _suelo([(box(0, 0, 1000, 1000), "XX-1 a", "XYZ", "typic hapludands", "profundos")])
    with pytest.raises(hu.HSGUCSError, match="'XYZ'"):
        ph.calcular(CUENCA, _cob(mapeo), s, tabla, cat, mapeo)


def test_zu_con_atributos_en_la_capa_da_error(tabla, cat, mapeo):
    s = _suelo([(box(0, 0, 1000, 1000), "ZU", "MKA", TAX_MKA, DESC_MKA)])
    with pytest.raises(hu.HSGUCSError, match="ZU con atributos"):
        ph.calcular(CUENCA, _cob(mapeo), s, tabla, cat, mapeo)


def test_clase_corine_sin_mapear_da_error(mapeo):
    with pytest.raises(mc.MapeoCorineError, match="sin mapear"):
        _cob(mapeo, partes=[(CUENCA, "Zonas pantanosas", "")])


# ---------------------------------------------------------------------------------------------
# Fuentes, estado provisional y contrastes 8a-8d

def test_estado_provisional_mientras_la_cobertura_no_sea_admisible(fuentes):
    f = ph.fuente_cobertura(fuentes, "cobertura_amva_2022_2023")
    estado, motivos = ph.estado_cn(f)
    assert estado == "provisional" and "decisión 7" in motivos[0]
    adm = dict(f, admisible=True, estado="admisible", motivos_no_admisible=[])
    assert ph.estado_cn(adm) == ("admisible", [])


@pytest.mark.parametrize("fid", ["cobertura_coberturas96", "cobertura_esri_io_lulc_2024",
                                 "cobertura_siata_lclu_2019_2026", "suelo_pomca_aburra_2017"])
def test_solo_cobertura_principal_o_respaldo(fuentes, fid):
    with pytest.raises(ph.ProducirHSGError, match="principal o la de respaldo"):
        ph.fuente_cobertura(fuentes, fid)


def test_contrastes_8a_8d_no_disponibles(fuentes):
    c = ph.contrastes(fuentes)
    assert list(c) == ["8a_hysogs250m", "8b_cn_pomca_hidrologia", "8c_arc_qp", "8d_cn_siata_amva"]
    assert {v["estado"] for v in c.values()} == {"no_disponible"}
    assert c["8a_hysogs250m"]["pct_area_concordante"] is None and c["8a_hysogs250m"]["discrepancias_mas_de_un_grupo"] == []
    assert "documento no encontrado" in c["8b_cn_pomca_hidrologia"]["detalle"]
    assert c["8c_arc_qp"]["arc_diseno"] == "II" and "C4" in c["8c_arc_qp"]["detalle"]
    assert "capa con CN no disponible" in c["8d_cn_siata_amva"]["detalle"]


def _capas_en_disco(tmp_path, mapeo, cl_hidrol=True):
    import pyogrio

    cu = tmp_path / "cuenca.geojson"
    gpd.GeoDataFrame({"id": [1]}, geometry=[CUENCA], crs=CRS).to_crs("EPSG:4326").to_file(cu, driver="GeoJSON")
    cob = gpd.GeoDataFrame({"N3_COBERT": ["Tejido urbano continuo", "Bosque denso"],
                            "OBSERV": ["1.1.1 Tejido urbano continuo", "3.1.1 Bosque denso"]},
                           geometry=[box(-10, -10, 500, 1010), box(500, -10, 1010, 1010)], crs=CRS)
    pyogrio.write_dataframe(cob, tmp_path / "cob.gpkg")
    su = _suelo([(box(-10, -10, 1010, 500), "MSfv-2 a", "MKA", TAX_MKA, DESC_MKA),
                 (box(-10, 500, 1010, 1010), "ZU", None, " ", " ")], cl_hidrol=cl_hidrol)
    pyogrio.write_dataframe(su, tmp_path / "suelo.gpkg", layer="Suelo")
    return cu, tmp_path / "cob.gpkg", tmp_path / "suelo.gpkg"


def test_lectura_no_trae_cl_hidrol(tmp_path, mapeo):
    _, _, suelo = _capas_en_disco(tmp_path, mapeo)
    s = ph.leer_suelo(suelo, CUENCA)
    assert "CL_HIDROL" not in s.columns and set(ph.COLUMNAS_SUELO) <= set(s.columns)


def test_producir_y_escribir_reproducible(tmp_path, tabla, cat, mapeo, fuentes):
    cu, cob, suelo = _capas_en_disco(tmp_path, mapeo)
    shas = []
    for i in (1, 2):
        res, su = ph.producir(cu, cobertura=cob, suelo=suelo, verificar_sha=False,
                              tabla=tabla, cat=cat, mapeo=mapeo, fuentes=fuentes)
        shas.append(ph.escribir(res, su, tabla, tmp_path / f"out{i}"))
    assert shas[0] == shas[1]
    out = json.loads((tmp_path / "out1" / "hsg_cn.json").read_text(encoding="utf-8"))
    assert out["estado"] == "provisional" and out["condicion_humedad"] == "AMC II"
    assert out["cn"] == pytest.approx(79.75, abs=0.01)
    assert out["fuentes"]["suelo"]["campos_no_leidos"] == ["CL_HIDROL"]
    assert out["fuentes"]["suelo"]["etiqueta"] == "POMCA 1:25.000"
    assert set(out["tablas"]) == {"HF_CN_CATALOGO_TR55", "HF_CN_MAPEO_CORINE_N3", "HF_HSG_UCS"}
    assert {s["id"] for s in out["sensibilidades"]} >= {"ZU_C", "MQB_B", "dudosos_B", "dudosos_C", "dudosos_D",
                                                       "mosaicos_primero70", "mosaicos_ultimo70",
                                                       "afloramientos_suelo_desnudo"}
    assert any("decisión 7" in a for a in out["advertencias"])
    gj = json.loads((tmp_path / "out1" / "hsg_cuenca.geojson").read_text(encoding="utf-8"))
    assert {f["properties"]["grupo"] for f in gj["features"]} == {"B", "D"}


def test_suelo_no_admisible_da_error(tmp_path, tabla, cat, mapeo, fuentes):
    cu, cob, suelo = _capas_en_disco(tmp_path, mapeo)
    f2 = copy.deepcopy(fuentes)
    pomca = cc.fuente(f2, "suelo_pomca_aburra_2017")
    pomca.update(admisible=False, estado="no_admisible", motivos_no_admisible=["prueba"])
    with pytest.raises(ph.ProducirHSGError, match="fuente de suelo no admisible"):
        ph.producir(cu, cobertura=cob, suelo=suelo, verificar_sha=False, tabla=tabla, cat=cat, mapeo=mapeo, fuentes=f2)


def test_verificar_cobertura_por_sha(tmp_path):
    (tmp_path / "c.shp").write_bytes(b"shp")
    (tmp_path / "c.dbf").write_bytes(b"dbf")
    f = {"id": "x", "archivos": [{"archivo": r"D:\otra\c.shp", "sha256": ph.sha256_archivo(tmp_path / "c.shp")},
                                 {"archivo": r"D:\otra\c.dbf", "sha256": ph.sha256_archivo(tmp_path / "c.dbf")}]}
    assert set(ph.verificar_cobertura(tmp_path / "c.shp", f)) == {"c.shp", "c.dbf"}
    (tmp_path / "c.dbf").write_bytes(b"otro")
    with pytest.raises(ph.ProducirHSGError, match="SHA-256 de c.dbf"):
        ph.verificar_cobertura(tmp_path / "c.shp", f)
    with pytest.raises(ph.ProducirHSGError, match="sin SHA-256 registrado"):
        ph.verificar_cobertura(tmp_path / "c.shp", {"id": "y", "archivos": []})


@pytest.mark.skipif(not GDB_REAL.is_dir(), reason="GDB del POMCA no está en disco (no se copia al repo)")
def test_verificar_suelo_gdb_real(fuentes, piezas):
    """Solo lectura: manifiesto SHA-256 y archivos de la tabla Suelo de la GDB del POMCA."""
    r = ph.verificar_suelo_gdb(GDB_REAL, "Suelo", cc.fuente(fuentes, "suelo_pomca_aburra_2017"))
    assert r == piezas["suelo_sha256"]
