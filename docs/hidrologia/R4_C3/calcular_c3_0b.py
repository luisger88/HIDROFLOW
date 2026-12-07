"""R4-C3-0b · HSG (regla NEH-630 cap. 7) y CN ponderado por cuenca. Diagnóstico, solo lectura de fuentes.

Uso: python calcular_c3_0b.py <carpeta_cuencas> <ruta_igac_shp_con_shx>
  <carpeta_cuencas>/<IGUANA|V1|V2>/geojson/cuenca.geojson  (hf_geo.cli delimitar, ver README)
  <ruta_igac_shp_con_shx>: copia de ANTIOQUIA_SUELOS_VF.shp en una carpeta temporal, con el .shx
      regenerado (SHAPE_RESTORE_SHX=YES); la copia de D:\\HidroFlow no trae .shx y no se escribe ahí.
Escribe resultados_c3_0b.json junto al script.

CN = Σ Aᵢ·CN(fila TR-55 de la clase N3, HSG del polígono de suelo) / Σ Aᵢ sobre (cobertura ∩ suelo ∩ cuenca).
Sin mezcla adicional con CN 98: el % impermeable ya está en las filas urbanas de TR-55 (§6, regla de C3-5).
"""
import json, sys, warnings
from pathlib import Path
import geopandas as gpd, pyogrio, shapely

warnings.filterwarnings("ignore")
BASE = Path(__file__).parent
CUENCAS = Path(sys.argv[1])
IGAC = sys.argv[2]
POMCA = r"D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb"
AMVA = r"D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp"

# ---------------------------------------------------------------------------------------------
# Catálogo TR-55 (CATALOGO_CN_OFICIAL_001) con la corrección de C3-1 (§2.4 del diagnóstico):
# "Cultivos, hilera recta, buena" = 67/78/85/89 (TR-55 Tabla 2-2b, row crops SR good). Agua = 98.
CAT = {
    "urbano_comercial_85": {"A": 89, "B": 92, "C": 94, "D": 95},   # T2-2a commercial & business, 85 % imp.
    "urbano_residencial_65": {"A": 77, "B": 85, "C": 90, "D": 92},  # T2-2a residential ≤1/8 acre, 65 % imp.
    "bosque_buena": {"A": 30, "B": 55, "C": 70, "D": 77},           # T2-2c woods good
    "matorral_buena": {"A": 30, "B": 48, "C": 65, "D": 73},         # T2-2c brush good
    "pastos_buena": {"A": 39, "B": 61, "C": 74, "D": 80},           # T2-2c pasture good (= open space good, T2-2a)
    "pastos_pobre": {"A": 68, "B": 79, "C": 86, "D": 89},           # T2-2c pasture poor
    "cultivos_SR_buena": {"A": 67, "B": 78, "C": 85, "D": 89},      # T2-2b row crops straight row good (corregido)
    "suelo_desnudo": {"A": 77, "B": 86, "C": 91, "D": 94},          # T2-2b fallow bare soil
    "agua": {"A": 98, "B": 98, "C": 98, "D": 98},
}
# CORINE N3 (capa AMVA) → fila del catálogo. Anticipo de C3-2: solo las 27 clases presentes en las tres cuencas.
# Clase ausente → error (sin "Desconocido" ni respaldo).
N3_A_FILA = {
    "Tejido urbano continuo": "urbano_comercial_85",
    "Tejido urbano discontinuo": "urbano_residencial_65",
    "Zonas industriales o comerciales": "urbano_comercial_85",        # catálogo sin fila industrial 72 % (dudoso)
    "Red vial, ferroviaria y terrenos asociados": "urbano_comercial_85",  # catálogo sin fila vial (dudoso)
    "Zonas verdes urbanas": "pastos_buena",                            # = open space good
    "Instalaciones recreativa": "pastos_buena",
    "Zonas de extracción minera": "suelo_desnudo",
    "Tierras desnudas y degradadas": "suelo_desnudo",
    "Afloramientos rocosos": "suelo_desnudo",                          # catálogo sin roca (dudoso, 0,03 %)
    "Pastos limpios": "pastos_buena",
    "Pastos arbolados": "pastos_buena",
    "Pastos enmalezados": "pastos_buena",                              # cobertura densa, no sobrepastoreo
    "Herbazal": "pastos_buena",
    "Mosaico de pastos y cultivos": "pastos_buena",
    "Mosaico de pastos con espacios naturales": "pastos_buena",
    "Mosaico de cultivos, pastos y espacios naturales": "pastos_buena",
    "Mosaico de cultivos y espacios naturales": "cultivos_SR_buena",
    "Mosaico de cultivos": "cultivos_SR_buena",
    "Cultivos permanentes herbáceos": "cultivos_SR_buena",
    "Cultivos permanentes arbustivos": "cultivos_SR_buena",
    "Bosque denso": "bosque_buena",
    "Bosque abierto": "bosque_buena",
    "Bosque fragmentado": "bosque_buena",
    "Bosque de galería y ripario": "bosque_buena",
    "Plantación forestal": "bosque_buena",
    "Vegetación secundaria o en transición": "matorral_buena",
    "Arbustal": "matorral_buena",
}

