"""frecuencia.py — análisis de frecuencia de caudales máximos anuales y contraste con el Q_T del motor (R4-FQ-1).

Todo lo que es criterio (etiquetas, aprobaciones, umbrales, periodos de retorno, réplicas, semilla, estados) se lee
de datos_gobernados/HF_FRECUENCIA_CRITERIOS.json, cuyo sha256_contenido se verifica al cargar: si el archivo fue
alterado, error. El estado lo calcula este módulo; nunca se declara.

Entrada de una estación: series = {etiqueta: [registros]} con las etiquetas de Aquarius/DHIME (lista cerrada de los
criterios, regla a). Cada registro lleva su aprobación (regla b):
  diaria   (Q_MX_D, Q_MEDIA_D…): {"fecha": "AAAA-MM-DD", "valor": float | None, "aprobacion": "1200 - Definitivo"}
  continua (CAUDAL_H, NVLG_CON): {"fecha_hora": "AAAA-MM-DDTHH:MM[:SS]", "valor": …, "aprobacion": …}
  anual    (Q_MX_A):             {"anio": AAAA, "valor": …, "aprobacion": …}

Uso como CLI (desde 07_TOOLBOX): python -m hf_geo.frecuencia   → valida los criterios. Salida 0 bien · 2 error.
"""
from __future__ import annotations

import calendar
import math
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import numpy as np

from hf_geo import catalogo_cn as cc

ID_CRITERIOS = "HF_FRECUENCIA_CRITERIOS"
RUTA_CRITERIOS = cc.DIR_DATOS / f"{ID_CRITERIOS}.json"
RUTA_RED_IDF = cc.DIR_DATOS / "HF_IDF_RED_EPM_2024.json"
EULER = 0.5772156649015329
ESTADOS = ("compatible", "motor_sobreestima", "motor_subestima", "insuficiente", "no_estacionaria",
           "no_admisible_solo_media_diaria", "fuera_de_dominio_motor")
ORIGEN_CUENCA_MOTOR = "delimitada_por_el_motor"
APTA = "apta_para_contraste"  # estado de la serie cuando pasa las reglas a-e; no es un estado del contraste
_PROHIBIDAS = ("estado", "resultado", "resultados", "ganador", "q_t", "cuantiles_calculados")


class FrecuenciaError(ValueError):
    """Criterios, serie o entrada del contraste no válidos."""


# ---------------------------------------------------------------------------------------------------------------
# Criterios

def cargar_criterios(ruta: Path | str = RUTA_CRITERIOS) -> dict:
    doc = cc._leer_json(Path(ruta), ID_CRITERIOS, FrecuenciaError)
    validar_criterios(doc)
    return doc


def validar_criterios(doc: dict) -> None:
    req = {
        "etiquetas": ("pico_serie", "pico_anual", "verificacion_completitud", "no_admisibles"),
        "aprobacion": ("admisible", "no_admisibles"),
        "anio_valido": ("cobertura_anual_milesimas", "meses_humedos", "cobertura_mensual_milesimas"),
        "maximo_anual": ("orden",),
        "longitud": ("n_minimo_anios_validos", "factor_extrapolacion"),
        "estacionariedad": ("alfa_milesimas", "colas"),
        "ajuste": ("gev", "gumbel"),
        "incertidumbre": ("replicas", "semilla", "confianza_milesimas"),
        "cuantiles": ("periodos_retorno_centesimas",),
        "contraste": ("estados", "dominio_motor"),
    }
    for sec, claves in req.items():
        if not isinstance(doc.get(sec), dict):
            raise FrecuenciaError(f"criterios sin la sección {sec!r}")
        for k in claves:
            if k not in doc[sec]:
                raise FrecuenciaError(f"criterios: falta {sec}.{k}")
    for k in _PROHIBIDAS:
        if k in doc:
            raise FrecuenciaError(f"criterios con un resultado declarado ({k!r}): el estado lo calcula el motor")
    if tuple(doc["contraste"]["estados"]) != ESTADOS:
        raise FrecuenciaError("criterios: la lista cerrada de estados no coincide con la del módulo")
    if doc["estacionariedad"]["colas"] != 2:
        raise FrecuenciaError("criterios: Mann-Kendall debe ser a dos colas")


