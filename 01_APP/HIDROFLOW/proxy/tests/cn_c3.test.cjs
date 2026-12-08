/**
 * Pruebas R4-C3-5: CN en el motor sin valor por defecto (node:test, sin dependencias).
 *
 *   node --test proxy/tests/cn_c3.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * Caminos: CN de C3 provisional aceptado; provisional sin aceptación → error; --cn manual;
 * --impermeable con CN de C3 → error; sin CN → error; cn.json con SHA-256 distinto → error;
 * calcCNdinamico sin mezcla con CN 98 para el CN de C3; servidor HTTP → 400.
 * Decisiones 31 y 32 (R4-C3-6, R4-C3-7): el motor vuelve a calcular (a)-(d) con los archivos gobernados y la
 * evidencia: sin corrida → provisional y nombra b, c, d; con la copia de tormenta_diseno.json (b) y el contraste
 * POMCA (d) solo falta (c); (d) sin correspondencia demostrada cuenta; estado registrado distinto del calculado,
 * archivo de condiciones antiguo o alterado, copia de evidencia alterada y contraste alterado → código 2.
 * Entrada: parametros.json de La Iguana de la evidencia de C3 (docs/hidrologia/R4_C3/salidas).
 */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawn, spawnSync } = require('child_process');

const PROXY = path.resolve(__dirname, '..');
const APP = path.resolve(PROXY, '..');
const REPO = path.resolve(APP, '..', '..');
const CLI = path.join(PROXY, 'hf_hydro_cli.cjs');
const DATOS = path.join(REPO, '07_TOOLBOX', 'datos_gobernados');
const PARAMETROS = path.join(REPO, 'docs', 'hidrologia', 'R4_C3', 'salidas', 'parametros_IGUANA.json');
const { resolverCN, CNError } = require('../cn_origen.cjs');

const sha = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');

const IDS_TABLAS = ['HF_CN_CATALOGO_TR55', 'HF_CN_MAPEO_CORINE_N3', 'HF_HSG_UCS', 'HF_FUENTES_CN', 'HF_CN_CONDICIONES_D31',
  'HF_POMCA_CAUDALES_MAX', 'HF_EVENTOS_QP_OBSERVADOS', 'HF_ARC_NEH630_T10_1'];
const COB = 'cobertura_amva_2022_2023';
const CN4D = 69.1476;
const QP = { 2.33: 32.7, 5: 51.32, 10: 68.53, 25: 92.62, 50: 112.02, 100: 132.43 };   // La Iguana, C3, R4-C4-3
const EVIDENCIA_B = 'evidencia_b_tormenta_diseno.json';
const leerJson = (p) => JSON.parse(fs.readFileSync(p, 'utf-8'));

/** Copia de datos_gobernados (carpeta temporal); a: cobertura AMVA admisible en HF_FUENTES_CN. */
function datosD31({ a = false } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c3_7_datos_'));
  // Toda la carpeta: HF_DATOS_GOBERNADOS también resuelve la red IDF de hf_hydro_cli.
  fs.cpSync(DATOS, dir, { recursive: true });
  if (a) {
    const f = leerJson(path.join(dir, 'HF_FUENTES_CN.json'));
    Object.assign(f.fuentes.find((x) => x.id === COB), { admisible: true, estado: 'admisible', motivos_no_admisible: [] });
    fs.writeFileSync(path.join(dir, 'HF_FUENTES_CN.json'), JSON.stringify(f, null, 2));
  }
  return dir;
}

/** tormenta_diseno.json con la estructura del motor (R4-C4-3) y la conversión ARC verificada. */
function tormenta(datos, cn = CN4D) {
  const arc = leerJson(path.join(datos, 'HF_ARC_NEH630_T10_1.json'));
  const trs = [2.33, 5, 10, 25, 50, 100];
  const porTr = (f) => trs.map((Tr) => ({ Tr, Ptotal_mm: 50, Pe_total_mm: 10, Qp_m3s: +(QP[Tr] * f).toFixed(2) }));
  return {
    duracion_origen: 'tc', dt_origen: 'convergencia', qp_diseno: trs.map((Tr) => ({ Tr, Qp_m3s: QP[Tr] })),
    arc: { arc_diseno: 'II', cn_base: cn,
      conversion: { id: 'HF_ARC_NEH630_T10_1', sha256_contenido: arc.sha256_contenido,
        verificacion_dato_gobernado: { sha256_contenido: arc.sha256_contenido } },
      sensibilidad: [['I', 0.2], ['II', 1], ['III', 2.2]].map(([x, f]) => ({ arc: x, es_diseno: x === 'II', cn_efectivo: 1, por_tr: porTr(f) })) },
  };
}

