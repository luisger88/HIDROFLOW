"""Pruebas de hf_geo.frecuencia (R4-FQ-1): solo datos sintéticos.

Los valores esperados salen de cálculo independiente (aritmética escrita en cada prueba o fórmulas cerradas de los
momentos L, de la Gumbel, de la GEV y de Mann-Kendall), nunca de la salida del código.
"""
from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
from datetime import date, datetime, timedelta
from itertools import combinations
from pathlib import Path

import pytest

from hf_geo import catalogo_cn as cc
from hf_geo import frecuencia as fq

TOOLBOX = Path(__file__).resolve().parents[2]
EULER = 0.5772156649015329
DEF, PRE, REV = "1200 - Definitivo", "900 - Preliminar", "1100 - En revisión"


@pytest.fixture(scope="module")
def cr():
    return fq.cargar_criterios()


# ------------------------------------------------------------------------------------------- utilidades sintéticas

def dias(y0: int, y1: int):
    d = date(y0, 1, 1)
    while d <= date(y1, 12, 31):
        yield d
        d += timedelta(days=1)


def registro(maximos: dict[int, float], base: float = 1.0, quitar=frozenset(), otra_aprob=None) -> list[dict]:
    """Serie diaria: un año completo por clave de `maximos`, valor `base` todos los días y el máximo el 15 de junio,
    todo Definitivo. `quitar`: fechas sin dato. `otra_aprob`: {fecha: (valor, aprobación)}."""
    otra_aprob = otra_aprob or {}
    out = []
    for y in sorted(maximos):
        for d in dias(y, y):
            if d in quitar:
                out.append({"fecha": d.isoformat(), "valor": None, "aprobacion": DEF})
            elif d in otra_aprob:
                v, a = otra_aprob[d]
                out.append({"fecha": d.isoformat(), "valor": v, "aprobacion": a})
            else:
                v = maximos[y] if (d.month, d.day) == (6, 15) else base
                out.append({"fecha": d.isoformat(), "valor": v, "aprobacion": DEF})
    return out


def continua(y: int, horas=range(24), pico: float = 80.0, quitar=frozenset()) -> list[dict]:
    """Serie continua del año y con un registro a cada hora dada (por defecto las 24: cumple las dos reglas de día
    continuo); pico el 15 de junio a las 12:00."""
    out = []
    for d in dias(y, y):
        if d in quitar:
            continue
        for h in horas:
            v = pico if ((d.month, d.day) == (6, 15) and h == 12) else 2.0
            out.append({"fecha_hora": f"{d.isoformat()}T{h:02d}:00-05:00", "valor": v, "aprobacion": DEF})
    return out


def fechas(y: int, mes: int, k: int) -> set[date]:
    """Las primeras k fechas del mes."""
    return {date(y, mes, i) for i in range(1, k + 1)}


# Serie estacionaria de 30 años: cuantiles de Gumbel (ξ = 100, α = 30) en posiciones de Gringorten, permutados con
# j = (19·i) mod 30. S de Mann-Kendall de esta permutación, contado a mano por pares en la prueba: 3.
N30 = 30
BASE30 = [100.0 - 30.0 * math.log(-math.log((i - 0.44) / (N30 + 0.12))) for i in range(1, N30 + 1)]
SERIE30 = [BASE30[(19 * i) % N30] for i in range(N30)]


def _por_anio(valores, y0=1991):
    return {y0 + i: v for i, v in enumerate(valores)}


def qmxd(valores, y0=1991):
    return {"Q_MX_D": registro(_por_anio(valores, y0))}


# ---------------------------------------------------------------------------------- cuencas sintéticas del motor

