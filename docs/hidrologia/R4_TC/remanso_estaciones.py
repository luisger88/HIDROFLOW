"""remanso_estaciones.py — R4-TC-1, supuesto S2: ¿puede el cauce receptor remansar la estación?

Desde la celda de salida de cada cuenca de estación (hf_geo delimitar; rasters en <dir>/E<cod>/temp) sigue la
dirección D8 aguas abajo hasta la primera celda cuya acumulación es ≥ 5 veces la de la estación (confluencia con un
cauce mayor). Reporta distancia, desnivel y pendiente media del tramo. Lectura: para que el receptor remanse la
estación, su lámina tendría que subir más que ese desnivel; un desnivel de varios metros en un tramo corto hace el
remanso desde el receptor poco plausible. Las estructuras locales (coberturas, puentes, gradas) NO se ven en un DEM
de 30 m: quedan por verificar en sitio o con SIATA.

Uso: python remanso_estaciones.py --cuencas <dir con E333, E238, E754, E182> --salida remanso_tc1.json
"""
import argparse
import json
from pathlib import Path

import numpy as np
import rasterio

D8 = {1: (-1, 1), 2: (0, 1), 4: (1, 1), 8: (1, 0), 16: (1, -1), 32: (0, -1), 64: (-1, -1), 128: (-1, 0)}
FACTOR = 5


def revisar(dir_cuenca: Path) -> dict:
    t = dir_cuenca / "temp"
    with rasterio.open(t / "flowdir.tif") as ds:
        fd = ds.read(1)
        res = ds.res[0]
    with rasterio.open(t / "flowacc.tif") as ds:
        fa = ds.read(1)
    with rasterio.open(t / "fill.tif") as ds:
        z = ds.read(1)
    with rasterio.open(t / "cuenca.tif") as ds:
        cu = ds.read(1) > 0
    r, c = np.unravel_index(int(np.argmax(np.where(cu, fa, -1))), fa.shape)
    acc0, z0 = float(fa[r, c]), float(z[r, c])
    dist = 0.0
    for _ in range(100000):
        d = int(fd[r, c])
        if d not in D8:
            return {"resultado": "sin_salida_en_el_raster", "distancia_m": round(dist, 1)}
        dr, dc = D8[d]
        r, c = r + dr, c + dc
        if not (0 <= r < fa.shape[0] and 0 <= c < fa.shape[1]):
            return {"resultado": "sale_del_raster", "distancia_m": round(dist, 1)}
        dist += res * (2 ** 0.5 if dr and dc else 1)
        if fa[r, c] >= FACTOR * acc0:
            dz = z0 - float(z[r, c])
            return {"resultado": "confluencia", "acumulacion_estacion_celdas": int(acc0),
                    "acumulacion_receptor_celdas": int(fa[r, c]), "distancia_m": round(dist, 1),
                    "desnivel_m": round(dz, 1), "pendiente_media_m_m": round(dz / dist, 4) if dist else None}
    return {"resultado": "no_encontrada"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cuencas", required=True)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    out = {"criterio": f"primera celda aguas abajo con acumulación ≥ {FACTOR}× la de la estación (D8, DEM GLO-30)",
           "estructuras": "no detectables con el DEM: por verificar en sitio o con SIATA", "estaciones": {}}
    for d in sorted(Path(a.cuencas).glob("E*")):
        out["estaciones"][d.name[1:]] = revisar(d)
    Path(a.salida).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
