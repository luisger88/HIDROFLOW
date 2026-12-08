"""R4-C3-7: estados (a)-(d) con evidencia de las corridas reales y contraste POMCA de La Iguana.

<runs_dir> contiene las corridas de hidroflow_cli.py run con métodos de diseño (ver README §C3-7):
iguana_c3, v1_c3, v2_c3 (--cn-c3 --aceptar-cn-provisional) e iguana_cn88 (--cn 88 --impermeable 15 --amc II).
Para cada corrida C3: producir_cn --tormenta con su tormenta_diseno.json (evidencia de (b)) en <run>_d32, y
verificación de punta a punta con hf_hydro_cli.cjs --cn-json (el motor vuelve a calcular (a)-(d)).

Uso: python calcular_c3_7.py <runs_dir> <salida_json>
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "D:/HidroFlow-R0/07_TOOLBOX")
from hf_geo import condiciones_d31 as cd  # noqa: E402
from hf_geo import contraste_pomca as cp  # noqa: E402
from hf_geo import producir_cn as pc  # noqa: E402

RUNS = Path(sys.argv[1]).resolve()
SALIDA = Path(sys.argv[2])
APP = Path("D:/HidroFlow-R0/01_APP/HIDROFLOW")


def buscar(base: Path, nombre: str) -> Path:
    r = sorted(base.rglob(nombre))
    if not r:
        raise SystemExit(f"falta {nombre} en {base}")
    return r[0]


def resumen_torm(t: dict) -> dict:
    return {"duracion_min": t.get("duracion_min"), "duracion_origen": t.get("duracion_origen"),
            "dt_min": t.get("dt_min"), "dt_origen": t.get("dt_origen"),
            "qp_diseno": t.get("qp_diseno"), "cn_base": t["arc"].get("cn_base"),
            "arc": {s["arc"]: {"cn_efectivo": s["cn_efectivo"], "q": {str(x["Tr"]): x["Qp_m3s"] for x in s["por_tr"]}}
                    for s in t["arc"]["sensibilidad"]}}


out = {"cuencas": {}}
pomca = cp.cargar_pomca()
crit = cd.criterio(cd.cargar(), "d")
for n in ("iguana_c3", "v1_c3", "v2_c3"):
    run = RUNS / n
    cuenca = buscar(run, "cuenca.geojson")
    torm = buscar(run, "tormenta_diseno.json")
    cn0 = json.loads(buscar(run, "cn.json").read_text(encoding="utf-8"))
    dst = RUNS / f"{n}_d32"
    cn, shas = pc.ejecutar(cuenca, dst, tormenta=torm)
    # Verificación de punta a punta: el motor vuelve a calcular (a)-(d) con la evidencia copiada
    par = run / "hf_geo" / "parametros.json"
    (dst / "motor").mkdir(exist_ok=True)
    r = subprocess.run(["node", str(APP / "proxy" / "hf_hydro_cli.cjs"), "--entrada", str(par),
                        "--salida", str(dst / "motor" / "ContratoCuenca.json"), "--cn-json", str(dst / "cn.json"),
                        "--aceptar-cn-provisional", "--pesos-idf", str(run / "hf_geo" / "pesos_idf.json")], cwd=APP, capture_output=True, text=True, encoding="utf-8")
    origen = dst / "motor" / "cn_origen.json"
    d31m = json.loads(origen.read_text(encoding="utf-8")).get("condiciones_d31") if origen.exists() else None
    t = json.loads(torm.read_text(encoding="utf-8"))
    out["cuencas"][n] = {
        "cuenca_sha256": cn["condiciones_d31"].get("cuenca_sha256"),
        "cn_4d": cn["cn"].get("valor_4d"), "cn": cn["cn"]["valor"], "estado": cn["estado"],
        "cn_json_corrida_sha_igual_cn": cn0["cn"]["valor"] == cn["cn"]["valor"],
        "condiciones": [{k: c[k] for k in ("id", "estado", "motivo")} for c in cn["condiciones_d31"]["condiciones"]],
        "faltantes": cn["condiciones_d31"]["faltantes"],
        "evidencia_b": cn.get("evidencias_d31"),
        "correspondencia": cn["condiciones_d31"]["condiciones"][3]["evidencia"].get("correspondencia"),
        "contraste": cn["condiciones_d31"]["condiciones"][3]["evidencia"].get("contraste"),
        "cn_json_sha256": shas["cn.json"],
        "motor_rc": r.returncode, "motor_stderr": r.stderr[-800:], "motor_d31": d31m,
        "tormenta": resumen_torm(t),
    }

# Contraste con CN 88 (corrida de diseño): mismo cálculo, fuera de la condición (b) (otro CN)
t88 = json.loads(buscar(RUNS / "iguana_cn88", "tormenta_diseno.json").read_text(encoding="utf-8"))
out["iguana_cn88"] = {"tormenta": resumen_torm(t88),
                      "contraste": cp.tabla_contraste(pomca, "2701-01-076", t88["qp_diseno"],
                                                      crit["razon_advertencia_max_centesimas"] / 100,
                                                      crit["razon_advertencia_min_centesimas"] / 100)}
SALIDA.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
for n, c in out["cuencas"].items():
    print(n, c["cn"], c["estado"], [(x["id"], x["estado"]) for x in c["condiciones"]], "motor rc", c["motor_rc"])
