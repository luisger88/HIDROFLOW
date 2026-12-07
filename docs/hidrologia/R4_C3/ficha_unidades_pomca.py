"""R4-C3-3b (A): ficha de las unidades del POMCA sin decisión de HSG (solo lectura, solo diagnóstico).

Uso: python -I ficha_unidades_pomca.py <salida_dir> [<gdb_pomca>]
  <gdb_pomca> por defecto: D:\\HidroFlow\\01_DEM_HIDRO\\SUELOS_POMCA_ABURRA\\GDB_POMCA_2701_01.gdb

Para AKA, AKC, AKD, MKC, MLA, MQC y MQF (HF_HSG_UCS.json → unidades_sin_asignar) reúne, de la capa Suelo:
área total y dentro del dominio IDF (EPSG:32618), RES_TAX_UC, CARACT_SUE, CARACT_TR, CARACT_PGA, piso térmico,
provincia de humedad, ID_UN_GEOM y fases de SIMB_U_CAR (pendiente y erosión por la convención de símbolos de
IGAC: letra a-g = clase de pendiente, dígito 1-3 = grado de erosión), ponderadas por área; y de
PuntoMuestreoSuelo, los perfiles que caen dentro de polígonos de la unidad con sus atributos decodificados
(drenaje natural, profundidad efectiva, fragmentos, pedregosidad, afloramientos, inundación, taxonomía).
CL_HIDROL no se lee (decisión 6).

No asigna HSG: la propuesta (regla de §4.2.2 y decisiones 1-21) está en el diagnóstico §7.5, marcada
"PROPUESTA – pendiente de decisión de Ingeniería BIAR". No toca HF_HSG_UCS.json.
Escribe <salida_dir>/ficha_unidades_pomca.json (y la consola es ficha_unidades_pomca.txt).
"""
import json
import re
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import pyogrio
import shapely
from shapely.geometry import MultiPoint

warnings.filterwarnings("ignore")
REPO = Path(r"D:\HidroFlow-R0\07_TOOLBOX")  # igual que unidades_suelo.py: el script se copia a una carpeta temporal
sys.path.insert(0, str(REPO))
from hf_geo.thiessen_idf import leer_red  # noqa: E402

UNIDADES = ("AKA", "AKC", "AKD", "MKC", "MLA", "MQC", "MQF")
OUT = Path(sys.argv[1])
GDB = sys.argv[2] if len(sys.argv) > 2 else r"D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb"
COLS_SUELO = ["OBSERV", "SIMB_U_CAR", "ID_UN_GEOM", "RES_TAX_UC", "CARACT_SUE", "CARACT_TR", "CARACT_PGA",
              "PISO_TERM", "PROV_HUM"]  # CL_HIDROL no se lee (decisión 6)
# Convención de símbolos de unidades cartográficas de suelo (IGAC): fase de pendiente y grado de erosión.
PENDIENTE = {"a": "0-3 %", "b": "3-7 %", "c": "7-12 %", "d": "12-25 %", "e": "25-50 %", "f": "50-75 %", "g": "> 75 %"}
EROSION = {"1": "ligera", "2": "moderada", "3": "severa", "": "sin fase de erosión"}
DOMINIOS = ("Dom_DreSuelo", "Dom_ProfEfec", "Dom_Frag_Suelo", "Dom_PedregSuelo", "Dom_AfloRoc", "Dom_InunFrec",
            "Dom_InunDur", "Dom_EroSuelo", "Dom_PisoTerm", "Dom_ProvHum", "Dom_Paisaje", "Dom_FormaTerr")
CAMPOS_PERFIL = {"DRENAJE_N": "Dom_DreSuelo", "PROF_EFEC": "Dom_ProfEfec", "FRAG_SUELO": "Dom_Frag_Suelo",
                 "PEDREG_SUP": "Dom_PedregSuelo", "AFLOR_ROCO": "Dom_AfloRoc", "INUND_FREC": "Dom_InunFrec",
                 "INUND_DURA": "Dom_InunDur", "EROSION": "Dom_EroSuelo", "FORMA_TERR": "Dom_FormaTerr",
                 "PENDIENTE": "Dom_PenSuelo"}


def dominios():
    df = pyogrio.read_dataframe(GDB, layer="GDB_Items", read_geometry=False, LIST_ALL_TABLES="YES")
    out, codigos = {}, {}
    for xml in df["Definition"].fillna(""):
        if "CodedValueDomain" not in xml:
            continue
        m = re.search(r"<DomainName>(.*?)</DomainName>", xml)
        if not m:
            continue
        nom = m.group(1)
        pares = re.findall(r"<Name>(.*?)</Name>\s*<Code[^>]*>(.*?)</Code>", xml, re.S)
        d = {int(float(c)): n.strip().replace("&lt;", "<").replace("&gt;", ">") for n, c in pares
             if re.fullmatch(r"-?\d+(\.\d+)?", c.strip())}
        out[nom] = d
        for c in d:
            codigos.setdefault(c, []).append(nom)
    return out, codigos


