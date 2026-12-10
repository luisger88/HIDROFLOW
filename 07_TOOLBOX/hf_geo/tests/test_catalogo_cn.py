"""Pruebas de R4-C3-1: catálogo CN TR-55 y manifiesto de fuentes (hf_geo.catalogo_cn).

Ejecutar desde 07_TOOLBOX:
  python -m pytest -p no:cacheprovider hf_geo/tests
"""
import copy
import json

import pytest

from hf_geo import catalogo_cn as cc


@pytest.fixture(scope="module")
def cat():
    return cc.cargar_catalogo()


@pytest.fixture(scope="module")
def fuentes():
    return cc.cargar_fuentes()


# ---------------------------------------------------------------------------------------------
# Catálogo: valores por fila (TR-55, 1986)

VALORES_TR55 = {
    # fila: (A, B, C, D, tabla, condición)
    "urbano_comercial_85": (89, 92, 94, 95, "2-2a", "85 % impervious area"),
    "urbano_industrial_72": (81, 88, 91, 93, "2-2a", "72 % impervious area"),
    "urbano_residencial_65": (77, 85, 90, 92, "2-2a", "65 % average impervious area"),
    "vial_pavimentada": (98, 98, 98, 98, "2-2a", None),
    "afloramiento_roca": (98, 98, 98, 98, "2-2a", None),
    "bosque_buena": (30, 55, 70, 77, "2-2c", "good"),
    "bosque_pastos_huerto_buena": (32, 58, 72, 79, "2-2c", "good"),
    "matorral_buena": (30, 48, 65, 73, "2-2c", "good"),
    "pastos_buena": (39, 61, 74, 80, "2-2c", None),
    "pastos_regular": (49, 69, 79, 84, "2-2c", "fair"),
    "pastos_pobre": (68, 79, 86, 89, "2-2c", "poor"),
    "cultivos_hilera_recta_buena": (67, 78, 85, 89, "2-2b", "good"),
    "cultivos_curvas_terrazas_buena": (62, 71, 78, 81, "2-2b", "good"),
    "suelo_desnudo": (77, 86, 91, 94, "2-2b", None),
    "agua": (98, 98, 98, 98, "2-2a", None),
}


def test_catalogo_tiene_exactamente_las_filas_esperadas(cat):
    assert set(cat["filas"]) == set(VALORES_TR55)


@pytest.mark.parametrize("fila_id", sorted(VALORES_TR55))
def test_valores_por_fila(cat, fila_id):
    a, b, c, d, tabla, condicion = VALORES_TR55[fila_id]
    assert [cc.cn(cat, fila_id, g) for g in "ABCD"] == [a, b, c, d]
    f = cc.fila(cat, fila_id)
    assert f["fuente"]["documento"] == "TR-55 (1986)"
    assert f["fuente"]["tabla"] == tabla
    if condicion:
        assert f["fuente"]["condicion"].startswith(condicion)


def test_correccion_fila_cultivos(cat):
    """§2.4: 62/71/78/81 es C&T good; hilera recta (SR) good es 67/78/85/89."""
    sr = cc.fila(cat, "cultivos_hilera_recta_buena")
    ct = cc.fila(cat, "cultivos_curvas_terrazas_buena")
    assert sr["fuente"]["fila"] == "Row crops: Straight row (SR)"
    assert ct["fuente"]["fila"] == "Row crops: Contoured & terraced (C&T)"
    assert cc.cn(cat, "cultivos_hilera_recta_buena", "C") - cc.cn(cat, "cultivos_curvas_terrazas_buena", "C") == 7


def test_agua_no_supera_cn_max(cat):
    assert max(cc.fila(cat, "agua")["cn"].values()) == cc.CN_MAX == 98


def test_supuestos_son_afloramiento_y_agua(cat):
    supuestos = {k for k, f in cat["filas"].items() if f["supuesto"]}
    assert supuestos == {"afloramiento_roca", "agua"}
    assert cc.fila(cat, "afloramiento_roca")["sensibilidad"] == "suelo_desnudo"
    agua = cc.fila(cat, "agua")
    assert agua["sensibilidad"] is None
    assert agua["justificacion_sin_sensibilidad"].strip()
    assert agua["fuente"]["fila"] == "Impervious areas (asimilado: cuerpos de agua)"