/** Correspondencia como la escribe hf_geo.contraste_pomca (La Iguana 97 %/96,88 %; V2 98,54 %/77,66 %). */
function correspondencia(corresponde = true) {
  const m = corresponde
    ? { codigo_nss: '2701-01-076', nombre: 'Q. LA IGUANÁ', fraccion_cuenca_hidroflow_pct: 97, fraccion_subcuenca_pomca_pct: 96.88 }
    : { codigo_nss: '2701-01-136', nombre: 'Q. SANTA ELENA', fraccion_cuenca_hidroflow_pct: 98.54, fraccion_subcuenca_pomca_pct: 77.66 };
  return { corresponde, criterio: { fraccion_min_cuenca_hidroflow_pct: 90, fraccion_min_subcuenca_pomca_pct: 90 },
    subcuenca: corresponde ? { codigo_nss: m.codigo_nss, nombre: m.nombre } : null, candidatos: [m] };
}

/**
 * Bloque condiciones_d31 tal como lo escribe hf_geo.producir_cn (decisión 32): estados calculados con la
 * evidencia. torm: tormenta (o null); corr: correspondencia (o null).
 */
function bloqueD31(datos, { torm = null, corr = null, shaTorm = null } = {}) {
  const f = leerJson(path.join(datos, 'HF_FUENTES_CN.json')).fuentes.find((x) => x.id === COB);
  const pomca = leerJson(path.join(datos, 'HF_POMCA_CAUDALES_MAX.json'));
  const est = { a: f.admisible ? 'cumplida' : 'pendiente', b: torm ? 'cumplida' : 'pendiente', c: 'pendiente' };
  const evD = { dato_pomca: { sha256_contenido: pomca.sha256_contenido }, correspondencia: corr };
  if (!corr) est.d = 'pendiente';
  else if (!corr.corresponde) est.d = 'no_disponible_demostrado';
  else if (!torm) est.d = 'pendiente';
  else {
    est.d = 'cumplida';
    const s = pomca.subcuencas.find((x) => x.codigo_nss === corr.subcuenca.codigo_nss);
    const qPo = Object.fromEntries(pomca.tr.map((tr, i) => [String(Number(tr)), s.q_centesimas_m3s[i] / 100]));
    evD.contraste = { filas: torm.qp_diseno.filter((r) => qPo[String(r.Tr)] !== undefined).map((r) => {
      const q = qPo[String(r.Tr)];
      const razon = +(r.Qp_m3s / q).toFixed(3);
      return { tr: r.Tr, q_pomca_m3s: q, q_hidroflow_m3s: r.Qp_m3s, razon, advertencia: razon > 2 || razon < 0.5 };
    }) };
  }
  const motivo = { a: 'cobertura no admisible', b: 'sin tormenta_diseno.json de una corrida del motor con este CN',
    c: 'pendiente: sin eventos registrados', d: 'falta el contraste' };
  const condiciones = ['a', 'b', 'c', 'd'].map((id) => ({ id, evaluacion: 'calculada', estado: est[id],
    motivo: ['cumplida', 'no_disponible_demostrado'].includes(est[id]) ? null : motivo[id],
    evidencia: id === 'b' && torm ? { sha256: shaTorm } : id === 'd' ? evD : {} }));
  const faltantes = condiciones.filter((x) => !(x.id === 'd' ? ['cumplida', 'no_disponible_demostrado'] : ['cumplida']).includes(x.estado)).map((x) => x.id);
  return { decision: 31, archivo: 'HF_CN_CONDICIONES_D31.json', cobertura_id: COB, cuenca_sha256: 'a'.repeat(64),
    condiciones, faltantes };
}

