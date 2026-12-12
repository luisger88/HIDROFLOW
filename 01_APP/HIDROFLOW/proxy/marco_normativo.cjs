/**
 * marco_normativo.cjs — Propósito de la obra y marco normativo gobernado (R4-PR-1).
 *
 * El motor recibe --proposito (lista cerrada del dato gobernado HF_MARCO_NORMATIVO_PROPOSITO.json, R4-NM-2) y
 * agrega a ContratoCuenca.json un bloque "marco_normativo" con lo que el marco exige o permite. Sin --proposito
 * este módulo ni se carga: la salida del motor no cambia.
 *
 * Decisiones de ingeniería (R4-PR-1):
 *   D1. Tr 15: la IDF gobernada (HF_IDF_RED_EPM_2024) está tabulada por Tr (k-n-c por Tr, sin T explícito en la
 *       ecuación). La intensidad de Tr 15 se interpola linealmente en la variable reducida de Gumbel
 *       y = −ln(−ln(1 − 1/T)) entre Tr 10 y Tr 25, y se marca "interpolado_idf".
 *   D2. Bloque marco_normativo: Tr exigidos y permitidos con su cita, caudales de esos Tr, reglas que el motor no
 *       cumple ("no_cumple_motor") y casos sin Tr de diseño en las fuentes ("no_establecido_en_fuentes").
 *   D3. Diseño con ARC II; para ocupacion_cauce_natural y acotamiento_ronda_hidrica, sensibilidad ARC III
 *       (regla AR-M3) que nunca reemplaza el caudal de diseño.
 *   D4. alcantarillado_pluvial_epm: A ≥ 80 ha → "fuera_de_dominio_norma_epm" (R04: Racional con A < 80 ha);
 *       A < 80 ha → "metodo_racional_no_implementado".
 *   D5. El cálculo vive solo aquí (JS): hf_geo (Python) no evalúa la IDF ni calcula hidrogramas.
 *
 * Dato alterado (hash que no corresponde, o distinto del sellado aquí) → MarcoNormativoError DATO_INVALIDO
 * (código 1). Propósito fuera de la lista → PROPOSITO_INVALIDO (código 2).
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ARCHIVO_MARCO = 'HF_MARCO_NORMATIVO_PROPOSITO.json';
const MARCO_ID = 'HF_MARCO_NORMATIVO_PROPOSITO';
const MARCO_VERSION = '1.1';
// v1.0 sellada con R4-NM-2 (commit 69f30c3: c14cbcfd…eb770); v1.1 con R4-NM-3 (autoridad AMVA por jurisdicción).
// Un cambio del dato exige revisar este módulo.
const MARCO_SHA256_CONTENIDO = '1473704754cb06acc5dfc3bc90b918abb2a6c631c363373faf69d7c4573665a5';
const ARCHIVO_EPM = 'HF_REQUISITOS_NORMA_EPM.json';
const EPM_ID = 'HF_REQUISITOS_NORMA_EPM';
const EPM_SHA256_CONTENIDO = '0956c90776f686bd716f04d994c25458e1a749169cad8544058c7b3aaa442641';
const PROPOSITOS = ['ocupacion_cauce_natural', 'acotamiento_ronda_hidrica', 'alcantarillado_pluvial_epm'];
const CAMPOS_TR = ['tr_diseno', 'tr_adicional'];

class MarcoNormativoError extends Error {
  constructor(codigo, mensaje) {
    super(mensaje);
    this.name = 'MarcoNormativoError';
    this.codigo = codigo;   // PROPOSITO_INVALIDO | DATO_INVALIDO
  }
}

function dirDatos() {
  return process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'datos_gobernados');
}

/** JSON canónico = json.dumps(sort_keys=True, ensure_ascii=False, separators=(",", ":")). */
function jsonCanonico(v) {
  if (Array.isArray(v)) return `[${v.map(jsonCanonico).join(',')}]`;
  if (v && typeof v === 'object') {
    return `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${jsonCanonico(v[k])}`).join(',')}}`;
  }
  return JSON.stringify(v);
}

function sha256Contenido(doc) {
  const cuerpo = { ...doc };
  delete cuerpo.sha256_contenido;
  return crypto.createHash('sha256').update(jsonCanonico(cuerpo), 'utf8').digest('hex');
}

function leerGobernado(ruta, id, sellado) {
  let bytes, doc;
  try {
    bytes = fs.readFileSync(ruta);
    doc = JSON.parse(bytes.toString('utf-8'));
  } catch (e) {
    throw new MarcoNormativoError('DATO_INVALIDO', `No se pudo leer ${ruta}: ${e.message}`);
  }
  if (doc.identificador !== id) {
    throw new MarcoNormativoError('DATO_INVALIDO', `${ruta}: identificador ${doc.identificador}, se esperaba ${id}`);
  }
  const calc = sha256Contenido(doc);
  if (doc.sha256_contenido !== calc) {
    throw new MarcoNormativoError('DATO_INVALIDO',
      `${ruta}: sha256_contenido no coincide con el contenido (archivo editado sin regenerar el hash)`);
  }
  if (calc !== sellado) {
    throw new MarcoNormativoError('DATO_INVALIDO',
      `${ruta}: sha256_contenido ${calc} distinto del sellado en marco_normativo.cjs (${sellado})`);
  }
  return {
    doc,
    registro: {
      archivo: `07_TOOLBOX/datos_gobernados/${path.basename(ruta)}`,
      version: doc.version,
      sha256_contenido: calc,
      sha256_archivo: crypto.createHash('sha256').update(bytes).digest('hex'),
    },
  };
}

/** Carga y verifica el marco y la norma EPM a la que remite. */
function cargarMarco({ rutaMarco = path.join(dirDatos(), ARCHIVO_MARCO), rutaEpm = path.join(dirDatos(), ARCHIVO_EPM) } = {}) {
  const marco = leerGobernado(rutaMarco, MARCO_ID, MARCO_SHA256_CONTENIDO);
  const ids = (marco.doc.propositos || []).map((p) => p.id);
  if (marco.doc.version !== MARCO_VERSION || JSON.stringify(ids) !== JSON.stringify(PROPOSITOS)) {
    throw new MarcoNormativoError('DATO_INVALIDO', `${rutaMarco}: se esperaba la versión ${MARCO_VERSION} con los `
      + `propósitos ${PROPOSITOS.join(', ')}`);
  }
  const epm = leerGobernado(rutaEpm, EPM_ID, EPM_SHA256_CONTENIDO);
  const ref = marco.doc.propositos.find((p) => p.id === 'alcantarillado_pluvial_epm').referencia;
  if (ref.sha256_contenido !== epm.registro.sha256_contenido || ref.version !== epm.doc.version) {
    throw new MarcoNormativoError('DATO_INVALIDO', `${rutaEpm}: no es la versión a la que remite ${MARCO_ID}`);
  }
  // Toda regla que el motor evalúa (tablas de abajo) debe existir en el dato con la exigencia declarada.
  for (const [prop, tabla] of Object.entries(EVALUACION_MOTOR)) {
    for (const [id, ev] of Object.entries(tabla)) {
      const r = reglaDe(marco.doc, prop, id);
      if (!r || r.exigencia !== ev.exigencia) {
        throw new MarcoNormativoError('DATO_INVALIDO', `${rutaMarco}: la regla ${id} (${prop}) no existe o cambió de exigencia`);
      }
    }
  }
  const jAmva = jurisdiccionAmva(marco.doc);
  for (const [id, ev] of Object.entries(EVALUACION_MOTOR_AMVA)) {
    const r = (jAmva?.reglas || []).find((x) => x.id === id);
    if (!r || r.exigencia !== ev.exigencia) {
      throw new MarcoNormativoError('DATO_INVALIDO', `${rutaMarco}: la regla ${id} del AMVA no existe o cambió de exigencia`);
    }
  }
  for (const [prop, casos] of Object.entries(CASOS_TR_DISENO)) {
    for (const c of casos) {
      if (!reglaDe(marco.doc, prop, c.regla)) {
        throw new MarcoNormativoError('DATO_INVALIDO', `${rutaMarco}: falta la regla ${c.regla} (${prop})`);
      }
    }
  }
  return { marco, epm };
}

function resolverProposito(valor) {
  const v = String(valor ?? '').trim();
  if (!PROPOSITOS.includes(v)) {
    throw new MarcoNormativoError('PROPOSITO_INVALIDO',
      `--proposito inválido: "${valor}" (lista cerrada de ${MARCO_ID}: ${PROPOSITOS.join(' | ')})`);
  }
  return v;
}

function jurisdiccionAmva(doc) {
  const p = doc.propositos.find((x) => x.id === 'ocupacion_cauce_natural');
  return (p?.autoridad_por_jurisdiccion?.jurisdicciones || []).find((j) => j.id === ID_JURISDICCION_AMVA) || null;
}

function reglaDe(doc, proposito, id) {
  const p = doc.propositos.find((x) => x.id === proposito);
  return (p?.reglas || []).find((r) => r.id === id) || null;
}

// ═══════════════════════════════════════════════════════
// D1 — Tr 15 por interpolación en la variable reducida de Gumbel
// ═══════════════════════════════════════════════════════
const TR_INTERPOLADOS = { 15: [10, 25] };

function variableGumbel(T) {
  return -Math.log(-Math.log(1 - 1 / T));
}

/** I(T) lineal en y entre (T1, I1) y (T2, I2). */
function interpolarGumbel(T, T1, I1, T2, I2) {
  const y = variableGumbel(T), y1 = variableGumbel(T1), y2 = variableGumbel(T2);
  return I1 + (I2 - I1) * (y - y1) / (y2 - y1);
}

function trsDelMarco(doc, proposito) {
  if (proposito === 'alcantarillado_pluvial_epm') return [];
  const p = doc.propositos.find((x) => x.id === proposito);
  const trs = new Set();
  for (const r of p.reglas) {
    if (!CAMPOS_TR.includes(r.campo) || r.exigencia === 'no_establecido') continue;
    const v = r.valores || {};
    if (Number.isFinite(v.tr_anios)) trs.add(v.tr_anios);
    if (Number.isFinite(v.tr_minimo_anios)) trs.add(v.tr_minimo_anios);
  }
  return [...trs].sort((a, b) => a - b);
}

// ═══════════════════════════════════════════════════════
// Evaluación del motor frente a las reglas (no está en el dato: es lo que hace este motor)
// ═══════════════════════════════════════════════════════
const R_SERIES = 'El motor (SCS-CN con HU e IDF de diseño) no usa ni verifica series observadas de niveles o caudales en la cuenca.';
const R_FRECUENCIA = 'El motor no hace análisis de frecuencia de caudales máximos; R4-FQ-1 ajusta solo GEV y Gumbel, sin pruebas de bondad de ajuste, y queda fuera de la envolvente hasta la decisión 49.';
const R_CALIBRACION = 'El motor no se calibra ni se valida con caudales observados; solo tiene contrastes (PIOM La Iguaná, Tc frente al retardo SIATA).';
const EVALUACION_MOTOR = {
  acotamiento_ronda_hidrica: {
    'AR-T3': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'El motor no admite un Tr distinto de los que calcula: el Tr representativo de otro fenómeno (> 15 años) lo fija la autoridad y no se calcula.' },
    'AR-M5': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'El motor no integra información no sistemática (testimonios, huellas) en un análisis de frecuencia.' },
    'AR-I1': { exigencia: 'exige', estado: 'no_cumple_motor', razon: `${R_SERIES} No comprueba series diarias de 15 años o más con menos del 10 % de faltantes.` },
    'AR-I2': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'El motor no registra la antigüedad de los estudios de los que se toman caudales o niveles (PIOM, POMCA).' },
    'AR-I3': { exigencia: 'exige', estado: 'no_cumple_motor', razon: `${R_SERIES} No exige los 15 años de registro que sustituyen la serie de 100 años.` },
    'AR-F1': { exigencia: 'exige', estado: 'no_cumple_motor', razon: R_FRECUENCIA },
    'AR-C1': { exigencia: 'exige', estado: 'no_cumple_motor', razon: R_CALIBRACION },
    'AR-H1': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: 'Criterio hidráulico (sobreelevación y velocidad): el motor entrega caudales, no modela la hidráulica.' },
    'AR-H2': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: 'Criterio hidráulico (lámina, velocidad y su producto): el motor entrega caudales, no modela la hidráulica.' },
    'AR-H4': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: 'Evaluación del modelo hidráulico: fuera del motor.' },
    'AR-H5': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: 'Resolución de la cartografía del modelo hidráulico: fuera del motor.' },
  },
  ocupacion_cauce_natural: {
    'OC-08': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'Por remisión a 6.1.2: el motor no cumple AR-M5 (información no sistemática).' },
    'OC-09': { exigencia: 'exige', estado: 'no_cumple_motor', razon: `Por remisión a 6.1.2 (AR-I1 a AR-I3): ${R_SERIES}` },
    'OC-11': { exigencia: 'exige', estado: 'no_cumple_motor', razon: `Por remisión a 6.1.2 (AR-F1): ${R_FRECUENCIA}` },
    'OC-12': { exigencia: 'exige', estado: 'no_cumple_motor', razon: `Por remisión a 6.1.2 (AR-C1): ${R_CALIBRACION}` },
    'OC-13': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: 'Separación de pilas y modelo hidráulico: el motor entrega caudales, no modela la hidráulica.' },
  },
};

// Reglas del AMVA (ocupacion_cauce_natural, dentro del perímetro urbano de Medellín) y lo que hace el motor con cada una.
// Solo las que el dato marca como "exige". Estados: cumple_motor | no_cumple_motor | fuera_de_alcance_motor | sin_evaluar.
const R_AMVA_HIDRAULICA = 'Criterio hidráulico: el motor entrega caudales, no modela la hidráulica.';
const EVALUACION_MOTOR_AMVA = {
  'AMVA-01': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: 'La mancha de inundación de Tr 100 años es un resultado hidráulico: el motor no la delimita.' },
  'AMVA-02': { exigencia: 'exige', estado: 'cumple_motor', razon: 'El motor calcula la tormenta y el hidrograma para los Tr 2,33, 5, 10, 25, 50 y 100 años (tormenta_diseno.json); una prueba compara su lista con la del dato.' },
  'AMVA-03': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: `Secciones características y tipo de flujo: ${R_AMVA_HIDRAULICA}` },
  'AMVA-04': { exigencia: 'exige', estado: 'cumple_motor', razon: 'El motor entrega el caudal de Tr 100 años; que el canal tenga capacidad para evacuarlo es un criterio hidráulico fuera del motor.' },
  'AMVA-05': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'El motor no mayora en 40 % el caudal de Tr 100 años ni clasifica la corriente como torrencial.' },
  'AMVA-06': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'El motor no calcula el Tr 500 años (su lista llega a Tr 100) ni delimita zonas de inundación.' },
  'AMVA-07': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'El motor no calcula el Tr 500 años: su lista de Tr llega a 100 años.' },
  'AMVA-08': { exigencia: 'exige', estado: 'no_cumple_motor', razon: 'El motor estima la creciente de diseño con un solo método de transformación lluvia-escorrentía (SCS-CN con hidrograma unitario), no con al menos cuatro.' },
  'AMVA-09': { exigencia: 'exige', estado: 'sin_evaluar', razon: 'El motor calcula el Tc con varios métodos y adopta su promedio (resumirTc); en esta unidad no se verificó que sean al menos cuatro apropiados para la cuenca.' },
  'AMVA-12': { exigencia: 'exige', estado: 'sin_evaluar', razon: 'No se verificó en esta unidad que la salida especifique todos los elementos asociados (Tc, intensidades, suposiciones y criterios) en la forma que pide F-GAA-11.' },
  'AMVA-14': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: `Calibración del modelo hidráulico: ${R_AMVA_HIDRAULICA}` },
  'AMVA-15': { exigencia: 'exige', estado: 'fuera_de_alcance_motor', razon: `Socavación: ${R_AMVA_HIDRAULICA}` },
};
const ID_JURISDICCION_AMVA = 'suelo_urbano_amva';

// Casos de Tr de diseño. tr: número (calculado), o null → "no_establecido_en_fuentes".
const CASOS_TR_DISENO = {
  ocupacion_cauce_natural: [
    { regla: 'OC-03', caso: 'estructuras_hidraulicas_vias_transporte_portuarias', tr: 100 },
    { regla: 'OC-06', caso: 'captaciones_y_presas', tr: null },
    { regla: 'OC-07', caso: 'obras_de_proteccion', tr: null, razon: 'La guía las ubica fuera de la ronda hídrica y no les asigna período de retorno.' },
    { regla: 'OC-02', caso: 'ocupacion_que_no_afecta_la_ronda', tr: null },
  ],
  acotamiento_ronda_hidrica: [
    { regla: 'AR-T2', caso: 'lotico_sin_modificaciones', tr: 15 },
    { regla: 'AR-T5', caso: 'lentico', tr: 15 },
    { regla: 'AR-T4', caso: 'lotico_con_modificaciones', tr: 100, minimo: true },
    { regla: 'AR-T3', caso: 'periodos_humedos_modulados_por_otro_fenomeno', tr: null,
      razon: 'Tr representativo del fenómeno, mayor de 15 años, que debe considerar la Autoridad Ambiental: las fuentes no dan su valor.' },
  ],
};
const NOTA_AUTORIDAD = 'Las fuentes no establecen el Tr de diseño de este caso: la elección es de la autoridad competente. '
  + 'Se reportan Q15 y Q100 como referencia, no como caudal de diseño.';
const NOTA_ARC_III = 'ARC III con la lluvia de Tr años corresponde a un período de retorno del caudal mayor que Tr: '
  + 'la humedad antecedente alta y la lluvia de Tr años no son independientes de esa probabilidad conjunta. '
  + 'El diseño sigue con ARC II (decisión 37); este bloque es sensibilidad y nunca reemplaza el caudal de diseño.';

function citaDe(doc, regla) {
  const c = regla.cita;
  if (c === 'no_establecido' || !c) return 'no_establecido';
  const f = doc.fuentes[c.fuente] || {};
  return {
    regla: regla.id, fuente: c.fuente, documento: f.titulo ?? null, numeral: c.numeral,
    ...(c.pagina_pdf != null ? { pagina_pdf: c.pagina_pdf } : {}),
    ...(c.parrafo_docx != null ? { parrafo_docx: c.parrafo_docx } : {}),
    cita_textual: c.cita_textual,
  };
}

function citaEpm(epmDoc, id) {
  const r = epmDoc.requisitos.find((x) => x.id === id);
  return {
    regla: id, fuente: EPM_ID, documento: `${epmDoc.fuente.documento} (${epmDoc.fuente.codigo})`,
    numeral: r.numeral, pagina_pdf: r.pagina_pdf, pagina_impresa: r.pagina_impresa, cita_textual: r.cita_textual,
  };
}

/**
 * Bloque marco_normativo de ContratoCuenca.
 * @param {object} a
 * @param {string} a.proposito
 * @param {{marco, epm}} a.cargado         resultado de cargarMarco()
 * @param {number} a.areaKm2
 * @param {(Tr:number)=>object} a.caudalDiseno   ARC II: {Qp_m3s, Ptotal_mm, Pe_total_mm, idf}
 * @param {(Tr:number)=>object} [a.caudalArcIII] ARC III: {Qp_m3s, cn_efectivo}
 */
function construirMarco({ proposito, cargado, areaKm2, caudalDiseno, caudalArcIII }) {
  const doc = cargado.marco.doc;
  const p = doc.propositos.find((x) => x.id === proposito);
  const bloque = {
    unidad: 'R4-PR-1',
    proposito,
    descripcion: p.descripcion,
    dato: cargado.marco.registro,
  };

  if (proposito === 'alcantarillado_pluvial_epm') {
    const epmDoc = cargado.epm.doc;
    const r04 = epmDoc.requisitos.find((x) => x.id === 'R04');
    const areaMaxHa = r04.valores.area_max_ha;
    const areaHa = areaKm2 * 100;
    const fuera = !(areaHa < areaMaxHa);   // R04: borde "menor_que" (A = 80 ha queda fuera)
    bloque.referencia = { ...p.referencia, dato_verificado: cargado.epm.registro };
    bloque.dominio_epm = {
      area_ha: +areaHa.toFixed(6),
      dominio_racional: r04.valores.dominio_racional,
      area_max_ha: areaMaxHa, borde: r04.valores.borde,
      estado: fuera ? 'fuera_de_dominio_norma_epm' : 'metodo_racional_no_implementado',
      razon: fuera
        ? `A = ${+areaHa.toFixed(6)} ha ≥ ${areaMaxHa} ha: fuera del dominio del Método Racional de la norma EPM (R04, A < ${areaMaxHa} ha). `
          + 'Fuera de él la norma remite a SWMM o a métodos que EPM elige (R06-R12); el motor no aplica la norma EPM en este caso.'
        : `A = ${+areaHa.toFixed(6)} ha < ${areaMaxHa} ha: la norma EPM exige el Método Racional (R03, R04), que el motor no implementa (R4-PR-1, D4).`,
      citas: [citaEpm(epmDoc, 'R03'), citaEpm(epmDoc, 'R04')],
    };
    bloque.caudales = 'no_calculados';
    bloque.nota = 'El motor no calcula el caudal de diseño de alcantarillado pluvial EPM: ver dominio_epm.estado.';
    return bloque;
  }

  const trs = trsDelMarco(doc, proposito);
  const qCache = new Map();
  const q = (Tr) => { if (!qCache.has(Tr)) qCache.set(Tr, caudalDiseno(Tr)); return qCache.get(Tr); };

  const exigidos = [], permitidos = [], informados = [];
  for (const r of p.reglas) {
    if (!CAMPOS_TR.includes(r.campo) || r.exigencia === 'no_establecido') continue;
    const v = r.valores || {};
    const tr = Number.isFinite(v.tr_anios) ? v.tr_anios : (Number.isFinite(v.tr_minimo_anios) ? v.tr_minimo_anios : null);
    if (tr == null) continue;   // AR-T6 (horizonte del nivel del mar) y AR-T7 (sin Tr propio)
    const fila = {
      regla: r.id, campo: r.campo, exigencia: r.exigencia,
      ...(Number.isFinite(v.tr_anios) ? { tr_anios: v.tr_anios } : { tr_minimo_anios: v.tr_minimo_anios }),
      ...(v.caso ? { caso: v.caso } : {}), ...(v.obras ? { obras: v.obras } : {}), ...(v.uso ? { uso: v.uso } : {}),
      regla_texto: r.regla,
      cita: citaDe(doc, r),
    };
    if (r.id === 'AR-T3') fila.nota = 'Tr mínimo: el Tr del fenómeno (> 15 años) lo fija la autoridad; el motor reporta Q15 como cota inferior.';
    (r.exigencia === 'exige' ? exigidos : r.exigencia === 'permite' ? permitidos : informados).push(fila);
  }
  bloque.tr_exigidos = exigidos;
  bloque.tr_permitidos = permitidos;
  if (informados.length) bloque.tr_informados = informados;

  bloque.caudales = trs.map((Tr) => ({ Tr, arc: 'II', ...q(Tr) }));

  bloque.tr_diseno_por_caso = CASOS_TR_DISENO[proposito].map((c) => {
    const r = reglaDe(doc, proposito, c.regla);
    const base = { caso: c.caso, regla: c.regla, exigencia: r.exigencia };
    if (c.tr != null) {
      return { ...base, tr_diseno: c.tr, ...(c.minimo ? { tr_minimo: true } : {}), Qp_m3s: q(c.tr).Qp_m3s, cita: citaDe(doc, r) };
    }
    return {
      ...base, tr_diseno: 'no_establecido_en_fuentes',
      razon: c.razon ?? r.razon ?? r.regla,
      ...(r.cita !== 'no_establecido' ? { cita: citaDe(doc, r) } : {}),
      caudales_reportados: [15, 100].map((Tr) => ({ Tr, Qp_m3s: q(Tr).Qp_m3s })),
      nota: NOTA_AUTORIDAD,
    };
  });

  bloque.reglas_motor = Object.entries(EVALUACION_MOTOR[proposito]).map(([id, ev]) => {
    const r = reglaDe(doc, proposito, id);
    return { regla: id, campo: r.campo, exigencia: r.exigencia, estado: ev.estado, razon: ev.razon, cita: citaDe(doc, r) };
  });

  // D3 — ARC III como sensibilidad (AR-M3; en ocupación, por la remisión de OC-08).
  if (caudalArcIII) {
    const arM3 = reglaDe(doc, 'acotamiento_ronda_hidrica', 'AR-M3');
    const porTr = trs.map((Tr) => {
      const iii = caudalArcIII(Tr);
      return { Tr, Qp_diseno_arc_ii_m3s: q(Tr).Qp_m3s, Qp_arc_iii_m3s: iii.Qp_m3s, cn_efectivo_arc_iii: iii.cn_efectivo };
    });
    bloque.sensibilidad_arc_iii = {
      regla: 'AR-M3',
      ...(proposito === 'ocupacion_cauce_natural' ? { por_remision: 'OC-08' } : {}),
      regla_texto: arM3.regla,
      cita: citaDe(doc, arM3),
      arc_diseno: 'II', arc_sensibilidad: 'III',
      reemplaza_caudal_de_diseno: false,
      conversion: 'NEH-630 cap. 10, tabla 10-1 (dato gobernado HF_ARC_NEH630_T10_1), la misma de tormenta_diseno.json → arc',
      por_tr: porTr,
      nota: NOTA_ARC_III,
    };
  }
  if (proposito === 'ocupacion_cauce_natural') bloque.autoridad_por_jurisdiccion = construirAutoridad(doc);
  return bloque;
}

/** Autoridad por jurisdicción de ocupacion_cauce_natural: reglas del AMVA con su cita y lo que hace el motor. */
function construirAutoridad(doc) {
  const dato = doc.propositos.find((x) => x.id === 'ocupacion_cauce_natural').autoridad_por_jurisdiccion;
  const urbano = jurisdiccionAmva(doc);
  const fuera = dato.jurisdicciones.find((j) => j.id !== ID_JURISDICCION_AMVA);
  return {
    descripcion: dato.descripcion,
    jurisdicciones: [
      {
        id: urbano.id, autoridad: urbano.autoridad, aplica: urbano.aplica,
        jurisdiccion_cita: citaDe(doc, urbano.reglas.find((r) => r.id === urbano.regla_de_jurisdiccion)),
        reglas: urbano.reglas.map((r) => {
          const ev = EVALUACION_MOTOR_AMVA[r.id];
          const v = r.valores || {};
          return {
            regla: r.id, campo: r.campo, exigencia: r.exigencia, regla_texto: r.regla,
            ...(v.tr_anios_lista ? { tr_anios_lista: v.tr_anios_lista } : {}),
            ...(Number.isFinite(v.tr_anios) ? { tr_anios: v.tr_anios } : {}),
            ...(Number.isFinite(v.tr_minimo_anios) ? { tr_minimo_anios: v.tr_minimo_anios } : {}),
            ...(r.notas ? { notas: r.notas } : {}),
            cita: citaDe(doc, r),
            ...(ev ? { motor: { estado: ev.estado, razon: ev.razon } } : {}),
          };
        }),
      },
      { id: fuera.id, autoridad: fuera.autoridad, razon: fuera.razon, reglas_vigentes: fuera.reglas_vigentes, nota: fuera.nota },
    ],
  };
}

module.exports = {
  MarcoNormativoError, PROPOSITOS, MARCO_SHA256_CONTENIDO, EPM_SHA256_CONTENIDO, TR_INTERPOLADOS,
  cargarMarco, resolverProposito, trsDelMarco, construirMarco, sha256Contenido, jsonCanonico,
  variableGumbel, interpolarGumbel, EVALUACION_MOTOR, EVALUACION_MOTOR_AMVA, CASOS_TR_DISENO,
};
