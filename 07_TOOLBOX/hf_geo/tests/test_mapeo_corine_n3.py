"""Pruebas de R4-C3-2: tabla CORINE nivel 3 → catálogo CN TR-55 (hf_geo.mapeo_corine_n3).

Ejecutar desde 07_TOOLBOX:
  python -m pytest -p no:cacheprovider hf_geo/tests
"""
import copy
import json
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc
from hf_geo import mapeo_corine_n3 as mc

DATOS = Path(__file__).resolve().parent / "datos"
REPO = Path(__file__).resolve().parents[3]
RES_C3_0B = REPO / "docs" / "hidrologia" / "R4_C3" / "salidas" / "c3_0b" / "resultados_c3_0b.json"
RES_C3_0 = REPO / "docs" / "hidrologia" / "R4_C3" / "salidas" / "resultados_c3.json"
CUENCAS = ("IGUANA", "V1", "V2")


@pytest.fixture(scope="module")
def cat():
    return cc.cargar_catalogo()


@pytest.fixture(scope="module")
def mapeo(cat):
    return mc.cargar_mapeo(cat=cat)


@pytest.fixture(scope="module")
def dominio():
    return json.loads((DATOS / "amva_clases_dominio_idf.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def areas():
    return json.loads((DATOS / "amva_areas_n3_cuencas.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def res_c3_0b():
    return json.loads(RES_C3_0B.read_text(encoding="utf-8"))


def _escribir(tmp_path, doc, nombre="mapeo.json"):
    ruta = tmp_path / nombre
    ruta.write_text(json.dumps(cc.con_hash(doc), ensure_ascii=False), encoding="utf-8")
    return ruta


# ---------------------------------------------------------------------------------------------
# Las 33 clases AMVA del dominio IDF

def test_33_clases_amva_del_dominio_tienen_fila(mapeo, cat, dominio):
    nombres = {r["N3_COBERT"] for r in dominio["registros"]}
    assert len(nombres) == dominio["clases_n3_en_dominio"] == 33
    for r in dominio["registros"]:
        cod = mc.codigo_amva(mapeo, r["N3_COBERT"], r["OBSERV"])   # OBSERV verifica código o nombre
        assert cod.startswith(r["OBSERV"][:5]) or not r["OBSERV"][0].isdigit()
        p = mc.pesos(mapeo, cat, cod)
        assert p and sum(p.values()) == pytest.approx(1.0)
        for f in p:
            cc.fila(cat, f)


def test_cada_codigo_del_dominio_es_una_clase_de_la_tabla(mapeo, dominio):
    codigos = {mc.codigo_amva(mapeo, r["N3_COBERT"]) for r in dominio["registros"]}
    # 33 nombres, 32 códigos: 'Bosque de galería y ripario' y '… y/o ripario' son el mismo 3.1.4.
    # La tabla tiene además 2.2.4 Cultivos agroforestales (en la capa AMVA, fuera del dominio; decisión 21).
    assert len(codigos) == 32
    assert set(mapeo["clases"]) - codigos == {"2.2.4"}


def test_cada_asignacion_lleva_su_decision_y_se_verifica_contra_tr55(mapeo, cat):
    for cod in mapeo["clases"]:
        f = mc.ficha(mapeo, cat, cod)
        assert f["decision"].strip()
        for x in f["filas"]:
            assert x["tabla"] in ("2-2a", "2-2b", "2-2c")
            assert x["fila_tr55"] and x["condicion"]
            assert list(x["cn"]) == list("ABCD")


def test_coincide_con_el_mapeo_de_c3_0b(mapeo, cat, res_c3_0b):
    """La tabla reproduce el mapeo anticipado en calcular_c3_0b.py (§4.2.4), con los ids del catálogo C3-1."""
    renombre = {"cultivos_SR_buena": "cultivos_hilera_recta_buena"}
    for nombre, filas in res_c3_0b["n3_a_filas"].items():
        cod = mc.codigo_por_nombre(mapeo, nombre)
        assert mc.componentes(mapeo, cat, cod) == [renombre.get(f, f) for f in filas], nombre


@pytest.mark.parametrize("nombre, filas", [
    ("Tejido urbano continuo", ["urbano_comercial_85"]),
    ("Tejido urbano discontinuo", ["urbano_residencial_65"]),
    ("Zonas industriales o comerciales", ["urbano_industrial_72"]),            # decisión 18
    ("Red vial, ferroviaria y terrenos asociados", ["vial_pavimentada"]),      # decisión 12
    ("Afloramientos rocosos", ["afloramiento_roca"]),                          # decisión 12
    ("Pastos enmalezados", ["pastos_regular"]),                                # decisión 12
    ("Zonas verdes urbanas", ["pastos_buena"]),
    ("Instalaciones recreativa", ["pastos_buena"]),
    ("Zonas de extracción minera", ["suelo_desnudo"]),
    ("Mosaico de pastos con espacios naturales", ["pastos_buena", "matorral_buena"]),  # decisión 16
    ("Mosaico de cultivos, pastos y espacios naturales",
     ["cultivos_hilera_recta_buena", "pastos_buena", "matorral_buena"]),        # decisión 17
])
def test_asignaciones_de_las_decisiones(mapeo, cat, nombre, filas):
    assert mc.componentes(mapeo, cat, mc.codigo_por_nombre(mapeo, nombre)) == filas


def test_zonas_verdes_recreativas_y_mineria_no_son_urbanas(mapeo, cat):
    for nombre in ("Zonas verdes urbanas", "Instalaciones recreativas", "Zonas de extracción minera"):
        for f in mc.componentes(mapeo, cat, mc.codigo_por_nombre(mapeo, nombre)):
            assert not f.startswith("urbano_"), nombre


def test_tejido_continuo_y_discontinuo_en_filas_distintas(mapeo, cat):
    c = mc.componentes(mapeo, cat, "1.1.1")
    d = mc.componentes(mapeo, cat, "1.1.2")
    assert c != d
    assert cc.fila(cat, c[0])["pct_impermeable"] == 85 and cc.fila(cat, d[0])["pct_impermeable"] == 65


def test_sensibilidades_de_cobertura(mapeo, cat):
    assert mc.componentes(mapeo, cat, "3.3.2", ["afloramientos rocosos"]) == ["suelo_desnudo"]
    assert mc.componentes(mapeo, cat, "1.2.1", ["zonas industriales o comerciales"]) == ["urbano_comercial_85"]
    assert mc.pesos(mapeo, cat, "2.4.3", "primero70") == pytest.approx(
        {"cultivos_hilera_recta_buena": 0.7, "pastos_buena": 0.15, "matorral_buena": 0.15})
    assert mc.pesos(mapeo, cat, "2.4.2", "ultimo70") == pytest.approx(
        {"pastos_buena": 0.3, "cultivos_hilera_recta_buena": 0.7})
    with pytest.raises(mc.MapeoCorineError, match="sin fila de sensibilidad|no tiene fila de sensibilidad"):
        mc.componentes(mapeo, cat, "1.2.2", ["red vial"])


def test_decisiones_20_y_21(mapeo, cat, areas):
    """20: aprobadas 2.1.1 → hilera recta y 5.1.x → agua. 21: 2.2.3 y 2.2.4 → bosque_pastos_huerto_buena.
    Ninguna de esas clases está en La Iguana, V1 ni V2."""
    assert not any(x["confirmar_biar"] for x in mapeo["clases"].values())
    asignado = {c: mc.componentes(mapeo, cat, c) for c in ("2.1.1", "2.2.3", "2.2.4", "5.1.1", "5.1.2", "5.1.4")}
    assert asignado == {"2.1.1": ["cultivos_hilera_recta_buena"], "2.2.3": ["bosque_pastos_huerto_buena"],
                        "2.2.4": ["bosque_pastos_huerto_buena"], "5.1.1": ["agua"], "5.1.2": ["agua"],
                        "5.1.4": ["agua"]}
    assert [mc.cn_clase(mapeo, cat, "2.2.4", g) for g in "ABCD"] == [32, 58, 72, 79]
    assert mc.codigo_amva(mapeo, "Cultivos agroforestales") == "2.2.4"   # ya no da error
    assert mc.codigo_clc2024(mapeo, "2.2.4 Cultivos agroforestales", 22401) == "2.2.4"
    for c in ("2.2.3", "2.2.4"):
        assert "Decisión 21" in mapeo["clases"][c]["decision"]
    for c in ("2.1.1", "5.1.1", "5.1.2", "5.1.4"):
        assert "Decisión 20" in mapeo["clases"][c]["decision"]
    en_cuencas = {mc.codigo_amva(mapeo, r["N3_COBERT"]) for k in CUENCAS for r in areas[k]["clases"]}
    assert not set(asignado) & en_cuencas


# ---------------------------------------------------------------------------------------------
# Reproducción de las cifras de cobertura de §4.2.4 (y del % por clase de §5.1)

def _areas_por_codigo(mapeo, registros):
    out = {}
    for r in registros:
        cod = mc.codigo_amva(mapeo, r["N3_COBERT"], r["OBSERV"])
        out[cod] = out.get(cod, 0.0) + r["area_m2"]
    return out


@pytest.mark.parametrize("cuenca", CUENCAS)
def test_reproduce_envolvente_n3_de_c3_0b(mapeo, cat, areas, res_c3_0b, cuenca):
    """§4.2.4, fila 'Envolvente con el mapeo N3 de esta unidad (decisión 12), A / B / C / D'."""
    a = _areas_por_codigo(mapeo, areas[cuenca]["clases"])
    obtenido = {g: round(mc.cn_ponderado(mapeo, cat, a, g), 2) for g in "ABCD"}
    assert obtenido == res_c3_0b[cuenca]["envolvente_n3_uniforme"]


def test_cifras_del_documento(mapeo, cat, areas):
    """Cifras tal como están escritas en §4.2.4: un decimal, redondeado (mitad hacia arriba) desde
    la cifra de dos decimales de resultados_c3_0b.json (p. ej. V2 A 47,95 → 48,0)."""
    from decimal import ROUND_HALF_UP, Decimal

    def doc(x):
        return float(Decimal(str(round(x, 2))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

    esperado = {"IGUANA": (52.5, 68.3, 78.7, 83.5), "V1": (45.1, 60.9, 73.6, 79.6), "V2": (48.0, 65.8, 77.1, 82.3)}
    for k, v in esperado.items():
        a = _areas_por_codigo(mapeo, areas[k]["clases"])
        assert tuple(doc(mc.cn_ponderado(mapeo, cat, a, g)) for g in "ABCD") == v


@pytest.mark.parametrize("cuenca", CUENCAS)
def test_reproduce_porcentaje_por_clase_de_c3_0(areas, cuenca):
    res = json.loads(RES_C3_0.read_text(encoding="utf-8"))[cuenca]
    A = areas[cuenca]["area_cuenca_m2"]
    assert round(A / 1e6, 4) == res_c3_0b_area(cuenca)
    pct = {}
    for r in areas[cuenca]["clases"]:
        pct[r["N3_COBERT"]] = pct.get(r["N3_COBERT"], 0.0) + r["area_m2"] / A * 100
    assert {k: round(v, 2) for k, v in pct.items()} == res["amva_n3_pct_de_cuenca"]


def res_c3_0b_area(cuenca):
    return json.loads(RES_C3_0B.read_text(encoding="utf-8"))[cuenca]["area_km2"]


def test_fixture_de_cuencas_es_la_linea_base(areas):
    """SHA-256 de cuenca.geojson iguales a los del README de R4_C3."""
    assert {k: areas[k]["cuenca_geojson_sha256"] for k in CUENCAS} == {
        "IGUANA": "61e290d6ca6b27071d4a107c7ce6f498adb4107382ae21162a1223101eccf43e",
        "V1": "b4707a1f07fc98377cfa10b0620787bd820dde3c53f35991cdc2c551bc301d34",
        "V2": "26ccc5f5c35d8a5c8bc134c726984a9d85547fcc72fa3f4246634c243993a043",
    }


# ---------------------------------------------------------------------------------------------
# Errores ante lo que no está mapeado o no coincide

@pytest.mark.parametrize("nombre", ["Desconocido", "Zonas pantanosas", "Cultivos", "Urbano", ""])
def test_error_clase_desconocida(mapeo, nombre):
    with pytest.raises(mc.MapeoCorineError, match="sin mapear"):
        mc.codigo_amva(mapeo, nombre)


def test_error_codigo_desconocido(mapeo):
    with pytest.raises(mc.MapeoCorineError, match="sin mapear: código '4.1.1'"):
        mc.clase(mapeo, "4.1.1")
    with pytest.raises(mc.MapeoCorineError, match="sin mapear"):
        mc.codigo_clc2024(mapeo, "4.1.1 Zonas Pantanosas", 41101)


def test_error_cn_de_clase_desconocida(mapeo, cat):
    with pytest.raises(mc.MapeoCorineError, match="sin mapear"):
        mc.cn_ponderado(mapeo, cat, {"1.1.1": 10.0, "9.9.9": 1.0}, "C")


def test_error_observ_no_coincide(mapeo):
    with pytest.raises(mc.MapeoCorineError, match="trae el código 1.1.2"):
        mc.codigo_amva(mapeo, "Tejido urbano continuo", "1.1.2 Tejido urbano discontinuo")
    with pytest.raises(mc.MapeoCorineError, match="no es el de la clase"):
        mc.codigo_amva(mapeo, "Tejido urbano continuo", "Pastos limpios")


def test_nombres_tolerantes_a_tildes_y_espacios(mapeo):
    assert mc.codigo_amva(mapeo, "Ríos (50 m)", "5.1.1 Rios (50m)") == "5.1.1"
    assert mc.codigo_amva(mapeo, "Bosque de galería y ripario", "3.1.4 Bosque de galeria y/o ripario") == "3.1.4"
    assert mc.codigo_amva(mapeo, "Instalaciones recreativa", "1.4.2 Instalaciones recreativas") == "1.4.2"


# ---------------------------------------------------------------------------------------------
# IDEAM Cobertura de la Tierra 2024 (decisión 19): nivel_3 y codigo deben coincidir

@pytest.mark.parametrize("nivel_3, codigo, esperado", [
    ("1.1.1. Tejido urbano continuo", 1111, "1.1.1"),
    ("111 Tejido urbano continuo", 111, "1.1.1"),
    ("3.1.4 Bosque de galería y ripario", 31401, "3.1.4"),
    ("2.4.3 Mosaico de cultivos, pastos y espacios naturales", 243, "2.4.3"),
    ("3.2.3 Vegetación secundaria o en transición", "32311", "3.2.3"),
])
def test_clc2024_lectura(mapeo, nivel_3, codigo, esperado):
    assert mc.codigo_clc2024(mapeo, nivel_3, codigo) == esperado


def test_clc2024_codigos_que_no_coinciden(mapeo):
    with pytest.raises(mc.MapeoCorineError, match="da 1.1.1 y codigo 1121 da 1.1.2"):
        mc.codigo_clc2024(mapeo, "1.1.1 Tejido urbano continuo", 1121)
    with pytest.raises(mc.MapeoCorineError, match="no empieza con un código"):
        mc.codigo_clc2024(mapeo, "Tejido urbano continuo", 111)
    with pytest.raises(mc.MapeoCorineError, match="al menos 3 dígitos"):
        mc.codigo_clc2024(mapeo, "1.1.1 Tejido urbano continuo", 11)
    with pytest.raises(mc.MapeoCorineError, match="no es el de la clase"):
        mc.codigo_clc2024(mapeo, "1.1.1 Pastos limpios", 111)


def test_misma_tabla_para_amva_y_clc2024(mapeo, dominio):
    """Cada clase AMVA del dominio, escrita como la leería CLC 2024, da el mismo código."""
    for r in dominio["registros"]:
        cod = mc.codigo_amva(mapeo, r["N3_COBERT"], r["OBSERV"])
        nivel_3 = f"{cod} {mapeo['clases'][cod]['nombre']}"
        assert mc.codigo_clc2024(mapeo, nivel_3, int(cod.replace(".", "") + "01")) == cod


# ---------------------------------------------------------------------------------------------
# Validación de la tabla

def test_tabla_editada_sin_hash_se_rechaza(mapeo, tmp_path):
    doc = copy.deepcopy(mapeo)
    doc["clases"]["1.1.1"]["asignacion"] = [{"fila": "urbano_residencial_65"}]
    ruta = tmp_path / "mapeo.json"
    ruta.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(mc.MapeoCorineError, match="sha256_contenido"):
        mc.cargar_mapeo(ruta)


def test_tabla_ligada_al_sha_del_catalogo(mapeo, cat, tmp_path):
    assert mapeo["catalogo"]["sha256_contenido"] == cat["sha256_contenido"]
    doc = copy.deepcopy(mapeo)
    doc["catalogo"]["sha256_contenido"] = "0" * 64
    with pytest.raises(mc.MapeoCorineError, match="regenerar la tabla"):
        mc.cargar_mapeo(_escribir(tmp_path, doc), cat)


@pytest.mark.parametrize("mutar, mensaje", [
    (lambda d: d["clases"]["1.1.1"].update(asignacion=[{"fila": "urbano"}]), "sin mapear en el catálogo"),
    (lambda d: d["clases"]["1.2.2"].update(asignacion=[{"equivalencia": "via"}]), "sin fila ni equivalencia"),
    (lambda d: d["clases"]["1.1.1"].update(decision=""), "falta la decisión"),
    (lambda d: d["clases"]["1.1.1"].pop("confirmar_biar"), "confirmar_biar"),
    (lambda d: d["clases"]["1.1.2"].update(alias=["Tejido urbano continuo"]), "repetido"),
    (lambda d: d["clases"].update({"11.1": d["clases"].pop("1.1.1")}), "código nivel 3 no válido"),
    (lambda d: d["clases"]["2.4.2"].update(asignacion=[{"fila": "pastos_buena"}, {"fila": "pastos_buena"}]),
     "repetidos"),
    (lambda d: d["clases"]["2.4.2"].update(asignacion=[]), "sin asignación"),
    (lambda d: d["clases"]["2.4.2"].update(asignacion=[{"fila": "pastos_buena", "peso": 1}]), "no válido"),
    (lambda d: d.update(clases={}), "sin clases"),
])
def test_tabla_invalida_se_rechaza(mapeo, cat, tmp_path, mutar, mensaje):
    doc = copy.deepcopy(mapeo)
    mutar(doc)
    with pytest.raises(mc.MapeoCorineError, match=mensaje):
        mc.cargar_mapeo(_escribir(tmp_path, doc), cat)


def test_cli_valida(capsys):
    assert mc.main([]) == 0
    out = capsys.readouterr().out
    assert "v1.1: 33 clases nivel 3" in out and "[confirmar BIAR]" not in out
