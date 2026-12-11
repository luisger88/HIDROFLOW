"""histeresis_jones.py — R4-TC-1, supuesto S2 (histéresis): cota del adelanto del pico de caudal frente al de nivel.

Sin curva nivel-caudal no se puede medir la histéresis. Se ACOTA con la corrección de Jones del flujo no permanente
(Henderson 1966, Open Channel Flow §9.7):  Q = Qn(h)·√(1 + (dh/dt)/(S0·c)),  con Qn ∝ h^(5/3) (Manning, cauce ancho).
En el pico de nivel dh/dt = 0 y Q = Qn; en la subida Q > Qn, así que el pico de Q llega antes. Para cada evento
aceptado (HF_EVENTOS_RETARDO_TC) se toma el nivel observado suavizado con la misma regla de los criterios (mediana
de 5 min), se calcula Q(t)/k y se mide Δ = t_pico_nivel − t_pico_Q (min).

Supuestos declarados (conservadores: agrandan Δ):
  - h = nivel publicado (lámina sobre el fondo, ficha P-GAA-SIATA-110); Qn ∝ h^(5/3);
  - S0 = pendiente media hasta el receptor (salidas/remanso_tc1.json);
  - celeridad c = 1,0 m/s (cota baja; en cauces de montaña con 1,5-4 % de pendiente suele ser mayor).
No es un dato gobernado: es la evidencia de S2. Si Δ es pequeño frente a tL, la histéresis no cambia el resultado.

Uso (desde la raíz del repo): python docs/hidrologia/R4_TC/histeresis_jones.py [--datos <SIATA_EVENTOS>]
Escribe docs/hidrologia/R4_TC/salidas/histeresis_tc1.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "07_TOOLBOX"))
from hf_geo import retardo_tc as rt  # noqa: E402

C_MS = 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", default=r"D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS")
    a = ap.parse_args()
    cr = rt.cargar_criterios()
    ev = rt.cargar_eventos(criterios=cr)
    rem = json.loads((REPO / "docs/hidrologia/R4_TC/salidas/remanso_tc1.json").read_text(encoding="utf-8"))
    out = {"metodo": "Jones: Q = Qn(h)·√(1 + ḣ/(S0·c)), Qn ∝ h^(5/3); Δ = t_pico_nivel − t_pico_Q",
           "celeridad_m_s": C_MS, "eventos_sha256_contenido": ev["sha256_contenido"],
           "estructuras_locales": {
               "estado": "pendiente_sin_fuente",
               "motivo": "Overpass (OpenStreetMap) devolvió 502 en overpass-api.de y error en overpass.kumi.systems "
                         "(un intento en cada uno, sin reintento). Coberturas, vertederos y puentes no se ven en el DEM",
               "fuente_alternativa": "ficha de sitio de SIATA (solicitud.datos@siata.gov.co) de 333, 238, 754 y 182"},
           "estaciones": {}}
    for e in ev["estaciones"]:
        cod = e["codigo"]
        s0 = rem["estaciones"][str(cod)]["pendiente_media_m_m"]
        carpeta = Path(a.datos) / "nivel" / str(cod)
        niv = rt.leer_nivel(carpeta, cod, cr, rt.leer_manifiesto(carpeta, verificar=False))
        suav = rt._mediana_movil(niv.valores, cr["respuesta"]["suavizado_min"])
        deltas, max_corr = [], []
        for x in e["eventos"]:
            s = int(np.datetime64(x["inicio_tormenta"], "m").astype("int64")) - niv.t0
            tp = int(np.datetime64(x["pico_nivel"], "m").astype("int64")) - niv.t0
            h = suav[s:tp + 61] / 1000.0  # m
            hd = np.gradient(h) / 60.0     # m/s
            f = 1.0 + hd / (s0 * C_MS)
            ok = np.isfinite(h) & np.isfinite(f) & (f > 0) & (h > 0)
            q = np.where(ok, np.power(np.where(ok, h, 1.0), 5 / 3) * np.sqrt(np.where(ok, f, 1.0)), -np.inf)
            if not ok.any():
                continue
            iq = int(np.argmax(q))
            ih = int(np.nanargmax(np.where(ok, h, -np.inf)))
            deltas.append(ih - iq)
            max_corr.append(float(np.sqrt(np.max(f[ok])) - 1))
        d = np.array(deltas)
        tl_med = e["estadistica"]["mediana_centesimas_min"] / 100
        out["estaciones"][str(cod)] = {
            "S0_m_m": s0, "n_eventos": int(len(d)),
            "delta_min": {"mediana": float(np.median(d)), "p95": float(np.percentile(d, 95)), "maximo": int(d.max())},
            "correccion_maxima_de_Q_mediana_pct": round(100 * float(np.median(max_corr)), 2),
            "tl_mediano_min": tl_med,
            "delta_mediano_sobre_tl_pct": round(100 * float(np.median(d)) / tl_med, 1),
        }
        print(cod, out["estaciones"][str(cod)], flush=True)
    (REPO / "docs/hidrologia/R4_TC/salidas/histeresis_tc1.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
