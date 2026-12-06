"""M05: Watershed — delimitacion de cuenca desde el punto de salida."""

import os
import time
import numpy as np
from hf_geo.wbt_runner import obtener_wbt
from hf_geo.io_raster import leer_raster_con_meta


def ejecutar(
    ruta_flowdir: str, ruta_snapped_shp: str, dir_temp: str
) -> tuple[str, int, float]:
    t0 = time.perf_counter()
    wbt = obtener_wbt(dir_temp)
    salida = os.path.join(dir_temp, 'cuenca.tif')
    wbt.watershed(d8_pntr=ruta_flowdir, pour_pts=ruta_snapped_shp, output=salida)

    arr, _ = leer_raster_con_meta(salida)
    n_pixeles = int(np.sum(arr > 0))
    duracion = time.perf_counter() - t0
    return salida, n_pixeles, duracion