def _periodos(cr: dict) -> list[float]:
    return [t / 100 for t in cr["cuantiles"]["periodos_retorno_centesimas"]]


# ---------------------------------------------------------------------------------------------------------------
# Regla a: etiquetas · regla b: aprobación por punto

def clasificar_etiquetas(etiquetas, cr: dict) -> dict:
    """Clases de cada etiqueta según la lista cerrada; una etiqueta desconocida es error."""
    et = cr["etiquetas"]
    na = et["no_admisibles"]
    out = {"pico_serie": [], "pico_anual": [], "verificacion": [], "descartadas": []}
    for e in sorted(etiquetas):
        conocida = False
        if e in et["pico_serie"]:
            out["pico_serie"].append(e)
            conocida = True
        if e in et["pico_anual"]:
            out["pico_anual"].append(e)
            conocida = True
        if e in et["verificacion_completitud"]:
            out["verificacion"].append(e)
            conocida = True
        if (e in na["exactas"] or any(e.startswith(p) for p in na["prefijos"])
                or any(e.endswith(s) for s in na["sufijos"])):
            if conocida:
                raise FrecuenciaError(f"criterios: la etiqueta {e!r} es admisible y no admisible a la vez")
            out["descartadas"].append(e)
            conocida = True
        if not conocida:
            raise FrecuenciaError(f"etiqueta {e!r} fuera de la lista cerrada de los criterios")
    out["pico_serie"].sort(key=cr["maximo_anual"]["orden"].index)
    return out


def _tipo(etiqueta: str, cr: dict) -> str:
    et = cr["etiquetas"]
    for grupo in ("pico_serie", "pico_anual", "verificacion_completitud"):
        if etiqueta in et[grupo]:
            return et[grupo][etiqueta]["tipo"]
    raise FrecuenciaError(f"etiqueta {etiqueta!r} sin tipo en los criterios")


def es_definitivo(aprob, cr: dict) -> bool:
    """True si la aprobación es admisible; False si es una no admisible de la lista; error si es otra."""
    a = aprob.strip() if isinstance(aprob, str) else aprob
    if a in cr["aprobacion"]["admisible"]:
        return True
    if a in cr["aprobacion"]["no_admisibles"]:
        return False
    raise FrecuenciaError(f"aprobación {aprob!r} fuera de la lista cerrada de los criterios")


def _valor(v, donde: str):
    if v is None:
        return None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v < 0:
        raise FrecuenciaError(f"{donde}: valor no válido {v!r}")
    return float(v)


def _anotar(rep: dict, anio: int, aprob: str, v: float) -> None:
    r = rep.setdefault(anio, {}).setdefault(aprob.strip(), {"datos": 0, "maximo": None})
    r["datos"] += 1
    r["maximo"] = v if r["maximo"] is None else max(r["maximo"], v)


def a_hora_legal(marca: str, cr: dict, etiqueta: str = "") -> datetime:
    """Marca de tiempo con desfase explícito → hora legal de Colombia (UTC−05:00). Sin desfase: error."""
    hl = cr["anio_valido"]["dia_con_dato"]["hora_legal"]
    zona = timezone(timedelta(minutes=hl["desfase_min"]))
    t = datetime.fromisoformat(marca)
    if t.tzinfo is None or t.utcoffset() is None:
        raise FrecuenciaError(f"{etiqueta}: marca de tiempo sin desfase {marca!r} (se exige desfase explícito; "
                              f"el día se corta en {hl['zona']})")
    return t.astimezone(zona)


