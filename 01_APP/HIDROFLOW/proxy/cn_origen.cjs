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
 *                Decisión 31 (R4-C3-6) y decisión 32 (R4-C3-7): el estado de cada condición se CALCULA,
 *                nunca se declara. Aquí se vuelve a calcular con los criterios de HF_CN_CONDICIONES_D31.json
 *                y las evidencias ya verificadas por SHA-256: (a) HF_FUENTES_CN; (b) la copia de
 *                tormenta_diseno.json junto a cn.json (ARC I/II/III, 6 Tr, D y Δt de diseño, tabla ARC
 *                gobernada, mismo CN); (c) HF_EVENTOS_QP_OBSERVADOS con los criterios de aceptación de la
 *                decisión 44 (R4-C3-9, evaluarC); (d) la correspondencia registrada por
 *                producir_cn contra HF_POMCA_CAUDALES_MAX y el contraste Q POMCA / Q HidroFlow.
 *                "admisible" solo con las cuatro. Un cn.json cuyo estado, faltantes o estado de una
 *                condición no coincidan con ese cálculo → error.
 * Sin --cn y sin --cn-json → error (no hay CN 88 por defecto).
 * AMC: II si no se pasa, declarado como "por_defecto"; I y III solo explícitos.
 *
 * Lo usan hf_hydro_cli.cjs y sus pruebas (proxy/tests/cn_c3.test.cjs).
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const PRODUCTO_CN = 'HF_CN_CUENCA';
const TABLAS_REQUERIDAS = ['HF_CN_CATALOGO_TR55', 'HF_CN_MAPEO_CORINE_N3', 'HF_HSG_UCS', 'HF_FUENTES_CN',
  'HF_CN_CONDICIONES_D31', 'HF_POMCA_CAUDALES_MAX', 'HF_EVENTOS_QP_OBSERVADOS', 'HF_ARC_NEH630_T10_1'];