# ---------------------------------------------------------------------------------------------
# HSG por unidad cartográfica (regla NEH-630 cap. 7, ver §4.2.3 del diagnóstico).
# Atributos usados: clase de profundidad efectiva, drenaje natural, textura descrita y taxonomía.
#   prof < 50 cm (superficial / lítico)                  → D
#   drenaje pobre/muy pobre o nivel freático alto         → D  (dual X/D → D: suelo no drenado)
#   drenaje imperfecto                                    → C  (nivel freático 50-100 cm: no puede ser A ni B)
#   prof ≥ 50 cm, bien drenado:
#       texturas medias, dominante Andisol (udands)       → B  (Ksat 10-40 µm/s en material medial de cenizas)
#       texturas finas o "medias y finas" (capa menos permeable fina) → C
#       sin textura declarada, dominante Inceptisol       → C  (conservador)
POMCA_HSG = {
    "MKA": ("B", "Typic Hapludands + Typic Fulvudands; mod. profundos; texturas medias (cenizas)"),
    "AKB": ("B", "Andic Dystrudepts + Typic Hapludands; mod. profundos; sin textura → ándico, Ksat alto (dudoso B/C)"),
    "MQA": ("B", "Typic Hapludands + Typic Dystrudepts; mod. profundos; Andisol dominante (dudoso B/C)"),
    "MQB": ("B", "Typic + Humic Dystrudepts; mod. profundos; perfiles POMCA 2/2 excesivamente drenados, 100-150 cm "
                 "(decisión BIAR 4, 2026-12-06: manda la evidencia de los perfiles; C solo como sensibilidad)"),
    "MQD": ("C", "Humic + Oxic Dystrudepts; mod. profundos; sin textura → conservador (dudoso B/C)"),
    "MQE": ("C", "Humic + Oxic Dystrudepts; mod. profundos; sin textura → conservador (dudoso B/C)"),
    "MKB": ("D", "Lithic Hapludands + Haplofibrists; superficiales, orgánicos → contacto lítico < 50 cm"),
    "MKD": ("D", "Typic Endoaquepts + Typic Dystrudepts; superficiales, nivel freático alto, mal drenados (C/D → D)"),
}
IGAC_HSG = {  # por UCS (2 letras); la fase (pendiente/erosión) no cambia el HSG
    "TE": ("B", "As. Tequendamita: Hapludands/Fulvudands dominantes; prof. a mod. prof.; bien drenados; texturas medias"),
    "YA": ("C", "As. Yarumal: profundos; bien drenados; texturas medias y finas → capa menos permeable fina"),
    "ZL": ("C", "As. Zulaibar: profundos; drenaje moderado a bueno; texturas variadas → conservador (dudoso B/C)"),
    "NQ": ("C", "As. Niquía: profundos; bien drenados; texturas finas a medias"),
    "LL": ("D", "As. Llano Largo: superficiales y muy superficiales; Lithic Hapludands, afloramientos"),
}
# Decisiones Ingeniería BIAR 2026-12-06 (diagnóstico §7.1): duales → D; ZU → D (C sensibilidad); Andisoles de
# ceniza con texturas medias → B; MQB → B (C sensibilidad); CL_HIDROL no se usa.
# Zona urbana sin dato de suelo (IGAC UCS "ZU"; POMCA SIMB_U_CAR "ZU", con OBSERV/RES_TAX_UC/CARACT_SUE vacíos).
# Base: D (relleno urbano compactado de saprolito franco-arcilloso; TR-55 apéndice A, perfiles alterados).
# Sensibilidad: C.
ZU_BASE, ZU_SENS = "D", "C"
# Casos dudosos (grupo menos restrictivo, más restrictivo). Perfiles POMCA: MQB 2/2 excesivo 100-150 cm;
# MQA 3/7 con prof. < 50 cm; MKA 4/4 bien drenado 75-150 cm (no dudosa).
DUDOSOS = {"POMCA": {"AKB": ("B", "C"), "MQA": ("B", "C"), "MQB": ("B", "C"), "MQD": ("B", "C"), "MQE": ("B", "C")},
           "IGAC": {"ZL": ("B", "C"), "YA": ("B", "C")}}


