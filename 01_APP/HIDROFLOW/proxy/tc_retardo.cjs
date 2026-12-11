/**
 * tc_retardo.cjs — R4-TC-1 (decisión 42): Tc del motor en la cuenca de cada estación SIATA y compatibilidad de
 * cada método con el retardo observado lluvia → pico de nivel.
 *
 *   node proxy/tc_retardo.cjs tc --parametros <parametros.json> --lcp-div <lcp_div.json>
 *        Tc de los métodos del motor (hidroEngine.calcTc) y el promedio actual, en milésimas de minuto (JSON).
 *        Lo usa el builder hf_geo para el Tc de separación de eventos.
 *   node proxy/tc_retardo.cjs evaluar [--salida <archivo.json>]
 *        Lee HF_TC_RETARDO_CRITERIOS.json y HF_EVENTOS_RETARDO_TC.json (verifica sha256_contenido y que el
 *        archivo de eventos se hizo con ESTOS criterios), recalcula el Tc de cada estación con el motor, comprueba
 *        que coincide con el registrado y aplica las reglas de compatibilidad versionadas. Nadie declara ganador:
 *        el resultado dice qué candidato es compatible, con qué coeficiente, y si hay regla común.
 *
 * Toda la aritmética de comparación es entera (centésimas de minuto para tL, milésimas para Tc), igual que
 * hf_geo.retardo_tc.evaluar_compatibilidad: la paridad se comprueba en proxy/tests/tc_retardo_tc_1.test.cjs.
 * Códigos de salida: 0 bien · 1 dato gobernado inválido o desactualizado · 2 uso incorrecto.
 */
const fs = require('fs');
const path = require('path');
const { jsonCanonico } = require('./arc_gobernado.cjs');
const crypto = require('crypto');

const APP = path.resolve(__dirname, '..');
const ID_CRITERIOS = 'HF_TC_RETARDO_CRITERIOS';
const ID_EVENTOS = 'HF_EVENTOS_RETARDO_TC';
const PROMEDIO = 'Promedio de métodos (decisión 42, provisional)';
// Lista cerrada de estados de la regla común (criterios v1.1); el estado lo calcula el motor, nunca se declara.
const ESTADOS_REGLA_COMUN = ['regla_comun_encontrada', 'sin_regla_comun_incompatible', 'insuficiente'];

class TcRetardoError extends Error {
  constructor(codigo, msg) { super(msg); this.codigo = codigo; }
}

function dirDatosGobernados() {
  return process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(APP, '..', '..', '07_TOOLBOX', 'datos_gobernados');
}

function sha256Contenido(doc) {
  const cuerpo = { ...doc };
  delete cuerpo.sha256_contenido;
  return crypto.createHash('sha256').update(jsonCanonico(cuerpo), 'utf8').digest('hex');
}

function leerGobernado(id, dir = dirDatosGobernados()) {
  const ruta = path.join(dir, `${id}.json`);
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(ruta, 'utf-8'));
  } catch (e) {
    throw new TcRetardoError('TC_RETARDO_NO_LEIBLE', `${ruta}: ${e.message}`);
  }
  if (doc.identificador !== id) throw new TcRetardoError('TC_RETARDO_INVALIDO', `${ruta}: identificador ${doc.identificador}`);
  let calc;
  try { calc = sha256Contenido(doc); } catch (e) {
    throw new TcRetardoError('TC_RETARDO_INVALIDO', `${ruta}: ${e.message}`);
  }
  if (calc !== doc.sha256_contenido) {
    throw new TcRetardoError('TC_RETARDO_INVALIDO', `${ruta}: sha256_contenido no coincide (archivo editado sin regenerar el hash)`);
  }
  return doc;
}

async function motor() {
  return import('file://' + path.join(APP, 'src', 'services', 'hidroEngine.js'));
}

/** Redondeo a entero sin ambigüedad de lenguaje: floor(x + 0,5). */
const redondear = (x) => Math.floor(x + 0.5);

/**
 * Tc de la cuenca con el motor. `p` en unidades del motor (km, km², m). Devuelve los métodos con valor y el
 * promedio en milésimas de minuto.
 */
