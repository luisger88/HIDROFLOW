"""build_eventos_retardo_tc.py — construye HF_EVENTOS_RETARDO_TC.json (R4-TC-1, decisión 42) desde las descargas.

Entradas (todas verificadas por SHA-256 antes de usarse):
  <HIDROFLOW_DATA_ROOT>/SIATA_EVENTOS/{metadatos,nivel/<cod>,lluvia/<cod>}/  con su MANIFIESTO_SHA256.csv
  docs/hidrologia/R4_TC/salidas/cuencas/E<cod>/{cuenca.geojson, parametros.json, lcp_div.json}  (hf_geo delimitar
      en la estación; SHA-256 de cuenca.geojson fijado abajo)
  07_TOOLBOX/datos_gobernados/HF_TC_RETARDO_CRITERIOS.json
  Tc de cada método: el motor (node proxy/tc_retardo.cjs tc).

Salidas:
  07_TOOLBOX/datos_gobernados/HF_EVENTOS_RETARDO_TC.json (con sha256_contenido)
  docs/hidrologia/R4_TC/salidas/bitacora_qc_tc1.json  (control de calidad por archivo)
  docs/hidrologia/R4_TC/salidas/candidatos_rechazados_tc1.csv  (cada candidato rechazado con su motivo)

Uso (desde 07_TOOLBOX):
  python datos_gobernados/build_eventos_retardo_tc.py [--datos <SIATA_EVENTOS>] [--salida X.json]
         [--salidas-dir <dir>] [--estaciones 333,238,...]
Código de salida: 0 bien · 2 entrada inválida.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLBOX = HERE.parent
REPO = TOOLBOX.parent
sys.path.insert(0, str(TOOLBOX))

from hf_geo import catalogo_cn as cc  # noqa: E402
from hf_geo import retardo_tc as rt  # noqa: E402

DIR_CUENCAS = REPO / "docs" / "hidrologia" / "R4_TC" / "salidas" / "cuencas"
DIR_SALIDAS = REPO / "docs" / "hidrologia" / "R4_TC" / "salidas"
TC_CLI = REPO / "01_APP" / "HIDROFLOW" / "proxy" / "tc_retardo.cjs"
# SHA-256 de cuenca.geojson de hf_geo delimitar en cada estación (R4-TC-1; DEM Copernicus GLO-30 00_BASE)
CUENCAS_SHA = {
    333: "1b85026b9d077f30552bc035fc73e4f5eed3a7e7e41c4b00f7f41ca846a393fd",
    238: "dfe317997240cd7cda7d2a8e122d34fd08b8bdcb6bffc035b2730a0c32058cc6",
    754: "a0b78498563c8226f076bb289bfa0cbfc00c23f489551d9ddc8e76a57c4eb90c",
    182: "87a83f708c7162c9a5171a28e88f0860f209a3d011bb98a1d4d5fb731411c99c",
}
METADATOS_SHA = {  # iguales a los del diagnóstico R4-C3-9 (metadatos_red)
    "Estaciones_pluviometro.csv": "f006e22051655c0cc6db61f04674be90929f70731bb6cad600e32496cc7d673d",
    "Estaciones_nivel.csv": "d38c5a67ebc613a1ab809f67e3702528050ca749eaa9ea86571272f5cc67ad8b",
}


def _ent(x: float, f: int) -> int:
    return int(round(x * f))


def tc_motor(dir_cuenca: Path) -> dict:
    r = subprocess.run(["node", str(TC_CLI), "tc", "--parametros", str(dir_cuenca / "parametros.json"),
                        "--lcp-div", str(dir_cuenca / "lcp_div.json")], capture_output=True, text=True,
                       encoding="utf-8", check=False)
    if r.returncode != 0:
        raise rt.RetardoTcError(f"Tc del motor ({dir_cuenca.name}): {r.stderr.strip()}")
    return json.loads(r.stdout)


def huella_carpeta(carpeta: Path, man: dict) -> dict:
    lineas = "".join(f"{k}:{man[k]['SHA256']}\n" for k in sorted(man))
    return {"carpeta": carpeta.as_posix().split("SIATA_EVENTOS/")[-1], "archivos": len(man),
            "sha256_manifiesto": rt.sha256_archivo(carpeta / rt.MANIFIESTO),
            "sha256_conjunto": hashlib.sha256(lineas.encode("utf-8")).hexdigest()}


def construir(datos: Path, criterios: dict, estaciones_sel: list[int] | None = None) -> tuple[dict, dict, list]:
    import geopandas as gpd
    import pandas as pd
    from shapely.geometry import Point

    meta = datos / "metadatos"
    man_meta = rt.leer_manifiesto(meta)
    for k, sha in METADATOS_SHA.items():
        if man_meta.get(k, {}).get("SHA256") != sha:
            raise rt.RetardoTcError(f"metadatos {k}: SHA-256 distinto del diagnóstico R4-C3-9")
    red = pd.read_csv(meta / "Estaciones_pluviometro.csv")
    pts = gpd.GeoSeries([Point(xy) for xy in zip(red["Longitud"], red["Latitud"])], crs=4326).to_crs(32618)
    coords = {int(c): (p.x, p.y) for c, p in zip(red["Código"], pts)}

    fuentes = [huella_carpeta(meta, man_meta)]
    cache_lluvia: dict[int, rt.Serie] = {}
    bitacora = {"criterios_sha256_contenido": criterios["sha256_contenido"], "nivel": {}, "lluvia": {}}
    salida_est, rechazados = [], []
    cn = criterios["sensibilidad_sesgo"]["cn_arc_ii_diezmilesimas"]
    for est in criterios["estaciones"]:
        cod, cd = est["codigo"], est["cuenca_diseno"]
        if estaciones_sel and cod not in estaciones_sel:
            continue
        dc = DIR_CUENCAS / f"E{cod}"
        if rt.sha256_archivo(dc / "cuenca.geojson") != CUENCAS_SHA[cod]:
            raise rt.RetardoTcError(f"cuenca de la estación {cod}: SHA-256 de cuenca.geojson distinto del fijado")
        poly = gpd.read_file(dc / "cuenca.geojson").to_crs(32618).geometry.union_all()
        par = json.loads((dc / "parametros.json").read_text(encoding="utf-8"))
        lcp_div = json.loads((dc / "lcp_div.json").read_text(encoding="utf-8"))["valor_km"]
        tcm = tc_motor(dc)
        tc_sep = rt.tc_separacion(tcm)
        dentro = sorted(c for c, xy in coords.items() if poly.contains(Point(xy)))
        carpeta_n = datos / "nivel" / str(cod)
        man_n = rt.leer_manifiesto(carpeta_n)
        fuentes.append(huella_carpeta(carpeta_n, man_n))
        nivel = rt.leer_nivel(carpeta_n, cod, criterios, man_n)
        bitacora["nivel"][str(cod)] = nivel.bitacora
        lluvias = {}
        for p in dentro:
            carpeta_p = datos / "lluvia" / str(p)
            if not (carpeta_p / rt.MANIFIESTO).exists():
                continue
            if p not in cache_lluvia:
                man_p = rt.leer_manifiesto(carpeta_p)
                fuentes.append(huella_carpeta(carpeta_p, man_p))
                cache_lluvia[p] = rt.leer_lluvia(carpeta_p, p, criterios, man_p)
                bitacora["lluvia"][str(p)] = cache_lluvia[p].bitacora
            lluvias[p] = cache_lluvia[p]
        areal = rt.Areal(poly, {p: coords[p] for p in lluvias})
        w_todos = areal.pesos(list(lluvias))
        eventos, rech = rt.detectar_eventos(nivel, lluvias, areal, criterios, tc_sep, cn[cd] / 10000)
        for r in rech:
            r["estacion"] = cod
        rechazados.extend(rech)
        meses_nivel = sorted(nivel.meses)
        motivos = {}
        for r in rech:
            motivos[r["motivo"]] = motivos.get(r["motivo"], 0) + 1
        for i, ev in enumerate(eventos, 1):
            ev["id"] = f"TC1-{cod}-{i:03d}"
        salida_est.append({
            "codigo": cod, "cuenca_diseno": cd,
            "cuenca": {"cuenca_sha256": CUENCAS_SHA[cod],
                       "area_diezmilesimas_km2": _ent(par["cuenca"]["area_km2"], 10000),
                       "lcp_diezmilesimas_km": _ent(par["cauce_principal"]["lcp_km"], 10000),
                       "lcp_div_diezmilesimas_km": _ent(lcp_div, 10000),
                       "hmax_decimas_m": _ent(par["relieve"]["hmax_msnm"], 10),
                       "hmin_decimas_m": _ent(par["relieve"]["hmin_msnm"], 10),
                       "cota_max_cauce_decimas_m": _ent(par["cauce_principal"]["cota_max_cauce_msnm"], 10),
                       "cota_min_cauce_decimas_m": _ent(par["cauce_principal"]["cota_min_cauce_msnm"], 10)},
            "tc_motor": {"metodos": tcm["metodos"], "promedio": tcm["promedio"], "sin_valor": tcm["sin_valor"]},
            "tc_separacion_min": tc_sep,
            "pluviometros": [{"codigo": p, "meses_con_archivo": len(lluvias[p].meses) if p in lluvias else 0,
                              "peso_red_completa_millonesimas": _ent(w_todos.get(p, 0.0), 1_000_000)}
                             for p in dentro],
            "nivel": {"primer_mes": meses_nivel[0], "ultimo_mes": meses_nivel[-1], "meses": len(meses_nivel),
                      "cobertura_milesimas": int(sum(b["validos"] for b in nivel.bitacora) * 1000
                                                 // sum(b["minutos_esperados"] for b in nivel.bitacora))},
            "candidatos": {"aceptados": len(eventos), "rechazados": len(rech), "por_motivo": dict(sorted(motivos.items()))},
            "eventos": eventos,
            "estadistica": rt.estadistica([e["tl_decimas_min"] for e in eventos],
                                          criterios["estadistica"]["confianza_milesimas"]),
        })
        print(f"  {cod} ({cd}): Tc sep {tc_sep} min, {len(dentro)} pluviómetros, {len(eventos)} eventos, "
              f"{len(rech)} rechazados", flush=True)
    doc = {
        "identificador": rt.ID_EVENTOS, "version": "1.1", "unidad": "R4-TC-1", "fecha": "2026-12-11",
        "descripcion": "Eventos de retardo lluvia → pico de nivel en estaciones SIATA (decisión 42). Sin caudal: el "
                       "tiempo del pico de nivel es el del pico de caudal (supuesto S1 de los criterios). Construido "
                       "por build_eventos_retardo_tc.py desde las descargas con SHA-256",
        "criterios": {"identificador": criterios["identificador"], "version": criterios["version"],
                      "sha256_contenido": criterios["sha256_contenido"]},
        "fuentes": {"repositorio": "https://datos.siata.gov.co (Dataverse SIATA), formato original CSV",
                    "carpeta": "01_DEM_HIDRO/SIATA_EVENTOS", "carpetas": sorted(fuentes, key=lambda f: f["carpeta"])},
        "unidades": {"tl": "décimas de minuto", "estadistica": "centésimas de minuto", "lluvia": "centésimas de mm",
                     "nivel": "mm", "pesos": "millonésimas", "tc": "milésimas de minuto", "horas": "hora local SIATA"},
        "estaciones": salida_est,
        "cambios": [{"version": "1.0", "unidad": "R4-TC-1", "fecha": "2026-12-09",
                     "cambio": "Creación con criterios v1.0 (núcleo: primer minuto con acumulada ≥ umbral). Se conserva "
                               "en docs/hidrologia/R4_TC/salidas/historia_v1_0/"},
                    {"version": "1.1", "unidad": "R4-TC-1", "fecha": "2026-12-11",
                     "cambio": "Reconstruido con criterios v1.1 (núcleo por masa continua)"}],
    }
    return cc.con_hash(doc), bitacora, rechazados


def escribir_json(ruta: Path, doc: dict) -> None:
    ruta.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Construye HF_EVENTOS_RETARDO_TC.json")
    raiz = os.environ.get("HIDROFLOW_DATA_ROOT", r"D:\HidroFlow\01_DEM_HIDRO")
    ap.add_argument("--datos", default=str(Path(raiz) / "SIATA_EVENTOS"))
    ap.add_argument("--salida", default=str(rt.RUTA_EVENTOS))
    ap.add_argument("--salidas-dir", default=str(DIR_SALIDAS))
    ap.add_argument("--estaciones", default=None)
    a = ap.parse_args(argv)
    try:
        criterios = rt.cargar_criterios()
        sel = [int(x) for x in a.estaciones.split(",")] if a.estaciones else None
        doc, bit, rech = construir(Path(a.datos), criterios, sel)
    except rt.RetardoTcError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    escribir_json(Path(a.salida), doc)
    sd = Path(a.salidas_dir)
    sd.mkdir(parents=True, exist_ok=True)
    escribir_json(sd / "bitacora_qc_tc1.json", bit)
    campos = ["estacion", "inicio_candidato", "fin_candidato", "motivo", "detalle"]
    with (sd / "candidatos_rechazados_tc1.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, lineterminator="\n")
        w.writeheader()
        for r in rech:
            det = {k: v for k, v in r.items() if k not in campos}
            w.writerow({**{k: r.get(k) for k in campos[:4]},
                        "detalle": json.dumps(det, ensure_ascii=False, sort_keys=True) if det else ""})
    print(f"{a.salida}: sha256_contenido {doc['sha256_contenido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
