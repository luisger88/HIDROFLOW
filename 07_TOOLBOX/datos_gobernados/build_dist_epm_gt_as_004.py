"""Construye HF_DIST_EPM_GT_AS_004_T4.json (R4-C4-3, decisión 38) desde EPM GT-AS-004, tabla 4.

Distribución temporal adimensional de la lluvia de diseño (primer cuartil, tormentas del Valle de Aburrá):
EPM, Guía Técnica GT-AS-004 "Guía de Diseño de Sistemas de Almacenamiento y Regulación de Aguas Lluvias",
Versión 1, Revisión 0 (2026-01-07, Creación), según el cuadro "Control de cambios" de la portada (página 1
del PDF); SHA-256 2da7006c…27b66eb1. Observación: el nombre del archivo dice "RevA"; la identidad del
documento la fija el SHA-256, no el nombre. Numeral 3.3 "Distribución temporal de
la lluvia", "Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil", páginas 7 y 8 de 19
(la tabla empieza en la página 7 y sus filas T = 45, 50 y 100 % siguen en la página 8). La misma página 7 da
la Ecuación 2, el polinomio de 5.º grado ajustado a la tabla (el que el motor usaba como EPM_Q1).

Pasos:
  1. Localiza el PDF en  $HIDROFLOW_DATA_ROOT/NORMAS_EPM_GT_AS_004  (solo lectura) y comprueba su SHA-256
     contra MANIFIESTO_SHA256.csv.
  2. Comprueba código y título de la guía, autoría EPM, el control de cambios (Versión 1, Revisión 0,
     2026-01-07), el numeral 3.3 y el título de la tabla 4 en la página 7.
  3. Extrae las filas de la tabla por posición (pymupdf, palabras con coordenadas): dos pares de columnas
     Tiempo (%) / Precipitación Acumulada (%); se leen la columna izquierda (página 7 y continuación en la 8)
     y luego la derecha (página 7 y 8). Comprueba T = 0, 5, …, 100, P(0) = 0, P(100) = 100,00, P creciente
     y dos decimales.
  4. Extrae los coeficientes de la Ecuación 2 (como texto, tal como están en el PDF).
  5. Escribe el JSON canónico (sort_keys) con sha256_contenido. P se guarda en centésimas de punto
     porcentual enteras (el documento da dos decimales), porque la forma canónica de los datos gobernados
     solo admite enteros.

Uso (PowerShell, desde la raíz del repo):
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python 07_TOOLBOX/datos_gobernados/build_dist_epm_gt_as_004.py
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

SUBDIR_FUENTE = "NORMAS_EPM_GT_AS_004"
ARCHIVO_PDF = "GT-AS-004GuiaSistemasAlmacenamientoRegulacionAguasLluvias_RevA.pdf"
PAGINA_TABLA_PDF = 7             # 1-based; la tabla sigue en la página 8
PAGINA_CONTINUACION_PDF = 8
IDENTIFICADOR = "HF_DIST_EPM_GT_AS_004_T4"
TITULO_TABLA = "Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil"
# Texto único de identidad del documento (el mismo en el diagnóstico y en el módulo del motor).
IDENTIDAD = ("EPM GT-AS-004, Versión 1, Revisión 0 (2026-01-07, Creación), según el cuadro «Control de cambios» "
             "de la portada (página 1 del PDF); SHA-256 {sha}.")
OBSERVACION_NOMBRE = ("El nombre del archivo dice «RevA»; la identidad del documento la fija el SHA-256, no el "
                      "nombre.")

# Columnas de la tabla por posición x (puntos PDF; página de 612 de ancho). Medidas en el PDF:
# T izq. 310,9-320,9; P izq. 373,6-396,3; T der. 446,4-461,5; P der. 508,9-536,7.
COLUMNAS_X = {"t_izq": (300.0, 335.0), "p_izq": (360.0, 410.0), "t_der": (435.0, 475.0), "p_der": (495.0, 550.0)}


class IngestaError(RuntimeError):
    pass


def sha256(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def sha256_contenido(doc: dict) -> str:
    cuerpo = {k: v for k, v in doc.items() if k != "sha256_contenido"}
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def normalizar(texto: str) -> str:
    """Símbolos matemáticos del PDF (𝐸, 𝑇, 𝑃, signo menos) a ASCII y espacios colapsados."""
    tabla = {"\u2212": "-", "\U0001D438": "E", "\U0001D447": "T", "\U0001D443": "P"}
    for a, b in tabla.items():
        texto = texto.replace(a, b)
    return re.sub(r"\s+", " ", texto)


def leer_manifiesto(raiz: Path) -> dict:
    ruta = raiz / "MANIFIESTO_SHA256.csv"
    if not ruta.exists():
        raise IngestaError(f"falta {ruta}")
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return {r["Archivo"]: {"sha256": r["SHA256"].lower(), "bytes": int(r["Bytes"])} for r in csv.DictReader(f)}


def centesimas(token: str) -> int:
    """'17.45' → 1745, '100.00' → 10000 (sin pasar por float). Exige dos decimales."""
    if not re.fullmatch(r"\d{1,3}\.\d{2}", token):
        raise IngestaError(f"precipitación acumulada con formato inesperado: {token!r}")
    ent, _, dec = token.partition(".")
    return int(ent) * 100 + int(dec)


def tiempo(token: str) -> int:
    if not re.fullmatch(r"\d{1,3}", token):
        raise IngestaError(f"tiempo con formato inesperado: {token!r}")
    return int(token)


def columnas(palabras, y_min: float, y_max: float) -> dict[str, list[tuple[float, str]]]:
    """Palabras de cada columna de la tabla entre y_min e y_max, ordenadas por y."""
    out = {k: [] for k in COLUMNAS_X}
    for w in palabras:
        x0, y0, x1, _y1, txt = w[:5]
        if not (y_min < y0 < y_max):
            continue
        for k, (a, b) in COLUMNAS_X.items():
            if a <= x0 and x1 <= b:
                out[k].append((y0, txt))
    return {k: sorted(v) for k, v in out.items()}


def emparejar(ts: list[tuple[float, str]], ps: list[tuple[float, str]], donde: str) -> list[tuple[int, int]]:
    if len(ts) != len(ps) or any(abs(a[0] - b[0]) > 1.0 for a, b in zip(ts, ps)):
        raise IngestaError(f"filas de la tabla 4 desalineadas en {donde}: T={ts} P={ps}")
    return [(tiempo(t[1]), centesimas(p[1])) for t, p in zip(ts, ps)]


def validar_filas(filas: list[tuple[int, int]]) -> None:
    if [f[0] for f in filas] != list(range(0, 101, 5)):
        raise IngestaError(f"columna Tiempo (%) inesperada: {[f[0] for f in filas]}")
    p = [f[1] for f in filas]
    if p[0] != 0 or p[-1] != 10000:
        raise IngestaError("P acumulada debe valer 0,00 en T = 0 y 100,00 en T = 100")
    if any(b <= a for a, b in zip(p, p[1:])):
        raise IngestaError("P acumulada debe crecer estrictamente con T")


def extraer_filas(pag7, pag8) -> list[tuple[int, int]]:
    """Filas (T %, P acumulada en centésimas) de la tabla 4: páginas 7 (desde el título) y 8 (hasta 3.4)."""
    w7 = pag7.get_text("words")
    w8 = pag8.get_text("words")
    titulo = [w for w in w7 if w[4] == "Tabla" and any(v[4] == "Cuartil" and abs(v[1] - w[1]) < 1 for v in w7)]
    if len(titulo) != 1:
        raise IngestaError("no se encontró el título de la tabla 4 en la página 7")
    y_titulo = titulo[0][1]
    pie7 = min((w[1] for w in w7 if w[4] == "GT-AS-004" and w[1] > y_titulo), default=None)
    sec34 = [w[1] for w in w8 if w[4] == "3.4."]
    if pie7 is None or len(sec34) != 1:
        raise IngestaError("no se encontraron los límites de la tabla 4 (pie de la página 7 / numeral 3.4)")
    # El encabezado de la tabla tiene dos líneas; la segunda termina en "(%)". Las filas empiezan debajo.
    # (x ≥ 300: a la izquierda está la figura de la curva, con sus propios rótulos "(%)").
    encabezado = [w[1] for w in w7 if w[4] == "(%)" and w[0] >= COLUMNAS_X["t_izq"][0]
                  and y_titulo < w[1] < y_titulo + 60.0]
    if len(encabezado) != 4:
        raise IngestaError("encabezado de la tabla 4 distinto del esperado (Tiempo (%) / Precipitación Acumulada (%) ×2)")
    c7 = columnas(w7, max(encabezado) + 1.0, pie7)
    c8 = columnas(w8, 0.0, sec34[0])
    filas = (emparejar(c7["t_izq"], c7["p_izq"], "página 7, columna izquierda")
             + emparejar(c8["t_izq"], c8["p_izq"], "página 8, columna izquierda")
             + emparejar(c7["t_der"], c7["p_der"], "página 7, columna derecha")
             + emparejar(c8["t_der"], c8["p_der"], "página 8, columna derecha"))
    validar_filas(filas)
    return filas


def extraer_ecuacion_2(texto7: str) -> list[dict]:
    """Coeficientes de la Ecuación 2 (P en % frente a T en %), de mayor a menor grado, como texto."""
    t = normalizar(texto7)
    m = re.search(r"P= (.*?) Ecuación 2", t)
    if not m:
        raise IngestaError("no se encontró la Ecuación 2 en la página 7")
    terminos = re.findall(r"([+-]?)\s*(\d+\.\d+)(?:E-(\d+))?T(\d?)", m.group(1))
    coef = [{"grado": int(g or "1"), "coeficiente": f"{s or '+'}{c}" + (f"E-{e}" if e else "")}
            for s, c, e, g in terminos]
    if [c["grado"] for c in coef] != [5, 4, 3, 2, 1]:
        raise IngestaError(f"Ecuación 2 con términos inesperados: {coef}")
    return coef


def comprobar_documento(doc) -> dict:
    portada = normalizar(doc[0].get_text())
    for esperado in ("GT-AS-004", "Guía de Diseño de Sistemas de Almacenamiento y Regulación de Aguas Lluvias",
                     "Grupo EPM", "Control de cambios"):
        if esperado not in portada:
            raise IngestaError(f"el PDF no es la guía EPM GT-AS-004: falta '{esperado}' en la portada")
    m = re.search(r"Aprobó (\d+) (\d+) (\d{4}-\d{2}-\d{2}) (\S+)", portada)
    if not m:
        raise IngestaError("no se pudo leer el control de cambios de la portada")
    control = {"version": int(m.group(1)), "revision": int(m.group(2)), "fecha": m.group(3), "naturaleza": m.group(4)}
    if control != {"version": 1, "revision": 0, "fecha": "2026-01-07", "naturaleza": "Creación"}:
        raise IngestaError(f"control de cambios distinto del registrado (Versión 1, Revisión 0, 2026-01-07): {control}")
    p7 = normalizar(doc[PAGINA_TABLA_PDF - 1].get_text())
    for esperado in ("Página 7 de 19", "3.3. Distribución temporal de la lluvia", TITULO_TABLA,
                     "primer cuartil para las tormentas del Valle de Aburrá"):
        if esperado not in p7:
            raise IngestaError(f"falta '{esperado}' en la página {PAGINA_TABLA_PDF} del PDF")
    if "Página 8 de 19" not in normalizar(doc[PAGINA_CONTINUACION_PDF - 1].get_text()):
        raise IngestaError("la página 8 del PDF no es la 'Página 8 de 19'")
    return control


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
    control = comprobar_documento(doc)
    filas = extraer_filas(doc[PAGINA_TABLA_PDF - 1], doc[PAGINA_CONTINUACION_PDF - 1])
    ecuacion = extraer_ecuacion_2(doc[PAGINA_TABLA_PDF - 1].get_text())
    cuerpo = {
        "identificador": IDENTIFICADOR,
        "version": "1.0",
        "unidad": "R4-C4-3",
        "fecha": "2026-12-07",
        "decision": {
            "numero": 38,
            "fecha": "2026-12-07",
            "responsable": "Ingeniería BIAR",
            "documento": "docs/hidrologia/R4_C4_DIAGNOSTICO.md §8 (decisión 38)",
        },
        "descripcion": "Distribución temporal adimensional de la lluvia de diseño (primer cuartil, Valle de Aburrá), "
                       "tabla 4 de EPM GT-AS-004. Hietograma por defecto del motor con interpolación lineal "
                       "(01_APP/HIDROFLOW/src/dominio/distEpmGtAs004.js → hf_hydro_cli.cjs y calcHietograma.ts).",
        "fuente": {
            "documento": "EPM, Guía Técnica GT-AS-004: Guía de Diseño de Sistemas de Almacenamiento y Regulación "
                         "de Aguas Lluvias",
            "entidad": "Grupo EPM (Departamento Gestión Contractual Acueducto y Alcantarillado)",
            "control_de_cambios": control,
            "control_de_cambios_pagina_pdf": 1,
            "identidad": IDENTIDAD.format(sha=sha_pdf),
            "observacion_nombre_archivo": OBSERVACION_NOMBRE,
            "numeral": "3.3. Distribución temporal de la lluvia",
            "tabla": TITULO_TABLA,
            "columnas": "Tiempo (%); Precipitación Acumulada (%)",
            "paginas_impresas": "7 y 8 de 19 (la tabla empieza en la 7; T = 45, 50 y 100 % están en la 8)",
            "paginas_pdf": [PAGINA_TABLA_PDF, PAGINA_CONTINUACION_PDF],
            "referencia_de_la_tabla": "Gallego, De Villeros, Cárdenas-Quintero, Jaramillo y Urán (2024), "
                                      "Distribución temporal y curvas de recurrencia de las lluvias en el Valle "
                                      "de Aburrá, XXXI Congreso Latinoamericano de Hidráulica, págs. 458-466",
            "archivo": f"{SUBDIR_FUENTE}/{ARCHIVO_PDF}",
            "sha256": sha_pdf,
            "bytes": man[ARCHIVO_PDF]["bytes"],
            "manifiesto": {"archivo": f"{SUBDIR_FUENTE}/MANIFIESTO_SHA256.csv",
                           "sha256": sha256(raiz / "MANIFIESTO_SHA256.csv")},
            "extraccion": "07_TOOLBOX/datos_gobernados/build_dist_epm_gt_as_004.py (palabras con coordenadas "
                          "del PDF con pymupdf)",
        },
        "ecuacion_2": {
            "descripcion": "P = Σ a_k·T^k (P y T en %), polinomio de 5.º grado del documento; misma página 7. "
                           "Es el que el motor usaba como EPM_Q1 (--hietograma polinomio)",
            "pagina_pdf": PAGINA_TABLA_PDF,
            "terminos": ecuacion,
        },
        "metodo": {
            "interpolacion": "lineal en T entre filas adyacentes de la tabla (paso de 5 %); P(T ≤ 0) = 0 y "
                             "P(T ≥ 100) = 100",
            "hietograma": "con n bloques de Δt (D = n·Δt): P acumulada en T = 100·i/n, i = 0…n; las fracciones "
                          "de bloque suman 1 porque P(100) = 100",
        },
        "columnas_tabla": ["t_pct", "p_acum_centesimas_pct"],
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