@pytest.mark.parametrize("justificacion", [None, "", "   "])
def test_supuesto_sin_sensibilidad_ni_justificacion_se_rechaza(cat, tmp_path, justificacion):
    doc = copy.deepcopy(cat)
    doc["filas"]["agua"]["justificacion_sin_sensibilidad"] = justificacion
    with pytest.raises(cc.CatalogoCNError, match="justificacion_sin_sensibilidad"):
        cc.cargar_catalogo(_escribir(tmp_path, doc, "cat.json"))


def test_pct_impermeable_de_filas_urbanas(cat):
    assert {k: cat["filas"][k]["pct_impermeable"] for k in
            ("urbano_comercial_85", "urbano_industrial_72", "urbano_residencial_65")} == \
        {"urbano_comercial_85": 85, "urbano_industrial_72": 72, "urbano_residencial_65": 65}


# Equivalencias de coberturas sin fila (decisiones 12, 16 y 18)

@pytest.mark.parametrize("termino, filas, sensibilidad, decision", [
    ("zonas industriales o comerciales", ["urbano_industrial_72"], "urbano_comercial_85", "18"),
    ("red vial", ["vial_pavimentada"], None, "12"),
    ("afloramientos rocosos", ["afloramiento_roca"], "suelo_desnudo", "12"),
    ("pastos enmalezados", ["pastos_regular"], None, "12"),
    ("espacios naturales", ["matorral_buena"], None, "16"),
])
def test_equivalencias(cat, termino, filas, sensibilidad, decision):
    eq = cc.equivalencia(cat, termino)
    assert (eq["filas"], eq["sensibilidad"], eq["decision"]) == (filas, sensibilidad, decision)


def test_decisiones_15_a_18_registradas(cat):
    assert {"12", "15", "16", "17", "18"} <= set(cat["decisiones"])
    assert cat["regla_mosaicos"]["decisiones"] == ["12", "17"]


def test_decision_21_fila_bosque_pastos_huerto(cat):
    """Decisión 21 (catálogo v1.1): TR-55 2-2c, woods—grass combination (orchard or tree farm), good."""
    assert cat["version"] == "1.1"
    f = cc.fila(cat, "bosque_pastos_huerto_buena")
    assert f["fuente"]["fila"] == "Woods—grass combination (orchard or tree farm)"
    assert f["supuesto"] is False and f["sensibilidad"] is None and f["pct_impermeable"] is None
    assert {"20", "21"} <= set(cat["decisiones"])
    assert cat["cambios"][-1]["decision"] == "21"


# Mosaicos (decisiones 12 y 17)

def test_mosaico_dos_componentes():
    assert cc.pesos_mosaico(["pastos_buena", "cultivos_hilera_recta_buena"]) == \
        {"pastos_buena": 0.5, "cultivos_hilera_recta_buena": 0.5}
    p = cc.pesos_mosaico(["pastos_buena", "matorral_buena"], "ultimo70")
    assert p == pytest.approx({"pastos_buena": 0.3, "matorral_buena": 0.7})


def test_mosaico_tres_componentes():
    comp = ["cultivos_hilera_recta_buena", "pastos_buena", "matorral_buena"]
    assert cc.pesos_mosaico(comp) == pytest.approx({c: 1 / 3 for c in comp})
    assert cc.pesos_mosaico(comp, "primero70") == pytest.approx(
        {"cultivos_hilera_recta_buena": 0.7, "pastos_buena": 0.15, "matorral_buena": 0.15})
    assert cc.pesos_mosaico(comp, "ultimo70") == pytest.approx(
        {"cultivos_hilera_recta_buena": 0.15, "pastos_buena": 0.15, "matorral_buena": 0.7})
    for modo in cc.MODOS_MOSAICO:
        assert sum(cc.pesos_mosaico(comp, modo).values()) == pytest.approx(1.0)


def test_mosaico_cn_de_referencia(cat):
    """CN de 'Mosaico de cultivos, pastos y espacios naturales' en HSG B: (78 + 61 + 48) / 3."""
    comp = ["cultivos_hilera_recta_buena", "pastos_buena", cc.equivalencia(cat, "espacios naturales")["filas"][0]]
    cn_b = sum(w * cc.cn(cat, f, "B") for f, w in cc.pesos_mosaico(comp).items())
    assert cn_b == pytest.approx((78 + 61 + 48) / 3)


