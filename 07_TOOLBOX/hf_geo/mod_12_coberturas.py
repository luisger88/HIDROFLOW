"""M12: Coberturas — genera coberturas.json desde CAPA_COBERTURA + cuenca.geojson.

Contrato de salida:
[
  { "clase_hf": "Urbano", "area_ha": 3.2, "area_km2": 0.032, "porcentaje": 30.4 },
  ...
]
Regla: Σ porcentaje = 100 (normalizado por el área recortada real).
Taxonomía: 34 clases CORINE N3 → 8 clases HF (HF-COVER-007).
"""

import os
import json
import time

import geopandas as gpd
from shapely.errors import TopologicalError

# ═══════════════════════════════════════════════════════════
# Taxonomía HF: reclasificación 34 clases CORINE N3 → 8 clases HF
# ═══════════════════════════════════════════════════════════

_CLASES_HF = [
    "Urbano",
    "Bosque",
    "Matorral",
    "Herbazal",
    "Pastos",
    "Cultivos",
    "Suelo desnudo",
    "Agua",
]


def _reclasificar_n3(n3: str) -> str:
    """Reclasifica una clase CORINE N3 a una de las 8 clases HF."""
    if n3 is None:
        return "Desconocido"
    c = n3.lower()
    if any(k in c for k in ("urbano", "industrial", "vial", "recreativa",
                            "extracción minera", "extraccion minera", "zonas verdes urbanas")):
        return "Urbano"
    if any(k in c for k in ("bosque", "forestal", "agroforestal")):
        return "Bosque"
    if any(k in c for k in ("arbustal", "vegetación secundaria", "vegetacion secundaria")):
        return "Matorral"
    if "herbazal" in c:
        return "Herbazal"
    if "pasto" in c or "mosaico de pastos" in c or "mosaico de cultivos, pastos" in c:
        return "Pastos"
    if any(k in c for k in ("cultivo", "mosaico de cultivos")):
        return "Cultivos"
    if any(k in c for k in ("tierras desnudas", "afloramiento")):
        return "Suelo desnudo"
    if any(k in c for k in ("agua", "ríos", "rios", "lagunas", "lagos", "ciénagas", "cienagas")):
        return "Agua"
    return "Desconocido"


# ═══════════════════════════════════════════════════════════
# Productor de coberturas
# ═══════════════════════════════════════════════════════════

def ejecutar(
    cuenca_geojson: str,
    capa_cobertura: str,
    dir_salida: str,
) -> dict:
    """Genera coberturas.json a partir de la cuenca delimitada y una capa de coberturas.

    Entradas:
        cuenca_geojson: ruta al cuenca.geojson producido por HF-GEO (M05/M07).
        capa_cobertura: ruta a un SHP/GPKG de coberturas (CAPA_COBERTURA genérico).
        dir_salida:     directorio de salida del caso (junto a parametros.json).

    Salida:
        {dir_salida}/coberturas.json  — contrato CLASE_HF/AREA_HA/AREA_KM2/PORCENTAJE.

    Devuelve:
        {'archivo': ruta, 'ok': bool, 'errores': [...], 'resumen': [...]}
    """
    t0 = time.perf_counter()
    resultados = {'archivo': None, 'ok': False, 'errores': [], 'resumen': []}

    if not os.path.isfile(cuenca_geojson):
        resultados['errores'].append(f'cuenca.geojson no existe: {cuenca_geojson}')
        return resultados
    if not os.path.isfile(capa_cobertura):
        resultados['errores'].append(f'capa de cobertura no existe: {capa_cobertura}')
        return resultados

    try:
        cuenca = gpd.read_file(cuenca_geojson)
        if cuenca.empty:
            resultados['errores'].append('cuenca.geojson vacío')
            return resultados

        coberturas = gpd.read_file(capa_cobertura)
        if coberturas.empty:
            resultados['errores'].append('capa de coberturas vacía')
            return resultados

        # Reproyectar la cuenca al CRS de la capa de coberturas (portable).
        if cuenca.crs is None or coberturas.crs is None:
            resultados['errores'].append('CRS no definido en cuenca o coberturas')
            return resultados
        if cuenca.crs != coberturas.crs:
            cuenca = cuenca.to_crs(coberturas.crs)

        # Identificar campo de clase N3 (fallback: N2_COBERT o N1_COBERT).
        campo_clase = None
        for cand in ('N3_COBERT', 'N2_COBERT', 'N1_COBERT'):
            if cand in coberturas.columns:
                campo_clase = cand
                break
        if campo_clase is None:
            # Fallback: usar la primera columna de texto no geométrica.
            for col in coberturas.columns:
                if col != 'geometry' and coberturas[col].dtype == object:
                    campo_clase = col
                    break
        if campo_clase is None:
            resultados['errores'].append('no se encontró campo de clase en la capa de coberturas')
            return resultados

        # Clip espacial (intersección recortada) a la cuenca.
        try:
            clip = gpd.overlay(coberturas, cuenca, how='intersection')
        except TopologicalError:
            coberturas = coberturas.buffer(0)
            clip = gpd.overlay(gpd.GeoDataFrame(coberturas, crs=coberturas.crs),
                               cuenca.buffer(0), how='intersection')

        if clip.empty:
            resultados['errores'].append('sin coberturas dentro de la cuenca')
            return resultados

        # Reclasificar N3 → clase HF.
        clip['clase_hf'] = clip[campo_clase].apply(_reclasificar_n3)

        # Áreas por clase (m² → ha → km²) y porcentajes.
        clip['area_ha'] = clip.geometry.area / 10000.0
        agrup = clip.groupby('clase_hf')['area_ha'].sum().reset_index()
        total_ha = float(agrup['area_ha'].sum())

        if total_ha <= 0:
            resultados['errores'].append('área recortada total no positiva')
            return resultados

        resumen = []
        for _, fila in agrup.iterrows():
            clase = fila['clase_hf']
            area_ha = float(fila['area_ha'])
            resumen.append({
                'clase_hf': clase,
                'area_ha': round(area_ha, 2),
                'area_km2': round(area_ha / 100.0, 4),
                'porcentaje': round(area_ha / total_ha * 100.0, 1),
            })

        # Ordenar por porcentaje desc y normalizar Σ% a 100 (ajuste del último).
        resumen.sort(key=lambda r: -r['porcentaje'])
        suma = sum(r['porcentaje'] for r in resumen)
        if suma != 100.0 and resumen:
            resumen[-1]['porcentaje'] = round(resumen[-1]['porcentaje'] + (100.0 - suma), 1)

        ruta_json = os.path.join(dir_salida, 'coberturas.json')
        with open(ruta_json, 'w', encoding='utf-8') as f:
            json.dump(resumen, f, ensure_ascii=False, indent=2)

        resultados['archivo'] = ruta_json
        resultados['ok'] = True
        resultados['resumen'] = resumen
        resultados['total_ha'] = round(total_ha, 2)
        resultados['duracion_s'] = round(time.perf_counter() - t0, 1)
        return resultados

    except Exception as e:
        resultados['errores'].append(f'coberturas: {e}')
        return resultados


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Productor de coberturas HF (M12)')
    parser.add_argument('--cuenca', required=True, help='Ruta a cuenca.geojson')
    parser.add_argument('--cobertura', required=True, help='Ruta a la capa de coberturas (CAPA_COBERTURA)')
    parser.add_argument('--out', required=True, help='Directorio de salida')
    args = parser.parse_args()
    r = ejecutar(args.cuenca, args.cobertura, args.out)
    print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