const ESTADOS_D31 = ['cumplida', 'pendiente', 'no_disponible_demostrado'];
const MOTIVO_C_SIN_EVENTOS = 'pendiente: sin eventos registrados';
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
  for (const id of TABLAS_REQUERIDAS) {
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

/** 2.33 → "2.33", 5 → "5" (forma de los Tr en los criterios; igual que condiciones_d31.tr_txt). */
const trTxt = (tr) => String(Number(tr));
const redondear = (x, n) => Math.round(x * 10 ** n) / 10 ** n;

/**
 * Condición (b), decisiones 37 y 41: sensibilidad ARC I/II/III de una corrida del motor con este CN.
 * `torm`: tormenta_diseno.json ya leído (la copia verificada junto a cn.json) o null.
 * Devuelve { estado, motivo, q_por_arc }. Mismo cálculo que hf_geo.condiciones_d31.evaluar_b.
 */
function evaluarB(k, torm, cn4d, arcDoc) {
  if (!torm) {
    return { estado: 'pendiente', motivo: `sin ${k.archivo} de una corrida del motor con este CN`, q_por_arc: null };
  }
  const at = torm.arc || {};
  const conv = at.conversion || {};
  const ver = conv.verificacion_dato_gobernado || {};
  const fallos = [];
  if (!k.duracion_origenes_diseno.includes(torm.duracion_origen)) fallos.push(`D de origen ${torm.duracion_origen}, no la de diseño`);
  if (!k.dt_origenes_diseno.includes(torm.dt_origen)) fallos.push(`Δt de origen ${torm.dt_origen}, no el de diseño`);
  if (at.arc_diseno !== k.arc_diseno) fallos.push(`ARC de diseño ${at.arc_diseno}, se esperaba ${k.arc_diseno}`);
  if (!(conv.id === k.conversion_dato_gobernado && conv.sha256_contenido === ver.sha256_contenido
    && ver.sha256_contenido === arcDoc.sha256_contenido)) {
    fallos.push(`la conversión ARC no verifica el dato gobernado ${k.conversion_dato_gobernado}`);
  }
  const nd = k.cn_base_igual_a_cn_json_decimales;
  const cnT = Number(at.cn_base);
  if (!Number.isFinite(cnT) || !Number.isFinite(cn4d) || redondear(cnT, nd) !== redondear(cn4d, nd)) {
    fallos.push(`la corrida usó CN ${at.cn_base}, no el de este cn.json (${cn4d})`);
  }
  const sens = Object.fromEntries((at.sensibilidad || []).map((x) => [x.arc, x]));
  const q = {};
  for (const a of k.arcs) {
    const x = sens[a];
    if (!x) { fallos.push(`falta la sensibilidad ARC ${a}`); continue; }
    const porTr = Object.fromEntries((x.por_tr || []).map((r) => [trTxt(r.Tr), r.Qp_m3s]));
    const faltan = k.trs.filter((tr) => !Number.isFinite(porTr[tr]));
    if (faltan.length) { fallos.push(`ARC ${a}: faltan los Tr ${faltan.join(', ')}`); continue; }
    if ((a === k.arc_diseno) !== (x.es_diseno === true)) fallos.push(`ARC ${a}: es_diseno = ${x.es_diseno}`);
    q[a] = { cn_efectivo: x.cn_efectivo, q2_33_m3s: porTr['2.33'] ?? null, q100_m3s: porTr['100'] ?? null };
  }
  return fallos.length
    ? { estado: 'pendiente', motivo: `${k.archivo} no cumple: ${fallos.join('; ')}`, q_por_arc: q }
    : { estado: 'cumplida', motivo: null, q_por_arc: q };
}

const Z_0_95 = 1.6448536269514722;

/** Cuantil t(0,95; gl): tabla gobernada hasta 30 gl; Cornish-Fisher después (igual que condiciones_d31.t_student). */
function tStudent(ka, gl) {
  if (gl < 1) throw new Error(`t de Student con ${gl} grados de libertad`);
  if (gl <= 30) return ka.t_student_milesimas.gl_1_a_30[gl - 1] / 1000;
  const z = Z_0_95;
  return z + (z ** 3 + z) / (4 * gl) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * gl ** 2);
}

/** 'AAAA-MM-DDTHH:MM' (hora local, sin zona) → minutos; solo se usan diferencias. */
const minutos = (s) => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10), +s.slice(11, 13), +s.slice(14, 16)) / 60000;
const entero = (v) => Number.isInteger(v) && typeof v === 'number';

function faltasEventoC(e, ka) {
  const f = [];
  const qc = e.qp_observado_milesimas_m3s;
  const qmin = e.qp_observado_min_milesimas_m3s;
  const qmax = e.qp_observado_max_milesimas_m3s;
  if (!(entero(qmin) && entero(qmax) && qmin > 0 && qmin <= qc && qc <= qmax)) {
    f.push('banda de la curva nivel-caudal (qp_observado_min/max_milesimas_m3s, 0 < min ≤ Qp ≤ max)');
  }
  const s = e.simulacion;
  if (!s || typeof s !== 'object') return f.concat(['simulación del motor (simulacion)']);
  if (!(entero(s.qp_simulado_milesimas_m3s) && s.qp_simulado_milesimas_m3s >= 0)) f.push('simulacion.qp_simulado_milesimas_m3s');
  if (s.lluvia_origen !== ka.simulacion.lluvia_origen) f.push(`simulacion.lluvia_origen = '${ka.simulacion.lluvia_origen}'`);
  if (s.arc_origen !== ka.simulacion.arc_origen || !AMC_VALIDOS.includes(s.arc_antecedente)) {
    f.push(`ARC antecedente calculada (simulacion.arc_origen = '${ka.simulacion.arc_origen}' y arc_antecedente I/II/III)`);
  }
  if (!(dado(s.archivo) && /^[0-9a-f]{64}$/.test(String(s.sha256 || '')))) f.push('simulacion.archivo y simulacion.sha256 (salida del motor)');
  return f;
}

