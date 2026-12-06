"""M08: Curva Hipsometrica — distribucion de elevaciones y curva A/Amax vs H/Hmax."""

import os
import time
import numpy as np
import csv
from hf_geo.io_raster import leer_raster_con_meta


def ejecutar(
    ruta_fill: str,
    ruta_cuenca: str,
    dir_salida: str,
    n_franjas: int = 50,
    generar_png: bool = True,
) -> dict:
    """Calcula la curva hipsometrica y exporta CSV + PNG (opcional)."""
    t0 = time.perf_counter()
    resultados = {'archivos': {}, 'errores': []}

    arr_dem, meta_dem = leer_raster_con_meta(ruta_fill)
    arr_cuenca, _ = leer_raster_con_meta(ruta_cuenca)
    res_x, res_y = meta_dem['res']
    area_pixel_km2 = res_x * res_y / 1e6

    mask = arr_cuenca > 0
    elev = arr_dem[mask]
    if len(elev) == 0:
        resultados['errores'].append('Cuenca vacia')
        return resultados

    hmin = float(np.min(elev))
    hmax = float(np.max(elev))
    area_total_km2 = len(elev) * area_pixel_km2

    # Franjas altimetricas
    bordes = np.linspace(hmin, hmax, n_franjas + 1)
    franjas = []
    for i in range(n_franjas):
        h_lo = float(bordes[i])
        h_hi = float(bordes[i + 1])
        n_pix = int(np.sum((elev >= h_lo) & (elev < h_hi)))
        franjas.append({
            'h_min_m': round(h_lo, 1),
            'h_max_m': round(h_hi, 1),
            'h_medio_m': round((h_lo + h_hi) / 2, 1),
            'area_km2': round(n_pix * area_pixel_km2, 4),
        })

    # Curva: area SOBRE cada cota (acumulado descendente)
    curva = []
    for i in range(n_franjas + 1):
        h = float(bordes[i])
        n_sobre = int(np.sum(elev >= h))
        a_rel = n_sobre / len(elev)
        h_rel = (h - hmin) / (hmax - hmin) if hmax > hmin else 0.0
        curva.append({
            'h_msnm': round(h, 1),
            'h_rel': round(h_rel, 4),
            'a_rel': round(a_rel, 4),
            'area_km2': round(n_sobre * area_pixel_km2, 4),
        })

    # Integral hipsometrica (trapezoidal)
    h_vals = np.array([c['h_rel'] for c in curva])
    a_vals = np.array([c['a_rel'] for c in curva])
    hi = float(np.trapz(a_vals, h_vals))

    # Clasificacion Strahler
    if hi > 0.60:
        fase = 'Juventud'
    elif hi >= 0.35:
        fase = 'Madurez'
    else:
        fase = 'Vejez'

    # Exportar CSV
    ruta_csv = os.path.join(dir_salida, 'curva_hipsometrica.csv')
    with open(ruta_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['h_msnm', 'h_rel', 'a_rel', 'area_km2'])
        for c in curva:
            writer.writerow([c['h_msnm'], c['h_rel'], c['a_rel'], c['area_km2']])
    resultados['archivos']['curva_csv'] = ruta_csv

    # Exportar PNG (si matplotlib disponible)
    if generar_png:
        try:
            ruta_png = _generar_png(curva, franjas, hmin, hmax, hi, fase, dir_salida)
            if ruta_png:
                resultados['archivos']['curva_png'] = ruta_png
        except Exception as e:
            resultados['errores'].append(f'PNG: {e}')

    resultados['hipsometria'] = {
        'integral_hipsometrica': round(hi, 4),
        'fase_evolutiva': fase,
        'hmin_msnm': round(hmin, 1),
        'hmax_msnm': round(hmax, 1),
        'area_total_km2': round(area_total_km2, 4),
        'n_franjas': n_franjas,
        'franjas': franjas,
        'curva_relativa': [{'h_rel': c['h_rel'], 'a_rel': c['a_rel']} for c in curva],
    }
    resultados['duracion_s'] = round(time.perf_counter() - t0, 2)
    resultados['ok'] = len(resultados['errores']) == 0
    return resultados


def _generar_png(curva, franjas, hmin, hmax, hi, fase, dir_salida):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    ruta_png = os.path.join(dir_salida, 'curva_hipsometrica.png')

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Curva A/Amax vs Hrel
    h_vals = [c['h_rel'] for c in curva]
    a_vals = [c['a_rel'] for c in curva]
    ax1.plot(a_vals, h_vals, 'b-', linewidth=2, label='Curva hipsometrica')
    ax1.fill_betweenx(h_vals, 0, a_vals, alpha=0.3, color='blue')
    ax1.axhline(y=hi, color='red', linestyle='--', label=f'HI = {hi:.3f} ({fase})')
    ax1.set_xlabel('A / Amax')
    ax1.set_ylabel('H / Hmax')
    ax1.set_title(f'Curva Hipsometrica — HI = {hi:.3f} ({fase})')
    ax1.legend()
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1)
    ax1.grid(True, alpha=0.3)

    # Histograma de areas por franja altimetrica
    h_medios = [f['h_medio_m'] for f in franjas]
    areas = [f['area_km2'] for f in franjas]
    ax2.barh(h_medios, areas, height=(hmax - hmin) / len(franjas) * 0.9,
             color='steelblue', edgecolor='white', alpha=0.8)
    ax2.set_xlabel('Area (km2)')
    ax2.set_ylabel('Elevacion (msnm)')
    ax2.set_title('Distribucion de areas por franja altimetrica')
    ax2.grid(True, alpha=0.3, axis='x')

    plt.tight_layout()
    plt.savefig(ruta_png, dpi=150, bbox_inches='tight')
    plt.close()
    return ruta_png
