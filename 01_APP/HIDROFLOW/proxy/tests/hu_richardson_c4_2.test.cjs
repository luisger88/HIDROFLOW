/**
 * Pruebas R4-C4-2 (node:test, sin dependencias): HU de NEH-630 cap. 16 (decisión 36), métodos
 * explícitos (--hu legado, --hietograma polinomio; la tabla de la decisión 38 está en dist_epm_c4_3), D de diseño fuera del rango de
 * la IDF (39), Δt > 0,133·Tc impuesto (40) y convergencia de Δt por Richardson (43).
 *
 *   node --test proxy/tests/hu_richardson_c4_2.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * Los valores "del PDF" son los de NEH-630 cap. 16 (210-VI-NEH, marzo 2007), tabla 16-1, página impresa
 * 16-4 (página 12 del PDF), y apéndice 16A, páginas 16A-2 y 16A-3, leídos del documento
 * (D:\HidroFlow\01_DEM_HIDRO\NORMAS_NRCS_NEH630, SHA-256 315d67fd…).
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
const { verificarTablaHU, HUGobernadoError } = require('../hu_gobernado.cjs');
const { sha256Contenido } = require('../arc_gobernado.cjs');

const huMod = () => import('file://' + path.join(APP, 'src', 'dominio', 'huNeh630.js'));

// t/Tp → [q/qp, Qa/Q] leídos de la tabla 16-1 del PDF.
const PDF_T16_1 = {
  0: [0, 0], 0.1: [0.030, 0.001], 0.3: [0.190, 0.017], 0.5: [0.470, 0.065], 0.7: [0.820, 0.163],
  0.9: [0.990, 0.300], 1.0: [1.000, 0.375], 1.2: [0.930, 0.522], 1.5: [0.680, 0.705], 1.7: [0.460, 0.790],
  2.0: [0.280, 0.871], 2.2: [0.207, 0.908], 2.6: [0.107, 0.953], 3.0: [0.055, 0.977], 3.6: [0.021, 0.993],
  4.0: [0.011, 0.997], 4.5: [0.005, 0.999], 5.0: [0, 1.000],
};
const cerca = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} ≠ ${b} (tol ${tol})`);

// ── Tabla HU ──────────────────────────────────────────────────────────────────
test('tabla HU: valores de la tabla 16-1 del PDF y columna t/Tp completa', async () => {
  const m = await huMod();
  const porT = new Map(m.TABLA_HU_NEH630.map((f) => [f[0], f]));
  for (const [t, [q, qa]] of Object.entries(PDF_T16_1)) {
    const f = porT.get(Math.round(Number(t) * 1000));
    assert.ok(f, `falta t/Tp = ${t}`);
    assert.equal(f[1], Math.round(q * 1000), `q/qp en t/Tp = ${t}`);
    assert.equal(f[2], Math.round(qa * 1000), `Qa/Q en t/Tp = ${t}`);
    assert.equal(m.ordenadaAdimensional(Number(t)), q);
  }
  assert.deepEqual(m.TABLA_HU_NEH630.map((f) => f[0]),
    [...Array.from({ length: 21 }, (_, k) => 100 * k), ...Array.from({ length: 10 }, (_, k) => 2200 + 200 * k), 4500, 5000]);
  // Interpolación lineal entre filas (0,1 → 0,030; 0,2 → 0,100) y cero fuera de [0, 5].
  cerca(m.ordenadaAdimensional(0.15), 0.065, 1e-12);
  cerca(m.ordenadaAdimensional(4.25), 0.008, 1e-12);
  assert.equal(m.ordenadaAdimensional(5.2), 0);
  assert.equal(m.ordenadaAdimensional(-1), 0);
});

test('tabla HU: el módulo es copia literal del dato gobernado (sha256_contenido, filas, fuente y constantes)', async () => {
  const m = await huMod();
  const r = verificarTablaHU(m);
  assert.equal(r.sha256_contenido, m.HU_NEH630_SHA256_CONTENIDO);
  assert.equal(r.filas, 33);
  const doc = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_HU_NEH630_T16_1.json'), 'utf-8'));
  assert.equal(doc.fuente.sha256, m.HU_NEH630_FUENTE.pdf_sha256);
  assert.equal(doc.fuente.pagina_impresa, '16-4');
  assert.equal(doc.fuente.pagina_pdf, 12);
  assert.equal(doc.fuente.edicion, '210-VI-NEH, March 2007');
  assert.equal(doc.decision.numero, 36);
  assert.equal(doc.ecuaciones.factor_pico.prf, 484);
  assert.equal(doc.ecuaciones.factor_pico.pagina_impresa, '16A-2');
  assert.equal(doc.ecuaciones.tiempo_al_pico.lag_sobre_tc_milesimas, 600);
  assert.equal(doc.ecuaciones.intervalo.dd_sobre_tc_milesimas, 133);
});

test('tabla HU: dato gobernado alterado → error (sin regenerar hash y con hash regenerado)', async () => {
  const m = await huMod();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_2_hu_'));
  const doc = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_HU_NEH630_T16_1.json'), 'utf-8'));
  doc.tabla.find((f) => f[0] === 1000)[1] = 999;    // pico de la tabla cambiado
  const ruta = path.join(dir, 'HF_HU_NEH630_T16_1.json');
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => verificarTablaHU(m, ruta), /sha256_contenido no coincide/);
  doc.sha256_contenido = sha256Contenido(doc);
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => verificarTablaHU(m, ruta), (e) => e instanceof HUGobernadoError && /distinto del declarado/.test(e.message));
});

// ── Área y factor de pico ─────────────────────────────────────────────────────
test('área bajo el HU = 1: la tabla integra 645,33/483,4 (PRF de la tabla, p. 16A-2) y el HU discreto da 1 mm', async () => {
  const m = await huMod();
  const t = m.TABLA_HU_NEH630;
  let area = 0;                                           // ∫ (q/qp) d(t/Tp), trapecios
  for (let i = 1; i < t.length; i++) area += ((t[i][0] - t[i - 1][0]) / 1000) * ((t[i][1] + t[i - 1][1]) / 2000);
  // Área adimensional × K(=PRF/645,33) = 1 (volumen unitario); el documento da PRF 483,4 para la tabla.
  cerca(area * (483.4 / m.FACTOR_CONVERSION_645_33), 1, 0.001, 'área·K de la tabla');
  cerca(m.FACTOR_CONVERSION_645_33 / area, 483.4, 0.5, 'PRF implícito de la tabla');
  // HU discreto: volumen exacto de 1 mm sobre A, con factor de normalización cercano a 1.
  for (const [A, tcH, dt] of [[50.67, 96.298 / 60, 5], [50.67, 96.298 / 60, 0.376], [3.2, 0.4, 2], [120, 3, 12]]) {
    const hu = m.construirHUNeh630(A, tcH, dt);
    const vol = hu.uh.reduce((s, q) => s + q * dt * 60, 0);
    cerca(vol / (A * 1000), 1, 1e-12, `volumen A=${A} Δt=${dt}`);
    cerca(hu.factorNormalizacion, 1, 0.005, `factor de normalización A=${A} Δt=${dt}`);
    assert.equal(hu.uh[0], 0);
    assert.ok(hu.uh.length * dt / 60 >= 5 * hu.tp);         // cubre t/Tp = 0…5
  }
});

test('factor de pico (ec. 16A-6) y Tp = Δt/2 + 0,6·Tc (ec. 16A-7 y 16A-9)', async () => {
  const m = await huMod();
  const A = 50.67, tcH = 96.298 / 60;
  for (const dt of [0.376164, 1.5, 5, 12]) {
    const hu = m.construirHUNeh630(A, tcH, dt);
    cerca(hu.tp, dt / 120 + 0.6 * tcH, 1e-12, 'Tp');
    // qp = 484·A·Q/Tp en SI: (484/645,33)·A·1000/(3600·Tp) m³/s por mm (= 0,20833·A/Tp).
    cerca(hu.qpTeorico, (484 / 645.33) * A * 1000 / (3600 * hu.tp), 1e-9, 'qp teórico');
    cerca(hu.qpTeorico, 0.208333 * A / hu.tp, 1e-3 * hu.qpTeorico, 'qp ≈ 0,2083·A/Tp');
  }
  // Con Δt fino el pico discreto coincide con el teórico (t = Tp cae cerca de una ordenada).
  const fino = m.construirHUNeh630(A, tcH, 0.1);
  cerca(fino.qp / fino.qpTeorico, 1, 0.003, 'pico normalizado / teórico');
  assert.throws(() => m.construirHUNeh630(0, tcH, 5), m.HUError);
  assert.throws(() => m.construirHUNeh630(A, tcH, NaN), m.HUError);
});

// ── Richardson (decisión 43) ──────────────────────────────────────────────────
test('Richardson: orden observado, límite extrapolado y error estimado', () => {
  // q = 100 + 2·Δt²: orden 2 exacto → límite 100.
  const r2 = tormenta.richardson(100 + 2 * 16, 100 + 2 * 4, 100 + 2 * 1);
  cerca(r2.orden_observado, 2, 1e-12);
  cerca(r2.qp_extrapolado, 100, 1e-12);
  cerca(r2.error_estimado, 2, 1e-12);
  assert.equal(r2.orden_determinado, true);
  // Orden 3 observado: se limita a p = 2 (P_MAX_RICHARDSON), error más conservador.
  const r3 = tormenta.richardson(100 + 64, 100 + 8, 100 + 1);
  cerca(r3.orden_observado, 3, 1e-12);
  assert.equal(r3.orden_efectivo, tormenta.P_MAX_RICHARDSON);
  cerca(r3.error_estimado, 7 / 3, 1e-12);
  // Oscilación: orden no determinado; no hay límite extrapolado.
  const osc = tormenta.richardson(100, 104, 101);
  assert.equal(osc.orden_determinado, false);
  assert.equal(osc.qp_extrapolado, null);
  // Divergencia (|d2| > |d1|): orden no determinado.
  assert.equal(tormenta.richardson(100, 101, 103).orden_determinado, false);
  // Constante: error 0.
  assert.equal(tormenta.richardson(5, 5, 5).error_estimado_rel, 0);
});

test('convergencia por Richardson: caso convergente (orden 2) para antes que el criterio entre pasos', () => {
  const tc = 96.298;
  // q = 300 + 0,5·Δt²: con Δt0/4 el error de Richardson es 1,5 % (no converge); con Δt0/8, 0,38 %, cuando
  // la diferencia entre pasos todavía es 1,1 % (el criterio de C4-1 habría seguido refinando).
  const r = tormenta.resolverTormenta({ tcMin: tc, qp100: (d, dt) => 300 + 0.5 * dt * dt });
  const c = r.convergencia;
  assert.equal(c.criterio, 'richardson');
  assert.equal(c.estado, 'convergido');
  assert.equal(c.convergio, true);
  assert.equal(c.historial.length, 4);                    // Δt0 … Δt0/8
  assert.ok(c.historial[2].richardson.error_estimado_rel > 0.01);
  const ult = c.historial[3];
  cerca(ult.richardson.orden_observado, 2, 1e-9);
  cerca(c.qp100_extrapolado_m3s, 300, 1e-9);
  assert.ok(c.error_estimado_rel <= 0.01);
  assert.ok(ult.cambio_rel > 0.01, 'el criterio anterior (cambio entre pasos) aún no habría convergido');
  assert.ok(tormenta.esMultiplo(tc, r.dt_min));
  assert.equal(c.historial[0].richardson, null);
  assert.equal(c.historial[1].richardson, null);
  assert.deepEqual(r.advertencias, []);
});

test('convergencia por Richardson: caso que llega al piso de 0,1 min → no_convergido con el error estimado', () => {
  // q = 100 + 30·Δt^0,1: orden 0,1, convergencia muy lenta → no se alcanza el 1 % antes de 0,1 min.
  const r = tormenta.resolverTormenta({ tcMin: 96.298, qp100: (d, dt) => 100 + 30 * dt ** 0.1 });
  const c = r.convergencia;
  assert.equal(c.estado, 'no_convergido');
  assert.equal(c.convergio, false);
  assert.ok(r.dt_min >= tormenta.DT_MINIMO_MIN && r.dt_min / 2 < tormenta.DT_MINIMO_MIN);
  assert.ok(c.error_estimado_rel > 0.01);
  cerca(c.historial[c.historial.length - 1].richardson.orden_observado, 0.1, 1e-9);
  assert.match(c.motivo, /por debajo del Δt mínimo 0.1 min; error estimado \(Richardson\)/);
  assert.match(r.advertencias[0], /no_convergido.*error estimado \d+\.\d{3} %/);
  // Oscilante: nunca orden determinado → no_convergido aunque las diferencias sean pequeñas.
  let k = 0;
  const osc = tormenta.resolverTormenta({ tcMin: 96.298, qp100: () => 100 + ((k++ % 2) ? 0.1 : -0.1) });
  assert.equal(osc.convergencia.estado, 'no_convergido');
  assert.ok(osc.convergencia.historial.slice(2).every((h) => h.richardson.orden_determinado === false));
});

test('decisiones 39 y 40: D de diseño fuera de rango → advertencia fuerte; Δt > 0,133·Tc → advertencia', () => {
  assert.equal(tormenta.advertenciaDisenoFueraRango(180, [15, 360], 'usuario'), null);
  const a = tormenta.advertenciaDisenoFueraRango(12, [15, 360], 'tc');
  assert.equal(a.codigo, 'D_DISENO_FUERA_RANGO_IDF');
  assert.equal(a.nivel, 'fuerte');
  assert.match(a.mensaje, /^ADVERTENCIA FUERTE \(decisión 39\)/);
  const s = tormenta.sensibilidadDuracion({ tcMin: 20, dtMin: 2.5, trs: [100], rangoIdfMin: [15, 360], qp: () => 1 });
  assert.equal(s.escenarios[0].resultado, 'extrapolado_fuera_rango_idf');
  assert.equal(s.escenarios[0].qp_m3s[0].extrapolado, true);
  assert.equal(s.escenarios[1].resultado, 'dentro_rango_idf');
  assert.match(s.advertencias.join(' '), /extrapolado y marcado \(decisión 39\)/);
  const w = tormenta.resolverTormenta({ tcMin: 96.298, duracionMin: 180, dtMin: 15, qp100: () => 0 });
  assert.equal(w.dt_le_0133tc, false);
  assert.match(w.advertencias[0], /advertencia, no error \(decisión 40\)/);
});

// ── hf_hydro_cli (integración): métodos explícitos ────────────────────────────
function caso() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_2_'));
  fs.copyFileSync(PARAMETROS, path.join(dir, 'parametros.json'));
  fs.writeFileSync(path.join(dir, 'lcp_div.json'), JSON.stringify({ valor_km: 15.6665 }));
  return dir;
}

function correr(dir, ...extra) {
  const r = spawnSync(process.execPath, [CLI, '--entrada', path.join(dir, 'parametros.json'),
    '--salida', path.join(dir, 'ContratoCuenca.json'), '--estacion', 'SAN CRISTOBAL',
    '--cn', '88', '--impermeable', '15', '--amc', 'II', ...extra], { encoding: 'utf-8', cwd: APP });
  const leer = (n) => (fs.existsSync(path.join(dir, n)) ? JSON.parse(fs.readFileSync(path.join(dir, n), 'utf-8')) : null);
  return { status: r.status, stderr: r.stderr, stdout: r.stdout, contrato: leer('ContratoCuenca.json'), torm: leer('tormenta_diseno.json') };
}

const Q_CONTROL = [136.906781, 169.884093, 197.662301, 233.493151, 260.762517, 288.16849];

test('CLI: --hu legado --hietograma polinomio --duracion-min 180 --dt 5 → Q de la huella de control y contrato sin campos nuevos', () => {
  const r = correr(caso(), '--duracion-min', '180', '--dt', '5', '--hu', 'legado', '--hietograma', 'polinomio');
  assert.equal(r.status, 0, r.stderr);
  assert.deepEqual(r.contrato.hidrogramas.resumen.map((x) => x.Qp_m3s), Q_CONTROL);
  assert.ok(r.contrato.hidrogramas.resumen.every((x) => x.metodo_hu === 'SCS'));
  assert.deepEqual(Object.keys(r.contrato.hidrogramas), ['distribucion_temporal', 'duracion_h', 'dt_min', 'estacion_idf',
    'criterio_estacion', 'red_idf', 'estaciones_idf', 'fraccion_fuera_dominio', 'advertencias_idf', 'principal', 'resumen']);
  assert.equal(r.torm.hidrograma_unitario.metodo, 'legado');
  assert.equal(r.torm.hidrograma_unitario.origen, 'usuario');
  assert.equal(r.torm.hietograma.metodo, 'polinomio');
  assert.equal(r.torm.hietograma.origen, 'usuario');
  assert.equal(r.torm.hietograma.decision_38.estado, 'implementada');   // R4-C4-3
  assert.match(r.torm.advertencias.join(' '), /HU legado impuesto/);
});

test('CLI: sin --hu → HU de NEH-630 (origen declarado) y misma D/Δt da otro Qp que el legado', () => {
  // R4-C4-3: --hietograma polinomio fija la distribución para aislar el efecto del HU.
  const nuevo = correr(caso(), '--duracion-min', '180', '--dt', '5', '--hietograma', 'polinomio');
  assert.equal(nuevo.status, 0, nuevo.stderr);
  const hu = nuevo.torm.hidrograma_unitario;
  assert.equal(hu.metodo, 'neh630');
  assert.equal(hu.origen, 'por_defecto_decision_36');
  assert.equal(hu.metodo_hu, 'SCS_NEH630_T16_1');
  assert.equal(hu.fuente.id, 'HF_HU_NEH630_T16_1');
  assert.equal(hu.fuente.verificacion_dato_gobernado.filas, 33);
  // El HU usa Tc en horas (resumirTc.promedio_h) y la traza Tc en minutos (promedio_min), redondeados
  // por separado en hidroEngine: difieren en menos de 0,001 min.
  cerca(hu.tp_min, 2.5 + 0.6 * nuevo.torm.tc_min_usado, 1e-3, 'Tp');
  assert.equal(nuevo.torm.hietograma.origen, 'usuario');
  assert.equal(nuevo.torm.tc_estado, 'provisional');
  assert.ok(nuevo.contrato.hidrogramas.resumen.every((x) => x.metodo_hu === 'SCS_NEH630_T16_1'));
  const q100 = nuevo.contrato.hidrogramas.resumen.find((x) => x.Tr === 100).Qp_m3s;
  assert.notEqual(q100, Q_CONTROL[5]);
  // Diagnóstico §4.5: con la tabla 16-1 y el mismo tp, Qp100 a 3 h sube entre un 2 % y un 4 %.
  assert.ok(q100 / Q_CONTROL[5] > 1.01 && q100 / Q_CONTROL[5] < 1.06, `${q100}`);
});

test('CLI: métodos inválidos → código 2 que nombra el motivo', () => {
  // R4-C4-3: "tabla" ya está disponible (decisión 38); un método desconocido sigue siendo error.
  let r = correr(caso(), '--hietograma', 'huff');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /ERROR: TORMENTA: --hietograma inválido: "huff" \(permitido: tabla \| polinomio\)/);
  r = correr(caso(), '--hu', 'snyder');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /--hu inválido: "snyder" \(permitido: neh630 \| legado\)/);
});

test('CLI: D de diseño fuera del rango de la IDF → advertencia fuerte en ContratoCuenca y en la traza', () => {
  const r = correr(caso(), '--duracion-min', '400', '--dt', '5');
  assert.equal(r.status, 0, r.stderr);
  const a = r.contrato.hidrogramas.advertencia_fuerte_d_fuera_rango_idf;
  assert.equal(a.codigo, 'D_DISENO_FUERA_RANGO_IDF');
  assert.deepEqual(a.rango_idf_min, [15, 360]);
  assert.match(r.contrato.hidrogramas.advertencias_idf.join(' '), /ADVERTENCIA FUERTE \(decisión 39\)/);
  assert.equal(r.torm.advertencia_fuerte_d_fuera_rango_idf.codigo, 'D_DISENO_FUERA_RANGO_IDF');
  assert.match(r.stdout, /ADVERTENCIA FUERTE/);
});

test('CLI: por defecto Δt por Richardson, estado en ContratoCuenca y en la traza', () => {
  const r = correr(caso());
  assert.equal(r.status, 0, r.stderr);
  const c = r.torm.convergencia;
  assert.equal(c.criterio, 'richardson');
  assert.equal(c.estado, 'convergido');
  assert.ok(c.error_estimado_rel <= 0.01);
  assert.deepEqual(r.contrato.hidrogramas.convergencia_dt.estado, 'convergido');
  assert.equal(r.contrato.hidrogramas.convergencia_dt.dt_min, r.torm.dt_min);
  // ARC I/II/III con la D y el Δt de diseño, para los 6 Tr (decisión 41).
  assert.deepEqual(r.torm.arc.sensibilidad.map((s) => s.por_tr.length), [6, 6, 6]);
});

test('CLI: dato gobernado HU alterado → la corrida falla (HF_DATOS_GOBERNADOS); con --hu legado no se usa', () => {
  const datos = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_2_datos_'));
  fs.cpSync(DATOS, datos, { recursive: true });
  const ruta = path.join(datos, 'HF_HU_NEH630_T16_1.json');
  const doc = JSON.parse(fs.readFileSync(ruta, 'utf-8'));
  doc.tabla[5][1] = 471;
  fs.writeFileSync(ruta, JSON.stringify(doc));
  const ejecutar = (...extra) => spawnSync(process.execPath, [CLI, '--entrada', path.join(dir, 'parametros.json'),
    '--salida', path.join(dir, 'ContratoCuenca.json'), '--estacion', 'SAN CRISTOBAL', '--cn', '88',
    '--impermeable', '15', '--duracion-min', '180', '--dt', '5', ...extra],
  { encoding: 'utf-8', cwd: APP, env: { ...process.env, HF_DATOS_GOBERNADOS: datos } });
  const dir = caso();
  const r = ejecutar();
  assert.equal(r.status, 1);
  assert.match(r.stderr, /ERROR: HU: .*sha256_contenido no coincide/);
  assert.equal(ejecutar('--hu', 'legado').status, 0);
});

test('POST /api/caso/ejecutar: hu y hietograma inválidos → 400 antes de correr', async (t) => {
  const dem = path.join(process.env.HIDROFLOW_DATA_ROOT || 'D:/HidroFlow/01_DEM_HIDRO', '00_BASE', 'DEM_Copernicus_GLO30_Aburra.tif');
  if (!fs.existsSync(dem)) { t.skip('sin DEM de caso_real_001'); return; }
  const { spawn } = require('child_process');
  const port = 5300 + Math.floor(Math.random() * 400);
  const srv = spawn(process.execPath, [path.join(PROXY, 'express-server.js')],
    { cwd: APP, env: { ...process.env, PORT: String(port) }, stdio: ['ignore', 'pipe', 'pipe'] });
  t.after(() => srv.kill());
  await new Promise((ok, mal) => {
    const tm = setTimeout(() => mal(new Error('el servidor no arrancó')), 20000);
    srv.stdout.on('data', (b) => { if (String(b).includes('SIATA proxy on')) { clearTimeout(tm); ok(); } });
    srv.on('exit', (c) => mal(new Error(`servidor terminó con ${c}`)));
  });
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_2_http_'));
  const casos = [
    [{ hu: 'snyder' }, 'HU_INVALIDO', /neh630 \| legado/],
    [{ hietograma: 'huff' }, 'HIETOGRAMA_INVALIDO', /tabla \| polinomio/],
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
