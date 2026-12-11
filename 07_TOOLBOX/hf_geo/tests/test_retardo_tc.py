"""Pruebas de hf_geo.retardo_tc (R4-TC-1, decisión 42): criterios, control de calidad sin imputación, Thiessen,
núcleo y centroide, detección de eventos con series sintéticas, IC de la mediana, compatibilidad y reconstrucción
del dato gobernado desde las descargas (si HIDROFLOW_DATA_ROOT las tiene)."""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from hf_geo import catalogo_cn as cc
from hf_geo import retardo_tc as rt

TOOLBOX = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def criterios():
    return rt.cargar_criterios()


# ---------------------------------------------------------------------------------------------------- criterios

REPO = TOOLBOX.parent
HIST = REPO / "docs" / "hidrologia" / "R4_TC" / "salidas" / "historia_v1_0"
SHA_V10 = "3d2fd1cb6c6e6ba4b2f1aeec28b83b982e1fbb360d7127915ab623ca4afc6d08"


def test_criterios_hash_y_fijados_antes(criterios):
    assert criterios["version"] == "1.1" and criterios["decision"]["numero"] == 42
    assert criterios["fijados_antes_de_resultados"]["series_leidas_al_fijar"] == 0
    acl = criterios["fijados_antes_de_resultados"]["aclaraciones_posteriores"]
    assert [a["version"] for a in acl] == ["1.1"] and acl[0]["fecha"] == "2026-12-11"
    assert sorted(criterios["compatibilidad"]["estados_regla_comun"]) == sorted(rt.ESTADOS_REGLA_COMUN)
    assert criterios["estadistica"]["n_minimo"] == 8 and criterios["estadistica"]["confianza_milesimas"] == 900
    assert [e["codigo"] for e in criterios["estaciones"]] == [333, 238, 754, 182]


def test_criterios_alterados_o_con_resultados(criterios, tmp_path):
    d = copy.deepcopy(criterios)
    d["tormenta"]["lluvia_areal_minima_centesimas_mm"] = 100
    p = tmp_path / "c.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(rt.RetardoTcError):
        rt.cargar_criterios(p)
    d = cc.con_hash({**copy.deepcopy(criterios), "ganador": "Témez"})
    with pytest.raises(rt.RetardoTcError, match="ganador"):
        rt.validar_criterios(d)
    d = copy.deepcopy(criterios)
    d["metrica"]["nucleo_inicio_milesimas"] = 950
    with pytest.raises(rt.RetardoTcError, match="núcleo"):
        rt.validar_criterios(d)
    d = copy.deepcopy(criterios)
    del d["compatibilidad"]["estados_regla_comun"]["insuficiente"]
    with pytest.raises(rt.RetardoTcError, match="estados_regla_comun"):
        rt.validar_criterios(d)


def test_v1_1_solo_aclara_respecto_de_v1_0(criterios):
    """La v1.0 sellada se conserva y la v1.1 no cambia ningún umbral (solo textos del núcleo, de los estados y de la serie del pico)."""
    v10 = json.loads((HIST / "HF_TC_RETARDO_CRITERIOS_v1.0.json").read_text(encoding="utf-8"))
    assert v10["sha256_contenido"] == SHA_V10 == cc.sha256_contenido(v10)

    def enteros(d, pre=""):
        out = {}
        for k, v in d.items():
            if isinstance(v, dict):
                out.update(enteros(v, f"{pre}{k}."))
            elif isinstance(v, int) and not isinstance(v, bool):
                out[pre + k] = v
        return out
    assert enteros(v10) == enteros(criterios)


