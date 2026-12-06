"""Pipeline orquestador completo: ejecuta M01→M07 en orden."""

import os
import time
import json
from hf_geo import (
    mod_01_fill, mod_02_flowdir, mod_03_flowacc,
    mod_04_snap, mod_05_watershed, mod_06_streamnet,
    mod_07_morfometria, cap_geo,
)


def ejecutar_pipeline_completo(
    ruta_mdt: str, lon: float, lat: float,
    dir_temp: str, dir_salida: str, umbral_stream: int = 500,
    capa_cobertura: str = None,
) -> dict:
    """Ejecuta el pipeline completo M01→M07 (y M12 coberturas si CAPA_COBERTURA está configurada) y devuelve resultado."""
    os.makedirs(dir_temp, exist_ok=True)
    os.makedirs(dir_salida, exist_ok=True)

    t_total = time.perf_counter()
    archivos = {}
    modulos = {}
    errores = []

    def _ejecutar(nombre, fn, clave, tipo):
        try:
            res = fn()
            if tipo == 'snap':
                ruta, sr, sc, dur = res
                archivos[clave] = ruta
                archivos['snap_row'] = sr
                archivos['snap_col'] = sc
                modulos[nombre] = {'duracion_s': round(dur, 1), 'ok': True}
            elif tipo == 'cuenca':
                ruta, n_pix, dur = res
                archivos[clave] = ruta
                archivos['n_pixeles'] = n_pix
                modulos[nombre] = {'duracion_s': round(dur, 1), 'ok': True}
            elif tipo == 'streamnet':
                archivos.update(res.get('archivos', {}))
                modulos[nombre] = {
                    'duracion_s': round(res.get('duracion_total_s', 0), 1),
                    'ok': res.get('ok', False),
                }
                if res.get('errores'):
                    errores.extend(res['errores'])
                archivos['_parametros_raw'] = res.get('parametros', {})
            elif tipo == 'morfometria':
                archivos.update(res.get('archivos', {}))
                modulos[nombre] = {
                    'duracion_s': round(res.get('duracion_total_s', 0), 1),
                    'ok': res.get('ok', False),
                }
                if res.get('errores'):
                    errores.extend(res['errores'])
                archivos['_parametros_json'] = res.get('archivos', {}).get('parametros_json')
            elif tipo == 'capacidad':
                archivos.update(res.get('archivos', {}))
                modulos[nombre] = {
                    'duracion_s': round(res.get('duracion_total_s', 0), 1),
                    'ok': res.get('ok', False),
                }
                if res.get('errores'):
                    errores.extend(res['errores'])
                archivos['_parametros_json'] = res.get('archivos', {}).get('parametros_json')
            elif tipo == 'coberturas':
                modulos[nombre] = {
                    'duracion_s': round(res.get('duracion_s', 0), 1),
                    'ok': res.get('ok', False),
                }
                if res.get('archivo'):
                    archivos['coberturas_json'] = res['archivo']
                if res.get('errores'):
                    errores.extend(res['errores'])
            else:
                ruta, dur = res
                archivos[clave] = ruta
                modulos[nombre] = {'duracion_s': round(dur, 1), 'ok': True}
        except Exception as e:
            modulos[nombre] = {'error': str(e), 'ok': False}
            errores.append(f'{nombre}: {e}')

    # M01-M05: delimitacion de cuenca
    _ejecutar('M01_Fill', lambda: mod_01_fill.ejecutar(ruta_mdt, dir_temp), 'fill', 'raster')
    if errores:
        return _resultado(modulos, archivos, errores, t_total)

    _ejecutar('M02_FlowDir', lambda: mod_02_flowdir.ejecutar(archivos['fill'], dir_temp), 'flowdir', 'raster')
    if errores:
        return _resultado(modulos, archivos, errores, t_total)

    _ejecutar('M03_FlowAcc', lambda: mod_03_flowacc.ejecutar(archivos['flowdir'], dir_temp), 'flowacc', 'raster')
    if errores:
        return _resultado(modulos, archivos, errores, t_total)

    _ejecutar('M04_Snap', lambda: mod_04_snap.ejecutar(archivos['flowacc'], dir_temp, lon, lat, dir_salida), 'snapped', 'snap')
    if errores:
        return _resultado(modulos, archivos, errores, t_total)

    _ejecutar('M05_Watershed', lambda: mod_05_watershed.ejecutar(archivos['flowdir'], archivos['snapped'], dir_temp), 'cuenca', 'cuenca')
    if errores:
        return _resultado(modulos, archivos, errores, t_total)

    # M06: red hidrografica (streams + streamnet). El cauce principal ya NO
    # depende de longest_flowpath/lcp.shp: lo produce HF-GEO-CAP-001.
    _ejecutar('M06_StreamNet', lambda: mod_06_streamnet.ejecutar(
        dir_temp, archivos['flowdir'], archivos['flowacc'],
        archivos['fill'], archivos['snapped'], dir_salida, umbral_stream,
    ), 'streamnet', 'streamnet')
    if errores:
        return _resultado(modulos, archivos, errores, t_total)

    # HF-GEO-CAP-001: productor contractual oficial de cuenca.geojson,
    # cauce_ppal.geojson y parametros.json (trazado D8, sin lcp.shp).
    dir_geojson = os.path.join(dir_salida, 'geojson')
    _ejecutar('HF-GEO-CAP-001', lambda: cap_geo.ejecutar_capacidad(
        dir_temp, dir_salida,
        archivos['snap_row'], archivos['snap_col'],
        umbral_stream,
        os.path.join(dir_geojson, 'streamnet.geojson'),
    ), 'capacidad', 'capacidad')

    # M12: coberturas (opcional) — genera coberturas.json si CAPA_COBERTURA está configurada.
    # No detiene el pipeline si la capa no existe o falla; solo se registra el resultado.
    if capa_cobertura:
        ruta_cuenca_geojson = os.path.join(dir_geojson, 'cuenca.geojson')
        if os.path.isfile(ruta_cuenca_geojson):
            try:
                from hf_geo import mod_12_coberturas
                _ejecutar('M12_Coberturas', lambda: mod_12_coberturas.ejecutar(
                    ruta_cuenca_geojson, capa_cobertura, dir_salida,
                ), 'coberturas', 'coberturas')
            except Exception as e:
                modulos['M12_Coberturas'] = {'error': str(e), 'ok': False}
                errores.append(f'M12_Coberturas: {e}')
        else:
            modulos['M12_Coberturas'] = {'error': 'cuenca.geojson no disponible para coberturas', 'ok': False}

    return _resultado(modulos, archivos, errores, t_total)


def _resultado(modulos, archivos, errores, t_total) -> dict:
    ok = len(errores) == 0
    parametros = {}
    ruta_json = archivos.get('_parametros_json')
    if ruta_json and os.path.isfile(ruta_json):
        with open(ruta_json, 'r', encoding='utf-8') as f:
            parametros = json.load(f)

    return {
        'modulos': modulos,
        'archivos': archivos,
        'errores': errores,
        'parametros': parametros,
        'duracion_total_s': round(time.perf_counter() - t_total, 1),
        'ok': ok,
    }
