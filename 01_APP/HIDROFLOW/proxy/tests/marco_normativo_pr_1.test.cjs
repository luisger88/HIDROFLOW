/**
 * Pruebas R4-PR-1 (node:test, sin dependencias): --proposito y bloque marco_normativo de ContratoCuenca.
 *
 *   node --test proxy/tests/marco_normativo_pr_1.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * Valores esperados de cálculo independiente, nunca de la salida del código:
 *   - k-n-c de SAN CRISTOBAL (2701046) Tr 10 y Tr 25, copiados del dato gobernado HF_IDF_RED_EPM_2024 (y
 *     cotejados con las intensidades publicadas a 60 min: 50,7 y 57,1 mm/h).
 *   - Tr 15 a mano: y(T) = −ln(−ln(1 − 1/T)); y15 = 2,673752092, y10 = 2,250367327, y25 = 3,198534261;
 *     i15 = i10 + (i25 − i10)·(y15 − y10)/(y25 − y10).
 *       d = 60 min:     i10 = 50,721529603, i25 = 57,130017396 → i15 = 53,583110191 mm/h
 *       d = 96,298 min: i10 = 36,090618591, i25 = 40,532746158 → i15 = 38,074160797 mm/h, P15 = 61,107759 mm
 *     (calculado con Python, math, fuera del motor).
 *   - Borde EPM: R04 de HF_REQUISITOS_NORMA_EPM (A < 80 ha): 79,99 ha dentro, 80 ha fuera.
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
const mn = require('../marco_normativo.cjs');

const cerca = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} ≠ ${b} (tol ${tol})`);

// SAN CRISTOBAL (2701046), k-n-c con d en horas.
const SC = { 10: { k: 69.76795, n: 0.94755, c: 0.4 }, 25: { k: 78.79682, n: 0.95563, c: 0.4 } };
const iKnc = ({ k, n, c }, dMin) => k / Math.pow(c + dMin / 60, n);
const D_IGUANA_MIN = 96.298;   // D = Tc de La Iguaná (R4-C4-3)

// Congela Date (ContratoCuenca.fecha, decision_tree.generado_en) para comparar bytes.
const FIJAR_FECHA = "const F=Date.parse('2026-12-11T00:00:00.000Z');const D=Date;"
  + 'class X extends D{constructor(...a){if(a.length)super(...a);else super(F);}static now(){return F;}}global.Date=X;';

function caso({ areaKm2 = null } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_pr_1_'));
  const p = JSON.parse(fs.readFileSync(PARAMETROS, 'utf-8'));
  if (areaKm2 != null) p.cuenca.area_km2 = areaKm2;
  fs.writeFileSync(path.join(dir, 'parametros.json'), JSON.stringify(p));
  fs.writeFileSync(path.join(dir, 'lcp_div.json'), JSON.stringify({ valor_km: 15.6665 }));
  fs.writeFileSync(path.join(dir, 'fijar_fecha.cjs'), FIJAR_FECHA);
  return dir;
}

function correr(dir, extra = [], env = {}) {
  for (const n of ['ContratoCuenca.json', 'tormenta_diseno.json', 'decision_tree.json', 'hidrograma_qt.csv', 'cn_origen.json']) {
    fs.rmSync(path.join(dir, n), { force: true });
  }
  const r = spawnSync(process.execPath, ['-r', path.join(dir, 'fijar_fecha.cjs'), CLI,
    '--entrada', path.join(dir, 'parametros.json'), '--salida', path.join(dir, 'ContratoCuenca.json'),
    '--cn', '79.07', '--impermeable', '0', '--estacion', 'SAN CRISTOBAL', ...extra],
  { encoding: 'utf-8', cwd: APP, env: { ...process.env, ...env } });
  const bytes = (n) => (fs.existsSync(path.join(dir, n)) ? fs.readFileSync(path.join(dir, n)) : null);
  const c = bytes('ContratoCuenca.json');
  return { status: r.status, stderr: r.stderr, stdout: r.stdout, bytes, contrato: c ? JSON.parse(c.toString('utf-8')) : null };
}

// Una corrida por variante, compartida entre pruebas.
const DIR = caso();
const SIN = correr(DIR);
const SIN_BYTES = Object.fromEntries(['ContratoCuenca.json', 'tormenta_diseno.json', 'decision_tree.json', 'hidrograma_qt.csv', 'cn_origen.json']
  .map((n) => [n, SIN.bytes(n)]));
const CON = {};
const CON_BYTES = {};
for (const p of mn.PROPOSITOS) {
  CON[p] = correr(DIR, ['--proposito', p]);
  CON_BYTES[p] = Object.fromEntries(Object.keys(SIN_BYTES).map((n) => [n, CON[p].bytes(n)]));
}

// ── D1: Tr 15 ─────────────────────────────────────────────────────────────────
test('D1: la IDF gobernada está tabulada por Tr (sin T en la ecuación) y los k-n-c de SAN CRISTOBAL son los copiados', () => {
  const red = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_IDF_RED_EPM_2024.json'), 'utf-8'));
  assert.equal(red.ecuacion.forma, 'i = k / (c + d)^n');
  assert.deepEqual(red.ecuacion.tr_anios, [2.33, 5, 10, 25, 50, 100]);
  assert.ok(!('15' in red.estaciones[0].params));
  const sc = red.estaciones.find((e) => e.codigo === '2701046');
  assert.deepEqual(sc.params['10'], SC[10]);
  assert.deepEqual(sc.params['25'], SC[25]);
  // Cotejo con las intensidades publicadas a 60 min (una décima).
  cerca(iKnc(SC[10], 60), sc.intensidades_publicadas_mm_h['60']['10'], 0.05);
  cerca(iKnc(SC[25], 60), sc.intensidades_publicadas_mm_h['60']['25'], 0.05);
});

test('D1: Tr 15 calculado a mano para SAN CRISTOBAL (variable reducida de Gumbel entre 10 y 25)', () => {
  cerca(mn.variableGumbel(15), 2.673752092, 1e-9, 'y15');
  cerca(mn.variableGumbel(10), 2.250367327, 1e-9, 'y10');
  cerca(mn.variableGumbel(25), 3.198534261, 1e-9, 'y25');
  cerca(mn.interpolarGumbel(15, 10, 50.721529603, 25, 57.130017396), 53.583110191, 1e-8, 'i15(60 min)');
  // Extremos: devuelve los tabulados.
  cerca(mn.interpolarGumbel(10, 10, 50.7, 25, 57.1), 50.7, 1e-12);
  cerca(mn.interpolarGumbel(25, 10, 50.7, 25, 57.1), 57.1, 1e-12);
  assert.deepEqual(mn.TR_INTERPOLADOS[15], [10, 25]);
});

test('D1: el motor usa ese Tr 15 en La Iguaná (D = Tc) y lo marca "interpolado_idf"', () => {
  const m = CON.acotamiento_ronda_hidrica.contrato.marco_normativo;
  const q15 = m.caudales.find((c) => c.Tr === 15);
  assert.equal(q15.idf, 'interpolado_idf');
  const it = q15.interpolacion_idf;
  assert.equal(it.tr_inferior, 10);
  assert.equal(it.tr_superior, 25);
  assert.match(it.caso_idf, /^tabulada_por_tr/);
  cerca(it.duracion_min, D_IGUANA_MIN, 1e-9);
  cerca(it.intensidad_inferior_mm_h, 36.090618591, 1e-6, 'i10');
  cerca(it.intensidad_superior_mm_h, 40.532746158, 1e-6, 'i25');
  cerca(it.intensidad_mm_h, 38.074160797, 1e-6, 'i15');
  cerca(q15.Ptotal_mm, 61.107759, 0.005, 'P15');
  // Q15 entre Q10 y Q25 del resumen de diseño.
  const res = SIN.contrato.hidrogramas.resumen;
  const q = (tr) => res.find((r) => r.Tr === tr).Qp_m3s;
  assert.ok(q(10) < q15.Qp_m3s && q15.Qp_m3s < q(25), `${q(10)} < ${q15.Qp_m3s} < ${q(25)}`);
  assert.equal(m.caudales.find((c) => c.Tr === 100).idf, 'tabulado');
});

// ── Sin propósito: salida idéntica ────────────────────────────────────────────
test('sin --proposito: sin bloque marco_normativo y reproducible byte a byte', () => {
  assert.equal(SIN.status, 0, SIN.stderr);
  assert.ok(!('marco_normativo' in SIN.contrato));
  assert.doesNotMatch(SIN.stdout, /Marco normativo/);
  const otra = correr(DIR);
  for (const [n, b] of Object.entries(SIN_BYTES)) assert.ok(b.equals(otra.bytes(n)), `${n} cambió entre corridas`);
});

test('con propósito: el resto de las salidas es idéntico byte a byte a la corrida sin propósito', () => {
  for (const p of mn.PROPOSITOS) {
    assert.equal(CON[p].status, 0, `${p}: ${CON[p].stderr}`);
    for (const n of ['tormenta_diseno.json', 'decision_tree.json', 'hidrograma_qt.csv', 'cn_origen.json']) {
      assert.ok(CON_BYTES[p][n].equals(SIN_BYTES[n]), `${p}: ${n} distinto`);
    }
    // ContratoCuenca sin el bloque nuevo = ContratoCuenca sin propósito, byte a byte.
    const { marco_normativo: _m, ...resto } = CON[p].contrato;
    assert.ok(Buffer.from(JSON.stringify(resto, null, 2), 'utf-8').equals(SIN_BYTES['ContratoCuenca.json']), `${p}: contrato`);
  }
});

// ── Las tres variantes ────────────────────────────────────────────────────────
test('ocupacion_cauce_natural: Tr 100 (OC-03) exigido, Tr 15 (OC-04) y referencia 100 (OC-05), casos sin Tr', () => {
  const m = CON.ocupacion_cauce_natural.contrato.marco_normativo;
  assert.equal(m.proposito, 'ocupacion_cauce_natural');
  assert.equal(m.dato.sha256_contenido, 'c14cbcfd38dc89056ae632cac6f648f851cf2d8ecfac567cc03f32090eadb770');
  assert.deepEqual(m.tr_exigidos.map((x) => [x.regla, x.tr_anios]), [['OC-03', 100], ['OC-04', 15]]);
  assert.deepEqual(m.tr_permitidos.map((x) => [x.regla, x.tr_anios]), [['OC-05', 100]]);
  const oc03 = m.tr_exigidos[0].cita;
  assert.equal(oc03.regla, 'OC-03');
  assert.equal(oc03.fuente, 'MADS_GUIA_RONDAS_2018');
  assert.equal(oc03.pagina_pdf, 159);
  assert.match(oc03.documento, /acotamiento de las rondas hídricas/);
  assert.deepEqual(m.caudales.map((c) => c.Tr), [15, 100]);
  const casos = Object.fromEntries(m.tr_diseno_por_caso.map((c) => [c.regla, c]));
  assert.equal(casos['OC-03'].tr_diseno, 100);
  for (const id of ['OC-06', 'OC-07', 'OC-02']) {
    assert.equal(casos[id].tr_diseno, 'no_establecido_en_fuentes', id);
    assert.deepEqual(casos[id].caudales_reportados.map((x) => x.Tr), [15, 100]);
    assert.match(casos[id].nota, /la elección es de la autoridad/);
  }
  assert.equal(casos['OC-06'].razon.startsWith('El Anexo III'), true);   // razón del dato
  const motor = Object.fromEntries(m.reglas_motor.map((r) => [r.regla, r.estado]));
  for (const id of ['OC-09', 'OC-11', 'OC-12']) assert.equal(motor[id], 'no_cumple_motor', id);
  assert.equal(motor['OC-13'], 'fuera_de_alcance_motor');
  assert.equal(m.sensibilidad_arc_iii.por_remision, 'OC-08');
});

test('acotamiento_ronda_hidrica: Tr 15 y al menos Tr 100, reglas que el motor no cumple', () => {
  const m = CON.acotamiento_ronda_hidrica.contrato.marco_normativo;
  assert.deepEqual(m.tr_exigidos.map((x) => x.regla), ['AR-T3', 'AR-T4', 'AR-T5']);
  assert.equal(m.tr_exigidos.find((x) => x.regla === 'AR-T4').tr_minimo_anios, 100);
  assert.deepEqual(m.tr_permitidos.map((x) => [x.regla, x.tr_anios]), [['AR-T2', 15]]);
  assert.deepEqual(m.tr_informados.map((x) => x.regla), ['AR-T1']);
  assert.equal(m.tr_exigidos.find((x) => x.regla === 'AR-T5').cita.pagina_pdf, 89);
  const motor = Object.fromEntries(m.reglas_motor.map((r) => [r.regla, r]));
  // Calibración, series de 15 años o más y varias distribuciones con bondad de ajuste.
  for (const id of ['AR-C1', 'AR-I1', 'AR-F1', 'AR-I3', 'AR-I2', 'AR-M5', 'AR-T3']) {
    assert.equal(motor[id].estado, 'no_cumple_motor', id);
    assert.ok(motor[id].razon.length > 20);
    assert.equal(motor[id].exigencia, 'exige');
  }
  const casos = Object.fromEntries(m.tr_diseno_por_caso.map((c) => [c.regla, c]));
  assert.equal(casos['AR-T2'].tr_diseno, 15);
  assert.equal(casos['AR-T4'].tr_diseno, 100);
  assert.equal(casos['AR-T4'].tr_minimo, true);
  assert.equal(casos['AR-T3'].tr_diseno, 'no_establecido_en_fuentes');
});

test('alcantarillado_pluvial_epm: La Iguaná (5067 ha) fuera del dominio EPM; sin caudales ni ARC III', () => {
  const m = CON.alcantarillado_pluvial_epm.contrato.marco_normativo;
  assert.equal(m.dominio_epm.estado, 'fuera_de_dominio_norma_epm');
  assert.equal(m.dominio_epm.area_max_ha, 80);
  assert.deepEqual(m.dominio_epm.citas.map((c) => [c.regla, c.pagina_pdf]), [['R03', 89], ['R04', 92]]);
  assert.equal(m.caudales, 'no_calculados');
  assert.ok(!('sensibilidad_arc_iii' in m));
  assert.equal(m.referencia.dato_verificado.sha256_contenido, mn.EPM_SHA256_CONTENIDO);
});

// ── D3: ARC III no cambia el diseño ───────────────────────────────────────────
test('D3: el bloque ARC III no cambia el Q de diseño (ARC II) y lleva la regla AR-M3 y la nota', () => {
  const qSin = SIN.contrato.hidrogramas;
  for (const p of ['ocupacion_cauce_natural', 'acotamiento_ronda_hidrica']) {
    const c = CON[p].contrato;
    assert.deepEqual(c.hidrogramas, qSin, `${p}: hidrogramas cambió`);
    const s = c.marco_normativo.sensibilidad_arc_iii;
    assert.equal(s.regla, 'AR-M3');
    assert.equal(s.cita.pagina_pdf, 95);
    assert.equal(s.reemplaza_caudal_de_diseno, false);
    assert.match(s.nota, /período de retorno del caudal mayor que Tr/);
    for (const f of s.por_tr) {
      const diseno = c.marco_normativo.caudales.find((x) => x.Tr === f.Tr).Qp_m3s;
      assert.equal(f.Qp_diseno_arc_ii_m3s, diseno);
      assert.ok(f.Qp_arc_iii_m3s > diseno, `ARC III ${f.Qp_arc_iii_m3s} > ARC II ${diseno}`);
    }
    // El Q100 del marco es el de diseño de hidrogramas.
    assert.equal(c.marco_normativo.caudales.find((x) => x.Tr === 100).Qp_m3s, qSin.principal.Qp_m3s);
    // ARC III de Tr 100 coincide con la sensibilidad ARC III de tormenta_diseno.json (misma conversión).
    const torm = JSON.parse(CON_BYTES[p]['tormenta_diseno.json'].toString('utf-8'));
    const iii = torm.arc.sensibilidad.find((x) => x.arc === 'III');
    assert.equal(s.por_tr.find((x) => x.Tr === 100).Qp_arc_iii_m3s, iii.por_tr.find((x) => x.Tr === 100).Qp_m3s);
    assert.equal(s.por_tr[0].cn_efectivo_arc_iii, iii.cn_efectivo);
  }
});

// ── Propósito inválido ────────────────────────────────────────────────────────
test('propósito inválido → código 2, sin salidas; sin valor → código 2', () => {
  const d = caso();
  for (const extra of [['--proposito', 'puente_vial'], ['--proposito', 'Ocupacion_Cauce_Natural'], ['--proposito']]) {
    const r = correr(d, extra);
    assert.equal(r.status, 2, `${extra.join(' ')}: ${r.stderr}`);
    assert.match(r.stderr, /ERROR: MARCO NORMATIVO: --proposito inválido/);
    assert.match(r.stderr, /ocupacion_cauce_natural \| acotamiento_ronda_hidrica \| alcantarillado_pluvial_epm/);
    assert.equal(r.contrato, null);
  }
});

// ── D4: borde del dominio EPM ─────────────────────────────────────────────────
test('D4: dominio EPM a los dos lados del borde (79,99 ha dentro, 80 ha fuera)', () => {
  const cargado = mn.cargarMarco();
  const bloque = (areaKm2) => mn.construirMarco({ proposito: 'alcantarillado_pluvial_epm', cargado, areaKm2,
    caudalDiseno: () => { throw new Error('no debe calcular caudales'); } });
  assert.equal(bloque(0.7999).dominio_epm.estado, 'metodo_racional_no_implementado');
  assert.equal(bloque(0.7999).dominio_epm.area_ha, 79.99);
  assert.equal(bloque(0.8).dominio_epm.estado, 'fuera_de_dominio_norma_epm');
  assert.equal(bloque(0.8).dominio_epm.area_ha, 80);
  // Por el motor completo, con el área de parametros.json cambiada.
  for (const [km2, estado] of [[0.7999, 'metodo_racional_no_implementado'], [0.8, 'fuera_de_dominio_norma_epm']]) {
    const r = correr(caso({ areaKm2: km2 }), ['--proposito', 'alcantarillado_pluvial_epm']);
    assert.equal(r.status, 0, r.stderr);
    assert.equal(r.contrato.marco_normativo.dominio_epm.estado, estado, `${km2} km²`);
  }
});

// ── Dato gobernado alterado ───────────────────────────────────────────────────
test('dato gobernado alterado → error (sin regenerar el hash, con el hash regenerado y en la norma EPM)', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_pr_1_dato_'));
  const doc = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_MARCO_NORMATIVO_PROPOSITO.json'), 'utf-8'));
  doc.propositos[0].reglas.find((r) => r.id === 'OC-03').valores.tr_anios = 50;
  const ruta = path.join(dir, 'HF_MARCO_NORMATIVO_PROPOSITO.json');
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => mn.cargarMarco({ rutaMarco: ruta }),
    (e) => e instanceof mn.MarcoNormativoError && e.codigo === 'DATO_INVALIDO' && /sha256_contenido no coincide/.test(e.message));
  doc.sha256_contenido = mn.sha256Contenido(doc);
  fs.writeFileSync(ruta, JSON.stringify(doc));
  assert.throws(() => mn.cargarMarco({ rutaMarco: ruta }), /distinto del sellado/);
  // Norma EPM alterada.
  const epm = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_REQUISITOS_NORMA_EPM.json'), 'utf-8'));
  epm.requisitos.find((r) => r.id === 'R04').valores.area_max_ha = 100;
  const rutaEpm = path.join(dir, 'HF_REQUISITOS_NORMA_EPM.json');
  fs.writeFileSync(rutaEpm, JSON.stringify(epm));
  assert.throws(() => mn.cargarMarco({ rutaEpm }), /sha256_contenido no coincide/);
  // Por el motor: copia de los datos gobernados con el marco alterado → código 1, sin salidas.
  const datos = path.join(dir, 'datos');
  fs.cpSync(DATOS, datos, { recursive: true, filter: (s) => !s.includes('__pycache__') });
  fs.writeFileSync(path.join(datos, 'HF_MARCO_NORMATIVO_PROPOSITO.json'), JSON.stringify(doc));
  const d = caso();
  const r = correr(d, ['--proposito', 'ocupacion_cauce_natural'], { HF_DATOS_GOBERNADOS: datos });
  assert.equal(r.status, 1, r.stderr);
  assert.match(r.stderr, /ERROR: MARCO NORMATIVO: .*distinto del sellado/);
  assert.equal(r.contrato, null);
  // Sin --proposito el marco no se lee: el mismo directorio alterado no afecta la corrida.
  assert.equal(correr(d, [], { HF_DATOS_GOBERNADOS: datos }).status, 0);
});

test('lista cerrada: la del dato gobernado y la de --proposito son la misma', () => {
  const doc = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_MARCO_NORMATIVO_PROPOSITO.json'), 'utf-8'));
  assert.deepEqual(doc.propositos.map((p) => p.id), mn.PROPOSITOS);
  assert.equal(doc.reglas_del_dato.propositos, `lista cerrada: ${mn.PROPOSITOS.join(', ')}`);
  assert.equal(mn.resolverProposito(' acotamiento_ronda_hidrica '), 'acotamiento_ronda_hidrica');
});