def test_ventana_de_suavizado_texto_igual_al_codigo(criterios):
    """El texto de los criterios (respuesta.serie_del_pico) y el código usan la misma ventana: mediana CENTRADA de
    5 min, t−2..t+2, con ≥ 3 válidos. Esperados a mano sobre x(t) = t (t = 0..9):
    - centrada: interior t = 2..7 → t (una causal daría t − 2); t = 0 → med{0,1,2} = 1; t = 1 → med{0,1,2,3} = 1,5;
      t = 8 → med{6,7,8,9} = 7,5; t = 9 → med{7,8,9} = 8.
    - con x(5) faltante: t = 4 → med{2,3,4,6} = 3,5; t = 5 → med{3,4,6,7} = 5; t = 6 → med{4,6,7,8} = 6,5.
    - con solo 2 válidos en la ventana → sin valor."""
    import re
    res = criterios["respuesta"]
    texto = res["serie_del_pico"]
    assert res["suavizado_min"] == 5
    assert "mediana móvil CENTRADA (no causal) de 5 min" in texto
    assert "t−2, t−1, t, t+1 y t+2" in texto and "menos de 3 válidos" in texto
    assert "subida = pico suavizado − línea base" in texto
    m = re.search(r"de (\d+) min", texto)
    assert int(m.group(1)) == res["suavizado_min"]
    assert "centrada de 5 min" in res["suavizado"]
    assert "t−2..t+2" in criterios["cambios"][-1]["cambio"]

    x = np.arange(10, dtype=float)
    y = rt._mediana_movil(x, res["suavizado_min"])
    assert y.tolist() == [1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 7.5, 8.0]
    x[5] = np.nan
    y = rt._mediana_movil(x, res["suavizado_min"])
    assert y[4] == 3.5 and y[5] == 5.0 and y[6] == 6.5
    z = np.array([np.nan, np.nan, 1.0, np.nan, 2.0, np.nan, np.nan, np.nan])
    y = rt._mediana_movil(z, res["suavizado_min"])
    # t = 2: válidos {1, 2} (t = 2, 4) → sin valor; t = 3: {1, 2} → sin valor
    assert np.isnan(y[2]) and np.isnan(y[3])


# ------------------------------------------------------------------------------------------- control de calidad

def _man(carpeta: Path) -> dict:
    return {p.name: {"SHA256": rt.sha256_archivo(p)} for p in sorted(carpeta.glob("*.csv"))}


def test_qc_nivel_sin_imputar(criterios, tmp_path):
    filas = ["codigo,fecha_hora,nivel,calidad",
             "1,2024-02-01 00:00:00,10.0,1",
             "1,2024-02-01 00:01:00,11.0,151",      # dudosa → faltante
             "1,2024-02-01 00:02:00,-999,1",        # faltante
             "1,2024-02-01 00:03:00,12.0,2",
             "1,2024-02-01 00:03:00,12.0,2",        # duplicado igual → se conserva uno
             "1,2024-02-01 00:04:00,13.0,1",
             "1,2024-02-01 00:04:00,14.0,1",        # duplicado en conflicto → faltante
             "1,2024-03-01 00:00:00,9.0,1",         # fuera del mes
             "1,2024-02-01 00:05:00,-3.0,1"]        # negativo → faltante
    (tmp_path / "Estacion_nivel_1_2024_02.csv").write_text("\n".join(filas) + "\n", encoding="utf-8")
    s = rt.leer_nivel(tmp_path, 1, criterios, _man(tmp_path))
    v = s.valores[:7]
    assert v[0] == 100.0 and v[3] == 120.0  # cm → mm
    assert np.isnan(v[[1, 2, 4, 5, 6]]).all()  # nunca 0
    b = s.bitacora[0]
    assert b["minutos_esperados"] == 29 * 1440 and b["fuera_del_mes"] == 1
    assert b["filas_duplicadas"] == 4 and b["minutos_duplicados_en_conflicto"] == 1
    assert b["valor_menos999"] == 1 and b["negativo"] == 1 and b["validos"] == 2
    assert b["calidad"]["151"] == 1


