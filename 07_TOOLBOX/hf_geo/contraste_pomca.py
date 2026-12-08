"""contraste_pomca.py — condición (d) de la decisión 31 calculada con evidencia (R4-C3-7, decisión 32).

docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (decisiones 31 y 32) y §7.8.

  1. ¿La cuenca de HidroFlow corresponde a una subcuenca del POMCA del río Aburrá? Se cruza su polígono con
     la capa CuencaHidrografica de la GDB del POMCA (68 subcuencas; la misma GDB de suelos de C3-3, verificada
     con su MANIFIESTO_SHA256.csv). Corresponde si comparten al menos el 90 % del área de cada una (criterio
     versionado en HF_CN_CONDICIONES_D31 → (d) → correspondencia). La subcuenca se identifica por su nombre
     (NOMENCLAT = tabla 35 del Tomo II) y de ahí su código NSS y sus caudales (HF_POMCA_CAUDALES_MAX).
  2. Si corresponde, el contraste es Q POMCA frente a Q HidroFlow por Tr (los Tr comunes) y su diferencia en %,
     con advertencia si la razón HidroFlow / POMCA supera 2 o es menor que 0,5. Si no corresponde, el
     resultado es "no corresponde" con la evidencia (SHA-256 de la capa y de la cuenca, y la subcuenca más
     cercana con sus fracciones).

Uso: python -m hf_geo.contraste_pomca --cuenca <cuenca.geojson> [--gdb <GDB_POMCA_2701_01.gdb>]
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
import warnings
from pathlib import Path

from hf_geo import catalogo_cn as cc
from hf_geo import producir_hsg as ph

IDENTIFICADOR = "HF_POMCA_CAUDALES_MAX"
RUTA_POMCA = cc.DIR_DATOS / f"{IDENTIFICADOR}.json"
RX_SHA = re.compile(r"^[0-9a-f]{64}$")


class ContrastePOMCAError(ValueError):
    """Dato POMCA no válido, capa de subcuencas sin verificar o nombre sin subcuenca en la tabla 35."""


# Tipo de caudal máximo del POMCA → cómo se compara con el Qp (pico instantáneo del hidrograma) de HidroFlow.
TIPOS_CAUDAL = {
    "maximo_instantaneo_anual": "pico instantáneo contra pico instantáneo: sin conversión (Tomo II, tabla 81)",
    "maximo_medio_diario_anual": "medio diario contra pico instantáneo: declarar; la conversión a pico (p. ej. "
                                 "Fuller) solo como sensibilidad, no adoptada",
}

def normalizar_nombre(nombre: str) -> str:
    """Igual que build_pomca_caudales_max.normalizar_nombre: sin tildes (la Ñ se conserva), mayúsculas."""
    t = unicodedata.normalize("NFD", str(nombre).replace("Ñ", "\0").replace("ñ", "\0"))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").replace("\0", "Ñ")
    return re.sub(r"\s+", " ", t).strip().upper()


# ---------------------------------------------------------------------------------------------
# Dato gobernado HF_POMCA_CAUDALES_MAX

def validar_pomca(doc: dict) -> None:
    trs = doc.get("tr")
    if not isinstance(trs, list) or not trs or not all(isinstance(t, str) for t in trs):
        raise ContrastePOMCAError("tr: lista de periodos de retorno (texto) vacía o no válida")
    f = doc.get("fuente") or {}
    for k in ("sha256_pdf", "sha256_hoja"):
        if not RX_SHA.match(str(f.get(k, ""))):
            raise ContrastePOMCAError(f"fuente.{k}: SHA-256 no válido")
    m = doc.get("metodo_pomca") or {}
    if not m.get("cita") or not isinstance(m.get("usa_scs_cn"), bool):
        raise ContrastePOMCAError("metodo_pomca: falta la cita o usa_scs_cn")
    if m.get("tipo_caudal") not in TIPOS_CAUDAL or not m.get("tipo_caudal_evidencia") or not m.get("estaciones"):
        raise ContrastePOMCAError("metodo_pomca: falta tipo_caudal (con su evidencia) o las estaciones del escalamiento")
    subs = doc.get("subcuencas")
    if not isinstance(subs, list) or not subs:
        raise ContrastePOMCAError("subcuencas vacía")
    vistos = set()
    for s in subs:
        q = s.get("q_centesimas_m3s")
        if not (isinstance(q, list) and len(q) == len(trs) and all(isinstance(x, int) and x > 0 for x in q)):
            raise ContrastePOMCAError(f"{s.get('codigo_nss')}: q_centesimas_m3s no válido")
        if s.get("nombre_normalizado") != normalizar_nombre(s.get("nombre", "")):
            raise ContrastePOMCAError(f"{s.get('codigo_nss')}: nombre_normalizado no coincide con el nombre")
        if s["nombre_normalizado"] in vistos:
            raise ContrastePOMCAError(f"nombre repetido: {s['nombre_normalizado']}")
        vistos.add(s["nombre_normalizado"])


def cargar_pomca(ruta: Path | str = RUTA_POMCA) -> dict:
    doc = cc._leer_json(Path(ruta), IDENTIFICADOR, ContrastePOMCAError)
    validar_pomca(doc)
    return doc


def subcuenca_por_nombre(pomca: dict, nombre: str) -> dict:
    n = normalizar_nombre(nombre)
    for s in pomca["subcuencas"]:
        if s["nombre_normalizado"] == n:
            return s
    raise ContrastePOMCAError(f"la subcuenca {nombre!r} de la capa no está en la tabla 35 ({IDENTIFICADOR})")


# ---------------------------------------------------------------------------------------------
# 1. Correspondencia espacial (sin E/S)

def _r(x: float, n: int = 4) -> float:
    return float(round(float(x), n)) + 0.0


def correspondencia(cuenca_geom, subcuencas, pomca: dict, criterio: dict, campo_nombre: str = "NOMENCLAT") -> dict:
    """`subcuencas`: GeoDataFrame en el CRS de `cuenca_geom` (métrico) con `campo_nombre`.
    Devuelve la evaluación con los candidatos que se solapan (de mayor a menor intersección)."""
    a_hf = cuenca_geom.area
    if a_hf <= 0:
        raise ContrastePOMCAError("cuenca de área nula")
    cand = []
    for nombre, geom in zip(subcuencas[campo_nombre], subcuencas.geometry):
        inter = geom.intersection(cuenca_geom).area
        if inter <= 0:
            continue
        s = subcuenca_por_nombre(pomca, nombre)
        cand.append({
            "nombre": s["nombre"], "codigo_nss": s["codigo_nss"], "consecutivo": s["consecutivo"],
            "area_subcuenca_km2": _r(geom.area / 1e6), "interseccion_km2": _r(inter / 1e6),
            "fraccion_cuenca_hidroflow_pct": _r(100 * inter / a_hf, 2),
            "fraccion_subcuenca_pomca_pct": _r(100 * inter / geom.area, 2),
        })
    cand.sort(key=lambda c: (-c["interseccion_km2"], c["codigo_nss"]))
    f_hf = criterio["fraccion_min_cuenca_hidroflow_pct"]
    f_po = criterio["fraccion_min_subcuenca_pomca_pct"]
    mejor = cand[0] if cand else None
    corresponde = bool(mejor and mejor["fraccion_cuenca_hidroflow_pct"] >= f_hf
                       and mejor["fraccion_subcuenca_pomca_pct"] >= f_po)
    if not mejor:
        motivo = "la cuenca no se solapa con ninguna subcuenca del POMCA"
    elif corresponde:
        motivo = (f"corresponde a {mejor['codigo_nss']} {mejor['nombre']}: comparten el "
                  f"{mejor['fraccion_cuenca_hidroflow_pct']} % de la cuenca de HidroFlow y el "
                  f"{mejor['fraccion_subcuenca_pomca_pct']} % de la subcuenca (mínimos {f_hf} % y {f_po} %)")
    else:
        motivo = (f"no corresponde a ninguna subcuenca del POMCA: la de mayor solape, {mejor['codigo_nss']} "
                  f"{mejor['nombre']}, comparte el {mejor['fraccion_cuenca_hidroflow_pct']} % de la cuenca de "
                  f"HidroFlow y el {mejor['fraccion_subcuenca_pomca_pct']} % de la subcuenca (mínimos {f_hf} % y "
                  f"{f_po} %)")
    return {
        "corresponde": corresponde,
        "motivo": motivo,
        "criterio": {"fraccion_min_cuenca_hidroflow_pct": f_hf, "fraccion_min_subcuenca_pomca_pct": f_po},
        "area_cuenca_hidroflow_km2": _r(a_hf / 1e6),
        "subcuenca": ({k: mejor[k] for k in ("codigo_nss", "nombre", "consecutivo")} if corresponde else None),
        "candidatos": cand[:5],
        "n_candidatos": len(cand),
    }


# ---------------------------------------------------------------------------------------------
# 2. Contraste de caudales (sin E/S)

def tabla_contraste(pomca: dict, codigo_nss: str, qp_diseno: list[dict], razon_max: float, razon_min: float) -> dict:
    """Q POMCA frente a Q HidroFlow (qp_diseno de tormenta_diseno.json) para los Tr comunes."""
    s = next((x for x in pomca["subcuencas"] if x["codigo_nss"] == codigo_nss), None)
    if s is None:
        raise ContrastePOMCAError(f"{codigo_nss} no está en {IDENTIFICADOR}")
    q_po = {float(t): c / 100 for t, c in zip(pomca["tr"], s["q_centesimas_m3s"])}
    filas, adv = [], []
    for r in qp_diseno:
        tr = float(r["Tr"])
        if tr not in q_po:
            continue
        qh, qp = float(r["Qp_m3s"]), q_po[tr]
        razon = qh / qp
        fuera = razon > razon_max or razon < razon_min
        filas.append({"tr": r["Tr"], "q_pomca_m3s": qp, "q_hidroflow_m3s": _r(qh, 2), "razon": _r(razon, 3),
                      "diferencia_pct": _r(100 * (qh - qp) / qp, 1), "advertencia": fuera})
        if fuera:
            adv.append(f"Tr {r['Tr']}: Q HidroFlow {qh:.2f} m³/s / Q POMCA {qp:.2f} m³/s = {razon:.2f} "
                       f"(fuera de {razon_min:g}-{razon_max:g})")
    if not filas:
        raise ContrastePOMCAError("no hay periodos de retorno comunes entre HidroFlow y el POMCA")
    sin_par = [r["Tr"] for r in qp_diseno if float(r["Tr"]) not in q_po]
    return {"subcuenca": {"codigo_nss": s["codigo_nss"], "nombre": s["nombre"], "consecutivo": s["consecutivo"]},
            "filas": filas, "tr_sin_valor_pomca": sin_par, "advertencias": adv,
            "razon_advertencia": {"maxima": razon_max, "minima": razon_min},
            "tipo_caudal_pomca": pomca["metodo_pomca"]["tipo_caudal"],
            "comparabilidad": TIPOS_CAUDAL[pomca["metodo_pomca"]["tipo_caudal"]]}


# ---------------------------------------------------------------------------------------------
# E/S: capa de subcuencas de la GDB del POMCA

def leer_subcuencas(ruta, capa: str, campo_nombre: str, cuenca_geom):
    """Subcuencas cuyo recuadro toca la cuenca, en EPSG:32618, con la geometría completa (sin recortar)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ph._leer_capa(ruta, capa, (campo_nombre,), cuenca_geom)


