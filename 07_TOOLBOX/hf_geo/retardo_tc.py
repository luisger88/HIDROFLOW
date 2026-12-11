"""retardo_tc.py — R4-TC-1 (decisión 42): retardo observado lluvia → pico de nivel en estaciones SIATA.

Criterios: 07_TOOLBOX/datos_gobernados/HF_TC_RETARDO_CRITERIOS.json (v1.0, fijados antes de descargar series).
Datos: descargas de SIATA en <HIDROFLOW_DATA_ROOT>/SIATA_EVENTOS (manifiestos con SHA-256 por carpeta).
Producto: HF_EVENTOS_RETARDO_TC.json (lo escribe datos_gobernados/build_eventos_retardo_tc.py).

Qué hace este módulo (y qué NO):
  - Control de calidad trazable de cada archivo mensual (calendario esperado, registros, duplicados, banderas,
    faltantes) → bitácora. Nunca imputa: un minuto faltante no vale 0.
  - Lluvia areal por Thiessen sobre los pluviómetros dentro de la cuenca de la estación.
  - Selección de eventos con los umbrales del archivo de criterios y la métrica tL = t_pico − centroide del núcleo.
  - Mediana de tL con IC 90 % libre de distribución y la regla de compatibilidad (idéntica, en aritmética entera, a
    proxy/tc_retardo.cjs → evaluarCompatibilidad).
  - NO calcula Tc: el Tc de cada método lo da el motor (hidroEngine.calcTc vía proxy/tc_retardo.cjs tc).
  - NO declara ganador.

Serie del pico (criterios v1.1, respuesta.serie_del_pico): pico, tiempo del pico, subida y conteo de máximos locales
se miden sobre la serie suavizada (_mediana_movil, centrada, t−2..t+2); para CONTAR máximos locales se omiten (no se
rellenan) los minutos sin valor suavizado.
"""
from __future__ import annotations

import csv
import hashlib
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from hf_geo import catalogo_cn as cc

ID_CRITERIOS = "HF_TC_RETARDO_CRITERIOS"
ID_EVENTOS = "HF_EVENTOS_RETARDO_TC"
RUTA_CRITERIOS = cc.DIR_DATOS / f"{ID_CRITERIOS}.json"
RUTA_EVENTOS = cc.DIR_DATOS / f"{ID_EVENTOS}.json"
PROMEDIO = "Promedio de métodos (decisión 42, provisional)"
MANIFIESTO = "MANIFIESTO_SHA256.csv"
MIN_NS = 60_000_000_000  # nanosegundos por minuto
# Lista cerrada de estados de la regla común (criterios v1.1): el estado lo calcula el motor, nunca se declara.
ESTADOS_REGLA_COMUN = ("regla_comun_encontrada", "sin_regla_comun_incompatible", "insuficiente")


class RetardoTcError(ValueError):
    """Criterios, descargas o datos gobernados de R4-TC-1 no válidos."""


# ---------------------------------------------------------------------------------------------------------------
# Criterios

def cargar_criterios(ruta: Path | str = RUTA_CRITERIOS) -> dict:
    doc = cc._leer_json(Path(ruta), ID_CRITERIOS, RetardoTcError)
    validar_criterios(doc)
    return doc


def validar_criterios(doc: dict) -> None:
    """Estructura mínima y que no haya resultados declarados en los criterios."""
    req = {
        "tormenta": ("tiempo_seco_entre_tormentas_min", "lluvia_areal_minima_centesimas_mm", "ventana_previa_min_minima",
                     "ventana_previa_factor_tc", "lluvia_previa_maxima_centesimas_mm"),
        "respuesta": ("otra_lluvia_maxima_centesimas_mm", "linea_base_min", "suavizado_min", "subida_minima_mm",
                      "prominencia_relativa_milesimas", "margen_final_min"),
        "cobertura": ("pluviometro_tormenta_milesimas", "pluviometro_ventana_previa_milesimas", "nivel_ventana_milesimas",
                      "nivel_alrededor_pico_min"),
        "separacion": ("factor_tc",),
        "metrica": ("nucleo_inicio_milesimas", "nucleo_fin_milesimas"),
        "estadistica": ("confianza_milesimas", "n_minimo"),
        "lluvia_areal": ("fraccion_peso_minima_milesimas",),
    }
    for bloque, claves in req.items():
        b = doc.get(bloque)
        if not isinstance(b, dict):
            raise RetardoTcError(f"criterios: falta el bloque {bloque}")
        for k in claves:
            v = b.get(k)
            if not (isinstance(v, int) and not isinstance(v, bool) and v >= 0):
                raise RetardoTcError(f"criterios: {bloque}.{k} debe ser un entero ≥ 0")
    m = doc["metrica"]
    if not 0 <= m["nucleo_inicio_milesimas"] < m["nucleo_fin_milesimas"] <= 1000:
        raise RetardoTcError("criterios: núcleo fuera de 0-1000 o vacío")
    if doc["estadistica"]["n_minimo"] < 5:
        raise RetardoTcError("criterios: n_minimo < 5 no permite un IC 90 % de la mediana")
    if sorted(doc.get("compatibilidad", {}).get("estados_regla_comun", {})) != sorted(ESTADOS_REGLA_COMUN):
        raise RetardoTcError(f"criterios: compatibilidad.estados_regla_comun debe ser {ESTADOS_REGLA_COMUN}")
    for k in ("resultados", "ganador", "metodo_adoptado"):
        if k in doc:
            raise RetardoTcError(f"criterios: no pueden declarar '{k}' (se fijan antes de los resultados)")
    tabla = doc["control_calidad"]["lluvia"]["sensores_validos_por_calidad"]
    for cod, sens in tabla.items():
        if not set(sens) <= {"p1", "p2"}:
            raise RetardoTcError(f"criterios: calidad {cod} con sensores {sens}")