def test_qc_lluvia_sensores_por_calidad(criterios, tmp_path):
    filas = ["codigo,fecha_hora,p1,p2,calidad",
             "5,2024-02-01 00:00:00,1.0,3.0,1",     # promedio 2
             "5,2024-02-01 00:01:00,9.0,0.5,1511",  # p1 dudoso → p2
             "5,2024-02-01 00:02:00,0.5,9.0,1512",  # p2 dudoso → p1
             "5,2024-02-01 00:03:00,1.0,1.0,151",   # ambos dudosos → faltante
             "5,2024-02-01 00:04:00,1.0,1.0,777",   # calidad no listada → faltante
             "5,2024-02-01 00:05:00,-999,0.2,1"]    # p1 faltante → p2
    (tmp_path / "Estacion_pluviometrica_5_2024_02.csv").write_text("\n".join(filas) + "\n", encoding="utf-8")
    s = rt.leer_lluvia(tmp_path, 5, criterios, _man(tmp_path))
    v = s.valores[:7].astype(float)
    assert v[0] == pytest.approx(2.0) and v[1] == pytest.approx(0.5) and v[2] == pytest.approx(0.5)
    assert np.isnan(v[3]) and np.isnan(v[4]) and np.isnan(v[6])
    assert v[5] == pytest.approx(0.2)
    b = s.bitacora[0]
    assert b["calidad_no_listada"] == 1 and b["sensores"]["p1"]["menos999"] == 1


def test_manifiesto_verifica_sha(tmp_path):
    (tmp_path / "a.csv").write_text("x\n", encoding="utf-8")
    (tmp_path / rt.MANIFIESTO).write_text('"Archivo","SHA256"\n"a.csv","' + "0" * 64 + '"\n', encoding="utf-8")
    with pytest.raises(rt.RetardoTcError, match="SHA-256"):
        rt.leer_manifiesto(tmp_path)


# ---------------------------------------------------------------------------------------- Thiessen y métrica

def test_thiessen():
    from shapely.geometry import box
    q = box(0, 0, 2000, 1000)
    w = rt.pesos_thiessen(q, {1: (500, 500), 2: (1500, 500)})
    assert w[1] == pytest.approx(0.5) and w[2] == pytest.approx(0.5)
    w = rt.pesos_thiessen(q, {1: (250, 500), 2: (1250, 500)})
    assert w[1] == pytest.approx(0.375) and sum(w.values()) == pytest.approx(1)
    assert rt.pesos_thiessen(q, {7: (10, 10)}) == {7: 1.0}


def test_areal_recalcula_con_validos():
    from shapely.geometry import box
    a = rt.Areal(box(0, 0, 2000, 1000), {1: (500, 500), 2: (1500, 500)})
    M = np.array([[2.0, np.nan, np.nan], [4.0, 4.0, np.nan]])
    s = a.serie(M, [1, 2])
    assert s[0] == pytest.approx(3.0) and s[1] == pytest.approx(4.0) and np.isnan(s[2])


def test_pesos_nucleo_desde_la_definicion():
    """Criterios v1.1, metrica.regla_nucleo: «el minuto i lleva la lluvia del tramo (A(i−1), A(i)] de la acumulada A;
    su peso en el núcleo es la parte de ese tramo dentro de [0,10·P; 0,90·P]». Cálculo a mano:"""
    # p = 0,1,2,4,2,1,0 → A = 0,1,3,7,9,10,10; P = 10; rango [1; 9].
    # Tramos: m0 (0,0] → 0 · m1 (0,1] → 0 · m2 (1,3] → 2 · m3 (3,7] → 4 · m4 (7,9] → 2 · m5 (9,10] → 0 · m6 → 0.
    # Núcleo = minutos 2..4 con pesos 2, 4, 2 (8 = 0,80·P). Centroide = (2·2 + 4·3 + 2·4)/8 = 24/8 = 3,0.
    p = np.array([0, 1, 2, 4, 2, 1, 0], dtype=float)
    w = rt.pesos_nucleo(p, 0.1, 0.9)
    assert w.tolist() == [0, 0, 2, 4, 2, 0, 0]
    assert rt.centroide(w, np.arange(7, dtype=float)) == 3.0
    # Umbral a mitad de minuto: p = 2,2,2,2,2 → A = 2,4,6,8,10; rango [1; 9].
    # m0 (0,2] → 2 − 1 = 1 (la MITAD de su lluvia) · m1..m3 → 2 · m4 (8,10] → 9 − 8 = 1 (la mitad).
    # Centroide = (0·1 + 1·2 + 2·2 + 3·2 + 4·1)/8 = 16/8 = 2,0.
    w = rt.pesos_nucleo(np.full(5, 2.0), 0.1, 0.9)
    assert w.tolist() == [1, 2, 2, 2, 1]
    assert rt.centroide(w, np.arange(5, dtype=float)) == 2.0
    # Asimétrico: p = 3,1,6 → A = 3,4,10; rango [1; 9]. m0 (0,3] → 3 − 1 = 2 (2/3 de su lluvia) · m1 (3,4] → 1 ·
    # m2 (4,10] → 9 − 4 = 5 (5/6). Centroide = (0·2 + 1·1 + 2·5)/8 = 11/8 = 1,375.
    w = rt.pesos_nucleo(np.array([3.0, 1.0, 6.0]), 0.1, 0.9)
    assert w.tolist() == [2, 1, 5]
    assert rt.centroide(w, np.arange(3, dtype=float)) == 1.375


