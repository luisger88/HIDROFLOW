/**
 * cn_origen.cjs — origen del CN del motor, sin valor por defecto (R4-C3-5).
 *
 * docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §8 (C3-5), §6 (doble conteo) y decisión 7 de §7.1.
 *
 * Dos orígenes, excluyentes y siempre explícitos:
 *   - "usuario": --cn <valor> --impermeable <%>. CN impuesto; la mezcla con CN 98 la decide el usuario.
 *   - "c3":      --cn-json <cn.json> (hf_geo.producir_cn). Sin mezcla con CN 98 (el % impermeable ya está
 *                en las filas urbanas de TR-55); --impermeable → error. Un cn.json "provisional" solo entra
 *                con --aceptar-cn-provisional (decisión 7). Se verifican los SHA-256 que declara cn.json
 *                (tablas gobernadas, HF_CN_CONDICIONES_D31 incluida, y hsg_cn.json) antes de usarlo.
 *                Decisión 31 (R4-C3-6): el estado se vuelve a evaluar con HF_CN_CONDICIONES_D31.json y
 *                HF_FUENTES_CN.json ya verificados; "admisible" solo con las cuatro condiciones cumplidas.
 *                Un cn.json cuyo estado o faltantes no coincidan con esa evaluación → error.
 * Sin --cn y sin --cn-json → error (no hay CN 88 por defecto).
 * AMC: II si no se pasa, declarado como "por_defecto"; I y III solo explícitos.
 *
 * Lo usan hf_hydro_cli.cjs y sus pruebas (proxy/tests/cn_c3.test.cjs).
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const PRODUCTO_CN = 'HF_CN_CUENCA';
const ESTADOS = ['provisional', 'admisible'];
const AMC_VALIDOS = ['I', 'II', 'III'];
const CN_MIN = 30;
const CN_MAX = 98;
const OPCIONES = 'Opciones: (a) CN impuesto por el usuario: --cn <valor> --impermeable <%> (0 si no hay mezcla); '
  + '(b) CN de C3: --cn-json <cn.json> de hf_geo.producir_cn y, si su estado es "provisional", '
  + 'además --aceptar-cn-provisional (decisiones 7 y 31).';
const REGLA_DOBLE_CONTEO = 'CN de C3: el % impermeable ya está en las filas urbanas de TR-55; calcCNdinamico no '
  + 'vuelve a mezclar con CN 98 (fracción impermeable de la mezcla = 0, §6). El % derivado solo se informa.';

class CNError extends Error {
  constructor(codigo, mensaje) {
    super(mensaje);
    this.name = 'CNError';
    this.codigo = codigo;
  }
}

function dirDatosGobernados() {
  return process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'datos_gobernados');
}

function sha256Archivo(ruta) {
  return crypto.createHash('sha256').update(fs.readFileSync(ruta)).digest('hex');
}

const dado = (v) => v !== undefined && v !== null && String(v).trim() !== '';

function resolverAmc(amc) {
  if (!dado(amc)) return { amc: 'II', amcOrigen: 'por_defecto' };
  const a = String(amc).trim().toUpperCase();
  if (!AMC_VALIDOS.includes(a)) throw new CNError('AMC_INVALIDO', `AMC inválida: ${amc} (permitido I | II | III)`);
  return { amc: a, amcOrigen: 'usuario' };
}

/** Lee y valida cn.json; verifica los SHA-256 que declara (tablas gobernadas y salidas de C3-3). */
function cargarCnJson(ruta) {
  let doc;
  let bytes;
  try {
    bytes = fs.readFileSync(ruta);
    doc = JSON.parse(bytes.toString('utf-8'));
  } catch (e) {
    throw new CNError('CN_JSON_INVALIDO', `No se pudo leer cn.json (${ruta}): ${e.message}`);
  }
  if (doc.producto !== PRODUCTO_CN) {
    throw new CNError('CN_JSON_INVALIDO', `${ruta} no es un cn.json de hf_geo.producir_cn (producto ${doc.producto ?? 'ausente'})`);
  }
  if (!ESTADOS.includes(doc.estado)) {
    throw new CNError('CN_JSON_INVALIDO', `${ruta}: estado ${doc.estado ?? 'ausente'} (permitido ${ESTADOS.join(' | ')})`);
  }
  const v = Number(doc.cn?.valor_4d);
  if (!Number.isFinite(v) || v < CN_MIN || v > CN_MAX) {
    throw new CNError('CN_JSON_INVALIDO', `${ruta}: cn.valor_4d = ${doc.cn?.valor_4d} fuera de ${CN_MIN}-${CN_MAX}`);
  }
  if (doc.cn?.condicion_humedad !== 'AMC II') {
    throw new CNError('CN_JSON_INVALIDO', `${ruta}: el CN de C3 debe estar en AMC II (declara ${doc.cn?.condicion_humedad})`);
  }
  const dir = dirDatosGobernados();
  const tablas = doc.tablas || {};
  for (const id of ['HF_CN_CATALOGO_TR55', 'HF_CN_MAPEO_CORINE_N3', 'HF_HSG_UCS', 'HF_FUENTES_CN', 'HF_CN_CONDICIONES_D31']) {
    if (!tablas[id]) throw new CNError('CN_JSON_INVALIDO', `${ruta}: no declara la tabla ${id}`);
  }
  for (const [id, t] of Object.entries(tablas)) {
    const p = path.join(dir, t.archivo);
    if (!fs.existsSync(p)) throw new CNError('CN_JSON_DESACTUALIZADO', `${id}: falta ${p}`);
    const sha = sha256Archivo(p);
    if (sha !== t.sha256_archivo) {
      throw new CNError('CN_JSON_DESACTUALIZADO', `cn.json se produjo con otra versión de ${t.archivo} `
        + `(registrado ${t.sha256_archivo}, en disco ${sha}). Vuelva a correr hf_geo.producir_cn`);
    }
  }
  const salidas = doc.salidas_c3_3 || {};
  if (!salidas['hsg_cn.json']) throw new CNError('CN_JSON_INVALIDO', `${ruta}: no declara hsg_cn.json`);
  for (const s of Object.values(salidas)) {
    const p = path.join(path.dirname(ruta), s.archivo);
    if (!fs.existsSync(p)) throw new CNError('CN_JSON_DESACTUALIZADO', `falta ${p} (salida de C3-3 declarada en cn.json)`);
    const sha = sha256Archivo(p);
    if (sha !== s.sha256) {
      throw new CNError('CN_JSON_DESACTUALIZADO', `${s.archivo}: SHA-256 ${sha} distinto del declarado en cn.json (${s.sha256})`);
    }
  }
  const d31 = evaluarD31(doc, dir, ruta);
  return { doc, d31, sha256: crypto.createHash('sha256').update(bytes).digest('hex') };
}