function caso({ estado = null, mutar = null, datos = DATOS, torm = null, corr = null } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c3_5_'));
  fs.copyFileSync(PARAMETROS, path.join(dir, 'parametros.json'));
  fs.writeFileSync(path.join(dir, 'lcp_div.json'), JSON.stringify({ valor_km: 15.6665 }));
  fs.writeFileSync(path.join(dir, 'hsg_cn.json'), '{"producto":"HF_HSG_CN_CUENCA"}\n');
  const tablas = {};
  for (const id of IDS_TABLAS) {
    const archivo = `${id}.json`;
    tablas[id] = { version: 'x', sha256_contenido: 'x', archivo, sha256_archivo: sha(path.join(datos, archivo)) };
  }
  let shaTorm = null;
  if (torm) {
    fs.writeFileSync(path.join(dir, EVIDENCIA_B), JSON.stringify(torm, null, 1));
    shaTorm = sha(path.join(dir, EVIDENCIA_B));
  }
  const d31 = bloqueD31(datos, { torm, corr, shaTorm });
  estado = estado || (d31.faltantes.length ? 'provisional' : 'admisible');
  const cn = {
    producto: 'HF_CN_CUENCA', unidad: 'R4-C3-4', estado,
    motivo_estado: estado === 'provisional' ? ["cobertura 'cobertura_amva_2022_2023' no admisible (pendiente): falta documento fuente (decisión 7)"] : [],
    cn: { valor: 69.15, valor_4d: CN4D, condicion_humedad: 'AMC II', fuente: 'coberturas_hsg' },
    pct_impermeable_derivado: { valor: 25.66, uso: 'solo informativo' },
    suelo: { id: 'suelo_pomca_aburra_2017', rol: 'principal', fuente: 'POMCA 1:25.000', secundaria: false },
    tablas,
    salidas_c3_3: { 'hsg_cn.json': { archivo: 'hsg_cn.json', sha256: sha(path.join(dir, 'hsg_cn.json')) } },
    condiciones_d31: d31,
    sensibilidades: [{ id: 'ZU_C', cn: 69.0 }], advertencias: ['prueba'],
  };
  if (torm) cn.evidencias_d31 = { b: { archivo: EVIDENCIA_B, sha256: shaTorm, origen: 'tormenta_diseno.json' } };
  if (mutar) mutar(cn, dir);
  fs.writeFileSync(path.join(dir, 'cn.json'), JSON.stringify(cn));
  return dir;
}

function correr(dir, ...extra) {
  return correrCon({}, dir, ...extra);
}

function correrCon(env, dir, ...extra) {
  const r = spawnSync(process.execPath, [CLI, '--entrada', path.join(dir, 'parametros.json'),
    '--salida', path.join(dir, 'ContratoCuenca.json'), '--estacion', 'SAN CRISTOBAL', ...extra],
  { encoding: 'utf-8', cwd: APP, env: { ...process.env, ...env } });
  const leer = (n) => (fs.existsSync(path.join(dir, n)) ? JSON.parse(fs.readFileSync(path.join(dir, n), 'utf-8')) : null);
  return { status: r.status, stderr: r.stderr, stdout: r.stdout, contrato: leer('ContratoCuenca.json'), origen: leer('cn_origen.json') };
}

// ── Motor ─────────────────────────────────────────────────────────────────────
test('calcCNdinamico: CN de C3 sin mezcla con CN 98; heredado sin cambios', async () => {
  const e = await import('file://' + path.join(APP, 'src', 'services', 'hidroEngine.js'));
  assert.equal(e.calcCNdinamico({ amcActual: 'II', porcentajeImpermeable: 15, cnBase: 88 }), 89.5);
  assert.equal(e.calcCNdinamico({ amcActual: 'II', cnBase: 69.1476, origenCN: e.ORIGEN_CN_C3 }), 69.1);
  assert.equal(e.calcCNdinamico({ amcActual: 'III', cnBase: 69.1476, origenCN: e.ORIGEN_CN_C3 }),
    +e.cnIIaCNIII(69.1476).toFixed(1));
  assert.throws(() => e.calcCNdinamico({ amcActual: 'II', porcentajeImpermeable: 15, cnBase: 69.15, origenCN: 'c3' }), /doble conteo/);
  assert.throws(() => e.calcCNdinamico({ amcActual: 'II', porcentajeImpermeable: 0, cnBase: 69.15, origenCN: 'c3' }), /doble conteo/);
  assert.throws(() => e.calcCNdinamico({ amcActual: 'II', cnBase: undefined, origenCN: 'c3' }), /no numérico/);
});

