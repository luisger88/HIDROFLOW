"""R4-C3-0b: verifica los MANIFIESTO_SHA256.csv de las carpetas SUELOS_* (solo lectura).
Uso: python verificar_manifiestos.py <carpeta>...
Ignora los .lock de 0 bytes (bloqueos de ArcGIS). Informa: total, OK, distintos, faltantes, extra.
"""
import csv, hashlib, sys
from pathlib import Path


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest().upper()


for carpeta in map(Path, sys.argv[1:]):
    man = carpeta / "MANIFIESTO_SHA256.csv"
    filas = list(csv.DictReader(open(man, encoding="utf-8-sig")))
    esperados = {r["Archivo"].replace("\\", "/"): r for r in filas}
    ok = mal = falta = locks = 0
    malos = []
    for rel, r in esperados.items():
        p = carpeta / rel
        if rel.endswith(".lock") and r["Bytes"] == "0":
            locks += 1
            continue
        if not p.exists():
            falta += 1; malos.append(("FALTA", rel)); continue
        if p.stat().st_size != int(r["Bytes"]) or sha(p) != r["SHA256"].upper():
            mal += 1; malos.append(("DISTINTO", rel)); continue
        ok += 1
    reales = {str(p.relative_to(carpeta)).replace("\\", "/") for p in carpeta.rglob("*") if p.is_file()}
    extra = sorted(x for x in reales - set(esperados) - {"MANIFIESTO_SHA256.csv"} if not x.endswith(".lock"))
    print(f"{carpeta.name}: {len(esperados)} en manifiesto | OK {ok} | distintos {mal} | faltan {falta} "
          f"| .lock ignorados {locks} | extra (no .lock) {len(extra)}")
    for m in malos[:20]:
        print("   ", *m)
    for x in extra[:20]:
        print("    EXTRA", x)