/**
 * Decisión 44 sobre eventos completos de una cuenca. Mismo cálculo que hf_geo.condiciones_d31.evaluar_aceptacion_c:
 * independencia por factor_tc·Tc o retorno a flujo base; eᵢ = (Qsim − Qobs)/Qobs; un evento cumple el umbral solo
 * con el peor caso de la banda de la curva; IC del sesgo = ē ± √[(t·s/√n)² + ū²] (ū: semiancho medio de la banda).
 */
function evaluarAceptacionC(ka, eventos, qUmbral, tcMin) {
  const orden = [...eventos].sort((a, b) => (a.inicio < b.inicio ? -1 : a.inicio > b.inicio ? 1 : (a.id < b.id ? -1 : 1)));
  const contados = [];
  const noIndep = [];
  let finPrev = null;
  for (const e of orden) {
    let indep = finPrev === null || (minutos(e.inicio) - finPrev) >= ka.separacion.factor_tc * tcMin;
    const s = e.separacion;
    if (!indep && s && s.criterio === ka.separacion.alternativa) {
      indep = entero(s.q_inicio_milesimas_m3s) && entero(s.q_base_previo_milesimas_m3s)
        && s.q_inicio_milesimas_m3s >= 0 && s.q_inicio_milesimas_m3s <= s.q_base_previo_milesimas_m3s;
    }
    if (indep) { contados.push(e); finPrev = minutos(e.fin); } else noIndep.push(e.id);
  }
  const filas = contados.map((e) => {
    const sim = e.simulacion.qp_simulado_milesimas_m3s;
    const qc = e.qp_observado_milesimas_m3s;
    const qmin = e.qp_observado_min_milesimas_m3s;
    const qmax = e.qp_observado_max_milesimas_m3s;
    const ec = (sim - qc) / qc;
    const eLo = (sim - qmax) / qmax;
    const eHi = (sim - qmin) / qmin;
    const peor = Math.max(Math.abs(eLo), Math.abs(eHi));
    return { id: e.id, error: ec, error_banda: [eLo, eHi], error_peor_caso: peor,
      sobre_q_umbral: qc / 1000 >= qUmbral, dentro_umbral: peor <= ka.error_evento_max_pct / 100 };
  });
  const n = filas.length;
  const fallos = [];
  if (n < ka.eventos_min) fallos.push(`${n} eventos independientes < ${ka.eventos_min}`);
  const nSobre = filas.filter((f) => f.sobre_q_umbral).length;
  if (nSobre < ka.eventos_min_sobre_q_umbral) {
    fallos.push(`${nSobre} eventos con Qp ≥ Q${ka.tr_umbral} (${qUmbral} m³/s) < ${ka.eventos_min_sobre_q_umbral}`);
  }
  const met = { n_eventos_independientes: n, no_independientes: noIndep, n_sobre_q_umbral: nSobre };
  if (n >= 2) {
    let suma = 0;
    for (const f of filas) suma += f.error;
    const media = suma / n;
    let sc = 0;
    for (const f of filas) sc += (f.error - media) ** 2;
    const s = Math.sqrt(sc / (n - 1));
    const t = tStudent(ka, n - 1);
    let su = 0;
    for (const f of filas) su += (f.error_banda[1] - f.error_banda[0]) / 2;
    const u = su / n;
    const semi = Math.sqrt((t * s / Math.sqrt(n)) ** 2 + u ** 2);
    const ic = [media - semi, media + semi];
    const nOk = filas.filter((f) => f.dentro_umbral).length;
    const fr = ka.fraccion_min_eventos;
    Object.assign(met, { sesgo_medio: media, desviacion: s, t, semiancho_curva: u, ic, n_dentro_umbral: nOk });
    if (Math.abs(media) > ka.sesgo_max_pct / 100) fallos.push(`|sesgo medio| ${(Math.abs(media) * 100).toFixed(1)} % > ${ka.sesgo_max_pct} %`);
    if (ka.ic_debe_contener_cero && !(ic[0] <= 0 && 0 <= ic[1])) {
      fallos.push(`el IC ${ka.nivel_confianza_pct} % del sesgo [${(ic[0] * 100).toFixed(1)} %; ${(ic[1] * 100).toFixed(1)} %] no contiene 0`);
    }
    if (nOk * fr.denominador < fr.numerador * n) {
      fallos.push(`${nOk}/${n} eventos con |error| ≤ ${ka.error_evento_max_pct} % en toda la banda de la curva (< ${fr.numerador}/${fr.denominador})`);
    }
  }
  return { cumple: fallos.length === 0, fallos, metricas: met, eventos: filas };
}