// ── hf_hydro_cli ──────────────────────────────────────────────────────────────
test('sin --cn y sin --cn-json → código 2 con las dos opciones', () => {
  const r = correr(caso());
  assert.equal(r.status, 2);
  assert.match(r.stderr, /ERROR: CN: Falta el CN: no hay valor por defecto/);
  assert.match(r.stderr, /--cn <valor> --impermeable/);
  assert.match(r.stderr, /--aceptar-cn-provisional/);
  assert.equal(r.contrato, null);
});

test('CN de C3 provisional sin aceptación → código 2 que dice por qué', () => {
  const dir = caso();
  const r = correr(dir, '--cn-json', path.join(dir, 'cn.json'));
  assert.equal(r.status, 2);
  assert.match(r.stderr, /provisional y no se usa por defecto \(decisión 7\)/);
  assert.match(r.stderr, /Faltan condiciones de la decisión 31: \(a\) cobertura principal/);
  assert.match(r.stderr, /no admisible/);
  assert.match(r.stderr, /--cn <valor> --impermeable/);
  assert.equal(r.contrato, null);
});

test('CN de C3 provisional aceptado → sin mezcla, registrado como provisional con SHA-256', () => {
  const dir = caso();
  const r = correr(dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 0, r.stderr);
  const c = r.contrato.cn;
  assert.equal(c.cnBase, 69.1476);
  assert.equal(c.cnEfectivo, 69.1);                        // AMC II, mezcla 0
  assert.equal(c.porcentajeImpermeable, 0);
  assert.equal(c.origen, 'c3');
  assert.equal(c.estado, 'provisional');
  assert.equal(c.aceptacion_cn_provisional, true);
  assert.equal(c.cn_json_sha256, sha(path.join(dir, 'cn.json')));
  assert.match(c.trazabilidad, /provisional \(aceptado con --aceptar-cn-provisional\)/);
  const o = r.origen;
  assert.equal(o.origen, 'c3');
  assert.equal(o.estado, 'provisional');
  assert.equal(o.aceptacion_cn_provisional, true);
  assert.equal(o.pct_impermeable_mezcla, 0);
  assert.equal(o.pct_impermeable_derivado.valor, 25.66);
  assert.equal(o.amc, 'II');
  assert.equal(o.amc_origen, 'por_defecto');
  assert.equal(o.cn_json.sha256, sha(path.join(dir, 'cn.json')));
  assert.equal(o.hsg_cn.sha256, sha(path.join(dir, 'hsg_cn.json')));
  assert.equal(o.tablas.HF_HSG_UCS.sha256_archivo, sha(path.join(DATOS, 'HF_HSG_UCS.json')));
  assert.equal(o.suelo.fuente, 'POMCA 1:25.000');
  assert.deepEqual(o.sensibilidades, [{ id: 'ZU_C', cn: 69.0 }]);
  const arbol = JSON.parse(fs.readFileSync(path.join(dir, 'decision_tree.json'), 'utf-8'));
  const cnTree = arbol.resultados.find(x => x.resultado === 'CN');
  assert.equal(cnTree.metodoAdoptado, 'SCS-CN (CN de coberturas × HSG, C3)');
  assert.equal(cnTree.metodosConsiderados.find(m => m.id === 'impermeable_mezcla').estado, 'no_aplicado');
  assert.doesNotMatch(JSON.stringify(arbol), /default 88|catálogo \(88\)/);
});

// ── Decisiones 31 y 32 ────────────────────────────────────────────────────────
test('decisión 32: (a) cumplida, sin corrida → provisional; exige aceptación y nombra b, c, d', () => {
  const datos = datosD31({ a: true });
  const env = { HF_DATOS_GOBERNADOS: datos };
  const dir = caso({ datos, corr: correspondencia() });
  assert.deepEqual(leerJson(path.join(dir, 'cn.json')).condiciones_d31.faltantes, ['b', 'c', 'd']);
  let r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'));
  assert.equal(r.status, 2);
  assert.match(r.stderr, /Faltan condiciones de la decisión 31: \(b\) [^·]*: sin tormenta_diseno\.json[^·]*· \(c\) [^·]*: pendiente: sin eventos registrados · \(d\)/);
  assert.doesNotMatch(r.stderr, /\(a\) cobertura/);
  r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.origen.estado, 'provisional');
  assert.equal(r.origen.aceptacion_cn_provisional, true);
  assert.deepEqual(r.contrato.cn.condiciones_d31_faltantes, ['b', 'c', 'd']);
  assert.match(r.contrato.cn.trazabilidad, /Decision 31: faltan b, c, d/);
});