def dia_continuo_cuenta(marcas: list[datetime], etiqueta: str, cr: dict) -> bool:
    """Regla del día con dato en una serie continua, sobre las marcas de tiempo Definitivo de UN día."""
    reglas = cr["anio_valido"]["dia_con_dato"]
    if etiqueta not in reglas:
        raise FrecuenciaError(f"{etiqueta}: serie continua sin regla de día con dato en los criterios")
    r = reglas[etiqueta]
    desfase = timedelta(minutes=reglas["hora_legal"]["desfase_min"])
    if any(t.utcoffset() != desfase for t in marcas):
        raise FrecuenciaError(f"{etiqueta}: las marcas deben estar en hora legal (UTC−05:00); use a_hora_legal")
    if "horas_minimas" in r:
        return len({t.hour for t in marcas}) >= r["horas_minimas"]
    if "hueco_maximo_min" in r:
        if not marcas:
            return False
        d0 = datetime.combine(marcas[0].date(), time(0), tzinfo=marcas[0].tzinfo)
        puntos = [d0] + sorted(marcas) + [d0 + timedelta(days=1)]
        hueco = max((b - a).total_seconds() for a, b in zip(puntos, puntos[1:]))
        return hueco <= r["hueco_maximo_min"] * 60
    raise FrecuenciaError(f"{etiqueta}: regla de día con dato no reconocida")


def dias_definitivos(registros: list[dict], tipo: str, cr: dict, etiqueta: str = "") -> tuple[dict, dict]:
    """{fecha: máximo Definitivo del día} (solo días que cuentan) y el reporte aparte de lo no Definitivo
    {año: {aprobación: …}}."""
    dias: dict[date, float] = {}
    marcas: dict[date, list[datetime]] = {}
    rep: dict = {}
    vistos = set()
    for r in registros:
        try:
            if tipo == "diaria":
                t = date.fromisoformat(r["fecha"])
                d = t
            elif tipo == "continua":
                t = a_hora_legal(r["fecha_hora"], cr, etiqueta)
                d = t.date()
            else:
                raise FrecuenciaError(f"{etiqueta}: tipo {tipo!r} sin registro por día")
        except FrecuenciaError:
            raise
        except (KeyError, TypeError, ValueError) as e:
            raise FrecuenciaError(f"{etiqueta}: registro con fecha inválida: {r!r}") from e
        if t in vistos:
            raise FrecuenciaError(f"{etiqueta}: fecha repetida: {t.isoformat()}")
        vistos.add(t)
        v = _valor(r.get("valor"), f"{etiqueta} {t.isoformat()}")
        if v is None:
            continue
        if es_definitivo(r.get("aprobacion"), cr):
            dias[d] = v if d not in dias else max(dias[d], v)
            if tipo == "continua":
                marcas.setdefault(d, []).append(t)
        else:
            _anotar(rep, d.year, r["aprobacion"], v)
    if tipo == "continua":
        dias = {d: v for d, v in dias.items() if dia_continuo_cuenta(marcas[d], etiqueta, cr)}
    return dias, rep


def completitud(dias: dict, y: int, cr: dict) -> dict:
    """Regla c sobre los días con dato Definitivo del año y."""
    av = cr["anio_valido"]

    def cumple(con, total, umbral):
        return 1000 * con >= umbral * total

    total = 366 if calendar.isleap(y) else 365
    del_anio = {d: v for d, v in dias.items() if d.year == y}
    por_mes = {m: 0 for m in range(1, 13)}
    for d in del_anio:
        por_mes[d.month] += 1
    motivos = []
    if not cumple(len(del_anio), total, av["cobertura_anual_milesimas"]):
        motivos.append(f"cobertura anual {len(del_anio)}/{total}")
    for m in av["meses_humedos"]:
        dm = calendar.monthrange(y, m)[1]
        if not cumple(por_mes[m], dm, av["cobertura_mensual_milesimas"]):
            motivos.append(f"mes {m}: {por_mes[m]}/{dm}")
    out = {"dias": total, "dias_con_dato": len(del_anio), "dias_por_mes": por_mes, "cumple": not motivos,
           "motivos": motivos, "maximo": None, "fecha_maximo": None}
    if del_anio:
        d = max(sorted(del_anio), key=lambda k: del_anio[k])  # primera fecha del máximo
        out["maximo"], out["fecha_maximo"] = del_anio[d], d.isoformat()
    return out