def _cuadrado(ruta: Path, x: float, y: float, lado: float) -> Path:
    h = lado / 2
    anillo = [[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h], [x - h, y - h]]
    gj = {"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "EPSG:32618"}},
          "features": [{"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [anillo]}}]}
    ruta.write_text(json.dumps(gj), encoding="utf-8")
    return ruta


@pytest.fixture(scope="module")
def cuencas(tmp_path_factory):
    """Dentro: cuadrado de 2 km centrado en una estación admisible de la red IDF (el dominio es el casco convexo de
    las estaciones + 5 km, así que queda 100 % dentro). Fuera: el mismo cuadrado 200 km al este (0 % dentro)."""
    red = json.loads(fq.RUTA_RED_IDF.read_text(encoding="utf-8"))
    e = next(e for e in red["estaciones"] if e.get("admisible") is True)
    x, y = e["coordenadas"]["epsg_32618"]["x"], e["coordenadas"]["epsg_32618"]["y"]
    d = tmp_path_factory.mktemp("cuencas")
    return {"dentro": _cuadrado(d / "dentro.geojson", x, y, 2000), "fuera": _cuadrado(d / "fuera.geojson", x + 200_000,
                                                                                         y, 2000)}


def motor(cuencas, q_t, donde="dentro"):
    return {"cuenca": {"origen": "delimitada_por_el_motor", "coordenada": [-75.6, 6.25],
                       "geojson": str(cuencas[donde])}, "q_t": q_t}


def l_momentos_por_pares(x):
    """Definición de los momentos L muestrales como estadísticos U (independiente de los PWM b_r)."""
    n = len(x)
    xs = sorted(x)
    l1 = sum(xs) / n
    l2 = sum(xs[j] - xs[i] for i, j in combinations(range(n), 2)) / (2 * math.comb(n, 2))
    l3 = sum(xs[k] - 2 * xs[j] + xs[i] for i, j, k in combinations(range(n), 3)) / (3 * math.comb(n, 3))
    return l1, l2, l3


# ------------------------------------------------------------------------------------------------------ criterios

def test_criterios_del_repo_y_build_reproducible(cr, tmp_path):
    assert cr["sha256_contenido"] == cc.sha256_contenido(cr)
    assert cr["anio_valido"]["cobertura_anual_milesimas"] == 850
    assert cr["anio_valido"]["meses_humedos"] == [4, 5, 10, 11]
    assert cr["anio_valido"]["cobertura_mensual_milesimas"] == 800
    assert cr["longitud"]["n_minimo_anios_validos"] == 15
    assert cr["estacionariedad"]["alfa_milesimas"] == 50
    assert cr["incertidumbre"]["replicas"] == 2000
    assert cr["incertidumbre"]["confianza_milesimas"] == 900
    assert cr["cuantiles"]["periodos_retorno_centesimas"] == [233, 500, 1000, 2500, 5000, 10000]
    assert tuple(cr["contraste"]["estados"]) == fq.ESTADOS
    salida = tmp_path / "c.json"
    r = subprocess.run([sys.executable, str(TOOLBOX / "datos_gobernados" / "build_frecuencia_criterios.py"),
                        "--salida", str(salida)], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    assert salida.read_bytes() == fq.RUTA_CRITERIOS.read_bytes()


def test_citas_fuente_primaria_y_pendientes(cr):
    """Las fórmulas de momentos L, GEV y Gumbel citan Hosking (1990) y HW1997; ningún localizador se supone: todos
    los no leídos van null con estado cita_pendiente_verificacion. La documentación de lmom no es cita."""
    bloques = [cr["momentos_l"], cr["ajuste"]["gev"], cr["ajuste"]["gumbel"]]
    for b in bloques:
        fuentes = {c["fuente"] for c in b["citas"]}
        assert {"HOSKING1990", "HW1997"} <= fuentes
        assert all("lmom" not in c["fuente"].lower() for c in b["citas"])
    todas = []

    def recoger(d):
        if isinstance(d, dict):
            if "citas" in d:
                todas.extend(d["citas"])
            for v in d.values():
                recoger(v)
    recoger(cr)
    assert todas
    for c in todas:
        assert c["fuente"] in cr["fuentes"]
        assert (c["localizador"] is None) == (c["estado"] == "cita_pendiente_verificacion")
    assert "105-124" in cr["fuentes"]["HOSKING1990"]["referencia"]
    assert "52(1)" in cr["fuentes"]["HOSKING1990"]["referencia"]


def test_hash_alterado_es_error(cr, tmp_path):
    d = copy.deepcopy(cr)
    d["longitud"]["n_minimo_anios_validos"] = 10  # editado sin regenerar el hash
    p = tmp_path / "c.json"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(fq.FrecuenciaError, match="sha256_contenido"):
        fq.cargar_criterios(p)
    # con el hash regenerado pero un resultado declarado: también error
    d = cc.con_hash({**copy.deepcopy(cr), "estado": "compatible"})
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(fq.FrecuenciaError, match="declarado"):
        fq.cargar_criterios(p)


# ----------------------------------------------------------------------------------------------------- momentos L

def test_momentos_l_serie_corta():
    """x ordenada = 2, 3, 7, 10, 18 (n = 5), a mano:
    b0 = 40/5 = 8
    b1 = (1/5)[0·2 + (1/4)·3 + (2/4)·7 + (3/4)·10 + (4/4)·18] = 29,75/5 = 5,95
    b2 = (1/5)[0 + 0 + (2/12)·7 + (6/12)·10 + (12/12)·18] = (145/6)/5 = 29/6
    l1 = 8; l2 = 2·5,95 − 8 = 3,9; l3 = 6·29/6 − 6·5,95 + 8 = 1,3; t3 = 1,3/3,9 = 1/3."""
    lm = fq.momentos_l([10, 2, 18, 7, 3])
    assert lm["b0"] == pytest.approx(8.0, abs=1e-12)
    assert lm["b1"] == pytest.approx(5.95, abs=1e-12)
    assert lm["b2"] == pytest.approx(29 / 6, abs=1e-12)
    assert (lm["l1"], lm["l2"], lm["l3"]) == pytest.approx((8.0, 3.9, 1.3), abs=1e-12)
    assert lm["t3"] == pytest.approx(1 / 3, abs=1e-12)
    # Comprobación cruzada por la definición en pares: Σ_{i<j}(x_j − x_i) = Σ(2j−n−1)x_(j) = −8−6+0+20+72 = 78
    # → l2 = 78/(2·10) = 3,9
    assert l_momentos_por_pares([2, 3, 7, 10, 18]) == pytest.approx((8.0, 3.9, 1.3), abs=1e-12)


def test_momentos_l_serie_simetrica():
    """1..5: b0 = 3, b1 = (1/5)(0 + 0,5 + 1,5 + 3 + 5) = 2, b2 = (1/5)(0 + 0 + 0,5 + 2 + 5) = 1,5;
    l1 = 3, l2 = 1, l3 = 0."""
    lm = fq.momentos_l([5, 4, 3, 2, 1])
    assert (lm["l1"], lm["l2"], lm["l3"]) == pytest.approx((3.0, 1.0, 0.0), abs=1e-12)


def test_momentos_l_serie_30_contra_pares():
    lm = fq.momentos_l(SERIE30)
    assert (lm["l1"], lm["l2"], lm["l3"]) == pytest.approx(l_momentos_por_pares(SERIE30), rel=1e-12)


# ------------------------------------------------------------------------------------------------- Gumbel y GEV

def test_gumbel_forma_cerrada(cr):
    """l1 = 8, l2 = 3,9: α = 3,9/ln 2 = 5,626510659…, ξ = 8 − γα = 4,752289908…;
    Q100 = ξ − α·ln(−ln 0,99) = ξ + 4,600149227·α = 30,63507857…"""
    g = fq.ajustar_gumbel(fq.momentos_l([2, 3, 7, 10, 18]))
    assert g["alfa"] == pytest.approx(5.626510659466957, rel=1e-12)
    assert g["xi"] == pytest.approx(4.752289908620218, rel=1e-12)
    esperados = {2.33: 8.007723225470308, 5: 13.19171823268336, 10: 17.41400566345986,
                 25: 22.74887702531295, 50: 26.706589360082376, 100: 30.635078568217324}
    for t, q in esperados.items():
        assert fq.cuantil(g, 1 - 1 / t) == pytest.approx(q, rel=1e-12)


def test_gev_se_reduce_a_gumbel_con_k_cero(cr):
    """τ3 de la Gumbel = 2·ln3/ln2 − 3 = 0,169925…: el ajuste GEV con ese t3 da k = 0 y los mismos ξ, α;
    con k = 0 la función cuantil de la GEV es la de la Gumbel."""
    t3g = 2 * math.log(3) / math.log(2) - 3
    assert fq.tau3_gev(0.0) == pytest.approx(t3g, abs=1e-15)
    assert fq.tau3_gev(1e-7) == pytest.approx(t3g, abs=1e-6)  # continuidad en k → 0
    gev = fq.ajustar_gev({"l1": 8.0, "l2": 3.9, "t3": t3g}, cr)
    assert gev["k"] == pytest.approx(0.0, abs=1e-9)
    assert gev["alfa"] == pytest.approx(3.9 / math.log(2), rel=1e-8)
    assert gev["xi"] == pytest.approx(8.0 - EULER * 3.9 / math.log(2), rel=1e-8)
    par = {"distribucion": "gev", "xi": 4.0, "alfa": 2.0}
    for f in (0.5, 0.9, 0.99):
        gum = 4.0 - 2.0 * math.log(-math.log(f))
        assert fq.cuantil({**par, "k": 0.0}, f) == pytest.approx(gum, rel=1e-14)
        assert fq.cuantil({**par, "k": 1e-9}, f) == pytest.approx(gum, rel=1e-7)


def test_gev_k_uno_forma_cerrada(cr):
    """k = 1: τ3 = 2(1 − 1/3)/(1 − 1/2) − 3 = −1/3; α = λ2·1/[(1 − 1/2)·Γ(2)] = 2λ2;
    ξ = λ1 − α(1 − Γ(2))/1 = λ1. Con l1 = 10, l2 = 2: α = 4, ξ = 10; x(F) = 10 + 4(1 − (−ln F)) = 14 + 4 ln F."""
    gev = fq.ajustar_gev({"l1": 10.0, "l2": 2.0, "t3": -1 / 3}, cr)
    assert gev["k"] == pytest.approx(1.0, abs=1e-9)
    assert gev["alfa"] == pytest.approx(4.0, rel=1e-8)
    assert gev["xi"] == pytest.approx(10.0, rel=1e-8)
    assert fq.cuantil(gev, 0.9) == pytest.approx(14 + 4 * math.log(0.9), rel=1e-8)


def test_gev_t3_fuera_de_rango_es_error(cr):
    with pytest.raises(fq.FrecuenciaError, match="rango"):
        fq.ajustar_gev({"l1": 1.0, "l2": 1.0, "t3": 0.999}, cr)


# -------------------------------------------------------------------------------------------------- Mann-Kendall

def test_mann_kendall_tendencia_conocida(cr):
    """1..10 creciente: S = C(10,2) = 45; Var = 10·9·25/18 = 125; Z = 44/√125 = 3,93548;
    p = erfc(Z/√2) = 8,303e-5 < 0,05 → significativa."""
    mk = fq.mann_kendall(list(range(1, 11)), cr)
    assert mk["s"] == 45
    assert mk["varianza"] == pytest.approx(125.0)
    assert mk["z"] == pytest.approx(3.9354796403996297, rel=1e-12)
    assert mk["p"] == pytest.approx(8.303070332645e-05, rel=1e-6)
    assert mk["significativa"] is True
    mk = fq.mann_kendall(list(range(10, 0, -1)), cr)
    assert (mk["s"], mk["significativa"]) == (-45, True)
    assert mk["z"] == pytest.approx(-3.9354796403996297, rel=1e-12)


def test_mann_kendall_sin_tendencia_y_empates(cr):
    """[1,3,2,5,4]: 8 pares crecientes y 2 decrecientes → S = 6; Var = 5·4·15/18 = 50/3; Z = 5/√(50/3) = 1,224745;
    p = 0,220671 → no significativa. [1,1,2]: S = 0 + 1 + 1 = 2; Var = (3·2·11 − 2·1·9)/18 = 48/18."""
    mk = fq.mann_kendall([1, 3, 2, 5, 4], cr)
    assert mk["s"] == 6
    assert mk["varianza"] == pytest.approx(50 / 3)
    assert mk["z"] == pytest.approx(1.224744871391589, rel=1e-12)
    assert mk["p"] == pytest.approx(0.22067136191984688, rel=1e-9)
    assert mk["significativa"] is False
    mk = fq.mann_kendall([1, 1, 2], cr)
    assert (mk["s"], mk["varianza"]) == (2, pytest.approx(48 / 18))


def test_mann_kendall_serie30_estacionaria(cr):
    s = sum((SERIE30[j] > SERIE30[i]) - (SERIE30[j] < SERIE30[i]) for i, j in combinations(range(N30), 2))
    assert s == 3
    mk = fq.mann_kendall(SERIE30, cr)
    # Var = 30·29·65/18 = 3141,67; Z = 2/√3141,67 = 0,0357 → no significativa
    assert mk["s"] == 3 and mk["z"] == pytest.approx(2 / math.sqrt(30 * 29 * 65 / 18))
    assert mk["significativa"] is False


# ------------------------------------------------------------------------------------------------- año válido

def _anio(cr, y, quitar=frozenset(), otra_aprob=None):
    ay, rep = fq.anios({"Q_MX_D": registro({y: 50.0}, quitar=quitar, otra_aprob=otra_aprob)}, cr)
    assert len(ay) == 1
    return ay[0], rep


def test_anio_valido_borde_anual_365(cr):
    """2021 (365 días): 85 % = 310,25 → 311 días válido, 310 no. Se quitan días de meses no húmedos."""
    pool = sorted(d for d in dias(2021, 2021) if d.month in (1, 2, 3, 7, 8, 9))
    a, _ = _anio(cr, 2021, quitar=set(pool[:54]))  # 365 − 54 = 311
    assert a["completitud"]["Q_MX_D"]["dias_con_dato"] == 311 and a["estado"] == "valido" and a["maximo"] == 50.0
    a, _ = _anio(cr, 2021, quitar=set(pool[:55]))  # 310
    assert a["completitud"]["Q_MX_D"]["dias_con_dato"] == 310 and a["estado"] == "no_valido" and a["maximo"] is None


def test_anio_valido_borde_anual_bisiesto(cr):
    """2020 (366 días): 85 % = 311,1 → 312 válido, 311 no."""
    pool = sorted(d for d in dias(2020, 2020) if d.month in (1, 2, 3, 7, 8, 9))
    assert _anio(cr, 2020, quitar=set(pool[:54]))[0]["estado"] == "valido"      # 312
    assert _anio(cr, 2020, quitar=set(pool[:55]))[0]["estado"] == "no_valido"   # 311


@pytest.mark.parametrize("mes,dias_mes", [(4, 30), (5, 31), (10, 31), (11, 30)])
def test_anio_valido_borde_mensual(cr, mes, dias_mes):
    """80 %: abril y noviembre (30 días) → 24 válido, 23 no; mayo y octubre (31) → 24,8 → 25 válido, 24 no."""
    minimo = math.ceil(0.8 * dias_mes)
    assert _anio(cr, 2021, quitar=fechas(2021, mes, dias_mes - minimo))[0]["estado"] == "valido"
    a, _ = _anio(cr, 2021, quitar=fechas(2021, mes, dias_mes - minimo + 1))
    assert a["estado"] == "no_valido" and a["completitud"]["Q_MX_D"]["motivos"] == [f"mes {mes}: {minimo - 1}/{dias_mes}"]


def test_fecha_repetida_es_error(cr):
    r = registro({2021: 5.0})
    r.append(dict(r[0]))
    with pytest.raises(fq.FrecuenciaError, match="repetida"):
        fq.anios({"Q_MX_D": r}, cr)


# ------------------------------------------------------------------ precisión 1: aprobación por punto (regla b)

def test_aprobacion_solo_definitivo_y_no_definitivo_aparte(cr):
    """7 días de abril en Preliminar (uno con 999) y 1 en revisión (con 500): abril queda 23/30 Definitivo → año no
    válido; el 999 y el 500 nunca son el máximo; se reportan aparte por aprobación."""
    otra = {d: (2.0, PRE) for d in fechas(2021, 4, 7)}
    otra[date(2021, 4, 1)] = (999.0, PRE)
    otra[date(2021, 8, 1)] = (500.0, REV)
    a, rep = _anio(cr, 2021, otra_aprob=otra)
    assert a["estado"] == "no_valido" and a["completitud"]["Q_MX_D"]["motivos"] == ["mes 4: 23/30"]
    assert rep == {"Q_MX_D": {2021: {PRE: {"datos": 7, "maximo": 999.0}, REV: {"datos": 1, "maximo": 500.0}}}}
    # un solo día en revisión con valor alto: el año sigue válido y el máximo es el Definitivo (50)
    a, _ = _anio(cr, 2021, otra_aprob={date(2021, 1, 2): (999.0, REV)})
    assert a["estado"] == "valido" and a["maximo"] == 50.0 and a["completitud"]["Q_MX_D"]["dias_con_dato"] == 364


def test_aprobacion_lista_cerrada(cr):
    assert fq.es_definitivo(" 1200 - Definitivo ", cr) is True
    assert fq.es_definitivo(PRE, cr) is False and fq.es_definitivo(REV, cr) is False
    for otra in ("1200", "Definitivo", "Aprobado", None):
        with pytest.raises(fq.FrecuenciaError, match="aprobación"):
            fq.es_definitivo(otra, cr)


def test_aprobacion_no_se_infiere_por_etiqueta(cr):
    """HIS_Q_MEDIA_D se descarta por la lista de etiquetas; una etiqueta HIS_ de pico no listada es error (no se
    supone Definitivo por el prefijo) y una serie con aprobación ausente también."""
    clases = fq.clasificar_etiquetas(["Q_MX_D", "HIS_Q_MEDIA_D"], cr)
    assert clases["descartadas"] == ["HIS_Q_MEDIA_D"]
    with pytest.raises(fq.FrecuenciaError, match="lista cerrada"):
        fq.clasificar_etiquetas(["HIS_Q_MX_D"], cr)
    r = registro({2021: 5.0})
    del r[10]["aprobacion"]
    with pytest.raises(fq.FrecuenciaError, match="aprobación"):
        fq.anios({"Q_MX_D": r}, cr)


# ------------------------------------------------------------------------ precisión 2: máximo anual (regla k)

def test_maximo_anual_desde_q_mx_d(cr):
    ay, _ = fq.anios({"Q_MX_D": registro({2021: 73.5})}, cr)
    assert (ay[0]["estado"], ay[0]["fuente"], ay[0]["maximo"], ay[0]["fecha_maximo"]) == \
        ("valido", "Q_MX_D", 73.5, "2021-06-15")


def test_maximo_anual_desde_caudal_h(cr):
    """Dos registros por día (00:00 = 2 y 12:00 = 2, salvo el 15-06 12:00 = 80): máximo 80 el 2021-06-15."""
    ay, _ = fq.anios({"CAUDAL_H": continua(2021)}, cr)
    assert (ay[0]["estado"], ay[0]["fuente"], ay[0]["maximo"]) == ("valido", "CAUDAL_H", 80.0)


def test_q_mx_d_tiene_prioridad_y_caudal_h_suple(cr):
    """2021: Q_MX_D completo (máx. 60) y CAUDAL_H (máx. 80) → Q_MX_D. 2022: Q_MX_D incompleto (sin abril) → CAUDAL_H."""
    q = registro({2021: 60.0, 2022: 60.0}, quitar=fechas(2022, 4, 30))
    ay, _ = fq.anios({"Q_MX_D": q, "CAUDAL_H": continua(2021) + continua(2022)}, cr)
    assert [(a["anio"], a["fuente"], a["maximo"]) for a in ay] == [(2021, "Q_MX_D", 60.0), (2022, "CAUDAL_H", 80.0)]


def test_q_mx_a_verificado_con_nvlg_con(cr):
    """Q_MX_A 2021 = 95 Definitivo; NVLG_CON 2021 completo → válido con fuente Q_MX_A."""
    serie = {"Q_MX_A": [{"anio": 2021, "valor": 95.0, "aprobacion": DEF}], "NVLG_CON": continua(2021, pico=3.0)}
    ay, _ = fq.anios(serie, cr)
    assert (ay[0]["estado"], ay[0]["fuente"], ay[0]["maximo"], ay[0]["verificado_con"]) == \
        ("valido", "Q_MX_A", 95.0, "NVLG_CON")


def test_q_mx_a_sin_verificacion_completitud(cr):
    """Q_MX_A sin serie con que verificar, o con NVLG_CON incompleto (abril vacío) → sin_verificacion_completitud."""
    qa = [{"anio": 2021, "valor": 95.0, "aprobacion": DEF}]
    ay, _ = fq.anios({"Q_MX_A": qa}, cr)
    assert (ay[0]["estado"], ay[0]["maximo"]) == ("sin_verificacion_completitud", None)
    ay, _ = fq.anios({"Q_MX_A": qa, "NVLG_CON": continua(2021, quitar=fechas(2021, 4, 30))}, cr)
    assert ay[0]["estado"] == "sin_verificacion_completitud"


def test_q_mx_a_no_entra_a_la_serie_sin_verificar(cr):
    """20 años de Q_MX_A sin verificación → 0 años válidos → insuficiente."""
    qa = [{"anio": 2000 + i, "valor": v, "aprobacion": DEF} for i, v in enumerate(SERIE30[:20])]
    r = fq.analizar({"Q_MX_A": qa}, None, cr)
    assert r["n_anios_validos"] == 0 and r["estado_serie"] == "insuficiente"
    assert {a["estado"] for a in r["anios"]} == {"sin_verificacion_completitud"}


def test_q_mx_a_preliminar_no_entra(cr):
    serie = {"Q_MX_A": [{"anio": 2021, "valor": 95.0, "aprobacion": PRE}], "NVLG_CON": continua(2021)}
    ay, rep = fq.anios(serie, cr)
    assert ay[0]["estado"] == "no_valido"
    assert rep["Q_MX_A"] == {2021: {PRE: {"datos": 1, "maximo": 95.0}}}


# --------------------------------------------------------------------- precisión 3: lista cerrada de etiquetas

def test_etiquetas_lista_cerrada(cr):
    et = cr["etiquetas"]
    assert set(et["pico_serie"]) | set(et["pico_anual"]) == {"Q_MX_D", "Q_MX_A", "CAUDAL_H"}
    assert set(et["verificacion_completitud"]) == {"Q_MX_D", "NVLG_CON"}
    clases = fq.clasificar_etiquetas(["CAUDAL_H", "Q_MX_D", "Q_MX_A", "NVLG_CON", "Q_MEDIA_D", "HIS_Q_MEDIA_D",
                                      "Q_MN_D", "Q_MEDIA_M", "Q_MX_M"], cr)
    assert clases["pico_serie"] == ["Q_MX_D", "CAUDAL_H"]
    assert clases["pico_anual"] == ["Q_MX_A"]
    assert clases["verificacion"] == ["NVLG_CON", "Q_MX_D"]
    assert clases["descartadas"] == ["HIS_Q_MEDIA_D", "Q_MEDIA_D", "Q_MEDIA_M", "Q_MN_D", "Q_MX_M"]
    for desconocida in ("Q_MEDIA_A", "NIVEL_H", "PT_9_TT_D"):
        with pytest.raises(fq.FrecuenciaError, match="lista cerrada"):
            fq.clasificar_etiquetas([desconocida], cr)


def test_estado_no_admisible_solo_media_diaria(cr, cuencas):
    serie = {"Q_MEDIA_D": registro(_por_anio(SERIE30)), "HIS_Q_MEDIA_D": [], "Q_MN_D": []}
    r = fq.analizar(serie, motor(cuencas, {10: 150.0}), cr)
    assert r["estado_serie"] == "no_admisible_solo_media_diaria"
    assert {c["estado"] for c in r["contraste"]} == {"no_admisible_solo_media_diaria"}


def test_etiquetas_no_admisibles_se_ignoran_junto_a_las_de_pico(cr):
    """Q_MEDIA_D con caudales enormes junto a Q_MX_D: el máximo sale solo de Q_MX_D."""
    serie = {"Q_MX_D": registro({2021: 40.0}), "Q_MEDIA_D": registro({2021: 1e6})}
    ay, _ = fq.anios(serie, cr)
    assert (ay[0]["fuente"], ay[0]["maximo"]) == ("Q_MX_D", 40.0)


# ------------------------------------------------------------------------------------------ un caso por estado

def test_estado_insuficiente(cr, cuencas):
    """14 años válidos < 15."""
    r = fq.analizar(qmxd(SERIE30[:14]), motor(cuencas, {10: 1.0}), cr)
    assert r["n_anios_validos"] == 14
    assert r["estado_serie"] == "insuficiente" and {c["estado"] for c in r["contraste"]} == {"insuficiente"}


def test_15_anios_es_suficiente(cr):
    r = fq.analizar(qmxd(SERIE30[:15]), None, cr)
    assert r["n_anios_validos"] == 15 and r["estado_serie"] != "insuficiente"


def test_estado_no_estacionaria(cr, cuencas):
    """20 años con máximos crecientes: S = C(20,2) = 190 → Z = 189/√(20·19·45/18) = 9,70 → significativa."""
    r = fq.analizar(qmxd([100.0 + 5 * i for i in range(20)]), motor(cuencas, {10: 150.0}), cr)
    assert r["mann_kendall"]["s"] == 190
    assert r["estado_serie"] == "no_estacionaria" and {c["estado"] for c in r["contraste"]} == {"no_estacionaria"}


@pytest.fixture(scope="module")
def q10_cerrado():
    """Cuantil T = 10 de Gumbel en forma cerrada desde los momentos L por pares de SERIE30."""
    l1, l2, _ = l_momentos_por_pares(SERIE30)
    a = l2 / math.log(2)
    return l1 - EULER * a - a * math.log(-math.log(0.9))


@pytest.fixture(scope="module")
def apta(cr, cuencas, q10_cerrado):
    """Serie de 30 años estacionaria; Q_T del motor: 0 (bajo cualquier IC de caudales positivos), 1e6 (encima) y,
    para T = 10, la estimación central en forma cerrada."""
    return fq.analizar(qmxd(SERIE30), motor(cuencas, {2.33: 0.0, 10: q10_cerrado, 100: 1e6}), cr)


def test_estados_del_contraste(apta, q10_cerrado):
    r = apta
    assert r["estado_serie"] == fq.APTA and r["n_anios_validos"] == 30
    assert r["dominio_motor"]["fuera"] is False and r["dominio_motor"]["fraccion_fuera"] == pytest.approx(0, abs=1e-9)
    assert r["distribucion_elegida"] == "gumbel"  # muestra de Gumbel: el IC90 de k incluye 0
    assert r["k_ic90"][0] <= 0 <= r["k_ic90"][1]
    est = {c["t"]: c["estado"] for c in r["contraste"]}
    assert est == {2.33: "motor_subestima", 10: "compatible", 100: "motor_sobreestima"}
    c10 = next(c for c in r["cuantiles"] if c["t"] == 10)
    assert c10["q"] == pytest.approx(q10_cerrado, rel=1e-12)


def test_extrapolado_y_periodos(apta):
    """n = 30 → T > 60 extrapolado: solo T = 100."""
    assert [c["t"] for c in apta["cuantiles"]] == [2.33, 5, 10, 25, 50, 100]
    assert [c["extrapolado"] for c in apta["cuantiles"]] == [False] * 5 + [True]
    for c in apta["cuantiles"]:
        assert c["ic90"][0] <= c["q"] <= c["ic90"][1]


# --------------------------------------------------------------- precisión 4: fuera del dominio del motor (regla l)

def test_estado_fuera_de_dominio_motor(cr, cuencas, q10_cerrado):
    """La misma serie apta y el mismo Q_T que da 'compatible' dentro: con la cuenca a 200 km del dominio de la red IDF
    (fracción fuera = 1 > 0,10) no hay contraste para ningún T."""
    r = fq.analizar(qmxd(SERIE30), motor(cuencas, {10: q10_cerrado}, "fuera"), cr)
    assert r["estado_serie"] == fq.APTA and r["n_anios_validos"] == 30  # la serie es suficiente
    assert r["dominio_motor"]["fuera"] is True and r["dominio_motor"]["fraccion_fuera"] == pytest.approx(1.0)
    assert [c["t"] for c in r["contraste"]] == [2.33, 5, 10, 25, 50, 100]
    assert {c["estado"] for c in r["contraste"]} == {"fuera_de_dominio_motor"}
    assert all("ic90" not in c for c in r["contraste"])


def test_fuera_de_dominio_cede_ante_estados_de_la_serie(cr, cuencas):
    """Precedencia: insuficiente antes que fuera_de_dominio_motor."""
    r = fq.analizar(qmxd(SERIE30[:14]), motor(cuencas, {10: 1.0}, "fuera"), cr)
    assert r["dominio_motor"]["fuera"] is True
    assert {c["estado"] for c in r["contraste"]} == {"insuficiente"}


def test_bootstrap_reproducible_y_percentiles(cr):
    """Misma semilla → mismo IC. El IC90 es el par de percentiles 5 y 95 de las réplicas."""
    par = {"distribucion": "gumbel", "xi": 100.0, "alfa": 30.0}
    assert fq.bootstrap_cuantiles(par, 30, cr) == fq.bootstrap_cuantiles(par, 30, cr)
    assert fq._ic(list(range(101)), cr) == pytest.approx([5.0, 95.0])


def test_motor_con_cuenca_ajena_es_error(cr, cuencas):
    base = motor(cuencas, {10: 1.0})
    malos = [{**base, "cuenca": {**base["cuenca"], "origen": "poligono_externo"}},
             {**base, "cuenca": {k: v for k, v in base["cuenca"].items() if k != "coordenada"}},
             {**base, "cuenca": {k: v for k, v in base["cuenca"].items() if k != "geojson"}},
             {**base, "q_t": {7: 1.0}}]
    for m in malos:
        with pytest.raises(fq.FrecuenciaError):
            fq.analizar(qmxd(SERIE30), m, cr)


# ----------------------------------------------------------------- día con dato en series continuas (regla c)

def _marcas(dia: str, horas_min: list[str]) -> list[datetime]:
    return [datetime.fromisoformat(f"{dia}T{h}-05:00") for h in horas_min]


def test_criterios_dia_continuo(cr):
    dc = cr["anio_valido"]["dia_con_dato"]
    assert (dc["CAUDAL_H"]["horas_minimas"], dc["CAUDAL_H"]["horas_dia"]) == (20, 24)
    assert dc["NVLG_CON"]["hueco_maximo_min"] == 180
    assert "sin fuente bibliográfica" in dc["origen"]


def test_caudal_h_19_y_20_horas(cr):
    """20 de 24 horas = 83,3 % ≥ 80 % → cuenta; 19 de 24 = 79,2 % → no cuenta. Varios datos en la misma hora
    cuentan como una sola hora: 19 horas con 3 datos cada una (57 datos) no cuentan."""
    dia = "2021-03-10"
    h20 = _marcas(dia, [f"{h:02d}:00" for h in range(20)])
    h19 = _marcas(dia, [f"{h:02d}:00" for h in range(19)])
    assert fq.dia_continuo_cuenta(h20, "CAUDAL_H", cr) is True
    assert fq.dia_continuo_cuenta(h19, "CAUDAL_H", cr) is False
    tres_por_hora = _marcas(dia, [f"{h:02d}:{m:02d}" for h in range(19) for m in (0, 20, 40)])
    assert len(tres_por_hora) == 57 and fq.dia_continuo_cuenta(tres_por_hora, "CAUDAL_H", cr) is False
    # horas no consecutivas también cuentan: 20 horas con huecos (sin 01, 05, 11, 17)
    salteadas = _marcas(dia, [f"{h:02d}:30" for h in range(24) if h not in (1, 5, 11, 17)])
    assert fq.dia_continuo_cuenta(salteadas, "CAUDAL_H", cr) is True


def test_nvlg_con_hueco_3h00_y_3h01(cr):
    """Datos a las 00:00, 03:00, …, 21:00: huecos de 180 min, incluido 21:00→24:00 → cuenta.
    Con el segundo dato a las 03:01 en vez de 03:00: hueco 00:00→03:01 = 181 min > 180 → no cuenta.
    Con 03:00:01: 10 801 s > 10 800 s → no cuenta (se mide al segundo)."""
    dia = "2021-03-10"
    cada3 = [f"{h:02d}:00" for h in range(0, 24, 3)]
    assert fq.dia_continuo_cuenta(_marcas(dia, cada3), "NVLG_CON", cr) is True
    assert fq.dia_continuo_cuenta(_marcas(dia, ["00:00", "03:01"] + cada3[2:]), "NVLG_CON", cr) is False
    assert fq.dia_continuo_cuenta(_marcas(dia, ["00:00", "03:00:01"] + cada3[2:]), "NVLG_CON", cr) is False
    # hueco interior de 3 h 01 min: 09:00 → 12:01 (y 12:01 → 15:00 = 179 min)
    interior = ["00:00", "03:00", "06:00", "09:00", "12:01", "15:00", "18:00", "21:00"]
    assert fq.dia_continuo_cuenta(_marcas(dia, interior), "NVLG_CON", cr) is False


def test_nvlg_con_huecos_al_inicio_y_al_final(cr):
    """Inicio: primer dato a las 03:00 → tramo 00:00→03:00 = 180 min → cuenta; a las 03:01 → 181 → no.
    Final: último dato a las 21:00 → 21:00→24:00 = 180 → cuenta; a las 20:59 → 181 → no (18:00→20:59 = 179).
    Sin dato Definitivo en el día → intervalo de 24 h → no cuenta."""
    dia = "2021-03-10"
    medio = ["06:00", "09:00", "12:00", "15:00", "18:00"]
    assert fq.dia_continuo_cuenta(_marcas(dia, ["03:00"] + medio + ["21:00"]), "NVLG_CON", cr) is True
    assert fq.dia_continuo_cuenta(_marcas(dia, ["03:01"] + medio + ["21:00"]), "NVLG_CON", cr) is False
    assert fq.dia_continuo_cuenta(_marcas(dia, ["03:00"] + medio + ["20:59"]), "NVLG_CON", cr) is False
    assert fq.dia_continuo_cuenta([], "NVLG_CON", cr) is False
    # el orden de llegada de los datos no importa
    assert fq.dia_continuo_cuenta(_marcas(dia, ["21:00"] + medio[::-1] + ["03:00"]), "NVLG_CON", cr) is True


def test_nvlg_con_dato_preliminar_no_tapa_huecos(cr):
    """Un dato Preliminar a las 01:30 no parte el hueco 00:00→03:01 (solo cuentan las marcas Definitivo)."""
    dia = "2021-03-10"
    regs = [{"fecha_hora": f"{dia}T{h}-05:00", "valor": 0.4, "aprobacion": DEF}
            for h in ["03:01", "06:00", "09:00", "12:00", "15:00", "18:00", "21:00"]]
    regs.append({"fecha_hora": f"{dia}T01:30-05:00", "valor": 0.4, "aprobacion": PRE})
    dias_, rep = fq.dias_definitivos(regs, "continua", cr, "NVLG_CON")
    assert dias_ == {} and rep == {2021: {PRE: {"datos": 1, "maximo": 0.4}}}


def test_caudal_h_dia_que_no_cuenta_no_aporta_el_maximo(cr):
    """2021 horario completo salvo el 15-06, que solo tiene 19 horas (00..18, con el pico de 80 a las 12:00): ese día
    no cuenta (364/365 días, año válido) y su 80 no es el máximo anual: el máximo es 2,0."""
    q = [r for r in continua(2021) if not (r["fecha_hora"].startswith("2021-06-15")
                                           and int(r["fecha_hora"][11:13]) >= 19)]
    ay, _ = fq.anios({"CAUDAL_H": q}, cr)
    assert ay[0]["completitud"]["CAUDAL_H"]["dias_con_dato"] == 364
    assert (ay[0]["estado"], ay[0]["maximo"]) == ("valido", 2.0)
    # con 20 horas el día cuenta y el pico sí entra
    q = [r for r in continua(2021) if not (r["fecha_hora"].startswith("2021-06-15")
                                           and int(r["fecha_hora"][11:13]) >= 20)]
    ay, _ = fq.anios({"CAUDAL_H": q}, cr)
    assert (ay[0]["completitud"]["CAUDAL_H"]["dias_con_dato"], ay[0]["maximo"]) == (365, 80.0)


def test_q_mx_a_verificado_por_nvlg_con_cada_3h(cr):
    """NVLG_CON cada 3 h (huecos de 180 min) todo el año verifica Q_MX_A; cada 4 h (huecos de 240 min) no."""
    qa = [{"anio": 2021, "valor": 95.0, "aprobacion": DEF}]
    ay, _ = fq.anios({"Q_MX_A": qa, "NVLG_CON": continua(2021, horas=range(0, 24, 3), pico=3.0)}, cr)
    assert (ay[0]["estado"], ay[0]["maximo"]) == ("valido", 95.0)
    ay, _ = fq.anios({"Q_MX_A": qa, "NVLG_CON": continua(2021, horas=range(0, 24, 4), pico=3.0)}, cr)
    assert ay[0]["estado"] == "sin_verificacion_completitud"


# ------------------------------------------------------------- hora legal de Colombia (dia_con_dato.hora_legal)

def test_hora_legal_04_30z_es_el_dia_anterior(cr):
    """2021-03-10T04:30Z − 5 h = 2021-03-09T23:30 en UTC−05:00: el dato es del 9 de marzo, hora 23. Igual con
    '+00:00'; '-05:00' se deja como viene."""
    assert cr["anio_valido"]["dia_con_dato"]["hora_legal"]["desfase_min"] == -300
    for marca in ("2021-03-10T04:30Z", "2021-03-10T04:30:00+00:00"):
        t = fq.a_hora_legal(marca, cr)
        assert (t.date(), t.hour, t.minute) == (date(2021, 3, 9), 23, 30)
        assert t.utcoffset() == timedelta(hours=-5)
    t = fq.a_hora_legal("2021-03-10T04:30-05:00", cr)
    assert (t.date(), t.hour) == (date(2021, 3, 10), 4)
    # en la serie: un registro de 2021-01-01T03:00Z cae en 2020-12-31 (año anterior) y el pico se asigna a ese día
    regs = [{"fecha_hora": "2021-01-01T03:00Z", "valor": 7.0, "aprobacion": DEF},
            {"fecha_hora": "2021-01-01T06:00Z", "valor": 1.0, "aprobacion": DEF}]  # 01:00-05:00 del 1 de enero
    dias_, _ = fq.dias_definitivos(regs, "continua", {**cr, "anio_valido": {
        **cr["anio_valido"], "dia_con_dato": {**cr["anio_valido"]["dia_con_dato"],
                                              "CAUDAL_H": {"horas_minimas": 1, "horas_dia": 24}}}}, "CAUDAL_H")
    assert dias_ == {date(2020, 12, 31): 7.0, date(2021, 1, 1): 1.0}


def test_marca_sin_desfase_es_error(cr):
    with pytest.raises(fq.FrecuenciaError, match="sin desfase"):
        fq.a_hora_legal("2021-03-10T04:30", cr)
    regs = [{"fecha_hora": "2021-03-10T04:30", "valor": 1.0, "aprobacion": DEF}]
    with pytest.raises(fq.FrecuenciaError, match="sin desfase"):
        fq.dias_definitivos(regs, "continua", cr, "NVLG_CON")
