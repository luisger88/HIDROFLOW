"""M03: Flow Accumulation."""

import os
import time
from hf_geo.wbt_runner import obtener_wbt


def ejecutar(ruta_flowdir: str, dir_temp: str) -> tuple[str, float]:
    t0 = time.perf_counter()
    wbt = obtener_wbt(dir_temp)
    salida = os.path.join(dir_temp, 'flowacc.tif')
    wbt.d8_flow_accumulation(
        i=ruta_flowdir, output=salida, out_type='cells', pntr=True,
    )
    duracion = time.perf_counter() - t0
    return salida, duracion
