"""Pruebas de R4-C3-3: tabla UCS → HSG (hf_geo.hsg_ucs) y CN ponderado por cuenca (hf_geo.producir_hsg).

Ejecutar desde 07_TOOLBOX:
  python -m pytest -p no:cacheprovider hf_geo/tests

Datos de prueba: tests/datos/pomca_amva_piezas_cuencas.json (piezas del cruce AMVA × POMCA de La Iguana,
V1 y V2, sin geometría; 20 KB) y tests/datos/hsg_cn_cuencas_c3_3d.json (cifras de producir_hsg con la tabla
HF_HSG_UCS v1.3, decisiones 22-30). Las pruebas geométricas usan capas sintéticas en tmp_path. La GDB del
POMCA no se copia al repo: la prueba que la lee se omite si no está en disco.

C3-3c (decisión 22): MQB pasa a C (1 perfil distinto). V1 y V2 toman la cifra que en C3-0b era la
sensibilidad MQB = C (resultados_c3_0b.json → cn_MQB_C), y la base de C3-0b queda como la sensibilidad MQB_B.
C3-3d (decisiones 26-30): regla 7d de evidencia mixta (con al menos un perfil de subida, decisión 30). En La
Iguana MQA (3 de 6) pasa a C: 68,82 → 69,15; MKB sigue en D. La base de C3-0b de La Iguana queda como la
sensibilidad MQA_B. V1 y V2 no cambian.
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
    """Cifras de R4-C3-3d (producir_hsg sobre las cuencas reales, dos corridas con el mismo SHA-256)."""
    return json.loads((DATOS / "hsg_cn_cuencas_c3_3d.json").read_text(encoding="utf-8"))


def _escribir(tmp_path, doc, nombre="tabla.json"):
    ruta = tmp_path / nombre
    ruta.write_text(json.dumps(cc.con_hash(doc), ensure_ascii=False), encoding="utf-8")
    return ruta


# ---------------------------------------------------------------------------------------------
# Tabla UCS → HSG (regla de §4.2.2 y decisiones de §7.1)

@pytest.mark.parametrize("uni, grupo, regla, dudoso, sens, n_perfiles, n_bajada, n_subida", [
    ("MKA", "B", "5", False, [], 4, 0, 4),             # decisión 3
    ("AKB", "B", "5b", True, ["C", "D"], 2, 0, 2),     # decisión 10
    ("MQA", "C", "7d", True, ["B", "D"], 6, 3, 2),     # decisión 27 (antes B, regla 5b): 3 de 6 → C
    ("MQB", "C", "7", True, ["B", "D"], 1, 0, 1),      # decisiones 22 y 28: 2 filas → 1 perfil
    ("MQD", "C", "7d", True, ["B", "D"], 2, 1, 1),     # decisión 27 (era C por la regla 7)
    ("MQE", "C", "7d", True, ["B", "D"], 2, 1, 1),     # decisión 27 (era C por la regla 7)
    ("MKB", "D", "2", False, ["C"], 2, 1, 0),          # decisión 30: bajada 1/2 sin subida → no aplica 7d
    ("MKD", "D", "7d", False, ["C"], 5, 4, 1),         # decisión 27: 4 de 5 → D con sensibilidad C
    # decisión 24 (unidades que estaban sin asignar), revisada por la 27 y la 29
    ("AKA", "C", "7d", True, ["B", "D"], 3, 1, 1),     # 1 de 3 → C (antes B, regla 5b)
    ("AKC", "B", "5", False, ["C"], 2, 0, 2),
    ("AKD", "D", "7c", False, ["C"], 2, 2, 0),
    ("MKC", "B", "7b", True, ["C", "D"], 2, 0, 2),     # decisión 29
    ("MLA", "C", "7d", True, ["B", "D"], 2, 1, 1),     # 1 de 2 → C (antes B, regla 5b)
    ("MQC", "C", "7", True, ["B", "D"], 3, 0, 2),
    ("MQF", "D", "3", False, [], 1, 1, 0),
])
def test_regla_hsg_por_unidad(tabla, uni, grupo, regla, dudoso, sens, n_perfiles, n_bajada, n_subida):
    x = hu.ficha_unidad(tabla, uni)
    assert (x["grupo"], x["regla"], x["dudoso"], x["sensibilidad"]) == (grupo, regla, dudoso, sens)
    assert x["decisiones"] and x["atributos"]["taxonomia"]["campo"] == "RES_TAX_UC"
    pe = x["perfiles_distintos"]
    assert pe["n"] == len(pe["lista"]) == n_perfiles
    assert (pe["n_bajada"], pe["n_subida"]) == (n_bajada, n_subida)


def test_decisiones_26_a_30_registradas(tabla):
    assert tabla["version"] == "1.3"
    assert {c["decision"] for c in tabla["cambios"] if c["version"] == "1.2"} == {"26", "27", "28", "29"}
    assert {c["decision"] for c in tabla["cambios"] if c["version"] == "1.3"} == {"30"}
    assert "7d" in tabla["reglas"] and {"29", "30"} <= set(tabla["componentes"]["decisiones"])
    assert "evidencia de perfiles > asignación por componente > descripción" in tabla["perfiles"]["precedencia"]
    assert "28" in hu.ficha_unidad(tabla, "MQB")["decisiones"] and "29" in hu.ficha_unidad(tabla, "MKC")["decisiones"]
    assert "30" in hu.ficha_unidad(tabla, "MKB")["decisiones"]
    assert {u for u, x in tabla["unidades"].items() if x["regla"] == "7d"} == {"AKA", "MKD", "MLA", "MQA", "MQD", "MQE"}


def test_decision_30_mkb_sin_subida_no_aplica_7d(tabla, tmp_path):
    """MKB: bajada 1/2 (SA-15, 25-50 cm) y subida 0/2 (SA-14, 50-75 cm). La evidencia no contradice la descripción
    (Lithic, orgánicos, superficiales): no aplica la regla 7d y rige la regla 2 → D, sensibilidad C, no dudosa."""
    mkb = hu.ficha_unidad(tabla, "MKB")
    pe = mkb["perfiles_distintos"]
    assert (pe["n"], pe["n_bajada"], pe["n_subida"], pe["bajada_mixta"]) == (2, 1, 0, None)
    assert hu.evidencia_perfiles(pe["lista"])["bajada_mixta"] is None
    assert hu.bajada_mixta(2, 1, 0) is None and hu.bajada_mixta(2, 1, 1) == "C"    # misma fracción, con subida
    assert hu.grupo_por_perfiles(mkb) is None
    assert (mkb["grupo"], mkb["regla"], mkb["dudoso"], mkb["sensibilidad"]) == ("D", "2", False, ["C"])
    # la tabla de C3-3d (v1.2), con MKB en C por la 7d, ya no carga
    doc = copy.deepcopy(tabla)
    doc["unidades"]["MKB"].update(grupo="C", regla="7d", dudoso=True, sensibilidad=["B", "D"])
    with pytest.raises(hu.HSGUCSError, match=r"MKB.*sin ningún perfil distinto de subida.*decisión 30"):
        hu.cargar_tabla(_escribir(tmp_path, doc))
    # con un perfil de subida en lugar de SA-14, la misma fracción sí aplica la 7d → C
    doc = copy.deepcopy(tabla)
    doc["unidades"]["MKB"]["perfiles_distintos"]["lista"][0].update(profundidad="Profunda, 100-150 cm")
    assert hu.evidencia_perfiles(doc["unidades"]["MKB"]["perfiles_distintos"]["lista"])["bajada_mixta"] == "C"


def test_zona_urbana_d_con_sensibilidad_c(tabla):
    zu = hu.ficha_unidad(tabla, "ZU")
    assert (zu["grupo"], zu["regla"], zu["decisiones"], zu["sensibilidad"]) == ("D", "1", ["2"], ["C"])


def test_coincide_con_las_tablas_de_c3_0b_salvo_las_decisiones_22_y_27(tabla, res_c3_0b):
    """Grupo y marca de duda de cada unidad = POMCA_UCS de calcular_c3_0b.py, salvo MQB (decisión 22: B → C),
    y MQA (decisión 27: B → C). MKB sigue en D (decisión 30). Las unidades nuevas de la decisión 24 no estaban
    en C3-0b."""
    cambios = {"MQB": ("C", True), "MQA": ("C", True)}
    for uni, (g, dudoso, _) in res_c3_0b["hsg_ucs_pomca"].items():
        x = hu.ficha_unidad(tabla, uni)
        assert (x["grupo"], x["dudoso"]) == cambios.get(uni, (g, dudoso)), uni
    assert set(tabla["unidades"]) - set(res_c3_0b["hsg_ucs_pomca"]) == {"AKA", "AKC", "AKD", "MKC", "MLA", "MQC", "MQF"}
    assert tabla["unidades_sin_asignar"]["lista"] == []
    assert (tabla["zona_urbana"]["grupo"], tabla["zona_urbana"]["sensibilidad"]) == ("D", ["C"])
    esc = {k: v["cambios"] for k, v in tabla["escenarios"].items()}
    viejos = {k: v for k, v in res_c3_0b["escenarios_suelo"].items()
              if k not in ("base", "YA_NQ_D", "MQB_C", "AKB_MQA_C")}
    assert esc == dict(viejos, MQB_B={"MQB": "B"}, MQA_B={"MQA": "B"}, AKB_C={"AKB": "C"}, MKD_C={"MKD": "C"})


# ---------------------------------------------------------------------------------------------
# Evidencia de perfiles distintos (decisión 22)

def _p(i, dren, prof):
    return {"id": i, "drenaje": dren, "profundidad": prof}


def _ev(n, sub, baj, sube_B=False, baja_D=False, mixta=None):
    return {"n": n, "n_subida": sub, "n_bajada": baj, "sube_B": sube_B, "baja_D": baja_D, "bajada_mixta": mixta}


PROF = _p("x", "Bien drenado (B)", "Profunda, 100-150 cm")        # subida
SUP = _p("y", "Bien drenado (B)", "Superficial, 25-50 cm")        # bajada
MED = _p("z", "Bien drenado (B)", "Mod. superficial, 50-75 cm")   # ni subida ni bajada


def _serie(*tipos):
    return [dict(t, id=f"p{i}") for i, t in enumerate(tipos)]


@pytest.mark.parametrize("perfiles, esperado", [
    ([_p("a", "Excesivo (E)", "Profunda, 100-150 cm")], _ev(1, 1, 0)),                                    # MQB
    ([_p("a", "Moderado (M)", "Mod. profunda, 75-100 cm"), _p("b", "moderado Excesivo (mE)", "Profunda, 100-150 cm")],
     _ev(2, 2, 0, sube_B=True)),
    ([_p("a", "Bien drenado (B)", "Mod. profunda, 75-100 cm"), _p("b", "Bien drenado (B)", "Mod. superficial, 50-75 cm")],
     _ev(2, 1, 0)),                                                                                       # MQC/SA-09
    ([_p("a", "Pobre (P)", "Muy superficial, <25cm"), _p("b", "Bien drenado (B)", "Muy superficial, <25cm")],
     _ev(2, 0, 2, baja_D=True)),                                                                          # AKD
    ([_p("a", "Pobre (P)", "Profunda, 100-150 cm"), _p("b", "Bien drenado (B)", "Superficial, 25-50 cm")],
     _ev(2, 0, 2, baja_D=True)),                                                                          # drenaje pobre
    ([_p("a", "muy pobre (mP)", "Profunda, 100-150 cm"), _p("b", "Pantanoso (Pa)", "Profunda, 100-150 cm")],
     _ev(2, 0, 2, baja_D=True)),                                       # códigos reales de Dom_DreSuelo (decisión 26)
    ([_p("a", "Imperfecto (I)", "Profunda, 100-150 cm"), _p("b", "Imperfecto (I)", "Profunda, 100-150 cm")],
     _ev(2, 0, 0)),                                                    # imperfecto: ni bien drenado ni pobre
    ([_p("a", "Bien drenado (B)", "Superficial, 25-50 cm"), _p("b", "Bien drenado (B)", "Mod. superficial, 50-75 cm")],
     _ev(2, 0, 1)),                                                    # MKB: 1/2 sin subida → no aplica (decisión 30)
    (_serie(SUP, SUP, MED), _ev(3, 0, 2)),                             # 2/3 sin subida → no aplica (decisión 30)
    (_serie(SUP, PROF), _ev(2, 1, 1, mixta="C")),                      # 1/2 con subida → C
    # regla 7d (decisión 27): fracción de bajada en [1/3, 2/3) → C; en [2/3, 1) → D; < 1/3 → nada
    (_serie(SUP, PROF, SUP), _ev(3, 1, 2, mixta="D")),                                                    # 2/3 → D
    (_serie(SUP, PROF, MED), _ev(3, 1, 1, mixta="C")),                                                    # 1/3 → C (AKA)
    (_serie(SUP, SUP, SUP, PROF, PROF, MED), _ev(6, 2, 3, mixta="C")),                                    # 3/6 (MQA)
    (_serie(SUP, SUP, SUP, SUP, PROF), _ev(5, 1, 4, mixta="D")),                                          # 4/5 (MKD)
    (_serie(SUP, PROF, PROF, MED), _ev(4, 2, 1)),                                                         # 1/4 < 1/3
    (_serie(SUP, SUP, PROF, PROF, MED, MED), _ev(6, 2, 2, mixta="C")),                                    # 2/6 = 1/3
    (_serie(SUP, SUP, SUP, SUP, PROF, MED), _ev(6, 1, 4, mixta="D")),                                     # 4/6 = 2/3
    (_serie(SUP), _ev(1, 0, 1)),                                                                          # 1 perfil: no
])
def test_evidencia_de_perfiles_simetrica_y_mixta(perfiles, esperado):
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
    # decisión 27: MQA pasa a C; MQA_B recupera la asignación anterior
    assert hu.distribucion(tabla, "MQA", "typic hapludands tipic dystrudepts")[0] == {"C": 1.0}
    assert hu.distribucion(tabla, "MQA", "typic hapludands tipic dystrudepts",
                           hu.escenario(tabla, "MQA_B"))[0] == {"B": 1.0}
    # decisión 24: AKD (aquentic → C como mínimo) queda en D
    assert hu.distribucion(tabla, "AKD", "aquentic dystrudepts")[0] == {"D": 1.0}
    # decisión 29: la evidencia de perfiles prevalece sobre el componente dominante lítico (MKC)
    lit = "lithic hapludands tipic haplfibrist"
    assert hu.distribucion(tabla, "MKC", lit) == (
        {"B": 1.0}, "POMCA MKC: sin PORCENTAJE; componente dominante 'lithic hapludands' → D; "
                    "prevalece la evidencia de perfiles distintos → B (decisión 29)")
    # decisión 30: en MKB la evidencia no contradice la descripción; rige el componente lítico (D) y no es dudosa
    assert hu.distribucion(tabla, "MKB", lit) == (
        {"D": 1.0}, "POMCA MKB: sin PORCENTAJE; componente dominante 'lithic hapludands' → D")
    assert hu.distribucion(tabla, "MKB", lit, hu.escenario(tabla, "dudosos_B"))[0] == {"D": 1.0}
    # sin evidencia de perfiles que decida, el componente sigue mandando (decisión 11)
    sin_ev = copy.deepcopy(tabla)
    sin_ev["unidades"]["MKC"]["perfiles_distintos"].update(sube_B=False)
    assert hu.distribucion(sin_ev, "MKC", lit)[0] == {"D": 1.0}
    with pytest.raises(hu.HSGUCSError, match="escenario de sensibilidad desconocido"):
        hu.escenario(tabla, "MQB_C")         # sustituido por MQB_B (decisión 22)
    with pytest.raises(hu.HSGUCSError, match="escenario de sensibilidad desconocido"):
        hu.escenario(tabla, "AKB_MQA_C")     # sustituido por AKB_C y MQA_B (decisión 27)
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
    # decisión 27: regla 7d recalculada al cargar
    (lambda d: d["unidades"]["MQA"].update(grupo="B", regla="5b", sensibilidad=["C", "D"]), "cumple la regla 7d"),
    (lambda d: d["unidades"]["MQD"].update(regla="7"), "cumple la regla 7d"),
    (lambda d: d["unidades"]["MKD"].update(sensibilidad=[]), "exige sensibilidad C"),
    (lambda d: d["unidades"]["MQC"].update(regla="7d"), "regla 7d sin 2"),
    (lambda d: d["unidades"]["MQA"]["perfiles_distintos"].update(n_bajada=2), "evidencia de perfiles declarada"),
    (lambda d: d["unidades"]["MQA"]["perfiles_distintos"].update(bajada_mixta=None), "evidencia de perfiles declarada"),
    # decisión 30: 7d sin perfiles de subida
    (lambda d: d["unidades"]["MKB"].update(grupo="C", regla="7d", dudoso=True, sensibilidad=["B", "D"]),
     "sin ningún perfil distinto de subida"),
    (lambda d: d["unidades"]["MKB"]["perfiles_distintos"].update(bajada_mixta="C"), "evidencia de perfiles declarada"),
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


def test_cifras_de_referencia_c3_3d(ref, tabla, piezas):
    """El archivo de referencia es de la tabla vigente y de las mismas cuencas que el fixture de piezas."""
    assert ref["tablas"]["HF_HSG_UCS"] == {"version": tabla["version"], "sha256_contenido": tabla["sha256_contenido"]}
    for k in CUENCAS:
        assert ref["cuencas"][k]["cuenca_geojson_sha256"] == piezas[k]["cuenca_geojson_sha256"]
        assert ref["cuencas"][k]["estado"] == "provisional"


@pytest.mark.parametrize("cuenca, cn, cn_c3_3c", [("IGUANA", 69.15, 68.82), ("V1", 67.39, 67.39), ("V2", 68.11, 68.11)])
def test_reproduce_cn_vigente(piezas, tabla, cat, mapeo, res_c3_0b, ref, cuenca, cn, cn_c3_3c):
    """CN vigente de C3-3d (decisiones 22-30). La Iguana sube por MQA en C (decisión 27; MKB sigue en D por la
    30); V1 y V2 no cambian frente a C3-3c (= la sensibilidad MQB = C de C3-0b)."""
    p = piezas[cuenca]["piezas"]
    r = ph.calcular_cn(p, tabla, cat, mapeo)
    assert ph._r(r["cn"]) == cn == ref["cuencas"][cuenca]["cn"]
    assert ph._r(r["cn"], 4) == ref["cuencas"][cuenca]["cn_4d"]
    # antes de la decisión 27 (MQA = B) = la cifra de C3-3c
    assert ph._r(ph.calcular_cn(p, tabla, cat, mapeo, {"MQA": "B"})["cn"]) == cn_c3_3c
    assert cn_c3_3c == (res_c3_0b[cuenca]["POMCA"]["cn_base"] if cuenca == "IGUANA"
                        else res_c3_0b[cuenca]["POMCA"]["cn_MQB_C"])
    assert {g: ph._r(v) for g, v in r["hsg_pct"].items()} == ref["cuencas"][cuenca]["hsg_pct_area_cruzada"]
    cruce = r["area_m2"] / piezas[cuenca]["area_cuenca_m2"] * 100
    assert ph._r(cruce) == res_c3_0b[cuenca]["POMCA"]["cruce_cubre_pct"]


def test_distribucion_de_grupos_c3_3d(piezas, tabla, cat, mapeo):
    """POMCA, grupo B: La Iguana 86,6 % (MQA pasa a C, decisión 27); V1 45,4 % y V2 75,5 % (sin cambio)."""
    for k, b in zip(CUENCAS, (86.6, 45.4, 75.5)):
        assert ph.calcular_cn(piezas[k]["piezas"], tabla, cat, mapeo)["hsg_pct"]["B"] == pytest.approx(b, abs=0.1)


@pytest.mark.parametrize("cuenca", CUENCAS)
def test_reproduce_sensibilidades(piezas, tabla, cat, mapeo, res_c3_0b, ref, cuenca):
    p = piezas[cuenca]["piezas"]
    base = ph.calcular_cn(p, tabla, cat, mapeo)["cn"]
    obtenido = {s["id"]: s["cn"] for s in ph.sensibilidades(p, tabla, cat, mapeo, base)}
    assert obtenido == ref["cuencas"][cuenca]["sensibilidades"]
    c3_0b = res_c3_0b[cuenca]["POMCA"]
    # La base de C3-0b: en La Iguana es MQA = B; en V1 y V2, MQB = B
    assert obtenido["MQA_B" if cuenca == "IGUANA" else "MQB_B"] == c3_0b["cn_base"]
    # los escenarios de dudosos no cambian (MQA y MQB eran y siguen siendo dudosas; MKB no lo es, decisión 30)
    for k in ("dudosos_B", "dudosos_C", "dudosos_D"):
        assert obtenido[k] == c3_0b["cn_" + k], k


def test_advertencias_de_componente_dominante(piezas, tabla, cat, mapeo, res_c3_0b):
    adv = set()
    for k in CUENCAS:
        adv |= set(ph.calcular_cn(piezas[k]["piezas"], tabla, cat, mapeo)["advertencias"])
    # las de C3-0b, con MQB en C (decisión 22) y MQA en C (decisión 27); MKB igual (decisión 30)
    cambio = {
        "POMCA MQB:": ("'typic dystrudepts' → B", "'typic dystrudepts' → C"),
        "POMCA MQA:": ("'typic hapludands' → B", "'typic hapludands' → C"),
    }
    esperado = set()
    for a in res_c3_0b["advertencias"]:
        viejo, nuevo = cambio.get(a[:len("POMCA MQB:")], ("", ""))
        esperado.add(a.replace(viejo, nuevo) if viejo else a)
    assert "POMCA MQA: sin PORCENTAJE; componente dominante 'typic hapludands' → C" in esperado
    assert adv == esperado


def test_cifras_del_documento_con_un_decimal(piezas, tabla, cat, mapeo):
    """Diagnóstico §4.2.4: dudosos todo B / C / D, tal como están escritas (no cambian: MQA y MQB eran y siguen
    siendo dudosas, y MKB no es dudosa, decisión 30)."""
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
    assert {s["id"] for s in out["sensibilidades"]} >= {"ZU_C", "MQB_B", "MQA_B", "AKB_C", "MKD_C",
                                                       "dudosos_B", "dudosos_C", "dudosos_D",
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
