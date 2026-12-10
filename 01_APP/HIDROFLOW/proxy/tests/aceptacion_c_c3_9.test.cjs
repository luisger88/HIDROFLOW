/**
 * Pruebas R4-C3-9: condición (c) con los criterios de aceptación de la decisión 44 (node:test, sin dependencias).
 *
 *   node --test proxy/tests/aceptacion_c_c3_9.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * El motor (cn_origen.cjs) calcula (c) con HF_CN_CONDICIONES_D31.json v2.1: eventos independientes (2·Tc o retorno
 * a flujo base), ≥ 2 con Qp ≥ Q2,33 de diseño, simulación con lluvia observada y ARC antecedente calculada,
 * |sesgo medio| ≤ 25 % con IC 90 % que contenga 0 y ≥ 2/3 de eventos con |error| ≤ 30 % en toda la banda de la
 * curva nivel-caudal. Los números se comprueban contra una referencia escrita aquí y contra hf_geo (Python).
 */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

const REPO = path.resolve(__dirname, '..', '..', '..', '..');
const TOOLBOX = path.join(REPO, '07_TOOLBOX');
const DATOS = path.join(TOOLBOX, 'datos_gobernados');
const { evaluarC, evaluarAceptacionC, tStudent } = require('../cn_origen.cjs');

const cond = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_CN_CONDICIONES_D31.json'), 'utf-8'));
const KA = cond.condiciones.find((c) => c.id === 'c').criterios.criterios_aceptacion;
const TC = 96.298;              // D de diseño = Tc de La Iguana (R4-C4-3)
const Q233 = 32.7;              // Q2,33 de diseño, ARC II
// (Qobs, Qsim) en m³/s: errores +5, −5, +10, −8, +3 y 0 %; dos con Qobs ≥ 32,7. Banda ±10 %.
const PARES = [[40.0, 42.0], [20.0, 19.0], [55.0, 60.5], [12.5, 11.5], [25.0, 25.75], [18.0, 18.0]];

function evento(i, qobs, qsim, extra = {}, banda = 0.10) {
  const q = Math.round(qobs * 1000);
  const mm = String(i + 1).padStart(2, '0');
  return {
    id: `E${i}`, cuenca_sha256: 'a'.repeat(64), inicio: `2025-${mm}-10T14:00`, fin: `2025-${mm}-10T20:00`,
    qp_observado_milesimas_m3s: q, qp_observado_min_milesimas_m3s: Math.round(q * (1 - banda)),
    qp_observado_max_milesimas_m3s: Math.round(q * (1 + banda)),
    simulacion: { qp_simulado_milesimas_m3s: Math.round(qsim * 1000), lluvia_origen: 'observada', arc_origen: 'calculada',
      arc_antecedente: 'II', archivo: 'sim.json', sha256: 'd'.repeat(64) },
    ...extra,
  };
}
const eventos = (pares = PARES, banda = 0.10) => pares.map(([o, s], i) => evento(i, o, s, {}, banda));

function tormenta() {
  const porTr = (f) => [2.33, 5, 10, 25, 50, 100].map((t) => ({ Tr: t, Qp_m3s: t === 2.33 ? Q233 * f : 100 * f }));
  return { duracion_min: TC, arc: { sensibilidad: [{ arc: 'I', por_tr: porTr(0.2) }, { arc: 'II', por_tr: porTr(1) },
    { arc: 'III', por_tr: porTr(2.2) }] } };
}

/** Referencia independiente de la decisión 44 (no importa cn_origen). */
function referencia(pares, t, banda = 0.10) {
  const n = pares.length;
  const e = pares.map(([o, s]) => (s - o) / o);
  const lo = pares.map(([o, s]) => (s - o * (1 + banda)) / (o * (1 + banda)));
  const hi = pares.map(([o, s]) => (s - o * (1 - banda)) / (o * (1 - banda)));
  const m = e.reduce((a, b) => a + b, 0) / n;
  const s = Math.sqrt(e.reduce((a, x) => a + (x - m) ** 2, 0) / (n - 1));
  const u = lo.reduce((a, l, i) => a + (hi[i] - l) / 2, 0) / n;
  const semi = Math.sqrt((t * s / Math.sqrt(n)) ** 2 + u ** 2);
  return { m, s, u, ic: [m - semi, m + semi] };
}

