"""R4-C3-0 · cálculo de diagnóstico (solo lectura de fuentes; salida en scratchpad).

1. mod_12_coberturas (sin modificar) con la capa AMVA 2022-2023 → 8 clases HF.
2. Desglose CORINE N3 por cuenca y % de la cuenca sin cobertura AMVA.
3. Fracciones del ráster Cobertura_18N_2024 (leyenda Esri/IO LULC) por cuenca.
4. % impermeable derivado con supuestos TR-55 explícitos (ilustrativo).
5. Reproducción del CN 79,07 (coberturas96 + HF_HSG_001 + tabla de producir_cn).
6. Envolvente de CN (todo B / todo C / todo D) con la tabla CATALOGO_CN_OFICIAL_001.
"""
import json, sys
from pathlib import Path
import numpy as np, geopandas as gpd, pyogrio, rasterio, rasterio.mask, shapely

sys.path.insert(0, r"D:\HidroFlow-R0\07_TOOLBOX")
from hf_geo import mod_12_coberturas  # noqa: E402

BASE = Path(__file__).parent
CUENCAS = {k: BASE / "cuencas" / k / "geojson" / "cuenca.geojson" for k in ("IGUANA", "V1", "V2")}
AMVA = r"D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp"
RASTER = r"D:\Google earth\Cobertura_18N_20240101-20241231.tif"
COB96 = r"D:\SIG Colombia\Coberturas\coberturas96_wgs84.shp"
HSG001 = {"A": 0.0, "B": 11.4, "C": 88.6, "D": 0.0}
LEYENDA_IO = {1: "Agua", 2: "Árboles", 4: "Vegetación inundada", 5: "Cultivos", 7: "Área construida",
              8: "Suelo desnudo", 9: "Nieve/hielo", 10: "Nubes", 11: "Pastizal/matorral (rangeland)"}

# Supuesto ILUSTRATIVO de % impermeable por clase CORINE N3 (TR-55 Tabla 2-2a como guía).
IMP_N3 = {
    "Tejido urbano continuo": 85, "Tejido urbano discontinuo": 65,
    "Zonas industriales o comerciales": 72, "Red vial, ferroviaria y terrenos asociados": 98,
    "Zonas verdes urbanas": 0, "Instalaciones recreativa": 0, "Zonas de extracción minera": 0,
}
# Tabla de producir_cn.py (D:\HidroFlow, commit 57633c8) y de CATALOGO_CN_OFICIAL_001.
COV96_A_HF = {"Agroecosistema Andino": "Cultivos", "Asentamiento humano capital": "Urbano",
              "Bosque Andino fragmentado": "Bosque", "Bosque Andino": "Bosque", "Bosque Andino plantado": "Bosque"}
TR55_PRODUCIR_CN = {"Urbano": {"A": 77, "B": 85, "C": 90, "D": 92}, "Bosque": {"A": 30, "B": 55, "C": 70, "D": 77},
                    "Cultivos": {"A": 62, "B": 71, "C": 78, "D": 81}}
# CATALOGO_CN_OFICIAL_001 (fila elegida cuando hay dos: Urbano residencial, Pastos en buena condición).
TR55_CAT = {"Urbano": {"B": 85, "C": 90, "D": 92}, "Bosque": {"B": 55, "C": 70, "D": 77},
            "Matorral": {"B": 48, "C": 65, "D": 73}, "Herbazal": {"B": 61, "C": 74, "D": 80},
            "Pastos": {"B": 61, "C": 74, "D": 80}, "Cultivos": {"B": 71, "C": 78, "D": 81},
            "Suelo desnudo": {"B": 86, "C": 91, "D": 94}, "Agua": {"B": 100, "C": 100, "D": 100}}


def cuenca_utm(ruta):
    g = gpd.read_file(ruta).to_crs("EPSG:32618")
    return shapely.union_all(shapely.make_valid(g.geometry.values))


