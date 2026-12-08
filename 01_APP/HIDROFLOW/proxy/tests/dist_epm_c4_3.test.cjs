/**
 * Pruebas R4-C4-3 (node:test, sin dependencias): distribución temporal EPM GT-AS-004, tabla 4 (decisión 38).
 *
 *   node --test proxy/tests/dist_epm_c4_3.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * Los valores "del PDF" son los de EPM GT-AS-004, Versión 1, Revisión 0 (SHA-256 2da7006c…27b66eb1),
 * "Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil", páginas 7 y 8 de 19, y la
 * Ecuación 2 de la página 7, leídos del documento (D:\HidroFlow\01_DEM_HIDRO\NORMAS_EPM_GT_AS_004).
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
const RUTA_DATO = path.join(DATOS, 'HF_DIST_EPM_GT_AS_004_T4.json');
const PARAMETROS = path.join(REPO, 'docs', 'hidrologia', 'R4_C3', 'salidas', 'parametros_IGUANA.json');
const { verificarTablaDist, DistGobernadoError } = require('../dist_gobernado.cjs');
const { sha256Contenido } = require('../arc_gobernado.cjs');

const distMod = () => import('file://' + path.join(APP, 'src', 'dominio', 'distEpmGtAs004.js'));
const cerca = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} ≠ ${b} (tol ${tol})`);

// Tiempo (%) → Precipitación Acumulada (%), tabla 4 del PDF (páginas 7 y 8).
const PDF_T4 = {
  0: '0.00', 5: '17.45', 10: '26.64', 15: '35.74', 20: '44.18', 25: '51.62', 30: '57.39', 35: '62.21', 40: '66.35',
  45: '70.09', 50: '73.57', 55: '76.79', 60: '79.86', 65: '82.70', 70: '85.36', 75: '87.84', 80: '90.11', 85: '92.16',
  90: '93.90', 95: '95.32', 100: '100.00',
};
// Ecuación 2 del PDF (página 7), grados 5…1.
const PDF_EC2 = ['+3.820399E-8', '-1.104784E-5', '+1.278006E-3', '-7.958462E-2', '+3.400981'];

// ── Tabla ─────────────────────────────────────────────────────────────────────
test('tabla 4: los 21 valores del PDF, T = 0…100 de 5 en 5 y P creciente de 0 a 100', async () => {
  const m = await distMod();
  assert.deepEqual(m.TABLA_DIST_EPM.map((f) => f[0]), Array.from({ length: 21 }, (_, k) => 5 * k));
  for (const [t, p] of Object.entries(PDF_T4)) {
    const f = m.TABLA_DIST_EPM.find((x) => x[0] === Number(t));
    assert.equal(f[1], Math.round(Number(p) * 100), `T = ${t}`);
    assert.equal(m.porcentajeAcumuladoTabla(Number(t)), Number(p), `nodo T = ${t}`);
  }
  assert.ok(m.TABLA_DIST_EPM.every((f, i, a) => i === 0 || f[1] > a[i - 1][1]));
  assert.deepEqual([...m.ECUACION_2], PDF_EC2);
});

test('tabla 4: el módulo es copia literal del dato gobernado (sha256_contenido, filas, Ecuación 2 y fuente)', async () => {
  const m = await distMod();
  const doc = JSON.parse(fs.readFileSync(RUTA_DATO, 'utf-8'));
  assert.equal(doc.sha256_contenido, sha256Contenido(doc));
  assert.equal(doc.sha256_contenido, m.DIST_EPM_SHA256_CONTENIDO);
  assert.deepEqual(doc.tabla, m.TABLA_DIST_EPM.map((f) => [...f]));
  assert.equal(doc.fuente.sha256, '2da7006cdb192201267e8eec8acbefb3c2b78994fc95a2d8a2006def27b66eb1');
  assert.deepEqual(doc.fuente.control_de_cambios, { fecha: '2026-01-07', naturaleza: 'Creación', revision: 0, version: 1 });
  assert.equal(doc.fuente.control_de_cambios_pagina_pdf, 1);
  assert.match(doc.fuente.observacion_nombre_archivo, /RevA.*la fija el SHA-256, no el nombre/);
  assert.equal(doc.fuente.identidad, m.DIST_EPM_FUENTE.identidad);
  assert.deepEqual(doc.fuente.paginas_pdf, [7, 8]);
  assert.equal(doc.decision.numero, 38);
  const v = verificarTablaDist(m);
  assert.equal(v.filas, 21);
  assert.equal(v.sha256_contenido, m.DIST_EPM_SHA256_CONTENIDO);
});

test('tabla 4: dato gobernado alterado, sin regenerar hash o con otro hash → error', async () => {
  const m = await distMod();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_3_dist_'));
  const ruta = path.join(dir, 'HF_DIST_EPM_GT_AS_004_T4.json');
  const doc = JSON.parse(fs.readFileSync(RUTA_DATO, 'utf-8'));
  doc.tabla[1][1] = 1746;
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => verificarTablaDist(m, ruta), (e) => e instanceof DistGobernadoError && /no coincide con el contenido/.test(e.message));
  doc.sha256_contenido = sha256Contenido(doc);
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => verificarTablaDist(m, ruta), /distinto del declarado por distEpmGtAs004\.js/);
});

// ── Interpolación y suma ──────────────────────────────────────────────────────
test('interpolación lineal entre filas y recorte a [0, 100]', async () => {
  const m = await distMod();
  cerca(m.porcentajeAcumuladoTabla(2.5), (0 + 17.45) / 2, 1e-12);
  cerca(m.porcentajeAcumuladoTabla(47.5), (70.09 + 73.57) / 2, 1e-12);
  cerca(m.porcentajeAcumuladoTabla(96), 95.32 + (100 - 95.32) * 0.2, 1e-12);
  cerca(m.porcentajeAcumuladoTabla(100 / 3), 57.39 + (62.21 - 57.39) * (100 / 3 - 30) / 5, 1e-12);
  assert.equal(m.porcentajeAcumuladoTabla(-3), 0);
  assert.equal(m.porcentajeAcumuladoTabla(100), 100);
  assert.equal(m.porcentajeAcumuladoTabla(120), 100);
  assert.throws(() => m.porcentajeAcumuladoTabla('x'), m.DistribucionError);
});

test('la distribución por bloques suma 1 (cualquier n) y es no negativa', async () => {
  const m = await distMod();
  for (const n of [1, 3, 7, 8, 20, 36, 64, 128, 256, 1000]) {
    const f = m.fraccionesBloque(n);
    assert.equal(f.length, n);
    cerca(f.reduce((s, x) => s + x, 0), 1, 1e-12, `n = ${n}`);
    assert.ok(f.every((x) => x >= 0));
  }
  cerca(m.fraccionesBloque(20)[0], 0.1745, 1e-12);
  assert.throws(() => m.fraccionesBloque(0), m.DistribucionError);
});

test('polinomio (Ecuación 2): misma expresión que el antiguo distPolyQ1 y comparación con la tabla', async () => {
  const m = await distMod();
  const antiguo = (T) => 3.820399e-8*T**5 - 1.104784e-5*T**4 + 1.278006e-3*T**3 - 7.958462e-2*T**2 + 3.400981*T;
  for (let T = 0; T <= 100; T += 0.37) assert.equal(m.porcentajeAcumuladoPolinomio(T), antiguo(T));
  const c = m.compararPolinomioTabla(0.01);
  cerca(c.malla.max_abs_pp, 2.2817, 5e-4);
  assert.equal(c.malla.fraccion_d, 0.05);
  assert.equal(c.peor_nodo.t_pct, 5);
  cerca(c.p_polinomio_en_100, 99.5138, 5e-4);
});

// ── hf_hydro_cli (integración) ────────────────────────────────────────────────
function caso() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_3_'));
  fs.copyFileSync(PARAMETROS, path.join(dir, 'parametros.json'));
  fs.writeFileSync(path.join(dir, 'lcp_div.json'), JSON.stringify({ valor_km: 15.6665 }));
  return dir;
}
function correr(dir, extra, env) {
  const r = spawnSync(process.execPath, [CLI, '--entrada', path.join(dir, 'parametros.json'),
    '--salida', path.join(dir, 'ContratoCuenca.json'), '--estacion', 'SAN CRISTOBAL',
    '--cn', '88', '--impermeable', '15', '--amc', 'II', '--duracion-min', '180', '--dt', '5', ...extra],
  { encoding: 'utf-8', cwd: APP, env: { ...process.env, ...(env || {}) } });
  const leer = (n) => (fs.existsSync(path.join(dir, n)) ? JSON.parse(fs.readFileSync(path.join(dir, n), 'utf-8')) : null);
  return { status: r.status, stderr: r.stderr, stdout: r.stdout, contrato: leer('ContratoCuenca.json'), torm: leer('tormenta_diseno.json') };
}

test('CLI: sin --hietograma → tabla 4 (origen por defecto, fuente verificada) y misma P total que el polinomio', () => {
  const t = correr(caso(), ['--hu', 'legado']);
  assert.equal(t.status, 0, t.stderr);
  assert.equal(t.contrato.hidrogramas.distribucion_temporal, 'EPM_GT_AS_004_T4');
  const h = t.torm.hietograma;
  assert.equal(h.metodo, 'tabla');
  assert.equal(h.origen, 'por_defecto_decision_38');
  assert.equal(h.fuente.id, 'HF_DIST_EPM_GT_AS_004_T4');
  assert.equal(h.fuente.verificacion_dato_gobernado.filas, 21);
  assert.equal(h.decision_38.estado, 'implementada');
  cerca(h.decision_38.polinomio_frente_a_tabla.error_max_pp, 2.2817, 1e-4);
  assert.equal(h.decision_38.polinomio_frente_a_tabla.en_fraccion_d, 0.05);
  const p = correr(caso(), ['--hu', 'legado', '--hietograma', 'polinomio']);
  assert.equal(p.status, 0, p.stderr);
  assert.equal(p.contrato.hidrogramas.distribucion_temporal, 'EPM_Q1');
  assert.equal(p.torm.hietograma.origen, 'usuario');
  assert.match(p.torm.advertencias.join(' '), /Hietograma por polinomio impuesto/);
  // P total viene de la IDF y es la misma; Pe y Qp cambian porque la tabla reparte el 100 % de P.
  assert.deepEqual(t.contrato.hidrogramas.resumen.map((x) => x.Ptotal_mm), p.contrato.hidrogramas.resumen.map((x) => x.Ptotal_mm));
  assert.ok(t.contrato.hidrogramas.resumen.every((x, i) => x.Pe_total_mm > p.contrato.hidrogramas.resumen[i].Pe_total_mm));
});

test('CLI: --hietograma inválido → código 2; dato gobernado alterado → código 1 (con tabla y con polinomio)', () => {
  const r = correr(caso(), ['--hietograma', 'huff']);
  assert.equal(r.status, 2);
  assert.match(r.stderr, /--hietograma inválido: "huff" \(permitido: tabla \| polinomio\)/);
  const datos = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c4_3_datos_'));
  fs.cpSync(DATOS, datos, { recursive: true });
  const ruta = path.join(datos, 'HF_DIST_EPM_GT_AS_004_T4.json');
  const doc = JSON.parse(fs.readFileSync(ruta, 'utf-8'));
  doc.tabla[3][1] = 3575;
  fs.writeFileSync(ruta, JSON.stringify(doc));
  for (const extra of [[], ['--hietograma', 'polinomio']]) {
    const a = correr(caso(), extra, { HF_DATOS_GOBERNADOS: datos });
    assert.equal(a.status, 1, extra.join(' '));
    assert.match(a.stderr, /ERROR: DISTRIBUCION: .*sha256_contenido no coincide/);
  }
});
