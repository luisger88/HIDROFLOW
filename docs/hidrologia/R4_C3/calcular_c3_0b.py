"""R4-C3-0b · HSG (regla NEH-630 cap. 7) y CN ponderado por cuenca. Diagnóstico, solo lectura de fuentes.

Uso: python calcular_c3_0b.py <carpeta_cuencas> <ruta_igac_shp_con_shx>
  <carpeta_cuencas>/<IGUANA|V1|V2>/geojson/cuenca.geojson  (hf_geo.cli delimitar, ver README)
  <ruta_igac_shp_con_shx>: copia de ANTIOQUIA_SUELOS_VF.shp en una carpeta temporal, con el .shx
      regenerado (SHAPE_RESTORE_SHX=YES); la copia de D:\\HidroFlow no trae .shx y no se escribe ahí.
Escribe resultados_c3_0b.json junto al script.

Aplica las decisiones de Ingeniería BIAR del 2026-12-06 (diagnóstico §7.1, D1-D14).
CN = Σ Aᵢ · Σ_f w_f · Σ_g p_g · CN(f, g) / Σ Aᵢ sobre (cobertura ∩ suelo ∩ cuenca), AMC II, donde
  w_f = peso de la fila TR-55 f en la clase CORINE N3 (1 salvo mosaicos) y
  p_g = fracción del HSG g en la UCS (ponderación de componentes por PORCENTAJE; D11).
Sin mezcla adicional con CN 98: el % impermeable ya está en las filas urbanas de TR-55 (§6, regla de C3-5).
"""
import json, re, sys, warnings
from pathlib import Path
import geopandas as gpd, pyogrio, shapely

warnings.filterwarnings("ignore")
BASE = Path(__file__).parent
CUENCAS = Path(sys.argv[1])
IGAC = sys.argv[2]
POMCA = r"D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb"
AMVA = r"D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp"
G = "ABCD"

