"""M10: Jerarquizacion fluvial — Strahler, Shreve, Hack, Rb."""

import os
import time
import numpy as np
from hf_geo.wbt_runner import obtener_wbt
from hf_geo.io_raster import leer_raster_con_meta
from hf_geo.io_geojson import raster_a_geojson


def ejecutar(
    dir_temp: str,
    ruta_flowdir: str,
    ruta_streams: str,
    dir_salida: str,
) -> dict:
    """Calcula orden Strahler, Shreve, Hack y relacion de bifurcacion."""
    t0 = time.perf_counter()
    wbt = obtener_wbt(dir_temp)
    resultados = {'archivos': {}, 'red': {}, 'errores': []}

    def _ejecutar_wbt(nombre, metodo, clave):
        ruta_out = os.path.join(dir_temp, f'{clave}.tif')
        try:
            metodo(d8_pntr=ruta_flowdir, streams=ruta_streams, output=ruta_out)
            resultados['archivos'][clave] = ruta_out
            return ruta_out
        except Exception as e:
            resultados['errores'].append(f'{nombre}: {e}')
            return None

    ruta_strahler = _ejecutar_wbt(
        'Strahler', wbt.strahler_stream_order, 'strahler',
    )
    ruta_shreve = _ejecutar_wbt(
        'Shreve', wbt.shreve_stream_magnitude, 'shreve',
    )
    ruta_hack = _ejecutar_wbt(
        'Hack', wbt.hack_stream_order, 'hack',
    )
    ruta_links = _ejecutar_wbt(
        'StreamLink', wbt.stream_link_identifier, 'stream_links',
    )

    # Analisis de la red de Strahler
    if ruta_strahler:
        _analizar_strahler(ruta_strahler, resultados)

    # GeoJSON de la red jerarquizada
    dir_geo = os.path.join(dir_salida, 'geojson')
    os.makedirs(dir_geo, exist_ok=True)

    for clave, ruta in [('strahler', ruta_strahler), ('shreve', ruta_shreve),
                         ('hack', ruta_hack), ('stream_links', ruta_links)]:
        if ruta is None:
            continue
        try:
            geo_path = os.path.join(dir_geo, f'{clave}.geojson')
            raster_a_geojson(ruta, geo_path)
            resultados['archivos'][f'{clave}_geojson'] = geo_path
        except Exception as e:
            resultados['errores'].append(f'{clave}_geojson: {e}')

    resultados['duracion_s'] = round(time.perf_counter() - t0, 1)
    resultados['ok'] = len(resultados['errores']) == 0
    return resultados


def _analizar_strahler(ruta_strahler, resultados):
    arr, meta = leer_raster_con_meta(ruta_strahler)
    res_x, res_y = meta['res']

    ordenes = arr[arr > 0].astype(int)
    if len(ordenes) == 0:
        return

    orden_max = int(np.max(ordenes))
    conteo = {}
    longitud_por_orden = {}

    for o in range(1, orden_max + 1):
        mask_o = arr == o
        n_pix = int(np.sum(mask_o))
        conteo[str(o)] = n_pix
        longitud_por_orden[str(o)] = round(n_pix * max(res_x, res_y) / 1000.0, 2)

    # Rb desde el raster: contar cambios en orden a lo largo de la red
    # Rb ≈ N_pix_orden_u / N_pix_orden_u+1 (aproximacion por pixel)
    # Ajustado: solo los tramos terminales (segmentos) cuentan para Rb
    # Usamos una estimacion: Rb = promedio geometrico de ratios consecutivos
    rb_vals = []
    for o in range(1, orden_max):
        no = conteo.get(str(o), 1)
        n_o1 = conteo.get(str(o + 1), 1)
        if n_o1 > 0:
            rb_vals.append(round(no / n_o1, 2))

    rb_promedio = round(float(np.mean(rb_vals)), 2) if rb_vals else 0.0
    # Excluir Rb del ultimo orden (cauce principal) que distorsiona
    if len(rb_vals) > 1:
        rb_sin_ultimo = rb_vals[:-1]
        rb_promedio = round(float(np.mean(rb_sin_ultimo)), 2)

    resultados['red'] = {
        'orden_strahler_max': orden_max,
        'segmentos_por_orden': {str(k): v for k, v in conteo.items()},
        'longitud_km_por_orden': longitud_por_orden,
        'rb_promedio': rb_promedio,
        'rb_valores': [round(v, 2) for v in rb_vals],
        'interpretacion': _interpretar_rb(rb_promedio, orden_max),
    }


def _interpretar_rb(rb, orden_max):
    if rb < 2.0:
        return 'Rb bajo: drenaje pobremente desarrollado o control estructural fuerte'
    elif 2.0 <= rb <= 4.0:
        return f'Rb={rb} en rango tipico (2-4): drenaje dendritico bien desarrollado sobre roca homogenea'
    elif 4.0 < rb <= 5.0:
        return f'Rb={rb} moderadamente alto: posible control estructural o litologico'
    else:
        return f'Rb={rb} alto (>5): fuerte control estructural, cuenca elongada o rocas plegadas'
