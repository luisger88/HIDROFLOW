"""HF-GEO-CAP-001: Capacidad de produccion de cauce_ppal.geojson, parametros.json y cuenca.geojson.

Sin dependencia contractual de lcp.shp ni de wbt.longest_flowpath().
Todos los parametros publicados son CALCULADOS desde rasters ya validados
(fill.tif, flowdir.tif, flowacc.tif, cuenca.tif, streams.tif).

El cauce principal se traza por remontaje D8 desde el pour point, eligiendo
en cada paso el vecino aguas arriba de mayor acumulacion de flujo.
"""

import os
import time
import numpy as np
import geopandas as gpd
import rasterio
from rasterio import features
from rasterio.transform import rowcol, xy
from shapely.geometry import shape, LineString, MultiPolygon
from shapely.ops import unary_union

from hf_geo.io_raster import leer_raster_con_meta
from hf_geo.io_parametros import escribir_parametros


# Direcciones D8 (convencion nativa WhiteboxTools d8_pointer sin esri_pntr):
# orden horario desde NE: 1=NE 2=E 4=SE 8=S 16=SW 32=W 64=NW 128=N
_D8_VEC = {
    1: (-1, 1),
    2: (0, 1),
    4: (1, 1),
    8: (1, 0),
    16: (1, -1),
    32: (0, -1),
    64: (-1, -1),
    128: (-1, 0),
}

# Para un vecino con offset (dr, dc), la direccion que hace que fluya HACIA la celda actual:
# el vecino debe apuntar hacia la celda actual, i.e. su direccion es el opuesto del offset
_VEC_A_D8 = {
    (0, 1): 32,    # vecino al este apunta al oeste
    (1, 1): 64,    # vecino al sureste apunta al norte
    (1, 0): 128,   # vecino al sur apunta al norte
    (1, -1): 1,    # vecino al suroeste apunta al noreste
    (0, -1): 2,    # vecino al oeste apunta al este
    (-1, -1): 4,   # vecino al noroeste apunta al sureste
    (-1, 0): 8,    # vecino al norte apunta al sur
    (-1, 1): 16,   # vecino al noreste apunta al suroeste
}