# ---------------------------------------------------------------------------------------------
# Catálogo TR-55 (1986) para C3-1: CATALOGO_CN_OFICIAL_001 corregido + filas añadidas por D12.
CAT = {
    "urbano_comercial_85": ({"A": 89, "B": 92, "C": 94, "D": 95}, "T2-2a commercial & business, 85 % imp."),
    "urbano_industrial_72": ({"A": 81, "B": 88, "C": 91, "D": 93}, "T2-2a industrial, 72 % imp. (D12)"),
    "urbano_residencial_65": ({"A": 77, "B": 85, "C": 90, "D": 92}, "T2-2a residential ≤ 1/8 acre, 65 % imp."),
    "vial_pavimentada": ({"A": 98, "B": 98, "C": 98, "D": 98}, "T2-2a streets & roads: paved, curbs & storm sewers (D12)"),
    "afloramiento_roca": ({"A": 98, "B": 98, "C": 98, "D": 98}, "SUPUESTO D12: roca expuesta ≈ impermeable (TR-55 no la tabula); sensibilidad = suelo_desnudo"),
    "bosque_buena": ({"A": 30, "B": 55, "C": 70, "D": 77}, "T2-2c woods good"),
    "matorral_buena": ({"A": 30, "B": 48, "C": 65, "D": 73}, "T2-2c brush good"),
    "pastos_buena": ({"A": 39, "B": 61, "C": 74, "D": 80}, "T2-2c pasture good (= T2-2a open space good)"),
    "pastos_regular": ({"A": 49, "B": 69, "C": 79, "D": 84}, "T2-2c pasture fair (D12)"),
    "pastos_pobre": ({"A": 68, "B": 79, "C": 86, "D": 89}, "T2-2c pasture poor"),
    "cultivos_SR_buena": ({"A": 67, "B": 78, "C": 85, "D": 89}, "T2-2b row crops straight row good (corrección C3-1)"),
    "suelo_desnudo": ({"A": 77, "B": 86, "C": 91, "D": 94}, "T2-2b fallow bare soil"),
    "agua": ({"A": 98, "B": 98, "C": 98, "D": 98}, "uso habitual 98 (CN_MAX)"),
}
# "Espacios naturales" de los mosaicos CORINE → matorral buena (SUPUESTO, decisión abierta §7.2).
ESP_NAT = "matorral_buena"
# CORINE N3 → filas. Una sola fila: (fila,). Mosaico: componentes nombrados en el orden de la clase,
# 50/50 (o partes iguales si son 3) con sensibilidad 70/30 en ambos sentidos (D12).
N3 = {
    "Tejido urbano continuo": ("urbano_comercial_85",),
    "Tejido urbano discontinuo": ("urbano_residencial_65",),
    "Zonas industriales o comerciales": ("urbano_industrial_72",),
    "Red vial, ferroviaria y terrenos asociados": ("vial_pavimentada",),
    "Zonas verdes urbanas": ("pastos_buena",),
    "Instalaciones recreativa": ("pastos_buena",),
    "Zonas de extracción minera": ("suelo_desnudo",),
    "Tierras desnudas y degradadas": ("suelo_desnudo",),
    "Afloramientos rocosos": ("afloramiento_roca",),
    "Pastos limpios": ("pastos_buena",),
    "Pastos arbolados": ("pastos_buena",),
    "Pastos enmalezados": ("pastos_regular",),
    "Herbazal": ("pastos_buena",),
    "Mosaico de pastos y cultivos": ("pastos_buena", "cultivos_SR_buena"),
    "Mosaico de pastos con espacios naturales": ("pastos_buena", ESP_NAT),
    "Mosaico de cultivos y espacios naturales": ("cultivos_SR_buena", ESP_NAT),
    "Mosaico de cultivos, pastos y espacios naturales": ("cultivos_SR_buena", "pastos_buena", ESP_NAT),
    "Mosaico de cultivos": ("cultivos_SR_buena",),
    "Cultivos permanentes herbáceos": ("cultivos_SR_buena",),
    "Cultivos permanentes arbustivos": ("cultivos_SR_buena",),
    "Bosque denso": ("bosque_buena",),
    "Bosque abierto": ("bosque_buena",),
    "Bosque fragmentado": ("bosque_buena",),
    "Bosque de galería y ripario": ("bosque_buena",),
    "Plantación forestal": ("bosque_buena",),
    "Vegetación secundaria o en transición": ("matorral_buena",),
    "Arbustal": ("matorral_buena",),
}


def pesos(n3, modo="base"):
    """modo: base (partes iguales) | primero70 | ultimo70 (resto repartido por igual)."""
    filas = N3[n3]
    n = len(filas)
    if n == 1:
        return {filas[0]: 1.0}
    if modo == "base":
        return {f: 1 / n for f in filas}
    i = 0 if modo == "primero70" else n - 1
    return {f: (0.7 if j == i else 0.3 / (n - 1)) for j, f in enumerate(filas)}