test('los criterios de la decisión 44 están en el archivo gobernado v2.1 (sin resultados declarados)', () => {
  assert.equal(cond.version, '2.1');
  assert.equal(KA.decision, 44);
  assert.deepEqual([KA.eventos_min, KA.eventos_min_sobre_q_umbral, KA.sesgo_max_pct, KA.nivel_confianza_pct,
    KA.error_evento_max_pct], [5, 2, 25, 90, 30]);
  assert.deepEqual(KA.fraccion_min_eventos, { numerador: 2, denominador: 3 });
  assert.equal(KA.separacion.factor_tc, 2);
  for (const k of ['estado', 'cumple', 'resultado', 'fecha']) assert.ok(!(k in KA), k);
});

test('eventos completos que cumplen: cumplida, con las métricas de la referencia', () => {
  const r = evaluarC(KA, eventos(), { estado: 'cumplida' }, tormenta());
  assert.equal(r.estado, 'cumplida');
  const met = r.aceptacion.metricas;
  assert.equal(met.n_eventos_independientes, 6);
  assert.equal(met.n_sobre_q_umbral, 2);
  assert.equal(met.t, 2.015);
  const ref = referencia(PARES, 2.015);
  assert.ok(Math.abs(met.sesgo_medio - ref.m) < 1e-6 && Math.abs(met.desviacion - ref.s) < 1e-6);
  assert.ok(Math.abs(met.semiancho_curva - ref.u) < 1e-6);
  assert.ok(Math.abs(met.ic[0] - ref.ic[0]) < 1e-6 && Math.abs(met.ic[1] - ref.ic[1]) < 1e-6);
  assert.ok(met.ic[0] < 0 && met.ic[1] > 0);
});

test('sin eventos, sin (b) o con eventos incompletos: pendiente con el motivo calculado', () => {
  assert.equal(evaluarC(KA, [], { estado: 'cumplida' }, tormenta()).motivo, 'pendiente: sin eventos registrados');
  assert.match(evaluarC(KA, eventos(), { estado: 'pendiente' }, null).motivo, /falta la evidencia de \(b\)/);
  const ev = eventos();
  delete ev[0].simulacion;
  ev[1].simulacion.arc_origen = 'supuesta';
  const r = evaluarC(KA, ev, { estado: 'cumplida' }, tormenta());
  assert.equal(r.estado, 'pendiente');
  assert.match(r.motivo, /E0: falta simulación del motor/);
  assert.match(r.motivo, /E1: falta ARC antecedente calculada/);
});

test('independencia: < 2·Tc no cuenta; el retorno a flujo base se comprueba con los caudales', () => {
  const ev = eventos();
  ev[1].inicio = '2025-01-10T22:00'; ev[1].fin = '2025-01-10T22:30';
  ev[2].inicio = '2025-01-10T23:00'; ev[2].fin = '2025-01-11T01:00';
  let r = evaluarAceptacionC(KA, ev, Q233, TC);
  assert.deepEqual(r.metricas.no_independientes, ['E1', 'E2']);
  assert.ok(r.fallos.includes('4 eventos independientes < 5'));
  ev[1].inicio = '2025-01-10T23:13'; ev[1].fin = '2025-01-10T23:40';          // 193 min ≥ 192,596
  assert.deepEqual(evaluarAceptacionC(KA, ev, Q233, TC).metricas.no_independientes, ['E2']);
  ev[2].separacion = { criterio: 'flujo_base', q_inicio_milesimas_m3s: 900, q_base_previo_milesimas_m3s: 950 };
  r = evaluarAceptacionC(KA, ev, Q233, TC);
  assert.deepEqual(r.metricas.no_independientes, ['E1']);
  assert.equal(r.cumple, true);
});

