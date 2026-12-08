"""Construye HF_HU_NEH630_T16_1.json (R4-C4-2, decisión 36) desde NEH-630 cap. 16, tabla 16-1.

Hidrograma unitario adimensional curvilíneo de la NRCS, único HU por defecto del motor:
USDA-NRCS, National Engineering Handbook, Part 630 Hydrology, Chapter 16 "Hydrographs"
(210-VI-NEH, March 2007), Table 16-1 "Ratios for dimensionless unit hydrograph and mass curve"
(columnas t/Tp, q/qp y Qa/Q), página impresa 16-4 (página 12 del PDF). Ecuaciones del apéndice 16A:
  16A-5/16A-6  qp = K·645,33·A·Q/Tp = 484·A·Q/Tp (K = 0,75; página impresa 16A-2, PDF 34). El mismo
               apéndice indica que la tabla 16-1, por redondeo de sus ordenadas, tiene un factor de
               pico de 483,4.
  16A-7        Tp = ΔD/2 + L (PDF 34)
  16A-9        L = 0,6·Tc (NEH 630 cap. 15, citado en la página 16A-2) → qp = 484·A·Q/(ΔD/2 + 0,6·Tc)
  16A-13       ΔD = 0,133·Tc (página impresa 16A-3, PDF 35); ΔD no mayor que 0,25·Tp (misma página).

Pasos:
  1. Localiza el PDF en  $HIDROFLOW_DATA_ROOT/NORMAS_NRCS_NEH630  (solo lectura) y comprueba su
     SHA-256 contra MANIFIESTO_SHA256.csv.
  2. Comprueba título y edición (Chapter 16, Hydrographs, March 2007), el encabezado de la tabla 16-1
     en la página 12 y las ecuaciones 16A-6, 16A-7, 16A-9 y 16A-13 en las páginas 34-35.
  3. Extrae las 33 filas de la tabla (pymupdf) y comprueba la columna t/Tp (0…2 de 0,1 en 0,1;
     2,2…4,0 de 0,2 en 0,2; 4,5 y 5,0), q/qp = 1 en t/Tp = 1, q/qp = 0 en los extremos y Qa/Q
     monótona hasta 1.
  4. Escribe el JSON canónico (sort_keys) con sha256_contenido (mismo patrón que los demás datos
     gobernados). Los valores se guardan en milésimas enteras (t/Tp, q/qp y Qa/Q tienen como mucho
     tres decimales en el documento), porque la forma canónica de los datos gobernados solo admite
     enteros.

Uso (PowerShell, desde la raíz del repo):
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python 07_TOOLBOX/datos_gobernados/build_hu_neh630.py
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
ARCHIVO_PDF = "NEH630_cap16_Hydrographs.pdf"
PAGINA_TABLA_PDF = 12            # 1-based
PAGINA_TABLA_IMPRESA = "16-4"
PAGINA_16A2_PDF = 34
PAGINA_16A3_PDF = 35
IDENTIFICADOR = "HF_HU_NEH630_T16_1"


class IngestaError(RuntimeError):
    pass


def sha256(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def sha256_contenido(doc: dict) -> str:
    cuerpo = {k: v for k, v in doc.items() if k != "sha256_contenido"}
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def guiones(texto: str) -> str:
    """El PDF usa raya (–) en números de página, tablas y ecuaciones; se normaliza a guion."""
    return texto.replace("\u2013", "-").replace("\u2212", "-")


def leer_manifiesto(raiz: Path) -> dict:
    ruta = raiz / "MANIFIESTO_SHA256.csv"
    if not ruta.exists():
        raise IngestaError(f"falta {ruta}")
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return {r["Archivo"]: {"sha256": r["SHA256"].lower(), "bytes": int(r["Bytes"]), "url": r["URL"]}
                for r in csv.DictReader(f)}


def secuencia_t_tp() -> list[int]:
    """Columna t/Tp de la tabla 16-1 en milésimas."""
    return [100 * k for k in range(0, 21)] + [2000 + 200 * k for k in range(1, 11)] + [4500, 5000]


def milesimas(token: str) -> int:
    """'.030' → 30, '1.0' → 1000, '0' → 0 (sin pasar por float)."""
    if not re.fullmatch(r"\d*(\.\d{1,3})?", token) or token in ("", "."):
        raise IngestaError(f"valor no numérico en la tabla: {token!r}")
    ent, _, dec = token.partition(".")
    return int(ent or "0") * 1000 + int((dec + "000")[:3])


def extraer_filas(texto_pagina: str) -> list[tuple[int, int, int]]:
    """Filas (t/Tp, q/qp, Qa/Q) en milésimas de la página de la tabla 16-1."""
    t = guiones(texto_pagina)
    if "Table 16-1" not in t:
        raise IngestaError("la página no contiene el encabezado 'Table 16-1'")
    if not re.search(r"Ratios for dimensionless unit hydrograph and\s+mass curve", t):
        raise IngestaError("encabezado de la tabla 16-1 distinto del esperado")
    cuerpo = t.split("(Qa/Q)", 1)[-1]
    tokens = cuerpo.split()
    if len(tokens) % 3:
        raise IngestaError(f"la tabla no tiene filas de 3 columnas ({len(tokens)} valores)")
    filas = [tuple(milesimas(x) for x in tokens[i:i + 3]) for i in range(0, len(tokens), 3)]
    if [f[0] for f in filas] != secuencia_t_tp():
        raise IngestaError(f"columna t/Tp inesperada: {[f[0] for f in filas]}")
    q = {f[0]: f[1] for f in filas}
    if q[0] != 0 or q[1000] != 1000 or q[5000] != 0:
        raise IngestaError("q/qp debe valer 0 en t/Tp = 0 y 5 y 1 en t/Tp = 1")
    masa = [f[2] for f in filas]
    if masa[0] != 0 or masa[-1] != 1000 or any(b < a for a, b in zip(masa, masa[1:])):
        raise IngestaError("Qa/Q debe crecer de 0 a 1")
    return filas


def comprobar_ecuaciones(p34: str, p35: str) -> None:
    a, b = guiones(p34), guiones(p35)
    for marca, texto, donde in (("[16A-6]", a, 34), ("[16A-7]", a, 34), ("[16A-9]", a, 34),
                                ("= 484", a, 34), ("483.4", a, 34), ("L = 0.6 Tc", a, 34),
                                ("Tr = 1.67, gives K = 0.75", a, 34), ("16A-2", a, 34),
                                ("[16A-13]", b, 35), ("16A-3", b, 35), ("0.25 Tp", b, 35)):
        if marca not in texto:
            raise IngestaError(f"falta '{marca}' en la página {donde} del PDF")
    if not re.search(r"645\s*33", a):
        raise IngestaError("falta el factor 645.33 (ec. 16A-5) en la página 34 del PDF")
    if not re.search(r"0\s*133", b):
        raise IngestaError("falta ΔD = 0.133 Tc (ec. 16A-13) en la página 35 del PDF")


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
    portada = guiones(doc[0].get_text() + doc[1].get_text())
    for esperado in ("Chapter 16", "Hydrographs", "March 2007", "210-VI-NEH"):
        if esperado not in portada:
            raise IngestaError(f"el PDF no es NEH-630 cap. 16 (marzo 2007): falta '{esperado}'")
    pagina = doc[PAGINA_TABLA_PDF - 1].get_text()
    if PAGINA_TABLA_IMPRESA not in guiones(pagina):
        raise IngestaError(f"la página {PAGINA_TABLA_PDF} del PDF no es la impresa {PAGINA_TABLA_IMPRESA}")
    filas = extraer_filas(pagina)
    comprobar_ecuaciones(doc[PAGINA_16A2_PDF - 1].get_text(), doc[PAGINA_16A3_PDF - 1].get_text())
    cuerpo = {
        "identificador": IDENTIFICADOR,
        "version": "1.0",
        "unidad": "R4-C4-2",
        "fecha": "2026-12-07",
        "decision": {
            "numero": 36,
            "fecha": "2026-12-07",
            "responsable": "Ingeniería BIAR",
            "documento": "docs/hidrologia/R4_C4_DIAGNOSTICO.md §8 (decisión 36)",
        },
        "descripcion": "Hidrograma unitario adimensional curvilíneo de la NRCS (tabla 16-1). HU por defecto "
                       "del motor (01_APP/HIDROFLOW/src/dominio/huNeh630.js → hf_hydro_cli.cjs).",
        "fuente": {
            "documento": "USDA-NRCS, National Engineering Handbook, Part 630 Hydrology, Chapter 16: Hydrographs",
            "edicion": "210-VI-NEH, March 2007",
            "tabla": "Table 16-1. Ratios for dimensionless unit hydrograph and mass curve",
            "columnas": "t/Tp (time ratios); q/qp (discharge ratios); Qa/Q (mass curve ratios)",
            "pagina_impresa": PAGINA_TABLA_IMPRESA,
            "pagina_pdf": PAGINA_TABLA_PDF,
            "archivo": f"{SUBDIR_FUENTE}/{ARCHIVO_PDF}",
            "sha256": sha_pdf,
            "bytes": man[ARCHIVO_PDF]["bytes"],
            "url": man[ARCHIVO_PDF]["url"],
            "manifiesto": {"archivo": f"{SUBDIR_FUENTE}/MANIFIESTO_SHA256.csv",
                           "sha256": sha256(raiz / "MANIFIESTO_SHA256.csv")},
            "extraccion": "07_TOOLBOX/datos_gobernados/build_hu_neh630.py (texto del PDF con pymupdf)",
        },
        "ecuaciones": {
            "factor_pico": {
                "ecuacion": "16A-5 y 16A-6: qp = K·645,33·A·Q/Tp = 484·A·Q/Tp (K = 0,75 por Tr = 1,67·Tp)",
                "pagina_impresa": "16A-2", "pagina_pdf": PAGINA_16A2_PDF,
                "prf": 484, "factor_conversion_645_33_centesimas": 64533,
                "nota": "El documento indica que la tabla 16-1, por el redondeo de sus ordenadas, tiene un "
                        "factor de pico de 483,4 (diferencia despreciable).",
                "prf_tabla_16_1_decimas": 4834,
            },
            "tiempo_al_pico": {
                "ecuacion": "16A-7: Tp = ΔD/2 + L; 16A-9: L = 0,6·Tc (NEH 630 cap. 15)",
                "pagina_impresa": "16A-2", "pagina_pdf": PAGINA_16A2_PDF,
                "lag_sobre_tc_milesimas": 600,
            },
            "intervalo": {
                "ecuacion": "16A-13: ΔD = 0,133·Tc; ΔD no mayor que 0,25·Tp",
                "pagina_impresa": "16A-3", "pagina_pdf": PAGINA_16A3_PDF,
                "dd_sobre_tc_milesimas": 133, "dd_max_sobre_tp_milesimas": 250,
            },
        },
        "metodo": {
            "ordenadas": "q(t) = qp·(q/qp)(t/Tp), interpolación lineal en t/Tp entre filas adyacentes de la "
                         "tabla; q = 0 para t/Tp ≥ 5",
            "tp": "Tp = Δt/2 + 0,6·Tc (Δt = ΔD, paso de la convolución)",
            "qp_si": "qp [m³/s por mm] = (484/645,33)·A[km²]·(1000 m³ por mm·km²)/(3600 s/h·Tp[h])",
            "normalizacion": "las ordenadas discretas se escalan para que el volumen del HU sea exactamente "
                             "1 mm sobre A (conservación de masa); el factor se registra en la salida",
        },
        "columnas_tabla": ["t_tp_milesimas", "q_qp_milesimas", "qa_q_milesimas"],
        "tabla": [list(f) for f in filas],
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
