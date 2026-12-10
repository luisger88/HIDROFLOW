/**
 * contraste_iguana.cjs — decisiones 45 y 46 en el motor (R4-C3-8). Mismo cálculo que hf_geo/contraste_iguana.py.
 *
 * Dato gobernado: 07_TOOLBOX/datos_gobernados/HF_CONTRASTE_IGUANA.json (verificado por sha256_contenido).
 *
 * Decisión 45: percentil de cada Tr de HidroFlow en la nube completa (rango medio) y aviso si cae fuera del rango
 *   SCS-comparable. Es contraste, no validación.
 * Decisión 46: estimación central (Qp de HidroFlow; valida la condición (c)) separada del caudal de diseño
 *   normativo = envolvente de los métodos que CALCULA EL MOTOR con entradas gobernadas × factor del §3.6.2 del
 *   PIOM. La nube de terceros nunca entra en el normativo (decisión 32). El nivel (I/II/III) se calcula con los
 *   años de caudal registrado de la cuenca (HF_EVENTOS_QP_OBSERVADOS); nunca se declara. Nivel I: ×1 solo con ≥ 2
 *   naturalezas calculadas por el motor Y sensibilidad registrada; si no, ×2. Hoy: una naturaleza → ×2.
 * Decisión 47: árbol de subcuencas de la corrida 3 (igual que arbol_subcuencas en Python).
 */
const fs = require('fs');
const path = require('path');
const { sha256Contenido } = require('./arc_gobernado.cjs');
const { dirDatosGobernados } = require('./cn_origen.cjs');

const IDENTIFICADOR = 'HF_CONTRASTE_IGUANA';
const NATURALEZA_HIDROFLOW = 'hidrograma_sintetico';
const TOL_CIERRE_AREA = 0.005;

class ContrasteIguanaError extends Error {
  constructor(m) { super(m); this.name = 'ContrasteIguanaError'; }
}

const trTxt = (tr) => String(Number(tr));
const r2 = (x) => Math.round(x * 100) / 100;

function cargarJsonGobernado(nombre, identificador) {
  const ruta = path.join(dirDatosGobernados(), `${nombre}.json`);
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(ruta, 'utf-8'));
  } catch (e) {
    throw new ContrasteIguanaError(`${ruta}: no se pudo leer: ${e.message}`);
  }
  if (doc.identificador !== identificador) throw new ContrasteIguanaError(`${ruta}: identificador ${doc.identificador}`);
  if (doc.sha256_contenido !== sha256Contenido(doc)) {
    throw new ContrasteIguanaError(`${ruta}: sha256_contenido no coincide con el contenido`);
  }
  return doc;
}

function cargar() {
  const doc = cargarJsonGobernado(IDENTIFICADOR, IDENTIFICADOR);
  const cat = doc.catalogo_naturalezas?.naturalezas || {};
  for (const s of doc.nube || []) {
    if (!(s.naturaleza_metodo in cat)) throw new ContrasteIguanaError(`${s.id}: naturaleza_metodo fuera del catálogo`);
    if (s.q_centesimas_m3s.length !== s.tr.length) throw new ContrasteIguanaError(`${s.id}: tr / q no válidos`);
  }
  if ((doc.regla_piom_362?.niveles || []).map(n => n.nivel).join() !== 'I,II,III') {
    throw new ContrasteIguanaError('regla_piom_362.niveles debe tener I, II y III');
  }
  return doc;
}

function valoresEnTr(doc, tr, filtro = null) {
  const t = trTxt(tr);
  const out = [];
  for (const s of doc.nube) {
    if (filtro && !filtro(s)) continue;
    s.tr.forEach((x, i) => { if (trTxt(x) === t) out.push([s.id, s.q_centesimas_m3s[i] / 100]); });
  }
  return out;
}

function percentil(valores, q) {
  const menores = valores.filter(v => v < q).length;
  const iguales = valores.filter(v => v === q).length;
  return 100 * (menores + 0.5 * iguales) / valores.length;
}