# ---------------------------------------------------------------------------------------------------------------
# Regla k: máximo anual por año

def anios(series: dict[str, list], cr: dict, clases: dict | None = None) -> tuple[list[dict], dict]:
    """Un dict por año calendario (del primero al último con algún registro): estado del año, fuente y máximo.
    Devuelve también el reporte aparte de los datos no Definitivo, por etiqueta."""
    clases = clases or clasificar_etiquetas(series, cr)
    por_dia, reporte = {}, {}
    for e in dict.fromkeys(clases["pico_serie"] + clases["verificacion"]):
        por_dia[e], rep = dias_definitivos(series[e], _tipo(e, cr), cr, e)
        if rep:
            reporte[e] = rep
    anual = {}
    for e in clases["pico_anual"]:
        for r in series[e]:
            y = r.get("anio")
            if not isinstance(y, int) or isinstance(y, bool):
                raise FrecuenciaError(f"{e}: año inválido en {r!r}")
            if y in anual:
                raise FrecuenciaError(f"{e}: año repetido: {y}")
            v = _valor(r.get("valor"), f"{e} {y}")
            if v is None:
                continue
            if es_definitivo(r.get("aprobacion"), cr):
                anual[y] = v
            else:
                _anotar(reporte.setdefault(e, {}), y, r["aprobacion"], v)
    ys = {d.year for dd in por_dia.values() for d in dd} | set(anual)
    for rep in reporte.values():
        ys |= set(rep)
    if not ys:
        return [], reporte
    salida = []
    for y in range(min(ys), max(ys) + 1):
        comp = {e: completitud(por_dia[e], y, cr) for e in por_dia}
        a = {"anio": y, "estado": "no_valido", "fuente": None, "maximo": None, "fecha_maximo": None,
             "completitud": {e: {k: c[k] for k in ("dias_con_dato", "dias", "cumple", "motivos")}
                             for e, c in comp.items()}}
        fuente = next((e for e in clases["pico_serie"] if comp[e]["cumple"]), None)
        if fuente:
            a.update(estado="valido", fuente=fuente, maximo=comp[fuente]["maximo"],
                     fecha_maximo=comp[fuente]["fecha_maximo"])
        elif y in anual:
            verif = next((e for e in clases["verificacion"] if comp[e]["cumple"]), None)
            if verif:
                a.update(estado="valido", fuente=clases["pico_anual"][0], maximo=anual[y], verificado_con=verif)
            else:
                a["estado"] = "sin_verificacion_completitud"
        if y in anual:
            a["q_mx_a_publicado"] = anual[y]
        salida.append(a)
    return salida, reporte


# ---------------------------------------------------------------------------------------------------------------
# Regla e: Mann-Kendall

def _phi(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def mann_kendall(x: list[float], cr: dict | None = None) -> dict:
    n = len(x)
    if n < 3:
        raise FrecuenciaError("Mann-Kendall necesita al menos 3 valores")
    s = 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            s += (x[j] > x[i]) - (x[j] < x[i])
    grupos: dict[float, int] = {}
    for v in x:
        grupos[v] = grupos.get(v, 0) + 1
    var = (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in grupos.values())) / 18.0
    if var <= 0:
        z = 0.0
    elif s > 0:
        z = (s - 1) / math.sqrt(var)
    elif s < 0:
        z = (s + 1) / math.sqrt(var)
    else:
        z = 0.0
    p = 2.0 * (1.0 - _phi(abs(z)))
    out = {"n": n, "s": s, "varianza": var, "z": z, "p": p}
    if cr is not None:
        out["significativa"] = 1000 * p < cr["estacionariedad"]["alfa_milesimas"]
    return out