function tcDeParametros(engine, p) {
  const params = {
    longitud_cauce: p.lcp_km, area: p.area_km2, pendiente_cuenca: 34, cota_max: p.hmax_msnm, cota_min: p.hmin_msnm,
    cota_mayor_cauce: p.cota_max_cauce_msnm, cota_menor_cauce: p.cota_min_cauce_msnm, CN: 70,
    longitud_cauce_hasta_divisoria: p.lcp_div_km,
  };
  const lista = engine.calcTc(params);
  const res = engine.resumirTc(lista);
  const metodos = lista.filter((r) => r.min != null).map((r) => ({ metodo: r.m, tc_milesimas_min: redondear(r.min * 1000) }));
  return { metodos, promedio: { metodo: PROMEDIO, tc_milesimas_min: redondear(res.promedio_min * 1000) },
    sin_valor: lista.filter((r) => r.min == null).map((r) => r.m) };
}

/** Parámetros de la cuenca de estación tal como los guarda HF_EVENTOS_RETARDO_TC (enteros) → unidades del motor. */
function parametrosDeEstacion(c) {
  return {
    area_km2: c.area_diezmilesimas_km2 / 10000, lcp_km: c.lcp_diezmilesimas_km / 10000,
    lcp_div_km: c.lcp_div_diezmilesimas_km / 10000, hmax_msnm: c.hmax_decimas_m / 10, hmin_msnm: c.hmin_decimas_m / 10,
    cota_max_cauce_msnm: c.cota_max_cauce_decimas_m / 10, cota_min_cauce_msnm: c.cota_min_cauce_decimas_m / 10,
  };
}

/**
 * Compara a/b con c/d (b, d > 0) sin división: devuelve −1, 0 o 1.
 */
function compararFracciones(a, b, c, d) {
  const x = a * d, y = c * b;
  return x < y ? -1 : (x > y ? 1 : 0);
}

/**
 * Reglas de compatibilidad (HF_TC_RETARDO_CRITERIOS → compatibilidad). Entradas enteras:
 *   estaciones: [{codigo, cuenca_diseno, n_pluviometros_cuenca, estadistica: {n, mediana_centesimas_min,
 *                 ic90_inf_centesimas_min, ic90_sup_centesimas_min}, candidatos: [{metodo, tc_milesimas_min}]}]
 * tL del candidato = 0,6·Tc → en centésimas: 6·tc_milesimas/100. Compatible si IC_inf ≤ tL ≤ IC_sup ⇔
 * 100·inf ≤ 6·tc ≤ 100·sup. k = tL_obs / tL_cand en milésimas: floor((200000·x + 6·tc) / (12·tc)).
 */
