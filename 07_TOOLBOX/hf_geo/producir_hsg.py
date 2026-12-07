"""producir_hsg.py — HSG por polígono del POMCA y CN ponderado por cuenca (R4-C3-3).

Unidad C3-3 de docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §8 (con 8a-8d) y decisiones 1-30 de §7.1
(C3-3c: tabla HF_HSG_UCS v1.1, decisiones 22 y 24; admisibilidad documental, decisión 23. C3-3d: tabla
HF_HSG_UCS v1.3, decisiones 26-30: regla 7d de evidencia mixta y precedencia de los perfiles sobre los
componentes, en hsg_ucs; la lógica de este módulo no cambia).
Sustituye, para C3, al script SoilGrids de §2.2 (D:\\HidroFlow\\…\\producir_hsg.py, sin versionar).

Para una cuenca (cuenca.geojson de HF-GEO):
  1. Lee la cobertura (AMVA 2022-2023 o IDEAM Cobertura de la Tierra 2024) y resuelve cada polígono a
     su código CORINE nivel 3 con la tabla de C3-2 (mapeo_corine_n3). Clase sin mapear → error.
  2. Lee el suelo del POMCA Aburrá (capa Suelo, solo lectura; CL_HIDROL NO se lee, decisión 6) y
     asigna el HSG con la tabla versionada HF_HSG_UCS (hsg_ucs). Unidad sin HSG → error.
  3. Cruza cobertura × suelo dentro de la cuenca (EPSG:32618) y calcula
         CN = Σ Aᵢ · Σ_f w_f · Σ_g p_g · CN(f, g) / Σ Aᵢ        (AMC II)
     con el catálogo TR-55 de C3-1. Sin doble conteo: el % impermeable ya está en las filas urbanas
     de TR-55 y no se mezcla con CN 98 (§6). El borde sin capa queda fuera del denominador.
  4. Reporta las sensibilidades (§4.2.4), las advertencias y el estado:
     `provisional` mientras la cobertura no sea admisible en HF_FUENTES_CN (decisión 7).

Errores: cuenca con menos del 99 % cubierto por el POMCA (fuera del POMCA: decisiones 5 y 14; el IGAC
oficial no está en disco) o por la cobertura; fuente de suelo no admisible; SHA-256 de las capas
distinto del registrado en HF_FUENTES_CN.

Conectado al motor desde C3-4/C3-5: hf_geo.producir_cn envuelve esta salida en cn.json (con los
SHA-256 de hsg_cn.json y de las tablas), y el motor la lee con hidroflow_cli.py run --cn-c3 o
hf_hydro_cli.cjs --cn-json. Un CN provisional solo entra con --aceptar-cn-provisional y deja de ser
provisional solo con las cuatro condiciones de la decisión 31 (R4-C3-6; la lógica de este módulo no cambia).

Uso (desde 07_TOOLBOX):
  python -m hf_geo.producir_hsg --cuenca <cuenca.geojson> --out <carpeta>
        [--cobertura <shp>] [--cobertura-id cobertura_amva_2022_2023] [--suelo <GDB_POMCA_2701_01.gdb>]
  --suelo por defecto: $HIDROFLOW_DATA_ROOT/SUELOS_POMCA_ABURRA/GDB_POMCA_2701_01.gdb
  --cobertura por defecto: el .shp registrado en HF_FUENTES_CN para --cobertura-id
Escribe <out>/hsg_cn.json y <out>/hsg_cuenca.geojson. Código de salida: 0 bien · 2 error.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
import warnings
from pathlib import Path

from hf_geo import catalogo_cn as cc
from hf_geo import hsg_ucs as hu
from hf_geo import mapeo_corine_n3 as mc

VERSION = "1.0"
UNIDAD = "R4-C3-3"
CRS_TRABAJO = "EPSG:32618"
MIN_CUBRE_PCT = 99.0
CAPA_SUELO = "Suelo"
GDB_POMCA = Path("SUELOS_POMCA_ABURRA") / "GDB_POMCA_2701_01.gdb"
COLUMNAS_SUELO = ("SIMB_U_CAR", "OBSERV", "RES_TAX_UC", "CARACT_SUE")  # CL_HIDROL no se lee (decisión 6)
LECTORES = {"cobertura_amva_2022_2023": "amva", "cobertura_ideam_clc_2024": "clc2024"}
COLUMNAS_COBERTURA = {"amva": ("N3_COBERT", "OBSERV"), "clc2024": ("nivel_3", "codigo")}

# Sensibilidades de cobertura (§4.2.4): modo de mosaico y equivalencias que toman su fila de sensibilidad.
SENS_COBERTURA = {
    "mosaicos_primero70": {"modo": "primero70", "equivalencias": [], "decision": "12, 17",
                           "descripcion": "Mosaicos: 70 % al primer componente nombrado, resto repartido"},
    "mosaicos_ultimo70": {"modo": "ultimo70", "equivalencias": [], "decision": "12, 17",
                          "descripcion": "Mosaicos: 70 % al último componente nombrado, resto repartido"},
    "afloramientos_suelo_desnudo": {"modo": "base", "equivalencias": ["afloramientos rocosos"], "decision": "12",
                                    "descripcion": "Afloramientos rocosos = suelo desnudo (supuesto marcado)"},
    "industriales_comercial_85": {"modo": "base", "equivalencias": ["zonas industriales o comerciales"],
                                  "decision": "18",
                                  "descripcion": "Zonas industriales o comerciales = comercial 85 % impermeable"},
}


class ProducirHSGError(ValueError):
    """Cuenca fuera de la fuente de suelo o de cobertura, fuente no admisible o SHA-256 distinto."""


# ---------------------------------------------------------------------------------------------
# Utilidades

def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _r(x: float, n: int = 2) -> float:
    return float(round(float(x), n)) + 0.0  # + 0.0: sin cero negativo en la salida


def _txt(x) -> str:
    return "" if x is None else str(x).strip()


# ---------------------------------------------------------------------------------------------
# Lectura (solo lectura de las fuentes)

def leer_cuenca(ruta: Path | str):
    """Geometría de la cuenca (unión válida) en EPSG:32618."""
    import geopandas as gpd
    import shapely

    g = gpd.read_file(ruta)
    if g.crs is None:
        raise ProducirHSGError(f"{ruta}: la cuenca no declara CRS")
    if g.empty:
        raise ProducirHSGError(f"{ruta}: la cuenca no tiene geometría")
    g = g.to_crs(CRS_TRABAJO)
    return shapely.union_all(shapely.make_valid(g.geometry.values))


def _crs_horizontal(gdf):
    crs = gdf.crs
    if crs is not None and crs.is_compound:  # POMCA: EPSG:3116 + vertical WGS84 (ESRI 115700)
        return gdf.set_crs(crs.sub_crs_list[0], allow_override=True)
    return gdf


def _bbox_en(geom, crs, margen=100.0):
    import geopandas as gpd

    b = gpd.GeoSeries([geom.buffer(margen)], crs=CRS_TRABAJO).to_crs(crs).total_bounds
    return tuple(float(v) for v in b)


def _leer_capa(ruta, capa, columnas, cuenca_geom):
    """Lee solo las columnas pedidas y se queda con los polígonos cuyo recuadro toca la cuenca.
    El filtro es en memoria, no con el índice espacial de GDAL: el .sbn/.sbx de la capa AMVA solo
    está en la nube (OneDrive) y no se lee."""
    import pyogrio
    import shapely

    info = pyogrio.read_info(str(ruta), layer=capa)
    faltan = [c for c in columnas if c not in list(info["fields"])]
    if faltan:
        raise ProducirHSGError(f"{ruta} ({capa or 'capa única'}): faltan los campos {faltan}")
    if info["crs"] is None:
        raise ProducirHSGError(f"{ruta}: la capa no declara CRS")
    gdf = _crs_horizontal(pyogrio.read_dataframe(str(ruta), layer=capa, columns=list(columnas)))
    x0, y0, x1, y1 = _bbox_en(cuenca_geom, gdf.crs)
    gdf = gdf.cx[x0:x1, y0:y1].to_crs(CRS_TRABAJO)
    gdf["geometry"] = shapely.make_valid(shapely.force_2d(gdf.geometry.values))
    return gdf


def leer_suelo(ruta: Path | str, cuenca_geom, capa: str | None = CAPA_SUELO):
    """Capa de suelo del POMCA con SIMB_U_CAR, OBSERV, RES_TAX_UC y CARACT_SUE (sin CL_HIDROL)."""
    gdf = _leer_capa(ruta, capa, COLUMNAS_SUELO, cuenca_geom)
    assert "CL_HIDROL" not in gdf.columns
    return gdf


def leer_cobertura(ruta: Path | str, lector: str, mapeo: dict, cuenca_geom, capa: str | None = None):
    """Cobertura con el código CORINE nivel 3 de cada polígono en la columna COD."""
    if lector not in COLUMNAS_COBERTURA:
        raise ProducirHSGError(f"lector de cobertura desconocido: {lector!r} ({', '.join(COLUMNAS_COBERTURA)})")
    gdf = _leer_capa(ruta, capa, COLUMNAS_COBERTURA[lector], cuenca_geom)
    return asignar_codigos(gdf, lector, mapeo)


def asignar_codigos(gdf, lector: str, mapeo: dict):
    a, b = COLUMNAS_COBERTURA[lector]
    cache: dict = {}
    cods = []
    for x, y in zip(gdf[a], gdf[b]):
        k = (_txt(x), _txt(y))
        if k not in cache:
            cache[k] = (mc.codigo_amva(mapeo, k[0], k[1]) if lector == "amva"
                        else mc.codigo_clc2024(mapeo, k[0], y))
        cods.append(cache[k])
    out = gdf[["geometry"]].copy()
    out["COD"] = cods
    return out


# ---------------------------------------------------------------------------------------------
# Verificación contra HF_FUENTES_CN (SHA-256)

def verificar_cobertura(ruta: Path | str, fuente: dict) -> dict:
    """Todos los archivos registrados de la fuente deben estar junto a `ruta` con el mismo SHA-256."""
    ruta = Path(ruta)
    reg = fuente.get("archivos") or []
    if not reg:
        raise ProducirHSGError(f"cobertura {fuente['id']!r}: sin SHA-256 registrado en HF_FUENTES_CN; "
                               "no se puede verificar la capa")
    nombres = {Path(a["archivo"].replace("\\", "/")).name: a["sha256"] for a in reg}
    if ruta.name not in nombres:
        raise ProducirHSGError(f"cobertura {ruta.name!r} no es un archivo registrado de {fuente['id']!r}")
    out = {}
    for nombre, esperado in sorted(nombres.items()):
        p = ruta.parent / nombre
        if not p.is_file():
            raise ProducirHSGError(f"cobertura {fuente['id']!r}: falta {p}")
        sha = sha256_archivo(p)
        if sha != esperado:
            raise ProducirHSGError(f"cobertura {fuente['id']!r}: SHA-256 de {nombre} = {sha}, "
                                   f"registrado {esperado}")
        out[nombre] = sha
    return out


def verificar_suelo_gdb(gdb: Path | str, capa: str, fuente: dict) -> dict:
    """La GDB del POMCA se verifica con su MANIFIESTO_SHA256.csv (SHA-256 registrado en HF_FUENTES_CN)
    y los archivos de la tabla de `capa` (a<id>.*, id desde GDB_SystemCatalog) contra ese manifiesto."""
    import pyogrio

    gdb = Path(gdb)
    man = fuente.get("manifiesto") or {}
    ruta_man = gdb.parent / Path(str(man.get("archivo", "")).replace("\\", "/")).name
    if not man.get("sha256") or not ruta_man.is_file():
        raise ProducirHSGError(f"suelo {fuente['id']!r}: falta el manifiesto {ruta_man}")
    sha_man = sha256_archivo(ruta_man)
    if sha_man != man["sha256"]:
        raise ProducirHSGError(f"suelo {fuente['id']!r}: SHA-256 de {ruta_man.name} = {sha_man}, "
                               f"registrado {man['sha256']}")
    with open(ruta_man, encoding="utf-8-sig", newline="") as f:
        filas = {r["Archivo"].replace("/", "\\"): r["SHA256"].lower() for r in csv.DictReader(f)}
    cat = pyogrio.read_dataframe(str(gdb), layer="GDB_SystemCatalog", read_geometry=False,
                                 fid_as_index=True, LIST_ALL_TABLES="YES")
    fids = [int(i) for i, n in zip(cat.index, cat["Name"]) if n == capa]
    if len(fids) != 1:
        raise ProducirHSGError(f"{gdb}: la capa {capa!r} no está (o está repetida) en GDB_SystemCatalog")
    prefijo = f"a{fids[0]:08x}"
    archivos = sorted(p for p in gdb.iterdir() if p.name.lower().startswith(prefijo + "."))
    if not any(p.suffix == ".gdbtable" for p in archivos):
        raise ProducirHSGError(f"{gdb}: no se encontró {prefijo}.gdbtable de la capa {capa!r}")
    out = {}
    for p in archivos:
        clave = f"{gdb.name}\\{p.name}"
        if clave not in filas:
            raise ProducirHSGError(f"{clave}: no está en {ruta_man.name}")
        sha = sha256_archivo(p)
        if sha != filas[clave]:
            raise ProducirHSGError(f"{clave}: SHA-256 {sha} distinto del manifiesto {filas[clave]}")
        out[p.name] = sha
    return {"manifiesto": {"archivo": ruta_man.name, "sha256": sha_man}, "tabla_gdb": prefijo, "archivos": out}


# ---------------------------------------------------------------------------------------------
# Fuentes: admisibilidad y estado (decisiones 5, 7 y 14)

def fuente_cobertura(fuentes: dict, cobertura_id: str) -> dict:
    f = cc.fuente(fuentes, cobertura_id)
    if f["componente"] != "cobertura" or f["rol"] not in ("principal", "respaldo"):
        raise ProducirHSGError(f"fuente {cobertura_id!r} ({f['componente']}, {f['rol']}): solo la cobertura "
                               "principal o la de respaldo sirven para calcular el CN")
    if cobertura_id not in LECTORES:
        raise ProducirHSGError(f"cobertura {cobertura_id!r} sin lector ({', '.join(LECTORES)})")
    return f


def estado_cn(f_cob: dict) -> tuple[str, list[str]]:
    """Decisión 7: el CN hereda la condición de la cobertura."""
    if f_cob["admisible"]:
        return "admisible", []
    return "provisional", [f"cobertura {f_cob['id']!r} no admisible ({f_cob['estado']}): "
                           + "; ".join(f_cob["motivos_no_admisible"])
                           + ". El CN es provisional hasta registrar el documento de fuente de AMVA 2022-2023 "
                             "o de IDEAM Cobertura de la Tierra 2024 (decisión 7); el motor no lo usa por defecto"]


def contrastes(fuentes: dict) -> dict:
    """Criterios adicionales 8a-8d de C3-3. Mientras falten los datos quedan registrados como no disponibles."""
    hy = cc.fuente(fuentes, "suelo_hysogs250m")
    if hy["admisible"]:
        c8a = {"estado": "pendiente_de_calculo",
               "detalle": "HYSOGs250m ya es admisible en HF_FUENTES_CN: falta implementar el cruce (decisión 8a)"}
    else:
        c8a = {"estado": "no_disponible",
               "detalle": "HYSOGs250m no está en disco: " + "; ".join(hy["motivos_no_admisible"])}
    c8a.update(fuente="suelo_hysogs250m", pct_area_concordante=None, discrepancias_mas_de_un_grupo=[])
    return {
        "8a_hysogs250m": c8a,
        "8b_cn_pomca_hidrologia": {
            "estado": "no_disponible", "detalle": "documento no encontrado (componente de hidrología del POMCA "
            "Aburrá; no está en las carpetas SUELOS_*). Se registran la ruta y los valores, sin inventar",
            "ruta": None, "valores": None},
        "8c_arc_qp": {
            "estado": "no_disponible", "detalle": "la sensibilidad de Qp a ARC I/II/III se reporta en C4; "
            "ARC II es el valor de diseño", "arc_diseno": "II", "qp_por_arc": None},
        "8d_cn_siata_amva": {
            "estado": "no_disponible", "detalle": "capa con CN no disponible: el campo CN del producto SIATA-AMVA "
            "(Coberturas_con_suelos / Calculo_CN) fue borrado en Coberturas_2022_2023. Se registra sin adoptarlo "
            "cuando SIATA-AMVA entregue la capa", "cn_ponderado": None},
    }


# ---------------------------------------------------------------------------------------------
# Cruce y CN

def _recortar(gdf, cu, cols):
    s = gdf[gdf.intersects(cu)][list(cols) + ["geometry"]].copy()
    s["geometry"] = s.geometry.intersection(cu)
    return s[~s.geometry.is_empty].reset_index(drop=True)


def cruzar(cuenca_geom, cobertura, suelo, tabla: dict) -> dict:
    """Cruce cobertura (COD) × suelo dentro de la cuenca. Devuelve las piezas agregadas por
    (código N3, unidad, taxonomía), el suelo recortado con su unidad y las coberturas en %."""
    import geopandas as gpd
    import shapely

    A = cuenca_geom.area
    if A <= 0:
        raise ProducirHSGError("cuenca de área nula")
    su = _recortar(suelo, cuenca_geom, COLUMNAS_SUELO)
    suelo_cubre = shapely.union_all(su.geometry.values).area / A * 100 if len(su) else 0.0
    if suelo_cubre == 0:
        raise ProducirHSGError("cuenca fuera de la cobertura del POMCA (capa Suelo): 0 % cubierto. El IGAC "
                               "1:100.000 solo entra con la descarga oficial, que no está en disco (decisiones 5 y 14)")
    if suelo_cubre < MIN_CUBRE_PCT:
        raise ProducirHSGError(f"cuenca parcialmente fuera de la cobertura del POMCA: {suelo_cubre:.2f} % cubierto "
                               f"(mínimo {MIN_CUBRE_PCT:.0f} %; decisiones 5 y 14)")
    cob = _recortar(cobertura, cuenca_geom, ["COD"])
    cob_cubre = shapely.union_all(cob.geometry.values).area / A * 100 if len(cob) else 0.0
    if cob_cubre < MIN_CUBRE_PCT:
        raise ProducirHSGError(f"cuenca fuera de la capa de cobertura: {cob_cubre:.2f} % cubierto "
                               f"(mínimo {MIN_CUBRE_PCT:.0f} %)")
    unidades = []
    for s, o, t, c in zip(su.SIMB_U_CAR, su.OBSERV, su.RES_TAX_UC, su.CARACT_SUE):
        uni = hu.unidad_de_poligono(tabla, s, o, t)
        hu.ficha_unidad(tabla, uni)                  # unidad sin HSG → error que la nombra
        hu.verificar_atributos(tabla, uni, t, c)
        unidades.append(uni)
    su["UNI"] = unidades
    su["_id"] = range(len(su))
    x = gpd.overlay(cob, su[["_id", "geometry"]], how="intersection", keep_geom_type=True)
    if x.empty:
        raise ProducirHSGError("el cruce cobertura × suelo dentro de la cuenca está vacío")
    piezas: dict[tuple, list[float]] = {}
    for cod, i, a in zip(x.COD, x._id, x.geometry.area):
        k = (cod, su.UNI.iat[i], _txt(su.RES_TAX_UC.iat[i]))
        piezas.setdefault(k, []).append(float(a))
    cob_pct: dict[str, list[float]] = {}
    for cod, a in zip(cob.COD, cob.geometry.area):
        cob_pct.setdefault(cod, []).append(float(a))
    cruce = math.fsum(math.fsum(v) for v in piezas.values())
    return {
        "area_m2": float(A),
        "suelo_cubre_pct": float(suelo_cubre), "cobertura_cubre_pct": float(cob_cubre),
        "cruce_cubre_pct": float(cruce / A * 100),
        "piezas": [{"cod": k[0], "unidad": k[1], "res_tax_uc": k[2], "area_m2": math.fsum(v)}
                   for k, v in sorted(piezas.items())],
        "cobertura_pct_cuenca": {c: math.fsum(v) / A * 100 for c, v in sorted(cob_pct.items())},
        "suelo": su,
    }


def calcular_cn(piezas: list[dict], tabla: dict, cat: dict, mapeo: dict, escenario: dict | None = None,
                modo_mosaico: str = "base", equivalencias_sens=()) -> dict:
    """CN = Σ Aᵢ · Σ_f w_f · Σ_g p_g · CN(f, g) / Σ Aᵢ (AMC II), sin mezcla con 98. Sin redondeo."""
    tot = area = 0.0
    hsg: dict[str, float] = {}
    adv = set()
    terminos = []
    for p in piezas:
        a = p["area_m2"]
        d, m = hu.distribucion(tabla, p["unidad"], p["res_tax_uc"], escenario)
        if m:
            adv.add(m)
        w = mc.pesos(mapeo, cat, p["cod"], modo_mosaico, equivalencias_sens)
        cn = math.fsum(wf * math.fsum(pg * cc.cn(cat, f, g) for g, pg in d.items()) for f, wf in w.items())
        terminos.append(cn * a)
        area += a
        for g, pg in d.items():
            hsg[g] = hsg.get(g, 0.0) + pg * a
    if area <= 0:
        raise ProducirHSGError("área cruzada nula")
    tot = math.fsum(terminos)
    return {"cn": tot / area, "area_m2": area,
            "hsg_pct": {g: v / area * 100 for g, v in sorted(hsg.items())}, "advertencias": sorted(adv)}


def resumen_unidades(piezas: list[dict], tabla: dict) -> list[dict]:
    areas: dict[str, float] = {}
    for p in piezas:
        areas[p["unidad"]] = areas.get(p["unidad"], 0.0) + p["area_m2"]
    tot = math.fsum(areas.values())
    out = []
    for uni, a in sorted(areas.items(), key=lambda kv: (-kv[1], kv[0])):
        x = hu.ficha_unidad(tabla, uni)
        out.append({"unidad": uni, "grupo": x["grupo"], "regla": x["regla"], "decisiones": x["decisiones"],
                    "dudoso": bool(x.get("dudoso", False)), "sensibilidad": x["sensibilidad"],
                    "pct_area_cruzada": _r(a / tot * 100)})
    return out


def sensibilidades(piezas, tabla, cat, mapeo, cn_base: float) -> list[dict]:
    out = []
    for eid, e in tabla["escenarios"].items():
        cn = calcular_cn(piezas, tabla, cat, mapeo, e["cambios"])["cn"]
        out.append({"id": eid, "tipo": "suelo", "decision": e["decision"], "descripcion": e["descripcion"],
                    "cn": _r(cn), "delta": _r(cn - cn_base)})
    for eid, e in SENS_COBERTURA.items():
        cn = calcular_cn(piezas, tabla, cat, mapeo, None, e["modo"], e["equivalencias"])["cn"]
        out.append({"id": eid, "tipo": "cobertura", "decision": e["decision"], "descripcion": e["descripcion"],
                    "cn": _r(cn), "delta": _r(cn - cn_base)})
    return out


def calcular(cuenca_geom, cobertura, suelo, tabla: dict, cat: dict, mapeo: dict) -> dict:
    """Núcleo sin E/S: cruce, CN base, distribución de grupos, unidades, sensibilidades y advertencias."""
    x = cruzar(cuenca_geom, cobertura, suelo, tabla)
    base = calcular_cn(x["piezas"], tabla, cat, mapeo)
    cn_base = base["cn"]
    adv = list(base["advertencias"])
    if x["cruce_cubre_pct"] < 100 - 1e-9:
        adv.append(f"el cruce cobertura × suelo cubre el {x['cruce_cubre_pct']:.2f} % de la cuenca; "
                   "el borde sin capa queda fuera del denominador")
    return {
        "area_km2": _r(x["area_m2"] / 1e6, 4),
        "cobertura_cubre_pct": _r(x["cobertura_cubre_pct"]), "suelo_cubre_pct": _r(x["suelo_cubre_pct"]),
        "cruce_cubre_pct": _r(x["cruce_cubre_pct"]),
        "cn": _r(cn_base), "cn_4d": _r(cn_base, 4),
        "hsg_pct_area_cruzada": {g: _r(v) for g, v in base["hsg_pct"].items()},
        "unidades_suelo": resumen_unidades(x["piezas"], tabla),
        "cobertura_pct_cuenca": {c: {"nombre": mapeo["clases"][c]["nombre"], "pct": _r(v)}
                                 for c, v in x["cobertura_pct_cuenca"].items()},
        "sensibilidades": sensibilidades(x["piezas"], tabla, cat, mapeo, cn_base),
        "advertencias": adv,
        "_piezas": x["piezas"], "_suelo": x["suelo"],
    }


# ---------------------------------------------------------------------------------------------
# Productor (E/S)

def ruta_suelo_por_defecto() -> Path:
    raiz = os.environ.get("HIDROFLOW_DATA_ROOT")
    if not raiz:
        raise ProducirHSGError("falta --suelo o la variable HIDROFLOW_DATA_ROOT (ruta de 01_DEM_HIDRO)")
    return Path(raiz) / GDB_POMCA


def ruta_cobertura_por_defecto(f_cob: dict) -> Path:
    shp = [a["archivo"] for a in f_cob.get("archivos") or [] if a["archivo"].lower().endswith(".shp")]
    if len(shp) != 1:
        raise ProducirHSGError(f"cobertura {f_cob['id']!r}: sin .shp registrado; pasar --cobertura")
    return Path(shp[0])


def producir(cuenca: Path | str, *, cobertura: Path | str | None = None,
             cobertura_id: str = "cobertura_amva_2022_2023", suelo: Path | str | None = None,
             capa_suelo: str = CAPA_SUELO, verificar_sha: bool = True,
             tabla: dict | None = None, cat: dict | None = None, mapeo: dict | None = None,
             fuentes: dict | None = None, devolver_piezas: bool = False) -> tuple:
    """Devuelve (resultado para hsg_cn.json, GeoDataFrame del suelo recortado con su HSG) y, con
    `devolver_piezas` (C3-4, producir_cn), además las piezas del cruce. hsg_cn.json no cambia."""
    cat = cat if cat is not None else cc.cargar_catalogo()
    mapeo = mapeo if mapeo is not None else mc.cargar_mapeo(cat=cat)
    tabla = tabla if tabla is not None else hu.cargar_tabla()
    fuentes = fuentes if fuentes is not None else cc.cargar_fuentes()
    f_cob = fuente_cobertura(fuentes, cobertura_id)
    try:
        f_su = cc.exigir_admisible(fuentes, tabla["fuente_suelo"]["id"])
    except cc.FuentesCNError as e:
        raise ProducirHSGError(f"fuente de suelo no admisible: {e}") from None
    cuenca = Path(cuenca)
    suelo = Path(suelo) if suelo else ruta_suelo_por_defecto()
    cobertura = Path(cobertura) if cobertura else ruta_cobertura_por_defecto(f_cob)
    sha_cob = verificar_cobertura(cobertura, f_cob) if verificar_sha else None
    sha_su = verificar_suelo_gdb(suelo, capa_suelo, f_su) if verificar_sha else None

    cu = leer_cuenca(cuenca)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        su = leer_suelo(suelo, cu, capa_suelo)
        cob = leer_cobertura(cobertura, LECTORES[cobertura_id], mapeo, cu)
        r = calcular(cu, cob, su, tabla, cat, mapeo)
    estado, motivos = estado_cn(f_cob)
    adv = list(motivos)
    if f_su.get("condiciones"):
        adv.append(f"suelo {f_su['id']!r} admisible con condiciones: " + " · ".join(f_su["condiciones"]))
    adv += r["advertencias"]
    suelo_poligonos = r.pop("_suelo")
    piezas = r.pop("_piezas")
    resultado = {
        "producto": "HF_HSG_CN_CUENCA",
        "unidad": UNIDAD,
        "version_modulo": VERSION,
        "estado": estado,
        "motivo_estado": motivos,
        "uso_motor": ("conectado al motor vía hf_geo.producir_cn → cn.json (hidroflow_cli.py run --cn-c3, "
                      "hf_hydro_cli.cjs --cn-json; C3-4/C3-5). Un CN provisional no se usa por defecto: solo con "
                      "--aceptar-cn-provisional (decisión 7); deja de ser provisional con la decisión 31"),
        "cuenca": {"archivo": cuenca.name, "sha256": sha256_archivo(cuenca), "area_km2": r.pop("area_km2")},
        "condicion_humedad": "AMC II",
        "metodo": "CN = Σ Aᵢ · Σ_f w_f · Σ_g p_g · CN(f, g) / Σ Aᵢ sobre cobertura ∩ suelo ∩ cuenca (EPSG:32618)",
        "regla_impermeable": "sin mezcla con CN 98: el % impermeable ya está en las filas urbanas de TR-55 (§6)",
        "fuentes": {
            "cobertura": {"id": f_cob["id"], "rol": f_cob["rol"], "estado": f_cob["estado"],
                          "admisible": f_cob["admisible"], "archivo": cobertura.name, "sha256": sha_cob},
            "suelo": {"id": f_su["id"], "rol": f_su["rol"], "estado": f_su["estado"], "admisible": True,
                      "etiqueta": f"POMCA {f_su['escala_o_resolucion']}", "capa": capa_suelo,
                      "campos_leidos": list(COLUMNAS_SUELO), "campos_no_leidos": ["CL_HIDROL"], "sha256": sha_su},
        },
        "tablas": {t["identificador"]: {"version": t["version"], "sha256_contenido": t["sha256_contenido"]}
                   for t in (cat, mapeo, tabla)},
        **r,
        "advertencias": adv,
        "contrastes": contrastes(fuentes),
    }
    if devolver_piezas:
        return resultado, suelo_poligonos, piezas
    return resultado, suelo_poligonos


def geojson_hsg(suelo, tabla: dict) -> str:
    """Salida espacial: polígonos del suelo recortados a la cuenca con su unidad y HSG (EPSG:32618)."""
    feats = []
    for uni, g in zip(suelo.UNI, suelo.geometry):
        x = hu.ficha_unidad(tabla, uni)
        feats.append({"type": "Feature",
                      "properties": {"unidad": uni, "grupo": x["grupo"], "regla": x["regla"],
                                     "dudoso": bool(x.get("dudoso", False)), "area_m2": _r(g.area)},
                      "geometry": g.__geo_interface__})
    fc = {"type": "FeatureCollection", "name": "hsg_cuenca",
          "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32618"}}, "features": feats}
    return json.dumps(fc, ensure_ascii=False)


def escribir(resultado: dict, suelo, tabla: dict, out: Path | str) -> dict[str, str]:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    gj = out / "hsg_cuenca.geojson"
    # newline="\n": mismos bytes (y SHA-256) en Windows y en Linux.
    gj.write_text(geojson_hsg(suelo, tabla) + "\n", encoding="utf-8", newline="\n")
    resultado = dict(resultado, salida_espacial={"archivo": gj.name, "sha256": sha256_archivo(gj)})
    js = out / "hsg_cn.json"
    js.write_text(json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return {js.name: sha256_archivo(js), gj.name: sha256_archivo(gj)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m hf_geo.producir_hsg", description=__doc__.splitlines()[0])
    p.add_argument("--cuenca", required=True, help="cuenca.geojson de HF-GEO")
    p.add_argument("--out", required=True, help="carpeta de salida (fuera de las fuentes)")
    p.add_argument("--cobertura", help="capa de cobertura (por defecto, la registrada en HF_FUENTES_CN)")
    p.add_argument("--cobertura-id", default="cobertura_amva_2022_2023", choices=sorted(LECTORES))
    p.add_argument("--suelo", help="GDB del POMCA (por defecto $HIDROFLOW_DATA_ROOT/" + GDB_POMCA.as_posix() + ")")
    a = p.parse_args(argv)
    try:
        tabla = hu.cargar_tabla()
        res, su = producir(a.cuenca, cobertura=a.cobertura, cobertura_id=a.cobertura_id, suelo=a.suelo, tabla=tabla)
        shas = escribir(res, su, tabla, a.out)
    except (ProducirHSGError, hu.HSGUCSError, mc.MapeoCorineError, cc.CatalogoCNError, cc.FuentesCNError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{res['cuenca']['archivo']} ({res['cuenca']['area_km2']} km²): CN {res['cn']} [{res['estado']}] · "
          f"HSG {res['hsg_pct_area_cruzada']} · cruce {res['cruce_cubre_pct']} %")
    for s in res["sensibilidades"]:
        print(f"  {s['id']:28s} {s['cn']:6.2f} ({s['delta']:+.2f})")
    for m in res["advertencias"]:
        print(f"  ! {m}")
    for n, h in shas.items():
        print(f"  {n} sha256 {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
