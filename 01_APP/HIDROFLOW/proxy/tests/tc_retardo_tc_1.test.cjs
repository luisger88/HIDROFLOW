/**
 * R4-TC-1 (decisión 42): Tc contrastado con el retardo observado lluvia → pico de nivel.
 * proxy/tc_retardo.cjs: datos gobernados (hash, criterios vigentes), Tc del motor reproducido, reglas de
 * compatibilidad con los tres estados de los criterios v1.1, paridad con hf_geo.retardo_tc y CLI.
 * La paridad necesita `python` en el PATH (cwd 07_TOOLBOX).
 */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const REPO = path.resolve(__dirname, '..', '..', '..', '..');
const TOOLBOX = path.join(REPO, '07_TOOLBOX');
const DATOS = path.join(TOOLBOX, 'datos_gobernados');
const CLI = path.resolve(__dirname, '..', 'tc_retardo.cjs');
const SALIDA = path.join(REPO, 'docs', 'hidrologia', 'R4_TC', 'salidas', 'compatibilidad_tc1.json');
const tr = require('../tc_retardo.cjs');

const leer = (id) => JSON.parse(fs.readFileSync(path.join(DATOS, `${id}.json`), 'utf-8'));
const conHash = (d) => ({ ...d, sha256_contenido: tr.sha256Contenido(d) });

function copiaDatos(mod = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tc1-'));
  for (const id of [tr.ID_CRITERIOS, tr.ID_EVENTOS]) {
    let d = leer(id);
    if (mod[id]) d = mod[id](d);
    fs.writeFileSync(path.join(dir, `${id}.json`), JSON.stringify(d, null, 2));
  }
  return dir;
}

const est = (codigo, cd, n, med, lo, hi, npl = 3) => ({
  codigo, cuenca_diseno: cd, n_pluviometros_cuenca: npl,
  estadistica: { n, mediana_centesimas_min: med, ic90_inf_centesimas_min: lo, ic90_sup_centesimas_min: hi },
  candidatos: [{ metodo: 'A', tc_milesimas_min: 50000 }, { metodo: 'B', tc_milesimas_min: 100000 }],
});
// Mismos casos que hf_geo/tests/test_retardo_tc.py (valores esperados calculados allí a mano)
const CASOS = {
  insuficiente_una: [est(1, 'X', 10, 3500, 3000, 4000)],
  insuficiente_ninguna: [est(1, 'X', 7, 3500, 3000, 4000), est(2, 'Y', 20, 3500, 3000, 4000, 1)],
  incompatible: [est(1, 'X', 10, 3500, 3000, 4000), est(2, 'Y', 10, 6500, 6000, 7000)],
  coeficiente: [est(1, 'X', 10, 3500, 3000, 4000), est(2, 'Y', 10, 3700, 3300, 4500)],
  metodo: [est(1, 'X', 10, 3500, 3000, 4000), est(2, 'Y', 10, 3200, 2800, 3600)],
};