/**
 * Decisión 31: vuelve a evaluar las cuatro condiciones con los archivos ya verificados por SHA-256.
 * (a) cobertura principal o de respaldo admisible en HF_FUENTES_CN; (b), (c) "cumplida";
 * (d) "cumplida", o "no_disponible" con aceptacion_no_disponible de Ingeniería BIAR.
 * Devuelve { estado, faltantes: [{ id, descripcion, motivo }] }; si cn.json declara otra cosa → error.
 */
function evaluarD31(doc, dir, ruta) {
  const c31 = doc.condiciones_d31;
  if (!c31 || !Array.isArray(c31.faltantes) || !c31.cobertura_id) {
    throw new CNError('CN_JSON_INVALIDO', `${ruta}: no trae condiciones_d31 (decisión 31). Vuelva a correr hf_geo.producir_cn`);
  }
  const leer = (id) => JSON.parse(fs.readFileSync(path.join(dir, doc.tablas[id].archivo), 'utf-8'));
  const cond = leer('HF_CN_CONDICIONES_D31');
  const fuentes = leer('HF_FUENTES_CN');
  const faltantes = [];
  for (const c of cond.condiciones || []) {
    let motivo = null;
    if (c.id === 'a') {
      const cob = c31.cobertura_id;
      const f = (fuentes.fuentes || []).find((x) => x.id === cob);
      if (!(c.coberturas_validas || []).includes(cob) || !f) motivo = `cobertura ${cob} no válida para (a)`;
      else if (!(f.admisible === true && ['principal', 'respaldo'].includes(f.rol))) {
        motivo = `cobertura ${cob} no admisible (${f.estado}): ${(f.motivos_no_admisible || []).join('; ')}`;
      }
    } else if (c.estado === 'cumplida') {
      motivo = null;
    } else if (c.id === 'd' && c.estado === 'no_disponible') {
      motivo = c.aceptacion_no_disponible ? null : 'no_disponible sin aceptación registrada por Ingeniería BIAR';
    } else {
      motivo = c.estado;
    }
    if (motivo !== null) faltantes.push({ id: c.id, descripcion: c.descripcion, motivo });
  }
  const estado = faltantes.length ? 'provisional' : 'admisible';
  const ids = faltantes.map((f) => f.id);
  if (estado !== doc.estado || JSON.stringify([...c31.faltantes].sort()) !== JSON.stringify([...ids].sort())) {
    throw new CNError('CN_JSON_INVALIDO', `${ruta}: estado ${doc.estado} (faltan ${c31.faltantes.join(', ') || 'ninguna'}) `
      + `no coincide con la decisión 31 evaluada con HF_CN_CONDICIONES_D31 y HF_FUENTES_CN: ${estado}`
      + ` (faltan ${ids.join(', ') || 'ninguna'})`);
  }
  return { estado, faltantes };
}