def trazar_cauce_principal(
    ruta_flowdir: str,
    ruta_flowacc: str,
    ruta_cuenca: str,
    ruta_fill: str,
    row_outlet: int,
    col_outlet: int,
    dir_salida: str,
    umbral_stream: int = 500,
) -> dict:
    """Traza el cauce principal remontando el D8 desde el outlet hasta la divisoria.

    Devuelve dict con 'ruta_geojson', 'lcp_km', 'cota_max_cauce_msnm',
    'cota_min_cauce_msnm', 'n_pixeles_cauce'.
    """
    arr_flowdir, meta = leer_raster_con_meta(ruta_flowdir)
    arr_flowacc, _ = leer_raster_con_meta(ruta_flowacc)
    arr_cuenca, _ = leer_raster_con_meta(ruta_cuenca)
    arr_fill, _ = leer_raster_con_meta(ruta_fill)

    h, w = arr_flowdir.shape
    transform = meta['transform']
    crs = meta['crs']

    mask_cuenca = arr_cuenca > 0

    # --- Determinar el outlet real: pixel de maxima acumulacion dentro de la cuenca ---
    # Si el row/col dado cae en nodata (fuera de la cuenca), se usa el pixel de la
    # cuenca con mayor flowacc, que es el punto de drenaje de la cuenca.
    candidato = (int(row_outlet), int(col_outlet))
    inicio = None
    if mask_cuenca[candidato[0], candidato[1]]:
        inicio = candidato
    else:
        acum_cuenca = np.where(mask_cuenca, arr_flowacc, -1.0)
        idx = np.unravel_index(int(np.argmax(acum_cuenca)), acum_cuenca.shape)
        inicio = (int(idx[0]), int(idx[1]))

    # --- Remontaje D8 (sigue la mayor acumulacion aguas arriba) ---
    # Regla: desde la celda actual, avanzar hacia el vecino DENTRO de la cuenca
    # no visitado que (a) drena hacia la celda actual, o en su defecto (b) tiene
    # la mayor flowacc. Esto traza el cauce principal sin exigir vecindad estricta
    # de 8 lados que falle en celdas de esquina.
    celdas = [inicio]
    visitadas = set(celdas)
    fila, col = celdas[0]

    while True:
        candidatos = []
        for (dr, dc), dir_deseada in _VEC_A_D8.items():
            nr, nc = fila + dr, col + dc
            if 0 <= nr < h and 0 <= nc < w:
                if (nr, nc) in visitadas:
                    continue
                if not mask_cuenca[nr, nc]:
                    continue
                # (a) drena hacia la celda actual
                if int(arr_flowdir[nr, nc]) == dir_deseada:
                    candidatos.append((nr, nc, float(arr_flowacc[nr, nc]), 1.0))
                else:
                    # (b) candidato de respaldo (alta acumulacion)
                    candidatos.append((nr, nc, float(arr_flowacc[nr, nc]), 0.0))
        if not candidatos:
            break
        # Prioridad: los que drenan hacia la celda actual; luego mayor flowacc
        mejor = max(candidatos, key=lambda p: (p[3], p[2]))
        celdas.append((mejor[0], mejor[1]))
        visitadas.add((mejor[0], mejor[1]))
        fila, col = mejor[0], mejor[1]
        if len(celdas) > 1_000_000:
            break

    # --- Convertir celdas a LineString en EPSG:4326 ---
    if len(celdas) < 2:
        return {
            'ruta_geojson': None, 'lcp_km': 0.0,
            'cota_max_cauce_msnm': 0.0, 'cota_min_cauce_msnm': 0.0,
            'dh_cauce_m': 0.0, 'n_pixeles_cauce': len(celdas),
            'error': f'trazado D8 produjo {len(celdas)} celdas (<2)',
        }

    coords = [xy(transform, r, c) for r, c in celdas]
    linea_crs = LineString(coords)

    gdf = gpd.GeoDataFrame({'id': [1]}, geometry=[linea_crs], crs=crs)
    if str(crs).upper() != 'EPSG:4326':
        gdf = gdf.to_crs('EPSG:4326')
    linea_4326 = gdf.geometry.iloc[0]

    # --- Longitud (proyectada) ---
    gdf_proj = gpd.GeoDataFrame({'id': [1]}, geometry=[linea_4326], crs='EPSG:4326')
    try:
        gdf_proj = gdf_proj.to_crs('EPSG:32618')
        lcp_km = gdf_proj.geometry.length.iloc[0] / 1000.0
    except Exception:
        lcp_km = linea_4326.length * 111.32  # degradado por km, aprox ecuatorial

    # --- Cotas a lo largo del cauce (muestreo del DEM llenado) ---
    elev = [float(arr_fill[r, c]) for r, c in celdas if mask_cuenca[r, c]]
    cota_max = float(np.max(elev)) if elev else 0.0
    cota_min = float(np.min(elev)) if elev else 0.0

    # --- Exportar GeoJSON ---
    dir_geo = os.path.join(dir_salida, 'geojson')
    os.makedirs(dir_geo, exist_ok=True)
    ruta_geojson = os.path.join(dir_geo, 'cauce_ppal.geojson')
    gdf_4326 = gpd.GeoDataFrame(
        {'id': [1], 'lcp_km': [round(lcp_km, 4)],
         'cota_max_cauce_msnm': [round(cota_max, 1)],
         'cota_min_cauce_msnm': [round(cota_min, 1)]},
        geometry=[linea_4326], crs='EPSG:4326',
    )
    gdf_4326.to_file(ruta_geojson, driver='GeoJSON')

    return {
        'ruta_geojson': ruta_geojson,
        'lcp_km': round(lcp_km, 4),
        'cota_max_cauce_msnm': round(cota_max, 1),
        'cota_min_cauce_msnm': round(cota_min, 1),
        'dh_cauce_m': round(cota_max - cota_min, 1),
        'n_pixeles_cauce': len(celdas),
    }


def generar_cuenca_geojson(
    ruta_cuenca: str,
    dir_salida: str,
) -> str:
    """Vectoriza cuenca.tif y genera cuenca.geojson (Polygon EPSG:4326)."""
    arr, meta = leer_raster_con_meta(ruta_cuenca)
    mask = arr > 0
    if not mask.any():
        raise ValueError('cuenca.tif vacio: sin pixeles validos')

    shapes_gen = features.shapes(
        arr.astype(np.int32), mask=mask, transform=meta['transform'],
    )
    geoms = [shape(s) for s, _ in shapes_gen]
    if not geoms:
        raise ValueError('No se pudieron vectorizar celdas de cuenca')

    merged = unary_union(geoms)
    if isinstance(merged, MultiPolygon):
        merged = max(merged.geoms, key=lambda g: g.area)

    dir_geo = os.path.join(dir_salida, 'geojson')
    os.makedirs(dir_geo, exist_ok=True)
    ruta_geojson = os.path.join(dir_geo, 'cuenca.geojson')

    gdf = gpd.GeoDataFrame({'id': [1]}, geometry=[merged], crs=meta['crs'])
    if str(meta['crs']).upper() != 'EPSG:4326':
        gdf = gdf.to_crs('EPSG:4326')
    gdf.to_file(ruta_geojson, driver='GeoJSON')
    return ruta_geojson