def hsg_pomca(r):
    k = (r["OBSERV"] or "").strip()
    if (r["SIMB_U_CAR"] or "").strip() == "ZU":  # 16 polígonos, 14.705 ha: zona urbana sin taxonomía ni características
        if k or (r["RES_TAX_UC"] or "").strip():
            raise ValueError(f"POMCA: polígono ZU con atributos de suelo: {k!r}")
        return "ZU"
    if k not in POMCA_HSG:
        raise ValueError(f"POMCA: unidad sin HSG asignado: {k!r}")
    return POMCA_HSG[k][0]


def hsg_igac(r):
    k = (r["UCS"] or "").strip()
    if k == "ZU":
        return "ZU"
    if k not in IGAC_HSG:
        raise ValueError(f"IGAC: unidad sin HSG asignado: {k!r} ({r['UCS_F']})")
    return IGAC_HSG[k][0]


def cuenca(k):
    g = gpd.read_file(CUENCAS / k / "geojson" / "cuenca.geojson").to_crs("EPSG:32618")
    return shapely.union_all(shapely.make_valid(g.geometry.values))


def recortar(gdf, cu, cols):
    s = gdf[gdf.intersects(cu)][cols + ["geometry"]].copy()
    s["geometry"] = s.geometry.intersection(cu)
    return s[~s.geometry.is_empty]