const textoFaltantes = (d31) => d31.faltantes.map((f) => `(${f.id}) ${f.descripcion}: ${f.motivo}`).join(' · ');

/**
 * Resuelve el CN de la corrida. Entradas tal como llegan (cadenas o null):
 *   { cn, cnJson, aceptarProvisional, impermeable, amc }
 * Devuelve { origen, cnBase, pctImpMezcla, amc, amcOrigen, estado, aceptado, c3 }.
 * Lanza CNError (el CLI sale con código 2; el servidor responde 400).
 */
function resolverCN({ cn = null, cnJson = null, aceptarProvisional = false, impermeable = null, amc = null } = {}) {
  const { amc: amcVal, amcOrigen } = resolverAmc(amc);
  const hayCn = dado(cn);
  const hayJson = dado(cnJson);
  if (hayCn && hayJson) {
    throw new CNError('CN_AMBIGUO', 'Use --cn o --cn-json, no ambos. ' + OPCIONES);
  }
  if (!hayCn && !hayJson) {
    throw new CNError('CN_REQUERIDO', 'Falta el CN: no hay valor por defecto (R4-C3-5; el CN 88 ya no se aplica). ' + OPCIONES);
  }
  if (hayJson) {
    if (dado(impermeable)) {
      throw new CNError('IMPERMEABLE_CON_C3', '--impermeable no se acepta con el CN de C3 (--cn-json): el % impermeable '
        + 'ya está en las filas urbanas de TR-55 y mezclarlo otra vez con CN 98 lo contaría dos veces (§6). '
        + 'Quite --impermeable, o use --cn <valor> --impermeable <%> para imponer el CN.');
    }
    const { doc, d31, sha256 } = cargarCnJson(cnJson);
    if (doc.estado === 'provisional' && !aceptarProvisional) {
      throw new CNError('CN_PROVISIONAL', `El CN de C3 (${doc.cn.valor}) es provisional y no se usa por defecto `
        + `(decisión 7). Faltan condiciones de la decisión 31: ${textoFaltantes(d31)}. ` + OPCIONES);
    }
    return {
      origen: 'c3', cnBase: Number(doc.cn.valor_4d), pctImpMezcla: null,
      amc: amcVal, amcOrigen, estado: doc.estado,
      aceptado: doc.estado === 'provisional' ? true : null,
      c3: { ruta: cnJson, sha256, doc, d31 },
    };
  }
  if (aceptarProvisional) {
    throw new CNError('ACEPTACION_SIN_C3', '--aceptar-cn-provisional solo aplica al CN de C3 (--cn-json); '
      + 'con --cn el CN es impuesto por el usuario. ' + OPCIONES);
  }
  const cnBase = parseFloat(cn);
  if (!Number.isFinite(cnBase) || cnBase < CN_MIN || cnBase > CN_MAX) {
    throw new CNError('CN_INVALIDO', `--cn ${cn}: debe ser un número entre ${CN_MIN} y ${CN_MAX}`);
  }
  if (!dado(impermeable)) {
    throw new CNError('IMPERMEABLE_REQUERIDO', 'Con --cn impuesto, --impermeable es obligatorio (0 si no hay mezcla '
      + 'con CN 98): no hay valor por defecto (el 15 % ya no se aplica).');
  }
  const pct = parseFloat(impermeable);
  if (!Number.isFinite(pct) || pct < 0 || pct > 100) {
    throw new CNError('IMPERMEABLE_INVALIDO', `--impermeable ${impermeable}: debe ser un número entre 0 y 100`);
  }
  return { origen: 'usuario', cnBase, pctImpMezcla: pct, amc: amcVal, amcOrigen, estado: 'impuesto', aceptado: null, c3: null };
}