/** Condición (c), decisión 44. Tc (D de diseño) y Q umbral salen de la evidencia de (b). */
function evaluarC(ka, ev, b, torm) {
  if (!ev.length) return { estado: 'pendiente', motivo: MOTIVO_C_SIN_EVENTOS };
  const n = ev.length;
  if (b.estado !== 'cumplida' || !torm) {
    return { estado: 'pendiente', motivo: `pendiente: ${n} eventos registrados; falta la evidencia de (b) (Tc y Q${ka.tr_umbral} de diseño de una corrida del motor con este CN)` };
  }
  const inc = ev.map((e) => [e.id, faltasEventoC(e, ka)]).filter(([, f]) => f.length);
  if (inc.length) {
    return { estado: 'pendiente', motivo: `pendiente: ${n} eventos registrados; sin los datos que exige la decisión 44: `
      + inc.map(([id, f]) => `${id}: falta ${f.join(', ')}`).join('; ') };
  }
  const sens = torm.arc.sensibilidad.find((s) => s.arc === ka.arc_umbral);
  const qUmbral = Number(sens.por_tr.find((x) => trTxt(x.Tr) === ka.tr_umbral).Qp_m3s);
  const r = evaluarAceptacionC(ka, ev, qUmbral, Number(torm.duracion_min));
  return r.cumple
    ? { estado: 'cumplida', motivo: null, aceptacion: r }
    : { estado: 'pendiente', motivo: `pendiente: no cumple la decisión 44: ${r.fallos.join('; ')}`, aceptacion: r };
}

/**
 * Condición (d): la correspondencia espacial la calcula producir_cn (necesita la geometría); aquí se comprueba
 * que es coherente con los criterios y con HF_POMCA_CAUDALES_MAX, y se recalcula el contraste de caudales.
 */
