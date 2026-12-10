/**
 * Pruebas R4-C3-8 (node:test): contraste con la nube de La Iguaná (decisión 45), caudal de diseño normativo
 * (decisión 46) y reproducción de la corrida 3 del PIOM (decisión 47: 47a equivalencia = verificación del motor; 47b cerrada_fuente_historica_no_disponible).
 *
 *   node --test proxy/tests/reproduccion_piom_c3_8.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * Valores esperados leídos del PIOM La Iguaná (parte2, tablas 2.15-2.20) y del IT AMVA 10602, a través del dato
 * gobernado HF_CONTRASTE_IGUANA.json (build_contraste_iguana.py, byte a byte desde los PDF).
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
const DATOS = path.join(REPO, '07_TOOLBOX', 'datos_gobernados');
const CLI = path.join(PROXY, 'hf_hydro_cli.cjs');
const PARAMETROS = path.join(REPO, 'docs', 'hidrologia', 'R4_C3', 'salidas', 'parametros_IGUANA.json');
const ci = require('../contraste_iguana.cjs');
const { resolverEstacion } = require('../idf_estaciones.cjs');

const rpMod = () => import('file://' + path.join(APP, 'src', 'dominio', 'reproduccionPiom.js'));
const cerca = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} ${a} ≠ ${b} (tol ${tol})`);

// Qp de diseño de La Iguaná con el CN de C3 (69,1476) y métodos de diseño (R4_C3_DIAGNOSTICO_CN.md §7.8).
const QP_C3 = [[2.33, 32.69], [5, 51.84], [10, 69.59], [25, 94.46], [50, 114.5], [100, 135.6]]
  .map(([Tr, Qp_m3s]) => ({ Tr, Qp_m3s }));
const TORM_CON_SENS = { arc: { sensibilidad: [{ arc: 'I' }, { arc: 'II' }, { arc: 'III' }] }, sensibilidad_duracion: { x: 1 } };

// ── Dato gobernado ─────────────────────────────────────────────────────────────
test('HF_CONTRASTE_IGUANA: hash verificado; un dato alterado se rechaza', () => {
  const doc = ci.cargar();
  assert.equal(doc.nube.length, 16);
  const c3 = doc.nube.find(s => s.id === 'piom_t217_corrida_3');
  assert.equal(c3.q_centesimas_m3s[c3.tr.indexOf('100')], 47356);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c3_8_'));
  const alterado = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_CONTRASTE_IGUANA.json'), 'utf-8'));
  alterado.nube[0].q_centesimas_m3s[0] += 1;
  fs.writeFileSync(path.join(dir, 'HF_CONTRASTE_IGUANA.json'), JSON.stringify(alterado));
  const prev = process.env.HF_DATOS_GOBERNADOS;
  process.env.HF_DATOS_GOBERNADOS = dir;
  try {
    assert.throws(() => ci.cargar(), /sha256_contenido no coincide/);
  } finally {
    if (prev == null) delete process.env.HF_DATOS_GOBERNADOS; else process.env.HF_DATOS_GOBERNADOS = prev;
  }
});

test('tabla 2.16: La Puerta, Los Chorros y La Merced sin CN, con motivo; el resto con CN 60-80', () => {
  const doc = ci.cargar();
  const vacios = doc.subcuencas.filter(s => s.cn === null).map(s => s.nombre);
  assert.deepEqual(vacios, ['La Puerta', 'Los Chorros', 'La Merced']);
  for (const s of doc.subcuencas) {
    if (s.cn === null) assert.match(s.cn_motivo_null, /vacío en la fuente/);
    else assert.ok(s.cn >= 60 && s.cn <= 80, s.nombre);
  }
});

// ── Decisión 45 ────────────────────────────────────────────────────────────────
test('decisión 45: percentil en la nube completa y aviso fuera del rango SCS-comparable', () => {
  const doc = ci.cargar();
  const r = ci.contrasteNube(doc, QP_C3);
  assert.equal(r.naturaleza_del_resultado, 'contraste (no validación)');
  const f100 = r.filas.find(f => f.tr === '100');
  // Nube en Tr 100: 15 valores; menores que 135,60: 91,81 · 33,85 · 18,08 → percentil 20,0.
  assert.equal(f100.n_nube, 15);
  assert.equal(f100.percentil, 20);
  // SCS-comparables en Tr 100: corridas 1 y 3 del PIOM, SCS sintético EAFIT e IT AMVA.
  assert.deepEqual(f100.rango_scs_comparable_m3s, [199.75, 473.56]);
  assert.equal(f100.fuera_rango_scs, true);
  assert.ok(r.avisos.some(a => a.startsWith('Tr 100: Q HidroFlow 135.60')));
  assert.equal(ci.percentil([1, 2, 3, 4], 2.5), 50);
  assert.equal(ci.percentil([1, 2, 3, 4], 2), 37.5);
});

// ── Decisión 46 ────────────────────────────────────────────────────────────────
test('decisión 46: nivel calculado por registros y factor por la regla literal del §3.6.2', () => {
  const doc = ci.cargar();
  assert.equal(ci.nivelPorRegistros(doc, 0).nivel, 'I');
  assert.equal(ci.nivelPorRegistros(doc, 9).nivel, 'I');
  assert.equal(ci.nivelPorRegistros(doc, 10).nivel, 'II');
  assert.equal(ci.nivelPorRegistros(doc, 25).nivel, 'II');
  assert.equal(ci.nivelPorRegistros(doc, 26).nivel, 'III');
  const scs = ci.metodosMotorScs(QP_C3);
  // Hoy el motor calcula una sola naturaleza (hidrograma sintético SCS) → nivel I ×2 aunque haya sensibilidad.
  const dn = ci.disenoNormativo(doc, scs, 0, true);
  assert.equal(dn.nivel, 'I');
  assert.deepEqual(dn.naturalezas_motor, ['hidrograma_sintetico']);
  assert.equal(dn.factor, 2);
  assert.match(dn.motivo_factor, /sin ≥ 2 naturalezas calculadas por el motor \(tiene 1\)/);
  assert.match(dn.cita, /p\. 3-75/);
  const f = dn.filas.find(x => x.tr === '100');
  assert.equal(f.estimacion_central_m3s, 135.6);
  assert.equal(f.envolvente_m3s, 135.6);
  assert.equal(f.q_diseno_normativo_m3s, 271.2);
  for (const x of dn.filas) assert.equal(x.q_diseno_normativo_m3s, Math.round(2 * x.estimacion_central_m3s * 100) / 100);
  assert.equal(ci.disenoNormativo(doc, scs, 0, false).factor, 2);
  assert.match(ci.disenoNormativo(doc, scs, 0, false).motivo_factor, /ni sensibilidad registrada/);
  assert.equal(ci.disenoNormativo(doc, scs, 15, true).factor, 1.5);
  assert.equal(ci.disenoNormativo(doc, scs, 30, false).factor, 1);
  // Regla literal con dos naturalezas calculadas por el motor (caso futuro): ×1 solo con sensibilidad.
  const dos = [...scs, { id: 'motor_racional', metodo: 'racional (hipotético)', naturaleza: 'racional',
    qp: QP_C3.map(r => ({ Tr: r.Tr, Qp_m3s: r.Qp_m3s * 1.1 })) }];
  assert.equal(ci.disenoNormativo(doc, dos, 0, true).factor, 1);
  assert.equal(ci.disenoNormativo(doc, dos, 0, true).filas.at(-1).envolvente_metodo, 'motor_racional');
  assert.equal(ci.disenoNormativo(doc, dos, 0, false).factor, 2);
  assert.equal(ci.sensibilidadEnTormenta(TORM_CON_SENS), true);
  assert.equal(ci.sensibilidadEnTormenta({ arc: { sensibilidad: [{ arc: 'II' }] } }), false);
});

test('decisión 46: ningún valor de la nube de terceros entra al normativo', () => {
  const doc = ci.cargar();
  const scs = ci.metodosMotorScs(QP_C3);
  const dn = ci.disenoNormativo(doc, scs, 0, true);
  assert.equal(dn.nube_de_terceros_en_normativo, false);
  const idsNube = new Set(doc.nube.map(s => s.id));
  assert.ok(dn.filas.every(x => x.envolvente_metodo === 'hidroflow_scs_cn' && !idsNube.has(x.envolvente_metodo)));
  // Ningún Q normativo coincide con un valor de la nube (antes: 473,56 de la corrida 3 del PIOM).
  const valoresNube = new Set(doc.nube.flatMap(s => s.q_centesimas_m3s.map(q => q / 100)));
  assert.ok(dn.filas.every(x => !valoresNube.has(x.envolvente_m3s)));
  // Multiplicar la nube por 10 o vaciarla no cambia el normativo.
  const inflada = { ...doc, nube: doc.nube.map(s => ({ ...s, q_centesimas_m3s: s.q_centesimas_m3s.map(q => 10 * q) })) };
  assert.deepEqual(ci.disenoNormativo(inflada, scs, 0, true).filas, dn.filas);
  assert.deepEqual(ci.disenoNormativo({ ...doc, nube: [] }, scs, 0, true).filas, dn.filas);
  // Una serie de la nube no puede pasarse como método del motor.
  const c3 = doc.nube.find(s => s.id === 'piom_t217_corrida_3');
  assert.throws(() => ci.disenoNormativo(doc, [...scs, { id: c3.id, naturaleza: 'hidrograma_sintetico',
    qp: c3.tr.map((t, i) => ({ Tr: t, Qp_m3s: c3.q_centesimas_m3s[i] / 100 })) }], 0, true), /nube de terceros/);
  assert.throws(() => ci.disenoNormativo(doc, [], 0, true), /sin métodos/);
});

// ── Decisión 47: árbol ─────────────────────────────────────────────────────────
test('decisión 47: árbol anidado de la tabla 2.15, restos ≥ 0 y cierre de área ±0,5 %', () => {
  const doc = ci.cargar();
  const a = ci.arbolSubcuencas(doc);
  assert.equal(a.total_centesimas_km2, 5099);
  assert.equal(a.residual_centesimas_km2, 743);   // 50,99 − 43,56
  assert.equal(a.hojas.length, 27);
  assert.ok(a.cierre_ok);
  assert.equal(a.cierre_area_rel, 0);
  const restos = Object.fromEntries(a.hojas.filter(h => h.tipo === 'resto_microcuenca').map(h => [h.nombre, h.area_centesimas_km2]));
  assert.deepEqual(restos, { 'La Gómez (resto)': 67, 'La García (resto)': 48, 'La Puerta (resto)': 39,
    'La Merced (resto)': 32, 'El Hato (resto)': 117 });
  const roto = JSON.parse(JSON.stringify(doc));
  roto.subcuencas.find(s => s.nombre === 'La Corcovada').area_centesimas_km2 = 400;   // hijos > padre
  assert.throws(() => ci.arbolSubcuencas(roto), /no anidada|supera su área/);
});

// ── Chicago ───────────────────────────────────────────────────────────────────
test('Chicago: la lluvia de cada ventana alrededor del pico es τ·i(τ) y el total es P(D)', async () => {
  const rp = await rpMod();
  const params = resolverEstacion('SAN CRISTOBAL').est.params;
  for (const r of [0.3, 0.5]) {
    const M = rp.masaChicago(params, 100, 120, r);
    const tp = r * 120;
    for (const tau of [10, 30, 60, 120]) {
      const ventana = M(tp + (1 - r) * tau) - M(tp - r * tau);
      cerca(ventana, (tau / 60) * rp.intensidadIdf(params, tau, 100), 1e-9, `r ${r} τ ${tau}`);
    }
  }
  const b = rp.hietogramaChicago({ params, Tr: 100, durMin: 120, dtBloqueMin: 10, r: 0.5, arf: 0.9 });
  assert.equal(b.length, 12);
  cerca(b.reduce((s, x) => s + x, 0), 0.9 * 2 * rp.intensidadIdf(params, 120, 100), 1e-9);
  assert.throws(() => rp.masaChicago(params, 100, 120, 1), /r \(posición del pico\)/);
});

// ── 47a: equivalencia de cálculo contra una referencia independiente ─────────
// Referencia escrita aquí, sin importar código del motor: SCS-CN con Ia explícita, HU adimensional de NEH-630
// (tabla 16-1 leída del dato gobernado, interpolación lineal, Tp = Δt/2 + 0,6·Tc, qp = 484/645,33·A·1000/(3600·Tp),
// normalizado a 1 mm), convolución, tránsito Lag con interpolación lineal y suma.
function referencia({ grupos, directos, incrementos, dtMin }) {
  const tabla = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_HU_NEH630_T16_1.json'), 'utf-8')).tabla;
  const qq = (x) => {
    const X = x * 1000;
    if (X <= 0 || X >= tabla[tabla.length - 1][0]) return 0;
    let i = 0;
    while (tabla[i + 1][0] < X) i++;
    const [x0, y0] = tabla[i], [x1, y1] = tabla[i + 1];
    return (y0 + (y1 - y0) * (X - x0) / (x1 - x0)) / 1000;
  };
  const hu = (A, tcH) => {
    const tp = dtMin / 120 + 0.6 * tcH;
    const qp = (484 / 645.33) * A * 1000 / (3600 * tp);
    const n = Math.ceil(5 * tp / (dtMin / 60) - 1e-9) + 1;
    const u = [];
    for (let i = 0; i < n; i++) u.push(qp * qq((i * dtMin / 60) / tp));
    const vol = u.reduce((s, x) => s + x * dtMin * 60, 0);
    return u.map(x => x * A * 1000 / vol);
  };
  const sub = ({ areaKm2, tcH, cn, iaMm }) => {
    const S = 25400 / cn - 254;
    const ia = iaMm ?? 0.2 * S;
    let P = 0, prev = 0;
    const pe = incrementos.map((d) => { P += d; const e = P > ia ? (P - ia) ** 2 / (P - ia + S) : 0; const x = e - prev; prev = e; return x; });
    const u = hu(areaKm2, tcH);
    const q = new Array(pe.length + u.length - 1).fill(0);
    pe.forEach((p, j) => u.forEach((v, k) => { q[j + k] += p * v; }));
    return q;
  };
  const enT = (s, x) => { const i = Math.floor(x), f = x - i; const a = s[i] ?? 0, b = s[i + 1] ?? 0; return x < 0 ? 0 : (1 - f) * a + f * b; };
  const salida = [];
  for (const g of grupos) {
    const hs = g.miembros.map(sub);
    const L = Math.max(...hs.map(h => h.length));
    const conf = Array.from({ length: L }, (_, i) => hs.reduce((s, h) => s + (h[i] ?? 0), 0));
    const k = g.lagMin / dtMin;
    salida.push(Array.from({ length: L + Math.ceil(k) + 1 }, (_, i) => enT(conf, i - k)));
  }
  for (const d of directos) salida.push(sub(d));
  const L = Math.max(...salida.map(s => s.length));
  const Q = Array.from({ length: L }, (_, i) => salida.reduce((s, h) => s + (h[i] ?? 0), 0));
  return { Q, qp: Math.max(...Q) };
}

test('47a: el motor reproduce la referencia independiente con forzante y parámetros idénticos', async () => {
  const rp = await rpMod();
  const { construirModelo } = require('../reproduccion_piom.cjs');
  const doc = ci.cargar();
  const arbol = ci.arbolSubcuencas(doc);
  // Forzante común: IDF San Cristóbal gobernada (HF_IDF_RED_EPM_2024), ARF = 1,0.
  const params = resolverEstacion('SAN CRISTOBAL').est.params;
  for (const dtMin of [0.5, 2]) {
    const inc = rp.refinar(rp.hietogramaChicago({ params, Tr: 100, durMin: 120, dtBloqueMin: 10, r: 0.5, arf: 1 }), 10, dtMin);
    const modelo = construirModelo(arbol, { transito: true, iaExplicita: true, cnUniforme: null, cnNull: 70,
      cnRes: 89, iaRes: 6.5, tcResidualH: 1.3 });
    const m = rp.simularArbol({ ...modelo, incrementos: inc, dtMin });
    const ref = referencia({ ...modelo, incrementos: inc, dtMin });
    // Tolerancia: misma discretización en los dos cálculos; solo difiere el orden de las sumas en coma flotante.
    cerca(m.qp, ref.qp, 1e-9 * ref.qp, `Qp Δt ${dtMin}`);
    const L = Math.min(m.Q.length, ref.Q.length);
    for (let i = 0; i < L; i += 7) cerca(m.Q[i], ref.Q[i], 1e-9 * ref.qp, `Q[${i}] Δt ${dtMin}`);
    // Con Ia = 0,2·S (sin Ia explícita) la referencia también coincide.
    const m2 = rp.simularArbol({ ...construirModelo(arbol, { transito: false, iaExplicita: false, cnUniforme: 69.1476,
      tcResidualH: 1.3 }), incrementos: inc, dtMin });
    const r2 = referencia({ ...construirModelo(arbol, { transito: false, iaExplicita: false, cnUniforme: 69.1476,
      tcResidualH: 1.3 }), incrementos: inc, dtMin });
    cerca(m2.qp, r2.qp, 1e-9 * r2.qp, `Qp Ia 0,2S Δt ${dtMin}`);
  }
});

// ── 47b: reproducción numérica de Q100 = 473,56 m³/s — CERRADA, no ejecutable por diseño ──
// Motivo: la IDF San Cristóbal 2701046 (EEPPM, 1990), citada en el PIOM La Iguaná, parte 2, p. 2-74, no tiene
// registro verificable disponible. Reproducir numéricamente el PIOM no es objetivo; la verificación del motor es
// 47a. Esta prueba no reproduce nada: comprueba que el cierre esté declarado en el dato gobernado y en la salida.
test('47b: cerrada_fuente_historica_no_disponible (no ejecutable por diseño; IDF EEPPM 1990, PIOM p. 2-74)', async () => {
  const doc = JSON.parse(fs.readFileSync(path.join(DATOS, 'HF_CONTRASTE_IGUANA.json'), 'utf-8'));
  const e = doc.corrida_3.estado_47b;
  assert.equal(e.estado, 'cerrada_fuente_historica_no_disponible');
  assert.match(e.cita, /p\. 2-74/);
  assert.match(e.cita, /EEPPM, 1990/);
  assert.match(e.motivo, /registro verificable/);
  assert.match(doc.decisiones['47'], /verificación del motor es 47a/);
  const { correr, Q100_PIOM } = require('../reproduccion_piom.cjs');
  const r = await correr(['--cn-gobernado', '69.1476', '--cn-origen', 'CN de C3 (provisional)', '--lcp-div', '15.6665']);
  assert.equal(r['47b'].estado, e.estado);
  assert.equal(r['47b'].ejecutable, false);
  assert.equal(r['47b'].cita, e.cita);
  assert.equal(r['47b'].q100_piom_m3s, Q100_PIOM);
  assert.equal(r['47a'].verificacion_del_motor, true);
});

test('atribución: etiqueta de forzante sustituto en la salida y registro de lo no publicado', async () => {
  const { correr, ETIQUETA } = require('../reproduccion_piom.cjs');
  const r = await correr(['--cn-gobernado', '69.1476', '--cn-origen', 'CN de C3 (provisional)', '--lcp-div', '15.6665']);
  assert.ok(r['47b'].no_publicado_en_fuente.some(f => f.includes('EEPPM, 1990')));
  assert.ok(r['47b'].no_publicado_en_fuente.some(f => f.includes('Chow 1994, p. 464')));
  assert.ok(r['47b'].no_publicado_en_fuente.some(f => f.includes('sedimentos')));
  assert.match(ETIQUETA, /NO es reproducción PIOM/);
  assert.equal(r.atribucion.etiqueta, ETIQUETA);
  assert.equal(r['47b'].con_forzante_sustituto.etiqueta, ETIQUETA);
  assert.deepEqual(r.atribucion.acumulada.map(p => p.paso), ['base', 'ia', 'cn', 'agregado', 'area', 'tc', 'tormenta']);
  // El último paso usa las entradas de HidroFlow: Q100 del orden del de diseño con CN de C3 (135,60, §7.8).
  assert.ok(r.atribucion.acumulada.at(-1).q100_m3s > 100 && r.atribucion.acumulada.at(-1).q100_m3s < 170);
  assert.ok(r['47b'].tolerancia_discretizacion > 0 && r['47b'].tolerancia_discretizacion < 0.1);
  await assert.rejects(correr(['--lcp-div', '15.6665']), /--cn-gobernado/);
});

// ── Chicago e Ia explícita no son valores por defecto ─────────────────────────
test('el motor de diseño no usa Chicago ni Ia explícita; --contraste-iguana solo añade contraste_caudales.json', () => {
  const src = fs.readFileSync(CLI, 'utf-8');
  assert.ok(!/require\([^)]*reproduccion/.test(src) && !/import\([^)]*reproduccionPiom/.test(src));
  const engine = fs.readFileSync(path.join(APP, 'src', 'services', 'hidroEngine.js'), 'utf-8');
  assert.match(engine, /SCS_ABSTRACCION_LAMBDA = 0\.2;/);
  const correrCli = (extra) => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c3_8_cli_'));
    fs.copyFileSync(PARAMETROS, path.join(dir, 'parametros.json'));
    fs.writeFileSync(path.join(dir, 'lcp_div.json'), JSON.stringify({ valor_km: 15.6665 }));
    const r = spawnSync(process.execPath, [CLI, '--entrada', path.join(dir, 'parametros.json'), '--salida',
      path.join(dir, 'ContratoCuenca.json'), '--cn', '88', '--impermeable', '15', '--amc', 'II', '--estacion',
      'SAN CRISTOBAL', '--duracion-min', '180', '--dt', '5', ...extra], { encoding: 'utf-8' });
    assert.equal(r.status, 0, r.stderr);
    return dir;
  };
  const a = correrCli([]);
  const b = correrCli(['--contraste-iguana']);
  assert.ok(!fs.existsSync(path.join(a, 'contraste_caudales.json')));
  const sinFecha = (d) => { const x = JSON.parse(fs.readFileSync(path.join(d, 'ContratoCuenca.json'), 'utf-8')); delete x.fecha; delete x.entrada_hf_geo; return x; };
  assert.deepEqual(sinFecha(a), sinFecha(b));
  assert.equal(fs.readFileSync(path.join(a, 'tormenta_diseno.json'), 'utf-8'), fs.readFileSync(path.join(b, 'tormenta_diseno.json'), 'utf-8'));
  const c = JSON.parse(fs.readFileSync(path.join(b, 'contraste_caudales.json'), 'utf-8'));
  assert.equal(c.contraste_nube.naturaleza_del_resultado, 'contraste (no validación)');
  assert.equal(c.diseno_normativo.nivel, 'I');
  assert.equal(c.registros_caudal.anios_con_registro, 0);
  assert.equal(c.diseno_normativo.sensibilidad_registrada, true);
  // Salida de la CLI: naturalezas del motor, nivel, factor y cita; normativo = 2 × estimación central.
  assert.deepEqual(c.diseno_normativo.naturalezas_motor, ['hidrograma_sintetico']);
  assert.equal(c.diseno_normativo.factor, 2);
  assert.match(c.diseno_normativo.cita, /p\. 3-75/);
  for (const x of c.diseno_normativo.filas) assert.equal(x.envolvente_metodo, 'hidroflow_scs_cn');
});