def calcular_parametros(
    ruta_fill: str,
    ruta_flowacc: str,
    ruta_cuenca: str,
    ruta_streams: str,
    info_cauce: dict,
    ruta_cuenca_geojson: str,
    ruta_cauce_geojson: str,
    ruta_streamnet_geojson: str,
    umbral_stream: int = 500,
) -> dict:
    """Calcula parametros.json completo. Todos los valores CALCULADOS desde rasters."""
    arr_fill, meta_fill = leer_raster_con_meta(ruta_fill)
    arr_cuenca, _ = leer_raster_con_meta(ruta_cuenca)
    arr_streams, _ = leer_raster_con_meta(ruta_streams)

    res_x, res_y = meta_fill['res']
    res_mean = (res_x + res_y) / 2.0

    mask_cuenca = arr_cuenca > 0
    n_pixeles = int(np.sum(mask_cuenca))
    area_km2 = n_pixeles * res_x * res_y / 1e6

    # --- Perimetro (conteo de bordes expuestos) ---
    h, w = mask_cuenca.shape
    exposed_edges = 0
    exposed_edges += np.sum(mask_cuenca[1:, :] & ~mask_cuenca[:-1, :])
    exposed_edges += np.sum(mask_cuenca[:-1, :] & ~mask_cuenca[1:, :])
    exposed_edges += np.sum(mask_cuenca[:, :-1] & ~mask_cuenca[:, 1:])
    exposed_edges += np.sum(mask_cuenca[:, 1:] & ~mask_cuenca[:, :-1])
    exposed_edges += np.sum(mask_cuenca[0, :])
    exposed_edges += np.sum(mask_cuenca[-1, :])
    exposed_edges += np.sum(mask_cuenca[:, 0])
    exposed_edges += np.sum(mask_cuenca[:, -1])
    perimetro_km = exposed_edges * res_mean / 1000.0 * 0.82

    # --- Dimensiones de cuenca desde bounding box ---
    rows, cols = np.where(mask_cuenca)
    if len(rows) > 0:
        r_min, r_max = rows.min(), rows.max()
        c_min, c_max = cols.min(), cols.max()
        largo_pix = max(r_max - r_min, c_max - c_min)
        corto_pix = min(r_max - r_min, c_max - c_min)
        long_cuenca_km = largo_pix * res_mean / 1000.0
        ancho_cuenca_km = corto_pix * res_mean / 1000.0
    else:
        long_cuenca_km = ancho_cuenca_km = 0.0

    kc = perimetro_km / (2 * np.sqrt(np.pi * area_km2)) if area_km2 > 0 else 0.0
    f_forma = area_km2 / (long_cuenca_km ** 2) if long_cuenca_km > 0 else 0.0

    # --- Cotas de cuenca ---
    elev = arr_fill[mask_cuenca]
    hmax = float(np.max(elev)) if len(elev) > 0 else 0.0
    hmin = float(np.min(elev)) if len(elev) > 0 else 0.0
    hmed = float(np.mean(elev)) if len(elev) > 0 else 0.0

    # --- Densidad de drenaje ---
    n_streams = int(np.sum((arr_streams > 0) & mask_cuenca))
    l_streams_km = n_streams * res_mean / 1000.0
    dd = l_streams_km / area_km2 if area_km2 > 0 else 0.0

    lcp_km = info_cauce.get('lcp_km', 0.0)
    dh_cauce = info_cauce.get('dh_cauce_m', 0.0)
    sc = dh_cauce / (lcp_km * 1000.0) if lcp_km > 0 else 0.0

    parametros = {
        'hf_geo_version': '1.0.0',
        'fuente_cauce_principal': 'trazado_d8_flowdir (sin longest_flowpath)',
        'cuenca': {
            'area_km2': round(area_km2, 4),
            'perimetro_km': round(perimetro_km, 4),
            'longitud_cuenca_km': round(long_cuenca_km, 4),
            'ancho_cuenca_km': round(ancho_cuenca_km, 4),
            'kc': round(kc, 4),
            'f_forma': round(f_forma, 4),
            'n_pixeles': int(n_pixeles),
        },
        'cauce_principal': {
            'lcp_km': round(lcp_km, 4),
            'pendiente_cauce_m_m': round(sc, 6),
            'cota_max_cauce_msnm': round(info_cauce.get('cota_max_cauce_msnm', 0.0), 1),
            'cota_min_cauce_msnm': round(info_cauce.get('cota_min_cauce_msnm', 0.0), 1),
            'dh_cauce_m': round(dh_cauce, 1),
            'n_pixeles_cauce': int(info_cauce.get('n_pixeles_cauce', 0)),
        },
        'relieve': {
            'hmax_msnm': round(hmax, 1),
            'hmin_msnm': round(hmin, 1),
            'hmed_msnm': round(hmed, 1),
            'dh_msnm': round(hmax - hmin, 1),
        },
        'red_hidrografica': {
            'dd_km_km2': round(dd, 4),
            'umbral_acumulacion_celdas': int(umbral_stream),
            'n_pixeles_streams_cuenca': int(n_streams),
        },
        'geojson': {
            'cuenca': ruta_cuenca_geojson,
            'cauce_ppal': ruta_cauce_geojson,
            'streamnet': ruta_streamnet_geojson,
        },
    }
    return parametros


