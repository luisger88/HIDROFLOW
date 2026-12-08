"""producir_cn.py — CN espacial por cuenca para el motor (R4-C3-4).

Unidad C3-4 de docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §8, con las decisiones 1-30 de §7.1.

Para una cuenca (cuenca.geojson de HF-GEO):
  1. Cruza cobertura × suelo con hf_geo.producir_hsg (C3-3: AMVA 2022-2023 o IDEAM 2024 × POMCA Suelo,
     verificados por SHA-256) → CNᵢ por pieza → CN = Σ Aᵢ·CNᵢ / Σ Aᵢ en AMC II, sin mezcla con CN 98 (§6).
  2. Comprueba Σ áreas del cruce = área de la cuenca ± 0,5 %. Cobertura o suelo con menos del 99 % de
     la cuenca → error que nombra la capa (producir_hsg).
  3. Escribe <out>/hsg_cn.json y <out>/hsg_cuenca.geojson (C3-3, sin cambios) y <out>/cn.json: CN,
     estado, fuentes, SHA-256 de hsg_cn.json y de las tablas gobernadas (archivo y contenido), áreas, `pct_impermeable_derivado`
     (SOLO informativo: el motor no lo mezcla), sensibilidades, advertencias y, con --historico,
     la descomposición del delta frente al CN histórico 79,07 de La Iguana (tabla, cobertura, HSG).

Estado (decisión 31, R4-C3-6; decisión 32, R4-C3-7): "admisible" solo si las cuatro condiciones de la
decisión 31 están cumplidas. Los estados se CALCULAN con evidencia (hf_geo.condiciones_d31, criterios
versionados en HF_CN_CONDICIONES_D31.json): (a) cobertura admisible en HF_FUENTES_CN; (b) sensibilidad ARC
I/II/III de una corrida del motor con este CN (--tormenta <tormenta_diseno.json>, que se copia junto a cn.json
como evidencia_b_tormenta_diseno.json); (c) eventos observados de HF_EVENTOS_QP_OBSERVADOS (hoy ninguno);
(d) correspondencia de la cuenca con una subcuenca del POMCA (capa CuencaHidrografica de la GDB del POMCA) y
contraste con HF_POMCA_CAUDALES_MAX, o "no_disponible_demostrado". Si no, "provisional", y cn.json lista las
que faltan (`condiciones_d31.faltantes`). El hsg_cn.json de C3-3 conserva su estado de la decisión 7.

El motor (hf_hydro_cli.cjs --cn-json, C3-5) lee cn.json, verifica esos SHA-256 (también los de los criterios,
del dato POMCA, de los eventos, de la tabla ARC y de la copia de tormenta_diseno.json), vuelve a calcular las
cuatro condiciones y no usa un CN provisional salvo aceptación explícita (--aceptar-cn-provisional).

Uso (desde 07_TOOLBOX):
  python -m hf_geo.producir_cn --cuenca <cuenca.geojson> --out <carpeta>
        [--cobertura <shp>] [--cobertura-id cobertura_amva_2022_2023] [--suelo <GDB>] [--historico]
        [--tormenta <tormenta_diseno.json de una corrida del motor con este CN>]
Código de salida: 0 bien · 2 error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from hf_geo import catalogo_cn as cc
from hf_geo import condiciones_d31 as cd
from hf_geo import contraste_pomca as cp
from hf_geo import eventos_observados as eo
from hf_geo import hsg_ucs as hu
from hf_geo import mapeo_corine_n3 as mc
from hf_geo import producir_hsg as ph

VERSION = "1.0"
UNIDAD = "R4-C3-4"
TOL_AREA_PCT = 0.5
RUTA_CN_HISTORICO = cc.DIR_DATOS / "HF_CN_001.json"
RUTAS_TABLAS = {
    "HF_CN_CATALOGO_TR55": cc.RUTA_CATALOGO,
    "HF_CN_MAPEO_CORINE_N3": mc.RUTA_MAPEO,
    "HF_HSG_UCS": hu.RUTA_TABLA,
    "HF_FUENTES_CN": cc.RUTA_FUENTES,
    "HF_CN_CONDICIONES_D31": cd.RUTA_CONDICIONES,
    "HF_POMCA_CAUDALES_MAX": cp.RUTA_POMCA,
    "HF_EVENTOS_QP_OBSERVADOS": eo.RUTA_EVENTOS,
    "HF_ARC_NEH630_T10_1": cd.RUTA_ARC,
}
# Copia de la evidencia de (b) junto a cn.json. Nombre propio: el motor escribe tormenta_diseno.json en su
# carpeta de salida, que puede ser la misma, y no debe pisar la evidencia registrada.
EVIDENCIA_B = "evidencia_b_tormenta_diseno.json"
# Paso "tabla" del delta histórico: cada clase HF de producir_cn.py (57633c8) → fila del catálogo C3-1.
# Solo cambia Cultivos (§2.4: 71/78 eran C&T; la fila de hilera recta es 78/85 en B/C).
FILAS_CLASES_HF = {
    "Urbano": "urbano_residencial_65",
    "Bosque": "bosque_buena",
    "Cultivos": "cultivos_hilera_recta_buena",
}
REGLA_IMPERMEABLE = ("sin mezcla con CN 98: el % impermeable ya está en las filas urbanas de TR-55 (§6). "
                     "El motor usa fracción impermeable 0 con este CN; --impermeable con cn.json → error")


class ProducirCNError(ValueError):
    """Σ áreas fuera de tolerancia, cuenca fuera de la cobertura o histórico no reproducible."""


ERRORES = (ProducirCNError, ph.ProducirHSGError, hu.HSGUCSError, mc.MapeoCorineError,
           cc.CatalogoCNError, cc.FuentesCNError, cd.CondicionesD31Error, cp.ContrastePOMCAError,
           eo.EventosError)

_r = ph._r


# ---------------------------------------------------------------------------------------------
# Cálculos sobre las piezas del cruce (sin E/S)

def _area(piezas: list[dict]) -> float:
    a = math.fsum(p["area_m2"] for p in piezas)
    if a <= 0:
        raise ProducirCNError("área cruzada nula")
    return a


def pct_impermeable_derivado(piezas: list[dict], cat: dict, mapeo: dict) -> float:
    """% impermeable implícito en las filas TR-55 (pct_impermeable de cada fila; sin dato → 0).
    Solo informativo: ya está dentro del CN de las filas urbanas y el motor no lo vuelve a mezclar."""
    tot = []
    for p in piezas:
        w = mc.pesos(mapeo, cat, p["cod"])
        tot.append(p["area_m2"] * math.fsum(wf * float(cc.fila(cat, f).get("pct_impermeable") or 0)
                                            for f, wf in w.items()))
    return math.fsum(tot) / _area(piezas)


def cn_hsg_global(piezas: list[dict], cat: dict, mapeo: dict, dist_pct: dict) -> float:
    """CN de la misma cobertura con una distribución de HSG única para toda la cuenca (sin cruce)."""
    f = {g: float(dist_pct.get(g, 0.0)) / 100 for g in cc.GRUPOS}
    tot = []
    for p in piezas:
        w = mc.pesos(mapeo, cat, p["cod"])
        tot.append(p["area_m2"] * math.fsum(wf * math.fsum(fg * cc.cn(cat, fl, g) for g, fg in f.items() if fg)
                                            for fl, wf in w.items()))
    return math.fsum(tot) / _area(piezas)


def cargar_historico(ruta: Path | str = RUTA_CN_HISTORICO) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def delta_historico(piezas: list[dict], cat: dict, mapeo: dict, cn_c3: float, hist: dict) -> dict:
    """Delta del CN de C3 frente al CN histórico (HF_CN_001, 79,07 de La Iguana), por componente,
    sustituyendo uno a uno: tabla → cobertura → HSG. La suma de los pasos es exactamente cn_c3 − CN
    reproducido; la diferencia entre la referencia publicada y su reproducción se informa aparte."""
    dist = hist["hsg_distribucion_pct"]
    if any(float(dist.get(g, 0)) for g in ("A", "D")):
        raise ProducirCNError("HF_CN_001: la distribución histórica tiene A o D, pero solo registra CN de B y C")
    f = {g: float(dist[g]) / 100 for g in ("B", "C")}
    uns = hist["unidades"]
    a_tot = math.fsum(u["area_km2"] for u in uns)
    for u in uns:
        if u["clase_hf"] not in FILAS_CLASES_HF:
            raise ProducirCNError(f"HF_CN_001: clase {u['clase_hf']!r} sin fila del catálogo C3-1")
    h_rep = math.fsum(u["area_km2"] * math.fsum(f[g] * u[f"cn_hsg_{g}"] for g in f) for u in uns) / a_tot
    h_tab = math.fsum(u["area_km2"] * math.fsum(f[g] * cc.cn(cat, FILAS_CLASES_HF[u["clase_hf"]], g) for g in f)
                      for u in uns) / a_tot
    h_cob = cn_hsg_global(piezas, cat, mapeo, dist)
    pasos = [
        ("tabla", "catálogo C3-1 sobre las mismas coberturas96 y HSG global: Cultivos 'hilera recta, buena' "
                  "pasa de 71/78 (eran C&T) a 78/85 (§2.4); Urbano y Bosque no cambian", h_rep, h_tab),
        ("cobertura", "coberturas96 (1996) → cobertura de C3 con el mapeo CORINE N3 (C3-2), mismo HSG global "
                      "(incluye el cambio de vector de la cuenca)", h_tab, h_cob),
        ("hsg", "HSG global SoilGrids 0-5 cm (B 11,4 / C 88,6, sin cruce) → HSG espacial del POMCA por unidad "
                "(C3-3, decisiones 1-30)", h_cob, cn_c3),
    ]
    return {
        "referencia": {"archivo": RUTA_CN_HISTORICO.name, "caso": hist.get("caso"), "cn": hist.get("cn_final"),
                       "sha256": hist.get("sha256")},
        "cn_reproducido": _r(h_rep, 4),
        "referencia_menos_reproducido": _r(float(hist.get("cn_final", h_rep)) - h_rep, 4),
        "pasos": [{"componente": c, "descripcion": d, "cn_desde": _r(a, 4), "cn_hasta": _r(b, 4),
                   "delta": _r(b - a, 4)} for c, d, a, b in pasos],
        "cn_c3": _r(cn_c3, 4),
        "delta_total": _r(cn_c3 - h_rep, 4),
    }


# ---------------------------------------------------------------------------------------------
# SHA-256 de las tablas gobernadas

def tablas_sha(*docs: dict) -> dict:
    """Versión, sha256_contenido y SHA-256 del archivo de cada tabla gobernada usada."""
    out = {}
    for d in docs:
        tid = d["identificador"]
        ruta = RUTAS_TABLAS.get(tid)
        if ruta is None:
            raise ProducirCNError(f"tabla {tid!r} sin ruta registrada")
        out[tid] = {"version": d["version"], "sha256_contenido": d["sha256_contenido"],
                    "archivo": ruta.name, "sha256_archivo": ph.sha256_archivo(ruta)}
    return out


# ---------------------------------------------------------------------------------------------
# cn.json

def etiqueta_suelo(f_su: dict) -> str:
    """Decisiones 5 y 14: POMCA 1:25.000 dentro del POMCA; el IGAC oficial, fuera, como secundaria."""
    if f_su.get("rol") == "secundaria":
        return "fuente secundaria 1:100.000"
    return f_su["etiqueta"]


def construir(res_hsg: dict, piezas: list[dict], shas_salida: dict, cat: dict, mapeo: dict, tabla: dict,
              fuentes: dict, historico: dict | None = None, condiciones: dict | None = None,
              evidencias: dict | None = None) -> dict:
    """Contenido de cn.json a partir del resultado de C3-3 y sus piezas. El estado sale de la decisión 31,
    calculado (decisión 32) con `evidencias` (ver condiciones_d31.evaluar: tormenta, correspondencia, …)."""
    condiciones = condiciones if condiciones is not None else cd.cargar()
    evidencias = dict(evidencias or {})
    evidencias.setdefault("eventos", eo.cargar())
    evidencias.setdefault("pomca", cp.cargar_pomca())
    evidencias.setdefault("arc", cd.cargar_arc())
    exacto = ph.calcular_cn(piezas, tabla, cat, mapeo)
    cn_exacto = exacto["cn"]
    a_cruce_km2 = _area(piezas) / 1e6
    a_cuenca_km2 = float(res_hsg["cuenca"]["area_km2"])
    dif_pct = (a_cruce_km2 / a_cuenca_km2 - 1) * 100
    if abs(dif_pct) > TOL_AREA_PCT:
        raise ProducirCNError(f"Σ áreas del cruce = {a_cruce_km2:.4f} km² frente a {a_cuenca_km2:.4f} km² de la "
                              f"cuenca ({dif_pct:+.2f} %; tolerancia ±{TOL_AREA_PCT} %)")
    if _r(cn_exacto) != res_hsg["cn"]:
        raise ProducirCNError(f"CN recalculado {cn_exacto:.4f} distinto del de hsg_cn.json {res_hsg['cn']}")
    f_su = res_hsg["fuentes"]["suelo"]
    cob_id = res_hsg["fuentes"]["cobertura"]["id"]
    ev = cd.evaluar(condiciones, fuentes, cob_id,
                    dict(evidencias, cn_4d=res_hsg["cn_4d"], cuenca_sha256=res_hsg["cuenca"]["sha256"]))
    adv = list(res_hsg["advertencias"]) + ev["advertencias"]
    if ev["faltantes"]:
        adv.append("CN provisional por la decisión 31: faltan las condiciones " + ", ".join(ev["faltantes"])
                   + " (HF_CN_CONDICIONES_D31); el motor solo lo usa con --aceptar-cn-provisional")
    out = {
        "producto": "HF_CN_CUENCA",
        "unidad": UNIDAD,
        "version_modulo": VERSION,
        "estado": ev["estado"],
        "motivo_estado": ev["motivos"],
        "uso_motor": ("hf_hydro_cli.cjs --cn-json (C3-5). Un CN provisional no se usa por defecto: solo con "
                      "--aceptar-cn-provisional, y queda registrado como provisional (decisiones 7 y 31)"),
        "condiciones_d31": {
            "decision": 31, "decision_32": "estados calculados con evidencia; el archivo solo guarda criterios",
            "archivo": cd.RUTA_CONDICIONES.name, "version": condiciones["version"],
            "sha256_contenido": condiciones["sha256_contenido"],
            "sha256_archivo": ph.sha256_archivo(cd.RUTA_CONDICIONES),
            "cobertura_id": cob_id, "cuenca_sha256": res_hsg["cuenca"]["sha256"],
            "condiciones": ev["condiciones"], "faltantes": ev["faltantes"]},
        "cn": {"valor": res_hsg["cn"], "valor_4d": res_hsg["cn_4d"], "condicion_humedad": "AMC II",
               "fuente": "coberturas_hsg", "metodo": res_hsg["metodo"]},
        "regla_impermeable": REGLA_IMPERMEABLE,
        "pct_impermeable_derivado": {
            "valor": _r(pct_impermeable_derivado(piezas, cat, mapeo)),
            "uso": "solo informativo: % impermeable implícito en las filas TR-55; no entra en calcCNdinamico (§6)"},
        "cuenca": res_hsg["cuenca"],
        "areas": {"cuenca_km2": _r(a_cuenca_km2, 4), "cruzada_km2": _r(a_cruce_km2, 4),
                  "diferencia_pct": _r(dif_pct, 3), "tolerancia_pct": TOL_AREA_PCT,
                  "cobertura_cubre_pct": res_hsg["cobertura_cubre_pct"],
                  "suelo_cubre_pct": res_hsg["suelo_cubre_pct"], "cruce_cubre_pct": res_hsg["cruce_cubre_pct"]},
        "suelo": {"id": f_su["id"], "rol": f_su["rol"], "fuente": etiqueta_suelo(f_su),
                  "secundaria": f_su.get("rol") == "secundaria"},
        "fuentes": res_hsg["fuentes"],
        "tablas": tablas_sha(cat, mapeo, tabla, fuentes, condiciones, evidencias["pomca"], evidencias["eventos"],
                             evidencias["arc"]),
        "salidas_c3_3": {n: {"archivo": n, "sha256": h} for n, h in shas_salida.items()},
        "hsg_pct_area_cruzada": res_hsg["hsg_pct_area_cruzada"],
        "unidades_suelo": res_hsg["unidades_suelo"],
        "cobertura_pct_cuenca": res_hsg["cobertura_pct_cuenca"],
        "sensibilidades": res_hsg["sensibilidades"],
        "advertencias": adv,
        "contrastes": res_hsg["contrastes"],
    }
    torm = evidencias.get("tormenta")
    if torm is not None:  # escribir() deja la copia junto a cn.json; cn_origen.cjs verifica su SHA-256
        out["evidencias_d31"] = {"b": {"archivo": torm["archivo"], "sha256": torm["sha256"],
                                       "origen": Path(torm.get("origen", torm["archivo"])).name}}
    if historico is not None:
        out["delta_historico"] = delta_historico(piezas, cat, mapeo, cn_exacto, historico)
    return out


# ---------------------------------------------------------------------------------------------
# Productor (E/S)

def producir(cuenca: Path | str, *, cobertura_id: str = "cobertura_amva_2022_2023",
             fuentes: dict | None = None, **kw) -> tuple:
    """producir_hsg.producir con las piezas; la cuenca fuera de la cobertura da un error que nombra la capa."""
    fuentes = fuentes if fuentes is not None else cc.cargar_fuentes()
    try:
        return ph.producir(cuenca, cobertura_id=cobertura_id, fuentes=fuentes, devolver_piezas=True, **kw)
    except ph.ProducirHSGError as e:
        if "fuera de la capa de cobertura" in str(e):
            f = cc.fuente(fuentes, cobertura_id)
            raise ProducirCNError(f"cuenca fuera de la capa de cobertura {f['nombre']} ({cobertura_id}): {e}") from None
        raise


def leer_tormenta(ruta: Path | str) -> dict:
    """tormenta_diseno.json de una corrida del motor (evidencia de (b)): {"archivo", "sha256", "doc", "bytes"}."""
    ruta = Path(ruta)
    try:
        b = ruta.read_bytes()
        doc = json.loads(b.decode("utf-8"))
    except (OSError, ValueError) as e:
        raise ProducirCNError(f"--tormenta {ruta}: no se pudo leer: {e}") from None
    if not isinstance(doc, dict) or "arc" not in doc:
        raise ProducirCNError(f"--tormenta {ruta}: no es un tormenta_diseno.json del motor (sin bloque arc)")
    return {"archivo": EVIDENCIA_B, "origen": str(ruta), "sha256": hashlib.sha256(b).hexdigest(), "doc": doc,
            "bytes": b}


def escribir(out: Path | str, res_hsg: dict, suelo, piezas: list[dict], *, tabla: dict, cat: dict, mapeo: dict,
             fuentes: dict, historico: dict | None = None, condiciones: dict | None = None,
             evidencias: dict | None = None) -> tuple[dict, dict[str, str]]:
    """Escribe hsg_cn.json, hsg_cuenca.geojson (C3-3), la copia de la evidencia de (b) y cn.json.
    Devuelve (cn, SHA-256 por archivo)."""
    out = Path(out)
    shas = ph.escribir(res_hsg, suelo, tabla, out)
    torm = (evidencias or {}).get("tormenta")
    if torm is not None:
        (out / EVIDENCIA_B).write_bytes(torm["bytes"])
        shas[EVIDENCIA_B] = torm["sha256"]
    cn = construir(res_hsg, piezas, {k: v for k, v in shas.items() if k != EVIDENCIA_B}, cat, mapeo, tabla,
                   fuentes, historico, condiciones, evidencias)
    js = out / "cn.json"
    # newline="\n": mismos bytes (y SHA-256) en Windows y en Linux.
    js.write_text(json.dumps(cn, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    shas[js.name] = ph.sha256_archivo(js)
    return cn, shas


def ejecutar(cuenca: Path | str, out: Path | str, *, historico: bool = False, tormenta: Path | str | None = None,
             **kw) -> tuple[dict, dict[str, str]]:
    """Carga las tablas, produce, calcula las condiciones de la decisión 31 y escribe. Lo usa
    hidroflow_cli.py run --cn-c3. `tormenta`: tormenta_diseno.json de una corrida con este CN (evidencia de (b))."""
    cat = kw.pop("cat", None) or cc.cargar_catalogo()
    mapeo = kw.pop("mapeo", None) or mc.cargar_mapeo(cat=cat)
    tabla = kw.pop("tabla", None) or hu.cargar_tabla()
    fuentes = kw.pop("fuentes", None) or cc.cargar_fuentes()
    condiciones = kw.pop("condiciones", None) or cd.cargar()
    pomca = kw.pop("pomca", None) or cp.cargar_pomca()
    evid = {"pomca": pomca, "tormenta": leer_tormenta(tormenta) if tormenta else None}
    res, su, piezas = producir(cuenca, tabla=tabla, cat=cat, mapeo=mapeo, fuentes=fuentes, **kw)
    evid["correspondencia"] = cp.evaluar_cuenca(cuenca, kw.get("suelo"), cd.criterio(condiciones, "d"),
                                                fuentes=fuentes, pomca=pomca,
                                                verificar_sha=kw.get("verificar_sha", True))
    return escribir(out, res, su, piezas, tabla=tabla, cat=cat, mapeo=mapeo, fuentes=fuentes,
                    historico=cargar_historico() if historico else None, condiciones=condiciones,
                    evidencias=evid)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m hf_geo.producir_cn", description=__doc__.splitlines()[0])
    p.add_argument("--cuenca", required=True, help="cuenca.geojson de HF-GEO")
    p.add_argument("--out", required=True, help="carpeta de salida (fuera de las fuentes)")
    p.add_argument("--cobertura", help="capa de cobertura (por defecto, la registrada en HF_FUENTES_CN)")
    p.add_argument("--cobertura-id", default="cobertura_amva_2022_2023", choices=sorted(ph.LECTORES))
    p.add_argument("--suelo", help="GDB del POMCA (por defecto $HIDROFLOW_DATA_ROOT/" + ph.GDB_POMCA.as_posix() + ")")
    p.add_argument("--historico", action="store_true",
                   help="descomponer el delta frente al CN histórico de HF_CN_001 (79,07, solo La Iguana)")
    p.add_argument("--tormenta", help="tormenta_diseno.json de una corrida del motor con este CN: evidencia de la "
                                      "condición (b) y Q de HidroFlow para el contraste (d) de la decisión 31")
    a = p.parse_args(argv)
    try:
        cn, shas = ejecutar(a.cuenca, a.out, historico=a.historico, cobertura=a.cobertura,
                            cobertura_id=a.cobertura_id, suelo=a.suelo, tormenta=a.tormenta)
    except ERRORES as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    ar = cn["areas"]
    print(f"{cn['cuenca']['archivo']} ({ar['cuenca_km2']} km²): CN {cn['cn']['valor']} [{cn['estado']}] · "
          f"Σ áreas {ar['cruzada_km2']} km² ({ar['diferencia_pct']:+.3f} %) · "
          f"% impermeable derivado {cn['pct_impermeable_derivado']['valor']} (informativo) · suelo {cn['suelo']['fuente']}")
    if "delta_historico" in cn:
        d = cn["delta_historico"]
        print(f"  delta frente a {d['referencia']['cn']} (reproducido {d['cn_reproducido']}): {d['delta_total']:+.4f}")
        for s in d["pasos"]:
            print(f"    {s['componente']:10s} {s['cn_desde']:8.4f} → {s['cn_hasta']:8.4f} ({s['delta']:+.4f})")
    for c in cn["condiciones_d31"]["condiciones"]:
        print(f"  ({c['id']}) {c['estado']}" + (f" — {c['motivo']}" if c["motivo"] else ""))
    for m in cn["motivo_estado"]:
        print(f"  · {m}")
    for m in cn["advertencias"]:
        print(f"  ! {m}")
    for n, h in shas.items():
        print(f"  {n} sha256 {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