# ---------------------------------------------------------------------------------------------------------------
# Descargas: manifiestos y lectura con control de calidad

def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def leer_manifiesto(carpeta: Path, verificar: bool = True) -> dict:
    """{archivo: fila} del MANIFIESTO_SHA256.csv de la carpeta; con verificar, comprueba el SHA-256 de cada archivo."""
    p = carpeta / MANIFIESTO
    if not p.exists():
        raise RetardoTcError(f"{carpeta}: falta {MANIFIESTO}")
    with p.open(encoding="utf-8", newline="") as f:
        filas = {r["Archivo"]: r for r in csv.DictReader(f)}
    if verificar:
        for nombre, r in filas.items():
            ruta = carpeta / nombre
            if not ruta.exists():
                raise RetardoTcError(f"{ruta}: listado en el manifiesto y ausente")
            if sha256_archivo(ruta) != r["SHA256"]:
                raise RetardoTcError(f"{ruta}: SHA-256 distinto del manifiesto")
    return filas


def mes_de(nombre: str) -> str:
    base = nombre.rsplit(".", 1)[0].split("_")
    return f"{base[-2]}-{base[-1]}"


def _minutos_del_mes(mes: str) -> tuple[int, int]:
    a, m = (int(x) for x in mes.split("-"))
    ini = np.datetime64(f"{a:04d}-{m:02d}-01T00:00", "m")
    fin = np.datetime64(f"{a + (m == 12):04d}-{(m % 12) + 1:02d}-01T00:00", "m")
    return int(ini.astype("int64")), int(fin.astype("int64"))


@dataclass
class Serie:
    """Serie de 1 min con NaN donde falta. t0 = minuto (desde 1970) del primer valor."""
    codigo: int
    t0: int
    valores: np.ndarray
    meses: set = field(default_factory=set)
    bitacora: list = field(default_factory=list)

    def tramo(self, a: int, b: int) -> np.ndarray:
        """Valores en [a, b) (minutos absolutos); NaN fuera del registro."""
        out = np.full(b - a, np.nan, dtype=self.valores.dtype)
        i0, i1 = max(a, self.t0), min(b, self.t0 + len(self.valores))
        if i1 > i0:
            out[i0 - a:i1 - a] = self.valores[i0 - self.t0:i1 - self.t0]
        return out


SIN_CALIDAD = -1  # calidad vacía o no numérica (nunca es un código de SIATA)


def _numero(col) -> np.ndarray:
    import pandas as pd
    return pd.to_numeric(col.str.strip(), errors="coerce").to_numpy(dtype=float)


def _calidad(col) -> np.ndarray:
    """Código de calidad entero; SIN_CALIDAD si no es un entero."""
    x = _numero(col)
    ok = np.isfinite(x) & (np.floor(x) == x)
    return np.where(ok, np.nan_to_num(x), SIN_CALIDAD).astype(np.int64)


def _cuenta(cal: np.ndarray) -> dict:
    u, n = np.unique(cal, return_counts=True)
    return {("no_numerica" if int(k) == SIN_CALIDAD else str(int(k))): int(c) for k, c in zip(u, n)}


def _leer_csv(ruta: Path):
    import pandas as pd
    return pd.read_csv(ruta, dtype=str, keep_default_na=False)


