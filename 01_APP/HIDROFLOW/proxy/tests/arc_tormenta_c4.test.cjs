/**
 * Pruebas R4-C4-1 (node:test, sin dependencias): conversión ARC (decisión 33), D = Tc (34),
 * Δt por convergencia (35), ARC II de diseño (37) y parámetros explícitos --duracion-min / --dt.
 *
 *   node --test proxy/tests/arc_tormenta_c4.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * Los valores "del PDF" son los de NEH-630 cap. 10 (210-VI-NEH, julio 2004), tabla 10-1, página
 * impresa 10-6, leídos del documento (D:\HidroFlow\01_DEM_HIDRO\NORMAS_NRCS_NEH630, SHA-256 e12fd20d…).
 */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const PROXY = path.resolve(__dirname, '..');
const APP = path.resolve(PROXY, '..');
const REPO = path.resolve(APP, '..', '..');
const CLI = path.join(PROXY, 'hf_hydro_cli.cjs');
const DATOS = path.join(REPO, '07_TOOLBOX', 'datos_gobernados');
const PARAMETROS = path.join(REPO, 'docs', 'hidrologia', 'R4_C3', 'salidas', 'parametros_IGUANA.json');
const tormenta = require('../tormenta_c4.cjs');
const { verificarTablaARC, sha256Contenido, ARCGobernadoError } = require('../arc_gobernado.cjs');

const arcMod = () => import('file://' + path.join(APP, 'src', 'dominio', 'arcNeh630.js'));
const engineMod = () => import('file://' + path.join(APP, 'src', 'services', 'hidroEngine.js'));

// CN II → [ARC I, ARC III] leídos de la tabla 10-1 (columnas 1, 2 y 3).
const PDF_T10_1 = {
  0: [0, 0], 5: [2, 13], 10: [4, 22], 25: [12, 43], 30: [15, 50], 40: [22, 60], 50: [31, 70], 51: [31, 70],
  60: [40, 78], 61: [41, 78], 69: [50, 84], 70: [51, 85], 74: [55, 88], 75: [57, 88], 80: [63, 91],
  88: [75, 95], 89: [76, 96], 90: [78, 96], 95: [87, 98], 98: [94, 99], 99: [97, 100], 100: [100, 100],
};

// ── Tabla ARC ─────────────────────────────────────────────────────────────────
test('tabla ARC: valores de la tabla 10-1 del PDF (varios CN) y ejemplo 10-2', async () => {
  const m = await arcMod();
  for (const [cn, [i, iii]] of Object.entries(PDF_T10_1)) {
    assert.equal(m.convertirCNPorARC(Number(cn), 'I'), i, `CN ${cn} ARC I`);
    assert.equal(m.convertirCNPorARC(Number(cn), 'III'), iii, `CN ${cn} ARC III`);
  }
  // Ejemplo 10-2 (NEH-630 cap. 10): CN 74 → ARC I 55, ARC III 88.
  assert.equal(m.convertirCNPorARC(74, 'I'), 55);
  assert.equal(m.convertirCNPorARC(74, 'III'), 88);
  // Columna 1 completa: 100…30 de 1 en 1 y 25…0 de 5 en 5.
  const col1 = m.TABLA_ARC_NEH630.map((f) => f[0]);
  const esperado = [0, 5, 10, 15, 20, 25, ...Array.from({ length: 71 }, (_, k) => 30 + k)];
  assert.deepEqual(col1, esperado);
  // Monótona en las tres columnas.
  for (let k = 1; k < m.TABLA_ARC_NEH630.length; k++) {
    for (const c of [1, 2]) assert.ok(m.TABLA_ARC_NEH630[k][c] >= m.TABLA_ARC_NEH630[k - 1][c]);
  }
});

