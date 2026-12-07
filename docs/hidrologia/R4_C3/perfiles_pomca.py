"""R4-C3-0b: contraste de la regla HSG con los perfiles PuntoMuestreoSuelo del POMCA (solo lectura).
Uso: python perfiles_pomca.py <carpeta_cuencas>
Para cada perfil: unidad del mapa Suelo que lo contiene (OBSERV), drenaje natural y profundidad efectiva
(dominios Dom_DreSuelo / Dom_ProfEfec de la GDB) y si cae en La Iguana, V1 o V2.
"""
import sys, warnings
from pathlib import Path
import geopandas as gpd, pyogrio, shapely

warnings.filterwarnings("ignore")
G = r"D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb"
DREN = {21101: "Pantanoso", 21102: "Muy pobre", 21103: "Pobre", 21104: "Imperfecto", 21105: "Moderado",
        21106: "Bien drenado", 21107: "Mod. excesivo", 21108: "Excesivo"}
PROF = {22101: "N/D", 22102: "<25", 22103: "25-50", 22104: "50-75", 22105: "75-100", 22106: "100-150", 22107: ">150"}
pt = pyogrio.read_dataframe(G, layer="PuntoMuestreoSuelo").set_crs("EPSG:3116", allow_override=True)
pt["geometry"] = shapely.force_2d(pt.geometry.values)
su = pyogrio.read_dataframe(G, layer="Suelo").set_crs("EPSG:3116", allow_override=True)
su["geometry"] = shapely.make_valid(shapely.force_2d(su.geometry.values))
j = gpd.sjoin(pt, su[["OBSERV", "SIMB_U_CAR", "geometry"]], how="left", predicate="within", rsuffix="m")
j["dren"] = j.DRENAJE_N.map(DREN)
j["prof"] = j.PROF_EFEC.map(PROF)
j["cuenca"] = ""
for k in ("IGUANA", "V1", "V2"):
    cu = gpd.read_file(Path(sys.argv[1]) / k / "geojson" / "cuenca.geojson").to_crs("EPSG:3116").union_all()
    j.loc[j.within(cu), "cuenca"] = k
print(j.groupby(["OBSERV", "dren", "prof"], dropna=False).size().to_string())
print("\nperfiles dentro de las cuencas:")
print(j[j.cuenca != ""][["cuenca", "ID_PER_SUE", "OBSERV", "COMP_TAXO", "dren", "prof"]].to_string())
print("\nresumen prof. efectiva en unidades MKA/AKB/MQA (asignadas B):")
print(j[j.OBSERV.isin(["MKA", "AKB", "MQA"])].prof.value_counts().to_string())
if len(sys.argv) > 2:  # perfiles POMCA dentro de las UCS del IGAC (criterio de evidencia de la decisión 4)
    ig = pyogrio.read_dataframe(sys.argv[2], encoding="utf-8")[["UCS", "geometry"]]
    ig["geometry"] = shapely.make_valid(ig.geometry.values)
    k = gpd.sjoin(j.drop(columns=["index_m"], errors="ignore"), ig, how="left", predicate="within", rsuffix="ig")
    print("\nperfiles POMCA por UCS del IGAC:")
    print(k.groupby(["UCS", "dren", "prof"], dropna=False).size().to_string())