function evaluarD(k, reg, pomca, b, torm, ruta) {
  const err = (m) => new CNError('CN_JSON_INVALIDO', `${ruta}: condición (d): ${m}`);
  const ev = reg?.evidencia || {};
  if (ev.dato_pomca?.sha256_contenido !== pomca.sha256_contenido) {
    throw err('el dato POMCA registrado no es HF_POMCA_CAUDALES_MAX verificado');
  }
  const corr = ev.correspondencia;
  if (!corr) return { estado: 'pendiente' };
  const co = k.correspondencia;
  if (corr.criterio?.fraccion_min_cuenca_hidroflow_pct !== co.fraccion_min_cuenca_hidroflow_pct
    || corr.criterio?.fraccion_min_subcuenca_pomca_pct !== co.fraccion_min_subcuenca_pomca_pct) {
    throw err('la correspondencia se calculó con otro criterio que el de HF_CN_CONDICIONES_D31');
  }
  const porCodigo = Object.fromEntries(pomca.subcuencas.map((x) => [x.codigo_nss, x]));
  for (const c of corr.candidatos || []) {
    if (!porCodigo[c.codigo_nss] || porCodigo[c.codigo_nss].nombre !== c.nombre) {
      throw err(`la subcuenca ${c.codigo_nss} ${c.nombre} no está en HF_POMCA_CAUDALES_MAX`);
    }
  }
  const m = (corr.candidatos || [])[0];
  const corresponde = !!m && m.fraccion_cuenca_hidroflow_pct >= co.fraccion_min_cuenca_hidroflow_pct
    && m.fraccion_subcuenca_pomca_pct >= co.fraccion_min_subcuenca_pomca_pct;
  if (corresponde !== corr.corresponde || (corresponde && corr.subcuenca?.codigo_nss !== m.codigo_nss)) {
    throw err('la correspondencia registrada no se sigue de las fracciones y del criterio');
  }
  if (!corresponde) return { estado: 'no_disponible_demostrado' };
  if (b.estado !== 'cumplida') return { estado: 'pendiente' };
  const s = porCodigo[m.codigo_nss];
  const qPo = Object.fromEntries(pomca.tr.map((t, i) => [trTxt(t), s.q_centesimas_m3s[i] / 100]));
  const filas = (torm.qp_diseno || []).filter((r) => qPo[trTxt(r.Tr)] !== undefined).map((r) => {
    const qp = qPo[trTxt(r.Tr)];
    const razon = r.Qp_m3s / qp;
    return { tr: trTxt(r.Tr), q_pomca_m3s: qp, razon,
      advertencia: razon > k.razon_advertencia_max_centesimas / 100 || razon < k.razon_advertencia_min_centesimas / 100 };
  });
  const reg2 = Object.fromEntries((ev.contraste?.filas || []).map((f) => [trTxt(f.tr), f]));
  if (!filas.length || filas.length !== Object.keys(reg2).length) throw err('tabla de contraste incompleta');
  for (const f of filas) {
    const r = reg2[f.tr];
    if (!r || r.q_pomca_m3s !== f.q_pomca_m3s || Math.abs(r.razon - f.razon) > 1e-3 || r.advertencia !== f.advertencia) {
      throw err(`la tabla de contraste no coincide en Tr ${f.tr} (Q POMCA ${f.q_pomca_m3s}, razón ${f.razon.toFixed(3)})`);
    }
  }
  return { estado: 'cumplida' };
}

/**
 * Decisiones 31 y 32: vuelve a calcular las cuatro condiciones con los archivos ya verificados por SHA-256.
 * Devuelve { estado, faltantes: [{ id, descripcion, motivo }] }; si cn.json declara otra cosa → error.
 */