# Errores ante lo que no está mapeado

def test_error_fila_desconocida(cat):
    with pytest.raises(cc.CatalogoCNError, match="sin mapear.*'cultivos'"):
        cc.cn(cat, "cultivos", "C")


def test_error_grupo_desconocido(cat):
    for g in ("B/D", "E", "", None):
        with pytest.raises(cc.CatalogoCNError, match="grupo hidrológico de suelo sin mapear"):
            cc.cn(cat, "bosque_buena", g)


def test_error_equivalencia_desconocida(cat):
    with pytest.raises(cc.CatalogoCNError, match="sin fila ni equivalencia.*'Desconocido'"):
        cc.equivalencia(cat, "Desconocido")


def test_error_mosaico_invalido():
    with pytest.raises(cc.CatalogoCNError):
        cc.pesos_mosaico([])
    with pytest.raises(cc.CatalogoCNError):
        cc.pesos_mosaico(["pastos_buena", "pastos_buena"])
    with pytest.raises(cc.CatalogoCNError, match="modo de mosaico"):
        cc.pesos_mosaico(["a", "b"], "mitad")


def _escribir(tmp_path, doc, nombre):
    ruta = tmp_path / nombre
    ruta.write_text(json.dumps(cc.con_hash(doc), ensure_ascii=False), encoding="utf-8")
    return ruta


def test_catalogo_editado_sin_hash_se_rechaza(cat, tmp_path):
    doc = copy.deepcopy(cat)
    doc["filas"]["bosque_buena"]["cn"]["B"] = 60
    ruta = tmp_path / "cat.json"
    ruta.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(cc.CatalogoCNError, match="sha256_contenido"):
        cc.cargar_catalogo(ruta)


@pytest.mark.parametrize("mutar, mensaje", [
    (lambda d: d["filas"]["agua"]["cn"].update(A=100), "fuera de"),
    (lambda d: d["filas"]["bosque_buena"]["cn"].pop("D"), "exactamente los grupos"),
    (lambda d: d["filas"]["pastos_buena"]["fuente"].update(tabla=""), "falta la cita"),
    (lambda d: d["filas"]["afloramiento_roca"].update(sensibilidad=None), "sensibilidad"),
    (lambda d: d["equivalencias"]["red vial"].update(filas=["calle"]), "no existe"),
    (lambda d: d["filas"]["bosque_buena"]["cn"].update(A=80), "crecer de A a D"),
])
def test_catalogo_invalido_se_rechaza(cat, tmp_path, mutar, mensaje):
    doc = copy.deepcopy(cat)
    mutar(doc)
    with pytest.raises(cc.CatalogoCNError, match=mensaje):
        cc.cargar_catalogo(_escribir(tmp_path, doc, "cat.json"))


# ---------------------------------------------------------------------------------------------
# Manifiesto de fuentes

@pytest.mark.parametrize("fid, componente, rol, estado, admisible", [
    ("cobertura_amva_2022_2023", "cobertura", "principal", "pendiente", False),
    ("cobertura_ideam_clc_2024", "cobertura", "respaldo", "solicitada", False),     # R4-C3-9
    ("cobertura_esri_io_lulc_2024", "cobertura", "contraste", "pendiente", False),
    ("cobertura_siata_lclu_2019_2026", "cobertura", "contraste", "admisible_con_condiciones", True),
    ("cobertura_sinchi_2023_amazonia", "cobertura", "descartada", "descartada", False),
    ("cobertura_coberturas96", "cobertura", "historica", "historica", False),
    ("suelo_pomca_aburra_2017", "suelo", "principal", "admisible_con_condiciones", True),
    ("suelo_igac_antioquia_vf", "suelo", "secundaria", "no_admisible", False),
    ("suelo_hysogs250m", "suelo", "contraste", "pendiente", False),
    ("suelo_soilgrids_hf_hsg_001", "suelo", "historica", "historica", False),
    ("suelo_zonificacion_tierras", "suelo", "descartada", "descartada", False),
])
def test_estado_de_cada_fuente(fuentes, fid, componente, rol, estado, admisible):
    f = cc.fuente(fuentes, fid)
    assert (f["componente"], f["rol"], f["estado"], f["admisible"]) == (componente, rol, estado, admisible)


