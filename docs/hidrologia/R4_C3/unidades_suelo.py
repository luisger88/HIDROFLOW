"""R4-C3-0b: unidades de suelo por cuenca y cobertura del dominio IDF (solo lectura).
Uso: python unidades_suelo.py <carpeta_cuencas> <ruta_igac_shp_con_shx>
Escribe unidades_suelo.json junto al script.
"""
import json, sys, warnings
from pathlib import Path
import pyogrio, geopandas as gpd, shapely
from shapely.geometry import MultiPoint

warnings.filterwarnings("ignore")
REPO = Path(r"D:\HidroFlow-R0\07_TOOLBOX")
sys.path.insert(0, str(REPO))
from hf_geo.thiessen_idf import leer_red  # noqa: E402

POMCA = r"D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb"
CUENCAS = Path(sys.argv[1])
IGAC = sys.argv[2]
OUT = Path(__file__).with_name("unidades_suelo.json")


def dominio_idf():
    red = leer_red(REPO / "datos_gobernados" / "HF_IDF_RED_EPM_2024.json")
    return MultiPoint([(e["x"], e["y"]) for e in red["estaciones"]]).convex_hull.buffer(red["margen_m"])


def cuenca(k):
    g = gpd.read_file(CUENCAS / k / "geojson" / "cuenca.geojson").to_crs("EPSG:32618")
    return shapely.union_all(shapely.make_valid(g.geometry.values))


def cargar():
    p = pyogrio.read_dataframe(POMCA, layer="Suelo")
    p = p.set_crs("EPSG:3116", allow_override=True).to_crs("EPSG:32618")  # CRS compuesto 3116 + vertical
    p["geometry"] = shapely.make_valid(shapely.force_2d(p.geometry.values))
    p["clave"] = p["OBSERV"].str.strip().replace("", "(vacío)")
    i = pyogrio.read_dataframe(IGAC, encoding="utf-8").to_crs("EPSG:32618")
    i["geometry"] = shapely.make_valid(i.geometry.values)
    i = i.rename(columns={"CARACTERÍ": "CARACT", "LITOLOGÍA": "LITO"})
    i["clave"] = i["UCS_F"].str.strip()
    return {"POMCA": (p, ["OBSERV", "ID_UN_GEOM", "SIMB_U_CAR", "RES_TAX_UC", "CARACT_SUE", "CARACT_TR", "CL_HIDROL"]),
            "IGAC": (i, ["UCS", "UCS_F", "PAISAJE", "CLIMA", "TIPO_RELIE", "LITO", "CARACT", "COMPONENTE", "PORCENTAJE"])}


def main():
    dom = dominio_idf()
    out = {"dominio_idf_km2": round(dom.area / 1e6, 1)}
    for nombre, (gdf, cols) in cargar().items():
        r = {"n": len(gdf)}
        sel = gdf[gdf.intersects(dom)]
        cub = shapely.union_all(sel.geometry.values).intersection(dom).area
        r["dominio_idf_cubierto_pct"] = round(cub / dom.area * 100, 1)
        r["cuencas"] = {}
        for k in ("IGUANA", "V1", "V2"):
            cu = cuenca(k)
            s = gdf[gdf.intersects(cu)].copy()
            s["geometry"] = s.geometry.intersection(cu)
            s["a"] = s.geometry.area
            cub_k = shapely.union_all(s.geometry.values).area
            agg = s.groupby("clave").agg(a=("a", "sum"), **{c: (c, "first") for c in cols}).sort_values("a", ascending=False)
            r["cuencas"][k] = {"area_km2": round(cu.area / 1e6, 4), "cubierto_pct": round(cub_k / cu.area * 100, 2),
                               "unidades": [{"clave": idx, "pct": round(row["a"] / cu.area * 100, 2),
                                             **{c: (None if row[c] is None else str(row[c])) for c in cols}}
                                            for idx, row in agg.iterrows()]}
        out[nombre] = r
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for n in ("POMCA", "IGAC"):
        print(n, "dominio IDF:", out[n]["dominio_idf_cubierto_pct"], "%")
        for k, v in out[n]["cuencas"].items():
            print(f"  {k} cubierto {v['cubierto_pct']} %")
            for u in v["unidades"]:
                print(f"     {u['clave']:10s} {u['pct']:6.2f}  {u.get('RES_TAX_UC') or u.get('COMPONENTE')} || {u.get('CARACT_SUE') or u.get('CARACT')}")


if __name__ == "__main__":
    main()
