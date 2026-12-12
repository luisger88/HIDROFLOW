/**
 * Pruebas R4-NM-3 (node:test, sin dependencias): AMVA como autoridad de ocupacion_cauce_natural.
 *
 *   node --test proxy/tests/marco_normativo_nm_3.test.cjs        (desde 01_APP/HIDROFLOW)
 *
 * Valores esperados tomados de las fuentes (F-GAA-11 p. 3: «crecientes con períodos de retorno de 2.33, 5, 10,
 * 25, 50 y 100 años»), no de la salida del motor.
 */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');

const PROXY = path.resolve(__dirname, '..');
const REPO = path.resolve(PROXY, '..', '..', '..');
const DATO = path.join(REPO, '07_TOOLBOX', 'datos_gobernados', 'HF_MARCO_NORMATIVO_PROPOSITO.json');
const mn = require('../marco_normativo.cjs');

const doc = JSON.parse(fs.readFileSync(DATO, 'utf-8'));
const oc = doc.propositos.find((p) => p.id === 'ocupacion_cauce_natural');
const urbano = oc.autoridad_por_jurisdiccion.jurisdicciones.find((j) => j.id === 'suelo_urbano_amva');
const reglaAmva = (id) => urbano.reglas.find((r) => r.id === id);

test('la lista de Tr del motor (hf_hydro_cli.cjs) es la del estudio hidrológico de F-GAA-11', () => {
  const src = fs.readFileSync(path.join(PROXY, 'hf_hydro_cli.cjs'), 'utf-8');
  const m = src.match(/const Trs = (\[[^\]]*\]);/);
  assert.ok(m, 'no se encontró const Trs en hf_hydro_cli.cjs');
  const trsMotor = JSON.parse(m[1]);
  assert.deepEqual(trsMotor, reglaAmva('AMVA-02').valores.tr_anios_lista);
  assert.deepEqual(trsMotor, [2.33, 5, 10, 25, 50, 100]);
  assert.equal(reglaAmva('AMVA-02').cita.fuente, 'AMVA_F_GAA_11');
  assert.equal(reglaAmva('AMVA-02').cita.pagina_pdf, 3);
});

test('el Documento Técnico pide Tr 500 y cuatro métodos: el motor no los cumple', () => {
  assert.ok(reglaAmva('AMVA-07').valores.tr_anios_lista.includes(500));
  assert.ok(!reglaAmva('AMVA-07').valores.tr_anios_lista.includes(5));
  assert.equal(reglaAmva('AMVA-08').valores.metodos_minimos, 4);
  assert.equal(mn.EVALUACION_MOTOR_AMVA['AMVA-07'].estado, 'no_cumple_motor');
  assert.equal(mn.EVALUACION_MOTOR_AMVA['AMVA-08'].estado, 'no_cumple_motor');
  assert.equal(mn.EVALUACION_MOTOR_AMVA['AMVA-02'].estado, 'cumple_motor');
});

test('toda regla AMVA tiene cita verificable (fuente, numeral, página) o no_establecido', () => {
  for (const r of urbano.reglas) {
    assert.ok(r.cita === 'no_establecido' || (doc.fuentes[r.cita.fuente] && r.cita.numeral && (r.cita.pagina_pdf || r.cita.parrafo_docx)), r.id);
    assert.ok(r.cita === 'no_establecido' || r.cita.cita_textual.split(/\s+/).length < 15, r.id);
  }
  assert.equal(oc.autoridad_por_jurisdiccion.jurisdicciones.length, 2);
  const fuera = oc.autoridad_por_jurisdiccion.jurisdicciones.find((j) => j.id === 'fuera_del_perimetro_urbano');
  assert.equal(fuera.autoridad, 'no_establecido');
  for (const id of fuera.reglas_vigentes) assert.ok(oc.reglas.some((r) => r.id === id), id);
});

test('las reglas del AMVA no cambian los Tr del marco MADS (reglas[] intacto)', () => {
  assert.deepEqual(mn.trsDelMarco(doc, 'ocupacion_cauce_natural'), [15, 100]);
});

test('la tabla de evaluación del motor solo nombra reglas "exige" del dato', () => {
  for (const [id, ev] of Object.entries(mn.EVALUACION_MOTOR_AMVA)) {
    assert.equal(reglaAmva(id).exigencia, ev.exigencia, id);
  }
  const exigidas = urbano.reglas.filter((r) => r.exigencia === 'exige').map((r) => r.id).sort();
  assert.deepEqual(Object.keys(mn.EVALUACION_MOTOR_AMVA).sort(), exigidas);
});

test('construirMarco: ocupación lleva el bloque por jurisdicción; las otras no', () => {
  const cargado = mn.cargarMarco();
  const caudal = (Tr) => ({ Qp_m3s: Tr });
  const b = mn.construirMarco({ proposito: 'ocupacion_cauce_natural', cargado, areaKm2: 10, caudalDiseno: caudal });
  const a = b.autoridad_por_jurisdiccion;
  assert.equal(a.jurisdicciones[0].id, 'suelo_urbano_amva');
  assert.equal(a.jurisdicciones[0].jurisdiccion_cita.regla, 'AMVA-17');
  assert.equal(a.jurisdicciones[0].reglas.find((r) => r.regla === 'AMVA-02').motor.estado, 'cumple_motor');
  const r = mn.construirMarco({ proposito: 'acotamiento_ronda_hidrica', cargado, areaKm2: 10, caudalDiseno: caudal });
  assert.equal(r.autoridad_por_jurisdiccion, undefined);
});

test('dato alterado en una regla del AMVA (sin rehash) → error', () => {
  const dir = fs.mkdtempSync(path.join(require('os').tmpdir(), 'hf_nm3_'));
  const alt = JSON.parse(JSON.stringify(doc));
  alt.propositos[0].autoridad_por_jurisdiccion.jurisdicciones[0].reglas[1].valores.tr_anios_lista = [2.33, 10, 100];
  fs.writeFileSync(path.join(dir, 'm.json'), JSON.stringify(alt));
  assert.throws(() => mn.cargarMarco({ rutaMarco: path.join(dir, 'm.json') }), (e) => e.codigo === 'DATO_INVALIDO');
});
