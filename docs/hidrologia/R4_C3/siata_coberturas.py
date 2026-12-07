"""R4-C3-3b (B): serie SIATA "Coberturas del Suelo" 2019-2026 por cuenca (solo lectura, solo contraste).

Uso: python -I siata_coberturas.py <carpeta_cuencas> <salida_dir> [<carpeta_siata>] [<amva.shp>]
  <carpeta_cuencas>: la del paso 1 del README (IGUANA, V1, V2 con geojson/cuenca.geojson)
  <carpeta_siata> por defecto: D:\\HidroFlow\\01_DEM_HIDRO\\COBERTURA_SIATA_LCLU
  <amva.shp> por defecto: el .shp registrado en HF_FUENTES_CN (cobertura_amva_2022_2023)

Fuente: HF_FUENTES_CN → cobertura_siata_lclu_2019_2026 (rol contraste; DOI 10.83041/DPUYLE v1.1).
Verifica antes de leer: SHA-256 de cuenca.geojson (línea base del README), del MANIFIESTO_SHA256.csv de
SIATA y de cada GeoJSON (registrados en HF_FUENTES_CN), y de .shp/.dbf de la capa AMVA.

Para cada cuenca y año: área por clase SIATA (Codigo 0-5) en EPSG:32618, sobre la geometría (no el campo
Area_ha). Clase urbana/artificial = Codigo 0 (1.1.1) + 1 (1.1.2), agregadas como recomienda el documento
fuente para la expansión urbana. Crecimiento 2022→2026 en ha y en %. Contraste 2022: urbano SIATA frente a la
suma de clases CORINE 1.x de la capa AMVA 2022-2023 (y frente a 1.1.1 + 1.1.2), con el área de solape.

No calcula CN, no propone umbral ni cambio de CN y no modifica ninguna tabla.
Escribe <salida_dir>/siata_coberturas.json (la consola es siata_coberturas.txt).
"""
import csv
import hashlib
import json
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import pyogrio
import shapely

warnings.filterwarnings("ignore")
REPO = Path(r"D:\HidroFlow-R0\07_TOOLBOX")  # igual que los demás scripts de R4_C3: se copia a una carpeta temporal
sys.path.insert(0, str(REPO))
from hf_geo import catalogo_cn as cc  # noqa: E402
from hf_geo import mapeo_corine_n3 as mc  # noqa: E402