test('tabla ARC: el módulo es copia literal del dato gobernado (sha256_contenido y filas)', async () => {
  const m = await arcMod();
  const r = verificarTablaARC(m);
  assert.equal(r.sha256_contenido, m.ARC_NEH630_SHA256_CONTENIDO);
  assert.equal(r.filas, 77);
  const doc = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_ARC_NEH630_T10_1.json'), 'utf-8'));
  assert.equal(doc.fuente.sha256, m.ARC_NEH630_FUENTE.pdf_sha256);
  assert.equal(doc.fuente.pagina_impresa, '10-6');
  assert.equal(doc.fuente.pagina_pdf, 12);
  assert.equal(doc.fuente.edicion, '210-VI-NEH, July 2004');
  assert.equal(doc.decision.numero, 33);
});

test('tabla ARC: dato gobernado alterado → error (sin regenerar hash y con hash regenerado)', async () => {
  const m = await arcMod();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_1_arc_'));
  const doc = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_ARC_NEH630_T10_1.json'), 'utf-8'));
  doc.tabla.find((f) => f[0] === 88)[1] = 76;    // fila CN 88 (ARC I 75 en el PDF) cambiada
  const ruta = path.join(dir, 'HF_ARC_NEH630_T10_1.json');
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => verificarTablaARC(m, ruta), /sha256_contenido no coincide/);
  doc.sha256_contenido = sha256Contenido(doc);
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => verificarTablaARC(m, ruta), (e) => e instanceof ARCGobernadoError && /distinto del declarado/.test(e.message));
});

test('interpolación lineal entre filas adyacentes', async () => {
  const m = await arcMod();
  const cerca = (a, b) => assert.ok(Math.abs(a - b) < 1e-12, `${a} ≠ ${b}`);
  cerca(m.convertirCNPorARC(88.5, 'I'), 75.5);          // 88 → 75, 89 → 76
  cerca(m.convertirCNPorARC(88.5, 'III'), 95.5);        // 88 → 95, 89 → 96
  cerca(m.convertirCNPorARC(69.1476, 'I'), 50.1476);    // 69 → 50, 70 → 51
  cerca(m.convertirCNPorARC(69.1476, 'III'), 84.1476);  // 69 → 84, 70 → 85
  cerca(m.convertirCNPorARC(27.5, 'I'), 13.5);          // 25 → 12, 30 → 15 (paso de 5)
  cerca(m.convertirCNPorARC(27.5, 'III'), 46.5);        // 25 → 43, 30 → 50
  cerca(m.convertirCNPorARC(50.25, 'I'), 31);           // 50 y 51 → 31
  for (const bad of [-0.1, 100.1, NaN, Infinity, null, '', true]) {
    assert.throws(() => m.convertirCNPorARC(bad, 'I'), m.ARCError);
  }
  assert.throws(() => m.convertirCNPorARC(80, 'IV'), /ARC inválida/);
});

test('ARC II sin conversión; motor y app usan la misma implementación', async () => {
  const m = await arcMod();
  const e = await engineMod();
  for (const cn of [30, 69.1476, 88, 88.123, 98]) assert.equal(m.convertirCNPorARC(cn, 'II'), cn);
  // Diseño (ARC II): mismo CN efectivo que antes de R4-C4-1 (huella de control).
  assert.equal(e.calcCNdinamico({ amcActual: 'II', porcentajeImpermeable: 15, cnBase: 88 }), 89.5);
  assert.equal(e.calcCNdinamico({ amcActual: 'II', cnBase: 69.1476, origenCN: e.ORIGEN_CN_C3 }), 69.1);
  // ARC I ya no da 24,5 con CN 88 (signo invertido de la fórmula anterior).
  assert.equal(e.cnIIaCNI(88), 75);
  assert.equal(e.cnIIaCNIII(88), 95);
  assert.equal(e.calcCNdinamico({ amcActual: 'I', porcentajeImpermeable: 15, cnBase: 88 }), 78.5); // 0,85·75 + 0,15·98
  assert.equal(e.calcCNdinamico({ amcActual: 'III', cnBase: 69.1476, origenCN: e.ORIGEN_CN_C3 }), 84.1);
  // La app (scsCn.ts) llama a la misma función: no queda otra fórmula en el código.
  const ts = fs.readFileSync(path.join(APP, 'src', 'dominio', 'scsCn.ts'), 'utf-8');
  assert.match(ts, /import \{ convertirCNPorARC \} from "\.\/arcNeh630\.js"/);
  assert.match(ts, /return convertirCNPorARC\(CN2, AMC\)/);
  assert.doesNotMatch(ts, /2\.281|0\.427/);
  const js = fs.readFileSync(path.join(APP, 'src', 'services', 'hidroEngine.js'), 'utf-8');
  assert.doesNotMatch(js, /0\.058|4\.2 \* cnII|23 \* cnII/);
});