def test_pomca_admisible_con_condiciones(fuentes):
    f = cc.exigir_admisible(fuentes, "suelo_pomca_aburra_2017")
    assert f["escala_o_resolucion"] == "1:25.000"
    assert any("CL_HIDROL" in c for c in f["condiciones"])


def test_igac_solo_con_descarga_oficial(fuentes):
    f = cc.fuente(fuentes, "suelo_igac_antioquia_vf")
    assert f["etiqueta_salida"] == "fuente secundaria 1:100.000"
    with pytest.raises(cc.FuentesCNError, match="descarga oficial del IGAC"):
        cc.exigir_admisible(fuentes, "suelo_igac_antioquia_vf")


def test_amva_pendiente_del_documento(fuentes):
    with pytest.raises(cc.FuentesCNError, match="falta entidad responsable.*falta documento fuente"):
        cc.exigir_admisible(fuentes, "cobertura_amva_2022_2023")


def test_fuente_desconocida(fuentes):
    with pytest.raises(cc.FuentesCNError, match="sin registrar"):
        cc.fuente(fuentes, "corine_2018")


def test_decision_19_respaldo_clc_2024(fuentes):
    """Decisión 19: el respaldo de cobertura es IDEAM Cobertura de la Tierra 100K Periodo 2024;
    la entrada CLC 2020 se eliminó (no estaba en disco y no aporta frente a la 2024)."""
    respaldos = [f["id"] for f in fuentes["fuentes"] if f["componente"] == "cobertura" and f["rol"] == "respaldo"]
    assert respaldos == ["cobertura_ideam_clc_2024"]
    f = cc.fuente(fuentes, "cobertura_ideam_clc_2024")
    assert f["entidad"].startswith("Instituto de Hidrología, Meteorología y Estudios Ambientales (IDEAM)")
    assert (f["escala_o_resolucion"], f["anio"]) == ("1:100.000", "2024")
    ficha = f["ficha_catalogo"]
    assert (ficha["nombre_capa"], ficha["uuid"], ficha["version"]) == (
        "e_cobertura_tierra_2024", "65d97271-149f-4b75-a5d0-34f86cb7518a", "1.0")
    assert (ficha["creada"], ficha["modificada"], ficha["estado"]) == ("2026-05-15", "2026-06-25", "oficializada")
    assert any(c.startswith("nivel_3") for c in ficha["campos"]) and any(c.startswith("codigo") for c in ficha["campos"])
    with pytest.raises(cc.FuentesCNError, match="falta documento fuente.*falta CRS.*falta SHA-256 de cada archivo"):
        cc.exigir_admisible(fuentes, "cobertura_ideam_clc_2024")
    with pytest.raises(cc.FuentesCNError, match="sin registrar"):
        cc.fuente(fuentes, "cobertura_ideam_clc_2020")
    assert any(c["decision"] == "19" for c in fuentes["cambios"])
    assert "2024" in fuentes["admisibilidad"]["combinada"] and "CLC 2020" not in fuentes["admisibilidad"]["combinada"]


def test_c3_9_ideam_2024_solicitada_con_radicado(fuentes):
    """R4-C3-9: la cobertura IDEAM 2024 pasa a 'solicitada' con el radicado IDEAM; no se registra el PIN de consulta
    y la admisibilidad no cambia (sigue faltando documento, CRS y SHA-256)."""
    assert fuentes["version"] == "1.4"
    f = cc.fuente(fuentes, "cobertura_ideam_clc_2024")
    assert f["estado"] == "solicitada" and f["admisible"] is False
    assert f["ficha_catalogo"]["uuid"] == "65d97271-149f-4b75-a5d0-34f86cb7518a"
    s = f["solicitud"]
    assert (s["entidad"], s["radicado"], s["fecha"]) == ("IDEAM", "20269910199724", "2026-12-09")
    assert not {k.lower() for k in s} & set(cc.CAMPOS_SOLICITUD_PROHIBIDOS)
    texto = json.dumps(fuentes, ensure_ascii=False).lower()
    assert '"pin' not in texto                                         # ningún campo de PIN en el manifiesto
    assert any(c["version"] == "1.4" and "20269910199724" in c["cambio"] for c in fuentes["cambios"])


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda f: f.pop("solicitud"), "exige solicitud"),
    (lambda f: f["solicitud"].update(radicado=""), "exige solicitud"),
    (lambda f: f["solicitud"].update(fecha="09/12/2026"), "no es AAAA-MM-DD"),
    (lambda f: f["solicitud"].update(pin_consulta="1234"), "credenciales de consulta"),
    (lambda f: f.update(estado="pendiente"), "debe ser 'solicitada'"),
])
def test_c3_9_solicitada_validada(fuentes, cambio, mensaje):
    d = copy.deepcopy(fuentes)
    cambio(cc.fuente(d, "cobertura_ideam_clc_2024"))
    with pytest.raises(cc.FuentesCNError, match=mensaje):
        cc.validar_fuentes(d)


