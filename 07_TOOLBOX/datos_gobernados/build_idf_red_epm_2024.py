#!/usr/bin/env python
"""build_idf_red_epm_2024.py — Ingesta de la red IDF oficial EPM 2024 (R4-C2b-1).

HERRAMIENTA DE INGESTA, NO DEPENDENCIA DEL MOTOR.
  Usa openpyxl y pypdf (lectura de las fuentes) y pyproj (conversión de
  coordenadas). El motor (hidroflow_cli.py, hf_hydro_cli.cjs) NO importa este
  script: solo consumirá el JSON que produce. openpyxl y pypdf no forman parte
  del lock del motor (environment.win-64.lock.txt / requirements.txt) y no deben
  añadirse por este script.

Qué hace
  1. Localiza las fuentes en  $HIDROFLOW_DATA_ROOT/IDF_EPM_2024  (solo lectura).
  2. Verifica el SHA-256 de cada archivo contra MANIFIESTO_SHA256.csv ANTES de
     leerlo; cualquier diferencia o archivo ausente es un error.
  3. Lee los parámetros k-n-c por Tr del xlsx oficial (fuente primaria) y los
     coteja con el texto extraído del PDF oficial (encabezado, período, método,
     Tr, k-n-c, tabla de intensidades, fecha). Cualquier discrepancia es un
     error, salvo un k-n-c distinto que la tabla de intensidades publicada
     resuelve sin ambigüedad: se adopta el que la reproduce y se registra.
  4. Comprueba que la ecuación oficial i = k/(c+d)^n (d en horas) reproduce la
     tabla de intensidades publicada (tolerancia 0,051 mm/h).
  5. Lee coordenadas de Coordenadas_IDF_EPM_AMVA.xlsx (hoja 15_Estaciones),
     verifica que la hoja "Coordenadas" de cada xlsx IDF sea idéntica, y coteja
     con la hoja 21_Estaciones y con Coor_Estac_EPM.xlsx (catálogo). Diferencias
     > 50 m se registran como discrepancias (no detienen la ingesta).
  6. Convierte a EPSG:4326 y EPSG:32618 con pyproj.
  7. Evalúa la admisibilidad (criterio Ingeniería BIAR, 2026-12-06): una
     estación es admisible solo si su documento fuente trae entidad, código,
     período de registro y método de ajuste, y está identificado por SHA-256.
     Los años efectivos no son requisito: null con nota si no se declaran.
  8. Escribe HF_IDF_RED_EPM_2024.json de forma determinista (sin marcas de
     tiempo, claves ordenadas, redondeos fijos).

Uso
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python 07_TOOLBOX/datos_gobernados/build_idf_red_epm_2024.py [--salida RUTA]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

import openpyxl  # ingesta
import pypdf     # ingesta
from pyproj import CRS, Geod, Transformer

VERSION_SCRIPT = "1.0.0"
SUBDIR_FUENTE = "IDF_EPM_2024"
TR_ESPERADOS = ["2.33", "5", "10", "25", "50", "100"]
DURACIONES_MIN = [15, 30, 60, 120, 240, 360]
UMBRAL_DISCREPANCIA_M = 50.0
# mm/h: media unidad del redondeo de la tabla oficial (0,1) más el efecto de
# publicar k-n-c con 5 decimales (2701036 Tr25 360 min: 0,0500022).
TOL_INTENSIDAD = 0.051

# CRS de origen: ninguna fuente lo declara. Las coordenadas están en grados
# decimales; en Colombia el marco oficial es MAGNA-SIRGAS (EPSG:4686), cuyo
# elipsoide (GRS80) y marco (SIRGAS/ITRF) difieren de WGS84 en < 1 m.
CRS_ORIGEN = "EPSG:4686"


class IngestaError(RuntimeError):
    pass


# ───────────────────────── utilidades ─────────────────────────

def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest().upper()


def norm(s) -> str:
    """Mayúsculas, sin tildes, '_' y espacios (incluido NBSP) colapsados."""
    s = str(s).replace("\xa0", " ").replace("_", " ")
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()


def tr_clave(txt: str) -> str:
    v = float(txt)
    return str(int(v)) if v == int(v) else repr(v)


def leer_manifiesto(raiz: Path) -> dict[str, dict]:
    ruta = raiz / "MANIFIESTO_SHA256.csv"
    if not ruta.is_file():
        raise IngestaError(f"No existe el manifiesto {ruta}")
    out = {}
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        for fila in csv.DictReader(f):
            rel = fila["Archivo"].replace("\\", "/")
            out[rel] = {"bytes": int(fila["Bytes"]), "sha256": fila["SHA256"].upper()}
    return out


def verificar(raiz: Path, manifiesto: dict, rel: str) -> Path:
    """Verifica tamaño y SHA-256 contra el manifiesto antes de cualquier lectura."""
    if rel not in manifiesto:
        raise IngestaError(f"{rel} no está en MANIFIESTO_SHA256.csv")
    ruta = raiz / rel
    if not ruta.is_file():
        raise IngestaError(f"Falta la fuente {ruta}")
    esperado = manifiesto[rel]
    if ruta.stat().st_size != esperado["bytes"]:
        raise IngestaError(f"{rel}: tamaño {ruta.stat().st_size} ≠ manifiesto {esperado['bytes']}")
    real = sha256(ruta)
    if real != esperado["sha256"]:
        raise IngestaError(f"{rel}: SHA-256 {real} ≠ manifiesto {esperado['sha256']}")
    return ruta


# ───────────────────────── lectura de una curva ─────────────────────────

RX_ENCABEZADO = re.compile(r"Estaci[oó]n:\s*(?P<nombre>\S+)\s*\((?P<codigo>\d+)\)")
RX_PERIODO = re.compile(r"Periodo:\s*(?P<ini>\d{4})\s*-\s*(?P<fin>\d{4})")
RX_FECHA = re.compile(r"Fecha Elaboraci[oó]n:\s*(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<a>\d{4})")
RX_DISTRIB = re.compile(r"Distribuci[oó]n de probabilidad\s+(?P<dist>\w+)")
RX_KNC = re.compile(r"Tr = (?P<tr>[\d.]+) años\s+(?P<k>[\d.]+)\s+(?P<n>[\d.]+)\s+(?P<c>[\d.]+)\s*$")
RX_INT = re.compile(r"^(?P<d>\d+) min\s+(?P<vals>[\d.\s]+)$")
RX_ENTIDAD = re.compile(r"EMPRESAS P[UÚ]BLICAS DE MEDELL[IÍ]N")


def parsear_texto(texto: str) -> dict:
    """Extrae de un texto (PDF o celdas del xlsx unidas por líneas) los campos de la curva."""
    r = {"knc": {}, "intensidades": {}}
    m = RX_ENCABEZADO.search(texto)
    r["nombre_curva"] = m.group("nombre").replace("_", " ") if m else None
    r["codigo"] = m.group("codigo") if m else None
    m = RX_PERIODO.search(texto)
    r["periodo"] = (int(m.group("ini")), int(m.group("fin"))) if m else None
    m = RX_FECHA.search(texto)
    r["fecha"] = f"{m.group('a')}-{int(m.group('m')):02d}-{int(m.group('d')):02d}" if m else None
    m = RX_DISTRIB.search(texto)
    r["distribucion"] = m.group("dist") if m else None
    m = RX_ENTIDAD.search(texto)
    r["entidad"] = "EMPRESAS PÚBLICAS DE MEDELLÍN" if m else None
    r["ecuacion_texto"] = "k/(c + d)n" in texto.replace("  ", " ")
    r["d_en_horas"] = bool(re.search(r"d\s*:\s*Duraci[oó]n \(horas\)", texto))
    r["i_en_mm_hr"] = bool(re.search(r"i\s*:\s*Intensidad de precipitaci[oó]n \(mm/hr\)", texto))
    r["anios_efectivos"] = None  # ningún patrón: el documento no los publica
    if re.search(r"a[nñ]os? efectivos|n[uú]mero de a[nñ]os|registros? v[aá]lidos", texto, re.I):
        raise IngestaError("El documento menciona años efectivos: actualizar el parser antes de continuar.")
    for linea in texto.splitlines():
        linea = linea.strip()
        m = RX_KNC.match(linea)
        if m:
            r["knc"][tr_clave(m.group("tr"))] = {"k": m.group("k"), "n": m.group("n"), "c": m.group("c")}
            continue
        m = RX_INT.match(linea)
        if m:
            vals = m.group("vals").split()
            if len(vals) == len(TR_ESPERADOS):
                r["intensidades"][int(m.group("d"))] = vals
    return r


def texto_pdf(ruta: Path) -> str:
    lector = pypdf.PdfReader(str(ruta))
    if len(lector.pages) != 1:
        raise IngestaError(f"{ruta.name}: se esperaba 1 página, hay {len(lector.pages)}")
    return lector.pages[0].extract_text()


def texto_xlsx(wb) -> str:
    """Une las celdas no vacías de cada fila de 'Table 1' con espacios, una fila por línea."""
    ws = wb["Table 1"]
    lineas = []
    for fila in ws.iter_rows(values_only=True):
        celdas = [str(v) for v in fila if v is not None]
        if celdas:
            lineas.extend(" ".join(celdas).splitlines())
    return "\n".join(lineas)


def coords_hoja(ws, cols: tuple[int, int, int, int, int], fila_ini: int = 2) -> dict[str, dict]:
    """cols = índices (lat, lon, elev, codigo, nombre)."""
    out = {}
    for fila in ws.iter_rows(min_row=fila_ini, values_only=True):
        if fila[cols[3]] is None:
            continue
        cod = str(fila[cols[3]]).strip()
        out[cod] = {"lat": float(fila[cols[0]]), "lon": float(fila[cols[1]]),
                    "elev": fila[cols[2]], "nombre": norm(fila[cols[4]])}
    return out


# ───────────────────────── programa ─────────────────────────

def construir(raiz: Path) -> dict:
    man = leer_manifiesto(raiz)
    geod = Geod(ellps="WGS84")
    a_4326 = Transformer.from_crs(CRS_ORIGEN, "EPSG:4326", always_xy=True)
    a_32618 = Transformer.from_crs(CRS_ORIGEN, "EPSG:32618", always_xy=True)

    def dist_m(a, b):
        return geod.inv(a["lon"], a["lat"], b["lon"], b["lat"])[2]

    # Coordenadas
    rel_amva = "coordenadas/Coordenadas_IDF_EPM_AMVA.xlsx"
    rel_cat = "coordenadas/Coor_Estac_EPM.xlsx"
    rel_cpdf = "coordenadas/IDF_PDF_Coor_EPM.pdf"
    wb_amva = openpyxl.load_workbook(verificar(raiz, man, rel_amva), read_only=True, data_only=True)
    c15 = coords_hoja(wb_amva["15_Estaciones"], (0, 1, 2, 3, 4))
    c21 = coords_hoja(wb_amva["21_Estaciones"], (2, 3, 4, 1, 0))
    wb_cat = openpyxl.load_workbook(verificar(raiz, man, rel_cat), read_only=True, data_only=True)
    cat = {}
    for fila in wb_cat["Hoja1"].iter_rows(min_row=2, values_only=True):
        if fila[1] is None:
            continue
        nombre = norm(re.sub(r"\[.*?\]", "", str(fila[2])))
        cat[str(fila[1]).strip()] = {"lat": float(fila[8]), "lon": float(fila[9]), "elev": fila[7],
                                     "nombre": nombre, "entidad": fila[19],
                                     "fecha_instalacion": fila[6].date().isoformat() if fila[6] else None,
                                     "fecha_suspension": fila[17].date().isoformat() if fila[17] else None}
    # El PDF de coordenadas es una compilación en imagen (sin capa de texto):
    # solo se verifica su integridad; el cotejo de su tabla es visual (ver notas).
    verificar(raiz, man, rel_cpdf)
    if any(p.extract_text().strip() for p in pypdf.PdfReader(str(raiz / rel_cpdf)).pages):
        raise IngestaError(f"{rel_cpdf} tiene texto extraíble: incorporar su cotejo automático.")

    estaciones = []
    rels_pdf = sorted(k for k in man if k.startswith("pdf/") and k.endswith(".pdf"))
    if len(rels_pdf) != 14:
        raise IngestaError(f"Se esperaban 14 PDF en el manifiesto, hay {len(rels_pdf)}")
    for rel_pdf in rels_pdf:
        cod_archivo = Path(rel_pdf).name.split("_")[0]
        rel_xlsx = f"xlsx/{Path(rel_pdf).stem}.xlsx"
        ruta_pdf = verificar(raiz, man, rel_pdf)
        ruta_xlsx = verificar(raiz, man, rel_xlsx)

        wb = openpyxl.load_workbook(ruta_xlsx, read_only=True, data_only=True)
        x = parsear_texto(texto_xlsx(wb))
        p = parsear_texto(texto_pdf(ruta_pdf))

        # 1) xlsx (primaria) vs PDF: deben coincidir campo a campo, como texto.
        #    Única excepción: un k-n-c que difiere se resuelve con la tabla de
        #    intensidades publicada (idéntica en ambos): se adopta el valor que la
        #    reproduce y la discrepancia queda registrada. Si ninguno o ambos la
        #    reproducen → error.
        difs = []
        for campo in ("nombre_curva", "codigo", "periodo", "fecha", "distribucion", "entidad",
                      "ecuacion_texto", "d_en_horas", "i_en_mm_hr", "intensidades"):
            if x[campo] != p[campo]:
                difs.append(f"{campo}: xlsx={x[campo]!r} pdf={p[campo]!r}")
        if sorted(x["knc"], key=float) != TR_ESPERADOS or sorted(p["knc"], key=float) != TR_ESPERADOS \
                or sorted(x["intensidades"]) != DURACIONES_MIN:
            difs.append(f"Tr xlsx {list(x['knc'])} / pdf {list(p['knc'])} o duraciones {list(x['intensidades'])} inesperados")
        if difs:
            raise IngestaError(f"{cod_archivo}: xlsx y PDF discrepan:\n  " + "\n  ".join(difs))
        if x["codigo"] != cod_archivo:
            raise IngestaError(f"{cod_archivo}: el documento declara el código {x['codigo']}")
        if not (x["ecuacion_texto"] and x["d_en_horas"] and x["i_en_mm_hr"]):
            raise IngestaError(f"{cod_archivo}: no se reconoce la forma oficial i = k/(c+d)^n con d en horas")

        def max_dif_tr(knc_tr: dict, tr: str) -> float:
            pr = {q: float(v) for q, v in knc_tr.items()}
            j = TR_ESPERADOS.index(tr)
            return max(abs(pr["k"] / (pr["c"] + d_min / 60.0) ** pr["n"] - float(vals[j]))
                       for d_min, vals in x["intensidades"].items())

        # 2) Parámetros adoptados y verificación contra la tabla publicada.
        knc_adoptado, discrepancias_xlsx_pdf = {}, []
        for tr in TR_ESPERADOS:
            if x["knc"][tr] == p["knc"][tr]:
                knc_adoptado[tr] = x["knc"][tr]
                continue
            dx, dp = max_dif_tr(x["knc"][tr], tr), max_dif_tr(p["knc"][tr], tr)
            if dp <= TOL_INTENSIDAD < dx:
                knc_adoptado[tr] = p["knc"][tr]
                campos = [q for q in ("k", "n", "c") if x["knc"][tr][q] != p["knc"][tr][q]]
                discrepancias_xlsx_pdf.append({
                    "tr": tr, "parametros": campos,
                    "xlsx": {q: x["knc"][tr][q] for q in campos},
                    "pdf": {q: p["knc"][tr][q] for q in campos},
                    "adoptado": "pdf",
                    "motivo": f"el valor del PDF reproduce la tabla de intensidades publicada "
                              f"(máx. {dp:.3f} mm/h); el del xlsx no ({dx:.1f} mm/h)",
                })
            else:
                raise IngestaError(f"{cod_archivo} Tr={tr}: xlsx {x['knc'][tr]} ≠ pdf {p['knc'][tr]} "
                                   f"y la tabla publicada no permite decidir (xlsx {dx:.3f}, pdf {dp:.3f} mm/h)")
        params = {tr: {q: float(v) for q, v in knc_adoptado[tr].items()} for tr in TR_ESPERADOS}
        max_dif = max(max_dif_tr(knc_adoptado[tr], tr) for tr in TR_ESPERADOS)
        if max_dif > TOL_INTENSIDAD:
            raise IngestaError(f"{cod_archivo}: la ecuación no reproduce la tabla (máx. {max_dif:.3f} mm/h)")

        # 3) Coordenadas: hoja 'Coordenadas' del xlsx IDF == 15_Estaciones.
        cx = coords_hoja(wb["Coordenadas"], (0, 1, 2, 3, 4))
        if cx != c15:
            raise IngestaError(f"{cod_archivo}: la hoja Coordenadas del xlsx difiere de 15_Estaciones")
        if cod_archivo not in c15:
            raise IngestaError(f"{cod_archivo}: sin coordenadas en 15_Estaciones")
        c = c15[cod_archivo]
        lon84, lat84 = a_4326.transform(c["lon"], c["lat"])
        e, n = a_32618.transform(c["lon"], c["lat"])

        discrepancias = []
        if cod_archivo in c21:
            d = dist_m(c, c21[cod_archivo])
            if d > UMBRAL_DISCREPANCIA_M:
                discrepancias.append({"fuente": f"{rel_amva}#21_Estaciones", "distancia_m": round(d, 1)})
            dist21 = round(d, 1)
        else:
            dist21 = None
        cod_cat = cod_archivo + "0"
        if cod_cat not in cat:  # catálogo con código distinto: emparejar por nombre
            por_nombre = [k for k, v in cat.items() if v["nombre"].startswith(c["nombre"][:8])]
            cod_cat = por_nombre[0] if len(por_nombre) == 1 else None
        ref_cat = None
        if cod_cat:
            k = cat[cod_cat]
            d = dist_m(c, k)
            ref_cat = {"codigo_catalogo": cod_cat, "nombre_catalogo": k["nombre"],
                       "lat": k["lat"], "lon": k["lon"], "elevacion_msnm": k["elev"],
                       "fecha_instalacion": k["fecha_instalacion"],
                       "fecha_suspension": k["fecha_suspension"],
                       "distancia_m": round(d, 1)}
            if d > UMBRAL_DISCREPANCIA_M:
                discrepancias.append({"fuente": rel_cat, "codigo_catalogo": cod_cat, "distancia_m": round(d, 1),
                                      "dif_elevacion_m": (k["elev"] - c["elev"]) if k["elev"] is not None else None})
            if cod_cat != cod_archivo + "0":
                discrepancias.append({"fuente": rel_cat, "tipo": "codigo",
                                      "detalle": f"el catálogo identifica la estación como {cod_cat}, no {cod_archivo}0"})

        # 4) Admisibilidad (Ingeniería BIAR): entidad, código, período de registro,
        #    método de ajuste y documento fuente con SHA-256, tomados del PDF.
        #    Los años efectivos NO son requisito: se registran si la fuente los declara.
        registro = {
            "entidad": x["entidad"],
            "codigo": x["codigo"],
            "periodo_registro": ({"inicio": x["periodo"][0], "fin": x["periodo"][1]} if x["periodo"] else None),
            "anios_efectivos": x["anios_efectivos"],
            "anios_efectivos_nota": "no declarado por la fuente" if x["anios_efectivos"] is None else None,
            "metodo_ajuste": (f"Distribución de probabilidad {x['distribucion']}" if x["distribucion"] else None),
            "documento_fuente": {"archivo": f"{SUBDIR_FUENTE}/{rel_pdf}", "sha256": man[rel_pdf]["sha256"]},
        }
        etiquetas = {"entidad": "entidad responsable de la curva", "codigo": "código de estación",
                     "periodo_registro": "período de registro", "metodo_ajuste": "método de ajuste",
                     "documento_fuente": "documento fuente con SHA-256"}
        faltan = [et for k, et in etiquetas.items() if not registro[k]]
        motivos = [f"No consta en el documento fuente: {f}." for f in faltan]

        estaciones.append({
            "codigo": cod_archivo,
            "nombre_curva": x["nombre_curva"].upper(),
            "nombre_coordenadas": c["nombre"],
            "fecha_curva": x["fecha"],
            # Entidad emisora del documento oficial (encabezado del PDF).
            "entidad_responsable_curva": "EPM" if x["entidad"] else None,
            "operador_segun_catalogo": {
                "valor": cat[cod_cat]["entidad"] if cod_cat else None,
                "fuente": rel_cat,
                "nota": "catálogo de baja confiabilidad (ver cotejo de coordenadas)",
            },
            "registro": registro,
            "admisible": not faltan,
            "motivos_no_admisible": motivos if faltan else [],
            "coordenadas": {
                "origen": {"lat": c["lat"], "lon": c["lon"], "crs": CRS_ORIGEN,
                           "fuente": f"{rel_amva}#15_Estaciones"},
                "epsg_4326": {"lat": round(lat84, 8), "lon": round(lon84, 8)},
                "epsg_32618": {"x": round(e, 2), "y": round(n, 2)},
                "elevacion_msnm": c["elev"],
                "cotejo": {
                    "hoja_coordenadas_xlsx_idf": "idéntica a 15_Estaciones",
                    "distancia_21_Estaciones_m": dist21,
                    "catalogo": ref_cat,
                    "pdf_coordenadas": "tabla en imagen; cotejo visual manual (R4-C2b-1): coincide con 15_Estaciones",
                },
                "discrepancias_mayores_50m": discrepancias,
            },
            "params": {tr: {"k": params[tr]["k"], "n": params[tr]["n"], "c": params[tr]["c"]}
                       for tr in TR_ESPERADOS},
            "params_texto_fuente": {tr: knc_adoptado[tr] for tr in TR_ESPERADOS},
            "discrepancias_xlsx_pdf": discrepancias_xlsx_pdf,
            "intensidades_publicadas_mm_h": {str(d): {tr: float(v) for tr, v in zip(TR_ESPERADOS, vals)}
                                             for d, vals in sorted(x["intensidades"].items())},
            "verificacion": {
                "xlsx_vs_pdf": ("idénticos (encabezado, período, fecha, método, unidades, k-n-c, intensidades)"
                                if not discrepancias_xlsx_pdf else
                                "idénticos salvo los k-n-c de discrepancias_xlsx_pdf (resueltos con la tabla publicada)"),
                "max_dif_ecuacion_vs_tabla_mm_h": round(max_dif, 4),
            },
            "fuente": {
                "xlsx": {"archivo": f"{SUBDIR_FUENTE}/{rel_xlsx}", "sha256": man[rel_xlsx]["sha256"],
                         "rol": "primaria (parámetros)"},
                "pdf": {"archivo": f"{SUBDIR_FUENTE}/{rel_pdf}", "sha256": man[rel_pdf]["sha256"],
                        "rol": "documento fuente oficial (cotejo y admisibilidad)"},
            },
        })

    # Estaciones con coordenadas pero sin curva IDF
    sin_curva = sorted(set(c15) - {e["codigo"] for e in estaciones})
    lons = [e["coordenadas"]["epsg_4326"]["lon"] for e in estaciones]
    lats = [e["coordenadas"]["epsg_4326"]["lat"] for e in estaciones]

    cuerpo = {
        "identificador": "HF_IDF_RED_EPM_2024",
        "version": "1.0",
        "generado_por": f"07_TOOLBOX/datos_gobernados/build_idf_red_epm_2024.py v{VERSION_SCRIPT}",
        "entidad": "EMPRESAS PÚBLICAS DE MEDELLÍN",
        "fecha_curvas": sorted({e["fecha_curva"] for e in estaciones}),
        "ecuacion": {
            "forma": "i = k / (c + d)^n",
            "forma_en_fuente": "Parámetros del ajuste de la curva: i = k/(c + d)^n",
            "variables": {"i": "intensidad de precipitación (mm/h)", "d": "duración (horas)",
                          "k, n, c": "parámetros de ajuste por Tr (c en horas)",
                          "Tr": "período de retorno (años)"},
            "unidades": {"i": "mm/h", "d": "h", "Tr": "años"},
            "rango_duraciones_publicado_min": [DURACIONES_MIN[0], DURACIONES_MIN[-1]],
            "duraciones_tabuladas_min": DURACIONES_MIN,
            "tr_anios": [float(t) for t in TR_ESPERADOS],
            "metodo": "Distribución de probabilidad Gumbel (según el documento fuente); "
                      "el método de regresión de k-n-c no se declara",
            "nota": "Misma forma que usa el motor (I = k/(c+d)^n, d en horas): no se reajusta nada.",
        },
        "crs": {
            "origen": CRS_ORIGEN,
            "origen_nota": "Ninguna fuente declara el datum. Grados decimales; se adopta MAGNA-SIRGAS "
                           "(EPSG:4686), marco oficial de Colombia; diferencia con WGS84 < 1 m.",
            "salidas": ["EPSG:4326", "EPSG:32618"],
            "pyproj": __import__("pyproj").__version__,
            "proj": __import__("pyproj").proj_version_str,
        },
        "admisibilidad": {
            "criterio": "Ingeniería BIAR, 2026-12-06 (R4_CRITERIOS_HIDROLOGICOS.md §C2): entidad responsable "
                        "de la curva (emisora del documento oficial), estación con código, período de "
                        "registro, método de ajuste y documento fuente identificado por SHA-256, tomados del "
                        "documento fuente. Los años efectivos no son requisito (aclaración 2026-12-06); se "
                        "registran si la fuente los declara.",
            "admisibles": sorted(e["codigo"] for e in estaciones if e["admisible"]),
            "no_admisibles": sorted(e["codigo"] for e in estaciones if not e["admisible"]),
        },
        # Decisión de hidrología (2026-12-06) para C2b-2; aquí solo se registra.
        "dominio_thiessen": {
            "método": "casco convexo 14 estaciones EPSG:32618 + 5000 m",
            "umbral_error_fraccion_fuera": 0.10,
        },
        "nota_hf_idf_001": "HF_IDF_001.json: etiqueta 'EPM 2025 · 20 estaciones' sin respaldo; valores de "
                           "SAN CRISTOBAL = oficial redondeado a 4 decimales",
        "envolvente_estaciones_epsg_4326": {"lon_min": min(lons), "lon_max": max(lons),
                                            "lat_min": min(lats), "lat_max": max(lats)},
        "estaciones_con_coordenadas_sin_curva": [
            {"codigo": k, "nombre": c15[k]["nombre"], "fuente": f"{rel_amva}#15_Estaciones"} for k in sin_curva],
        "fuentes_auxiliares": {
            rel: {"archivo": f"{SUBDIR_FUENTE}/{rel}", "sha256": man[rel]["sha256"]}
            for rel in (rel_amva, rel_cat, rel_cpdf)},
        "manifiesto": {"archivo": f"{SUBDIR_FUENTE}/MANIFIESTO_SHA256.csv",
                       "sha256": sha256(raiz / "MANIFIESTO_SHA256.csv")},
        "estaciones": sorted(estaciones, key=lambda e: e["codigo"]),
    }
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    cuerpo["sha256_contenido"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return cuerpo


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--salida", type=Path,
                    default=Path(__file__).resolve().parent / "HF_IDF_RED_EPM_2024.json")
    a = ap.parse_args(argv)
    data_root = os.environ.get("HIDROFLOW_DATA_ROOT")
    if not data_root:
        print("ERROR: defina HIDROFLOW_DATA_ROOT (carpeta 01_DEM_HIDRO).", file=sys.stderr)
        return 2
    raiz = Path(data_root) / SUBDIR_FUENTE
    try:
        doc = construir(raiz)
    except IngestaError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    texto = json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    a.salida.write_bytes(texto.encode("utf-8"))
    print(f"{a.salida} · {len(doc['estaciones'])} estaciones · "
          f"admisibles {len(doc['admisibilidad']['admisibles'])} · sha256_contenido {doc['sha256_contenido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