# ---------------------------------------------------------------------------------------------------------------
# Momentos L y ajustes

def momentos_l(x) -> dict:
    """b0, b1, b2 insesgados sobre la muestra ordenada; l1, l2, l3 y t3."""
    xs = np.sort(np.asarray(x, dtype=float))
    n = xs.size
    if n < 3:
        raise FrecuenciaError("momentos L: se necesitan al menos 3 valores")
    j = np.arange(1, n + 1, dtype=float)
    b0 = xs.mean()
    b1 = np.sum((j - 1) / (n - 1) * xs) / n
    b2 = np.sum((j - 1) * (j - 2) / ((n - 1) * (n - 2)) * xs) / n
    l1, l2, l3 = b0, 2 * b1 - b0, 6 * b2 - 6 * b1 + b0
    if not l2 > 0:
        raise FrecuenciaError("momentos L: l2 ≤ 0 (serie constante)")
    return {"n": n, "b0": float(b0), "b1": float(b1), "b2": float(b2), "l1": float(l1), "l2": float(l2),
            "l3": float(l3), "t3": float(l3 / l2)}


def tau3_gev(k: float) -> float:
    if k == 0.0:
        return 2.0 * math.log(3.0) / math.log(2.0) - 3.0
    return 2.0 * math.expm1(-k * math.log(3.0)) / math.expm1(-k * math.log(2.0)) - 3.0


def _k_desde_t3(t3: float, k_min: float, k_max: float, estricto: bool) -> tuple[float, bool]:
    """Raíz de τ3(k) = t3 por bisección; τ3 decrece con k. Devuelve (k, en_limite)."""
    f_lo, f_hi = tau3_gev(k_min) - t3, tau3_gev(k_max) - t3
    if f_lo < 0 or f_hi > 0:
        if estricto:
            raise FrecuenciaError(f"GEV: t3 = {t3} fuera del rango de k [{k_min}; {k_max}]")
        return (k_min if f_lo < 0 else k_max), True
    lo, hi = k_min, k_max
    while hi - lo > 1e-12:
        mid = 0.5 * (lo + hi)
        if tau3_gev(mid) - t3 > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi), False


def ajustar_gumbel(lm: dict) -> dict:
    a = lm["l2"] / math.log(2.0)
    return {"distribucion": "gumbel", "xi": lm["l1"] - EULER * a, "alfa": a}


def ajustar_gev(lm: dict, cr: dict, estricto: bool = True) -> dict:
    kr = cr["ajuste"]["gev"]["k_rango_milesimas"]
    k, lim = _k_desde_t3(lm["t3"], kr[0] / 1000, kr[1] / 1000, estricto)
    if abs(k) < 1e-9:
        g = ajustar_gumbel(lm)
        return {"distribucion": "gev", "xi": g["xi"], "alfa": g["alfa"], "k": k, "k_en_limite": lim}
    gk = math.gamma(1.0 + k)
    a = lm["l2"] * k / (-math.expm1(-k * math.log(2.0)) * gk)
    xi = lm["l1"] - a * (1.0 - gk) / k
    return {"distribucion": "gev", "xi": xi, "alfa": a, "k": k, "k_en_limite": lim}


def cuantil(par: dict, f):
    """x(F) de la Gumbel o de la GEV (k = 0 → Gumbel). Acepta escalar o arreglo."""
    f = np.asarray(f, dtype=float)
    y = -np.log(-np.log(f))  # variable reducida de Gumbel
    if par["distribucion"] == "gumbel" or abs(par.get("k", 0.0)) < 1e-12:
        x = par["xi"] + par["alfa"] * y
    else:
        k = par["k"]
        x = par["xi"] - par["alfa"] * np.expm1(-k * y) / k
    return x if x.ndim else float(x)


def _ajustar(dist: str, lm: dict, cr: dict, estricto: bool) -> dict:
    return ajustar_gumbel(lm) if dist == "gumbel" else ajustar_gev(lm, cr, estricto)