def test_sinchi_descartada_fuera_del_dominio(fuentes):
    """Decisión 23: 'fuera del dominio' es un límite de uso (condición), no un bloqueo documental.
    Sigue sin ser admisible por falta de documento y de SHA-256, y su rol la descarta."""
    f = cc.fuente(fuentes, "cobertura_sinchi_2023_amazonia")
    assert f["bloqueos"] == [] and any("fuera del dominio (Amazonía, SINCHI)" in c for c in f["condiciones"])
    assert f["cobertura_dominio_idf_pct"] == 0.0
    with pytest.raises(cc.FuentesCNError, match="falta documento fuente.*falta SHA-256 de cada archivo"):
        cc.exigir_admisible(fuentes, "cobertura_sinchi_2023_amazonia")


def test_decision_23_esri_solo_contraste_es_condicion(fuentes):
    """Decisión 23: Esri/IO 2024 lleva 'solo contraste' como condición, igual que SIATA. El validador recalcula:
    sigue pendiente porque falta el documento fuente, no por su rol."""
    for fid in ("cobertura_esri_io_lulc_2024", "cobertura_siata_lclu_2019_2026"):
        f = cc.fuente(fuentes, fid)
        assert f["bloqueos"] == [] and any(c.lower().startswith("solo contraste") for c in f["condiciones"]), fid
    esri = cc.fuente(fuentes, "cobertura_esri_io_lulc_2024")
    assert cc.evaluar_fuente(esri) == esri["motivos_no_admisible"] == ["falta documento fuente identificado por SHA-256"]
    assert not any("rol" in m for f in fuentes["fuentes"] for m in f["motivos_no_admisible"])
    assert {c["decision"] for c in fuentes["cambios"] if c["version"] == "1.3"} == {"23", "25"}


def test_decision_25_amva_sigue_principal_con_contraste_siata(fuentes):
    f = cc.fuente(fuentes, "cobertura_amva_2022_2023")
    assert (f["rol"], f["estado"]) == ("principal", "pendiente")
    obs = " ".join(f["observaciones"])
    assert "Decisión 25" in obs and "+30 %" in obs and "+31 %" in obs and "+59 %" in obs


def test_siata_contraste_registrada_por_manifiesto(fuentes):
    """R4-C3-3b: serie SIATA 2019-2026 (DOI 10.83041/DPUYLE v1.1) como cobertura de contraste.
    La admisibilidad es la que calcula el validador; el uso queda limitado por el rol y las condiciones."""
    f = cc.exigir_admisible(fuentes, "cobertura_siata_lclu_2019_2026")
    assert cc.evaluar_fuente(f) == []
    assert f["entidad"].startswith("SIATA") and "AMVA" in f["entidad"]
    assert (f["dataset"]["doi"], f["dataset"]["version"], f["dataset"]["publicado"]) == ("10.83041/DPUYLE", "1.1", "2026-10-05")
    assert f["documento_fuente"]["archivo"].endswith("Generalidades_Coberturas_ValleAburra.pdf")
    assert f["documento_fuente"]["sha256"] == "3e0e89ff3367b4ba3df2b6d4cc1215fb4a75e7748f2cc598f26646be4fa55823"
    assert cc.RX_SHA.match(f["manifiesto"]["sha256"]) and f["manifiesto"]["filas"] == 11 == len(f["archivos"])
    anios = sorted(a["archivo"][-17:-13] for a in f["archivos"] if a["archivo"].endswith(".geojson"))
    assert anios == [str(y) for y in range(2019, 2027)]
    assert f["crs"].startswith("EPSG:4326") and f["escala_o_resolucion"].startswith("1:25.000")
    assert any("Solo contraste" in c for c in f["condiciones"]) and any("Citar el dataset" in c for c in f["condiciones"])
    assert any("1CJGDM" in o and "DRAFT" in o for o in f["observaciones"])
    # el rol de contraste nunca da la cobertura del CN: sigue habiendo una sola principal (AMVA)
    principales = [x["id"] for x in fuentes["fuentes"] if x["componente"] == "cobertura" and x["rol"] == "principal"]
    assert principales == ["cobertura_amva_2022_2023"]