test('decisión 32: con la evidencia (b) y el contraste POMCA (d) solo falta (c); (d) sin correspondencia cuenta', () => {
  const datos = datosD31({ a: true });
  const env = { HF_DATOS_GOBERNADOS: datos };
  for (const corresponde of [true, false]) {
    const dir = caso({ datos, torm: tormenta(datos), corr: correspondencia(corresponde) });
    const d31 = leerJson(path.join(dir, 'cn.json')).condiciones_d31;
    assert.deepEqual(d31.faltantes, ['c']);
    assert.equal(d31.condiciones[3].estado, corresponde ? 'cumplida' : 'no_disponible_demostrado');
    let r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'));
    assert.equal(r.status, 2);
    assert.match(r.stderr, /Faltan condiciones de la decisión 31: \(c\) [^·]*: pendiente: sin eventos registrados\./);
    r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
    assert.equal(r.status, 0, r.stderr);
    assert.deepEqual(r.contrato.cn.condiciones_d31_faltantes, ['c']);
  }
});

test('decisión 32: estado registrado distinto del calculado → código 2', () => {
  const datos = datosD31({ a: true });
  const env = { HF_DATOS_GOBERNADOS: datos };
  // (c) declarada cumplida: hoy no puede cumplirse (sin eventos ni criterios adoptados)
  let dir = caso({ datos, torm: tormenta(datos), corr: correspondencia(), mutar: (cn) => {
    cn.condiciones_d31.condiciones[2].estado = 'cumplida'; cn.condiciones_d31.faltantes = []; cn.estado = 'admisible'; } });
  let r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'));
  assert.equal(r.status, 2);
  assert.match(r.stderr, /condición \(c\) registrada como cumplida; calculada con HF_CN_CONDICIONES_D31 y sus evidencias: pendiente \(decisión 32\)/);
  // (b) declarada cumplida sin copia de tormenta_diseno.json
  dir = caso({ datos, corr: correspondencia(), mutar: (cn) => { cn.condiciones_d31.condiciones[1].estado = 'cumplida'; } });
  r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /condición \(b\) registrada como cumplida; .*: pendiente/);
  // corrida con otro CN → (b) pendiente
  dir = caso({ datos, torm: tormenta(datos, 88), corr: correspondencia() });
  r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /condición \(b\) registrada como cumplida; .*: pendiente/);
  // (d) no disponible con fracciones que sí corresponden
  dir = caso({ datos, corr: correspondencia(), mutar: (cn) => { cn.condiciones_d31.condiciones[3].evidencia.correspondencia.corresponde = false; } });
  r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /la correspondencia registrada no se sigue de las fracciones/);
  // tabla de contraste alterada
  dir = caso({ datos, torm: tormenta(datos), corr: correspondencia(), mutar: (cn) => {
    cn.condiciones_d31.condiciones[3].evidencia.contraste.filas.find((f) => f.tr === 2.33).razon = 1.5; } });
  r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /la tabla de contraste no coincide en Tr 2\.33/);
  // con los datos del repo ((a) no admisible), un cn.json "admisible" tampoco entra
  dir = caso({ estado: 'admisible', mutar: (cn) => { cn.condiciones_d31.faltantes = []; } });
  assert.equal(correr(dir, '--cn-json', path.join(dir, 'cn.json')).status, 2);
});

test('decisión 32: copia de la evidencia (b) alterada o ausente → código 2', () => {
  const datos = datosD31({ a: true });
  const env = { HF_DATOS_GOBERNADOS: datos };
  const dir = caso({ datos, torm: tormenta(datos), corr: correspondencia() });
  fs.appendFileSync(path.join(dir, EVIDENCIA_B), ' ');
  let r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /evidencia_b_tormenta_diseno\.json: SHA-256 .* distinto del registrado/);
  fs.rmSync(path.join(dir, EVIDENCIA_B));
  r = correrCon(env, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /evidencia de la condición \(b\)/);
});

