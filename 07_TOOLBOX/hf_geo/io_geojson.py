"""Exportacion de raster a GeoJSON via Rasterio + Shapely + GeoPandas."""

import os
import numpy as np
import geopandas as gpd
import rasterio
from rasterio import features
from shapely.geometry import shape, LineString, MultiLineString, Polygon


def raster_a_geojson(
    ruta_raster: str, ruta_salida: str, src_crs: str = None, dst_crs: str = 'EPSG:4326',
) -> str:
    """Convierte un raster binario a GeoJSON de poligonos o lineas."""
    with rasterio.open(ruta_raster) as src:
        arr = src.read(1)
        transform = src.transform
        crs_orig = src_crs or src.crs

    mask = arr > 0
    if not mask.any():
        raise ValueError('Raster vacio: sin pixeles validos')

    shapes = list(features.shapes(arr.astype(np.int32), mask=mask, transform=transform))
    geoms = [shape(s) for s, _ in shapes]

    gdf = gpd.GeoDataFrame({'id': range(len(geoms))}, geometry=geoms, crs=crs_orig)
    if dst_crs and str(crs_orig).upper() != str(dst_crs).upper():
        gdf = gdf.to_crs(dst_crs)

    os.makedirs(os.path.dirname(ruta_salida), exist_ok=True)
    gdf.to_file(ruta_salida, driver='GeoJSON')
    return ruta_salida


def raster_linea_a_geojson(
    ruta_raster: str, ruta_salida: str, src_crs: str = None, dst_crs: str = 'EPSG:4326',
) -> str:
    """Convierte un raster de linea (ej. longest flowpath) a GeoJSON LineString."""
    with rasterio.open(ruta_raster) as src:
        arr = src.read(1)
        transform = src.transform
        crs_orig = src_crs or src.crs

    mask = arr > 0
    if not mask.any():
        raise ValueError('Raster vacio: sin pixeles validos')

    shapes = list(features.shapes(arr.astype(np.int32), mask=mask, transform=transform))
    geoms = [shape(s) for s, _ in shapes]

    lineas = []
    for g in geoms:
        if g.geom_type == 'LineString':
            lineas.append(g)
        elif g.geom_type == 'Polygon':
            lineas.append(g.boundary)
        elif g.geom_type == 'MultiPolygon':
            for p in g.geoms:
                lineas.append(p.boundary)

    if not lineas:
        raise ValueError('No se encontraron lineas')

    merged = lineas[0] if len(lineas) == 1 else MultiLineString(lineas)
    gdf = gpd.GeoDataFrame({'id': [1]}, geometry=[merged], crs=crs_orig)

    if dst_crs and str(crs_orig).upper() != str(dst_crs).upper():
        gdf = gdf.to_crs(dst_crs)

    os.makedirs(os.path.dirname(ruta_salida), exist_ok=True)
    gdf.to_file(ruta_salida, driver='GeoJSON')
    return ruta_salida


def longitud_geometria_km(ruta_geojson: str) -> float:
    """Calcula la longitud en km de una geometria en un GeoJSON."""
    gdf = gpd.read_file(ruta_geojson)
    if gdf.crs and not gdf.crs.is_geographic:
        return gdf.geometry.length.sum() / 1000.0
    gdf_proj = gdf.to_crs('EPSG:32618')
    return gdf_proj.geometry.length.sum() / 1000.0