def evaluar_cuenca(cuenca: Path | str, gdb: Path | str | None, criterios_d: dict, *, fuentes: dict | None = None,
                   pomca: dict | None = None, verificar_sha: bool = True) -> dict:
    """Correspondencia de la cuenca con las subcuencas del POMCA, con la evidencia de la capa usada."""
    pomca = pomca if pomca is not None else cargar_pomca()
    fuentes = fuentes if fuentes is not None else cc.cargar_fuentes()
    cs = criterios_d["capa_subcuencas"]
    gdb = Path(gdb) if gdb else ph.ruta_suelo_por_defecto()
    verif = None
    if verificar_sha:
        try:
            verif = ph.verificar_suelo_gdb(gdb, cs["capa"], cc.fuente(fuentes, cs["fuente_id"]))
        except ph.ProducirHSGError as e:
            raise ContrastePOMCAError(f"capa de subcuencas del POMCA: {e}") from None
    cuenca = Path(cuenca)
    geom = ph.leer_cuenca(cuenca)
    subs = leer_subcuencas(gdb, cs["capa"], cs["campo_nombre"], geom)
    r = correspondencia(geom, subs, pomca, criterios_d["correspondencia"], cs["campo_nombre"])
    r["evidencia"] = {
        "cuenca": {"archivo": cuenca.name, "sha256": ph.sha256_archivo(cuenca)},
        "capa": {"gdb": gdb.name, "capa": cs["capa"], "campo_nombre": cs["campo_nombre"],
                 "fuente_id": cs["fuente_id"], "verificacion_sha256": verif},
        "dato_pomca": {"archivo": RUTA_POMCA.name, "version": pomca["version"],
                       "sha256_contenido": pomca["sha256_contenido"],
                       "sha256_pdf": pomca["fuente"]["sha256_pdf"], "sha256_hoja": pomca["fuente"]["sha256_hoja"]},
    }
    return r


def main(argv=None) -> int:
    from hf_geo import condiciones_d31 as cd

    p = argparse.ArgumentParser(prog="python -m hf_geo.contraste_pomca", description=__doc__.splitlines()[0])
    p.add_argument("--cuenca", required=True)
    p.add_argument("--gdb", help="GDB del POMCA (por defecto $HIDROFLOW_DATA_ROOT/" + ph.GDB_POMCA.as_posix() + ")")
    a = p.parse_args(argv)
    try:
        crit = cd.criterios(cd.cargar(), "d")
        r = evaluar_cuenca(a.cuenca, a.gdb, crit)
    except (ContrastePOMCAError, cd.CondicionesD31Error, ph.ProducirHSGError, cc.FuentesCNError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(r["motivo"])
    for c in r["candidatos"]:
        print(f"  {c['codigo_nss']:12s} {c['nombre']:32s} {c['area_subcuenca_km2']:9.4f} km²  "
              f"∩ {c['interseccion_km2']:8.4f} km²  {c['fraccion_cuenca_hidroflow_pct']:6.2f} % de HidroFlow  "
              f"{c['fraccion_subcuenca_pomca_pct']:6.2f} % del POMCA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