def test_centroide_y_exceso():
    p = np.array([0, 1, 2, 4, 2, 1, 0], dtype=float)
    t = np.arange(7, dtype=float)
    assert rt.centroide(p, t) == pytest.approx(3.0)
    ex = rt.exceso_sobre_ia(p, 3.0)
    assert ex.sum() == pytest.approx(7.0) and ex[:3].sum() == 0
    assert rt.exceso_sobre_ia(p, 10.0) is None


def test_ic_mediana_y_estadistica():
    assert rt.ic_mediana_k(4, 900) is None
    assert rt.ic_mediana_k(5, 900) == 1     # cobertura 0,9375
    assert rt.ic_mediana_k(8, 900) == 2     # 0,9297; k = 3 da 0,7109
    # Criterios, estadistica.intervalo: «k máximo tal que P(k ≤ B ≤ n−k) ≥ 0,90», B ~ Bin(20; 0,5).
    # Cobertura = 1 − 2·P(B ≤ k−1). P(B ≤ 5) = 0,0207 → k = 6: 0,9586 ≥ 0,90. P(B ≤ 6) = 0,0577 → k = 7: 0,8846 < 0,90.
    assert rt.ic_mediana_k(20, 900) == 6
    st = rt.estadistica([50, 10, 30, 20, 40, 60, 70, 80], 900)
    assert st == {"n": 8, "mediana_centesimas_min": 450, "ic90_inf_centesimas_min": 200,
                  "ic90_sup_centesimas_min": 700, "ic_k": 2, "minimo_decimas_min": 10, "maximo_decimas_min": 80}
    assert rt.estadistica([], 900)["mediana_centesimas_min"] is None


# ------------------------------------------------------------------------------- detección (series sintéticas)

T0 = int(np.datetime64("2024-01-01T00:00", "m").astype("int64"))
N = 3 * 1440


def _sintetico(previa=0.0, segundo_pico=False, lluvia_post_min=None):
    """Tormenta de 20 min (1 mm/min) desde s = 12:00 (minutos s..s+19); nivel base 200 mm con un pico triangular de
    300 mm de alto y 30 min de semibase centrado en s+40."""
    from shapely.geometry import box
    r = np.zeros(N, dtype=np.float32)
    s = 720
    r[s:s + 20] = 1.0
    if previa:
        r[s - 120] = previa
    if lluvia_post_min is not None:
        r[s + lluvia_post_min] = 1.0
    niv = np.full(N, 200.0)
    tp = s + 40
    for k in range(-30, 31):
        niv[tp + k] = max(niv[tp + k], 200.0 + 300.0 * (1 - abs(k) / 30))
    if segundo_pico:
        for k in range(-20, 21):
            niv[tp + 80 + k] = max(niv[tp + 80 + k], 200.0 + 250.0 * (1 - abs(k) / 20))
    nivel = rt.Serie(1, T0, niv, {"2024-01"})
    lluvia = rt.Serie(9, T0, r, {"2024-01"})
    return nivel, {9: lluvia}, rt.Areal(box(0, 0, 1000, 1000), {9: (500, 500)})


