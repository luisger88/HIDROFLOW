"""Lectura y escritura de GeoTIFF usando Rasterio."""

import os
import numpy as np
import rasterio
from rasterio.transform import rowcol, xy
from rasterio.warp import calculate_default_transform, reproject, Resampling


def leer_raster(ruta: str) -> tuple[np.ndarray, dict]:
    """Lee un GeoTIFF y devuelve (array 2D, perfil)."""
    with rasterio.open(ruta) as src:
        perfil = src.profile.copy()
        banda = src.read(1)
    return banda, perfil


def leer_raster_con_meta(ruta: str) -> tuple[np.ndarray, dict]:
    """Lee un GeoTIFF y devuelve (array, metadata dict)."""
    with rasterio.open(ruta) as src:
        arr = src.read(1)
        meta = {
            'crs': str(src.crs),
            'transform': src.transform,
            'shape': src.shape,
            'bounds': src.bounds,
            'res': src.res,
            'nodata': src.nodata,
            'profile': src.profile.copy(),
        }
    return arr, meta


def escribir_raster(ruta: str, array: np.ndarray, perfil: dict) -> str:
    """Escribe un GeoTIFF con el perfil dado."""
    perfil['dtype'] = array.dtype.name
    if 'nodata' in perfil and perfil['nodata'] is None and array.dtype.kind == 'f':
        perfil.setdefault('nodata', -9999.0)
    with rasterio.open(ruta, 'w', **perfil) as dst:
        dst.write(array, 1)
    return ruta


def coords_a_pixel(meta: dict, lon: float, lat: float) -> tuple[int, int]:
    """Convierte (lon, lat) en WGS84 a (row, col) usando el CRS del raster."""
    crs_destino = meta['crs']
    if 'EPSG:4326' not in str(crs_destino) and 'WGS 84' not in str(crs_destino):
        from rasterio.warp import transform
        xs, ys = transform('EPSG:4326', crs_destino, [lon], [lat])
        x, y = xs[0], ys[0]
    else:
        x, y = lon, lat
    row, col = rowcol(meta['transform'], x, y)
    row = max(0, min(int(row), meta['shape'][0] - 1))
    col = max(0, min(int(col), meta['shape'][1] - 1))
    return row, col


def crear_raster_punto(meta: dict, row: int, col: int) -> tuple[np.ndarray, dict]:
    """Crea un raster binario con un solo pixel=1 en (row,col)."""
    arr = np.zeros(meta['shape'], dtype=np.int32)
    arr[row, col] = 1
    perfil = meta['profile'].copy()
    perfil['dtype'] = 'int32'
    perfil['nodata'] = -9999
    return arr, perfil


def recortar_a_bbox(ruta_in: str, ruta_out: str, bbox: tuple) -> str:
    """Recorta raster al bounding box (minx, miny, maxx, maxy)."""
    with rasterio.open(ruta_in) as src:
        window = src.window(*bbox)
        arr = src.read(1, window=window)
        transform = src.window_transform(window)
        perfil = src.profile.copy()
        perfil.update({
            'height': arr.shape[0],
            'width': arr.shape[1],
            'transform': transform,
        })
    with rasterio.open(ruta_out, 'w', **perfil) as dst:
        dst.write(arr, 1)
    return ruta_out


def reproyectar_a_wgs84(ruta_in: str, ruta_out: str) -> str:
    """Re-proyecta un GeoTIFF a EPSG:4326."""
    dst_crs = 'EPSG:4326'
    with rasterio.open(ruta_in) as src:
        transform, width, height = calculate_default_transform(
            src.crs, dst_crs, src.width, src.height, *src.bounds)
        kwargs = src.meta.copy()
        kwargs.update({
            'crs': dst_crs,
            'transform': transform,
            'width': width,
            'height': height,
        })
        with rasterio.open(ruta_out, 'w', **kwargs) as dst:
            for i in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, i),
                    destination=rasterio.band(dst, i),
                    src_transform=src.transform,
                    src_crs=src.crs,
                    dst_transform=transform,
                    dst_crs=dst_crs,
                    resampling=Resampling.nearest,
                )
    return ruta_out
