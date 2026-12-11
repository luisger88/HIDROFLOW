"""descargar_siata_tc1.py — descarga de SIATA para R4-TC-1 (decisión 42), con manifiesto SHA-256.

Destino ÚNICO autorizado: D:\\HidroFlow\\01_DEM_HIDRO\\SIATA_EVENTOS\\ (ignorado por git en MAIN). El script se niega
a escribir en cualquier otra carpeta de D:\\HidroFlow.

Qué baja (API pública del Dataverse https://datos.siata.gov.co, formato original CSV):
  metadatos/   Estaciones_pluviometro.csv, Estaciones_nivel.csv y las fichas P-GAA-SIATA-107 y -110 (PDF)
  nivel/<cod>/ todos los meses publicados de nivel (1 min) de las estaciones 333, 238, 754 y 182
  lluvia/<cod>/ los meses de cada pluviómetro dentro de la cuenca de alguna estación, limitados a los meses
               en que esa estación tiene nivel

Cada carpeta lleva MANIFIESTO_SHA256.csv: Archivo, Bytes, SHA256, URL, Fecha_descarga (UTC), DOI,
Version_dataset, Datafile_id, MD5_publicado. Cada archivo se comprueba contra el MD5 que publica el repositorio
antes de darlo por bueno; si no coincide, no se guarda. Es idempotente: un archivo ya listado en el manifiesto
con el mismo SHA-256 en disco no se vuelve a bajar.

Uso: python descargar_siata_tc1.py --destino D:\\HidroFlow\\01_DEM_HIDRO\\SIATA_EVENTOS [--hilos 6] [--solo-plan]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

API = "https://datos.siata.gov.co/api"
DESTINO_AUTORIZADO = Path(r"D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS")
MANIFIESTO = "MANIFIESTO_SHA256.csv"
COLUMNAS = ["Archivo", "Bytes", "SHA256", "URL", "Fecha_descarga", "DOI", "Version_dataset", "Datafile_id",
            "MD5_publicado"]

# Estaciones de nivel (DOI del diagnóstico R4-C3-9) y pluviómetros dentro de la cuenca de cada estación
# (delimitada con hf_geo en R4-TC-1; DOI de 46 y 499 resueltos por la API de búsqueda el 2026-12-09).
NIVEL = {333: "doi:10.83041/PS1ILX", 238: "doi:10.83041/CARUO6", 754: "doi:10.83041/Q4BTUM",
         182: "doi:10.83041/VLT4JM"}
PLUVIOMETROS_POR_ESTACION = {
    333: [189],
    238: [10, 11, 21, 456, 612, 765, 767, 798],
    754: [10, 11, 20, 21, 456, 612, 765, 767, 798],
    182: [5, 26, 44, 46, 129, 184, 289, 499, 551, 619, 759, 763, 775, 816, 862, 863, 867],
}
LLUVIA = {
    5: "doi:10.83041/BQCMJU", 10: "doi:10.83041/LKPXFG", 11: "doi:10.83041/JSJDBU", 20: "doi:10.83041/UMP8OZ",
    21: "doi:10.83041/ZHOPKX", 26: "doi:10.83041/3FSOS1", 44: "doi:10.83041/UD0KUH", 46: "doi:10.83041/FDCO5U",
    129: "doi:10.83041/TVEIT7", 184: "doi:10.83041/XKPEBU", 189: "doi:10.83041/OXSLVM", 289: "doi:10.83041/SYJZLV",
    456: "doi:10.83041/MDOJJS", 499: "doi:10.83041/BRFCWU", 551: "doi:10.83041/TGXZQQ", 612: "doi:10.83041/DZO6HD",
    619: "doi:10.83041/PCBO0B", 759: "doi:10.83041/BKUWXB", 763: "doi:10.83041/6XO4JM", 765: "doi:10.83041/L0TZCM",
    767: "doi:10.83041/PTIPVL", 775: "doi:10.83041/KGZ3II", 798: "doi:10.83041/TUCISU", 816: "doi:10.83041/FWVXHZ",
    862: "doi:10.83041/FGUVGZ", 863: "doi:10.83041/HBKCOI", 867: "doi:10.83041/VUE1WA",
}
METADATOS = {  # datafile_id del diagnóstico R4-C3-9 (metadatos_red)
    "Estaciones_pluviometro.csv": 86733, "Estaciones_nivel.csv": 86734,
    "Generalidades_Pluviometros.pdf": 78214, "Generalidades_Nivel.pdf": 75421,
}
USER_AGENT = "HidroFlow-R4-TC-1/1.0 (descarga de datos abiertos)"


def _get(url: str, intentos: int = 4) -> bytes:
    ult = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 — se reintenta y luego se propaga
            ult = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"{url}: {ult}")


def dataset(doi: str) -> dict:
    url = f"{API}/datasets/:persistentId/?persistentId={urllib.parse.quote(doi, safe=':/')}"
    d = json.loads(_get(url).decode("utf-8"))["data"]["latestVersion"]
    ver = f'{d["versionNumber"]}.{d["versionMinorNumber"]}'
    archivos = []
    for f in d["files"]:
        df = f["dataFile"]
        ck = df.get("checksum") or {}
        archivos.append({"id": df["id"], "nombre": df["filename"], "md5": ck.get("value") if ck.get("type") == "MD5"
                         else None, "bytes": df.get("filesize")})
    return {"version": ver, "archivos": archivos}


def mes_de(nombre: str) -> str | None:
    """'Estacion_nivel_333_2018_09.tab' → '2018-09'."""
    base = nombre.rsplit(".", 1)[0].split("_")
    if len(base) >= 2 and base[-2].isdigit() and base[-1].isdigit() and len(base[-2]) == 4:
        return f"{base[-2]}-{base[-1]}"
    return None


def sha256_md5(datos: bytes) -> tuple[str, str]:
    return hashlib.sha256(datos).hexdigest(), hashlib.md5(datos).hexdigest()  # noqa: S324 — MD5 solo para cotejo


def leer_manifiesto(carpeta: Path) -> dict:
    p = carpeta / MANIFIESTO
    if not p.exists():
        return {}
    with p.open(encoding="utf-8", newline="") as f:
        return {r["Archivo"]: r for r in csv.DictReader(f)}


def escribir_manifiesto(carpeta: Path, filas: dict) -> None:
    p = carpeta / MANIFIESTO
    tmp = p.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        for k in sorted(filas):
            w.writerow(filas[k])
    os.replace(tmp, p)


def bajar(tarea: dict) -> dict:
    """Descarga un archivo, coteja el MD5 publicado y lo escribe. Devuelve la fila del manifiesto."""
    datos = _get(tarea["url"])
    sha, md5 = sha256_md5(datos)
    if tarea["md5"] and md5 != tarea["md5"]:
        raise RuntimeError(f'{tarea["archivo"]}: MD5 {md5} distinto del publicado {tarea["md5"]}')
    destino = tarea["carpeta"] / tarea["archivo"]
    parcial = destino.with_suffix(destino.suffix + ".part")
    parcial.write_bytes(datos)
    os.replace(parcial, destino)
    return {"Archivo": tarea["archivo"], "Bytes": str(len(datos)), "SHA256": sha, "URL": tarea["url"],
            "Fecha_descarga": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "DOI": tarea["doi"],
            "Version_dataset": tarea["version"], "Datafile_id": str(tarea["id"]), "MD5_publicado": tarea["md5"] or ""}


def plan(destino: Path) -> list[dict]:
    tareas = []
    meta = destino / "metadatos"
    for nombre, fid in METADATOS.items():
        url = f"{API}/access/datafile/{fid}" + ("?format=original" if nombre.endswith(".csv") else "")
        tareas.append({"carpeta": meta, "archivo": nombre, "url": url, "md5": None, "doi": "", "version": "",
                       "id": fid})
    meses_estacion = {}
    for cod, doi in NIVEL.items():
        ds = dataset(doi)
        meses_estacion[cod] = set()
        for a in ds["archivos"]:
            m = mes_de(a["nombre"])
            if not m:
                continue
            meses_estacion[cod].add(m)
            tareas.append({"carpeta": destino / "nivel" / str(cod), "archivo": a["nombre"].rsplit(".", 1)[0] + ".csv",
                           "url": f'{API}/access/datafile/{a["id"]}?format=original', "md5": a["md5"], "doi": doi,
                           "version": ds["version"], "id": a["id"]})
    meses_pluv: dict[int, set] = {}
    for est, pluvs in PLUVIOMETROS_POR_ESTACION.items():
        for p in pluvs:
            meses_pluv.setdefault(p, set()).update(meses_estacion[est])
    for cod, doi in LLUVIA.items():
        ds = dataset(doi)
        for a in ds["archivos"]:
            m = mes_de(a["nombre"])
            if not m or m not in meses_pluv[cod]:
                continue
            tareas.append({"carpeta": destino / "lluvia" / str(cod), "archivo": a["nombre"].rsplit(".", 1)[0] + ".csv",
                           "url": f'{API}/access/datafile/{a["id"]}?format=original', "md5": a["md5"], "doi": doi,
                           "version": ds["version"], "id": a["id"]})
    return tareas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--destino", required=True)
    ap.add_argument("--hilos", type=int, default=6)
    ap.add_argument("--solo-plan", action="store_true")
    a = ap.parse_args(argv)
    destino = Path(a.destino).resolve()
    if destino != DESTINO_AUTORIZADO.resolve():
        print(f"ERROR: destino {destino} no autorizado; solo {DESTINO_AUTORIZADO}", file=sys.stderr)
        return 2
    tareas = plan(destino)
    por_carpeta: dict[Path, list] = {}
    for t in tareas:
        por_carpeta.setdefault(t["carpeta"], []).append(t)
    print(f"plan: {len(tareas)} archivos en {len(por_carpeta)} carpetas")
    if a.solo_plan:
        return 0
    errores = 0
    for carpeta, ts in sorted(por_carpeta.items()):
        carpeta.mkdir(parents=True, exist_ok=True)
        man = leer_manifiesto(carpeta)
        pendientes = []
        for t in ts:
            fila = man.get(t["archivo"])
            ruta = carpeta / t["archivo"]
            if fila and ruta.exists() and hashlib.sha256(ruta.read_bytes()).hexdigest() == fila["SHA256"]:
                continue
            pendientes.append(t)
        with ThreadPoolExecutor(max_workers=a.hilos) as ex:
            futuros = {ex.submit(bajar, t): t for t in pendientes}
            for fu in as_completed(futuros):
                try:
                    fila = fu.result()
                    man[fila["Archivo"]] = fila
                except Exception as e:  # noqa: BLE001
                    errores += 1
                    print(f"ERROR {futuros[fu]['archivo']}: {e}", file=sys.stderr)
        escribir_manifiesto(carpeta, man)
        print(f"{carpeta.relative_to(destino)}: {len(ts)} en plan, {len(pendientes)} bajados ahora, "
              f"{len(man)} en manifiesto", flush=True)
    print(f"errores: {errores}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