# ---------------------------------------------------------------------------------------------
# HSG por UCS: grupo por defecto de la UCS (regla de §4.2.2 + decisiones D1-D14) que reciben sus
# componentes minerales; los componentes con taxón restrictivo lo sobrescriben (ver componente()).
POMCA_UCS = {
    "MKA": ("B", False, "Typic Hapludands + Typic Fulvudands; mod. profundos; texturas medias (D3); perfiles 4/4 ≥ 75 cm"),
    "AKB": ("B", True, "Andic Dystrudepts + Typic Hapludands; mod. profundos, sin textura (D10); perfiles 2/2 drenaje moderado ≥ 75 cm"),
    "MQA": ("B", True, "Typic Hapludands + Typic Dystrudepts; mod. profundos, sin textura (D10); perfiles 3/7 < 50 cm"),
    "MQB": ("B", True, "Typic + Humic Dystrudepts; perfiles 2/2 excesivamente drenados 100-150 cm (D4)"),
    "MQD": ("C", True, "Humic + Oxic Dystrudepts; sin textura; perfiles 1/2 < 50 cm → sin evidencia para B (D10)"),
    "MQE": ("C", True, "Humic + Oxic Dystrudepts; sin textura; perfiles 1/2 < 50 cm → sin evidencia para B (D10)"),
    "MKB": ("D", False, "Lithic Hapludands + Haplofibrists; superficiales, orgánicos sobre roca"),
    "MKD": ("D", False, "Typic Endoaquepts + Typic Dystrudepts; superficiales, nivel freático alto, mal drenados (D1)"),
}
IGAC_UCS = {
    "TE": ("B", False, "As. Tequendamita: prof. a mod. prof.; bien drenados; texturas medias; Andisoles (D3); perfiles POMCA 9/11 ≥ 50 cm"),
    "YA": ("C", True, "As. Yarumal: profundos; bien drenados; texturas medias y finas (D9); perfiles POMCA 5/10 < 50 cm"),
    "ZL": ("C", True, "As. Zulaibar: profundos; drenaje moderado a bueno; texturas variadas (D10); 1 perfil POMCA (insuficiente)"),
    "NQ": ("C", True, "As. Niquía: profundos; bien drenados; texturas finas a medias (D9); sin perfiles"),
    "LL": ("D", False, "As. Llano Largo: superficiales y muy superficiales; lítico, orgánico, afloramientos"),
}
ZU_BASE, ZU_SENS = "D", "C"  # D2


def componente(taxon, defecto):
    """HSG de un componente taxonómico dentro de una UCS cuyo grupo por defecto es `defecto`.
    D (capa restrictiva o nivel freático, D13): contacto lítico, suelos orgánicos, afloramientos rocosos,
       horizonte plácico (Placudands; capa de Ksat muy baja, SUPUESTO §7.2), gran grupo ácuico (Aqu-, D1).
    C como mínimo: subgrupos ácuicos (Aquic, Fluvaquentic, Aquentic, Oxyaquic): drenaje imperfecto.
    Resto: grupo por defecto de la UCS. El aluminio no es capa restrictiva (D13)."""
    t = taxon.strip().lower()
    if (t.startswith("lithic") or re.search(r"(saprist|fibrist|hemist)s?$", t) or "afloramiento" in t
            or t.endswith("placudands") or re.search(r"\b\w*aqu(epts|ents|ults|alfs|olls|ands|ox)\b", t.split()[-1])):
        return "D"
    if re.match(r"(aquic|fluvaquentic|aquentic|oxyaquic)\b", t):
        return max(defecto, "C")
    return defecto


GRAN_GRUPO = re.compile(r"(epts|ands|ents|ists?|ults|ox|alfs|olls|erts|ids)$")


def taxones(texto):
    """Separa 'humic  dystrudepts oxic dystrudepts' → ['humic dystrudepts', 'oxic dystrudepts']: un taxón
    termina en la palabra cuyo sufijo es de gran grupo. Normaliza 'tipic'/'tipiz' → 'typic', 'hidric' → 'hydric'."""
    out, cur = [], []
    for w in texto.replace(",", " ").lower().split():
        w = {"tipic": "typic", "tipiz": "typic", "hidric": "hydric"}.get(w, w)
        cur.append(w)
        if GRAN_GRUPO.search(w):
            out.append(" ".join(cur)); cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def dist_pomca(r, defecto):
    """POMCA: sin porcentajes → componente dominante (1.er taxón de RES_TAX_UC) con advertencia (D11)."""
    tax = taxones(r["RES_TAX_UC"] or "")
    dom = tax[0] if tax else ""
    g = componente(dom, defecto) if dom else defecto
    return {g: 1.0}, f"POMCA {r['UNI']}: sin PORCENTAJE; componente dominante '{dom}' → {g}"


