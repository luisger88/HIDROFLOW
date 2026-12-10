"""Construye HF_CONTRASTE_IGUANA.json (R4-C3-8, decisiones 45, 46 y 47) desde el PIOM La Iguaná y el IT AMVA.

Fuentes (copias de solo lectura bajo $HIDROFLOW_DATA_ROOT, verificadas contra su MANIFIESTO_SHA256.csv):
  - PIOM_IGUANA/informe/aplicacion/parte2.pdf: Universidad Nacional de Colombia, Sede Medellín, Convenio 053 de
    2001, "Aplicación de la metodología de formulación de planes integrales de ordenamiento y manejo de
    microcuencas en la parte baja de la cuenca de la quebrada La Iguaná". Páginas impresas 2-74 a 2-83 (PDF
    60-69; impresa = PDF + 14): tormenta (Chicago, IDF San Cristóbal 2701046 EEPPM 1990, 2 h, Δt 10 min,
    reducción por área con la curva de Chow 1994 p. 464), HEC-HMS 2.1.3, tablas 2.15 a 2.20.
  - PIOM_IGUANA/informe/metodologia/parte3.pdf: "Diseño de la metodología…" §3.6.2, páginas impresas 3-74 a
    3-77 (PDF 47-50): métodos de nivel I, II y III, envolvente y factores de seguridad 2 y 1,5.
  - AMVA_IT_10602_IGUANA/IT La Iguana.pdf: informe técnico del AMVA (página 4 de 17, "Tabla 1. Evaluación del
    estudio hidrológico"). Solo se transcriben cifras técnicas; ningún dato personal del documento.

Qué se extrae y cómo (todo se comprueba contra el texto del PDF; si algo no aparece, error):
  - Tabla 2.15 (PDF 62-63): geomorfología de 28 filas (27 subcuencas y La Iguaná total), por orden de lectura.
  - Tabla 2.16 (PDF 64-65): CN, Ia, índice φ, Ia de φ y Tc por subcuenca, por posición horizontal de cada número
    (columna más cercana). La Puerta, Los Chorros y La Merced no tienen CN: la celda está vacía en el texto Y en la
    imagen renderizada de la página 2-79 (se comprueba que no hay píxeles oscuros en la celda). Se guardan como
    null con ese motivo (decisión de R4-C3-8: null y banda 60-80 en la reproducción).
  - Tabla 2.17 (PDF 66): Q máx. de La Iguaná y La Gómez, corridas 1-4, Tr 2,33-500.
  - Tabla 2.18 (PDF 67): 8 metodologías de Montoya y Patiño (EAFIT, 2001).
  - Tabla 2.19 (PDF 68): Fluvial (2000); solo la columna de La Iguaná entra en la nube.
  - Tabla 2.20 (PDF 69): Qmax = a·A^b (a en milésimas, b en diezmilésimas); se evalúa en A = 50,99 km².
  - §3.6.2 (parte3, PDF 47-50): frases de la regla de niveles y factores, citadas literalmente.
  - IT AMVA (página 4): A, Tc, CN/C, estación, métodos y Q por Tr; "100x100" = mayorado. El factor 1,40 NO
    está escrito en el documento: es el cociente 619,99 / 442,85 y se guarda como derivado.
  - Figura 2.57 (PDF 62): solo como grafo (sin cifras): existen elementos "Intermedia" dentro de las
    microcuencas e intercuencas "Iguana_*" en el cauce principal, sin parámetros en las tablas.

Caudales en centésimas de m³/s enteras y áreas en centésimas de km² (la forma canónica solo admite enteros).

Uso (PowerShell, desde la raíz del repo):
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python 07_TOOLBOX/datos_gobernados/build_contraste_iguana.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path

IDENTIFICADOR = "HF_CONTRASTE_IGUANA"
DIR_PIOM = "PIOM_IGUANA"
DIR_AMVA = "AMVA_IT_10602_IGUANA"
PDF_APLICACION = "informe/aplicacion/parte2.pdf"
PDF_METODOLOGIA = "informe/metodologia/parte3.pdf"
PDF_AMVA = "IT La Iguana.pdf"
DESFASE_PAGINA = 14   # parte2: página impresa 2-N = página PDF N - 14
AREA_PIOM_CENTESIMAS = 5099

# Orden de lectura de las filas de las tablas 2.15 y 2.16 (nombre, microcuenca). El constructor comprueba que
# cada nombre está en el texto de su tabla y en ese orden.
FILAS_215 = (
    ("La Gómez", "La Gómez"), ("Q. Robledales", "La Gómez"), ("Q. Montecarlo", "La Gómez"),
    ("La Gómez parte Alta", "La Gómez"), ("La García", "La García"), ("Acequia Arriba", "La García"),
    ("La García parte Alta", "La García"), ("Caño Pajarito", "La García"), ("La Corcovada", "La García"),
    ("La Puerta", "La Puerta"), ("La Guagüita", "La Puerta"), ("Los Chorros", "La Puerta"),
    ("Las Hamacas", "La Puerta"), ("El Borbollón", "La Puerta"), ("La Merced", "La Merced"),
    ("La Cascada", "La Merced"), ("Acequia", "La Merced"), ("La Chaguala", "La Merced"), ("Nazareth", "La Merced"),
    ("Afluente", "Afluente"), ("Chaguala", "Chaguala"), ("El Hato", "El Hato"), ("El Pedregal", "El Hato"),
    ("San Francisco", "Iguaná"), ("Iguaná parte Alta", "Iguaná"), ("Agua Fria", "Iguaná"), ("La Honda", "Iguaná"),
    ("La Iguaná", "Iguaná"),
)
# La tabla 2.16 no tiene la fila total y escribe "Pedregal" y "Agua Fría".
NOMBRE_216 = {"El Pedregal": "Pedregal", "Agua Fria": "Agua Fría"}
CN_VACIOS = ("La Puerta", "Los Chorros", "La Merced")
TRS_217 = ("2.33", "5", "10", "25", "50", "100", "500")
TRS_6 = ("2.33", "5", "10", "25", "50", "100")
NUM = re.compile(r"^\d+(?:\.\d+)?$")


class IngestaError(RuntimeError):
    pass


# ---------------------------------------------------------------------------------------------
# Comunes

def sha256(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def sha256_contenido(doc: dict) -> str:
    cuerpo = {k: v for k, v in doc.items() if k != "sha256_contenido"}
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def leer_manifiesto(raiz: Path) -> dict:
    ruta = raiz / "MANIFIESTO_SHA256.csv"
    if not ruta.exists():
        raise IngestaError(f"falta {ruta}")
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return {r["ruta"].replace("\\", "/"): {"sha256": r["sha256"].lower(), "bytes": int(r["bytes"])}
                for r in csv.DictReader(f)}


def verificar(raiz: Path, archivo: str) -> dict:
    man = leer_manifiesto(raiz)
    if archivo not in man:
        raise IngestaError(f"{archivo} no está en el manifiesto de {raiz.name}")
    sha = sha256(raiz / archivo)
    if sha != man[archivo]["sha256"]:
        raise IngestaError(f"SHA-256 de {archivo} ({sha}) distinto del manifiesto ({man[archivo]['sha256']})")
    return {"archivo": f"{raiz.name}/{archivo}", "sha256": sha, "bytes": man[archivo]["bytes"],
            "manifiesto": {"archivo": f"{raiz.name}/MANIFIESTO_SHA256.csv", "sha256": sha256(raiz / "MANIFIESTO_SHA256.csv")}}


def centesimas(token: str) -> int:
    """'216.3' → 21630, '124,39' → 12439, '7' → 700 (sin pasar por float)."""
    t = token.strip().replace(",", ".")
    if not re.fullmatch(r"\d+(\.\d{1,2})?", t):
        raise IngestaError(f"número con formato inesperado: {token!r}")
    ent, _, dec = t.partition(".")
    return int(ent) * 100 + int((dec + "00")[:2])


def entero_escalado(token: str, decimales: int) -> int:
    t = token.strip()
    if not re.fullmatch(r"\d+(\.\d+)?", t) or len(t.partition(".")[2]) > decimales:
        raise IngestaError(f"coeficiente con formato inesperado: {token!r}")
    ent, _, dec = t.partition(".")
    return int(ent) * 10 ** decimales + int((dec + "0" * decimales)[:decimales])


def plano(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def pagina_pdf(impresa: int) -> int:
    return impresa - DESFASE_PAGINA


def comprobar_frases(doc, pdf_pag: int, frases, etiqueta: str) -> None:
    t = plano(doc[pdf_pag - 1].get_text())
    for f in frases:
        if f not in t:
            raise IngestaError(f"falta '{f}' en {etiqueta}, página PDF {pdf_pag}")


def _numeros_en_orden(doc, paginas, inicio: str, fin: str | None, desde_fin_de: str | None = None) -> list[str]:
    """Líneas que son solo un número, en orden de lectura, entre el marcador `inicio` (primera página) y `fin`
    (última página). `desde_fin_de`: en la primera página, empezar después de esa línea de encabezado."""
    lineas = []
    for i, p in enumerate(paginas):
        ls = [x.strip() for x in doc[p - 1].get_text().splitlines()]
        if i == 0:
            k = next((j for j, x in enumerate(ls) if x.startswith(inicio)), None)
            if k is None:
                raise IngestaError(f"no se encontró '{inicio}' en la página PDF {p}")
            ls = ls[k + 1:]
        if i == len(paginas) - 1 and fin is not None:
            k = next((j for j, x in enumerate(ls) if x.startswith(fin)), None)
            if k is None:
                raise IngestaError(f"no se encontró '{fin}' en la página PDF {p}")
            ls = ls[:k]
        lineas += ls
    return [x for x in lineas if NUM.match(x)]


# ---------------------------------------------------------------------------------------------
# PIOM: tablas 2.15 a 2.20

def tabla_215(doc) -> list[dict]:
    p1, p2 = pagina_pdf(76), pagina_pdf(77)
    texto = plano(doc[p1 - 1].get_text() + " " + doc[p2 - 1].get_text())
    i = texto.find("Tabla 2.15 Parámetros geomorfológicos")
    pos = i
    for nombre, _ in FILAS_215:
        partes = nombre.split()
        # "La García parte Alta" cruza la página: se busca cada palabra en orden.
        for w in partes:
            j = texto.find(w, pos)
            if j < 0:
                raise IngestaError(f"tabla 2.15: no se encontró la fila {nombre!r} en orden")
            pos = j + len(w)
    nums = _numeros_en_orden(doc, (p1, p2), "Tabla 2.15", "Es importante anotar")
    if len(nums) != 7 * len(FILAS_215):
        raise IngestaError(f"tabla 2.15: {len(nums)} números, se esperaban {7 * len(FILAS_215)}")
    out = []
    for k, (nombre, micro) in enumerate(FILAS_215):
        a, l, cmax, cmin, dc, per, pend = nums[7 * k: 7 * k + 7]
        out.append({"nombre": nombre, "microcuenca": micro, "area_centesimas_km2": centesimas(a),
                    "longitud_canal_centesimas_km": centesimas(l), "cota_max_m": int(cmax), "cota_min_m": int(cmin),
                    "distancia_centroide_centesimas_km": centesimas(dc), "perimetro_centesimas_km": centesimas(per),
                    "pendiente_promedio_centesimas_pct": centesimas(pend)})
    if out[-1]["area_centesimas_km2"] != AREA_PIOM_CENTESIMAS:
        raise IngestaError("tabla 2.15: la fila La Iguaná no tiene 50.99 km²")
    return out


def _celda_vacia_en_imagen(pagina, rect) -> bool:
    import pymupdf  # noqa: PLC0415
    pix = pagina.get_pixmap(dpi=200, clip=rect, colorspace=pymupdf.csGRAY)
    return min(pix.samples) >= 200


def tabla_216(doc) -> list[dict]:
    """Por posición: cada número de una fila (misma línea base) se asigna a la columna de x más cercana."""
    import pymupdf  # noqa: PLC0415
    nombres = [NOMBRE_216.get(n, n) for n, _ in FILAS_215[:-1]]
    filas = []
    for impresa in (78, 79):
        pg = doc[pagina_pdf(impresa) - 1]
        words = pg.get_text("words")
        # Los números de la tabla empiezan debajo de su encabezado, que termina en "[h]" (columna de Tc).
        y0 = min(w[1] for w in words if w[4] == "2.16") if impresa == 78 else 0
        nums = [w for w in words if NUM.match(w[4]) and y0 + 1 < w[1] < 700]
        y_h = max(w[3] for w in words if w[4] == "[h]" and w[1] > y0)
        nums = [w for w in nums if w[1] > y_h]
        lineas = {}
        for w in nums:
            clave = round(w[1])
            k = next((c for c in lineas if abs(c - clave) <= 2), clave)
            lineas.setdefault(k, []).append(w)
        for y in sorted(lineas):
            filas.append((impresa, y, sorted(lineas[y], key=lambda w: w[0])))
    if len(filas) != len(nombres):
        raise IngestaError(f"tabla 2.16: {len(filas)} filas, se esperaban {len(nombres)}")
    completas = [f for f in filas if len(f[2]) == 5]
    centros = [sum((f[2][j][0] + f[2][j][2]) / 2 for f in completas) / len(completas) for j in range(5)]
    campos = ("cn", "ia_mm", "phi_mm_h", "ia_phi_mm", "tc_centesimas_h")
    out = []
    texto = plano(doc[pagina_pdf(78) - 1].get_text() + " " + doc[pagina_pdf(79) - 1].get_text())
    pos = texto.find("Tabla 2.16")
    for nombre, (impresa, y, ws) in zip(nombres, filas):
        for w in nombre.split():
            j = texto.find(w, pos)
            if j < 0:
                raise IngestaError(f"tabla 2.16: no se encontró la fila {nombre!r} en orden")
            pos = j + len(w)
        fila = dict.fromkeys(campos)
        for w in ws:
            xc = (w[0] + w[2]) / 2
            j = min(range(5), key=lambda c: abs(centros[c] - xc))
            if fila[campos[j]] is not None:
                raise IngestaError(f"tabla 2.16, {nombre}: dos números en la columna {campos[j]}")
            fila[campos[j]] = centesimas(w[4]) if campos[j] == "tc_centesimas_h" else int(w[4])
        faltan = [c for c in campos if fila[c] is None]
        reg = {"nombre": nombre, **fila}
        if faltan:
            if faltan != ["cn"] or nombre not in CN_VACIOS:
                raise IngestaError(f"tabla 2.16, {nombre}: faltan {faltan}")
            pg = doc[pagina_pdf(impresa) - 1]
            x_cn = centros[0]
            # Interior de la celda: desde 1 pt bajo el borde superior de la fila (que pasa ~1 pt por encima de la
            # línea de los números) hasta la altura de un dígito.
            rect = pymupdf.Rect(x_cn - 20, y + 1, x_cn + 20, y + 12)
            if not _celda_vacia_en_imagen(pg, rect):
                raise IngestaError(f"tabla 2.16, {nombre}: la celda de CN no está vacía en la imagen")
            reg["cn_motivo_null"] = (f"vacío en la fuente: la celda de CN está en blanco en el texto y en la imagen "
                                     f"renderizada de la página 2-{impresa}")
            reg["cn_pagina_imagen"] = f"2-{impresa}"
        out.append(reg)
    vacios = tuple(r["nombre"] for r in out if r["cn"] is None)
    if vacios != CN_VACIOS:
        raise IngestaError(f"tabla 2.16: CN vacíos {vacios}, se esperaban {CN_VACIOS}")
    return out


def tabla_217(doc) -> dict:
    p = pagina_pdf(80)
    comprobar_frases(doc, p, ("Tabla 2.17 Caudales máximos en m3/s", "corrida 3: Número de curva e hidrograma "
                              "adimensional de la SCS", "tiempo de rezago se aproxima al 60% del tiempo de "
                              "concentración"), "parte2 (2-80)")
    nums = _numeros_en_orden(doc, (p,), "Corrida 4 Corrida 1", "En la Tabla 2.18")
    if len(nums) != 9 * len(TRS_217):
        raise IngestaError(f"tabla 2.17: {len(nums)} números")
    iguana = {f"corrida_{c}": [] for c in range(1, 5)}
    gomez = {f"corrida_{c}": [] for c in range(1, 5)}
    for k, tr in enumerate(TRS_217):
        fila = nums[9 * k: 9 * k + 9]
        if fila[0] != tr:
            raise IngestaError(f"tabla 2.17: Tr {fila[0]} en lugar de {tr}")
        for c in range(4):
            iguana[f"corrida_{c + 1}"].append(centesimas(fila[1 + c]))
            gomez[f"corrida_{c + 1}"].append(centesimas(fila[5 + c]))
    return {"iguana": iguana, "gomez": gomez}


def tabla_218(doc) -> list[list[int]]:
    p = pagina_pdf(81)
    t = doc[p - 1].get_text()
    i = t.find("Tabla 2.18")
    t = t[i:]
    # [0] antes del título, [1] el título ("Tabla 2.18 Caudales máximos…"), luego una fila por "Caudales".
    segs = t.split("Caudales")[2:]
    if len(segs) != 8:
        raise IngestaError(f"tabla 2.18: {len(segs)} filas, se esperaban 8")
    out = []
    for s in segs:
        k = s.rfind("3/s)")
        if k < 0:
            raise IngestaError("tabla 2.18: fila sin la marca de unidades (m3/s)")
        out.append([centesimas(x) for x in re.findall(r"\d+(?:\.\d+)?", s[k + 4:])])
    if [len(x) for x in out] != [6, 6, 6, 1, 6, 6, 6, 6]:
        raise IngestaError(f"tabla 2.18: números por fila {[len(x) for x in out]}")
    return out


def tabla_219(doc) -> list[int]:
    p = pagina_pdf(82)
    nums = _numeros_en_orden(doc, (p,), "Tabla 2.19", "La presentación de las tablas")
    if len(nums) != 30:
        raise IngestaError(f"tabla 2.19: {len(nums)} números, se esperaban 30")
    filas = [nums[5 * k: 5 * k + 5] for k in range(6)]
    if [f[0] for f in filas] != list(TRS_6):
        raise IngestaError("tabla 2.19: Tr inesperados")
    return {"corcovada": [centesimas(f[1]) for f in filas], "el_hato": [centesimas(f[2]) for f in filas],
            "la_gomez": [centesimas(f[3]) for f in filas], "la_iguana": [centesimas(f[4]) for f in filas]}


def tabla_220(doc) -> list[dict]:
    p = pagina_pdf(83)
    t = doc[p - 1].get_text()
    filas = re.findall(r"(\d+(?:\.\d+)?)\s*\n\s*Qmax=\s*([\d.]+)\s+A \^ ([\d.]+)\s*\n\s*R=([\d.]+)", t)
    if [f[0] for f in filas] != ["2.33", "10", "25", "100"]:
        raise IngestaError(f"tabla 2.20: filas {filas}")
    out = []
    for tr, a, b, r in filas:
        am, bm = entero_escalado(a, 3), entero_escalado(b, 4)
        q = (am / 1000) * (AREA_PIOM_CENTESIMAS / 100) ** (bm / 10000)
        out.append({"tr": tr, "a_milesimas": am, "b_diezmilesimas": bm, "r": r,
                    "q_en_area_piom_centesimas_m3s": int(round(q * 100))})
    return out


def frases_metodologia(doc) -> dict:
    reglas = {
        47: ("3.6.2 Métodos", "métodos de nivel I, II y III",
             "Cuando se trabaja con métodos de nivel I, deben implementarse varios de los modelos"),
        48: ("para cada período de retorno tomar el mayor caudal obtenido",
             "cuando esta envolvente no provenga de los resultados de un análisis de sensibilidad con varios métodos, "
             "de distinta naturaleza, se considera prudente la aplicación de un factor de seguridad de 2",
             "Se recomienda hacer un análisis de sensibilidad de todos los parámetros"),
        49: ("el factor de seguridad para los métodos de nivel II, será de 1.5",
             "Técnicas de regionalización", "3.6.2.2 Métodos de nivel II"),
        50: ("análisis de frecuencias realizados con series históricas con longitudes de registro de 10 a 25 años",
             "Si las longitudes de registro de las series son superiores a 25 años, los análisis serán considerados "
             "de nivel III", "3.6.2.3 Métodos de nivel III"),
    }
    for pag, frases in reglas.items():
        comprobar_frases(doc, pag, frases, "metodología parte3")
    return {
        "seccion": "§3.6.2 Métodos (metodología, parte3, páginas impresas 3-74 a 3-77, PDF 47-50)",
        "niveles": [
            {"nivel": "I", "criterio_registros": "sin registros de caudal en la microcuenca (métodos poco calibrados; "
             "incluye hidrógrafas sintéticas, racional y regionalización)", "anios_min": 0, "anios_max_excl": 10,
             "factor_seguridad_centesimas": 200,
             "condicion_factor": "solo si la envolvente NO proviene de un análisis de sensibilidad con varios métodos "
                                 "de distinta naturaleza; si proviene, envolvente sin factor (×1)",
             "cita": "p. 3-75: «cuando esta envolvente no provenga de los resultados de un análisis de sensibilidad "
                     "con varios métodos, de distinta naturaleza, se considera prudente la aplicación de un factor "
                     "de seguridad de 2»"},
            {"nivel": "II", "criterio_registros": "series históricas de caudal de 10 a 25 años (o nivel I calibrado "
             "con microcuencas experimentales)", "anios_min": 10, "anios_max_excl": 26,
             "factor_seguridad_centesimas": 150,
             "cita": "p. 3-76: «el factor de seguridad para los métodos de nivel II, será de 1.5»; p. 3-77: "
                     "«longitudes de registro de 10 a 25 años»"},
            {"nivel": "III", "criterio_registros": "series históricas de caudal de más de 25 años",
             "anios_min": 26, "anios_max_excl": None, "factor_seguridad_centesimas": 100,
             "cita": "p. 3-77: «superiores a 25 años, los análisis serán considerados de nivel III»; la fuente no "
                     "fija factor para el nivel III (×1)"},
        ],
        "envolvente": "p. 3-75: «para cada período de retorno tomar el mayor caudal obtenido»",
        "sensibilidad_exigida": "p. 3-75: «Se recomienda hacer un análisis de sensibilidad de todos los parámetros»",
    }


def amva(doc) -> dict:
    t = doc[3].get_text()
    tp = plano(t)
    for f in ("Tabla 1. Evaluación del estudio hidrológico", "Quebrada La Iguaná", "San Cristobal",
              "Cálculo de las Pérdidas Hidrológicas, CN y/o C. 98 y 0.82", "Racional, hidrógrafas.",
              "Tiempo de Concentración, Tc (min.) 75", "832148 1185524", "47.9 13.6 11.2 23.6 3015 1517 3050"):
        if f not in tp:
            raise IngestaError(f"IT AMVA, página 4: falta '{f}'")
    pares = re.findall(r"\n(2\.33|5|10|25|50|100|100x100)\s*\n(\d+,\d{2})", t)
    q = {tr: centesimas(v) for tr, v in pares}
    if list(q) != list(TRS_6) + ["100x100"]:
        raise IngestaError(f"IT AMVA: pares Tr-Q {pares}")
    t5 = plano(doc[4].get_text())
    if "para el factor de retorno de los 100 años se obtuvo un caudal de: 442.85" not in t5 \
            or "100 años mayorado sería de 619.99" not in t5:
        raise IngestaError("IT AMVA, página 5: no se encontró la confirmación de Q100 y del mayorado")
    return {"q": [q[tr] for tr in TRS_6], "q100_mayorado": q["100x100"]}


# ---------------------------------------------------------------------------------------------
# Nube de caudales

def _serie(sid, documento, tabla, pagina, metodo, naturaleza_metodo, naturaleza, trs, q, *, cn, ia, tormenta,
           area, tc, usa_scs_cn, scs_comparable, nivel="I", nota=None):
    s = {"id": sid, "documento": documento, "tabla": tabla, "pagina": pagina, "metodo": metodo,
         "naturaleza_metodo": naturaleza_metodo, "naturaleza": naturaleza, "nivel_piom": nivel,
         "cn": cn, "ia": ia, "tormenta": tormenta, "area": area, "tc": tc, "usa_scs_cn": usa_scs_cn,
         "scs_comparable": scs_comparable, "tr": list(trs), "q_centesimas_m3s": q}
    if nota:
        s["nota"] = nota
    return s


def nube(t217, t218, t219, t220, am) -> list[dict]:
    piom = "PIOM La Iguaná (UNAL, Convenio 053 de 2001), aplicación parte2"
    torm_piom = ("Chicago (AISI 1999; Chow 1994), IDF San Cristóbal 2701046 (EEPPM 1990), D = 2 h, Δt = 10 min, "
                 "reducida por área con la curva de Chow (1994) p. 464 (p. 2-74)")
    cn_piom = "por subcuenca, Chow (1994) tabla 5.5.2: 60-80 (tabla 2.16; 3 subcuencas sin CN en la fuente)"
    ia_piom = "pérdida inicial explícita por subcuenca, 5-8 mm, calibrada por corridas (tabla 2.16, p. 2-78)"
    tc_piom = "Kirpich por subcuenca, 0,02-0,57 h (tabla 2.16, p. 2-79); tlag = 0,6·Tc en el HU SCS (p. 2-80)"
    area_piom = "50,99 km² (tabla 2.15; HEC-HMS semidistribuido)"
    corr = {
        1: ("Número de curva + hidrógrafa unitaria de Clark (HEC-HMS 2.1.3)", True),
        2: ("Índice φ + hidrógrafa unitaria de Clark (HEC-HMS 2.1.3)", False),
        3: ("Número de curva + hidrograma adimensional SCS (HEC-HMS 2.1.3); adoptada como caudal base (p. 2-82), "
            "con un volumen adicional de flujo por sedimentos no cuantificado", True),
        4: ("Índice φ + hidrograma adimensional SCS (HEC-HMS 2.1.3)", False),
    }
    out = []
    for c, (met, scs) in corr.items():
        out.append(_serie(f"piom_t217_corrida_{c}", piom, "Tabla 2.17", "2-80", met, "hidrograma_sintetico",
                          "estimación central", TRS_217, t217["iguana"][f"corrida_{c}"],
                          cn=cn_piom if scs else "no aplica (índice φ 5-25 mm/h, tabla 2.16)",
                          ia=ia_piom, tormenta=torm_piom, area=area_piom, tc=tc_piom, usa_scs_cn=scs,
                          scs_comparable=scs))
    eafit = "Montoya y Patiño (2001), EAFIT, citado en PIOM parte2"
    nd = "no declarado en la fuente"
    filas218 = (
        ("eafit_racional_distribuido", "Racional distribuido (máximos instantáneos)", "racional", "estimación central", False),
        ("eafit_regionalizacion_smith", "Ecuaciones de regionalización Smith et al. (1997)", "regionalizacion", "regional", False),
        ("eafit_racional_agregado", "Racional agregado con coeficientes de escorrentía probabilísticos", "racional", "estimación central", False),
        ("eafit_q233_rio_medellin", "Ecuación Q2,33 = -0,00006·A² + 0,3166·A + 10,789 del río Medellín", "regionalizacion", "regional", False),
        ("eafit_indice_crecientes_q233", "Índice de crecientes, Q/Q2,33 = -0,4461·F² + 1,0492·F + 0,6593", "regionalizacion", "regional", False),
        ("eafit_indice_crecientes_qa", "Índice de crecientes, Q/A = -0,1648·F² + 0,397·F + 0,1214", "regionalizacion", "regional", False),
        ("eafit_scs_sintetico", "Hidrograma sintético SCS (máximos instantáneos)", "hidrograma_sintetico", "estimación central", True),
        ("eafit_williams_hann", "Hidrograma de Williams y Hann", "hidrograma_sintetico", "estimación central", False),
    )
    for (sid, met, nat_m, nat, scs), q in zip(filas218, t218):
        out.append(_serie(sid, eafit, "Tabla 2.18", "2-81", met, nat_m, nat, TRS_6[:len(q)], q,
                          cn=nd if scs else "no aplica", ia=nd, tormenta=nd, area=nd, tc=nd, usa_scs_cn=scs,
                          scs_comparable=scs))
    out.append(_serie("fluvial_2000_iguana", "Unión Temporal Fluvial y otros (2000), citado en PIOM parte2",
                      "Tabla 2.19", "2-82", "no declarado: la fuente no tiene memorias de cálculo (p. 2-81)",
                      "no_declarada", "estimación central", TRS_6, t219["la_iguana"],
                      cn=nd, ia=nd, tormenta=nd, area=nd, tc=nd, usa_scs_cn=False, scs_comparable=False))
    out.append(_serie("piom_t220_qmax_area", piom, "Tabla 2.20", "2-83",
                      "Qmax = a·A^b ajustado a los caudales del HEC-HMS (p. 2-82); evaluado en A = 50,99 km²",
                      "hidrograma_sintetico", "regional", [r["tr"] for r in t220],
                      [r["q_en_area_piom_centesimas_m3s"] for r in t220],
                      cn="heredado de las corridas HEC-HMS", ia="heredado de las corridas HEC-HMS",
                      tormenta=torm_piom, area="50,99 km² (evaluación)", tc="heredado de las corridas HEC-HMS",
                      usa_scs_cn=False, scs_comparable=False,
                      nota="relación regional derivada de los mismos modelos: no añade una naturaleza nueva"))
    it = "AMVA, informe técnico IT 10602 (CM5.04.23554), La Iguaná"
    torm_it = "IDF San Cristóbal, duración según el Tc (página 4; sin hietograma declarado)"
    out.append(_serie("amva_it_10602", it, "Tabla 1", "4 de 17", "Racional, hidrógrafas (Q por hidrógrafas)",
                      "hidrograma_sintetico", "estimación central", TRS_6, am["q"],
                      cn="CN 98 / C 0,82 (página 4)", ia=nd, tormenta=torm_it, area="47,9 km² (punto 832148 E, "
                      "1185524 N)", tc="75 min", usa_scs_cn=True, scs_comparable=True,
                      nota="CN 98 para toda la cuenca: valor de la fuente, sin ponderación declarada"))
    ratio = am["q100_mayorado"] / am["q"][-1]
    out.append(_serie("amva_it_10602_mayorado", it, "Tabla 1 (100x100) y página 5", "4-5 de 17",
                      "Q100 'mayorado' para la simulación hidráulica", "hidrograma_sintetico", "mayorado",
                      ("100",), [am["q100_mayorado"]], cn="CN 98 / C 0,82", ia=nd, tormenta=torm_it,
                      area="47,9 km²", tc="75 min", usa_scs_cn=True, scs_comparable=False,
                      nota=(f"el factor no está escrito en el documento: 619,99 / 442,85 = {ratio:.6f} ≈ 1,40 "
                            "(derivado)")))
    return out


# ---------------------------------------------------------------------------------------------

def construir(data_root: Path) -> dict:
    try:
        import pymupdf  # noqa: PLC0415
    except ImportError as e:  # pragma: no cover
        raise IngestaError("se requiere pymupdf para leer los PDF") from e
    raiz_p, raiz_a = data_root / DIR_PIOM, data_root / DIR_AMVA
    f_apl, f_met, f_amva = verificar(raiz_p, PDF_APLICACION), verificar(raiz_p, PDF_METODOLOGIA), verificar(raiz_a, PDF_AMVA)
    apl, met, it = (pymupdf.open(raiz_p / PDF_APLICACION), pymupdf.open(raiz_p / PDF_METODOLOGIA),
                    pymupdf.open(raiz_a / PDF_AMVA))
    comprobar_frases(apl, pagina_pdf(74), (
        "se utilizó el método del hietograma de Chicago", "Se utilizó la curva IDF de la estación San Cristóbal "
        "2701046 (EEPPM, 1990) para una duración de 2 horas", "se discretizó en intervalos de 10 minutos",
        "curva área - profundidad (Chow V.T., 1994, p.464)", "HEC-HMS 2.1.3"), "parte2 (2-74)")
    comprobar_frases(apl, pagina_pdf(77), ("carece absolutamente de registros de caudal",), "parte2 (2-77)")
    comprobar_frases(apl, pagina_pdf(82), (
        "se toman los valores de la corrida 3", "inclusión de sedimentos representados en un un volumen adicional "
        "de flujo", "la recomendación de usar la envolvente de valores calculados"), "parte2 (2-82)")
    t215, t216 = tabla_215(apl), tabla_216(apl)
    t217, t218, t219, t220 = tabla_217(apl), tabla_218(apl), tabla_219(apl), tabla_220(apl)
    am = amva(it)
    params = {r["nombre"]: r for r in t216}
    subcuencas = []
    for g in t215[:-1]:
        p = params[NOMBRE_216.get(g["nombre"], g["nombre"])]
        subcuencas.append({**g, **{k: v for k, v in p.items() if k != "nombre"},
                           **({"nombre_tabla_216": p["nombre"]} if p["nombre"] != g["nombre"] else {})})
    cuerpo = {
        "identificador": IDENTIFICADOR,
        "version": "1.0",
        "unidad": "R4-C3-8",
        "fecha": "2026-12-09",
        "decisiones": {
            "45": "El contraste (d) usa la nube completa: el motor reporta el percentil de cada Tr de HidroFlow en la "
                  "nube y avisa si cae fuera del rango SCS-comparable. Contraste no es validación.",
            "46": "Estimación central (SCS con CN gobernado; valida la condición (c)) separada del caudal de diseño "
                  "normativo: envolvente SOLO de los métodos que el motor calcula con entradas gobernadas × factor "
                  "del §3.6.2 según el nivel, que el motor determina por los registros disponibles (nunca "
                  "declarado). La nube de terceros de este archivo es solo contraste (decisión 45) y nunca entra en "
                  "el normativo (decisión 32: el motor calcula, no hereda cifras). Regla literal: nivel I ×1 solo "
                  "con ≥ 2 naturalezas calculadas por el motor Y sensibilidad de parámetros registrada; si no, ×2.",
            "47": "La verificación del motor es 47a: equivalencia de cálculo (motor frente a referencia "
                  "independiente, forzante común). 47b, reproducción numérica de Q100 = 473,56 m³/s, queda CERRADA "
                  "en estado cerrada_fuente_historica_no_disponible: la IDF EEPPM 1990 citada en la p. 2-74 no "
                  "tiene registro verificable disponible. Reproducir numéricamente el PIOM no es objetivo. La "
                  "atribución con forzante sustituto no es reproducción.",
            "responsable": "Ingeniería BIAR",
            "documento": "docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (decisiones 45-47) y §7.9",
        },
        "descripcion": "Contraste de caudales máximos de La Iguaná: nube de estimaciones publicadas (PIOM 2001, "
                       "EAFIT 2001, Fluvial 2000, IT AMVA) con método, CN, Ia, tormenta, área, Tc, nivel PIOM y "
                       "naturaleza; parámetros por subcuenca de la corrida 3 del PIOM; regla del §3.6.2. Ninguna "
                       "de estas cifras es un caudal de diseño de HidroFlow.",
        "fuentes": {"piom_aplicacion": f_apl, "piom_metodologia": f_met, "amva_it": f_amva,
                    "extraccion": "07_TOOLBOX/datos_gobernados/build_contraste_iguana.py (pymupdf: texto, posición "
                                  "de palabras e imagen de la celda)",
                    "nota_datos_personales": "Del IT AMVA solo se transcriben cifras técnicas."},
        "catalogo_naturalezas": {
            "decision": 46,
            "regla": "Las variantes dentro de lluvia-escorrentía (pérdidas CN frente a índice φ; HU SCS frente a "
                     "Clark, Williams y Hann) son la MISMA naturaleza. no_declarada no cuenta como naturaleza.",
            "naturalezas": {
                "hidrograma_sintetico": "lluvia-escorrentía con hidrograma unitario sintético (SCS, Clark, Williams "
                                        "y Hann, HEC-HMS)",
                "racional": "método racional (agregado o distribuido)",
                "regionalizacion": "ecuaciones de regionalización e índice de crecientes",
                "analisis_frecuencias": "análisis de frecuencias de caudales registrados",
                "no_declarada": "método no declarado en la fuente",
            },
            "cita": "§3.6.2 p. 3-75 y 3-76 (técnicas precipitación-escorrentía, regionalización, análisis de "
                    "frecuencias)",
        },
        "regla_piom_362": frases_metodologia(met),
        "registros_caudal_piom": "p. 2-77: «la microcuenca de la quebrada la Iguaná carece absolutamente de "
                                 "registros de caudal»",
        "nube": nube(t217, t218, t219, t220, am),
        "corrida_3": {
            "q_tabla_217_centesimas_m3s": t217["iguana"]["corrida_3"],
            "tr": list(TRS_217),
            "gomez_tabla_217_centesimas_m3s": t217["gomez"],
            "tormenta": {"metodo": "Chicago", "duracion_min": 120, "dt_min": 10,
                         "idf": "San Cristóbal 2701046 (EEPPM, 1990): coeficientes NO incluidos en la fuente",
                         "arf": "curva área-profundidad de Chow (1994) p. 464: valor NO incluido en la fuente",
                         "pagina": "2-74"},
            "perdidas": "SCS-CN con pérdida inicial explícita (tabla 2.16)",
            "hu": "hidrograma adimensional SCS con tlag = 0,6·Tc (p. 2-80)",
            "transito": "Lag: tiempo de tránsito = Tc y longitud = canal principal de cada subcuenca (p. 2-80)",
            "sedimentos": "volumen adicional de flujo sin cifra en la fuente (p. 2-82)",
            "estado_47b": {
                "estado": "cerrada_fuente_historica_no_disponible",
                "motivo": "La IDF San Cristóbal 2701046 (EEPPM, 1990) está citada en el PIOM pero no tiene registro "
                          "verificable disponible; sin ella la reproducción numérica no es ejecutable. No es "
                          "objetivo de HidroFlow; la verificación del motor es 47a.",
                "cita": "PIOM La Iguaná, parte 2, p. 2-74: IDF San Cristóbal 2701046 (EEPPM, 1990)",
            },
            "faltantes_47b": [
                "coeficientes de la IDF San Cristóbal 2701046 (EEPPM, 1990)",
                "factor de reducción por área (Chow 1994, p. 464)",
                "posición del pico de la tormenta de Chicago (r)",
                "volumen adicional por sedimentos de la corrida 3 (p. 2-82)",
                "parámetros de los elementos Intermedia e Iguana_* de la figura 2.57",
                "intervalo de cálculo del HEC-HMS",
                "tiempos de tránsito del cauce principal entre confluencias",
            ],
            "figura_2_57": "Leída solo como grafo (sin cifras): el modelo tiene subcuencas 'Intermedia1-11' dentro "
                           "de las microcuencas e intercuencas 'Iguana_Hato, Iguana_Merced, Iguana_Puerta, "
                           "Iguana_Garcia, Iguana_Gomez, Iguana_Baja' en el cauce principal, unidas por junctions y "
                           "reaches hasta 'salida'. Sus parámetros no están en las tablas 2.15/2.16.",
        },
        "subcuencas": subcuencas,
        "cuenca_total": {k: v for k, v in t215[-1].items()},
        "tabla_219_afluentes_centesimas_m3s": {k: v for k, v in t219.items() if k != "la_iguana"},
        "tabla_220": t220,
    }
    cuerpo["sha256_contenido"] = sha256_contenido(cuerpo)
    return cuerpo


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--salida", type=Path, default=Path(__file__).resolve().parent / f"{IDENTIFICADOR}.json")
    a = ap.parse_args(argv)
    data_root = os.environ.get("HIDROFLOW_DATA_ROOT")
    if not data_root:
        print("ERROR: defina HIDROFLOW_DATA_ROOT (carpeta 01_DEM_HIDRO).", file=sys.stderr)
        return 2
    try:
        doc = construir(Path(data_root))
    except IngestaError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    texto = json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    a.salida.write_bytes(texto.encode("utf-8"))
    print(f"{a.salida} · {len(doc['nube'])} series · {len(doc['subcuencas'])} subcuencas · "
          f"sha256_contenido {doc['sha256_contenido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