# ---------------------------------------------------------------------------------------------------------------
# Regla g: bootstrap paramétrico

def _replicas(par: dict, n: int, rng: np.random.Generator, b: int) -> np.ndarray:
    return cuantil(par, rng.random((b, n)))


def _ic(valores, cr: dict) -> list[float]:
    c = cr["incertidumbre"]["confianza_milesimas"] / 1000
    q = np.quantile(np.asarray(valores, dtype=float), [(1 - c) / 2, (1 + c) / 2], method="linear")
    return [float(q[0]), float(q[1])]


def bootstrap_k(gev: dict, n: int, cr: dict) -> dict:
    inc = cr["incertidumbre"]
    rng = np.random.default_rng(inc["semilla"])
    ks, en_lim = [], 0
    for fila in _replicas(gev, n, rng, inc["replicas"]):
        g = ajustar_gev(momentos_l(fila), cr, estricto=False)
        ks.append(g["k"])
        en_lim += g["k_en_limite"]
    return {"ic90": _ic(ks, cr), "replicas": len(ks), "replicas_k_en_limite": en_lim}


def bootstrap_cuantiles(par: dict, n: int, cr: dict) -> dict:
    inc = cr["incertidumbre"]
    rng = np.random.default_rng(inc["semilla"] + 1)
    fs = [1 - 1 / t for t in _periodos(cr)]
    qs, en_lim = [], 0
    for fila in _replicas(par, n, rng, inc["replicas"]):
        p = _ajustar(par["distribucion"], momentos_l(fila), cr, estricto=False)
        en_lim += bool(p.get("k_en_limite"))
        qs.append(cuantil(p, fs))
    qs = np.asarray(qs)
    return {"ic90": [_ic(qs[:, i], cr) for i in range(len(fs))], "replicas_k_en_limite": en_lim}


# ---------------------------------------------------------------------------------------------------------------
# Reglas i y l: contraste y dominio del motor

def estado_contraste(q_motor: float, ic90: list[float]) -> str:
    lo, hi = ic90
    if q_motor > hi:
        return "motor_sobreestima"
    if q_motor < lo:
        return "motor_subestima"
    return "compatible"


def dominio_motor(ruta_cuenca: Path | str, ruta_red: Path | str = RUTA_RED_IDF) -> dict:
    """Regla l: la del motor (hf_geo.thiessen_idf). Fuera si thiessen_idf rechaza la cuenca (fracción fuera >
    umbral del dato gobernado de la red, o sin intersección)."""
    from hf_geo import thiessen_idf as ti
    try:
        r = ti.calcular_pesos(Path(ruta_cuenca), Path(ruta_red))
    except (ti.ThiessenError, OSError, ValueError, KeyError) as e:
        raise FrecuenciaError(f"dominio del motor: {e}") from e
    return {"fuera": r["estado"] == "error", "fraccion_fuera": r["fraccion_fuera_dominio"],
            "umbral": r["dominio"]["umbral_error_fraccion_fuera"], "red": r["red"], "errores": r["errores"]}


def _validar_motor(motor: dict | None, ts: list[float]) -> dict[float, float] | None:
    if motor is None:
        return None
    cu = motor.get("cuenca") or {}
    if cu.get("origen") != ORIGEN_CUENCA_MOTOR:
        raise FrecuenciaError("contraste: el Q_T del motor debe calcularse en la cuenca delimitada por el propio motor "
                              f"en la coordenada de la estación (origen {ORIGEN_CUENCA_MOTOR!r})")
    if not isinstance(cu.get("coordenada"), (list, tuple)) or len(cu["coordenada"]) != 2:
        raise FrecuenciaError("contraste: falta la coordenada de la estación en la que el motor delimitó la cuenca")
    if not cu.get("geojson"):
        raise FrecuenciaError("contraste: falta cuenca.geojson de la cuenca del motor (regla del dominio)")
    q = {}
    for t, v in (motor.get("q_t") or {}).items():
        t = float(t)
        tt = next((x for x in ts if abs(t - x) < 1e-9), None)
        if tt is None:
            raise FrecuenciaError(f"contraste: T = {t} no está en los periodos de retorno de los criterios")
        if not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            raise FrecuenciaError(f"contraste: Q_T del motor no válido para T = {t}: {v!r}")
        q[tt] = float(v)
    return q