def _qc_mes(df, mes: str, columnas_valor: list[str]):
    """Calendario y duplicados comunes. Devuelve (minutos relativos al mes, df filtrado, entrada de bitácora)."""
    import pandas as pd
    ini, fin = _minutos_del_mes(mes)
    esperados = fin - ini
    t = pd.to_datetime(df["fecha_hora"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    fecha_invalida = int(t.isna().sum())
    m = (t.values.astype("datetime64[m]").astype("int64"))
    ok = ~t.isna().values
    fuera = ok & ((m < ini) | (m >= fin))
    ok &= ~fuera
    sub = df.loc[ok, columnas_valor + ["calidad"]].copy()
    sub["_m"] = m[ok] - ini
    dup = sub.duplicated("_m", keep=False)
    n_dup_filas = int(dup.sum())
    conflicto = set()
    if n_dup_filas:
        g = sub[dup].groupby("_m")
        for k, grp in g:
            if len(grp.drop(columns="_m").drop_duplicates()) > 1:
                conflicto.add(int(k))
    sub = sub.drop_duplicates("_m", keep="first")
    sub = sub[~sub["_m"].isin(conflicto)]
    bit = {"mes": mes, "minutos_esperados": esperados, "registros": int(len(df)), "fecha_invalida": fecha_invalida,
           "fuera_del_mes": int(fuera.sum()), "filas_duplicadas": n_dup_filas,
           "minutos_duplicados_en_conflicto": len(conflicto)}
    return sub, bit, esperados


def leer_nivel(carpeta: Path, codigo: int, criterios: dict, manifiesto: dict) -> Serie:
    """Nivel en mm (el archivo da cm). Válido: calidad en calidad_confiable, numérico, ≥ 0 y ≠ -999."""
    conf = set(criterios["control_calidad"]["nivel"]["calidad_confiable"])
    archivos = sorted(manifiesto)
    meses = [mes_de(a) for a in archivos]
    t0 = _minutos_del_mes(meses[0])[0]
    tfin = _minutos_del_mes(meses[-1])[1]
    v = np.full(tfin - t0, np.nan, dtype=np.float64)
    bitacora = []
    for a, mes in zip(archivos, meses):
        df = _leer_csv(carpeta / a)
        sub, bit, esperados = _qc_mes(df, mes, ["nivel"])
        calidad_num = _calidad(sub["calidad"])
        val = _numero(sub["nivel"])
        cuenta_cal = _cuenta(calidad_num)
        es_conf = np.isin(calidad_num, list(conf))
        no_num = ~np.isfinite(val)
        f999 = val == -999
        neg = (val < 0) & ~f999
        valido = es_conf & ~no_num & ~f999 & ~neg
        ini = _minutos_del_mes(mes)[0]
        idx = sub["_m"].to_numpy()[valido] + (ini - t0)
        v[idx] = val[valido] * 10.0  # cm → mm
        bit.update({"archivo": a, "sha256": manifiesto[a]["SHA256"], "calidad": cuenta_cal,
                    "no_numerico": int(no_num.sum()), "valor_menos999": int(f999.sum()), "negativo": int(neg.sum()),
                    "validos": int(valido.sum()), "sin_registro": int(esperados - len(sub)),
                    "cobertura_milesimas": int(valido.sum() * 1000 // esperados)})
        bitacora.append(bit)
    return Serie(codigo, t0, v, set(meses), bitacora)


def leer_lluvia(carpeta: Path, codigo: int, criterios: dict, manifiesto: dict) -> Serie:
    """Lluvia en mm por minuto: promedio de los sensores válidos según la calidad (tabla de los criterios)."""
    tabla = criterios["control_calidad"]["lluvia"]["sensores_validos_por_calidad"]
    falt = criterios["control_calidad"]["lluvia"]["faltante_valor"]
    archivos = sorted(manifiesto)
    meses = [mes_de(a) for a in archivos]
    t0 = _minutos_del_mes(meses[0])[0]
    tfin = _minutos_del_mes(meses[-1])[1]
    v = np.full(tfin - t0, np.nan, dtype=np.float32)
    bitacora = []
    for a, mes in zip(archivos, meses):
        df = _leer_csv(carpeta / a)
        cols = [c for c in ("p1", "p2") if c in df.columns]
        if not cols:
            raise RetardoTcError(f"{carpeta / a}: sin columnas p1/p2")
        sub, bit, esperados = _qc_mes(df, mes, cols)
        cal = _calidad(sub["calidad"])
        cuenta_cal = _cuenta(cal)
        no_listada = ~np.isin(cal, [int(k) for k in tabla])
        suma = np.zeros(len(sub))
        n = np.zeros(len(sub))
        info = {}
        for s in cols:
            x = _numero(sub[s])
            permitido = np.isin(cal, [int(k) for k, sens in tabla.items() if s in sens])
            ok = permitido & np.isfinite(x) & (x != falt) & (x >= 0)
            info[s] = {"menos999": int((x == falt).sum()), "negativo": int(((x < 0) & (x != falt)).sum()),
                       "validos": int(ok.sum())}
            suma[ok] += x[ok]
            n[ok] += 1
        valido = n > 0
        ini = _minutos_del_mes(mes)[0]
        idx = sub["_m"].to_numpy()[valido] + (ini - t0)
        v[idx] = (suma[valido] / n[valido]).astype(np.float32)
        bit.update({"archivo": a, "sha256": manifiesto[a]["SHA256"], "calidad": cuenta_cal,
                    "calidad_no_listada": int(no_listada.sum()), "sensores": info, "validos": int(valido.sum()),
                    "sin_registro": int(esperados - len(sub)),
                    "cobertura_milesimas": int(valido.sum() * 1000 // esperados)})
        bitacora.append(bit)
    return Serie(codigo, t0, v, set(meses), bitacora)


# ---------------------------------------------------------------------------------------------------------------
# Thiessen

def pesos_thiessen(cuenca, puntos: dict) -> dict:
    """Fracción del área de la cuenca (polígono shapely en metros) de cada punto {codigo: (x, y)}."""
    from shapely.geometry import MultiPoint, Point
    from shapely.ops import voronoi_diagram
    cods = sorted(puntos)
    if not cods:
        return {}
    if len(cods) == 1:
        return {cods[0]: 1.0}
    env = cuenca.envelope.buffer(10_000)
    celdas = voronoi_diagram(MultiPoint([puntos[c] for c in cods]), envelope=env)
    area = cuenca.area
    out = {}
    for c in cods:
        p = Point(puntos[c])
        celda = next(g for g in celdas.geoms if g.contains(p) or g.touches(p))
        out[c] = celda.intersection(cuenca).area / area
    s = sum(out.values())
    return {c: w / s for c, w in out.items()}


class Areal:
    """Lluvia areal con Thiessen recalculado según el conjunto de pluviómetros válidos en cada minuto."""

    def __init__(self, cuenca, puntos: dict):
        self.cuenca = cuenca
        self.puntos = puntos
        self._cache: dict[frozenset, dict] = {}

    def pesos(self, cods) -> dict:
        k = frozenset(cods)
        if k not in self._cache:
            self._cache[k] = pesos_thiessen(self.cuenca, {c: self.puntos[c] for c in k}) if k else {}
        return self._cache[k]

    def serie(self, matriz: np.ndarray, cods: list[int]) -> np.ndarray:
        """matriz (k × m) con NaN; cada minuto usa el Thiessen de los válidos de ese minuto. NaN si ninguno."""
        k, m = matriz.shape
        valido = np.isfinite(matriz)
        bits = np.zeros(m, dtype=np.int64)
        for j in range(k):
            bits |= valido[j].astype(np.int64) << j
        unicos, inv = np.unique(bits, return_inverse=True)
        W = np.zeros((len(unicos), k))
        for u, b in enumerate(unicos):
            sel = [cods[j] for j in range(k) if (int(b) >> j) & 1]
            w = self.pesos(sel)
            for j in range(k):
                W[u, j] = w.get(cods[j], 0.0)
        lleno = np.where(valido, matriz, 0.0)
        out = np.zeros(m)
        for j in range(k):
            out += W[inv, j] * lleno[j]
        out[bits == 0] = np.nan
        return out


# ---------------------------------------------------------------------------------------------------------------
# Eventos

def _mediana_movil(x: np.ndarray, ancho: int) -> np.ndarray:
    """Mediana centrada de `ancho` minutos con los válidos; sin valor si hay menos de 3 válidos."""
    from numpy.lib.stride_tricks import sliding_window_view
    h = ancho // 2
    pad = np.concatenate([np.full(h, np.nan), x, np.full(h, np.nan)])
    w = sliding_window_view(pad, ancho)
    n = np.isfinite(w).sum(axis=1)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            med = np.nanmedian(w, axis=1)
    med[n < 3] = np.nan
    return med


def _contar_picos(y: np.ndarray, prominencia: float) -> int:
    from scipy.signal import find_peaks
    z = y[np.isfinite(y)]
    if len(z) < 3:
        return 0
    picos, _ = find_peaks(z, prominence=prominencia)
    return int(len(picos))


def centroide(p: np.ndarray, t: np.ndarray) -> float | None:
    s = p.sum()
    return float((p * t).sum() / s) if s > 0 else None


def pesos_nucleo(p: np.ndarray, fi: float, ff: float) -> np.ndarray:
    """Peso de cada minuto en el núcleo (criterios v1.1, masa continua): el minuto i lleva el tramo
    (A(i−1), A(i)] de la acumulada A; su peso es la parte de ese tramo dentro de [fi·P; ff·P]."""
    c = np.cumsum(np.asarray(p, dtype=float))
    P = c[-1]
    previo = np.concatenate([[0.0], c[:-1]])
    return np.clip(np.minimum(c, ff * P) - np.maximum(previo, fi * P), 0.0, None)


def exceso_sobre_ia(p: np.ndarray, ia: float) -> np.ndarray | None:
    """Lluvia de cada minuto por encima de la abstracción inicial Ia (mm). None si P ≤ Ia."""
    c = np.cumsum(p)
    if c[-1] <= ia:
        return None
    previo = np.concatenate([[0.0], c[:-1]])
    return np.clip(c - np.maximum(previo, ia), 0, None) * (c > ia)


def tc_separacion(tc_motor: dict) -> int:
    """Tc de separación en minutos enteros (hacia arriba): máximo de los métodos del motor."""
    return math.ceil(max(m["tc_milesimas_min"] for m in tc_motor["metodos"]) / 1000)


def _fmt(minuto_abs: int) -> str:
    return str(np.datetime64(int(minuto_abs), "m"))[:16]


def detectar_eventos(nivel: Serie, lluvias: dict, areal: Areal, criterios: dict, tc_sep: int,
                     cn_diseno: float) -> tuple[list, list]:
    """Aplica los criterios a la estación. Devuelve (eventos aceptados, candidatos rechazados con motivo)."""
    C = criterios
    tor, res, cob, met = C["tormenta"], C["respuesta"], C["cobertura"], C["metrica"]
    mit = tor["tiempo_seco_entre_tormentas_min"]
    p_min = tor["lluvia_areal_minima_centesimas_mm"] / 100
    w_prev = max(tor["ventana_previa_min_minima"], tor["ventana_previa_factor_tc"] * tc_sep)
    p_prev_max = tor["lluvia_previa_maxima_centesimas_mm"] / 100
    p_post_max = res["otra_lluvia_maxima_centesimas_mm"] / 100
    base_min = res["linea_base_min"]
    subida_min = res["subida_minima_mm"]
    prom_rel = res["prominencia_relativa_milesimas"] / 1000
    margen = res["margen_final_min"]
    cov_tor = cob["pluviometro_tormenta_milesimas"] / 1000
    cov_prev = cob["pluviometro_ventana_previa_milesimas"] / 1000
    cov_niv = cob["nivel_ventana_milesimas"] / 1000
    alrededor = cob["nivel_alrededor_pico_min"]
    frac_min = C["lluvia_areal"]["fraccion_peso_minima_milesimas"] / 1000
    fi, ff = met["nucleo_inicio_milesimas"] / 1000, met["nucleo_fin_milesimas"] / 1000
    S = 25400.0 / cn_diseno - 254.0

    cods = sorted(lluvias)
    a, b = nivel.t0, nivel.t0 + len(nivel.valores)
    M = np.vstack([lluvias[c].tramo(a, b) for c in cods]).astype(np.float64)
    det = areal.serie(M, cods)
    llueve = np.flatnonzero(np.nan_to_num(det) > 0)
    if len(llueve) == 0:
        return [], []
    cortes = np.flatnonzero(np.diff(llueve) - 1 >= mit)
    grupos = np.split(llueve, cortes + 1)
    maximo_pluv = np.nan_to_num(M)
    aceptados, rechazos = [], []
    suav = _mediana_movil(nivel.valores, res["suavizado_min"])

    for g in grupos:
        s, e = int(g[0]), int(g[-1])
        # Cota: la lluvia areal no supera al pluviómetro de mayor total (prefiltro sin pérdida)
        if maximo_pluv[:, s:e + 1].sum(axis=1).max() < p_min:
            continue
        cand = {"inicio_candidato": _fmt(a + s), "fin_candidato": _fmt(a + e)}

        def rechazar(motivo, **extra):
            rechazos.append({**cand, "motivo": motivo, **extra})

        ip = s - w_prev
        fin_resp = e + tc_sep
        if ip < 0 or fin_resp >= len(det):
            rechazar("ventana_fuera_del_registro")
            continue
        mes = _fmt(a + s)[:7]
        red = [c for c in cods if mes in lluvias[c].meses]
        if not red:
            rechazar("sin_pluviometros_publicados_en_el_mes")
            continue
        usados = []
        for j, c in enumerate(cods):
            if c not in red:
                continue
            fin_t = np.isfinite(M[j, s:e + 1]).mean()
            fin_p = np.isfinite(M[j, ip:s]).mean()
            if fin_t >= cov_tor and fin_p >= cov_prev:
                usados.append(c)
        w_red = areal.pesos(red)
        frac = sum(w_red[c] for c in usados)
        if not usados or frac < frac_min - 1e-12:
            rechazar("fraccion_thiessen", fraccion_milesimas=int(frac * 1000), red=red, usados=usados)
            continue
        idx = [cods.index(c) for c in usados]
        ar = areal.serie(M[idx, ip:fin_resp + 1], usados)  # índice 0 = ip
        tor_ar = ar[s - ip:e - ip + 1]
        if not np.isfinite(tor_ar).all():
            rechazar("tormenta_sin_cobertura")
            continue
        nz = np.flatnonzero(tor_ar > 0)
        if len(nz) == 0:
            rechazar("sin_lluvia_con_los_usados")
            continue
        s2, e2 = s + int(nz[0]), s + int(nz[-1])
        p = ar[s2 - ip:e2 - ip + 1]
        P = float(p.sum())
        if P < p_min:
            rechazar("lluvia_menor_al_minimo", p_centesimas_mm=int(round(P * 100)))
            continue
        prev = ar[s2 - w_prev - ip:s2 - ip] if s2 - w_prev >= ip else None
        if prev is None or len(prev) < w_prev:
            rechazar("ventana_previa_incompleta")
            continue
        if not np.isfinite(prev).all():
            rechazar("ventana_previa_sin_cobertura_para_verificar")
            continue
        if prev.sum() > p_prev_max + 1e-9:
            rechazar("lluvia_previa", previa_centesimas_mm=int(round(prev.sum() * 100)))
            continue
        fin_resp2 = e2 + tc_sep
        post = ar[e2 + 1 - ip:fin_resp2 + 1 - ip]
        if len(post) < tc_sep or not np.isfinite(post).all():
            rechazar("lluvia_posterior_sin_cobertura_para_verificar")
            continue
        if post.sum() > p_post_max + 1e-9:
            rechazar("otra_lluvia_en_la_respuesta", posterior_centesimas_mm=int(round(post.sum() * 100)))
            continue
        # Nivel
        n0 = s2 - base_min
        tramo_niv = nivel.valores[n0:fin_resp2 + 1]
        if np.isfinite(tramo_niv).mean() < cov_niv:
            rechazar("cobertura_nivel", cobertura_milesimas=int(np.isfinite(tramo_niv).mean() * 1000))
            continue
        base_tr = nivel.valores[n0:s2]
        if not np.isfinite(base_tr).any():
            rechazar("sin_linea_base")
            continue
        base = float(np.nanmedian(base_tr))
        ys = suav[s2:fin_resp2 + 1]
        if not np.isfinite(ys).any():
            rechazar("sin_nivel_suavizado")
            continue
        imax = int(np.nanargmax(ys))
        hpico = float(ys[imax])
        subida = hpico - base
        if subida < subida_min:
            rechazar("subida_menor_al_minimo", subida_mm=int(round(subida)))
            continue
        if imax == 0:
            rechazar("pico_en_el_borde_inicial")
            continue
        if imax >= len(ys) - margen:
            rechazar("respuesta_truncada")
            continue
        tp = s2 + imax
        alr = nivel.valores[tp - alrededor:tp + alrededor + 1]
        if not np.isfinite(alr).all():
            rechazar("nivel_incompleto_alrededor_del_pico")
            continue
        npicos = _contar_picos(ys, prom_rel * subida)
        if npicos != 1:
            rechazar("no_es_un_solo_pico", picos=npicos)
            continue
        # Métrica
        t = np.arange(s2, e2 + 1, dtype=np.float64)
        wn = pesos_nucleo(p, fi, ff)
        cen = centroide(wn, t)
        en_nucleo = np.flatnonzero(wn > 0)
        i, j = int(en_nucleo[0]), int(en_nucleo[-1])
        tl = tp - cen
        if tl <= 0:
            rechazar("tl_no_positivo", tl_decimas_min=int(math.floor(tl * 10 + 0.5)))
            continue
        sens = {"tl_tormenta_completa_decimas_min": int(math.floor((tp - centroide(p, t)) * 10 + 0.5))}
        for lam, clave in ((0.05, "ia_005s"), (0.20, "ia_020s")):
            ex = exceso_sobre_ia(p, lam * S)
            sens[f"tl_{clave}_decimas_min"] = None if ex is None else int(math.floor((tp - centroide(ex, t)) * 10 + 0.5))
        w_ev = areal.pesos(usados)
        aceptados.append({
            "inicio_tormenta": _fmt(a + s2), "fin_tormenta": _fmt(a + e2), "_s": a + s2, "_e": a + e2,
            "lluvia_areal_centesimas_mm": int(round(P * 100)),
            "lluvia_previa_centesimas_mm": int(round(prev.sum() * 100)),
            "pluviometros": [{"codigo": c, "peso_millonesimas": int(round(w_ev[c] * 1e6))} for c in usados],
            "fraccion_peso_red_milesimas": int(frac * 1000),
            "nucleo": [_fmt(a + s2 + i), _fmt(a + s2 + j)],
            "centroide_nucleo_decimas_min_desde_inicio": int(math.floor((cen - s2) * 10 + 0.5)),
            "pico_nivel": _fmt(a + tp), "linea_base_mm": int(round(base)), "subida_mm": int(round(subida)),
            "tl_decimas_min": int(math.floor(tl * 10 + 0.5)),
            "sensibilidad_sesgo": sens,
        })
    # Separación ≥ factor·Tc entre eventos contados
    fac = C["separacion"]["factor_tc"]
    contados, ult_fin = [], None
    for ev in sorted(aceptados, key=lambda x: x["_s"]):
        if ult_fin is not None and ev["_s"] - ult_fin < fac * tc_sep:
            rechazos.append({"inicio_candidato": ev["inicio_tormenta"], "fin_candidato": ev["fin_tormenta"],
                             "motivo": "separacion_menor_a_2tc"})
            continue
        contados.append(ev)
        ult_fin = ev["_e"]
    for ev in contados:
        del ev["_s"], ev["_e"]
    return contados, rechazos


# ---------------------------------------------------------------------------------------------------------------
# Estadística y compatibilidad (aritmética entera; paridad con proxy/tc_retardo.cjs)

def _binom_cdf_mitad(n: int, k: int) -> float:
    return sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n


def ic_mediana_k(n: int, confianza_milesimas: int) -> int | None:
    """k máximo (1-based) con P(k ≤ B ≤ n−k) ≥ confianza, B ~ Bin(n; 0,5). IC = [x_(k), x_(n+1−k)]."""
    mejor = None
    for k in range(1, n // 2 + 1):
        cobertura = _binom_cdf_mitad(n, n - k) - _binom_cdf_mitad(n, k - 1)
        if cobertura * 1000 >= confianza_milesimas:
            mejor = k
        else:
            break
    return mejor


def estadistica(tl_decimas: list[int], confianza_milesimas: int) -> dict:
    """Mediana e IC 90 % en centésimas de minuto (la mediana de un n par es la media de dos décimas)."""
    x = sorted(tl_decimas)
    n = len(x)
    if n == 0:
        return {"n": 0, "mediana_centesimas_min": None, "ic90_inf_centesimas_min": None,
                "ic90_sup_centesimas_min": None, "ic_k": None, "minimo_decimas_min": None, "maximo_decimas_min": None}
    med = x[n // 2] * 10 if n % 2 else (x[n // 2 - 1] + x[n // 2]) * 5
    k = ic_mediana_k(n, confianza_milesimas)
    return {"n": n, "mediana_centesimas_min": med,
            "ic90_inf_centesimas_min": x[k - 1] * 10 if k else None,
            "ic90_sup_centesimas_min": x[n - k] * 10 if k else None, "ic_k": k,
            "minimo_decimas_min": x[0], "maximo_decimas_min": x[-1]}


def _floor_div(a: int, b: int) -> int:
    return a // b


def _ceil_div(a: int, b: int) -> int:
    return -((-a) // b)


def evaluar_compatibilidad(estaciones: list[dict], criterios: dict) -> dict:
    """Misma regla que proxy/tc_retardo.cjs evaluarCompatibilidad (ver allí la aritmética)."""
    n_min = criterios["estadistica"]["n_minimo"]
    por_est = []
    for e in estaciones:
        est = e["estadistica"]
        motivos = []
        if est["n"] < n_min:
            motivos.append(f"n = {est['n']} < {n_min}")
        if e["n_pluviometros_cuenca"] < 2:
            motivos.append(f"{e['n_pluviometros_cuenca']} pluviómetro en la cuenca (< 2)")
        if est["ic90_inf_centesimas_min"] is None:
            motivos.append("sin IC 90 % (n < 5)")
        cands = []
        for c in e["candidatos"]:
            tc = c["tc_milesimas_min"]
            r = {"metodo": c["metodo"], "tc_milesimas_min": tc, "tl_candidato_centesimas_min": (6 * tc + 50) // 100}
            if est["n"] == 0:
                r.update(compatible=None, k_mediana_milesimas=None, k_ic90_milesimas=None)
            else:
                r["k_mediana_milesimas"] = _floor_div(200000 * est["mediana_centesimas_min"] + 6 * tc, 12 * tc)
                if est["ic90_inf_centesimas_min"] is None:
                    r.update(compatible=None, k_ic90_milesimas=None)
                else:
                    lo, hi = est["ic90_inf_centesimas_min"], est["ic90_sup_centesimas_min"]
                    r["compatible"] = 100 * lo <= 6 * tc <= 100 * hi
                    r["k_ic90_milesimas"] = [_ceil_div(100000 * lo, 6 * tc), _floor_div(100000 * hi, 6 * tc)]
            # mismo orden de claves que JS no importa: se compara como objeto
            cands.append(r)
        por_est.append({"codigo": e["codigo"], "cuenca_diseno": e["cuenca_diseno"], "admisible": not motivos,
                        "motivos_no_admisible": motivos, "n": est["n"], "candidatos": cands})
    cuencas: dict[str, list] = {}
    for e in por_est:
        cuencas.setdefault(e["cuenca_diseno"], []).append(e)
    por_cuenca = []
    for cd in sorted(cuencas):
        adm = [e for e in cuencas[cd] if e["admisible"]]
        nombres = [c["metodo"] for c in adm[0]["candidatos"]] if adm else []
        comp = [m for m in nombres if all(next(c for c in e["candidatos"] if c["metodo"] == m)["compatible"]
                                          for e in adm)]
        por_cuenca.append({"cuenca_diseno": cd, "estaciones": [e["codigo"] for e in cuencas[cd]],
                           "estaciones_admisibles": [e["codigo"] for e in adm], "admisible": bool(adm),
                           "candidatos_compatibles": comp if adm else None})
    cad = [c for c in por_cuenca if c["admisible"]]
    no_adm = [{"cuenca_diseno": c["cuenca_diseno"],
               "motivos": [f"{e['codigo']}: {m}" for e in cuencas[c["cuenca_diseno"]] for m in e["motivos_no_admisible"]]}
              for c in por_cuenca if not c["admisible"]]
    if len(cad) < 2:
        regla = {"estado": "insuficiente", "cuencas_diseno_admisibles": [c["cuenca_diseno"] for c in cad],
                 "n_cuencas_admisibles": len(cad), "minimo_cuencas": 2, "no_admisibles": no_adm,
                 "compatibles_en_todas": None, "coeficiente_comun": None}
    else:
        est_adm = [e for e in por_est if e["admisible"]]
        nombres = [c["metodo"] for c in est_adm[0]["candidatos"]]
        todas = [m for m in nombres if all(m in c["candidatos_compatibles"] for c in cad)]
        coef = []
        stats = {e["codigo"]: e["estadistica"] for e in estaciones}
        for m in nombres:
            lo = hi = None
            for e in est_adm:
                c = next(x for x in e["candidatos"] if x["metodo"] == m)
                st = stats[e["codigo"]]
                a = (100 * st["ic90_inf_centesimas_min"], 6 * c["tc_milesimas_min"])
                b = (100 * st["ic90_sup_centesimas_min"], 6 * c["tc_milesimas_min"])
                if lo is None or a[0] * lo[1] > lo[0] * a[1]:
                    lo = a
                if hi is None or b[0] * hi[1] < hi[0] * b[1]:
                    hi = b
            vacia = lo[0] * hi[1] > hi[0] * lo[1]
            coef.append({"metodo": m, "interseccion_vacia": vacia,
                         "k_comun_milesimas": None if vacia else [_ceil_div(1000 * lo[0], lo[1]),
                                                                  _floor_div(1000 * hi[0], hi[1])]})
        estado = ("regla_comun_encontrada" if (todas or any(not c["interseccion_vacia"] for c in coef))
                  else "sin_regla_comun_incompatible")
        regla = {"estado": estado, "cuencas_diseno_admisibles": [c["cuenca_diseno"] for c in cad],
                 "n_cuencas_admisibles": len(cad), "minimo_cuencas": 2, "no_admisibles": no_adm,
                 "compatibles_en_todas": todas, "coeficiente_comun": coef}
    return {"por_estacion": por_est, "por_cuenca_diseno": por_cuenca, "regla_comun": regla,
            "nota": "Cálculo de compatibilidad con reglas versionadas; la adopción para la decisión 42 la hace el "
                    "responsable."}


# ---------------------------------------------------------------------------------------------------------------
# Dato gobernado de eventos

def validar_eventos(doc: dict, criterios: dict) -> None:
    if doc.get("identificador") != ID_EVENTOS:
        raise RetardoTcError("eventos: identificador incorrecto")
    if doc.get("sha256_contenido") != cc.sha256_contenido(doc):
        raise RetardoTcError("eventos: sha256_contenido no coincide (archivo editado sin regenerar el hash)")
    cr = doc.get("criterios", {})
    if cr.get("sha256_contenido") != criterios["sha256_contenido"] or cr.get("version") != criterios["version"]:
        raise RetardoTcError("eventos: construidos con otros criterios; vuelva a correr build_eventos_retardo_tc.py")
    for e in doc.get("estaciones", []):
        tl = [ev["tl_decimas_min"] for ev in e["eventos"]]
        if estadistica(tl, criterios["estadistica"]["confianza_milesimas"]) != e["estadistica"]:
            raise RetardoTcError(f"eventos: la estadística de la estación {e['codigo']} no es la de sus eventos")


def cargar_eventos(ruta: Path | str = RUTA_EVENTOS, criterios: dict | None = None) -> dict:
    criterios = criterios or cargar_criterios()
    doc = cc._leer_json(Path(ruta), ID_EVENTOS, RetardoTcError)
    validar_eventos(doc, criterios)
    return doc


def estaciones_para_compatibilidad(eventos: dict) -> list[dict]:
    """Entrada de evaluar_compatibilidad desde HF_EVENTOS_RETARDO_TC (Tc registrado del motor: métodos y promedio).
    Es la misma que arma proxy/tc_retardo.cjs evaluar después de comprobar que el motor reproduce ese Tc."""
    return [{"codigo": e["codigo"], "cuenca_diseno": e["cuenca_diseno"], "n_pluviometros_cuenca": len(e["pluviometros"]),
             "estadistica": e["estadistica"], "candidatos": [*e["tc_motor"]["metodos"], e["tc_motor"]["promedio"]]}
            for e in eventos["estaciones"]]


def main(argv=None) -> int:
    import sys
    try:
        cr = cargar_criterios()
        print(f"{ID_CRITERIOS} v{cr['version']} válido ({cr['sha256_contenido'][:8]}…)")
        if RUTA_EVENTOS.exists():
            ev = cargar_eventos(criterios=cr)
            for e in ev["estaciones"]:
                st = e["estadistica"]
                print(f"  {e['codigo']} ({e['cuenca_diseno']}): n = {st['n']}, mediana = "
                      f"{None if st['mediana_centesimas_min'] is None else st['mediana_centesimas_min'] / 100} min")
    except RetardoTcError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