def ejecutar_capacidad(
    dir_temp: str,
    dir_salida: str,
    row_outlet: int,
    col_outlet: int,
    umbral_stream: int = 500,
    ruta_streamnet_geojson: str = None,
) -> dict:
    """Ejecuta la capacidad HF-GEO-CAP-001: produce los 3 artefactos contractuales."""
    t0 = time.perf_counter()
    resultados = {'archivos': {}, 'parametros': {}, 'errores': [], 'ok': False}

    ruta_fill = os.path.join(dir_temp, 'fill.tif')
    ruta_flowdir = os.path.join(dir_temp, 'flowdir.tif')
    ruta_flowacc = os.path.join(dir_temp, 'flowacc.tif')
    ruta_cuenca = os.path.join(dir_temp, 'cuenca.tif')
    ruta_streams = os.path.join(dir_temp, 'streams.tif')

    for r in [ruta_fill, ruta_flowdir, ruta_flowacc, ruta_cuenca]:
        if not os.path.isfile(r):
            resultados['errores'].append(f'Insumo ausente: {r}')
            return resultados

    try:
        # 1) cuenca.geojson
        ruta_cuenca_geojson = generar_cuenca_geojson(ruta_cuenca, dir_salida)
        resultados['archivos']['cuenca_geojson'] = ruta_cuenca_geojson
    except Exception as e:
        resultados['errores'].append(f'cuenca.geojson: {e}')

    try:
        # 2) cauce_ppal.geojson (trazado D8, sin longest_flowpath)
        info_cauce = trazar_cauce_principal(
            ruta_flowdir, ruta_flowacc, ruta_cuenca, ruta_fill,
            row_outlet, col_outlet, dir_salida, umbral_stream,
        )
        if info_cauce.get('ruta_geojson'):
            resultados['archivos']['cauce_principal_geojson'] = info_cauce['ruta_geojson']
        else:
            resultados['errores'].append(f"cauce_principal.geojson: {info_cauce.get('error', 'traza fallida')}")
        resultados['cauce'] = info_cauce
    except Exception as e:
        resultados['errores'].append(f'cauce_principal.geojson: {e}')

    # 3) parametros.json (si hay cuenca y cauce)
    if 'cuenca_geojson' in resultados['archivos'] and 'cauce_principal_geojson' in resultados['archivos']:
        try:
            ruta_streamnet = ruta_streamnet_geojson or os.path.join(dir_salida, 'geojson', 'streamnet.geojson')
            parametros = calcular_parametros(
                ruta_fill, ruta_flowacc, ruta_cuenca, ruta_streams,
                info_cauce,
                resultados['archivos']['cuenca_geojson'],
                resultados['archivos']['cauce_principal_geojson'],
                ruta_streamnet,
                umbral_stream,
            )
            ruta_json = os.path.join(dir_salida, 'parametros.json')
            escribir_parametros(parametros, ruta_json)
            resultados['archivos']['parametros_json'] = ruta_json
            resultados['parametros'] = parametros
        except Exception as e:
            resultados['errores'].append(f'parametros.json: {e}')

    resultados['duracion_total_s'] = round(time.perf_counter() - t0, 1)
    resultados['ok'] = len(resultados['errores']) == 0
    return resultados