/** Decisión 45. qpDiseno: [{Tr, Qp_m3s}]. */
function contrasteNube(doc, qpDiseno) {
  const filas = [];
  const avisos = [];
  for (const r of qpDiseno) {
    const qh = Number(r.Qp_m3s);
    const vals = valoresEnTr(doc, r.Tr).map(x => x[1]);
    const scs = valoresEnTr(doc, r.Tr, s => s.scs_comparable).map(x => x[1]);
    if (!vals.length) {
      filas.push({ tr: trTxt(r.Tr), q_hidroflow_m3s: r2(qh), n_nube: 0, percentil: null,
        rango_scs_comparable_m3s: null, fuera_rango_scs: null });
      avisos.push(`Tr ${trTxt(r.Tr)}: sin valores en la nube`);
      continue;
    }
    const p = percentil(vals, qh);
    const rango = scs.length ? [Math.min(...scs), Math.max(...scs)] : null;
    const fuera = rango ? (qh < rango[0] || qh > rango[1]) : null;
    filas.push({ tr: trTxt(r.Tr), q_hidroflow_m3s: r2(qh), n_nube: vals.length, percentil: Math.round(p * 10) / 10,
      nube_min_m3s: Math.min(...vals), nube_max_m3s: Math.max(...vals), rango_scs_comparable_m3s: rango,
      n_scs_comparable: scs.length, fuera_rango_scs: fuera });
    if (!rango) avisos.push(`Tr ${trTxt(r.Tr)}: sin series SCS-comparables en la nube`);
    else if (fuera) {
      avisos.push(`Tr ${trTxt(r.Tr)}: Q HidroFlow ${qh.toFixed(2)} m³/s fuera del rango SCS-comparable `
        + `${rango[0].toFixed(2)}-${rango[1].toFixed(2)} m³/s (percentil ${p.toFixed(1)} de la nube)`);
    }
  }
  return { decision: 45, naturaleza_del_resultado: 'contraste (no validación)', filas, avisos };
}

function aniosRegistro(eventos, cuencaSha256) {
  if (!cuencaSha256) return 0;
  return new Set((eventos.eventos || []).filter(e => e.cuenca_sha256 === cuencaSha256)
    .map(e => String(e.inicio).slice(0, 4))).size;
}

function nivelPorRegistros(doc, anios) {
  if (!(Number.isInteger(anios) && anios >= 0)) throw new ContrasteIguanaError(`años de registro no válidos: ${anios}`);
  const n = doc.regla_piom_362.niveles.find(x => anios >= x.anios_min && (x.anios_max_excl == null || anios < x.anios_max_excl));
  if (!n) throw new ContrasteIguanaError(`sin nivel para ${anios} años`);
  return n;
}

function sensibilidadEnTormenta(torm) {
  const arcs = new Set((torm?.arc?.sensibilidad || []).map(s => s.arc));
  return ['I', 'II', 'III'].every(a => arcs.has(a)) && Boolean(torm?.sensibilidad_duracion);
}

/** Único método que hoy calcula el motor con entradas gobernadas (ver metodos_motor_scs en Python). */
function metodosMotorScs(qpCentral) {
  return [{ id: 'hidroflow_scs_cn', metodo: 'SCS-CN con hidrograma unitario sintético (motor HidroFlow)',
    naturaleza: NATURALEZA_HIDROFLOW, qp: qpCentral }];
}

/**
 * Decisión 46 (corregida): envolvente SOLO de métodos calculados por el motor con entradas gobernadas
 * (metodosMotor: [{id, metodo, naturaleza, qp: [{Tr, Qp_m3s}]}]). La nube de terceros es solo contraste
 * (decisión 45) y nunca entra (decisión 32). Del dato gobernado solo se usan el catálogo y la regla del §3.6.2.
 */
function disenoNormativo(doc, metodosMotor, anios, sensibilidadRegistrada) {
  const n = nivelPorRegistros(doc, anios);
  const cat = doc.catalogo_naturalezas.naturalezas;
  if (!metodosMotor?.length) throw new ContrasteIguanaError('sin métodos calculados por el motor');
  const idsNube = new Set(doc.nube.map(s => s.id));
  for (const m of metodosMotor) {
    if (idsNube.has(m.id)) throw new ContrasteIguanaError(`${m.id}: es una serie de la nube de terceros; no entra en el normativo`);
    if (!(m.naturaleza in cat) || m.naturaleza === 'no_declarada') {
      throw new ContrasteIguanaError(`${m.id}: naturaleza ${m.naturaleza} fuera del catálogo`);
    }
  }
  const nats = [...new Set(metodosMotor.map(m => m.naturaleza))].sort();
  let factor;
  let motivo;
  if (n.nivel === 'I') {
    const multi = nats.length >= 2 && sensibilidadRegistrada;
    factor = multi ? 1 : n.factor_seguridad_centesimas / 100;
    const falta = [[`≥ 2 naturalezas calculadas por el motor (tiene ${nats.length})`, nats.length >= 2],
      ['sensibilidad registrada', sensibilidadRegistrada]].filter(([, ok]) => !ok).map(([x]) => x);
    motivo = multi ? 'envolvente del motor con ≥ 2 naturalezas distintas y sensibilidad registrada: ×1 (p. 3-75)'
      : `nivel I sin ${falta.join(' ni ')}: ×${factor} (p. 3-75)`;
  } else {
    factor = n.factor_seguridad_centesimas / 100;
    motivo = `nivel ${n.nivel}: ×${factor}`;
  }
  const filas = metodosMotor[0].qp.map((r0) => {
    const t = trTxt(r0.Tr);
    const cand = [];
    for (const m of metodosMotor) for (const r of m.qp) if (trTxt(r.Tr) === t) cand.push([m.id, Number(r.Qp_m3s)]);
    const [sid, env] = cand.reduce((a, x) => (x[1] > a[1] || (x[1] === a[1] && x[0] > a[0]) ? x : a));
    return { tr: t, estimacion_central_m3s: r2(Number(r0.Qp_m3s)), envolvente_m3s: r2(env), envolvente_metodo: sid,
      n_metodos: cand.length, factor, q_diseno_normativo_m3s: r2(env * factor) };
  });
  return { decision: 46, nivel: n.nivel, anios_registro_caudal: anios, criterio_nivel: n.criterio_registros,
    sensibilidad_registrada: sensibilidadRegistrada,
    metodos_motor: metodosMotor.map(m => ({ id: m.id, metodo: m.metodo ?? null, naturaleza: m.naturaleza })),
    naturalezas_motor: nats, naturalezas_catalogo: Object.keys(cat).sort(), factor, motivo_factor: motivo, cita: n.cita,
    regla: doc.regla_piom_362.niveles[0].condicion_factor, nube_de_terceros_en_normativo: false,
    origen_envolvente: 'solo métodos calculados por el motor con entradas gobernadas (decisiones 32 y 46); '
      + 'la nube de terceros es solo contraste (decisión 45)',
    filas, nota: 'la estimación central valida la condición (c); el diseño normativo no se valida, se adopta' };
}

