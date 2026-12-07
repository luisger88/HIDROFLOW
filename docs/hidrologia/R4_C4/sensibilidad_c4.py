"""R4-C4-0 · Sensibilidad de Qp a D, Δt, ARC y forma del HU (solo diagnóstico, no cambia el motor).

Uso (desde la raíz del repo):
  python docs/hidrologia/R4_C4/sensibilidad_c4.py --run-cn88 <out_cn88> --run-c3 <out_c3> --tmp <dir_temporal> \
      --salida docs/hidrologia/R4_C4/salidas/sensibilidad_c4.json

<out_cn88> y <out_c3> son carpetas --out de `hidroflow_cli.py run` (caso_real_001, sin --estacion → Thiessen):
  --cn 88 --impermeable 15 --amc II        y        --cn-c3 --aceptar-cn-provisional
El script:
  (1) llama a `node 01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs` SIN modificarlo, con el parametros.json, lcp_div.json
      y pesos_idf.json de cada corrida, variando --duracion, --dt, --amc y --cn. Las salidas van a --tmp.
  (2) replica el cálculo del motor en Python (mismos redondeos) y comprueba que da el mismo Qp; con la réplica
      validada mide el efecto de sustituir la forma del HU por la tabla adimensional de NEH-630 cap. 16.
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
HF_HYDRO = RAIZ / '01_APP' / 'HIDROFLOW' / 'proxy' / 'hf_hydro_cli.cjs'
RED_IDF = RAIZ / '07_TOOLBOX' / 'datos_gobernados' / 'HF_IDF_RED_EPM_2024.json'
TRS = [2.33, 5, 10, 25, 50, 100]

# ── Conversiones ARC (CN II → CN I / CN III) ───────────────────────────────────────────
def motor_I(x):   # hidroEngine.js:42-44 (tal como está: signo + en el denominador)
    return 4.2 * x / (10 + 0.058 * x)
def chow_I(x):    # Chow, Maidment y Mays (1988), ec. 5.5.4: signo − en el denominador
    return 4.2 * x / (10 - 0.058 * x)
def motor_III(x):  # hidroEngine.js:49-51 = Chow et al. (1988), ec. 5.5.5
    return 23 * x / (10 + 0.13 * x)
def neh_I(x):     # aproximación de la tabla 10-1 de NEH-630 cap. 10 (Hawkins et al., 1985); = src/dominio/scsCn.ts:28
    return x / (2.281 - 0.01281 * x)
def neh_III(x):   # ídem, scsCn.ts:31
    return x / (0.427 + 0.00573 * x)

# Tabla adimensional del HU SCS (q/qp frente a t/tp). NEH-630 cap. 16, tabla 16-1 (transcrita: cotejar con el PDF).
NEH_HU = [(0.0, 0.0), (0.1, .030), (0.2, .100), (0.3, .190), (0.4, .310), (0.5, .470), (0.6, .660), (0.7, .820),
          (0.8, .930), (0.9, .990), (1.0, 1.0), (1.1, .990), (1.2, .930), (1.3, .860), (1.4, .780), (1.5, .680),
          (1.6, .560), (1.7, .460), (1.8, .390), (1.9, .330), (2.0, .280), (2.2, .207), (2.4, .147), (2.6, .107),
          (2.8, .077), (3.0, .055), (3.2, .040), (3.4, .029), (3.6, .021), (3.8, .015), (4.0, .011), (4.5, .005),
          (5.0, 0.0)]


def r(x, n):
    """toFixed(n) de JavaScript para los rangos de este cálculo."""
    return float(f'{x:.{n}f}')


# ── Motor (node) ───────────────────────────────────────────────────────────────────────
def correr_motor(run_dir, tmp, nombre, cn_args, amc, dur_h, dt_min):
    geo = Path(run_dir) / 'hf_geo'
    out = Path(tmp) / nombre
    out.mkdir(parents=True, exist_ok=True)
    cmd = ['node', str(HF_HYDRO), '--entrada', str(geo / 'parametros.json'), '--salida', str(out / 'ContratoCuenca.json'),
           *cn_args, '--amc', amc, '--pesos-idf', str(geo / 'pesos_idf.json'),
           '--duracion', repr(dur_h), '--dt', str(dt_min)]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if p.returncode != 0:
        raise RuntimeError(f'{nombre}: código {p.returncode}\n{p.stdout}\n{p.stderr}')
    c = json.loads((out / 'ContratoCuenca.json').read_text(encoding='utf-8'))
    h = c['hidrogramas']
    return {
        'escenario': nombre, 'duracion_min': round(dur_h * 60, 4), 'dt_min': dt_min, 'amc': amc, 'cn_args': cn_args,
        'cnEfectivo': c['cn'].get('cnEfectivo'), 'Tp_HU_min': None,
        'advertencias_idf': h.get('advertencias_idf'),
        'Qp': {str(x['Tr']): x['Qp_m3s'] for x in h['resumen']},
        'P': {str(x['Tr']): x['Ptotal_mm'] for x in h['resumen']},
        'Pe': {str(x['Tr']): x['Pe_total_mm'] for x in h['resumen']},
        'tpico': {str(x['Tr']): x['Tp_min'] for x in h['resumen']},
    }


# ── Réplica en Python ─────────────────────────────────────────────────────────────────
def cargar_idf(pesos_json):
    red = json.loads(RED_IDF.read_text(encoding='utf-8'))
    por_codigo = {e['codigo']: e for e in red['estaciones']}
    pesos = json.loads(Path(pesos_json).read_text(encoding='utf-8'))
    return [(por_codigo[e['codigo']]['params'], e['peso']) for e in pesos['estaciones']]


def idf(comp, d_min, tr):
    d_h = d_min / 60
    return sum(w * p[str(tr) if tr != int(tr) else str(int(tr))]['k'] /
               (p[str(tr) if tr != int(tr) else str(int(tr))]['c'] + d_h) **
               p[str(tr) if tr != int(tr) else str(int(tr))]['n'] for p, w in comp)


def dist_poly(t):
    return 3.820399e-8*t**5 - 1.104784e-5*t**4 + 1.278006e-3*t**3 - 7.958462e-2*t**2 + 3.400981*t


def hu_motor(area, tc_h, dt, tp_fijo_h=None):
    dh = dt / 60
    tp = tp_fijo_h if tp_fijo_h is not None else 0.5 * dh + 0.6 * tc_h
    qp = 2.08 * area / tp
    n = math.ceil(2.67 * tp / dh) + 12
    uh = []
    for i in range(n):
        tr_ = i * dh / tp
        uh.append(r(qp * tr_ ** 2.208 if tr_ <= 1 else qp * math.exp(-1.3 * (tr_ - 1)), 7))
    vol = sum(q * dt * 60 for q in uh)
    f = area * 1000 / vol
    return [r(q * f, 7) for q in uh], {'tp_min': tp * 60, 'qp_sin_normalizar_m3s_cm': qp, 'n': n,
                                        'tb_efectivo_min': (n - 1) * dt, 'tb_sobre_tp': (n - 1) * dh / tp,
                                        'factor_normalizacion': f, 'qp_m3s_mm': max(q * f for q in uh)}


def hu_neh(area, tc_h, dt):
    """HU de la tabla 16-1 escalado con tp = Δt/2 + 0,6·Tc y normalizado a 1 mm (mismo criterio del motor)."""
    dh = dt / 60
    tp = 0.5 * dh + 0.6 * tc_h
    def interp(x):
        if x >= 5.0:
            return 0.0
        for (x0, y0), (x1, y1) in zip(NEH_HU, NEH_HU[1:]):
            if x0 <= x <= x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return 0.0
    n = math.ceil(5.0 * tp / dh) + 1
    uh = [interp(i * dh / tp) for i in range(n)]
    vol = sum(q * dt * 60 for q in uh)
    f = area * 1000 / vol
    return [q * f for q in uh], {'tp_min': tp * 60, 'factor_normalizacion': f, 'qp_m3s_mm': max(q * f for q in uh)}


def replica(comp, area, tc_h, cn_ef, tr, dur_h, dt, hu='motor', tp_fijo_h=None):
    p_tot = idf(comp, dur_h * 60, tr) * dur_h
    steps = round(dur_h * 60 / dt)
    pac = [r(dist_poly(i / steps * 100) / 100 * p_tot, 3) for i in range(steps + 1)]
    S = r(25400 / cn_ef - 254, 6)
    Ia = r(0.2 * S, 6)
    pe = [r((P - Ia) ** 2 / (P - Ia + S), 4) if P > Ia else 0.0 for P in pac]
    inc = [max(r(pe[i] - pe[i - 1], 5), 0) for i in range(1, len(pe))]
    uh, meta = hu_motor(area, tc_h, dt, tp_fijo_h) if hu == 'motor' else hu_neh(area, tc_h, dt)
    q = [0.0] * (len(inc) + len(uh) + 4)
    for j, x in enumerate(inc):
        for k, u in enumerate(uh):
            q[j + k] += x * u
    return r(max(q), 6), meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-cn88', required=True)
    ap.add_argument('--run-c3', required=True)
    ap.add_argument('--tmp', required=True)
    ap.add_argument('--salida', required=True)
    a = ap.parse_args()

    base = json.loads((Path(a.run_cn88) / 'hf_geo' / 'ContratoCuenca.json').read_text(encoding='utf-8'))
    tc_min = sum(base['tc']['metodosTc'].values()) / len(base['tc']['metodosTc'])
    tc_h = r(tc_min / 60, 6)
    area = base['cuenca']['area_km2'] if 'area_km2' in base['cuenca'] else base['cuenca']['area']
    cn_c3 = json.loads((Path(a.run_c3) / 'hf_geo' / 'cn.json').read_text(encoding='utf-8'))['cn']['valor_4d']
    dt0, d0 = 5, 3.0  # valores actuales del motor (hf_hydro_cli.cjs:219-220)
    lim_dt = 0.133 * tc_min

    def d_c4(factor, dt):  # D = factor·Tc, redondeada al múltiplo superior de Δt (criterio C4)
        return math.ceil(factor * tc_min / dt) * dt / 60

    configs = {
        'cn88': {'run': a.run_cn88, 'cn': 88.0, 'imp': 15.0,
                 'args': lambda cn=None: ['--cn', repr(cn if cn is not None else 88.0), '--impermeable', '15']},
        'c3': {'run': a.run_c3, 'cn': float(cn_c3), 'imp': 0.0,
               'args': lambda cn=None: (['--cn-json', str(Path(a.run_c3) / 'hf_geo' / 'cn.json'), '--aceptar-cn-provisional']
                                        if cn is None else ['--cn', repr(cn), '--impermeable', '0'])},
    }
    res = {'tc_min': tc_min, 'tc_h_motor': tc_h, 'area_km2': area, 'limite_dt_0133Tc_min': lim_dt,
           'cn_c3_valor_4d': cn_c3, 'escenarios': {}, 'replica': {}, 'hu': {}, 'conversion_arc': {}}

    for key, cfg in configs.items():
        esc = []
        run = lambda nombre, cn=None, amc='II', dur=d0, dt=dt0: esc.append(
            correr_motor(cfg['run'], a.tmp, f'{key}_{nombre}', cfg['args'](cn), amc, dur, dt))
        # D
        run('actual_D180_dt5')
        for f, et in ((0.5, '05Tc'), (1.0, '1Tc'), (2.0, '2Tc')):
            run(f'D{et}_dt5', dur=d_c4(f, dt0))
        # Δt (enteros: hf_hydro_cli.cjs:219 usa parseInt)
        for dt in (1, 12):
            run(f'actual_D180_dt{dt}', dt=dt)
            run(f'D1Tc_dt{dt}', dur=d_c4(1.0, dt), dt=dt)
        # ARC: conversión del motor, Chow (signo correcto) y NEH-630 cap. 10
        cn2 = cfg['cn']
        conv = {'motor_I': motor_I(cn2), 'chow_I': chow_I(cn2), 'neh_I': neh_I(cn2),
                'motor_III': motor_III(cn2), 'neh_III': neh_III(cn2)}
        res['conversion_arc'][key] = {'cn_II': cn2, **conv}
        for etD, dur in (('D180', d0), ('D1Tc', d_c4(1.0, dt0))):
            run(f'ARCI_motor_{etD}_dt5', amc='I', dur=dur)
            run(f'ARCIII_motor_{etD}_dt5', amc='III', dur=dur)
            run(f'ARCI_chow_{etD}_dt5', cn=conv['chow_I'], dur=dur)
            run(f'ARCI_neh_{etD}_dt5', cn=conv['neh_I'], dur=dur)
            run(f'ARCIII_neh_{etD}_dt5', cn=conv['neh_III'], dur=dur)
            if etD == 'D1Tc':
                run(f'ARCII_{etD}_dt5', dur=dur)
        res['escenarios'][key] = esc

        # Réplica: validar contra el motor y medir la forma del HU
        comp = cargar_idf(Path(cfg['run']) / 'hf_geo' / 'pesos_idf.json')
        cn_ef = esc[0]['cnEfectivo']
        rep = []
        for etD, dur in (('D180', d0), ('D1Tc', d_c4(1.0, dt0))):
            motor = next(e for e in esc if e['escenario'] == (f'{key}_actual_D180_dt5' if etD == 'D180' else f'{key}_D1Tc_dt5'))
            for tr in TRS:
                q_m, _ = replica(comp, area, tc_h, cn_ef, tr, dur, dt0, 'motor')
                q_n, _ = replica(comp, area, tc_h, cn_ef, tr, dur, dt0, 'neh')
                rep.append({'D': etD, 'Tr': tr, 'Qp_motor': motor['Qp'][str(tr) if tr != int(tr) else str(int(tr))],
                            'Qp_replica_hu_motor': q_m, 'Qp_replica_hu_neh_16_1': round(q_n, 4)})
        res['replica'][key] = rep

        # Δt: separar el efecto del hietograma (bloques) del de tp = Δt/2 + 0,6·Tc (tp fijo en el de Δt = 5 min)
        tp5 = 0.5 * dt0 / 60 + 0.6 * tc_h
        dec = []
        for etD, fD in (('D180', None), ('D1Tc', 1.0)):
            for dt in (1, 5, 12):
                dur = d0 if fD is None else d_c4(fD, dt)
                for tr in (2.33, 100):
                    q_tot, _ = replica(comp, area, tc_h, cn_ef, tr, dur, dt)
                    q_hiet, _ = replica(comp, area, tc_h, cn_ef, tr, dur, dt, tp_fijo_h=tp5)
                    dec.append({'D': etD, 'D_min': round(dur * 60, 2), 'dt': dt, 'Tr': tr,
                                'Qp_motor': q_tot, 'Qp_tp_fijo_dt5': q_hiet})
        res.setdefault('descomposicion_dt', {})[key] = dec

        # Regla C4: máximo de Qp(0,5·Tc, Tc, 2·Tc) frente a Qp(Tc), por Tr
        regla = []
        g = {e['escenario'].split('_', 1)[1]: e for e in esc}
        for tr in TRS:
            k = str(tr) if tr != int(tr) else str(int(tr))
            q = {f: g[f'D{f}_dt5']['Qp'][k] for f in ('05Tc', '1Tc', '2Tc')}
            mx = max(q.values())
            regla.append({'Tr': tr, **q, 'max_sobre_Tc_pct': round((mx / q['1Tc'] - 1) * 100, 2),
                          'advertencia_5pct': (mx / q['1Tc'] - 1) > 0.05})
        res.setdefault('regla_c4_5pct', {})[key] = regla

    for dt in (1, 5, 12):
        _, m = hu_motor(area, tc_h, dt)
        _, n = hu_neh(area, tc_h, dt)
        res['hu'][f'dt{dt}'] = {'motor': m, 'neh_16_1': n}
    # Forma: motor frente a la tabla 16-1
    res['hu']['forma'] = [{'t_tp': x, 'neh_16_1': y,
                           'motor': round(x ** 2.208 if x <= 1 else math.exp(-1.3 * (x - 1)), 4)}
                          for x, y in NEH_HU if x in (0.3, 0.5, 0.7, 0.9, 1.0, 1.2, 1.5, 2.0, 2.6, 3.0, 4.0, 5.0)]

    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(res, indent=2, ensure_ascii=False)
    for ruta, alias in ((a.run_c3, '<run_c3>'), (a.run_cn88, '<run_cn88>'), (a.tmp, '<tmp>')):
        texto = texto.replace(json.dumps(str(Path(ruta)))[1:-1], alias)  # sin rutas locales en la salida versionable
    Path(a.salida).write_text(texto, encoding='utf-8')
    print(f'Tc = {tc_min:.3f} min · 0,133·Tc = {lim_dt:.2f} min · área {area} km²')
    for key in configs:
        for e in res['escenarios'][key]:
            print(f"{e['escenario']:<34} D={e['duracion_min']:>7.2f} dt={e['dt_min']:>2} CNef={e['cnEfectivo']:>5} "
                  f"Q2.33={e['Qp']['2.33']:>8.2f} Q100={e['Qp']['100']:>8.2f}")
        for x in res['replica'][key]:
            print(f"  réplica {key} {x['D']} Tr={x['Tr']}: motor {x['Qp_motor']} · réplica {x['Qp_replica_hu_motor']} "
                  f"· HU 16-1 {x['Qp_replica_hu_neh_16_1']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