function python(codigo, entrada) {
  const r = spawnSync('python', ['-c', codigo], { cwd: TOOLBOX, input: JSON.stringify(entrada), encoding: 'utf-8',
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1', PYTHONIOENCODING: 'utf-8' } });
  assert.equal(r.status, 0, r.stderr);
  return JSON.parse(r.stdout);
}

test('criterios v1.1 y eventos: hash, versión y estados cerrados', () => {
  const c = tr.leerGobernado(tr.ID_CRITERIOS);
  const e = tr.leerGobernado(tr.ID_EVENTOS);
  assert.equal(c.version, '1.1');
  assert.deepEqual(Object.keys(c.compatibilidad.estados_regla_comun).sort(), [...tr.ESTADOS_REGLA_COMUN].sort());
  assert.equal(e.criterios.sha256_contenido, c.sha256_contenido);
  assert.equal(e.version, '1.1');
  assert.deepEqual(e.estaciones.map((x) => x.codigo), [333, 238, 754, 182]);
});

test('dato alterado sin regenerar el hash → TC_RETARDO_INVALIDO', () => {
  const dir = copiaDatos({ [tr.ID_EVENTOS]: (d) => { d.estaciones[0].estadistica.n += 1; return d; } });
  assert.throws(() => tr.leerGobernado(tr.ID_EVENTOS, dir), (e) => e.codigo === 'TC_RETARDO_INVALIDO');
});

test('eventos construidos con otros criterios → TC_RETARDO_DESACTUALIZADO', async () => {
  const dir = copiaDatos({ [tr.ID_EVENTOS]: (d) => conHash({ ...d, criterios: { ...d.criterios, version: '1.0' } }) });
  await assert.rejects(tr.evaluar(dir), (e) => e.codigo === 'TC_RETARDO_DESACTUALIZADO');
});

test('criterios sin la lista cerrada de estados → TC_RETARDO_INVALIDO', async () => {
  const dir = copiaDatos({ [tr.ID_CRITERIOS]: (d) => {
    const c = JSON.parse(JSON.stringify(d));
    delete c.compatibilidad.estados_regla_comun.insuficiente;
    return conHash(c);
  } });
  await assert.rejects(tr.evaluar(dir), (e) => e.codigo === 'TC_RETARDO_INVALIDO');
});

test('el motor reproduce el Tc registrado en cada estación', async () => {
  const engine = await import('file://' + path.resolve(__dirname, '..', '..', 'src', 'services', 'hidroEngine.js'));
  for (const e of leer(tr.ID_EVENTOS).estaciones) {
    const tc = tr.tcDeParametros(engine, tr.parametrosDeEstacion(e.cuenca));
    assert.deepEqual(tc.metodos, e.tc_motor.metodos, `estación ${e.codigo}`);
    assert.equal(tc.promedio.tc_milesimas_min, e.tc_motor.promedio.tc_milesimas_min);
    assert.equal(e.tc_separacion_min, Math.ceil(Math.max(...tc.metodos.map((m) => m.tc_milesimas_min)) / 1000));
  }
});

test('los tres estados de la regla común (valores a mano en test_retardo_tc.py)', () => {
  const c = tr.leerGobernado(tr.ID_CRITERIOS);
  const r = (k) => tr.evaluarCompatibilidad(CASOS[k], c).regla_comun;
  assert.equal(r('insuficiente_una').estado, 'insuficiente');
  assert.equal(r('insuficiente_una').n_cuencas_admisibles, 1);
  assert.deepEqual(r('insuficiente_ninguna').no_admisibles, [
    { cuenca_diseno: 'X', motivos: ['1: n = 7 < 8'] },
    { cuenca_diseno: 'Y', motivos: ['2: 1 pluviómetro en la cuenca (< 2)'] }]);
  assert.equal(r('incompatible').estado, 'sin_regla_comun_incompatible');
  assert.ok(r('incompatible').coeficiente_comun.every((k) => k.interseccion_vacia));
  const co = r('coeficiente');
  assert.equal(co.estado, 'regla_comun_encontrada');
  assert.deepEqual(co.compatibles_en_todas, []);
  assert.deepEqual(co.coeficiente_comun.map((k) => k.k_comun_milesimas), [[1100, 1333], [550, 666]]);
  assert.equal(r('metodo').estado, 'regla_comun_encontrada');
  assert.deepEqual(r('metodo').compatibles_en_todas, ['A']);
  // Borde incluido: tL(A) = 30,00 min = IC inferior de X
  const x = tr.evaluarCompatibilidad(CASOS.insuficiente_una, c).por_estacion[0].candidatos[0];
  assert.equal(x.compatible, true);
  assert.equal(x.k_mediana_milesimas, 1167);
  assert.deepEqual(x.k_ic90_milesimas, [1000, 1333]);
});

test('paridad con Python en los casos sintéticos', () => {
  const c = tr.leerGobernado(tr.ID_CRITERIOS);
  const py = python('import json,sys\nfrom hf_geo import retardo_tc as rt\nc=rt.cargar_criterios()\n'
    + 'casos=json.load(sys.stdin)\nprint(json.dumps({k: rt.evaluar_compatibilidad(v, c) for k, v in casos.items()}))', CASOS);
  for (const [k, v] of Object.entries(CASOS)) assert.deepEqual(tr.evaluarCompatibilidad(v, c), py[k], k);
});

test('paridad con Python sobre el dato gobernado y salida guardada en el repo', async () => {
  const r = await tr.evaluar();
  const py = python('import json\nfrom hf_geo import retardo_tc as rt\nc=rt.cargar_criterios()\n'
    + 'e=rt.cargar_eventos(criterios=c)\nprint(json.dumps(rt.evaluar_compatibilidad(rt.estaciones_para_compatibilidad(e), c)))', {});
  const { por_estacion, por_cuenca_diseno, regla_comun, nota } = r;
  assert.deepEqual({ por_estacion, por_cuenca_diseno, regla_comun, nota }, py);
  assert.ok(tr.ESTADOS_REGLA_COMUN.includes(r.regla_comun.estado));
  assert.deepEqual(JSON.parse(fs.readFileSync(SALIDA, 'utf-8')), r, 'salidas/compatibilidad_tc1.json desactualizada');
});

test('CLI: evaluar → 0, uso incorrecto → 2, dato alterado → 1', () => {
  const ok = spawnSync('node', [CLI, 'evaluar'], { encoding: 'utf-8' });
  assert.equal(ok.status, 0, ok.stderr);
  assert.equal(JSON.parse(ok.stdout).identificador, 'HF_TC_RETARDO_COMPATIBILIDAD');
  assert.equal(spawnSync('node', [CLI], { encoding: 'utf-8' }).status, 2);
  const dir = copiaDatos({ [tr.ID_EVENTOS]: (d) => { d.version = 'x'; return d; } });
  const mal = spawnSync('node', [CLI, 'evaluar'], { encoding: 'utf-8', env: { ...process.env, HF_DATOS_GOBERNADOS: dir } });
  assert.equal(mal.status, 1);
  assert.match(mal.stderr, /TC_RETARDO_INVALIDO/);
});