test('umbrales: sesgo, IC sin 0, fracción de eventos y eventos sobre Q2,33', () => {
  const r = evaluarAceptacionC(KA, eventos(PARES.map(([o]) => [o, o * 1.4])), Q233, TC);
  assert.equal(r.cumple, false);
  assert.ok(r.fallos.some((f) => f.startsWith('|sesgo medio| 40.0 % > 25 %')));
  assert.ok(r.fallos.some((f) => f.includes('no contiene 0')));
  assert.ok(r.fallos.some((f) => f.startsWith('0/6 eventos')));
  const bajos = evaluarAceptacionC(KA, eventos(PARES.map(([o, s]) => [o / 2, s / 2])), Q233, TC);
  assert.ok(bajos.fallos.some((f) => f.startsWith('0 eventos con Qp ≥ Q2.33')));
});

test('la banda de la curva nivel-caudal entra en el error del evento y en el IC', () => {
  const pares = PARES.map(([o], i) => [o, i < 3 ? o * 1.25 : o * 0.8]);
  const sin = evaluarAceptacionC(KA, eventos(pares, 0), Q233, TC);
  const con = evaluarAceptacionC(KA, eventos(pares, 0.10), Q233, TC);
  assert.equal(sin.metricas.n_dentro_umbral, 6);
  assert.equal(con.metricas.n_dentro_umbral, 3);
  assert.ok(Math.abs(con.eventos[0].error_peor_caso - (1.25 / 0.9 - 1)) < 1e-12);
  assert.ok(con.metricas.ic[1] - con.metricas.ic[0] > sin.metricas.ic[1] - sin.metricas.ic[0]);
});

test('t de Student: tabla gobernada hasta 30 gl y Cornish-Fisher después', () => {
  assert.equal(tStudent(KA, 1), 6.314);
  assert.equal(tStudent(KA, 30), 1.697);
  assert.ok(Math.abs(tStudent(KA, 31) - 1.6955) < 5e-4);
  assert.throws(() => tStudent(KA, 0));
});

test('mismo resultado que hf_geo.condiciones_d31 (Python) en los cuatro casos', () => {
  const casos = {
    cumple: eventos(),
    sesgo: eventos(PARES.map(([o]) => [o, o * 1.4])),
    banda: eventos(PARES.map(([o], i) => [o, i < 3 ? o * 1.25 : o * 0.8])),
    independencia: (() => {
      const ev = eventos();
      ev[1].inicio = '2025-01-10T22:00'; ev[1].fin = '2025-01-10T22:30';
      return ev;
    })(),
  };
  const py = [
    'import json, sys',
    'from hf_geo import condiciones_d31 as cd',
    'ka = cd.criterio(cd.cargar(), "c")["criterios_aceptacion"]',
    'casos = json.load(sys.stdin)',
    `out = {k: cd.evaluar_aceptacion_c(ka, v, ${Q233}, ${TC}) for k, v in casos.items()}`,
    'print(json.dumps(out))',
  ].join('\n');
  const r = spawnSync('python', ['-c', py], { cwd: TOOLBOX, input: JSON.stringify(casos), encoding: 'utf-8' });
  assert.equal(r.status, 0, r.stderr);
  const esperado = JSON.parse(r.stdout);
  for (const [k, ev] of Object.entries(casos)) {
    const js = evaluarAceptacionC(KA, ev, Q233, TC);
    const p = esperado[k];
    assert.equal(js.cumple, p.cumple, k);
    assert.deepEqual(js.fallos, p.fallos, k);
    for (const m of ['n_eventos_independientes', 'n_sobre_q_umbral', 'n_dentro_umbral', 't']) {
      assert.equal(js.metricas[m], p.metricas[m], `${k}.${m}`);
    }
    for (const m of ['sesgo_medio', 'desviacion', 'semiancho_curva']) {
      assert.ok(Math.abs(js.metricas[m] - p.metricas[m]) < 1e-12, `${k}.${m}`);
    }
    assert.deepEqual(js.metricas.no_independientes, p.metricas.no_independientes, k);
  }
});