test('app (scsCn.ts) convierte igual que el motor', async (t) => {
  let s;
  try {
    s = await import('file://' + path.join(APP, 'src', 'dominio', 'scsCn.ts'));
  } catch (err) {
    t.skip(`este Node no carga .ts (${err.code ?? err.message})`);
    return;
  }
  for (const [amc, cn] of [['I', 75], ['II', 88], ['III', 95]]) {
    const r = s.scsCN({ precipitacion: [10, 20], CN: 88, AMC: amc, pctImpermeable: 0 });
    assert.ok(Math.abs(r.S - (25400 / cn - 254)) < 1e-9, `AMC ${amc}`);
  }
});

// ── Δt y D (funciones puras) ──────────────────────────────────────────────────
test('Δt0 = 0,133·Tc ajustado para que D sea múltiplo de Δt', () => {
  const { dt0, n, cota } = tormenta.dtInicial(96.298, 96.298);
  assert.equal(n, 8);                                   // ceil(1/0,133) = 8
  assert.ok(dt0 <= cota);
  assert.ok(tormenta.esMultiplo(96.298, dt0));
  const r = tormenta.dtInicial(120, 96.298);            // D distinta de Tc
  assert.equal(r.n, Math.ceil(120 / (0.133 * 96.298)));
  assert.ok(tormenta.esMultiplo(120, r.dt0) && r.dt0 <= r.cota);
  assert.equal(tormenta.redondearAMultiplo(96.298, 5), 100);
  assert.equal(tormenta.redondearAMultiplo(48.149, 5), 50);
  assert.equal(tormenta.redondearAMultiplo(192.596, 5), 195);
  assert.ok(!tormenta.esMultiplo(97, 5));
});

test('convergencia de Δt: caso que converge (D múltiplo de Δt en cada paso)', () => {
  const tc = 96.298;
  const llamadas = [];
  const r = tormenta.resolverTormenta({
    tcMin: tc, qp100: (d, dt) => { llamadas.push([d, dt]); return 100 + dt; },
  });
  // 112,04 → 106,02 (5,4 %) → 103,01 (2,9 %) → 101,50 (1,5 %) → 100,75 (0,74 % ≤ 1 %)
  assert.equal(r.duracion_min, tc);
  assert.equal(r.duracion_origen, 'tc');
  assert.equal(r.dt_origen, 'convergencia');
  assert.equal(r.convergencia.convergio, true);
  assert.equal(r.convergencia.historial.length, 5);
  assert.ok(Math.abs(r.dt_min - tc / 128) < 1e-12);
  assert.equal(r.n_bloques, 128);
  for (const h of r.convergencia.historial) assert.ok(tormenta.esMultiplo(tc, h.dt_min));
  const rels = r.convergencia.historial.slice(1).map((h) => h.cambio_rel);
  assert.ok(rels.slice(0, -1).every((x) => x > 0.01) && rels[rels.length - 1] <= 0.01);
  assert.ok(llamadas.every(([d]) => d === tc));
  assert.equal(r.dt_le_0133tc, true);
  assert.deepEqual(r.advertencias, []);
});