function evaluarCompatibilidad(estaciones, criterios) {
  const nMin = criterios.estadistica.n_minimo;
  const kMil = (x, tc) => Math.floor((200000 * x + 6 * tc) / (12 * tc));
  const kMilInf = (x, tc) => Math.ceil((100000 * x) / (6 * tc)); // extremo inferior redondeado hacia dentro
  const kMilSup = (x, tc) => Math.floor((100000 * x) / (6 * tc));
  const porEstacion = estaciones.map((e) => {
    const est = e.estadistica;
    const motivos = [];
    if (est.n < nMin) motivos.push(`n = ${est.n} < ${nMin}`);
    if (e.n_pluviometros_cuenca < 2) motivos.push(`${e.n_pluviometros_cuenca} pluviómetro en la cuenca (< 2)`);
    if (est.ic90_inf_centesimas_min == null) motivos.push('sin IC 90 % (n < 5)');
    const admisible = motivos.length === 0;
    const candidatos = e.candidatos.map((c) => {
      const tc = c.tc_milesimas_min;
      const tlCand = 6 * tc; // centésimas × 100
      const r = { metodo: c.metodo, tc_milesimas_min: tc, tl_candidato_centesimas_min: Math.floor((6 * tc + 50) / 100) };
      if (est.n === 0) return { ...r, compatible: null, k_mediana_milesimas: null, k_ic90_milesimas: null };
      r.k_mediana_milesimas = kMil(est.mediana_centesimas_min, tc);
      if (est.ic90_inf_centesimas_min == null) return { ...r, compatible: null, k_ic90_milesimas: null };
      r.compatible = 100 * est.ic90_inf_centesimas_min <= tlCand && tlCand <= 100 * est.ic90_sup_centesimas_min;
      r.k_ic90_milesimas = [kMilInf(est.ic90_inf_centesimas_min, tc), kMilSup(est.ic90_sup_centesimas_min, tc)];
      return r;
    });
    return { codigo: e.codigo, cuenca_diseno: e.cuenca_diseno, admisible, motivos_no_admisible: motivos,
      n: est.n, candidatos };
  });

  const cuencas = {};
  for (const e of porEstacion) (cuencas[e.cuenca_diseno] = cuencas[e.cuenca_diseno] || []).push(e);
  const porCuenca = Object.keys(cuencas).sort().map((cd) => {
    const adm = cuencas[cd].filter((e) => e.admisible);
    const nombres = adm.length ? adm[0].candidatos.map((c) => c.metodo) : [];
    const compatibles = nombres.filter((m) => adm.every((e) => e.candidatos.find((c) => c.metodo === m).compatible));
    return { cuenca_diseno: cd, estaciones: cuencas[cd].map((e) => e.codigo), estaciones_admisibles: adm.map((e) => e.codigo),
      admisible: adm.length > 0, candidatos_compatibles: adm.length ? compatibles : null };
  });

  const cuencasAdm = porCuenca.filter((c) => c.admisible);
  const noAdm = porCuenca.filter((c) => !c.admisible).map((c) => ({ cuenca_diseno: c.cuenca_diseno,
    motivos: cuencas[c.cuenca_diseno].flatMap((e) => e.motivos_no_admisible.map((m) => `${e.codigo}: ${m}`)) }));
  let reglaComun;
  if (cuencasAdm.length < 2) {
    reglaComun = { estado: 'insuficiente', cuencas_diseno_admisibles: cuencasAdm.map((c) => c.cuenca_diseno),
      n_cuencas_admisibles: cuencasAdm.length, minimo_cuencas: 2, no_admisibles: noAdm,
      compatibles_en_todas: null, coeficiente_comun: null };
  } else {
    const estAdm = porEstacion.filter((e) => e.admisible);
    const nombres = estAdm[0].candidatos.map((c) => c.metodo);
    const compatiblesEnTodas = nombres.filter((m) => cuencasAdm.every((c) => c.candidatos_compatibles.includes(m)));
    const coef = nombres.map((m) => {
      // intersección de [100·inf_i/(6·tc_i), 100·sup_i/(6·tc_i)]: max de inferiores ≤ min de superiores
      let lo = null, hi = null;
      for (const e of estAdm) {
        const c = e.candidatos.find((x) => x.metodo === m);
        const est = estaciones.find((x) => x.codigo === e.codigo).estadistica;
        const a = [100 * est.ic90_inf_centesimas_min, 6 * c.tc_milesimas_min];
        const b = [100 * est.ic90_sup_centesimas_min, 6 * c.tc_milesimas_min];
        if (!lo || compararFracciones(a[0], a[1], lo[0], lo[1]) > 0) lo = a;
        if (!hi || compararFracciones(b[0], b[1], hi[0], hi[1]) < 0) hi = b;
      }
      const vacia = compararFracciones(lo[0], lo[1], hi[0], hi[1]) > 0;
      return { metodo: m, interseccion_vacia: vacia,
        k_comun_milesimas: vacia ? null : [Math.ceil((1000 * lo[0]) / lo[1]), Math.floor((1000 * hi[0]) / hi[1])] };
    });
    reglaComun = { estado: compatiblesEnTodas.length || coef.some((c) => !c.interseccion_vacia)
      ? 'regla_comun_encontrada' : 'sin_regla_comun_incompatible',
    cuencas_diseno_admisibles: cuencasAdm.map((c) => c.cuenca_diseno), n_cuencas_admisibles: cuencasAdm.length,
    minimo_cuencas: 2, no_admisibles: noAdm, compatibles_en_todas: compatiblesEnTodas, coeficiente_comun: coef };
  }
  return { por_estacion: porEstacion, por_cuenca_diseno: porCuenca, regla_comun: reglaComun,
    nota: 'Cálculo de compatibilidad con reglas versionadas; la adopción para la decisión 42 la hace el responsable.' };
}

