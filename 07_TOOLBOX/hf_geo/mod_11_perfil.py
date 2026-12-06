"""M11: Perfil longitudinal + quiebres geomorfologicos + diagnostico."""

import os
import time
import csv
import numpy as np
import geopandas as gpd
import rasterio
from shapely.geometry import Point, LineString
from shapely.ops import substring

from hf_geo.io_raster import leer_raster_con_meta


def ejecutar(
    ruta_lcp_shp: str,
    ruta_fill: str,
    dir_salida: str,
    paso_m: float = 30.0,
    umbral_quiebre_pct: float = 200.0,
) -> dict:
    """Muestrea perfil longitudinal, detecta quiebres y clasifica."""
    t0 = time.perf_counter()
    resultados = {'archivos': {}, 'perfil': {}, 'quiebres': [], 'diagnostico': {}, 'errores': []}

    arr_dem, meta_dem = leer_raster_con_meta(ruta_fill)
    transform = meta_dem['transform']
    shape_dem = meta_dem['shape']

    try:
        gdf = gpd.read_file(ruta_lcp_shp)
    except Exception as e:
        resultados['errores'].append(f'Leer LCP: {e}')
        return resultados

    # Unir todas las geometrias del LCP
    lcp_geom = None
    for g in gdf.geometry:
        if g.is_empty:
            continue
        if lcp_geom is None:
            lcp_geom = g
        else:
            lcp_geom = LineString(list(lcp_geom.coords) + list(g.coords))

    if lcp_geom is None:
        resultados['errores'].append('LCP vacio')
        return resultados

    # Muestrear cada `paso_m` metros
    longitud_total = lcp_geom.length
    n_puntos = max(2, int(longitud_total / paso_m))
    distancias = np.linspace(0, longitud_total, n_puntos)

    puntos = []
    for d in distancias:
        p = lcp_geom.interpolate(d)
        row, col = rasterio.transform.rowcol(transform, p.x, p.y)
        z = np.nan
        if 0 <= row < shape_dem[0] and 0 <= col < shape_dem[1]:
            z = float(arr_dem[int(row), int(col)])
        puntos.append({
            'distancia_m': round(d, 1),
            'x': round(p.x, 2),
            'y': round(p.y, 2),
            'z_msnm': round(z, 1) if not np.isnan(z) else None,
        })

    # Filtrar nulos y calcular pendientes
    puntos_ok = [p for p in puntos if p['z_msnm'] is not None]
    if len(puntos_ok) < 2:
        resultados['errores'].append('Menos de 2 puntos validos')
        return resultados

    z_arr = np.array([p['z_msnm'] for p in puntos_ok])
    d_arr = np.array([p['distancia_m'] for p in puntos_ok])

    # Pendiente local (m/m) en cada punto
    dz = np.diff(z_arr)
    dd = np.diff(d_arr)
    pendiente_local = np.zeros(len(z_arr))
    pendiente_local[:-1] = dz / np.maximum(dd, 0.01)
    pendiente_local[-1] = pendiente_local[-2] if len(pendiente_local) > 1 else 0

    # Pendiente media del perfil
    sc_total = (z_arr[0] - z_arr[-1]) / (d_arr[-1] - d_arr[0]) if d_arr[-1] > d_arr[0] else 0

    # Suavizar perfil con media movil para reducir ruido del DEM
    ventana = max(3, int(150.0 / paso_m))
    z_smooth = np.convolve(z_arr, np.ones(ventana) / ventana, mode='same')
    z_smooth[:ventana // 2] = z_arr[:ventana // 2]
    z_smooth[-ventana // 2:] = z_arr[-ventana // 2:]

    # Recalcular pendientes con perfil suavizado
    dz_s = np.diff(z_smooth)
    pendiente_smooth = np.zeros(len(z_arr))
    pendiente_smooth[:-1] = dz_s / np.maximum(dd, 0.01)
    pendiente_smooth[-1] = pendiente_smooth[-2] if len(pendiente_smooth) > 1 else 0

    # Agregar pendiente suavizada a cada punto
    for i, p in enumerate(puntos_ok):
        p['pendiente_m_m'] = round(float(pendiente_smooth[i]), 6)
        p['z_smooth_msnm'] = round(float(z_smooth[i]), 1)

    pendiente_local = pendiente_smooth

    # --- Detectar quiebres (cambios abruptos de pendiente) ---
    quiebres = _detectar_quiebres(
        z_arr, d_arr, pendiente_local, umbral_quiebre_pct, puntos_ok,
    )

    # Exportar CSV
    ruta_csv = os.path.join(dir_salida, 'perfil_longitudinal.csv')
    with open(ruta_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['distancia_m', 'x', 'y', 'z_msnm', 'z_smooth_msnm', 'pendiente_m_m', 'es_quiebre'])
        for p in puntos_ok:
            es_q = 1 if any(
                abs(p['distancia_m'] - q['distancia_m']) < paso_m * 2
                for q in quiebres
            ) else 0
            writer.writerow([
                p['distancia_m'], p['x'], p['y'],
                p['z_msnm'], p.get('z_smooth_msnm', p['z_msnm']),
                p['pendiente_m_m'], es_q,
            ])
    resultados['archivos']['perfil_csv'] = ruta_csv

    # Exportar quiebres como GeoJSON
    if quiebres:
        ruta_quiebres = os.path.join(dir_salida, 'geojson', 'quiebres.geojson')
        os.makedirs(os.path.dirname(ruta_quiebres), exist_ok=True)
        q_geoms = [Point(q['x'], q['y']) for q in quiebres]
        gdf_q = gpd.GeoDataFrame(
            {'tipo': [q['tipo'] for q in quiebres], 'dz_m': [q['dz_m'] for q in quiebres]},
            geometry=q_geoms, crs=meta_dem['crs'],
        )
        gdf_q.to_file(ruta_quiebres, driver='GeoJSON')
        resultados['archivos']['quiebres_geojson'] = ruta_quiebres

    # Exportar PNG
    try:
        ruta_png = _generar_png(puntos_ok, quiebres, dir_salida)
        if ruta_png:
            resultados['archivos']['perfil_png'] = ruta_png
    except Exception as e:
        resultados['errores'].append(f'PNG: {e}')

    # Diagnostico geomorfologico
    resultados['diagnostico'] = _clasificar_perfil(
        z_smooth, d_arr, pendiente_smooth, sc_total, quiebres, puntos_ok,
    )

    resultados['perfil'] = {
        'longitud_total_km': round(longitud_total / 1000, 3),
        'n_puntos': len(puntos_ok),
        'paso_m': paso_m,
        'z_max_msnm': round(float(z_arr[0]), 1),
        'z_min_msnm': round(float(z_arr[-1]), 1),
        'sc_total_m_m': round(float(sc_total), 6),
        'n_quiebres': len(quiebres),
    }

    resultados['quiebres'] = quiebres
    resultados['duracion_s'] = round(time.perf_counter() - t0, 1)
    resultados['ok'] = len(resultados['errores']) == 0
    return resultados


def _detectar_quiebres(z, d, pend, umbral_pct, puntos):
    """Detecta quiebres donde la pendiente local cambia mas del umbral_pct%."""
    quiebres = []
    if len(pend) < 3:
        return quiebres

    # Cambio relativo de pendiente entre puntos consecutivos
    for i in range(1, len(pend) - 1):
        p_ant = abs(pend[i - 1])
        p_act = abs(pend[i])
        if p_ant < 0.001 or p_act < 0.001:
            continue
        cambio_pct = abs(p_act - p_ant) / p_ant * 100
        if cambio_pct > umbral_pct:
            dz_brusco = abs(z[i] - z[i - 1])
            tipo = 'knickpoint' if p_act > p_ant else 'concavidad'
            pt = puntos[i] if i < len(puntos) else puntos[-1]
            quiebres.append({
                'distancia_m': round(float(d[i]), 1),
                'x': pt.get('x', 0.0),
                'y': pt.get('y', 0.0),
                'z_msnm': round(float(z[i]), 1),
                'pendiente_anterior': round(float(p_ant), 6),
                'pendiente_actual': round(float(p_act), 6),
                'cambio_pct': round(float(cambio_pct), 1),
                'dz_m': round(float(dz_brusco), 1),
                'tipo': tipo,
            })
    return quiebres


def _clasificar_perfil(z, d, pend, sc_total, quiebres, puntos):
    """Clasifica el perfil longitudinal segun su forma."""
    n = len(z)
    if n < 5:
        return {'clasificacion': 'Indeterminado'}

    # Perfil idealizado: concavo (juvenil), recto (maduro), convexo (senil)
    # Ajuste lineal sobre z vs d
    # Si la curvatura es concava hacia arriba → juvenil
    # Si es aproximadamente recta → maduro
    # Si es convexa → senil

    # Calculo de concavidad: comparar area bajo la curva vs recta
    # Indice de concavidad = (z_max - z_mediana) / (z_max - z_min)
    z_mediana = np.median(z)
    ic = (z[0] - z_mediana) / (z[0] - z[-1]) if (z[0] - z[-1]) > 0 else 0.5

    n_quiebres = len(quiebres)

    if n_quiebres >= 3:
        clasificacion = 'Perfil compuesto — multiples rupturas de pendiente'
        tipo = 'compuesto'
    elif ic > 0.60:
        clasificacion = 'Perfil concavo (juvenil) — predominan procesos erosivos verticales'
        tipo = 'juvenil'
    elif ic > 0.40:
        clasificacion = 'Perfil en equilibrio (maduro) — erosion y sedimentacion balanceados'
        tipo = 'maduro'
    else:
        clasificacion = 'Perfil tendiendo a convexo (senil) — predominan procesos de sedimentacion'
        tipo = 'senil'

    # Perfil suavizado por tramos de pendiente uniforme
    tramos = _segmentar_tramos(puntos, pend, z)

    return {
        'clasificacion': clasificacion,
        'tipo': tipo,
        'indice_concavidad': round(float(ic), 3),
        'sc_total_m_m': round(float(sc_total), 6),
        'n_quiebres': n_quiebres,
        'n_tramos_pendiente_uniforme': len(tramos),
        'tramos': tramos,
    }


def _segmentar_tramos(puntos, pend, z_smooth):
    """Segmenta el perfil en tramos de pendiente relativamente uniforme.
    Usa cambios en la tendencia de pendiente suavizada."""
    tramos = []
    if len(pend) < 5:
        return tramos

    tramo_actual = {'inicio_m': puntos[0]['distancia_m'], 'fin_m': None, 'sc_m_m': None}
    pendientes_tramo = []

    for i in range(len(pend)):
        pendientes_tramo.append(pend[i])
        # Decidir si cortar: cambio grande de pendiente suavizada respecto a la media del tramo
        if len(pendientes_tramo) > 5:
            media_tramo = np.mean(pendientes_tramo)
            if abs(media_tramo) > 0.001 and abs(pend[i] - media_tramo) / abs(media_tramo) > 1.5:
                # Cerrar tramo actual
                tramo_actual['fin_m'] = puntos[i]['distancia_m']
                tramo_actual['sc_m_m'] = round(float(media_tramo), 6)
                tramo_actual['clase'] = _clase_pendiente(abs(tramo_actual['sc_m_m']))
                tramo_actual['z_inicio'] = round(float(z_smooth[i - len(pendientes_tramo)]), 1) if len(z_smooth) > i - len(pendientes_tramo) else None
                tramo_actual['z_fin'] = round(float(z_smooth[i]), 1)
                tramos.append(tramo_actual)
                tramo_actual = {'inicio_m': puntos[i]['distancia_m'], 'fin_m': None, 'sc_m_m': None}
                pendientes_tramo = [pend[i]]

    tramo_actual['fin_m'] = puntos[-1]['distancia_m']
    tramo_actual['sc_m_m'] = round(float(np.mean(pendientes_tramo)), 6)
    tramo_actual['clase'] = _clase_pendiente(abs(tramo_actual['sc_m_m']))
    tramo_actual['z_fin'] = round(float(z_smooth[-1]), 1)
    tramos.append(tramo_actual)

    # Fusionar tramos adyacentes con pendiente similar
    tramos_fusionados = []
    for t in tramos:
        if not tramos_fusionados:
            tramos_fusionados.append(t)
            continue
        prev = tramos_fusionados[-1]
        if (abs(prev['sc_m_m']) > 0.001 and abs(t['sc_m_m']) > 0.001 and
                abs(prev['sc_m_m'] - t['sc_m_m']) / min(abs(prev['sc_m_m']), abs(t['sc_m_m'])) < 0.5):
            prev['fin_m'] = t['fin_m']
            prev['z_fin'] = t.get('z_fin')
            prev['sc_m_m'] = round(float(np.mean([prev['sc_m_m'], t['sc_m_m']])), 6)
            prev['clase'] = _clase_pendiente(abs(prev['sc_m_m']))
        else:
            tramos_fusionados.append(t)

    return tramos_fusionados


def _clase_pendiente(sc):
    if sc > 0.10:
        return 'Muy alta (>10%)'
    elif sc > 0.05:
        return 'Alta (5-10%)'
    elif sc > 0.02:
        return 'Media (2-5%)'
    elif sc > 0.005:
        return 'Baja (0.5-2%)'
    else:
        return 'Muy baja (<0.5%)'


def _generar_png(puntos, quiebres, dir_salida):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    ruta_png = os.path.join(dir_salida, 'perfil_longitudinal.png')

    d = np.array([p['distancia_m'] for p in puntos]) / 1000
    z = np.array([p['z_msnm'] for p in puntos])
    pend = np.array([p['pendiente_m_m'] for p in puntos])

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True,
                                     gridspec_kw={'height_ratios': [3, 1]})

    # Perfil
    ax1.plot(d, z, 'b-', linewidth=1.5, label='Perfil longitudinal')
    ax1.fill_between(d, min(z), z, alpha=0.15, color='blue')

    for q in quiebres:
        d_q = q['distancia_m'] / 1000
        z_q = q['z_msnm']
        color = 'red' if q['tipo'] == 'knickpoint' else 'orange'
        ax1.plot(d_q, z_q, 'o', color=color, markersize=6, zorder=5)
        ax1.axvline(x=d_q, color=color, linestyle=':', alpha=0.3)

    ax1.set_ylabel('Elevacion (msnm)')
    ax1.set_title('Perfil Longitudinal — Cauce Principal')
    ax1.legend(loc='upper right')
    ax1.grid(True, alpha=0.3)

    # Pendiente local
    ax2.plot(d, pend * 100, 'r-', linewidth=0.8, alpha=0.7)
    ax2.set_xlabel('Distancia desde el punto de salida (km)')
    ax2.set_ylabel('Pendiente (%)')
    ax2.set_title('Pendiente local')
    ax2.grid(True, alpha=0.3)

    # Horizonte de quiebres en pendiente
    for q in quiebres:
        d_q = q['distancia_m'] / 1000
        ax2.axvline(x=d_q, color='gray', linestyle=':', alpha=0.3)

    plt.tight_layout()
    plt.savefig(ruta_png, dpi=150, bbox_inches='tight')
    plt.close()
    return ruta_png