def dist_igac(r, defecto):
    """IGAC: componentes de COMPONENTE ponderados por PORCENTAJE (D11). Si no cuadran → dominante + advertencia."""
    comp = [c.strip() for c in (r["COMPONENTE"] or "").split(":", 1)[-1].split(";") if c.strip()]
    try:
        pct = [float(p) for p in (r["PORCENTAJE"] or "").split(",")]
    except ValueError:
        pct = []
    if len(comp) != len(pct) or abs(sum(pct) - 100) > 0.5:
        g = componente(comp[0], defecto) if comp else defecto
        return {g: 1.0}, f"IGAC {r['UCS_F']}: PORCENTAJE no cuadra con COMPONENTE; dominante '{comp[:1]}' → {g}"
    d = {}
    for c, p in zip(comp, pct):
        g = componente(c, defecto)
        d[g] = d.get(g, 0) + p / 100
    return d, None


def defecto_ucs(fuente, uni, escenario):
    if uni == "ZU":
        return escenario.get("ZU", ZU_BASE)
    tabla = POMCA_UCS if fuente == "POMCA" else IGAC_UCS
    if uni not in tabla:
        raise ValueError(f"{fuente}: UCS sin HSG asignado: {uni!r}")
    g, dudoso, _ = tabla[uni]
    if uni in escenario:
        return escenario[uni]
    if dudoso and "dudosos" in escenario:
        return escenario["dudosos"]
    return g


def cuenca(k):
    g = gpd.read_file(CUENCAS / k / "geojson" / "cuenca.geojson").to_crs("EPSG:32618")
    return shapely.union_all(shapely.make_valid(g.geometry.values))


def recortar(gdf, cu, cols):
    s = gdf[gdf.intersects(cu)][cols + ["geometry"]].copy()
    s["geometry"] = s.geometry.intersection(cu)
    return s[~s.geometry.is_empty]


def uni_pomca(r):
    if (r["SIMB_U_CAR"] or "").strip() == "ZU":  # 16 polígonos, 14.705 ha, sin taxonomía ni características
        if (r["OBSERV"] or "").strip() or (r["RES_TAX_UC"] or "").strip():
            raise ValueError(f"POMCA: polígono ZU con atributos de suelo: {r['OBSERV']!r}")
        return "ZU"
    return (r["OBSERV"] or "").strip()


ESCENARIOS = {  # sensibilidades de suelo (D2, D4, D9, D10)
    "base": {},
    "ZU_C": {"ZU": ZU_SENS},
    "MQB_C": {"MQB": "C"},
    "AKB_MQA_C": {"AKB": "C", "MQA": "C"},
    "YA_NQ_D": {"YA": "D", "NQ": "D"},
    "dudosos_B": {"dudosos": "B"},
    "dudosos_C": {"dudosos": "C"},
    "dudosos_D": {"dudosos": "D"},
}
SENS_COB = {"mosaicos_primero70": ("primero70", False), "mosaicos_ultimo70": ("ultimo70", False),
            "afloramientos_suelo_desnudo": ("base", True)}


def cn_de(x, su, fuente, esc_suelo, modo_mosaico="base", roca_desnudo=False):
    tot = 0.0
    hsg = {}
    for n3, uni, i, a in zip(x.N3_COBERT, x.UNI, x._id, x.a):
        filas_r = su.iloc[i]
        d = (dist_pomca if fuente == "POMCA" else dist_igac)(filas_r, defecto_ucs(fuente, uni, esc_suelo))[0] \
            if uni != "ZU" else {defecto_ucs(fuente, uni, esc_suelo): 1.0}
        w = pesos(n3, modo_mosaico)
        cn = 0.0
        for f, wf in w.items():
            if roca_desnudo and f == "afloramiento_roca":
                f = "suelo_desnudo"
            cn += wf * sum(p * CAT[f][0][g] for g, p in d.items())
        tot += cn * a
        for g, p in d.items():
            hsg[g] = hsg.get(g, 0) + p * a
    ax = x.a.sum()
    return round(tot / ax, 2), {g: round(v / ax * 100, 2) for g, v in sorted(hsg.items())}