def test_evento_sintetico_tl_exacto(criterios):
    """Cálculo a mano desde los criterios v1.1:
    - Núcleo (regla_nucleo): P = 20, rango [2; 18] mm. El minuto s+i lleva (i, i+1]: s+0 y s+1 → 0; s+2..s+17 → 1
      cada uno; s+18, s+19 → 0. Centroide = media de 2..17 = 9,5 → s + 9,5.
    - Pico (tiempo_pico: «primer minuto en que la serie suavizada alcanza su máximo»; suavizado: mediana centrada de
      5 min). Nivel crudo en s+40+k = 200 + 300·(1 − |k|/30). Mediana en s+38: {260,270,280,290,300} → 280;
      s+39: {270,280,290,300,290} → 290; s+40: {280,290,300,290,280} → 290; s+41 → 290; s+42 → 280. Máximo 290,
      primer minuto s+39.
    - tL = 39 − 9,5 = 29,5 min = 295 décimas exactas (el caso no depende del redondeo a décimas, que los criterios
      no fijan).
    - Subida (respuesta.serie_del_pico, v1.1: «subida = pico suavizado − línea base», línea base = mediana del
      nivel crudo en los 30 min previos = 200): 490 − 200 = 290 mm."""
    nivel, ll, ar = _sintetico()
    ev, rech = rt.detectar_eventos(nivel, ll, ar, criterios, tc_sep=100, cn_diseno=70.0)
    assert len(ev) == 1 and rech == []
    e = ev[0]
    assert e["tl_decimas_min"] == 295 and e["pico_nivel"] == "2024-01-01T12:39"
    assert e["centroide_nucleo_decimas_min_desde_inicio"] == 95
    assert e["nucleo"] == ["2024-01-01T12:02", "2024-01-01T12:17"]
    assert e["lluvia_areal_centesimas_mm"] == 2000 and e["subida_mm"] == 290
    assert e["inicio_tormenta"] == "2024-01-01T12:00" and e["pluviometros"] == [{"codigo": 9, "peso_millonesimas": 1000000}]


@pytest.mark.parametrize("kw,motivo", [
    # 1 mm a s−120: 100 min secos antes de la tormenta (≥ 60: otra tormenta) y dentro de la ventana previa
    # max(360, 2·150) = 360 min → 1,00 > 0,30 mm.
    ({"previa": 1.0}, "lluvia_previa"),
    # Segundo pico en s+120, de 250 mm (suavizado 240) ≥ 0,2·290: dos máximos en la ventana s..s+19+150.
    ({"segundo_pico": True}, "no_es_un_solo_pico"),
    # 1 mm a s+100: 80 min secos después del fin (s+19) ≥ 60 → otra tormenta; cae en la ventana de respuesta
    # (hasta s+19+150) → 1,00 > 0,30 mm.
    ({"lluvia_post_min": 100}, "otra_lluvia_en_la_respuesta")])
def test_evento_sintetico_rechazos(criterios, kw, motivo):
    nivel, ll, ar = _sintetico(**kw)
    ev, rech = rt.detectar_eventos(nivel, ll, ar, criterios, tc_sep=150, cn_diseno=70.0)
    assert ev == [] and [r["motivo"] for r in rech if r["motivo"] == motivo]


def test_evento_sintetico_lluvia_a_40_min_es_la_misma_tormenta(criterios):
    """1 mm a s+60: solo 40 min secos (s+20..s+59) < 60 (tiempo_seco_entre_tormentas_min) → es la MISMA tormenta,
    no «otra lluvia». Tormenta s..s+60, P = 21 mm, rango del núcleo [2,1; 18,9]: s+2 → 3 − 2,1 = 0,9;
    s+3..s+17 → 1 cada uno (15); s+18 → 18,9 − 18 = 0,9; el resto 0. Suma 16,8 = 0,8·21.
    Centroide = (2·0,9 + (3+…+17) + 18·0,9)/16,8 = (1,8 + 150 + 16,2)/16,8 = 10,0. Pico s+39 → tL = 29,0 min."""
    nivel, ll, ar = _sintetico(lluvia_post_min=60)
    ev, rech = rt.detectar_eventos(nivel, ll, ar, criterios, tc_sep=150, cn_diseno=70.0)
    assert rech == [] and len(ev) == 1
    assert ev[0]["fin_tormenta"] == "2024-01-01T13:00" and ev[0]["lluvia_areal_centesimas_mm"] == 2100
    assert ev[0]["tl_decimas_min"] == 290


