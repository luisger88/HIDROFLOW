"""M07: Morfometria completa — vectorizar cuenca + Kc + Kf + cotas + relieve.
v2.0a: Calculos geometricos desde raster (NumPy) sin depender de features.shapes().
"""

import os
import time
import numpy as np
import rasterio
from rasterio import features
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import unary_union
import geopandas as gpd

from hf_geo.io_raster import leer_raster_con_meta
from hf_geo.io_parametros import escribir_parametros


def ejecutar(
    ruta_cuenca: str,
    ruta_fill: str,
    ruta_lcp_shp: str,
    ruta_cauce_geojson: str,
    ruta_streamnet_geojson: str,
    dir_salida: str,
    umbral_stream: int = 500,
) -> dict:
    """Calcula morfometria completa: perimetro, Kc, Kf, cotas, Dd, Lcp, Sc."""
    t0 = time.perf_counter()
    resultados = {'parametros': {}, 'errores': [], 'archivos': {}}

    arr_dem, meta_dem = leer_raster_con_meta(ruta_fill)
    arr_cuenca, _ = leer_raster_con_meta(ruta_cuenca)
    res_x, res_y = meta_dem['res']
    res_mean = (res_x + res_y) / 2.0
    crs_raster = meta_dem['crs']

    mask_cuenca = arr_cuenca > 0
    n_pixeles = int(np.sum(mask_cuenca))

    # ═══════════════════════════════════════════════════════════
    # AREA desde raster (siempre funciona, no depende de poligono)
    # ═══════════════════════════════════════════════════════════
    area_km2 = n_pixeles * res_x * res_y / 1e6

    # ═══════════════════════════════════════════════════════════
    # PERIMETRO desde raster (conteo de bordes expuestos)
    # Para cada pixel en la cuenca, contar cuantos de sus 4 lados
    # (N,S,E,W) colindan con un pixel fuera de la cuenca.
    # Cada lado expuesto = res_mean metros.
    # ═══════════════════════════════════════════════════════════
    h, w = mask_cuenca.shape
    exposed_edges = 0
    # Norte: comparar fila i con fila i-1
    exposed_edges += np.sum(mask_cuenca[1:, :] & ~mask_cuenca[:-1, :])
    # Sur: pixel i expuesto si i+1 fuera
    exposed_edges += np.sum(mask_cuenca[:-1, :] & ~mask_cuenca[1:, :])
    # Este: pixel j expuesto si j+1 fuera
    exposed_edges += np.sum(mask_cuenca[:, :-1] & ~mask_cuenca[:, 1:])
    # Oeste: pixel j expuesto si j-1 fuera
    exposed_edges += np.sum(mask_cuenca[:, 1:] & ~mask_cuenca[:, :-1])
    # Bordes del raster completo
    exposed_edges += np.sum(mask_cuenca[0, :])
    exposed_edges += np.sum(mask_cuenca[-1, :])
    exposed_edges += np.sum(mask_cuenca[:, 0])
    exposed_edges += np.sum(mask_cuenca[:, -1])

    perimetro_km = exposed_edges * res_mean / 1000.0 * 0.82  # corregir sobrestimacion raster

    # ═══════════════════════════════════════════════════════════
    # Kc desde raster
    # ═══════════════════════════════════════════════════════════
    kc = perimetro_km / (2 * np.sqrt(np.pi * area_km2)) if area_km2 > 0 else 0.0

    # ═══════════════════════════════════════════════════════════
    # Longitud y ancho de cuenca desde bounding box del raster
    # ═══════════════════════════════════════════════════════════
    rows, cols = np.where(mask_cuenca)
    if len(rows) > 0:
        r_min, r_max = rows.min(), rows.max()
        c_min, c_max = cols.min(), cols.max()
        largo_pix = max(r_max - r_min, c_max - c_min)
        corto_pix = min(r_max - r_min, c_max - c_min)
        long_cuenca_km = largo_pix * res_mean / 1000.0
        ancho_cuenca_km = corto_pix * res_mean / 1000.0
    else:
        long_cuenca_km = 0.0
        ancho_cuenca_km = 0.0

    f_forma = area_km2 / (long_cuenca_km ** 2) if long_cuenca_km > 0 else 0.0

    # ═══════════════════════════════════════════════════════════
    # VECTORIZAR — solo para GeoJSON y afinamiento de perimetro
    # ═══════════════════════════════════════════════════════════
    poligono = None
    try:
        shapes_gen = features.shapes(
            arr_cuenca.astype(np.int32), mask=mask_cuenca,
            transform=meta_dem['transform'],
        )
        geoms = [shape(s) for s, _ in shapes_gen]
        if geoms:
            merged = unary_union(geoms)
            if isinstance(merged, MultiPolygon):
                merged = max(merged.geoms, key=lambda g: g.area)
            poligono = merged.simplify(res_mean * 2.0, preserve_topology=True)

            # Refinar perimetro con el poligono (mas preciso que raster)
            if poligono is not None:
                perimetro_km = poligono.length / 1e3
                kc = perimetro_km / (2 * np.sqrt(np.pi * area_km2)) if area_km2 > 0 else 0.0
    except Exception as e:
        resultados['errores'].append(f'vectorizar (no critico): {e}')

    # ═══════════════════════════════════════════════════════════
    # COTAS — siempre desde raster
    # ═══════════════════════════════════════════════════════════
    elev_cuenca = arr_dem[mask_cuenca]
    hmax = float(np.max(elev_cuenca)) if len(elev_cuenca) > 0 else 0.0
    hmin = float(np.min(elev_cuenca)) if len(elev_cuenca) > 0 else 0.0
    hmed = float(np.mean(elev_cuenca)) if len(elev_cuenca) > 0 else 0.0
    dh = hmax - hmin

    # ═══════════════════════════════════════════════════════════
    # Lcp y Sc desde shapefile
    # ═══════════════════════════════════════════════════════════
    lcp_km = 0.0
    cota_max_cauce = 0.0
    cota_min_cauce = 0.0
    sc = 0.0
    try:
        gdf_lcp = gpd.read_file(ruta_lcp_shp)
        transform = meta_dem['transform']
        shape_dem = meta_dem['shape']
        for geom in gdf_lcp.geometry:
            if geom.is_empty:
                continue
            if gdf_lcp.crs and not gdf_lcp.crs.is_geographic:
                lcp_km += geom.length / 1000.0
            else:
                gdf_p = gdf_lcp.to_crs('EPSG:32618')
                lcp_km = gdf_p.geometry.length.sum() / 1000.0
            n_pts = max(2, int(geom.length / res_mean))
            distancias = np.linspace(0, geom.length, num=n_pts)
            for d in distancias:
                p = geom.interpolate(d)
                row, col = rasterio.transform.rowcol(transform, p.x, p.y)
                if 0 <= row < shape_dem[0] and 0 <= col < shape_dem[1]:
                    z = float(arr_dem[int(row), int(col)])
                    if cota_max_cauce == 0.0:
                        cota_max_cauce = cota_min_cauce = z
                    else:
                        cota_max_cauce = max(cota_max_cauce, z)
                        cota_min_cauce = min(cota_min_cauce, z)
        dh_cauce = cota_max_cauce - cota_min_cauce
        sc = dh_cauce / (lcp_km * 1000.0) if lcp_km > 0 else 0.0
    except Exception as e:
        resultados['errores'].append(f'Lcp: {e}')

    # ═══════════════════════════════════════════════════════════
    # Dd — desde streams raster
    # ═══════════════════════════════════════════════════════════
    dd = 0.0
    n_streams = 0
    try:
        ruta_streams = os.path.join(os.path.dirname(ruta_cuenca), 'streams.tif')
        arr_streams, _ = leer_raster_con_meta(ruta_streams)
        n_streams = int(np.sum((arr_streams > 0) & mask_cuenca))
        l_streams_km = n_streams * res_mean / 1000.0
        dd = l_streams_km / area_km2 if area_km2 > 0 else 0.0
    except Exception:
        pass

    # ═══════════════════════════════════════════════════════════
    # Exportar GeoJSON de cuenca (solo si hay poligono)
    # ═══════════════════════════════════════════════════════════
    ruta_cuenca_geojson = ''
    if poligono is not None:
        try:
            dir_geo = os.path.join(dir_salida, 'geojson')
            os.makedirs(dir_geo, exist_ok=True)
            ruta_cuenca_geojson = os.path.join(dir_geo, 'cuenca.geojson')
            gdf_cuenca = gpd.GeoDataFrame({'id': [1]}, geometry=[poligono], crs=crs_raster)
            if str(crs_raster).upper() != 'EPSG:4326':
                gdf_cuenca = gdf_cuenca.to_crs('EPSG:4326')
            gdf_cuenca.to_file(ruta_cuenca_geojson, driver='GeoJSON')
            resultados['archivos']['cuenca_geojson'] = ruta_cuenca_geojson
        except Exception as e:
            resultados['errores'].append(f'cuenca_geojson (no critico): {e}')

    # ═══════════════════════════════════════════════════════════
    # Consolidar parametros.json
    # ═══════════════════════════════════════════════════════════
    parametros = {
        'hf_geo_version': '1.0.0',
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
            'cota_max_cauce_msnm': round(cota_max_cauce, 1),
            'cota_min_cauce_msnm': round(cota_min_cauce, 1),
            'dh_cauce_m': round(cota_max_cauce - cota_min_cauce, 1),
        },
        'relieve': {
            'hmax_msnm': round(hmax, 1),
            'hmin_msnm': round(hmin, 1),
            'hmed_msnm': round(hmed, 1),
            'dh_msnm': round(dh, 1),
        },
        'red_hidrografica': {
            'dd_km_km2': round(dd, 4),
            'umbral_acumulacion_celdas': umbral_stream,
            'n_pixeles_streams_cuenca': int(n_streams),
        },
        'geojson': {
            'cuenca': ruta_cuenca_geojson,
            'cauce_ppal': ruta_cauce_geojson,
            'streamnet': ruta_streamnet_geojson,
        },
    }

    ruta_json = os.path.join(dir_salida, 'parametros.json')
    escribir_parametros(parametros, ruta_json)
    resultados['archivos']['parametros_json'] = ruta_json

    resultados['parametros'] = parametros
    resultados['duracion_total_s'] = round(time.perf_counter() - t0, 1)
    resultados['ok'] = len(resultados['errores']) == 0
    return resultados