def main():
    amva = pyogrio.read_dataframe(AMVA).to_crs("EPSG:32618")
    amva["geometry"] = shapely.make_valid(amva.geometry.values)
    pom = pyogrio.read_dataframe(POMCA, layer="Suelo").set_crs("EPSG:3116", allow_override=True).to_crs("EPSG:32618")
    pom["geometry"] = shapely.make_valid(shapely.force_2d(pom.geometry.values))
    pom["UNI"] = pom.apply(uni_pomca, axis=1)
    ig = pyogrio.read_dataframe(IGAC, encoding="utf-8").to_crs("EPSG:32618")
    ig["geometry"] = shapely.make_valid(ig.geometry.values)
    ig["UNI"] = ig.UCS.str.strip()
    out = {"decisiones": "BIAR 2026-12-06, diagnóstico §7.1 D1-D14",
           "catalogo": {k: {"cn": v[0], "fuente": v[1]} for k, v in CAT.items()},
           "n3_a_filas": {k: list(v) for k, v in N3.items()},
           "hsg_ucs_pomca": POMCA_UCS, "hsg_ucs_igac": IGAC_UCS, "zu": {"base": ZU_BASE, "sensibilidad": ZU_SENS},
           "escenarios_suelo": ESCENARIOS, "advertencias": []}
    adv = set()
    for k in ("IGUANA", "V1", "V2"):
        cu = cuenca(k)
        A = cu.area
        cob = recortar(amva, cu, ["N3_COBERT"])
        faltan = sorted(set(cob.N3_COBERT) - set(N3))
        if faltan:
            raise ValueError(f"{k}: clases N3 sin fila TR-55: {faltan}")
        r = {"area_km2": round(A / 1e6, 4)}
        for fuente, gdf, cols in (("POMCA", pom, ["UNI", "OBSERV", "SIMB_U_CAR", "RES_TAX_UC"]),
                                  ("IGAC", ig, ["UNI", "UCS", "UCS_F", "COMPONENTE", "PORCENTAJE"])):
            su = recortar(gdf, cu, cols)
            su["_id"] = range(len(su))
            x = gpd.overlay(cob, su[["_id", "UNI", "geometry"]], how="intersection", keep_geom_type=True)
            x["a"] = x.geometry.area
            for uni, i in zip(x.UNI, x._id):  # advertencias de componente dominante (D11)
                if uni != "ZU":
                    m = (dist_pomca if fuente == "POMCA" else dist_igac)(su.iloc[i], defecto_ucs(fuente, uni, {}))[1]
                    if m:
                        adv.add(m)
            res = {"suelo_cubre_pct": round(shapely.union_all(su.geometry.values).area / A * 100, 2),
                   "cruce_cubre_pct": round(x.a.sum() / A * 100, 2)}
            for e, esc in ESCENARIOS.items():
                cn, hs = cn_de(x, su, fuente, esc)
                res[f"cn_{e}"] = cn
                if e == "base":
                    res["hsg_pct_area_cruzada"] = hs
            for e, (modo, roca) in SENS_COB.items():
                res[f"cn_{e}"] = cn_de(x, su, fuente, {}, modo, roca)[0]
            r[fuente] = res
        cob["a"] = cob.geometry.area
        r["envolvente_n3_uniforme"] = {
            g: round(sum(sum(w * CAT[f][0][g] for f, w in pesos(n).items()) * a for n, a in zip(cob.N3_COBERT, cob.a))
                     / cob.a.sum(), 2) for g in G}
        out[k] = r
    out["advertencias"] = sorted(adv)
    (BASE / "resultados_c3_0b.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("IGUANA", "V1", "V2"):
        r = out[k]
        print(k, "envolvente", r["envolvente_n3_uniforme"])
        for f in ("POMCA", "IGAC"):
            v = r[f]
            print(f"  {f}: cruce {v['cruce_cubre_pct']} % HSG {v['hsg_pct_area_cruzada']}")
            print("     " + " | ".join(f"{e} {v['cn_' + e]}" for e in list(ESCENARIOS) + list(SENS_COB)))
    print("advertencias:", *out["advertencias"], sep="\n  ")


if __name__ == "__main__":
    main()