def test_evento_sintetico_falta_nivel_no_se_imputa(criterios):
    nivel, ll, ar = _sintetico()
    tp = 720 + 39  # pico detectado (ver test_evento_sintetico_tl_exacto)
    nivel.valores[tp - 3] = np.nan
    ev, rech = rt.detectar_eventos(nivel, ll, ar, criterios, tc_sep=100, cn_diseno=70.0)
    assert ev == [] and rech[0]["motivo"] == "nivel_incompleto_alrededor_del_pico"


def test_tc_separacion():
    assert rt.tc_separacion({"metodos": [{"tc_milesimas_min": 92017}, {"tc_milesimas_min": 14054}]}) == 93


# ---------------------------------------------------------------------------------------------- compatibilidad

def _est(cod, cd, n, med, lo, hi, npl=3, tcs=(("A", 50000), ("B", 100000))):
    return {"codigo": cod, "cuenca_diseno": cd, "n_pluviometros_cuenca": npl,
            "estadistica": {"n": n, "mediana_centesimas_min": med, "ic90_inf_centesimas_min": lo,
                            "ic90_sup_centesimas_min": hi},
            "candidatos": [{"metodo": m, "tc_milesimas_min": t} for m, t in tcs]}


def test_compatibilidad_bordes_y_admisibilidad(criterios):
    # tL(A) = 0,6·50 = 30 min = 3000 centésimas: borde inferior incluido
    r = rt.evaluar_compatibilidad([_est(1, "X", 10, 3500, 3000, 4000)], criterios)
    c = {x["metodo"]: x for x in r["por_estacion"][0]["candidatos"]}
    assert c["A"]["compatible"] is True and c["B"]["compatible"] is False
    # k = 3500/3000 = 1,16667 → 1167 milésimas; IC 3000/3000 = 1,000 y 4000/3000 = 1,333.
    assert c["A"]["k_mediana_milesimas"] == 1167 and c["A"]["k_ic90_milesimas"] == [1000, 1333]
    rc = r["regla_comun"]
    assert rc["estado"] == "insuficiente" and rc["n_cuencas_admisibles"] == 1 and rc["no_admisibles"] == []
    r = rt.evaluar_compatibilidad([_est(1, "X", 7, 3500, 3000, 4000), _est(2, "Y", 20, 3500, 3000, 4000, npl=1)],
                                  criterios)
    assert [e["admisible"] for e in r["por_estacion"]] == [False, False]
    assert r["por_estacion"][1]["motivos_no_admisible"] == ["1 pluviómetro en la cuenca (< 2)"]
    rc = r["regla_comun"]
    assert rc["estado"] == "insuficiente" and rc["n_cuencas_admisibles"] == 0
    assert rc["no_admisibles"] == [{"cuenca_diseno": "X", "motivos": ["1: n = 7 < 8"]},
                                   {"cuenca_diseno": "Y", "motivos": ["2: 1 pluviómetro en la cuenca (< 2)"]}]


def test_estado_sin_regla_comun_incompatible(criterios):
    """tL(A) = 30,00 min, tL(B) = 60,00. X: IC [30; 40], Y: IC [60; 70]. A compatible solo en X, B solo en Y.
    k(A): X [1,000; 1,333], Y [2,000; 2,333] → vacía. k(B): X [0,500; 0,667], Y [1,000; 1,167] → vacía.
    Criterios v1.1: «al menos 2 cuencas admisibles y ningún candidato compatible en todas» → sin_regla_comun_incompatible."""
    r = rt.evaluar_compatibilidad([_est(1, "X", 10, 3500, 3000, 4000), _est(2, "Y", 10, 6500, 6000, 7000)], criterios)
    rc = r["regla_comun"]
    assert rc["estado"] == "sin_regla_comun_incompatible" and rc["compatibles_en_todas"] == []
    assert rc["n_cuencas_admisibles"] == 2
    k = {c["metodo"]: c for c in rc["coeficiente_comun"]}
    assert k["A"]["interseccion_vacia"] is True and k["B"]["interseccion_vacia"] is True


