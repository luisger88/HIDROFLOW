"""M06: Red hidrografica + cauce principal + parametros geometricos."""

import os
import time
import numpy as np
import rasterio
from whitebox import WhiteboxTools

from hf_geo.wbt_runner import obtener_wbt
from hf_geo.io_raster import leer_raster_con_meta
from hf_geo.io_geojson import raster_a_geojson, raster_linea_a_geojson, longitud_geometria_km


def ejecutar(
    dir_temp: str,
    ruta_flowdir: str,
    ruta_flowacc: str,
    ruta_fill: str,
    ruta_snapped_shp: str,
    dir_salida: str,
    umbral_stream: int = 500,
) -> dict:
    """Extrae red hidrografica, cauce ppal, y calcula parametros geometricos."""
    t0 = time.perf_counter()
    wbt = obtener_wbt(dir_temp)

    resultados = {
        'archivos': {},
        'parametros': {},
        'duraciones': {},
        'errores': [],
    }

    def _guardar(key, fn):
        try:
            r, d = fn()
            resultados['archivos'][key] = r
            resultados['duraciones'][key] = round(d, 1)
            return r
        except Exception as e:
            resultados['errores'].append(f'{key}: {e}')
            raise

    # --- Stream network ---
    ruta_streams = os.path.join(dir_temp, 'streams.tif')
    t1 = time.perf_counter()
    wbt.extract_streams(
        flow_accum=ruta_flowacc,
        output=ruta_streams,
        threshold=umbral_stream,
    )
    resultados['duraciones']['extract_streams'] = round(time.perf_counter() - t1, 1)

    # --- Exportar GeoJSON (streamnet) ---
    # El cauce principal y los parametros geomorfologicos los produce
    # HF-GEO-CAP-001 (cap_geo.py) sin depender de longest_flowpath/lcp.shp.
    dir_geojson = os.path.join(dir_salida, 'geojson')
    os.makedirs(dir_geojson, exist_ok=True)

    t3 = time.perf_counter()
    ruta_geojson_streams = os.path.join(dir_geojson, 'streamnet.geojson')
    try:
        raster_a_geojson(ruta_streams, ruta_geojson_streams)
        resultados['archivos']['streamnet_geojson'] = ruta_geojson_streams
    except Exception as e:
        resultados['errores'].append(f'streamnet_geojson: {e}')
    resultados['duraciones']['geojson'] = round(time.perf_counter() - t3, 1)

    resultados['duracion_total_s'] = round(time.perf_counter() - t0, 1)
    resultados['ok'] = len(resultados['errores']) == 0
    return resultados