def test_todos_los_sha_registrados_son_validos(fuentes):
    for f in fuentes["fuentes"]:
        for a in f["archivos"]:
            assert cc.RX_SHA.match(a["sha256"]), (f["id"], a["archivo"])


def test_fuente_sin_entidad_o_sin_documento_no_es_admisible(fuentes, tmp_path):
    pomca = cc.fuente(fuentes, "suelo_pomca_aburra_2017")
    for campo in ("entidad", "documento_fuente"):
        f = copy.deepcopy(pomca)
        f[campo] = None
        assert cc.evaluar_fuente(f), campo
        # declarada admisible igualmente → el validador rechaza el manifiesto
        doc = copy.deepcopy(fuentes)
        doc["fuentes"] = [f if x["id"] == f["id"] else x for x in doc["fuentes"]]
        with pytest.raises(cc.FuentesCNError, match="declara admisible=True"):
            cc.cargar_fuentes(_escribir(tmp_path, doc, f"fuentes_{campo}.json"))


def test_documento_con_sha_invalido_no_es_admisible(fuentes):
    f = copy.deepcopy(cc.fuente(fuentes, "suelo_pomca_aburra_2017"))
    f["documento_fuente"]["sha256"] = "2d99f96d…12df5db"
    assert "falta documento fuente identificado por SHA-256" in cc.evaluar_fuente(f)


def test_el_rol_no_entra_en_la_admisibilidad(fuentes, tmp_path):
    """Decisión 23: la admisibilidad es solo documental; el rol decide el uso (producir_hsg solo acepta la
    cobertura principal o la de respaldo). Una fuente histórica o descartada lleva su rol como estado."""
    f = copy.deepcopy(cc.fuente(fuentes, "suelo_pomca_aburra_2017"))
    for rol in ("historica", "descartada", "contraste"):
        f["rol"] = rol
        assert cc.evaluar_fuente(f) == [], rol
    doc = copy.deepcopy(fuentes)
    c96 = cc.fuente(doc, "cobertura_coberturas96")
    c96["estado"] = "pendiente"
    with pytest.raises(cc.FuentesCNError, match="el estado de una fuente histórica o descartada es su rol"):
        cc.cargar_fuentes(_escribir(tmp_path, doc, "fuentes_rol.json"))


@pytest.mark.parametrize("mutar, mensaje", [
    (lambda d: d["fuentes"][0].update(rol="primaria"), "rol 'primaria' no válido"),
    (lambda d: d["fuentes"][0].update(componente="clima"), "componente"),
    (lambda d: d["fuentes"][1].update(rol="principal"), "exactamente una fuente principal"),
    (lambda d: d["fuentes"].append(copy.deepcopy(d["fuentes"][0])), "repetidos"),
    (lambda d: d["fuentes"][0].update(motivos_no_admisible=[]), "motivos_no_admisible"),
])
def test_manifiesto_invalido_se_rechaza(fuentes, tmp_path, mutar, mensaje):
    doc = copy.deepcopy(fuentes)
    mutar(doc)
    with pytest.raises(cc.FuentesCNError, match=mensaje):
        cc.cargar_fuentes(_escribir(tmp_path, doc, "fuentes.json"))


def test_cli_valida(capsys):
    assert cc.main([]) == 0
    assert "suelo_pomca_aburra_2017" in capsys.readouterr().out
