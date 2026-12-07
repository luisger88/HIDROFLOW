"""R4-C3-0: inspección de solo lectura de capas de suelos/coberturas.
Uso: python inspeccionar_capas.py listar <gdb>...
     python inspeccionar_capas.py capa <ruta> [<capa>] [campos_valores_unicos,...]
Compara la extensión con el dominio IDF (HF_IDF_RED_EPM_2024, casco convexo + margen).
"""
import sys, json
from pathlib import Path
import pyogrio, geopandas as gpd, shapely
from shapely.geometry import box

REPO = Path(r"D:\HidroFlow-R0\07_TOOLBOX")
sys.path.insert(0, str(REPO))
from hf_geo.thiessen_idf import leer_red  # noqa: E402
from shapely.geometry import MultiPoint  # noqa: E402

def dominio_idf():
    red = leer_red(REPO / "datos_gobernados" / "HF_IDF_RED_EPM_2024.json")
    pts = MultiPoint([(e["x"], e["y"]) for e in red["estaciones"]])
    return pts.convex_hull.buffer(red["margen_m"])  # EPSG:32618

def listar(gdbs):
    for g in gdbs:
        print("==", g)
        for nombre, tipo in pyogrio.list_layers(g):
            try:
                info = pyogrio.read_info(g, layer=nombre)
                print(f"  {nombre:45s} {str(tipo):18s} n={info['features']} crs={str(info['crs'])[:40]}")
            except Exception as e:
                print(f"  {nombre:45s} {tipo} ERROR {e}")

def capa(ruta, nombre=None, campos_unicos=()):
    info = pyogrio.read_info(ruta, layer=nombre)
    print("ruta:", ruta, "| capa:", nombre)
    print("crs:", info["crs"], "| n:", info["features"], "| geom:", info["geometry_type"])
    print("campos:", list(info["fields"]))
    print("bounds:", info.get("total_bounds"))
    gdf = pyogrio.read_dataframe(ruta, layer=nombre)
    dom = dominio_idf()
    g32 = gdf.to_crs("EPSG:32618")
    b = g32.total_bounds
    print("bounds EPSG:32618:", [round(v) for v in b])
    sel = g32[g32.intersects(dom)]
    cubierto = shapely.union_all(shapely.make_valid(sel.geometry.values)).intersection(dom).area
    print(f"dominio IDF: {dom.area/1e6:.1f} km2; cubierto por la capa: {cubierto/1e6:.1f} km2 "
          f"({cubierto/dom.area*100:.1f} %)")
    for c in campos_unicos:
        if c in gdf.columns:
            vc = sel[c].value_counts(dropna=False)
            print(f"-- {c}: {len(vc)} valores en el dominio; primeros:")
            print(vc.head(40).to_string())
    print("-- muestra de 3 registros:")
    print(gdf.drop(columns="geometry").head(3).T.to_string()[:4000])

if __name__ == "__main__":
    if sys.argv[1] == "listar":
        listar(sys.argv[2:])
    else:
        campos = sys.argv[4].split(",") if len(sys.argv) > 4 else ()
        lyr = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
        capa(sys.argv[2], lyr, campos)
