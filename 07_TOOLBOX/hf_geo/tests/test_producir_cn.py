"""Pruebas de hf_geo.producir_cn (R4-C3-4): cn.json para el motor.

Criterios de §8 (C3-4): SHA de cn.json estable en dos corridas; Σ áreas = área de la cuenca ± 0,5 %;
cuenca fuera de la capa AMVA → error que lo dice; delta frente a 79,07 explicado por componente;
`pct_impermeable_derivado` solo informativo; estado provisional (decisión 7); SHA-256 de hsg_cn.json
y de las tablas gobernadas. R4-C3-6/R4-C3-7: estado por las cuatro condiciones de la decisión 31, calculadas con evidencia (decisión 32).
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import box

from hf_geo import catalogo_cn as cc
from hf_geo import condiciones_d31 as cd
from hf_geo import hsg_ucs as hu
from hf_geo import mapeo_corine_n3 as mc
from hf_geo import producir_cn as pc
from hf_geo import producir_hsg as ph

DATOS = Path(__file__).resolve().parent / "datos"
CRS = ph.CRS_TRABAJO
CUENCA = box(0, 0, 1000, 1000)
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
def ref():
    return json.loads((DATOS / "hsg_cn_cuencas_c3_3d.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------
# Cuencas de la línea base (fixture de piezas de C3-3d)

@pytest.mark.parametrize("cuenca,imp", [("IGUANA", 25.66), ("V1", 19.41), ("V2", 20.94)])
def test_cuencas_cn_areas_e_impermeable_informativo(piezas, tabla, cat, mapeo, ref, cuenca, imp):
    p = piezas[cuenca]["piezas"]
    cn = ph.calcular_cn(p, tabla, cat, mapeo)["cn"]
    assert round(cn, 4) == ref["cuencas"][cuenca]["cn_4d"]
    suma = sum(x["area_m2"] for x in p) / piezas[cuenca]["area_cuenca_m2"]
    assert abs(suma - 1) * 100 <= pc.TOL_AREA_PCT                   # Σ áreas = área de la cuenca ± 0,5 %
    assert round(pc.pct_impermeable_derivado(p, cat, mapeo), 2) == imp


def test_delta_frente_a_79_07_por_componente(piezas, tabla, cat, mapeo):
    """79,07 (coberturas96 × HSG global SoilGrids × tabla de producir_cn) → 69,15 (C3), paso a paso."""
    p = piezas["IGUANA"]["piezas"]
    cn = ph.calcular_cn(p, tabla, cat, mapeo)["cn"]
    d = pc.delta_historico(p, cat, mapeo, cn, pc.cargar_historico())
    assert d["referencia"]["cn"] == 79.07 and d["referencia"]["caso"] == "La_Iguana_PC80"
    assert d["cn_reproducido"] == pytest.approx(79.07, abs=0.005)    # reproduce HF_CN_001
    pasos = {s["componente"]: s for s in d["pasos"]}
    assert list(pasos) == ["tabla", "cobertura", "hsg"]
    assert pasos["tabla"]["delta"] == pytest.approx(5.6075, abs=1e-4)      # Cultivos: C&T → hilera recta
    assert pasos["cobertura"]["delta"] == pytest.approx(-7.1797, abs=1e-4)
    assert pasos["hsg"]["delta"] == pytest.approx(-8.3460, abs=1e-4)
    assert pasos["hsg"]["cn_hasta"] == d["cn_c3"] == pytest.approx(69.1476, abs=1e-4)
    assert sum(s["delta"] for s in d["pasos"]) == pytest.approx(d["delta_total"], abs=2e-4)
    assert d["delta_total"] == pytest.approx(d["cn_c3"] - d["cn_reproducido"], abs=2e-4)  # valores a 4 decimales


def test_historico_con_grupo_a_o_d_da_error(piezas, cat, mapeo):
    h = pc.cargar_historico()
    h = dict(h, hsg_distribucion_pct={"A": 0, "B": 10, "C": 80, "D": 10})
    with pytest.raises(pc.ProducirCNError, match="A o D"):
        pc.delta_historico(piezas["IGUANA"]["piezas"], cat, mapeo, 69.0, h)


# ---------------------------------------------------------------------------------------------
# Productor con capas sintéticas (EPSG:32618)

SUB_IGUANA = box(-10, -10, 1010, 1010)          # la cuenca es el 96,1 % de la subcuenca → corresponde


def _capas(tmp_path, cob_partes=None, subcuenca=SUB_IGUANA):
    import pyogrio

    cu = tmp_path / "cuenca.geojson"
    gpd.GeoDataFrame({"id": [1]}, geometry=[CUENCA], crs=CRS).to_crs("EPSG:4326").to_file(cu, driver="GeoJSON")
    cob_partes = cob_partes or [(box(-10, -10, 500, 1010), "Tejido urbano continuo", "1.1.1 Tejido urbano continuo"),
                                (box(500, -10, 1010, 1010), "Bosque denso", "3.1.1 Bosque denso")]
    cob = gpd.GeoDataFrame({"N3_COBERT": [p[1] for p in cob_partes], "OBSERV": [p[2] for p in cob_partes]},
                           geometry=[p[0] for p in cob_partes], crs=CRS)
    pyogrio.write_dataframe(cob, tmp_path / "cob.gpkg")
    su = gpd.GeoDataFrame({"SIMB_U_CAR": ["MSfv-2 a", "ZU"], "OBSERV": ["MKA", None],
                           "RES_TAX_UC": [TAX_MKA, " "], "CARACT_SUE": [DESC_MKA, " "]},
                          geometry=[box(-10, -10, 1010, 500), box(-10, 500, 1010, 1010)], crs=CRS)
    pyogrio.write_dataframe(su, tmp_path / "suelo.gpkg", layer="Suelo")
    # Subcuencas del POMCA (capa CuencaHidrografica, campo NOMENCLAT) para la condición (d)
    sub = gpd.GeoDataFrame({"NOMENCLAT": ["Q. LA IGUANÁ"]}, geometry=[subcuenca], crs=CRS)
    pyogrio.write_dataframe(sub, tmp_path / "suelo.gpkg", layer="CuencaHidrografica")
    return cu, tmp_path / "cob.gpkg", tmp_path / "suelo.gpkg"


def _ejecutar(tmp_path, out, tabla, cat, mapeo, fuentes, **kw):
    cu, cob, suelo = _capas(tmp_path, kw.pop("cob_partes", None), kw.pop("subcuenca", SUB_IGUANA))
    return pc.ejecutar(cu, tmp_path / out, cobertura=cob, suelo=suelo, verificar_sha=False,
                       tabla=tabla, cat=cat, mapeo=mapeo, fuentes=fuentes, **kw)


def test_cn_json_reproducible_y_trazable(tmp_path, tabla, cat, mapeo, fuentes):
    shas = [_ejecutar(tmp_path, f"out{i}", tabla, cat, mapeo, fuentes)[1] for i in (1, 2)]
    assert shas[0] == shas[1] and set(shas[0]) == {"cn.json", "hsg_cn.json", "hsg_cuenca.geojson"}
    out = tmp_path / "out1"
    cn = json.loads((out / "cn.json").read_text(encoding="utf-8"))
    assert cn["producto"] == "HF_CN_CUENCA" and cn["unidad"] == "R4-C3-4"
    assert cn["estado"] == "provisional" and "decisión 7" in cn["motivo_estado"][0]   # decisión 7
    # Decisión 31/32: sin corrida ni eventos, con la cobertura del repo no admisible, faltan las cuatro
    d31 = cn["condiciones_d31"]
    assert d31["faltantes"] == ["a", "b", "c", "d"] and d31["cobertura_id"] == "cobertura_amva_2022_2023"
    assert [m.split(")")[0] for m in cn["motivo_estado"]] == [f"decisión 31 ({i}" for i in "abcd"]
    assert d31["sha256_archivo"] == ph.sha256_archivo(cd.RUTA_CONDICIONES)
    assert d31["sha256_contenido"] == cd.cargar()["sha256_contenido"]
    assert all(c["evaluacion"] == "calculada" for c in d31["condiciones"])
    assert "evidencias_d31" not in cn
    assert any("faltan las condiciones a, b, c, d" in a for a in cn["advertencias"])
    # Cuartos: urbano continuo × B (92) y × ZU-D (95); bosque × B (55) y × D (77). Sin mezcla con 98.
    assert cn["cn"]["valor"] == pytest.approx((92 + 95 + 55 + 77) / 4, abs=0.005)
    assert cn["cn"]["condicion_humedad"] == "AMC II" and cn["cn"]["fuente"] == "coberturas_hsg"
    assert "sin mezcla con CN 98" in cn["regla_impermeable"]
    assert cn["pct_impermeable_derivado"]["valor"] == 42.5                # mitad urbano continuo (85 %)
    assert "solo informativo" in cn["pct_impermeable_derivado"]["uso"]
    assert cn["areas"]["diferencia_pct"] == 0 and cn["areas"]["tolerancia_pct"] == 0.5
    assert cn["suelo"] == {"id": "suelo_pomca_aburra_2017", "rol": "principal", "fuente": "POMCA 1:25.000",
                           "secundaria": False}
    # SHA-256 de las salidas de C3-3 y de las tablas gobernadas (archivo y contenido)
    assert cn["salidas_c3_3"]["hsg_cn.json"]["sha256"] == ph.sha256_archivo(out / "hsg_cn.json")
    assert cn["salidas_c3_3"]["hsg_cuenca.geojson"]["sha256"] == ph.sha256_archivo(out / "hsg_cuenca.geojson")
    assert set(cn["tablas"]) == {"HF_CN_CATALOGO_TR55", "HF_CN_MAPEO_CORINE_N3", "HF_HSG_UCS", "HF_FUENTES_CN",
                                 "HF_CN_CONDICIONES_D31", "HF_POMCA_CAUDALES_MAX", "HF_EVENTOS_QP_OBSERVADOS",
                                 "HF_ARC_NEH630_T10_1"}
    for tid, t in cn["tablas"].items():
        assert t["sha256_archivo"] == ph.sha256_archivo(pc.RUTAS_TABLAS[tid])
    assert cn["tablas"]["HF_HSG_UCS"]["sha256_contenido"] == tabla["sha256_contenido"]
    assert {s["id"] for s in cn["sensibilidades"]} >= {"ZU_C", "dudosos_B", "dudosos_D", "mosaicos_primero70"}
    assert "delta_historico" not in cn


def test_suma_de_areas_fuera_de_tolerancia_da_error(tmp_path, tabla, cat, mapeo, fuentes):
    cu, cob, suelo = _capas(tmp_path)
    res, _, piezas = pc.producir(cu, cobertura=cob, suelo=suelo, verificar_sha=False,
                                 tabla=tabla, cat=cat, mapeo=mapeo, fuentes=fuentes)
    menos = copy.deepcopy(piezas)
    menos[0]["area_m2"] *= 0.97                                          # −0,75 % del área de la cuenca
    with pytest.raises(pc.ProducirCNError, match=r"Σ áreas .*tolerancia ±0.5 %"):
        pc.construir(res, menos, {}, cat, mapeo, tabla, fuentes)


def test_cuenca_fuera_de_la_capa_amva_da_error_que_lo_dice(tmp_path, tabla, cat, mapeo, fuentes):
    mitad = [(box(-10, -10, 500, 1010), "Tejido urbano continuo", "1.1.1 Tejido urbano continuo")]
    with pytest.raises(pc.ProducirCNError, match=r"fuera de la capa de cobertura Coberturas 2022-2023 .*"
                                                 r"\(cobertura_amva_2022_2023\)"):
        _ejecutar(tmp_path, "out", tabla, cat, mapeo, fuentes, cob_partes=mitad)


def test_etiqueta_fuente_secundaria():
    assert pc.etiqueta_suelo({"rol": "secundaria", "etiqueta": "IGAC"}) == "fuente secundaria 1:100.000"
    assert pc.etiqueta_suelo({"rol": "principal", "etiqueta": "POMCA 1:25.000"}) == "POMCA 1:25.000"


def test_cli_producir_cn_error_sale_con_2(tmp_path, capsys):
    assert pc.main(["--cuenca", str(tmp_path / "no_existe.geojson"), "--out", str(tmp_path / "o"),
                    "--cobertura", str(tmp_path / "no.shp")]) == 2
    assert "ERROR:" in capsys.readouterr().err


# ---------------------------------------------------------------------------------------------
# Decisiones 31 y 32 (R4-C3-6, R4-C3-7): estado de cn.json con las cuatro condiciones calculadas

CN_SINT = 79.75                                  # (92 + 95 + 55 + 77) / 4
QP = {2.33: 20.0, 5: 25.0, 10: 30.0, 25: 35.0, 50: 38.0, 100: 40.0}


def _fuentes_a(fuentes):
    """HF_FUENTES_CN con la cobertura AMVA admisible (condición (a) cumplida)."""
    f = copy.deepcopy(fuentes)
    amva = cc.fuente(f, "cobertura_amva_2022_2023")
    amva.update(admisible=True, estado="admisible", motivos_no_admisible=[])
    return f


def _tormenta(tmp_path, cn=CN_SINT, **cambios):
    """tormenta_diseno.json con la estructura del motor (R4-C4-3), escrito en disco."""
    arc = cd.cargar_arc()
    trs = list(QP)
    def por_tr(f):
        return [{"Tr": t, "Ptotal_mm": 50.0, "Pe_total_mm": 10.0, "Qp_m3s": round(QP[t] * f, 2)} for t in trs]
    conv = {"id": "HF_ARC_NEH630_T10_1", "sha256_contenido": arc["sha256_contenido"],
            "verificacion_dato_gobernado": {"sha256_contenido": arc["sha256_contenido"]}}
    t = {"duracion_origen": "tc", "dt_origen": "convergencia", "qp_diseno": [{"Tr": x, "Qp_m3s": QP[x]} for x in trs],
         "arc": {"arc_diseno": "II", "conversion": conv, "cn_base": cn,
                 "sensibilidad": [{"arc": a, "es_diseno": a == "II", "cn_efectivo": cn, "por_tr": por_tr(f)}
                                  for a, f in (("I", 0.4), ("II", 1.0), ("III", 1.8))]}}
    t.update(cambios)
    p = tmp_path / "corrida" / "tormenta_diseno.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(t, indent=1), encoding="utf-8")
    return p


def _leer(tmp_path, out):
    return json.loads((tmp_path / out / "cn.json").read_text(encoding="utf-8"))


def _estados(cn):
    return {c["id"]: c["estado"] for c in cn["condiciones_d31"]["condiciones"]}


def test_d31_a_cumplida_sin_corrida_es_provisional(tmp_path, tabla, cat, mapeo, fuentes):
    _ejecutar(tmp_path, "o", tabla, cat, mapeo, _fuentes_a(fuentes))
    cn = _leer(tmp_path, "o")
    assert cn["estado"] == "provisional" and cn["condiciones_d31"]["faltantes"] == ["b", "c", "d"]
    assert _estados(cn) == {"a": "cumplida", "b": "pendiente", "c": "pendiente", "d": "pendiente"}
    c = cn["condiciones_d31"]["condiciones"]
    assert "sin eventos registrados" in c[2]["motivo"] and "falta el Q de diseño de HidroFlow" in c[3]["motivo"]


def test_d31_b_presente_y_d_con_contraste(tmp_path, tabla, cat, mapeo, fuentes):
    torm = _tormenta(tmp_path)
    _, shas = _ejecutar(tmp_path, "o", tabla, cat, mapeo, _fuentes_a(fuentes), tormenta=torm)
    cn = _leer(tmp_path, "o")
    assert _estados(cn) == {"a": "cumplida", "b": "cumplida", "c": "pendiente", "d": "cumplida"}
    assert cn["estado"] == "provisional" and cn["condiciones_d31"]["faltantes"] == ["c"]
    sha = hashlib.sha256(torm.read_bytes()).hexdigest()
    copia = tmp_path / "o" / pc.EVIDENCIA_B
    assert copia.read_bytes() == torm.read_bytes() and shas[pc.EVIDENCIA_B] == sha
    assert cn["evidencias_d31"]["b"] == {"archivo": pc.EVIDENCIA_B, "sha256": sha, "origen": "tormenta_diseno.json"}
    assert pc.EVIDENCIA_B not in cn["salidas_c3_3"]
    b, d = cn["condiciones_d31"]["condiciones"][1], cn["condiciones_d31"]["condiciones"][3]
    assert b["evidencia"]["sha256"] == sha
    con = d["evidencia"]["contraste"]
    assert con["subcuenca"]["codigo_nss"] == "2701-01-076" and con["tr_sin_valor_pomca"] == [25]
    assert [(f["tr"], f["q_pomca_m3s"], f["q_hidroflow_m3s"]) for f in con["filas"]][-1] == (100, 20.37, 40.0)
    assert [f["advertencia"] for f in con["filas"]] == [True, True, True, True, False]
    assert any("fuera de 0.5-2" in a for a in cn["advertencias"])


def test_d31_b_con_otro_cn_es_pendiente(tmp_path, tabla, cat, mapeo, fuentes):
    _ejecutar(tmp_path, "o", tabla, cat, mapeo, _fuentes_a(fuentes), tormenta=_tormenta(tmp_path, cn=88))
    cn = _leer(tmp_path, "o")
    assert _estados(cn)["b"] == "pendiente" and "la corrida usó CN 88" in cn["condiciones_d31"]["condiciones"][1]["motivo"]


def test_d31_tormenta_que_no_es_del_motor_da_error(tmp_path):
    p = tmp_path / "t.json"
    p.write_text("{}", encoding="utf-8")
    with pytest.raises(pc.ProducirCNError, match="sin bloque arc"):
        pc.leer_tormenta(p)


def test_d31_d_sin_correspondencia_demostrada(tmp_path, tabla, cat, mapeo, fuentes):
    _ejecutar(tmp_path, "o", tabla, cat, mapeo, _fuentes_a(fuentes), tormenta=_tormenta(tmp_path),
              subcuenca=box(-10, -10, 3000, 1010))           # la cuenca es ~33 % de la subcuenca
    cn = _leer(tmp_path, "o")
    d = cn["condiciones_d31"]["condiciones"][3]
    assert d["estado"] == "no_disponible_demostrado" and cn["condiciones_d31"]["faltantes"] == ["c"]
    cand = d["evidencia"]["correspondencia"]["candidatos"][0]
    assert cand["codigo_nss"] == "2701-01-076" and cand["fraccion_subcuenca_pomca_pct"] < 90


def test_d31_admisible_solo_si_las_cuatro_cuentan(tmp_path, tabla, cat, mapeo, fuentes, monkeypatch):
    monkeypatch.setattr(cd, "evaluar_c", lambda k, e, s: ("cumplida", "", {}))
    _ejecutar(tmp_path, "o", tabla, cat, mapeo, _fuentes_a(fuentes), tormenta=_tormenta(tmp_path))
    cn = _leer(tmp_path, "o")
    assert cn["estado"] == "admisible" and cn["motivo_estado"] == [] and cn["condiciones_d31"]["faltantes"] == []
    assert not any("decisión 31" in a for a in cn["advertencias"])
    _ejecutar(tmp_path, "o2", tabla, cat, mapeo, fuentes, tormenta=_tormenta(tmp_path))   # sin (a)
    cn = _leer(tmp_path, "o2")
    assert cn["estado"] == "provisional" and cn["condiciones_d31"]["faltantes"] == ["a"]
    assert "no admisible" in cn["motivo_estado"][0] and "decisión 7" in cn["motivo_estado"][0]