def main():
    out = {}
    amva = pyogrio.read_dataframe(AMVA).to_crs("EPSG:32618")
    amva["geometry"] = shapely.make_valid(amva.geometry.values)
    cob96 = gpd.read_file(COB96).to_crs("EPSG:32618")
    cob96["geometry"] = shapely.make_valid(cob96.geometry.values)
    for k, ruta in CUENCAS.items():
        r = {}
        cu = cuenca_utm(ruta)
        a = cu.area
        r["area_km2"] = round(a / 1e6, 4)
        # 1. mod_12 tal cual
        d12 = BASE / "m12" / k
        d12.mkdir(parents=True, exist_ok=True)
        m12 = mod_12_coberturas.ejecutar(str(ruta), AMVA, str(d12))
        r["mod12"] = {"ok": m12["ok"], "errores": m12["errores"], "resumen": m12["resumen"],
                      "total_ha": m12.get("total_ha")}
        # 2. N3 por cuenca
        sel = amva[amva.intersects(cu)].copy()
        sel["geometry"] = sel.geometry.intersection(cu)
        sel["a"] = sel.geometry.area
        cubierta = shapely.union_all(sel.geometry.values).area
        r["amva_fraccion_cubierta_pct"] = round(cubierta / a * 100, 2)
        n3 = sel.groupby("N3_COBERT")["a"].sum().sort_values(ascending=False)
        r["amva_n3_pct_de_cuenca"] = {c: round(v / a * 100, 2) for c, v in n3.items()}
        r["amva_reclasificacion_mod12"] = {c: mod_12_coberturas._reclasificar_n3(c) for c in n3.index}
        imp = sum(v * IMP_N3.get(c, 0) / 100 for c, v in n3.items())
        r["imp_derivado_pct_sobre_area_cubierta"] = round(imp / cubierta * 100, 2)
        urb = sum(v for c, v in n3.items() if mod_12_coberturas._reclasificar_n3(c) == "Urbano")
        r["urbano_mod12_pct"] = round(urb / cubierta * 100, 2)
        # 3. ráster 2024
        with rasterio.open(RASTER) as s:
            arr, _ = rasterio.mask.mask(s, [cu], crop=True, nodata=0, all_touched=False)
            vals, cnt = np.unique(arr[arr > 0], return_counts=True)
            tot = cnt.sum()
            r["io2024_pct"] = {LEYENDA_IO.get(int(v), str(v)): round(c / tot * 100, 2) for v, c in zip(vals, cnt)}
        # 5. reproducción 79,07 (coberturas96 + HSG_001 global)
        s96 = cob96[cob96.intersects(cu)].copy()
        s96["geometry"] = s96.geometry.intersection(cu)
        s96["a"] = s96.geometry.area / 1e6
        areas = s96.groupby("COBERTURA")["a"].sum().to_dict()
        f = {g: HSG001[g] / 100 for g in "ABCD"}
        suma, unidades = 0.0, []
        for cob, ar in areas.items():
            hf = COV96_A_HF.get(cob, "Cultivos")
            cn = sum(f[g] * TR55_PRODUCIR_CN[hf][g] for g in "ABCD")
            suma += cn * ar
            unidades.append({"cobertura": cob, "clase_hf": hf, "fallback": cob not in COV96_A_HF,
                             "area_km2": round(ar, 3), "cn": round(cn, 2)})
        r["cn_coberturas96_hsg001"] = {"cn": round(suma / sum(areas.values()), 2), "unidades": unidades}
        # 6. envolvente con mod_12 + catálogo
        if m12["ok"]:
            env = {}
            for g in "BCD":
                tot_a = sum(u["area_km2"] for u in m12["resumen"] if u["clase_hf"] in TR55_CAT)
                env[g] = round(sum(u["area_km2"] * TR55_CAT[u["clase_hf"]][g]
                                   for u in m12["resumen"] if u["clase_hf"] in TR55_CAT) / tot_a, 2)
            r["cn_envolvente_amva_mod12_hsg_uniforme"] = env
            # mismo CN si además se aplica calcCNdinamico con el imp derivado (doble conteo)
            r["doble_conteo_cnC_mas_mezcla"] = round(env["C"] * (1 - imp / cubierta) + 98 * imp / cubierta, 2)
        out[k] = r
    (BASE / "resultados_c3.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