/** Evalúa los datos gobernados: verifica hashes, recalcula Tc con el motor y aplica las reglas. */
async function evaluar(dir = dirDatosGobernados()) {
  const criterios = leerGobernado(ID_CRITERIOS, dir);
  const estados = Object.keys((criterios.compatibilidad || {}).estados_regla_comun || {}).sort();
  if (JSON.stringify(estados) !== JSON.stringify([...ESTADOS_REGLA_COMUN].sort())) {
    throw new TcRetardoError('TC_RETARDO_INVALIDO', `criterios: estados de la regla común ${estados}; se esperaban ${ESTADOS_REGLA_COMUN}`);
  }
  const eventos = leerGobernado(ID_EVENTOS, dir);
  if (eventos.criterios.sha256_contenido !== criterios.sha256_contenido || eventos.criterios.version !== criterios.version) {
    throw new TcRetardoError('TC_RETARDO_DESACTUALIZADO', `${ID_EVENTOS} se construyó con criterios `
      + `${eventos.criterios.version} (${eventos.criterios.sha256_contenido}); vigentes ${criterios.version} `
      + `(${criterios.sha256_contenido}). Vuelva a correr build_eventos_retardo_tc.py`);
  }
  const engine = await motor();
  const estaciones = eventos.estaciones.map((e) => {
    const tc = tcDeParametros(engine, parametrosDeEstacion(e.cuenca));
    const reg = e.tc_motor;
    const iguales = JSON.stringify(tc.metodos) === JSON.stringify(reg.metodos)
      && tc.promedio.tc_milesimas_min === reg.promedio.tc_milesimas_min;
    if (!iguales) {
      throw new TcRetardoError('TC_RETARDO_DESACTUALIZADO', `estación ${e.codigo}: el Tc del motor ya no es el registrado `
        + 'en los eventos (cambió hidroEngine.calcTc). Vuelva a correr build_eventos_retardo_tc.py');
    }
    return { codigo: e.codigo, cuenca_diseno: e.cuenca_diseno, n_pluviometros_cuenca: e.pluviometros.length,
      estadistica: e.estadistica, candidatos: [...tc.metodos, tc.promedio] };
  });
  return { identificador: 'HF_TC_RETARDO_COMPATIBILIDAD', criterios: { version: criterios.version,
    sha256_contenido: criterios.sha256_contenido }, eventos: { version: eventos.version, sha256_contenido: eventos.sha256_contenido },
    ...evaluarCompatibilidad(estaciones, criterios) };
}

async function main(argv) {
  const cmd = argv[0];
  const get = (n) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : null; };
  if (cmd === 'tc') {
    const p = get('parametros'), l = get('lcp-div');
    if (!p || !l) throw new TcRetardoError('USO', 'tc --parametros <parametros.json> --lcp-div <lcp_div.json>');
    const g = JSON.parse(fs.readFileSync(p, 'utf-8'));
    const ld = JSON.parse(fs.readFileSync(l, 'utf-8')).valor_km;
    const engine = await motor();
    const r = tcDeParametros(engine, { area_km2: g.cuenca.area_km2, lcp_km: g.cauce_principal.lcp_km, lcp_div_km: ld,
      hmax_msnm: g.relieve.hmax_msnm, hmin_msnm: g.relieve.hmin_msnm, cota_max_cauce_msnm: g.cauce_principal.cota_max_cauce_msnm,
      cota_min_cauce_msnm: g.cauce_principal.cota_min_cauce_msnm });
    process.stdout.write(JSON.stringify(r) + '\n');
    return 0;
  }
  if (cmd === 'evaluar') {
    const r = await evaluar();
    const txt = JSON.stringify(r, null, 2) + '\n';
    const out = get('salida');
    if (out) fs.writeFileSync(out, txt, 'utf-8'); else process.stdout.write(txt);
    return 0;
  }
  throw new TcRetardoError('USO', 'uso: node proxy/tc_retardo.cjs tc|evaluar ...');
}

module.exports = { TcRetardoError, PROMEDIO, ESTADOS_REGLA_COMUN, ID_CRITERIOS, ID_EVENTOS, sha256Contenido, leerGobernado, tcDeParametros,
  parametrosDeEstacion, evaluarCompatibilidad, evaluar, compararFracciones };

if (require.main === module) {
  main(process.argv.slice(2)).then((c) => process.exit(c)).catch((e) => {
    console.error(`ERROR: ${e.codigo || ''} ${e.message}`);
    process.exit(e.codigo === 'USO' ? 2 : 1);
  });
}