test('convergencia de Δt: caso que llega al mínimo → convergio false y advertencia', () => {
  const r = tormenta.resolverTormenta({ tcMin: 96.298, qp100: (d, dt) => 100 + 1000 * dt, dtMinimo: 1 });
  assert.equal(r.convergencia.convergio, false);
  assert.ok(r.dt_min >= 1 && r.dt_min / 2 < 1);
  assert.match(r.convergencia.motivo, /por debajo del Δt mínimo 1 min/);
  assert.match(r.advertencias[0], /Δt no convergió/);
  // Con el mínimo declarado por defecto (0,1 min) también se detiene.
  const r2 = tormenta.resolverTormenta({ tcMin: 10, qp100: (d, dt) => 1 / dt });
  assert.equal(r2.convergencia.convergio, false);
  assert.ok(r2.dt_min >= tormenta.DT_MINIMO_MIN && r2.dt_min / 2 < tormenta.DT_MINIMO_MIN);
});

test('parámetros explícitos: D y Δt del usuario sin convergencia; D no múltiplo → error', () => {
  const sinLlamar = () => { throw new Error('no debe calcular convergencia'); };
  const r = tormenta.resolverTormenta({ tcMin: 96.298, duracionMin: '180', dtMin: '5', qp100: sinLlamar });
  assert.equal(r.duracion_min, 180);
  assert.equal(r.dt_min, 5);
  assert.equal(r.duracion_origen, 'usuario');
  assert.equal(r.dt_origen, 'usuario');
  assert.equal(r.convergencia, null);
  assert.equal(r.n_bloques, 36);
  // Δt fraccionario admitido (antes parseInt truncaba).
  assert.equal(tormenta.resolverTormenta({ tcMin: 96.298, duracionMin: 100, dtMin: 2.5, qp100: sinLlamar }).dt_min, 2.5);
  assert.throws(() => tormenta.resolverTormenta({ tcMin: 96.298, duracionMin: 97, dtMin: 5, qp100: sinLlamar }),
    /no es múltiplo de Δt/);
  for (const bad of ['0', '-5', 'x', '']) {
    assert.throws(() => tormenta.resolverTormenta({ tcMin: 96.298, dtMin: bad, qp100: sinLlamar }), tormenta.TormentaError);
  }
  // Solo Δt: D = Tc redondeada al múltiplo superior de Δt.
  const s = tormenta.resolverTormenta({ tcMin: 96.298, dtMin: 5, qp100: sinLlamar });
  assert.equal(s.duracion_min, 100);
  assert.equal(s.duracion_origen, 'tc_redondeada_al_multiplo_de_dt');
  // Solo D: Δt por convergencia sobre esa D.
  const d = tormenta.resolverTormenta({ tcMin: 96.298, duracionMin: 120, qp100: (D, dt) => 100 + dt * 0 });
  assert.equal(d.duracion_origen, 'usuario');
  assert.equal(d.dt_origen, 'convergencia');
  assert.ok(tormenta.esMultiplo(120, d.dt_min));
  // Δt > 0,133·Tc impuesto → advertencia registrada, no error.
  const w = tormenta.resolverTormenta({ tcMin: 96.298, duracionMin: 180, dtMin: 15, qp100: sinLlamar });
  assert.equal(w.dt_le_0133tc, false);
  assert.match(w.advertencias[0], /supera 0,133·Tc/);
});

test('sensibilidad 0,5/1/2·Tc: advertencia solo si el máximo supera en más de 5 % a D = Tc', () => {
  const base = { tcMin: 96.298, dtMin: 96.298 / 8, trs: [2.33, 100], rangoIdfMin: [15, 360] };
  const sin = tormenta.sensibilidadDuracion({ ...base, qp: (d, Tr) => (d < 60 ? 104 : 100) * Tr });
  assert.deepEqual(sin.advertencias, []);
  assert.deepEqual(sin.escenarios.map((e) => e.duracion_min), [96.298 / 2, 96.298, 96.298 * 2]);
  const con = tormenta.sensibilidadDuracion({ ...base, qp: (d, Tr) => (d < 60 ? 106 : 100) * Tr });
  assert.equal(con.por_tr.filter((r) => r.advertencia).length, 2);
  assert.equal(con.por_tr[0].factor_max, 0.5);
  assert.match(con.advertencias[0], /D = 0.5·Tc supera en 6.00 %/);
  const fuera = tormenta.sensibilidadDuracion({ ...base, tcMin: 20, dtMin: 2.5, qp: () => 1 });
  assert.equal(fuera.escenarios[0].fuera_rango_idf, true);   // 0,5·20 = 10 min < 15
});