def deco(dom, nombre, v):
    try:
        return dom[nombre].get(int(float(v)), f"código {v} sin dominio")
    except (TypeError, ValueError):
        return None


def dominio_idf():
    red = leer_red(REPO / "datos_gobernados" / "HF_IDF_RED_EPM_2024.json")
    return MultiPoint([(e["x"], e["y"]) for e in red["estaciones"]]).convex_hull.buffer(red["margen_m"])


def fase(simb):
    """'Alc-1 c2' → ('c', '2'); 'Aa-1 a' → ('a', ''); sin fase → (None, '')."""
    p = str(simb or "").strip().split()
    if len(p) < 2:
        return None, ""
    m = re.fullmatch(r"([a-g])([1-3]?)", p[-1])
    return (m.group(1), m.group(2)) if m else (None, "")


def main():
    dom, codigos = dominios()
    su = pyogrio.read_dataframe(GDB, layer="Suelo", columns=COLS_SUELO)
    su = su.set_crs("EPSG:3116", allow_override=True).to_crs("EPSG:32618")  # CRS compuesto 3116 + vertical
    su["geometry"] = shapely.make_valid(shapely.force_2d(su.geometry.values))
    su["UNI"] = su["OBSERV"].fillna("").str.strip()
    pt0 = pyogrio.read_dataframe(GDB, layer="PuntoMuestreoSuelo", fid_as_index=True)
    pt0 = pt0.set_crs("EPSG:3116", allow_override=True).to_crs("EPSG:32618")
    pt0["geometry"] = shapely.force_2d(pt0.geometry.values)
    # Filas repetidas (mismo ID_PER_SUE y misma geometría): cuentan como un solo perfil.
    clave = pt0.ID_PER_SUE.astype(str) + "|" + pt0.geometry.to_wkb().map(bytes.hex)
    dup = pt0[clave.duplicated(keep=False)]
    pt = pt0[~clave.duplicated(keep="first")].copy()
    j = gpd.sjoin(pt, su[["UNI", "SIMB_U_CAR", "geometry"]].rename(columns={"SIMB_U_CAR": "SIMB_POLIGONO"}),
                  how="left", predicate="within")
    j0 = gpd.sjoin(pt0, su[["UNI", "geometry"]], how="left", predicate="within")
    D = dominio_idf()
    out = {"fuente": GDB, "crs_area": "EPSG:32618", "dominio_idf_km2": round(D.area / 1e6, 1),
           "campos_no_leidos": ["CL_HIDROL"], "convencion_fases": {"pendiente": PENDIENTE, "erosion": EROSION},
           "pendiente_perfil": "PuntoMuestreoSuelo.PENDIENTE se decodifica con Dom_PenSuelo",
           "perfiles_filas": len(pt0), "perfiles_distintos": len(pt),
           "perfiles_repetidos": {i: [int(f) for f in g.index] for i, g in dup.groupby("ID_PER_SUE")},
           "recuento_por_unidad_todas": {
               u: {"filas": int((j0.UNI == u).sum()), "perfiles_distintos": int((j.UNI == u).sum()),
                   "detalle_distintos": sorted(f"{x.ID_PER_SUE}: {deco(dom, 'Dom_DreSuelo', x.DRENAJE_N)}, "
                                               f"{deco(dom, 'Dom_ProfEfec', x.PROF_EFEC)}"
                                               for _, x in j[j.UNI == u].iterrows())}
               for u in sorted(set(j0.UNI.dropna()))}}
    out["unidades"] = {}
    for u in UNIDADES:
        g = su[su.UNI == u].copy()
        if g.empty:
            raise SystemExit(f"unidad {u} sin polígonos en Suelo")
        g["a"] = g.geometry.area
        g["a_dom"] = g.geometry.intersection(D).area
        g[["pend", "eros"]] = [fase(s) for s in g.SIMB_U_CAR]
        A, Ad = float(g.a.sum()), float(g.a_dom.sum())
        r = {"poligonos": len(g), "area_total_ha": round(float(A) / 1e4, 1), "area_dominio_idf_ha": round(float(Ad) / 1e4, 1),
             "pct_del_dominio_idf": round(float(Ad) / D.area * 100, 3),
             "pct_de_la_unidad_en_el_dominio": round(float(Ad) / A * 100, 1)}
        for c in ("RES_TAX_UC", "CARACT_SUE", "CARACT_TR", "CARACT_PGA", "ID_UN_GEOM"):
            r[c] = sorted({str(v) for v in g[c].dropna()})
        r["PISO_TERM"] = sorted({deco(dom, "Dom_PisoTerm", v) for v in g.PISO_TERM.dropna()})
        r["PROV_HUM"] = sorted({deco(dom, "Dom_ProvHum", v) for v in g.PROV_HUM.dropna()})
        r["SIMB_U_CAR_pct_area"] = {k: round(float(v) / A * 100, 1) for k, v in
                                    g.groupby("SIMB_U_CAR").a.sum().sort_values(ascending=False).items()}
        r["pendiente_pct_area"] = {PENDIENTE.get(k, "sin fase"): round(float(v) / A * 100, 1) for k, v in
                                   g.groupby(g.pend.fillna("-")).a.sum().sort_index().items()}
        r["erosion_pct_area"] = {EROSION.get(k, k): round(float(v) / A * 100, 1) for k, v in
                                 g.groupby("eros").a.sum().sort_index().items()}
        r["pendiente_pct_area_dominio_idf"] = ({PENDIENTE.get(k, "sin fase"): round(float(v) / Ad * 100, 1) for k, v in
                                                g.groupby(g.pend.fillna("-")).a_dom.sum().sort_index().items() if v > 0}
                                               if Ad > 0 else {})
        p = j[j.UNI == u]
        perf = []
        for _, x in p.sort_values("ID_PER_SUE").iterrows():
            q = {"ID_PER_SUE": x.ID_PER_SUE, "COMP_TAXO": x.COMP_TAXO, "SIMB_U_CAR_punto": x.SIMB_U_CAR,
                 "SIMB_U_CAR_poligono": x.SIMB_POLIGONO, "OBS_MAT_L": x.OBS_MAT_L, "municipio": x.MUNICIPIO,
                 "cota": None if x.COTA is None else float(x.COTA), "dentro_dominio_idf": bool(D.contains(x.geometry))}
            for c, d in CAMPOS_PERFIL.items():
                q[c] = deco(dom, d, x[c])
            perf.append(q)
        r["perfiles"] = perf
        r["perfiles_resumen"] = {
            "n": len(perf),
            "drenaje": sorted({q["DRENAJE_N"] for q in perf}),
            "profundidad": sorted({q["PROF_EFEC"] for q in perf}),
            "n_lt_50cm": sum(q["PROF_EFEC"].startswith(("Muy superficial", "Superficial")) for q in perf),
            "n_ge_75cm_y_drenaje_moderado_a_excesivo": sum(
                q["PROF_EFEC"].startswith(("Mod. profunda", "Profunda", "Muy profunda"))
                and q["DRENAJE_N"].split(" (")[0].lower() in ("moderado", "bien drenado", "moderado excesivo", "excesivo")
                for q in perf)}
        out["unidades"][u] = r
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ficha_unidades_pomca.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                                    encoding="utf-8", newline="\n")
    print(f"Dominio IDF {out['dominio_idf_km2']} km² · PuntoMuestreoSuelo: {out['perfiles_filas']} filas, "
          f"{out['perfiles_distintos']} perfiles distintos; repetidos (ID → fid): {out['perfiles_repetidos']}")
    print("Recuento de perfiles por unidad (filas → distintos), todas las unidades:")
    for u, c in out["recuento_por_unidad_todas"].items():
        print(f"   {u:5s} {c['filas']} → {c['perfiles_distintos']}: {'; '.join(c['detalle_distintos'])}")
    for u, r in out["unidades"].items():
        print(f"\n== {u}: {r['poligonos']} polígonos · {r['area_total_ha']} ha en total · "
              f"{r['area_dominio_idf_ha']} ha en el dominio IDF ({r['pct_del_dominio_idf']} % del dominio; "
              f"{r['pct_de_la_unidad_en_el_dominio']} % de la unidad)")
        for c in ("RES_TAX_UC", "CARACT_SUE", "CARACT_TR", "CARACT_PGA", "ID_UN_GEOM", "PISO_TERM", "PROV_HUM"):
            print(f"   {c:11s} {r[c]}")
        print(f"   pendiente (fase, % área)  {r['pendiente_pct_area']}")
        print(f"   pendiente en dominio IDF  {r['pendiente_pct_area_dominio_idf']}")
        print(f"   erosión (fase, % área)    {r['erosion_pct_area']}")
        print(f"   SIMB_U_CAR (% área)       {r['SIMB_U_CAR_pct_area']}")
        s = r["perfiles_resumen"]
        print(f"   perfiles: {s['n']} · < 50 cm: {s['n_lt_50cm']} · ≥ 75 cm y drenaje moderado a excesivo: "
              f"{s['n_ge_75cm_y_drenaje_moderado_a_excesivo']}")
        for q in r["perfiles"]:
            print(f"     {q['ID_PER_SUE']:7s} {q['COMP_TAXO']!s:48.48s} | {q['DRENAJE_N']:22s} | {q['PROF_EFEC']:28s} "
                  f"| pend {q['PENDIENTE']} | frag {q['FRAG_SUELO']} · pedreg {q['PEDREG_SUP']} · aflor {q['AFLOR_ROCO']} · inund "
                  f"{q['INUND_FREC']} | pto {q['SIMB_U_CAR_punto']} / pol {q['SIMB_U_CAR_poligono']} | "
                  f"dominio IDF {q['dentro_dominio_idf']}")


if __name__ == "__main__":
    main()
