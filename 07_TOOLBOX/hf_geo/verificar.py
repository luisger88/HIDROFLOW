"""Verificacion de entradas y salidas del pipeline HF-GEO."""

import os


def verificar_entradas(ruta_mdt: str, lon: float, lat: float) -> list[str]:
    """Verifica que las entradas sean validas. Devuelve lista de errores."""
    errores = []
    if not os.path.isfile(ruta_mdt):
        errores.append(f"MDT no encontrado: {ruta_mdt}")
    if not (-180 <= lon <= 180):
        errores.append(f"Longitud fuera de rango: {lon}")
    if not (-90 <= lat <= 90):
        errores.append(f"Latitud fuera de rango: {lat}")
    return errores


def verificar_salida_cuenca(ruta_cuenca: str) -> list[str]:
    """Verifica que el raster de cuenca sea valido."""
    errores = []
    if not os.path.isfile(ruta_cuenca):
        errores.append(f"No se genero cuenca.tif: {ruta_cuenca}")
        return errores
    try:
        import rasterio
        with rasterio.open(ruta_cuenca) as src:
            arr = src.read(1)
            n = (arr > 0).sum()
            if n == 0:
                errores.append("Cuenca vacia: 0 pixeles validos")
    except Exception as e:
        errores.append(f"Error al leer cuenca.tif: {e}")
    return errores