// ── hf_hydro_cli (integración) ────────────────────────────────────────────────
function caso() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_1_'));
  fs.copyFileSync(PARAMETROS, path.join(dir, 'parametros.json'));
  fs.writeFileSync(path.join(dir, 'lcp_div.json'), JSON.stringify({ valor_km: 15.6665 }));
  return dir;
}

function correr(dir, ...extra) {
  const r = spawnSync(process.execPath, [CLI, '--entrada', path.join(dir, 'parametros.json'),
    '--salida', path.join(dir, 'ContratoCuenca.json'), '--estacion', 'SAN CRISTOBAL',
    '--cn', '88', '--impermeable', '15', ...extra], { encoding: 'utf-8', cwd: APP });
  const leer = (n) => (fs.existsSync(path.join(dir, n)) ? JSON.parse(fs.readFileSync(path.join(dir, n), 'utf-8')) : null);
  return { status: r.status, stderr: r.stderr, stdout: r.stdout, contrato: leer('ContratoCuenca.json'), torm: leer('tormenta_diseno.json') };
}

test('CLI: --duracion-min 180 --dt 5 → misma tormenta que antes (3 h, 5 min) y traza "usuario"', () => {
  const r = correr(caso(), '--duracion-min', '180', '--dt', '5');
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.contrato.hidrogramas.duracion_h, 3);
  assert.equal(r.contrato.hidrogramas.dt_min, 5);
  assert.equal(r.torm.duracion_origen, 'usuario');
  assert.equal(r.torm.dt_origen, 'usuario');
  assert.equal(r.torm.convergencia, null);
  assert.equal(r.torm.arc.arc_corrida, 'II');
  assert.equal(r.torm.arc.conversion.id, 'HF_ARC_NEH630_T10_1');
  assert.deepEqual(r.torm.arc.sensibilidad.map((s) => s.cn_efectivo), [78.5, 89.5, 95.5]);
  const ii = r.torm.arc.sensibilidad.find((s) => s.arc === 'II');
  assert.deepEqual(ii.por_tr.map((x) => x.Qp_m3s), r.contrato.hidrogramas.resumen.map((x) => x.Qp_m3s));
  // Sin campos nuevos en ContratoCuenca.hidrogramas (huella).
  assert.deepEqual(Object.keys(r.contrato.hidrogramas), ['distribucion_temporal', 'duracion_h', 'dt_min', 'estacion_idf',
    'criterio_estacion', 'red_idf', 'estaciones_idf', 'fraccion_fuera_dominio', 'advertencias_idf', 'principal', 'resumen']);
  // --duracion (horas, compatibilidad) da lo mismo.
  const h = correr(caso(), '--duracion', '3', '--dt', '5');
  assert.deepEqual(h.contrato.hidrogramas.resumen, r.contrato.hidrogramas.resumen);
});

test('CLI: por defecto D = Tc y Δt convergido, con historial y sensibilidades', () => {
  const r = correr(caso());
  assert.equal(r.status, 0, r.stderr);
  const t = r.torm;
  assert.equal(t.duracion_origen, 'tc');
  assert.equal(t.duracion_min, t.tc_min_usado);
  assert.equal(t.dt_origen, 'convergencia');
  assert.equal(t.convergencia.convergio, true);
  assert.ok(t.d_multiplo_de_dt && t.dt_le_0133tc);
  assert.equal(r.contrato.hidrogramas.dt_min, t.dt_min);
  assert.ok(Math.abs(r.contrato.hidrogramas.duracion_h * 60 - t.duracion_min) < 1e-9);
  const ult = t.convergencia.historial[t.convergencia.historial.length - 1];
  assert.equal(ult.dt_min, t.dt_min);
  assert.equal(ult.qp100_m3s, r.contrato.hidrogramas.resumen.find((x) => x.Tr === 100).Qp_m3s);
  assert.deepEqual(t.sensibilidad_duracion.escenarios.map((e) => e.factor), [0.5, 1, 2]);
  assert.equal(t.sensibilidad_duracion.por_tr.length, 6);
  assert.deepEqual(t.arc.sensibilidad.map((s) => s.arc), ['I', 'II', 'III']);
  assert.ok(t.arc.sensibilidad[0].por_tr.every((x) => x.Qp_m3s > 0));   // ARC I ya no da Qp = 0
});