def test_estado_regla_comun_encontrada_por_coeficiente(criterios):
    """X: IC [30; 40], Y: IC [33; 45]. tL(A) = 30: compatible en X (borde incluido), no en Y (30 < 33) → ninguno
    compatible en todas. k(A): X [1,000; 1,333], Y [1,100; 1,500] → [1,100; 1,333] → [1100, 1333] milésimas.
    k(B) (tL 60): X [0,500; 0,667], Y [0,550; 0,750] → [0,550; 0,6667] → [550, 666] (extremos redondeados hacia
    dentro). Hay coeficiente común → regla_comun_encontrada."""
    r = rt.evaluar_compatibilidad([_est(1, "X", 10, 3500, 3000, 4000), _est(2, "Y", 10, 3700, 3300, 4500)], criterios)
    rc = r["regla_comun"]
    k = {c["metodo"]: c for c in rc["coeficiente_comun"]}
    assert rc["estado"] == "regla_comun_encontrada" and rc["compatibles_en_todas"] == []
    assert k["A"]["k_comun_milesimas"] == [1100, 1333] and k["B"]["k_comun_milesimas"] == [550, 666]


def test_estado_regla_comun_encontrada_por_metodo(criterios):
    """X: IC [30; 40], Y: IC [28; 36]. tL(A) = 30 dentro de los dos → A compatible en todas."""
    r = rt.evaluar_compatibilidad([_est(1, "X", 10, 3500, 3000, 4000), _est(2, "Y", 10, 3200, 2800, 3600)], criterios)
    assert r["regla_comun"]["estado"] == "regla_comun_encontrada"
    assert r["regla_comun"]["compatibles_en_todas"] == ["A"]


# ------------------------------------------------------------------------------------- dato gobernado del repo

def test_eventos_del_repo(criterios):
    d = rt.cargar_eventos(criterios=criterios)
    assert d["criterios"]["sha256_contenido"] == criterios["sha256_contenido"]
    cods = [e["codigo"] for e in d["estaciones"]]
    assert cods == [333, 238, 754, 182]
    for e in d["estaciones"]:
        assert e["estadistica"]["n"] == len(e["eventos"]) == e["candidatos"]["aceptados"]
        assert e["tc_separacion_min"] == rt.tc_separacion(e["tc_motor"])
        # metrica.tl_no_positivo rechaza tL ≤ 0 SIN redondear; un tL en (0; 0,05) min se guarda como 0 décimas
        # (redondeo a la décima más cercana). Caso real: 182, tormenta 2020-10-23T22:15, pico 23:47 (92 min) y
        # centroide a 91,963 min → tL = +0,037 min → 0 décimas, aceptado. Lo guardado solo puede ser ≥ 0.
        assert all(ev["tl_decimas_min"] >= 0 for ev in e["eventos"])
    v1 = d["estaciones"][0]
    assert [p["codigo"] for p in v1["pluviometros"]] == [189]
    d2 = copy.deepcopy(d)
    d2["estaciones"][0]["eventos"].pop()
    with pytest.raises(rt.RetardoTcError):
        rt.validar_eventos(cc.con_hash(d2), criterios)


@pytest.mark.skipif(not (Path(os.environ.get("HIDROFLOW_DATA_ROOT", "")) / "SIATA_EVENTOS" / "nivel" / "333").is_dir(),
                    reason="sin descargas SIATA_EVENTOS en HIDROFLOW_DATA_ROOT")
def test_build_reproduce_estacion_333(tmp_path):
    """El builder, desde las descargas (SHA-256 verificado), reproduce el bloque de la estación 333 del repo."""
    out = tmp_path / "ev.json"
    r = subprocess.run([sys.executable, str(TOOLBOX / "datos_gobernados" / "build_eventos_retardo_tc.py"),
                        "--estaciones", "333", "--salida", str(out), "--salidas-dir", str(tmp_path)],
                       cwd=TOOLBOX, capture_output=True, text=True, encoding="utf-8", check=False)
    assert r.returncode == 0, r.stderr
    nuevo = json.loads(out.read_text(encoding="utf-8"))["estaciones"][0]
    repo = rt.cargar_eventos()["estaciones"][0]
    assert nuevo == repo