test('decisión 32: HF_CN_CONDICIONES_D31.json alterado o con estados declarados → código 2; cn.json sin condiciones_d31 → código 2', () => {
  const datos = datosD31({ a: true });
  const dir = caso({ datos, torm: tormenta(datos), corr: correspondencia() });
  fs.appendFileSync(path.join(datos, 'HF_CN_CONDICIONES_D31.json'), ' ');
  let r = correrCon({ HF_DATOS_GOBERNADOS: datos }, dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /otra versión de HF_CN_CONDICIONES_D31\.json/);
  // archivo antiguo (decisión 31 con estados declarados), aunque cn.json declare su SHA
  const datos2 = datosD31({ a: true });
  const c = leerJson(path.join(datos2, 'HF_CN_CONDICIONES_D31.json'));
  c.condiciones[1].estado = 'cumplida';
  fs.writeFileSync(path.join(datos2, 'HF_CN_CONDICIONES_D31.json'), JSON.stringify(c, null, 2));
  const dir2 = caso({ datos: datos2, corr: correspondencia() });
  r = correrCon({ HF_DATOS_GOBERNADOS: datos2 }, dir2, '--cn-json', path.join(dir2, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /no es de la decisión 32|sha256_contenido/);
  const dir3 = caso({ mutar: (cn) => { delete cn.condiciones_d31; } });
  r = correr(dir3, '--cn-json', path.join(dir3, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /no trae condiciones_d31/);
  for (const id of ['HF_CN_CONDICIONES_D31', 'HF_POMCA_CAUDALES_MAX']) {
    const dir4 = caso({ mutar: (cn) => { delete cn.tablas[id]; } });
    r = correr(dir4, '--cn-json', path.join(dir4, 'cn.json'), '--aceptar-cn-provisional');
    assert.equal(r.status, 2);
    assert.match(r.stderr, new RegExp(`no declara la tabla ${id}`));
  }
});

test('--impermeable con CN de C3 → código 2 (doble conteo)', () => {
  const dir = caso();
  for (const imp of ['15', '0']) {
    const r = correr(dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional', '--impermeable', imp);
    assert.equal(r.status, 2);
    assert.match(r.stderr, /--impermeable no se acepta con el CN de C3/);
    assert.match(r.stderr, /dos veces \(§6\)/);
  }
});

test('--cn manual con --impermeable → CN heredado (89,5) sin campos nuevos en ContratoCuenca', () => {
  const dir = caso();
  const r = correr(dir, '--cn', '88', '--impermeable', '15', '--amc', 'II');
  assert.equal(r.status, 0, r.stderr);
  assert.deepEqual(Object.keys(r.contrato.cn),
    ['cnBase', 'cnAjustado', 'cnEfectivo', 'amc', 'porcentajeImpermeable', 'S_mm', 'Ia_mm', 'trazabilidad']);
  assert.equal(r.contrato.cn.cnEfectivo, 89.5);
  // R4-C3-6: la trazabilidad declara el origen real (antes decía "CN base del catalogo HidroFlow").
  assert.equal(r.contrato.cn.trazabilidad, 'CN manual por --cn (impuesto por el usuario; no proviene de '
    + 'coberturas x HSG de C3). AMC=II (usuario). %imp=15% (--impermeable, mezcla con CN 98). Estacion IDF: SAN CRISTOBAL');
  assert.doesNotMatch(r.contrato.cn.trazabilidad, /catalogo/);
  assert.equal(r.origen.origen, 'usuario');
  assert.equal(r.origen.estado, 'impuesto');
  assert.equal(r.origen.pct_impermeable_mezcla, 15);
  assert.equal(r.origen.cn_json, null);
  const arbol = fs.readFileSync(path.join(dir, 'decision_tree.json'), 'utf-8');
  assert.match(arbol, /CN impuesto por el usuario/);
  assert.doesNotMatch(arbol, /default 88|catálogo \(88\)/);
});

test('--cn sin --impermeable, --cn con --cn-json, aceptación sin C3 → código 2', () => {
  const dir = caso();
  const cj = path.join(dir, 'cn.json');
  const casos = [
    [['--cn', '88'], /--impermeable es obligatorio/],
    [['--cn', '88', '--impermeable', '15', '--cn-json', cj], /Use --cn o --cn-json, no ambos/],
    [['--cn', '88', '--impermeable', '15', '--aceptar-cn-provisional'], /solo aplica al CN de C3/],
    [['--cn', '88', '--impermeable', '15', '--amc', 'IV'], /AMC inválida/],
  ];
  for (const [extra, rx] of casos) {
    const r = correr(dir, ...extra);
    assert.equal(r.status, 2, extra.join(' '));
    assert.match(r.stderr, rx);
  }
});

test('cn.json producido con otra tabla o con hsg_cn.json alterado → código 2', () => {
  let dir = caso({ mutar: (cn) => { cn.tablas.HF_HSG_UCS.sha256_archivo = '0'.repeat(64); } });
  let r = correr(dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /otra versión de HF_HSG_UCS\.json/);
  dir = caso();
  fs.appendFileSync(path.join(dir, 'hsg_cn.json'), ' ');
  r = correr(dir, '--cn-json', path.join(dir, 'cn.json'), '--aceptar-cn-provisional');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /hsg_cn\.json: SHA-256 .* distinto/);
});

test('resolverCN: códigos de error', () => {
  const cod = (o) => { try { resolverCN(o); return null; } catch (e) { assert.ok(e instanceof CNError); return e.codigo; } };
  assert.equal(cod({}), 'CN_REQUERIDO');
  assert.equal(cod({ cn: '88' }), 'IMPERMEABLE_REQUERIDO');
  assert.equal(cod({ cn: 'x', impermeable: '15' }), 'CN_INVALIDO');
  assert.equal(cod({ cn: '88', impermeable: '150' }), 'IMPERMEABLE_INVALIDO');
  assert.equal(cod({ cnJson: 'no_existe.json' }), 'CN_JSON_INVALIDO');
  assert.equal(cod({ cnJson: 'x.json', impermeable: '15' }), 'IMPERMEABLE_CON_C3');
  const ok = resolverCN({ cn: '88', impermeable: '15' });
  assert.deepEqual([ok.origen, ok.cnBase, ok.pctImpMezcla, ok.amc, ok.amcOrigen], ['usuario', 88, 15, 'II', 'por_defecto']);
});

// ── Servidor HTTP (express-server.js) ─────────────────────────────────────────
test('POST /api/caso/ejecutar: errores de CN → 400', async (t) => {
  const port = 4500 + Math.floor(Math.random() * 400);
  const srv = spawn(process.execPath, [path.join(PROXY, 'express-server.js')],
    { cwd: APP, env: { ...process.env, PORT: String(port) }, stdio: ['ignore', 'pipe', 'pipe'] });
  t.after(() => srv.kill());
  await new Promise((ok, mal) => {
    const tm = setTimeout(() => mal(new Error('el servidor no arrancó')), 20000);
    srv.stdout.on('data', (b) => { if (String(b).includes('SIATA proxy on')) { clearTimeout(tm); ok(); } });
    srv.on('exit', (c) => mal(new Error(`servidor terminó con ${c}`)));
  });
  const dem = path.join(process.env.HIDROFLOW_DATA_ROOT || 'D:/HidroFlow/01_DEM_HIDRO', '00_BASE', 'DEM_Copernicus_GLO30_Aburra.tif');
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'hf_c3_5_http_'));
  const post = async (body) => {
    const r = await fetch(`http://127.0.0.1:${port}/api/caso/ejecutar`, {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ lon: -75.5852, lat: 6.2624, mdt: dem, out, estacion: 'SAN CRISTOBAL', ...body }),
    });
    return { status: r.status, json: await r.json() };
  };
  const casos = [
    [{}, /Falta el CN: no hay valor por defecto/],
    [{ cn: 88 }, /impermeable es obligatorio/],
    [{ cn: 88, impermeable: 15, cnC3: true }, /no ambos/],
    [{ cnC3: true, impermeable: 15 }, /dos veces \(§6\)/],
    [{ cn: 88, impermeable: 15, aceptarCnProvisional: true }, /solo aplica al CN de C3/],
  ];
  if (fs.existsSync(dem)) casos.push([{ cnC3: true }, /provisional y no se usa por defecto \(decisión 7\)/]);
  for (const [body, rx] of casos) {
    const r = await post(body);
    assert.equal(r.status, 400, JSON.stringify(body));
    assert.equal(r.json.ok, false);
    assert.match(r.json.errors.join(' '), rx);
  }
});
