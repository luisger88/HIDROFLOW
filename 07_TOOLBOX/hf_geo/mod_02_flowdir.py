"""M02: Flow Direction D8."""

import os
import time
from hf_geo.wbt_runner import obtener_wbt


def ejecutar(ruta_fill: str, dir_temp: str) -> tuple[str, float]:
    t0 = time.perf_counter()
    wbt = obtener_wbt(dir_temp)
    salida = os.path.join(dir_temp, 'flowdir.tif')
    wbt.d8_pointer(dem=ruta_fill, output=salida)
    duracion = time.perf_counter() - t0
    return salida, duracion