def main():
    amva = pyogrio.read_dataframe(AMVA).to_crs("EPSG:32618")
    amva["geometry"] = shapely.make_valid(amva.geometry.values)
    pom = pyogrio.read_dataframe(POMCA, layer="Suelo").set_crs("EPSG:3116", allow_override=True).to_crs("EPSG:32618")
    pom["geometry"] = shapely.make_valid(shapely.force_2d(pom.geometry.values))
    ig = pyogrio.read_dataframe(IGAC, encoding="utf-8").to_crs("EPSG:32618")
    ig["geometry"] = shapely.make_valid(ig.geometry.values)
    out = {"catalogo": CAT, "n3_a_fila": N3_A_FILA, "hsg_pomca": POMCA_HSG, "hsg_igac": IGAC_HSG,
           "zu": {"base": ZU_BASE, "sensibilidad": ZU_SENS}}
    for k in ("IGUANA", "V1", "V2"):
        cu = cuenca(k)
        A = cu.area
        cob = recortar(amva, cu, ["N3_COBERT"])
        faltan = sorted(set(cob.N3_COBERT) - set(N3_A_FILA))
        if faltan:
            raise ValueError(f"{k}: clases N3 sin fila TR-55: {faltan}")
        r = {"area_km2": round(A / 1e6, 4)}
        for fuente, gdf, fn in (("POMCA", pom, hsg_pomca), ("IGAC", ig, hsg_igac)):
            cols = ["OBSERV", "SIMB_U_CAR", "RES_TAX_UC"] if fuente == "POMCA" else ["UCS", "UCS_F"]
            su = recortar(gdf, cu, cols)
            su["HSG"] = su.apply(fn, axis=1)
            su["UNI"] = (su.OBSERV.str.strip() if fuente == "POMCA" else su.UCS.str.strip())
            x = gpd.overlay(cob, su[["HSG", "UNI", "geometry"]], how="intersection", keep_geom_type=True)
            x["a"] = x.geometry.area
            x["fila"] = x.N3_COBERT.map(N3_A_FILA)
            ax = x.a.sum()
            res = {"suelo_cubre_pct": round(shapely.union_all(su.geometry.values).area / A * 100, 2),
                   "cruce_cubre_pct": round(ax / A * 100, 2)}
            hs = su.assign(a=su.geometry.area).groupby("HSG").a.sum()
            res["hsg_pct_de_cuenca"] = {g: round(v / A * 100, 2) for g, v in hs.items()}
            zu = x[x.HSG == "ZU"]
            res["zu_urbano_amva_pct"] = round(zu[zu.fila.str.startswith("urbano")].a.sum() / max(zu.a.sum(), 1) * 100, 1)
            for etiqueta, zu_g in (("cn_base_ZU_D", ZU_BASE), ("cn_sens_ZU_C", ZU_SENS)):
                g = x.HSG.replace("ZU", zu_g)
                cn = [CAT[f][h] for f, h in zip(x.fila, g)]
                res[etiqueta] = round(sum(c * a for c, a in zip(cn, x.a)) / ax, 2)
            for etiqueta, i in (("cn_dudosos_menos_restrictivo", 0), ("cn_dudosos_mas_restrictivo", 1)):
                g = [DUDOSOS[fuente].get(u, (h, h))[i] for u, h in zip(x.UNI, x.HSG.replace("ZU", ZU_BASE))]
                res[etiqueta] = round(sum(CAT[f][h] * a for f, h, a in zip(x.fila, g, x.a)) / ax, 2)
            if fuente == "POMCA":  # decisión BIAR 4: MQB = C solo como sensibilidad
                g = ["C" if u == "MQB" else h for u, h in zip(x.UNI, x.HSG.replace("ZU", ZU_BASE))]
                res["cn_sens_MQB_C"] = round(sum(CAT[f][h] * a for f, h, a in zip(x.fila, g, x.a)) / ax, 2)
            if fuente == "POMCA":  # campo propio de la capa: CL_HIDROL = 10503 "Suelos Tipo C" en los 742 polígonos
                res["cn_campo_CL_HIDROL_todo_C"] = round(sum(CAT[f]["C"] * a for f, a in zip(x.fila, x.a)) / ax, 2)
            # por fila de catálogo y HSG (base)
            x["HSGb"] = x.HSG.replace("ZU", ZU_BASE)
            res["area_pct_fila_hsg"] = {f"{f}|{h}": round(v / ax * 100, 2)
                                        for (f, h), v in x.groupby(["fila", "HSGb"]).a.sum().items()}
            r[fuente] = res
        # envolvente con HSG uniforme y el mismo mapeo N3 (comparable con §5.2, que usaba mod_12 y residencial)
        cob["a"] = cob.geometry.area
        cob["fila"] = cob.N3_COBERT.map(N3_A_FILA)
        r["envolvente_n3_uniforme"] = {g: round(sum(CAT[f][g] * a for f, a in zip(cob.fila, cob.a)) / cob.a.sum(), 2)
                                       for g in "ABCD"}
        out[k] = r
    (BASE / "resultados_c3_0b.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("IGUANA", "V1", "V2"):
        r = out[k]
        print(k, "envolvente N3 uniforme", r["envolvente_n3_uniforme"])
        for f in ("POMCA", "IGAC"):
            v = r[f]
            print(f"  {f}: suelo {v['suelo_cubre_pct']} % cruce {v['cruce_cubre_pct']} % HSG {v['hsg_pct_de_cuenca']} "
                  f"| CN base {v['cn_base_ZU_D']} sens {v['cn_sens_ZU_C']} dudosos {v['cn_dudosos_menos_restrictivo']}-"
                  f"{v['cn_dudosos_mas_restrictivo']} | ZU→urbano AMVA {v['zu_urbano_amva_pct']} %"
                  + (f" | MQB=C {v['cn_sens_MQB_C']} | CL_HIDROL(C) {v['cn_campo_CL_HIDROL_todo_C']}"
                     if f == "POMCA" else ""))


if __name__ == "__main__":
    main()
