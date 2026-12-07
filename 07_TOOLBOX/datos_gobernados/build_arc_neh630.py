"""Construye HF_ARC_NEH630_T10_1.json (R4-C4-1, decisión 33) desde NEH-630 cap. 10, tabla 10-1.

Fuente única de la conversión ARC II → ARC I / ARC III del motor, del CLI y de la app:
USDA-NRCS, National Engineering Handbook, Part 630 Hydrology, Chapter 10 "Estimation of Direct
Runoff from Storm Rainfall" (210-VI-NEH, July 2004), Table 10-1 "Curve numbers (CN) and constants
for the case Ia = 0.2S", columnas 1 (CN ARC II), 2 (CN ARC I) y 3 (CN ARC III). Página impresa 10-6
(página 12 del PDF).

Pasos:
  1. Localiza el PDF en  $HIDROFLOW_DATA_ROOT/NORMAS_NRCS_NEH630  (solo lectura) y comprueba su
     SHA-256 contra MANIFIESTO_SHA256.csv.
  2. Comprueba título y edición en el texto del PDF (Chapter 10, Estimation of Direct Runoff from
     Storm Rainfall, July 2004) y el encabezado de la tabla 10-1 en la página 12.
  3. Extrae las filas de la tabla (pymupdf), comprueba que la columna 1 es la secuencia completa
     (100…30 de 1 en 1 y 25…0 de 5 en 5) y que el ejemplo 10-2 (CN 74 → I 55, III 88) se cumple.
  4. Escribe el JSON canónico (sort_keys) con sha256_contenido (mismo patrón que los demás datos
     gobernados: SHA-256 del JSON canónico sin el propio campo).

Uso (PowerShell, desde la raíz del repo):
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python 07_TOOLBOX/datos_gobernados/build_arc_neh630.py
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

SUBDIR_FUENTE = "NORMAS_NRCS_NEH630"
ARCHIVO_PDF = "NEH630_cap10_7300.pdf"
PAGINA_PDF = 12            # 1-based
PAGINA_IMPRESA = "10-6"
IDENTIFICADOR = "HF_ARC_NEH630_T10_1"


class IngestaError(RuntimeError):
    pass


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
        return {r["Archivo"]: {"sha256": r["SHA256"].lower(), "bytes": int(r["Bytes"]), "url": r["URL"]}
                for r in csv.DictReader(f)}


def secuencia_cn_ii() -> list[int]:
    """Columna 1 completa de la tabla 10-1, en el orden del documento (columna izquierda y derecha)."""
    return list(range(100, 29, -1)) + [25, 20, 15, 10, 5, 0]


def extraer_filas(texto_pagina: str) -> list[tuple[int, int, int]]:
    """Filas (CN II, CN I, CN III) de la página de la tabla 10-1.

    El texto viene fila a fila con dos registros de 5 columnas por renglón (CN II, I, III, S, Ia de la
    columna izquierda y de la derecha). Las 3 últimas filas de la izquierda (63, 62, 61) no tienen
    pareja a la derecha.
    """
    if "Table 10–1" not in texto_pagina and "Table 10-1" not in texto_pagina:
        raise IngestaError("la página no contiene el encabezado 'Table 10-1'")
    if "Curve numbers (CN) and constants for the case Ia = 0.2S" not in texto_pagina:
        raise IngestaError("encabezado de la tabla 10-1 distinto del esperado")
    cuerpo = re.split(r"\*\s*For\s+CN\s+in\s+column\s+1", texto_pagina.split("(in)")[-1])[0]
    tokens = cuerpo.split()
    num = re.compile(r"^(\d+(\.\d+)?|\.\d+|infinity)$")
    malos = [t for t in tokens if not num.match(t)]
    if malos:
        raise IngestaError(f"tokens no numéricos en la tabla: {malos[:5]}")
    izq, der = [], []
    i = 0
    while i < len(tokens):
        izq.append(tokens[i:i + 5])
        if len(tokens) - i >= 10 and len(izq) <= 37:
            der.append(tokens[i + 5:i + 10])
            i += 10
        else:
            i += 5
    filas = []
    for reg in izq + der:
        if len(reg) != 5:
            raise IngestaError(f"registro incompleto: {reg}")
        filas.append((int(reg[0]), int(reg[1]), int(reg[2])))
    orden = [f[0] for f in filas]
    if orden != secuencia_cn_ii():
        raise IngestaError(f"columna 1 inesperada: {orden}")
    return filas


def construir(raiz: Path) -> dict:
    try:
        import pymupdf  # noqa: PLC0415
    except ImportError as e:  # pragma: no cover
        raise IngestaError("se requiere pymupdf para leer el PDF") from e
    man = leer_manifiesto(raiz)
    pdf = raiz / ARCHIVO_PDF
    if ARCHIVO_PDF not in man:
        raise IngestaError(f"{ARCHIVO_PDF} no está en el manifiesto")
    sha_pdf = sha256(pdf)
    if sha_pdf != man[ARCHIVO_PDF]["sha256"]:
        raise IngestaError(f"SHA-256 de {ARCHIVO_PDF} ({sha_pdf}) distinto del manifiesto")
    doc = pymupdf.open(pdf)
    portada = doc[0].get_text() + doc[1].get_text()
    for esperado in ("Chapter 10", "Estimation of Direct Runoff", "from Storm Rainfall", "July 2004",
                     "210-VI-NEH"):
        if esperado not in portada:
            raise IngestaError(f"el PDF no es NEH-630 cap. 10 (julio 2004): falta '{esperado}'")
    pagina = doc[PAGINA_PDF - 1].get_text()
    if PAGINA_IMPRESA.replace("-", "–") not in pagina:
        raise IngestaError(f"la página {PAGINA_PDF} del PDF no es la impresa {PAGINA_IMPRESA}")
    filas = extraer_filas(pagina)
    por_cn = {f[0]: f for f in filas}
    if por_cn[74][1:] != (55, 88):
        raise IngestaError("el ejemplo 10-2 (CN 74 → ARC I 55, ARC III 88) no se cumple")
    cuerpo = {
        "identificador": IDENTIFICADOR,
        "version": "1.0",
        "unidad": "R4-C4-1",
        "fecha": "2026-12-07",
        "decision": {
            "numero": 33,
            "fecha": "2026-12-07",
            "responsable": "Ingeniería BIAR",
            "documento": "docs/hidrologia/R4_C4_DIAGNOSTICO.md §8 (decisión 33)",
        },
        "descripcion": "Conversión del número de curva de ARC II (condición media) a ARC I (seca) y ARC III "
                       "(húmeda). Única fuente de la conversión del motor, del CLI y de la app "
                       "(01_APP/HIDROFLOW/src/dominio/arcNeh630.js). ARC II no se convierte.",
        "fuente": {
            "documento": "USDA-NRCS, National Engineering Handbook, Part 630 Hydrology, Chapter 10: "
                         "Estimation of Direct Runoff from Storm Rainfall",
            "edicion": "210-VI-NEH, July 2004",
            "tabla": "Table 10-1. Curve numbers (CN) and constants for the case Ia = 0.2S",
            "columnas": "1 = CN para ARC II; 2 = CN para ARC I; 3 = CN para ARC III",
            "pagina_impresa": PAGINA_IMPRESA,
            "pagina_pdf": PAGINA_PDF,
            "archivo": f"{SUBDIR_FUENTE}/{ARCHIVO_PDF}",
            "sha256": sha_pdf,
            "bytes": man[ARCHIVO_PDF]["bytes"],
            "url": man[ARCHIVO_PDF]["url"],
            "manifiesto": {"archivo": f"{SUBDIR_FUENTE}/MANIFIESTO_SHA256.csv",
                           "sha256": sha256(raiz / "MANIFIESTO_SHA256.csv")},
            "verificacion": "Ejemplo 10-2 del mismo capítulo: CN 74 → ARC I 55, ARC III 88",
            "extraccion": "07_TOOLBOX/datos_gobernados/build_arc_neh630.py (texto del PDF con pymupdf)",
        },
        "metodo": {
            "interpolacion": "lineal en CN II entre las dos filas adyacentes de la tabla (columna 1); "
                             "en una fila tabulada se devuelve el valor de la tabla",
            "dominio_cn_ii": [0, 100],
            "fuera_de_dominio": "error",
            "arc_ii": "sin conversión (CN II de entrada)",
        },
        "columnas_tabla": ["cn_ii", "cn_i", "cn_iii"],
        "tabla": [list(f) for f in sorted(filas)],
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
        doc = construir(Path(data_root) / SUBDIR_FUENTE)
    except IngestaError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    texto = json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    a.salida.write_bytes(texto.encode("utf-8"))
    print(f"{a.salida} · {len(doc['tabla'])} filas · sha256_contenido {doc['sha256_contenido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