function evaluarD31(doc, dir, ruta) {
  const c31 = doc.condiciones_d31;
  if (!c31 || !Array.isArray(c31.faltantes) || !c31.cobertura_id || !Array.isArray(c31.condiciones)) {
    throw new CNError('CN_JSON_INVALIDO', `${ruta}: no trae condiciones_d31 (decisión 31). Vuelva a correr hf_geo.producir_cn`);
  }
  const leer = (id) => JSON.parse(fs.readFileSync(path.join(dir, doc.tablas[id].archivo), 'utf-8'));
  const cond = leer('HF_CN_CONDICIONES_D31');
  const fuentes = leer('HF_FUENTES_CN');
  const eventos = leer('HF_EVENTOS_QP_OBSERVADOS');
  const pomca = leer('HF_POMCA_CAUDALES_MAX');
  const arcDoc = leer('HF_ARC_NEH630_T10_1');
  if ((cond.decision_32 || {}).numero !== 32 || (cond.condiciones || []).some((c) => 'estado' in c)) {
    throw new CNError('CN_JSON_DESACTUALIZADO', `${ruta}: HF_CN_CONDICIONES_D31 no es de la decisión 32 (estados calculados)`);
  }
  const reg = Object.fromEntries(c31.condiciones.map((c) => [c.id, c]));
  // Evidencia de (b): copia de tormenta_diseno.json junto a cn.json, con su SHA-256.
  let torm = null;
  const eb = doc.evidencias_d31?.b;
  if (eb) {
    const p = path.join(path.dirname(ruta), eb.archivo);
    if (!fs.existsSync(p)) throw new CNError('CN_JSON_DESACTUALIZADO', `falta ${p} (evidencia de la condición (b))`);
    const sh = sha256Archivo(p);
    if (sh !== eb.sha256 || reg.b?.evidencia?.sha256 !== sh) {
      throw new CNError('CN_JSON_DESACTUALIZADO', `${eb.archivo}: SHA-256 ${sh} distinto del registrado en cn.json (${eb.sha256})`);
    }
    torm = JSON.parse(fs.readFileSync(p, 'utf-8'));
  }
  const k = Object.fromEntries(cond.condiciones.map((c) => [c.id, c.criterios]));
  const calc = {};
  // (a)
  {
    const cob = c31.cobertura_id;
    const f = (fuentes.fuentes || []).find((x) => x.id === cob);
    const ok = (k.a.coberturas_validas || []).includes(cob) && f && (k.a.roles_validos || []).includes(f.rol)
      && (f.admisible === true || !k.a.exige_admisible);
    calc.a = ok ? { estado: 'cumplida' } : { estado: 'pendiente',
      motivo: f ? `cobertura ${cob} no admisible (${f.estado}): ${(f.motivos_no_admisible || []).join('; ')}` : `cobertura ${cob} no válida para (a)` };
  }
  calc.b = evaluarB(k.b, torm, Number(doc.cn?.valor_4d), arcDoc);
  // (c): eventos de esta cuenca con los criterios de aceptación de la decisión 44.
  {
    const ka = k.c.criterios_aceptacion;
    if (!ka || ka.decision !== 44) {
      throw new CNError('CN_JSON_DESACTUALIZADO', `${ruta}: HF_CN_CONDICIONES_D31 sin los criterios de aceptación de (c) de la decisión 44`);
    }
    const cs = c31.cuenca_sha256;
    calc.c = evaluarC(ka, (eventos.eventos || []).filter((e) => cs && e.cuenca_sha256 === cs), calc.b, torm);
  }
  calc.d = evaluarD(k.d, reg.d, pomca, calc.b, torm, ruta);
  const faltantes = [];
  for (const c of cond.condiciones) {
    const r = calc[c.id];
    if (!ESTADOS_D31.includes(r.estado)) throw new Error(`estado ${r.estado}`);
    if (reg[c.id]?.estado !== r.estado) {
      throw new CNError('CN_JSON_INVALIDO', `${ruta}: condición (${c.id}) registrada como ${reg[c.id]?.estado ?? 'ausente'}; `
        + `calculada con HF_CN_CONDICIONES_D31 y sus evidencias: ${r.estado} (decisión 32)`);
    }
    if (!(c.cuenta_como_cumplida || []).includes(r.estado)) {
      faltantes.push({ id: c.id, descripcion: c.descripcion, motivo: reg[c.id]?.motivo || r.motivo || r.estado });
    }
  }
  const estado = faltantes.length ? 'provisional' : 'admisible';
  const ids = faltantes.map((f) => f.id);
  if (estado !== doc.estado || JSON.stringify([...c31.faltantes].sort()) !== JSON.stringify([...ids].sort())) {
    throw new CNError('CN_JSON_INVALIDO', `${ruta}: estado ${doc.estado} (faltan ${c31.faltantes.join(', ') || 'ninguna'}) `
      + `no coincide con la decisión 31 calculada con HF_CN_CONDICIONES_D31 y sus evidencias: ${estado}`
      + ` (faltan ${ids.join(', ') || 'ninguna'})`);
  }
  return { estado, faltantes, condiciones: Object.fromEntries(Object.entries(calc).map(([i, r]) => [i, r.estado])) };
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
  OPCIONES, REGLA_DOBLE_CONTEO, PRODUCTO_CN, TABLAS_REQUERIDAS, evaluarB, trTxt,
  evaluarC, evaluarAceptacionC, tStudent,
};