def analizar(series: dict[str, list], motor: dict | None = None, cr: dict | None = None) -> dict:
    """Análisis de una estación. `motor` = {"cuenca": {"origen": "delimitada_por_el_motor", "coordenada": [x, y],
    "geojson": ruta de cuenca.geojson}, "q_t": {T: Q}} o None (sin contraste)."""
    cr = cargar_criterios() if cr is None else cr
    ts = _periodos(cr)
    q_motor = _validar_motor(motor, ts)
    out = {"criterios": {"identificador": cr["identificador"], "version": cr["version"],
                       "sha256_contenido": cr["sha256_contenido"]}}
    clases = clasificar_etiquetas(series, cr)
    out["etiquetas"] = clases
    if q_motor is not None:
        out["dominio_motor"] = dominio_motor(motor["cuenca"]["geojson"])

    def global_(estado: str) -> dict:
        if q_motor is not None:
            out["contraste"] = [{"t": t, "q_motor": q_motor.get(t), "estado": estado} for t in ts]
        return out

    if not clases["pico_serie"] and not clases["pico_anual"]:
        out["estado_serie"] = "no_admisible_solo_media_diaria"
        return global_(out["estado_serie"])
    ay, rep = anios(series, cr, clases)
    validos = [a for a in ay if a["estado"] == "valido"]
    n = len(validos)
    out.update(anios=ay, no_definitivo=rep, n_anios_validos=n)
    if n < cr["longitud"]["n_minimo_anios_validos"]:
        out["estado_serie"] = "insuficiente"
        return global_("insuficiente")
    x = [a["maximo"] for a in validos]
    mk = mann_kendall(x, cr)
    out["mann_kendall"] = mk
    if mk["significativa"]:
        out["estado_serie"] = "no_estacionaria"
        return global_("no_estacionaria")
    lm = momentos_l(x)
    gev = ajustar_gev(lm, cr, estricto=True)
    gum = ajustar_gumbel(lm)
    bk = bootstrap_k(gev, n, cr)
    elegida = gum if bk["ic90"][0] <= 0.0 <= bk["ic90"][1] else gev
    bq = bootstrap_cuantiles(elegida, n, cr)
    lim = cr["longitud"]["factor_extrapolacion"] * n
    cuant = [{"t": t, "q": cuantil(elegida, 1 - 1 / t), "ic90": bq["ic90"][i], "extrapolado": t > lim}
             for i, t in enumerate(ts)]
    out.update({"estado_serie": APTA, "momentos_l": lm, "gev": gev, "gumbel": gum, "k_ic90": bk["ic90"],
                "replicas_k_en_limite": bk["replicas_k_en_limite"] + bq["replicas_k_en_limite"],
                "distribucion_elegida": elegida["distribucion"], "cuantiles": cuant})
    if q_motor is None:
        return out
    if out["dominio_motor"]["fuera"]:
        return global_(cr["contraste"]["dominio_motor"]["estado"])
    out["contraste"] = [{"t": c["t"], "q_motor": q_motor[c["t"]], "ic90": c["ic90"], "extrapolado": c["extrapolado"],
                         "estado": estado_contraste(q_motor[c["t"]], c["ic90"])}
                        for c in cuant if c["t"] in q_motor]
    return out


def main(argv=None) -> int:
    try:
        cr = cargar_criterios()
    except FrecuenciaError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{ID_CRITERIOS} v{cr['version']} válido ({cr['sha256_contenido'][:8]}…)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
