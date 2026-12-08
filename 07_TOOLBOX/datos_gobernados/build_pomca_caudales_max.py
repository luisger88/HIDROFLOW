"""Construye HF_POMCA_CAUDALES_MAX.json (R4-C3-7, decisión 32 (d)) desde el POMCA del río Aburrá.

Fuente: Corantioquia, "Consultoría para actualizar el Plan de Ordenación y Manejo de la Cuenca Hidrográfica
del río Aburrá – NSS (2701-01)", Tomo II (Hidrogeología, Hidrografía, Morfometría, Hidrología), VER-15, 2016,
y su hoja de cálculo Subcuencas/Calculo_Caudales_Max.xlsx. Copias de solo lectura en
$HIDROFLOW_DATA_ROOT/HIDROLOGIA_POMCA_ABURRA, verificadas contra su MANIFIESTO_SHA256.csv.

Lo que se extrae (y se cita por página del PDF; entre paréntesis la página impresa):
  - Método de caudales máximos: numeral 2.3.3.32.5 "Cálculo de Caudales Máximos", página 262 (249):
    escalamiento de caudales máximos (Poveda et al., 2007): Q_Tr = μ + K_Tr·σ, con μ y σ de los caudales
    máximos estimados por ajuste potencial al caudal medio de largo plazo del sitio; página 264 (251):
    distribución Lognormal elegida por pruebas de bondad de ajuste, con 6 estaciones (tablas 81 y 82).
    El POMCA NO usa SCS-CN ni una IDF para los caudales máximos (no hay CN ni curvas IDF en ese numeral).
  - Tipo de caudal: la tabla 81 (páginas 263-264 (250-251)) es de "caudales máximos instantáneos registrados"
    en las 6 estaciones (limnígrafos de EPM); el número de máximos por estación es igual a los años de su
    periodo de registro en la tabla 53 (página 207 (194)): son máximos instantáneos anuales, no medios
    diarios. Se extraen las estaciones, su periodo, el número de máximos y sus estadísticos (tabla 82).
  - Tabla 35 (páginas 133-135 (120-122)): número consecutivo → codificación NSS → nombre de la subcuenca.
  - Tabla 83 (páginas 266-268 (253-255)): caudales máximos (m³/s) por subcuenca para Tr 2,33-500 años.
  - Calculo_Caudales_Max.xlsx, hoja "Q maximos": la misma tabla con el número consecutivo como código
    (2701-01-NN) y sus insumos (caudal medio, media, desviación y K por Tr). Se comprueba que redondeada a
    dos decimales es igual a la tabla 83 del PDF (con el consecutivo traducido a NSS por la tabla 35).

Se guardan los valores de la tabla 83 (dos decimales) en centésimas de m³/s enteras, porque la forma
canónica de los datos gobernados solo admite enteros; los Tr como texto.

Uso (PowerShell, desde la raíz del repo):
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python 07_TOOLBOX/datos_gobernados/build_pomca_caudales_max.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

SUBDIR_FUENTE = "HIDROLOGIA_POMCA_ABURRA"
ARCHIVO_PDF = "10. Tomo II - Hidrogeología, Hidrografía, Morfometría, Hidrología.pdf"
ARCHIVO_XLSX = "Subcuencas/Calculo_Caudales_Max.xlsx"
IDENTIFICADOR = "HF_POMCA_CAUDALES_MAX"
TRS = ("2.33", "5", "10", "15", "20", "30", "50", "100", "500")
PAGINAS_TABLA_35 = (133, 134, 135, 136)
PAGINAS_TABLA_83 = (266, 267, 268, 269)
PAGINA_METODO = 262
PAGINA_LOGNORMAL = 264
PAGINA_TABLA_53 = 207
PAGINAS_TABLA_81 = (263, 264)
# Estaciones del escalamiento: nombre en las tablas 81/82 → código de la tabla 53
ESTACIONES = (("Ancón Sur", "2701727"), ("Caldas", "2701716"), ("Girardota", "2701803"),
              ("Hatillo", "2701738"), ("La Salada", "2701733"), ("Yarumito", "2701735"))
NUM = re.compile(r"^\d{1,3}(\.\d{3})*,\d{2}$")
CODIGO_CUENCA = "2701-01"


class IngestaError(RuntimeError):
    pass


def sha256(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def sha256_contenido(doc: dict) -> str:
    cuerpo = {k: v for k, v in doc.items() if k != "sha256_contenido"}
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def normalizar_nombre(nombre: str) -> str:
    """'Q. LA IGUANÁ' → 'Q. LA IGUANA' (sin tildes, mayúsculas, espacios colapsados). La Ñ se conserva."""
    t = unicodedata.normalize("NFD", nombre.replace("Ñ", "\0").replace("ñ", "\0"))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").replace("\0", "Ñ")
    return re.sub(r"\s+", " ", t).strip().upper()


def leer_manifiesto(raiz: Path) -> dict:
    ruta = raiz / "MANIFIESTO_SHA256.csv"
    if not ruta.exists():
        raise IngestaError(f"falta {ruta}")
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return {r["Archivo"].replace("\\", "/"): {"sha256": r["SHA256"].lower(), "bytes": int(r["Bytes"])}
                for r in csv.DictReader(f)}


def verificar(raiz: Path, man: dict, archivo: str) -> str:
    if archivo not in man:
        raise IngestaError(f"{archivo} no está en el manifiesto de {SUBDIR_FUENTE}")
    sha = sha256(raiz / archivo)
    if sha != man[archivo]["sha256"]:
        raise IngestaError(f"SHA-256 de {archivo} ({sha}) distinto del manifiesto ({man[archivo]['sha256']})")
    return sha


def centesimas(token: str) -> int:
    """'20,37' → 2037 (coma decimal del PDF, sin pasar por float)."""
    t = token.strip().replace(".", "")
    if not re.fullmatch(r"\d+,\d{2}", t):
        raise IngestaError(f"caudal con formato inesperado en la tabla 83: {token!r}")
    ent, _, dec = t.partition(",")
    return int(ent) * 100 + int(dec)


def _texto(doc, paginas) -> str:
    return "\n".join(doc[p - 1].get_text() for p in paginas)


def comprobar_documento(doc) -> dict:
    t1 = re.sub(r"\s+", " ", doc[PAGINA_METODO - 1].get_text())
    for esperado in ("RÍO ABURRÁ – NSS (2701-01)", "CORANTIOQUIA", "PÁG. 249",
                     "2.3.3.32.5. Cálculo de Caudales Máximos", "técnicas de escalamiento de",
                     "Poveda et. Al (2007)", "periodo de retorno"):
        if esperado not in t1:
            raise IngestaError(f"falta '{esperado}' en la página {PAGINA_METODO} del Tomo II")
    t2 = re.sub(r"\s+", " ", doc[PAGINA_LOGNORMAL - 1].get_text())
    for esperado in ("PÁG. 251", "TABLA 82", "es la distribución Lognormal"):
        if esperado not in t2:
            raise IngestaError(f"falta '{esperado}' en la página {PAGINA_LOGNORMAL} del Tomo II")
    return {"pagina_metodo": PAGINA_METODO, "pagina_lognormal": PAGINA_LOGNORMAL}


def _limpio(c) -> str:
    return re.sub(r"\s+", " ", c or "").strip()


def extraer_tabla_53(doc) -> dict[str, dict]:
    """Tabla 53 (página 207): código → {estacion, entidad, tipo, periodo}."""
    pg = doc[PAGINA_TABLA_53 - 1]
    if "TABLA 53. ESTACIONES HIDROLÓGICAS" not in pg.get_text():
        raise IngestaError(f"falta la tabla 53 en la página {PAGINA_TABLA_53} del Tomo II")
    out = {}
    for tab in pg.find_tables().tables:
        for r in tab.extract():
            c = [_limpio(x) for x in r if _limpio(x)]
            if c and re.fullmatch(r"2701\d{3}", c[0]) and re.fullmatch(r"\d{4}-\d{4}", c[-1]):
                out[c[0]] = {"estacion": c[1].replace(" _", "").strip(" _"), "tipo": c[-3], "entidad": c[-2],
                             "periodo": c[-1]}
    if not all(cod in out for _, cod in ESTACIONES):
        raise IngestaError(f"tabla 53: faltan estaciones del escalamiento ({sorted(out)})")
    return out


def extraer_tabla_81(doc) -> dict[str, list[int]]:
    """Tabla 81 (páginas 263-264): máximos instantáneos por estación (centésimas), asignando cada número a la
    columna de la estación más cercana por su posición horizontal."""
    t = re.sub(r"\s+", " ", doc[PAGINAS_TABLA_81[0] - 1].get_text())
    if "TABLA 81. CAUDALES MÁXIMOS INSTANTÁNEOS REGISTRADOS EN LAS ESTACIONES HIDROLÓGICAS" not in t:
        raise IngestaError("falta el título de la tabla 81 (caudales máximos instantáneos) en la página 263")
    out = {n: [] for n, _ in ESTACIONES}
    for i, num in enumerate(PAGINAS_TABLA_81):
        words = doc[num - 1].get_text("words")
        if i == 0:
            y0 = min(w[1] for w in words if w[4] == "TABLA" and w[1] > 0)
            y0 = max(w[3] for w in words if w[4] == "HIDROLÓGICAS" and w[1] >= y0 - 1)
            y1 = float("inf")
        else:
            y0 = 0
            y1 = min(w[1] for w in words if w[4] == "FUENTE:")
        heads = {}
        for n, _ in ESTACIONES:
            primero = n.split()[0]
            cand = sorted((w for w in words if w[4] == primero and y0 < w[1] < y1), key=lambda w: w[1])
            if not cand:
                raise IngestaError(f"tabla 81, página {num}: falta la columna {n}")
            w = cand[0]
            fin = [x for x in words if abs(x[1] - w[1]) < 2 and x[0] >= w[0] and x[4] == n.split()[-1]][0]
            heads[n] = ((w[0] + fin[2]) / 2, w[3])
        yh = max(v[1] for v in heads.values())
        for w in sorted(words, key=lambda w: (w[1], w[0])):
            if yh < w[1] < y1 and NUM.match(w[4]):
                xc = (w[0] + w[2]) / 2
                n = min(heads, key=lambda k: abs(heads[k][0] - xc))
                out[n].append(centesimas(w[4]))
    return out


def extraer_tabla_82(doc) -> dict[str, dict]:
    """Tabla 82 (página 264): media, desviación estándar y caudal medio por estación (centésimas)."""
    filas = {}
    for tab in doc[PAGINA_LOGNORMAL - 1].find_tables().tables:
        for r in tab.extract():
            c = [_limpio(x) for x in r if _limpio(x)]
            if c and c[0] in ("Media", "Desviación estándar", "Caudal medio") and len(c) == 7:
                filas[c[0]] = [centesimas(x) for x in c[1:]]
    if len(filas) != 3:
        raise IngestaError(f"tabla 82: filas encontradas {sorted(filas)}")
    return {n: {"media_centesimas_m3s": filas["Media"][i], "desviacion_centesimas_m3s": filas["Desviación estándar"][i],
                "caudal_medio_centesimas_m3s": filas["Caudal medio"][i]} for i, (n, _) in enumerate(ESTACIONES)}


def estaciones(doc) -> list[dict]:
    t53, t81, t82 = extraer_tabla_53(doc), extraer_tabla_81(doc), extraer_tabla_82(doc)
    out = []
    for n, cod in ESTACIONES:
        e = t53[cod]
        a0, a1 = (int(x) for x in e["periodo"].split("-"))
        q = t81[n]
        if len(q) != a1 - a0 + 1:
            raise IngestaError(f"tabla 81: {n} tiene {len(q)} máximos y su periodo {e['periodo']} (tabla 53) "
                               f"{a1 - a0 + 1} años")
        media = round(sum(q) / len(q))
        if abs(media - t82[n]["media_centesimas_m3s"]) > 1:
            raise IngestaError(f"tabla 81/82: la media de {n} ({media / 100}) no es la de la tabla 82")
        out.append({"nombre": n, "codigo": cod, "nombre_tabla_53": e["estacion"], "entidad": e["entidad"],
                    "tipo": e["tipo"], "periodo": e["periodo"], "n_maximos_anuales": len(q),
                    "q_max_instantaneo_max_centesimas_m3s": max(q), **t82[n]})
    return out


def extraer_tabla_35(doc) -> dict[int, dict]:
    t = _texto(doc, PAGINAS_TABLA_35)
    i = t.find("TABLA 35. RELACIÓN NUMERACIÓN SUBCUENCAS")
    j = t.find("TABLA 36", i)
    if i < 0 or j < 0:
        raise IngestaError("no se encontraron los límites de la tabla 35")
    filas = re.findall(r"(?m)^(\d{1,2}) *\n(2701-01-\d+) *\n([^\n]+?) *$", t[i:j])
    out = {}
    for n, cod, nombre in filas:
        n = int(n)
        if n in out:
            raise IngestaError(f"tabla 35: consecutivo {n} repetido")
        out[n] = {"codigo_nss": cod, "nombre": nombre.strip()}
    if sorted(out) != list(range(1, 69)):
        raise IngestaError(f"tabla 35: se esperaban los consecutivos 1-68, hay {sorted(out)}")
    return out


def extraer_tabla_83(doc) -> dict[str, list[int]]:
    t = _texto(doc, PAGINAS_TABLA_83)
    i = t.find("TABLA 83. CAUDALES MÁXIMOS PARA DIFERENTES PERÍODOS DE RETORNO")
    j = t.find("TABLA 84.", i)
    if i < 0 or j < 0:
        raise IngestaError("no se encontraron los límites de la tabla 83")
    num = r" *\n(\d[\d.]*,\d{2})"
    filas = re.findall(r"(?m)^(2701-01(?:-\d+)?) *" + num * len(TRS), t[i:j])
    out = {}
    for f in filas:
        if f[0] in out:
            raise IngestaError(f"tabla 83: código {f[0]} repetido")
        out[f[0]] = [centesimas(x) for x in f[1:]]
    if len(out) != 69:
        raise IngestaError(f"tabla 83: se esperaban 69 filas (cuenca y 68 subcuencas), hay {len(out)}")
    return out


def leer_xlsx(ruta: Path) -> dict[str, dict]:
    import openpyxl  # noqa: PLC0415

    ws = openpyxl.load_workbook(ruta, data_only=True, read_only=True)["Q maximos"]
    filas = list(ws.iter_rows(values_only=True))
    enc = [k for k, r in enumerate(filas) if r[0] == "Código" and r[1] == "Subcuencas"]
    if len(enc) != 1:
        raise IngestaError("Calculo_Caudales_Max.xlsx: no se encontró el encabezado 'Código / Subcuencas'")
    k = enc[0] + 1
    trs = [str(x) for x in filas[k][15:24]]
    if trs != list(TRS) or [str(x) for x in filas[k][5:14]] != list(TRS):
        raise IngestaError(f"Calculo_Caudales_Max.xlsx: Tr inesperados {trs}")
    out = {}
    for r in filas[k + 1:]:
        if r[0] is None:
            break
        if r[0] != r[14]:
            raise IngestaError(f"Calculo_Caudales_Max.xlsx: código {r[0]!r} distinto en la columna O ({r[14]!r})")
        out[str(r[0])] = {"caudal_medio": r[1], "media": r[2], "desviacion": r[3], "cv": r[4],
                          "k": list(r[5:14]), "q": list(r[15:24])}
    if len(out) != 69:
        raise IngestaError(f"Calculo_Caudales_Max.xlsx: se esperaban 69 filas de subcuencas, hay {len(out)}")
    return out


def construir(raiz: Path) -> dict:
    try:
        import pymupdf  # noqa: PLC0415
    except ImportError as e:  # pragma: no cover
        raise IngestaError("se requiere pymupdf para leer el PDF") from e
    man = leer_manifiesto(raiz)
    sha_pdf = verificar(raiz, man, ARCHIVO_PDF)
    sha_xlsx = verificar(raiz, man, ARCHIVO_XLSX)
    doc = pymupdf.open(raiz / ARCHIVO_PDF)
    comprobar_documento(doc)
    est = estaciones(doc)
    t35 = extraer_tabla_35(doc)
    t83 = extraer_tabla_83(doc)
    xl = leer_xlsx(raiz / ARCHIVO_XLSX)

    subcuencas = []
    for n, f in sorted(t35.items()):
        consec = f"{CODIGO_CUENCA}-{n:02d}"
        if consec not in xl:
            raise IngestaError(f"Calculo_Caudales_Max.xlsx: falta el consecutivo {consec}")
        if f["codigo_nss"] not in t83:
            raise IngestaError(f"tabla 83: falta {f['codigo_nss']} ({f['nombre']})")
        q = t83[f["codigo_nss"]]
        x = xl[consec]
        # La hoja de cálculo redondeada a dos decimales debe ser la tabla 83 del documento (±1 centésima
        # por el redondeo de la mitad).
        dif = [abs(round(v * 100) - c) for v, c in zip(x["q"], q)]
        if max(dif) > 1:
            raise IngestaError(f"{f['codigo_nss']} ({consec}): la hoja de cálculo no coincide con la tabla 83 "
                               f"(xlsx {[round(v, 2) for v in x['q']]}, PDF {q})")
        q_med = x["caudal_medio"]
        subcuencas.append({
            "consecutivo": n, "codigo_hoja": consec, "codigo_nss": f["codigo_nss"], "nombre": f["nombre"],
            "nombre_normalizado": normalizar_nombre(f["nombre"]),
            "caudal_medio_milesimas_m3s": round(q_med * 1000),
            "q_centesimas_m3s": q,
        })
    nombres = [s["nombre_normalizado"] for s in subcuencas]
    if len(set(nombres)) != len(nombres):
        raise IngestaError("tabla 35: nombres normalizados repetidos")
    cuerpo = {
        "identificador": IDENTIFICADOR,
        "version": "1.0",
        "unidad": "R4-C3-7",
        "fecha": "2026-12-07",
        "decision": {
            "numero": 32,
            "fecha": "2026-12-07",
            "responsable": "Ingeniería BIAR",
            "documento": "docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (decisión 32) y §7.8",
        },
        "descripcion": "Caudales máximos del POMCA del río Aburrá (tabla 83 del Tomo II) por subcuenca, para el "
                       "contraste de la condición (d) de la decisión 31 (hf_geo.contraste_pomca). No es un caudal "
                       "de diseño de HidroFlow: es el valor publicado por el POMCA con su propio método.",
        "fuente": {
            "documento": "Corantioquia, Consultoría para actualizar el Plan de Ordenación y Manejo de la Cuenca "
                         "Hidrográfica del río Aburrá – NSS (2701-01), Tomo II: Hidrogeología, Hidrografía, "
                         "Morfometría, Hidrología (VER-15; fuente de las tablas: Actualización POMCA río Aburrá, 2016)",
            "entidad": "Corporación Autónoma Regional del Centro de Antioquia (Corantioquia)",
            "archivo_pdf": f"{SUBDIR_FUENTE}/{ARCHIVO_PDF}",
            "sha256_pdf": sha_pdf,
            "bytes_pdf": man[ARCHIVO_PDF]["bytes"],
            "archivo_hoja": f"{SUBDIR_FUENTE}/{ARCHIVO_XLSX}",
            "sha256_hoja": sha_xlsx,
            "bytes_hoja": man[ARCHIVO_XLSX]["bytes"],
            "manifiesto": {"archivo": f"{SUBDIR_FUENTE}/MANIFIESTO_SHA256.csv",
                           "sha256": sha256(raiz / "MANIFIESTO_SHA256.csv")},
            "tabla_codificacion": {"tabla": "Tabla 35. Relación numeración subcuencas delimitadas río Aburrá – "
                                            "nombre y codificación", "paginas_pdf": [133, 134, 135],
                                   "paginas_impresas": "120-122"},
            "tabla_caudales": {"tabla": "Tabla 83. Caudales máximos para diferentes períodos de retorno para la "
                                        "cuenca del río Aburrá y las subcuencas (caudal m³/s)",
                               "paginas_pdf": [266, 267, 268], "paginas_impresas": "253-255"},
            "extraccion": "07_TOOLBOX/datos_gobernados/build_pomca_caudales_max.py (texto del PDF con pymupdf; "
                          "hoja 'Q maximos' con openpyxl; la hoja redondeada a 2 decimales = tabla 83)",
        },
        "metodo_pomca": {
            "tipo": "regional (escalamiento de caudales máximos con el caudal medio de largo plazo)",
            "usa_scs_cn": False,
            "usa_idf": False,
            "descripcion": "Q_Tr = μ + K_Tr·σ; μ y σ de los caudales máximos anuales se estiman con ajustes "
                           "potenciales al caudal medio de largo plazo del sitio (Poveda et al., 2007), calibrados con "
                           "las estaciones Ancón Sur, Caldas, Girardota, Hatillo, La Salada y Yarumito (tablas 81 y "
                           "82); K_Tr de la distribución Lognormal, elegida por pruebas de bondad de ajuste. El "
                           "caudal medio de cada subcuenca sale del balance hídrico del POMCA "
                           "(ResCaudales_Indices). No hay CN ni curvas IDF en este cálculo",
            "cita": "Tomo II, numeral 2.3.3.32.5 'Cálculo de Caudales Máximos', páginas PDF 262-266 (impresas "
                    "249-253); distribución Lognormal en la página PDF 264 (251)",
            "periodos_retorno_anios": list(TRS),
            "tipo_caudal": "maximo_instantaneo_anual",
            "tipo_caudal_evidencia": "Tabla 81 'Caudales máximos instantáneos registrados en las estaciones "
                                     "hidrológicas' (páginas PDF 263-264, impresas 250-251); estaciones limnigráficas "
                                     "(LG) de EPM; número de máximos por estación = años del periodo de registro de la "
                                     "tabla 53 (página PDF 207, impresa 194). No son caudales medios diarios: el "
                                     "contraste no requiere conversión a pico instantáneo (p. ej. Fuller)",
            "estaciones": est,
        },
        "tr": list(TRS),
        "cuenca": {"codigo_nss": CODIGO_CUENCA, "nombre": "RÍO ABURRÁ", "q_centesimas_m3s": t83[CODIGO_CUENCA]},
        "subcuencas": subcuencas,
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
    print(f"{a.salida} · {len(doc['subcuencas'])} subcuencas · sha256_contenido {doc['sha256_contenido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