test('CLI: D no múltiplo de Δt → código 2 que nombra la regla; argumentos inválidos → código 2', () => {
  let r = correr(caso(), '--duracion-min', '97', '--dt', '5');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /ERROR: TORMENTA: D = 97 min no es múltiplo de Δt = 5 min/);
  r = correr(caso(), '--dt', '0');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /ERROR: TORMENTA: --dt debe ser un número positivo/);
  r = correr(caso(), '--duracion-min', '180', '--duracion', '3');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /no ambos/);
});

test('POST /api/caso/ejecutar: duracion y dt inválidos → 400 antes de correr', async (t) => {
  const dem = path.join(process.env.HIDROFLOW_DATA_ROOT || 'D:/HidroFlow/01_DEM_HIDRO', '00_BASE', 'DEM_Copernicus_GLO30_Aburra.tif');
  if (!fs.existsSync(dem)) { t.skip('sin DEM de caso_real_001'); return; }
  const { spawn } = require('child_process');
  const port = 4900 + Math.floor(Math.random() * 400);
  const srv = spawn(process.execPath, [path.join(PROXY, 'express-server.js')],
    { cwd: APP, env: { ...process.env, PORT: String(port) }, stdio: ['ignore', 'pipe', 'pipe'] });
  t.after(() => srv.kill());
  await new Promise((ok, mal) => {
    const tm = setTimeout(() => mal(new Error('el servidor no arrancó')), 20000);
    srv.stdout.on('data', (b) => { if (String(b).includes('SIATA proxy on')) { clearTimeout(tm); ok(); } });
    srv.on('exit', (c) => mal(new Error(`servidor terminó con ${c}`)));
  });
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_1_http_'));
  const casos = [
    [{ duracion: 97, dt: 5 }, 'D_NO_MULTIPLO_DT', /no es múltiplo de Δt/],
    [{ dt: 0 }, 'DT_INVALIDO', /número positivo/],
    [{ duracion: 'x' }, 'DURACION_INVALIDA', /número positivo/],
  ];
  for (const [body, codigo, rx] of casos) {
    const r = await fetch(`http://127.0.0.1:${port}/api/caso/ejecutar`, {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ lon: -75.5852, lat: 6.2624, mdt: dem, out, estacion: 'SAN CRISTOBAL', cn: 88, impermeable: 15, ...body }),
    });
    const j = await r.json();
    assert.equal(r.status, 400, JSON.stringify(body));
    assert.equal(j.codigo, codigo);
    assert.match(j.errors.join(' '), rx);
  }
});

test('CLI: dato gobernado ARC alterado → la corrida falla (HF_DATOS_GOBERNADOS)', () => {
  const datos = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_1_datos_'));
  fs.cpSync(DATOS, datos, { recursive: true });
  const ruta = path.join(datos, 'HF_ARC_NEH630_T10_1.json');
  const doc = JSON.parse(fs.readFileSync(ruta, 'utf-8'));
  doc.tabla[0][2] = 1;
  fs.writeFileSync(ruta, JSON.stringify(doc));
  const dir = caso();
  const r = spawnSync(process.execPath, [CLI, '--entrada', path.join(dir, 'parametros.json'),
    '--salida', path.join(dir, 'ContratoCuenca.json'), '--estacion', 'SAN CRISTOBAL', '--cn', '88',
    '--impermeable', '15', '--duracion-min', '180', '--dt', '5'],
  { encoding: 'utf-8', cwd: APP, env: { ...process.env, HF_DATOS_GOBERNADOS: datos } });
  assert.equal(r.status, 1);
  assert.match(r.stderr, /ERROR: ARC: .*sha256_contenido no coincide/);
});