/** Registro de trazabilidad del CN (cn_origen.json, junto a ContratoCuenca.json). */
function registroOrigen(sel, { cnEfectivo, retencion }) {
  const base = {
    producto: 'HF_CN_ORIGEN',
    unidad: 'R4-C3-5',
    origen: sel.origen,
    fuente: sel.origen === 'c3' ? 'coberturas_hsg' : 'usuario',
    estado: sel.estado,
    aceptacion_cn_provisional: sel.aceptado,
    cn_base: sel.cnBase,
    amc: sel.amc,
    amc_origen: sel.amcOrigen,
    amc_diseno: 'II',
    cn_efectivo: cnEfectivo,
    S_mm: +retencion.S.toFixed(2),
    Ia_mm: +retencion.Ia.toFixed(2),
  };
  if (sel.origen === 'usuario') {
    return {
      ...base,
      pct_impermeable_mezcla: sel.pctImpMezcla,
      pct_impermeable_origen: 'usuario',
      regla_impermeable: 'CN impuesto: calcCNdinamico mezcla con CN 98 según --impermeable del usuario',
      cn_json: null, hsg_cn: null, tablas: null, suelo: null, sensibilidades: null,
      advertencias: ['CN impuesto por el usuario (--cn): no proviene de coberturas × HSG (C3)'],
    };
  }
  const d = sel.c3.doc;
  const s = d.salidas_c3_3 || {};
  return {
    ...base,
    pct_impermeable_mezcla: 0,
    pct_impermeable_origen: 'no_aplica_c3',
    pct_impermeable_derivado: d.pct_impermeable_derivado,
    regla_impermeable: REGLA_DOBLE_CONTEO,
    cn_c3: d.cn,
    motivo_estado: d.motivo_estado,
    condiciones_d31: d.condiciones_d31,
    cn_json: { archivo: path.basename(sel.c3.ruta), sha256: sel.c3.sha256 },
    hsg_cn: s['hsg_cn.json'] || null,
    hsg_cuenca: s['hsg_cuenca.geojson'] || null,
    tablas: d.tablas,
    cuenca: d.cuenca,
    areas: d.areas,
    suelo: d.suelo,
    fuentes: d.fuentes,
    sensibilidades: d.sensibilidades,
    advertencias: d.advertencias,
  };
}

module.exports = {
  CNError, resolverCN, cargarCnJson, registroOrigen, dirDatosGobernados, sha256Archivo,
  OPCIONES, REGLA_DOBLE_CONTEO, PRODUCTO_CN,
};
