"""M04: Snap Pour Point — ajusta la coordenada al pixel de max acumulacion.

HF-OUTLET-ADOPT-001: si el caso tiene un DRENAJE ADOPTADO (outlet_adoptado.shp),
se usa su geometría como pour point de referencia en lugar del lon/lat del usuario,
de modo que la cuenca resultante sea la de la quebrada local adoptada.
"""

import os
import time
import numpy as np
import geopandas as gpd
from shapely.geometry import Point
import rasterio
from rasterio.warp import transform
from hf_geo.wbt_runner import obtener_wbt


def _lonlat_a_xy(lon: float, lat: float, crs_destino) -> tuple[float, float]:
    """Convierte WGS84(lon,lat) a las coordenadas del CRS destino."""
    if 'EPSG:4326' in str(crs_destino) or 'WGS 84' in str(crs_destino):
        return lon, lat
    xs, ys = transform('EPSG:4326', crs_destino, [lon], [lat])
    return xs[0], ys[0]


def _buscar_outlet_adoptado(dir_salida: str) -> tuple[float, float] | None:
    """Si el caso tiene drenaje adoptado, devuelve (lon, lat) WGS84 del outlet."""
    if not dir_salida or not os.path.isdir(dir_salida):
        return None
    shp = os.path.join(dir_salida, 'outlet_adoptado.shp')
    jsn = os.path.join(dir_salida, 'drenaje_adoptado.json')
    if os.path.exists(shp):
        try:
            g = gpd.read_file(shp)
            if len(g) and g.geometry.iloc[0] is not None:
                pt = g.geometry.iloc[0]
                p4326 = gpd.GeoSeries([Point(pt.x, pt.y)], crs=g.crs).to_crs('EPSG:4326').iloc[0]
                return (float(p4326.x), float(p4326.y))
        except Exception:
            pass
    if os.path.exists(jsn):
        try:
            import json
            m = json.load(open(jsn, encoding='utf-8'))
            ow = m.get('outlet_wgs84')
            if ow and len(ow) == 2:
                return (float(ow[0]), float(ow[1]))
        except Exception:
            pass
    return None


def ejecutar(
    ruta_flowacc: str, dir_temp: str, lon: float, lat: float,
    dir_salida: str = None,
) -> tuple[str, int, int, float]:
    t0 = time.perf_counter()
    wbt = obtener_wbt(dir_temp)

    with rasterio.open(ruta_flowacc) as src:
        crs = src.crs
        transform_affine = src.transform
        shape = src.shape

    # HF-OUTLET-ADOPT-001: priorizar el drenaje adoptado como referencia de outlet
    lon_uso, lat_uso = lon, lat
    snap_dist = 200
    adoptado = _buscar_outlet_adoptado(dir_salida)
    if adoptado is not None:
        lon_uso, lat_uso = adoptado
        # El punto adoptado ya está sobre la quebrada local; snap corto para no saltar al río
        snap_dist = 30

    x, y = _lonlat_a_xy(lon_uso, lat_uso, crs)

    gdf = gpd.GeoDataFrame(
        {'id': [1]},
        geometry=[Point(x, y)],
        crs=crs,
    )
    ruta_punto_shp = os.path.join(dir_temp, 'pour_point.shp')
    gdf.to_file(ruta_punto_shp)

    ruta_snapped_shp = os.path.join(dir_temp, 'snapped.shp')
    wbt.snap_pour_points(
        pour_pts=ruta_punto_shp,
        flow_accum=ruta_flowacc,
        output=ruta_snapped_shp,
        snap_dist=snap_dist,
    )

    gdf_snap = gpd.read_file(ruta_snapped_shp)
    punto = gdf_snap.geometry.iloc[0]
    x_snap, y_snap = punto.x, punto.y

    row, col = rasterio.transform.rowcol(transform_affine, x_snap, y_snap)
    row = max(0, min(int(row), shape[0] - 1))
    col = max(0, min(int(col), shape[1] - 1))

    duracion = time.perf_counter() - t0
    return ruta_snapped_shp, row, col, duracion