CUENCAS = Path(sys.argv[1])
OUT = Path(sys.argv[2])
SIATA = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(r"D:\HidroFlow\01_DEM_HIDRO\COBERTURA_SIATA_LCLU")
ID_SIATA, ID_AMVA = "cobertura_siata_lclu_2019_2026", "cobertura_amva_2022_2023"
ANIOS = list(range(2019, 2027))
CRS = "EPSG:32618"
URBANO = (0, 1)
SHA_CUENCAS = {  # README, paso 1
    "IGUANA": "61e290d6ca6b27071d4a107c7ce6f498adb4107382ae21162a1223101eccf43e",
    "V1": "b4707a1f07fc98377cfa10b0620787bd820dde3c53f35991cdc2c551bc301d34",
    "V2": "26ccc5f5c35d8a5c8bc134c726984a9d85547fcc72fa3f4246634c243993a043",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def exigir_sha(p: Path, esperado: str):
    s = sha256(p)
    if s != esperado:
        raise SystemExit(f"SHA-256 de {p} = {s}, se esperaba {esperado}")
    return s


def cuencas():
    out = {}
    for k, esperado in SHA_CUENCAS.items():
        p = CUENCAS / k / "geojson" / "cuenca.geojson"
        exigir_sha(p, esperado)
        g = gpd.read_file(p).to_crs(CRS)
        out[k] = shapely.union_all(shapely.make_valid(g.geometry.values))
    return out


def verificar_siata(fuente: dict) -> dict:
    exigir_sha(SIATA / Path(fuente["manifiesto"]["archivo"]).name, fuente["manifiesto"]["sha256"])
    with open(SIATA / "MANIFIESTO_SHA256.csv", encoding="utf-8-sig", newline="") as f:
        man = {r["Archivo"]: r["SHA256"].lower() for r in csv.DictReader(f)}
    shas = {}
    for a in fuente["archivos"]:
        n = Path(a["archivo"]).name
        if man.get(n) != a["sha256"]:
            raise SystemExit(f"{n}: el manifiesto y HF_FUENTES_CN no coinciden")
        if n.endswith(".geojson"):
            shas[n] = exigir_sha(SIATA / n, a["sha256"])
    return shas


def leer_siata(anio: int, bbox4326):
    f = SIATA / f"LCLU_ValleAburra_{anio}_amva.geojson"
    g = pyogrio.read_dataframe(f, columns=["Codigo", "Cobertura", "Corine", "Fecha"], bbox=bbox4326)
    if str(g.crs).upper() not in ("EPSG:4326", "OGC:CRS84"):
        raise SystemExit(f"{f.name}: CRS {g.crs}, el documento fuente declara EPSG:4326")
    if set(g.Fecha.astype(str)) != {str(anio)}:
        raise SystemExit(f"{f.name}: Fecha {sorted(set(g.Fecha.astype(str)))} distinta de {anio}")
    g = g.to_crs(CRS)
    g["geometry"] = shapely.make_valid(g.geometry.values)
    return g


def areas_por(gdf, campo, cu):
    s = gdf[gdf.intersects(cu)].copy()
    s["geometry"] = s.geometry.intersection(cu)
    s["a"] = s.geometry.area
    return s, {k: float(v) for k, v in s.groupby(campo).a.sum().items()}


def main():
    fuentes = cc.cargar_fuentes()
    f_siata, f_amva = cc.fuente(fuentes, ID_SIATA), cc.fuente(fuentes, ID_AMVA)
    shas = verificar_siata(f_siata)
    amva = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(
        next(a["archivo"] for a in f_amva["archivos"] if a["archivo"].endswith(".shp")))
    for a in f_amva["archivos"]:
        if a["archivo"].endswith((".shp", ".dbf")):
            exigir_sha(amva.with_suffix(Path(a["archivo"]).suffix), a["sha256"])
    cu = cuencas()
    todas = shapely.union_all(list(cu.values()))
    bbox = tuple(gpd.GeoSeries([todas.buffer(200)], crs=CRS).to_crs("EPSG:4326").total_bounds)
    leyenda, res = {}, {k: {"area_ha": round(v.area / 1e4, 2), "anios": {}} for k, v in cu.items()}
    urb_geom = {}
    for anio in ANIOS:
        g = leer_siata(anio, bbox)
        for (c, n, cor), _ in g.groupby(["Codigo", "Cobertura", "Corine"]):
            leyenda.setdefault(int(c), {"clase": n, "corine": cor})
        for k, geom in cu.items():
            s, a = areas_por(g, "Codigo", geom)
            A = geom.area
            res[k]["anios"][anio] = {
                "ha": {int(c): round(v / 1e4, 2) for c, v in sorted(a.items())},
                "pct": {int(c): round(v / A * 100, 2) for c, v in sorted(a.items())},
                "cubierto_pct": round(sum(a.values()) / A * 100, 2),
                "urbano_ha": round(sum(a.get(c, 0.0) for c in URBANO) / 1e4, 2),
                "urbano_pct": round(sum(a.get(c, 0.0) for c in URBANO) / A * 100, 2)}
            if anio == 2022:
                urb_geom[k] = shapely.union_all(s[s.Codigo.isin(URBANO)].geometry.values)
    for k in cu:
        y = res[k]["anios"]
        d = {}
        for nombre, clases in (("urbano_0_1", URBANO), ("continuo_0", (0,)), ("discontinuo_1", (1,))):
            if clases == URBANO:  # mismo redondeo que urbano_ha
                a0, a1 = y[2022]["urbano_ha"], y[2026]["urbano_ha"]
            else:
                a0 = sum(y[2022]["ha"].get(c, 0.0) for c in clases)
                a1 = sum(y[2026]["ha"].get(c, 0.0) for c in clases)
            d[nombre] = {"ha_2022": round(a0, 2), "ha_2026": round(a1, 2), "delta_ha": round(a1 - a0, 2),
                         "delta_pct_relativo": round((a1 - a0) / a0 * 100, 2) if a0 else None,
                         "delta_pp_de_la_cuenca": round((a1 - a0) / res[k]["area_ha"] * 100, 2)}
        res[k]["crecimiento_2022_2026"] = d
    # Contraste 2022: SIATA urbano (0 + 1) frente a CORINE 1.x de AMVA 2022-2023
    mapeo = mc.cargar_mapeo()
    # Filtro en memoria (no bbox de GDAL): el .sbn/.sbx de la capa AMVA solo está en la nube (igual que producir_hsg)
    am = pyogrio.read_dataframe(str(amva), columns=["N3_COBERT", "OBSERV"])
    x0, y0, x1, y1 = gpd.GeoSeries([todas.buffer(200)], crs=CRS).to_crs(am.crs).total_bounds
    am = am.cx[x0:x1, y0:y1].to_crs(CRS)
    am["geometry"] = shapely.make_valid(am.geometry.values)
    am["COD"] = [mc.codigo_amva(mapeo, a, b) for a, b in zip(am.N3_COBERT.fillna(""), am.OBSERV.fillna(""))]
    for k, geom in cu.items():
        s, a = areas_por(am, "COD", geom)
        A = geom.area
        uno = {c: v for c, v in a.items() if c.startswith("1.")}
        a11 = sum(v for c, v in uno.items() if c in ("1.1.1", "1.1.2"))
        u1x = shapely.union_all(s[s.COD.str.startswith("1.")].geometry.values)
        su = res[k]["anios"][2022]["urbano_ha"]
        res[k]["contraste_2022_amva"] = {
            "amva_cubierto_pct": round(sum(a.values()) / A * 100, 2),
            "amva_1x_ha": round(sum(uno.values()) / 1e4, 2), "amva_1x_pct": round(sum(uno.values()) / A * 100, 2),
            "amva_1x_por_clase_ha": {c: round(v / 1e4, 2) for c, v in sorted(uno.items())},
            "amva_111_112_ha": round(a11 / 1e4, 2), "amva_111_112_pct": round(a11 / A * 100, 2),
            "amva_111_ha": round(a.get("1.1.1", 0.0) / 1e4, 2), "amva_112_ha": round(a.get("1.1.2", 0.0) / 1e4, 2),
            "siata_urbano_2022_ha": su, "siata_urbano_2022_pct": res[k]["anios"][2022]["urbano_pct"],
            "siata_0_2022_ha": res[k]["anios"][2022]["ha"].get(0, 0.0),
            "siata_1_2022_ha": res[k]["anios"][2022]["ha"].get(1, 0.0),
            "diferencia_siata_menos_amva_1x_ha": round(su - sum(uno.values()) / 1e4, 2),
            "solape_siata_urbano_y_amva_1x_ha": round(urb_geom[k].intersection(u1x).area / 1e4, 2)}
    out = {"fuente": {"id": ID_SIATA, "doi": f_siata["dataset"]["doi"], "version": f_siata["dataset"]["version"],
                      "geojson_sha256": shas},
           "contraste_con": {"id": ID_AMVA, "archivo": amva.name},
           "cuencas_sha256": SHA_CUENCAS, "crs_area": CRS, "clase_urbana": "Codigo 0 (1.1.1) + 1 (1.1.2)",
           "leyenda": {c: leyenda[c] for c in sorted(leyenda)}, "cuencas": res}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "siata_coberturas.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                               encoding="utf-8", newline="\n")
    print(f"{ID_SIATA} (doi {out['fuente']['doi']} v{out['fuente']['version']}): 8 GeoJSON con SHA-256 verificado; "
          f"cuencas con SHA-256 de la línea base; AMVA .shp/.dbf verificados")
    print("Leyenda:", "; ".join(f"{c} {v['clase']} ({v['corine']})" for c, v in out["leyenda"].items()))
    for k, r in res.items():
        print(f"\n== {k} ({r['area_ha']} ha) · % de la cuenca por clase (Codigo 0-5) y urbano 0+1")
        for anio, y in r["anios"].items():
            print(f"  {anio}  " + "  ".join(f"{c}:{y['pct'].get(c, 0.0):6.2f}" for c in range(6))
                  + f"  | urbano {y['urbano_ha']:8.2f} ha {y['urbano_pct']:6.2f} % | cubierto {y['cubierto_pct']} %")
        for n, d in r["crecimiento_2022_2026"].items():
            print(f"  2022→2026 {n:14s} {d['ha_2022']:8.2f} → {d['ha_2026']:8.2f} ha  Δ {d['delta_ha']:+8.2f} ha "
                  f"({d['delta_pct_relativo']:+.2f} % relativo; {d['delta_pp_de_la_cuenca']:+.2f} pp de la cuenca)")
        c = r["contraste_2022_amva"]
        print(f"  2022 SIATA urbano {c['siata_urbano_2022_ha']} ha ({c['siata_urbano_2022_pct']} %) frente a AMVA 1.x "
              f"{c['amva_1x_ha']} ha ({c['amva_1x_pct']} %) y AMVA 1.1.1+1.1.2 {c['amva_111_112_ha']} ha "
              f"({c['amva_111_112_pct']} %) · solape {c['solape_siata_urbano_y_amva_1x_ha']} ha · "
              f"1.1.1 {c['siata_0_2022_ha']} / {c['amva_111_ha']} · 1.1.2 {c['siata_1_2022_ha']} / {c['amva_112_ha']}")
        print(f"     AMVA 1.x por clase (ha): {c['amva_1x_por_clase_ha']}")


if __name__ == "__main__":
    main()
