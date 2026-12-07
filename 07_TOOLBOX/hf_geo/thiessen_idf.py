"""thiessen_idf.py — Pesos de Thiessen de la red IDF oficial sobre la cuenca (R4-C2b-2).

Criterio C2 (docs/hidrologia/R4_CRITERIOS_HIDROLOGICOS.md):
  i(D,T) = Σ w_k · i_k(D,T),  w_k = área de la cuenca en el polígono k / área ponderada.

Método (metadatos `dominio_thiessen` de HF_IDF_RED_EPM_2024.json):
  1. Estaciones admisibles de la red, en EPSG:32618 (coordenadas del propio JSON).
  2. Dominio = casco convexo de las estaciones + margen (5000 m).
  3. Polígonos de Thiessen (Voronoi) recortados al dominio.
  4. Intersección con la cuenca (geojson/cuenca.geojson, reproyectada a EPSG:32618).
  5. w_k = A(cuenca ∩ polígono k) / A(cuenca ∩ dominio)  →  Σ w_k = 1.
  6. Fracción fuera = A(cuenca − dominio) / A(cuenca):
       > 0          → advertencia con el porcentaje;
       > umbral     → error (umbral_error_fraccion_fuera, 0,10).

No usa ninguna estación por defecto: si la cuenca no cae en el dominio, error.

Uso:
  python -m hf_geo.thiessen_idf --cuenca <hf_geo>/geojson/cuenca.geojson
                                --red 07_TOOLBOX/datos_gobernados/HF_IDF_RED_EPM_2024.json
                                --salida <hf_geo>/pesos_idf.json
Código de salida: 0 ok (con o sin advertencias) · 3 fracción fuera > umbral · 2 entrada inválida.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import pyproj
import shapely
from shapely.geometry import MultiPoint, Point, mapping, shape
from shapely.ops import transform as sh_transform, unary_union, voronoi_diagram

CRS_TRABAJO = "EPSG:32618"
# Tolerancia numérica para "fuera del dominio": evita advertir por astillas de
# redondeo de GEOS (1e-9 de la cuenca ≈ 0,05 m² en 50 km²).
TOL_FRACCION = 1e-9

RX_METODO = re.compile(r"^casco convexo (?P<n>\d+) estaciones (?P<crs>EPSG:\d+) \+ (?P<m>\d+(?:\.\d+)?) m$")


class ThiessenError(RuntimeError):
    pass


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def leer_red(ruta_red: Path) -> dict:
    doc = json.loads(ruta_red.read_text(encoding="utf-8"))
    fechas = doc.get("fecha_curvas") or []
    if doc.get("identificador") != "HF_IDF_RED_EPM_2024" or len(fechas) != 1:
        raise ThiessenError(f"{ruta_red}: no es la red HF_IDF_RED_EPM_2024 con una sola fecha de curva")
    dom = doc.get("dominio_thiessen") or {}
    m = RX_METODO.match(str(dom.get("método", "")))
    umbral = dom.get("umbral_error_fraccion_fuera")
    if not m or m.group("crs") != CRS_TRABAJO or not isinstance(umbral, (int, float)):
        raise ThiessenError(f"{ruta_red}: dominio_thiessen no reconocido: {dom!r}")
    estaciones = sorted(
        ({"codigo": e["codigo"], "nombre": e["nombre_curva"],
          "x": float(e["coordenadas"]["epsg_32618"]["x"]), "y": float(e["coordenadas"]["epsg_32618"]["y"])}
         for e in doc["estaciones"] if e.get("admisible") is True),
        key=lambda e: e["codigo"])
    if len(estaciones) != int(m.group("n")):
        raise ThiessenError(f"{ruta_red}: el dominio declara {m.group('n')} estaciones y hay "
                            f"{len(estaciones)} admisibles; actualizar dominio_thiessen.")
    return {
        "nombre": f"EPM {fechas[0]}",
        "archivo": ruta_red.name,
        "sha256": _sha256(ruta_red),
        "metodo_dominio": dom["método"],
        "margen_m": float(m.group("m")),
        "umbral": float(umbral),
        "estaciones": estaciones,
    }


def leer_cuenca(ruta_cuenca: Path):
    """Une los polígonos de cuenca.geojson y los lleva a EPSG:32618."""
    gj = json.loads(ruta_cuenca.read_text(encoding="utf-8"))
    crs_nombre = ((gj.get("crs") or {}).get("properties") or {}).get("name", "OGC:CRS84")
    origen = pyproj.CRS.from_user_input(crs_nombre)
    geoms = [shape(f["geometry"]) for f in gj.get("features", []) if f.get("geometry")]
    if not geoms:
        raise ThiessenError(f"{ruta_cuenca}: sin geometrías")
    cuenca = unary_union(geoms)
    a_utm = pyproj.Transformer.from_crs(origen, CRS_TRABAJO, always_xy=True).transform
    cuenca_utm = shapely.make_valid(sh_transform(a_utm, cuenca))
    if cuenca_utm.is_empty or cuenca_utm.area <= 0:
        raise ThiessenError(f"{ruta_cuenca}: cuenca vacía o de área nula")
    return cuenca_utm, origen.to_string()


def calcular_pesos(ruta_cuenca: Path, ruta_red: Path) -> dict:
    red = leer_red(ruta_red)
    cuenca, crs_cuenca = leer_cuenca(ruta_cuenca)

    puntos = MultiPoint([(e["x"], e["y"]) for e in red["estaciones"]])
    dominio = puntos.convex_hull.buffer(red["margen_m"])
    celdas = voronoi_diagram(puntos, envelope=dominio)
    poligonos = {}
    for e in red["estaciones"]:
        p = Point(e["x"], e["y"])
        dueno = [c for c in celdas.geoms if c.contains(p)]
        if len(dueno) != 1:
            raise ThiessenError(f"Voronoi: la estación {e['codigo']} no queda en una única celda")
        poligonos[e["codigo"]] = dueno[0].intersection(dominio)

    a_cuenca = cuenca.area
    dentro = cuenca.intersection(dominio)
    a_dentro = dentro.area
    fraccion_fuera = max(0.0, (a_cuenca - a_dentro) / a_cuenca)

    # Estación admisible más cercana al centroide de la cuenca (solo informativa:
    # se cita en el mensaje de error; no se adopta).
    centroide = cuenca.centroid
    cercana = min(red["estaciones"], key=lambda e: (centroide.distance(Point(e["x"], e["y"])), e["codigo"]))
    dist_cercana_km = centroide.distance(Point(cercana["x"], cercana["y"])) / 1000

    advertencias, errores = [], []
    if fraccion_fuera > red["umbral"]:
        errores.append(f"La cuenca queda {fraccion_fuera * 100:.2f} % fuera del dominio de la red IDF "
                       f"({red['metodo_dominio']}); el máximo es {red['umbral'] * 100:.0f} %. "
                       f"Estación admisible más cercana al centroide de la cuenca: {cercana['nombre']} "
                       f"({cercana['codigo']}, {dist_cercana_km:.1f} km). "
                       "Para continuar, imponga una estación con --estacion <nombre> (queda registrada como "
                       "decisión del usuario fuera de la cobertura de la red).")
    elif fraccion_fuera > TOL_FRACCION:
        advertencias.append(f"La cuenca queda {fraccion_fuera * 100:.2f} % fuera del dominio de la red IDF "
                            f"({red['metodo_dominio']}); esa parte se pondera con las estaciones del borde.")
    if a_dentro <= 0:
        errores.append("La cuenca no interseca el dominio de la red IDF.")

    estaciones = []
    if a_dentro > 0:
        for e in red["estaciones"]:
            a_k = cuenca.intersection(poligonos[e["codigo"]]).area
            if a_k > 0:
                estaciones.append({"codigo": e["codigo"], "nombre": e["nombre"], "area_km2": a_k / 1e6,
                                   "_geom": cuenca.intersection(poligonos[e["codigo"]])})
        suma = sum(x["area_km2"] for x in estaciones)
        for x in estaciones:
            x["peso"] = x["area_km2"] / suma
        estaciones.sort(key=lambda x: (-x["peso"], x["codigo"]))

    return {
        "metodo": "thiessen",
        "estado": "error" if errores else "ok",
        "red": {"nombre": red["nombre"], "archivo": red["archivo"], "sha256": red["sha256"]},
        "dominio": {"metodo": red["metodo_dominio"], "crs": CRS_TRABAJO, "margen_m": red["margen_m"],
                    "umbral_error_fraccion_fuera": red["umbral"], "area_km2": dominio.area / 1e6},
        "cuenca": {"crs_origen": crs_cuenca, "area_km2": a_cuenca / 1e6, "area_en_dominio_km2": a_dentro / 1e6},
        "fraccion_fuera_dominio": fraccion_fuera,
        "estacion_mas_cercana_centroide": {"codigo": cercana["codigo"], "nombre": cercana["nombre"],
                                           "distancia_km": dist_cercana_km},
        "estaciones": estaciones,
        "advertencias": advertencias,
        "errores": errores,
        "versiones": {"shapely": shapely.__version__, "geos": ".".join(map(str, shapely.geos_version)),
                      "pyproj": pyproj.__version__, "proj": pyproj.proj_version_str},
    }


def escribir(resultado: dict, ruta_salida: Path, ruta_geojson: Path | None = None) -> None:
    """pesos_idf.json (sin geometrías) y, opcionalmente, los polígonos ponderados en WGS84."""
    limpio = dict(resultado)
    limpio["estaciones"] = [{k: v for k, v in x.items() if k != "_geom"} for x in resultado["estaciones"]]
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text(json.dumps(limpio, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if ruta_geojson is not None and resultado["estaciones"]:
        a_wgs = pyproj.Transformer.from_crs(CRS_TRABAJO, "EPSG:4326", always_xy=True).transform
        feats = [{"type": "Feature",
                  "properties": {"codigo": x["codigo"], "nombre": x["nombre"],
                                 "peso": x["peso"], "area_km2": x["area_km2"]},
                  "geometry": mapping(sh_transform(a_wgs, x["_geom"]))}
                 for x in resultado["estaciones"]]
        ruta_geojson.parent.mkdir(parents=True, exist_ok=True)
        ruta_geojson.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False),
                                encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pesos de Thiessen de la red IDF sobre la cuenca (R4-C2b-2)")
    ap.add_argument("--cuenca", required=True, type=Path)
    ap.add_argument("--red", required=True, type=Path)
    ap.add_argument("--salida", required=True, type=Path)
    ap.add_argument("--geojson", type=Path, default=None, help="Polígonos ponderados (WGS84), opcional")
    a = ap.parse_args(argv)
    try:
        r = calcular_pesos(a.cuenca, a.red)
    except (ThiessenError, OSError, ValueError, KeyError) as e:
        print(f"ERROR Thiessen: {e}", file=sys.stderr)
        return 2
    escribir(r, a.salida, a.geojson)
    for adv in r["advertencias"]:
        print(f"ADVERTENCIA IDF: {adv}")
    if r["errores"]:
        print("ERROR Thiessen: " + " ".join(r["errores"]), file=sys.stderr)
        return 3
    print("Thiessen: " + ", ".join(f"{x['nombre']} {x['peso']:.4f}" for x in r["estaciones"])
          + f" · fuera del dominio {r['fraccion_fuera_dominio'] * 100:.2f} %")
    return 0


if __name__ == "__main__":
    sys.exit(main())
