"""Hashes crudos y normalizados de parametros.json / ContratoCuenca.json (R2 M0/M6).

Normalizado = JSON canónico (sort_keys) sin los campos que dependen de la
fecha o de la carpeta de salida:
  - parametros.json: bloque "geojson" (rutas absolutas de salida)
  - ContratoCuenca.json: "fecha", "entrada_hf_geo"
Uso: python r2_hash.py <dir_hf_geo> [<dir_hf_geo> ...]
"""
import hashlib
import json
import sys
from pathlib import Path

VOLATILES = {
    "parametros.json": ["geojson"],
    "ContratoCuenca.json": ["fecha", "entrada_hf_geo"],
}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def normalizado(nombre: str, data: dict) -> dict:
    d = dict(data)
    for k in VOLATILES[nombre]:
        d.pop(k, None)
    return d


def main(dirs):
    for d in dirs:
        d = Path(d)
        print(f"== {d}")
        for nombre in VOLATILES:
            p = d / nombre
            raw = p.read_bytes()
            norm = normalizado(nombre, json.loads(raw.decode("utf-8")))
            canon = json.dumps(norm, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            print(f"  {nombre:22s} raw={sha(raw)}  norm={sha(canon)}  ({len(raw)} B)")
        c = json.loads((d / "ContratoCuenca.json").read_text(encoding="utf-8"))
        for r in c["hidrogramas"]["resumen"]:
            print(f"    Tr={r['Tr']:>5}  Qp={r['Qp_m3s']}  Tp={r['Tp_min']}  Vol={r['Vol_m3']}")


if __name__ == "__main__":
    main(sys.argv[1:])
