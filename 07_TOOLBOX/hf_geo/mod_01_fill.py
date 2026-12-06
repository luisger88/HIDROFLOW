"""M01: Fill sinks (relleno de sumideros del DEM)."""

import os
import time
from hf_geo.wbt_runner import obtener_wbt


def ejecutar(ruta_dem: str, dir_temp: str) -> tuple[str, float]:
    """Ejecuta Fill depressions y devuelve (ruta_salida, duracion_seg)."""
    t0 = time.perf_counter()
    wbt = obtener_wbt(dir_temp)
    salida = os.path.join(dir_temp, 'fill.tif')
    wbt.fill_depressions(dem=ruta_dem, output=salida)
    duracion = time.perf_counter() - t0
    return salida, duracion