/** Decisión 47: árbol de la tabla 2.15 (ver arbol_subcuencas en hf_geo/contraste_iguana.py). */
function arbolSubcuencas(doc) {
  const subs = doc.subcuencas;
  const total = doc.cuenca_total.area_centesimas_km2;
  const padres = {};
  for (const s of subs) if (s.nombre === s.microcuenca) padres[s.microcuenca] = s;
  const primer = subs.filter(s => padres[s.microcuenca] === s || !(s.microcuenca in padres));
  const grupos = primer.map((p) => {
    const esPadre = padres[p.microcuenca] === p;
    const hijos = esPadre ? subs.filter(s => s.microcuenca === p.microcuenca && s !== p) : [];
    let miembros = [{ ...p, tipo: 'hoja' }];
    if (hijos.length) {
      const resto = p.area_centesimas_km2 - hijos.reduce((a, h) => a + h.area_centesimas_km2, 0);
      if (resto < 0) throw new ContrasteIguanaError(`${p.nombre}: la suma de sus subcuencas supera su área`);
      miembros = [...hijos.map(h => ({ ...h, tipo: 'hoja' })),
        { ...p, nombre: `${p.nombre} (resto)`, area_centesimas_km2: resto, tipo: 'resto_microcuenca' }];
    }
    return { microcuenca: p.nombre, area_centesimas_km2: p.area_centesimas_km2, tc_centesimas_h: p.tc_centesimas_h, miembros };
  });
  const residual = total - grupos.reduce((a, g) => a + g.area_centesimas_km2, 0);
  if (residual < 0) throw new ContrasteIguanaError('la suma del primer nivel supera la cuenca total');
  const hojas = grupos.flatMap(g => g.miembros);
  const sumaHojas = hojas.reduce((a, h) => a + h.area_centesimas_km2, 0);
  const cierre = (sumaHojas + residual) / total - 1;
  return { grupos, hojas, residual_centesimas_km2: residual, residual_fraccion: residual / total,
    total_centesimas_km2: total, cierre_area_rel: cierre, cierre_ok: Math.abs(cierre) <= TOL_CIERRE_AREA };
}

/** Salida de --contraste-iguana en hf_hydro_cli.cjs (contraste_caudales.json). */
function evaluarContraste({ qpDiseno, tormentaDoc, cuencaSha256 = null }) {
  const doc = cargar();
  const eventos = cargarJsonGobernado('HF_EVENTOS_QP_OBSERVADOS', 'HF_EVENTOS_QP_OBSERVADOS');
  const anios = aniosRegistro(eventos, cuencaSha256);
  return {
    version: 'R4-C3-8',
    dato: { archivo: `${IDENTIFICADOR}.json`, version: doc.version, sha256_contenido: doc.sha256_contenido },
    registros_caudal: { fuente: 'HF_EVENTOS_QP_OBSERVADOS.json', sha256_contenido: eventos.sha256_contenido,
      cuenca_sha256: cuencaSha256, anios_con_registro: anios },
    contraste_nube: contrasteNube(doc, qpDiseno),
    diseno_normativo: disenoNormativo(doc, metodosMotorScs(qpDiseno), anios, sensibilidadEnTormenta(tormentaDoc)),
  };
}

module.exports = {
  ContrasteIguanaError, IDENTIFICADOR, cargar, cargarJsonGobernado, valoresEnTr, percentil, contrasteNube,
  aniosRegistro, nivelPorRegistros, metodosMotorScs, disenoNormativo, sensibilidadEnTormenta, arbolSubcuencas, evaluarContraste, trTxt,
};
