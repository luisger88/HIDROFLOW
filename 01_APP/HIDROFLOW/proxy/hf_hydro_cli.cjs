/**
 * hf_hydro_cli.cjs — CLI portatil para HF-HYDRO (extendido con hidrogramas)
 * 
 * Uso:
 *   node hf_hydro_cli.cjs --entrada parametros.json --salida ContratoCuenca.json
 *     (--cn 88 --impermeable 15 | --cn-json cn.json [--aceptar-cn-provisional]) [--amc II]
 *     (--estacion "SAN CRISTOBAL" | --pesos-idf pesos_idf.json)
 *     [--duracion-min D] [--dt Δt] [--dt-minimo Δt_min] [--hu neh630|legado] [--hietograma tabla|polinomio]
 *     [--contraste-iguana [--cuenca-sha256 SHA]]
 *     [--proposito ocupacion_cauce_natural|acotamiento_ronda_hidrica|alcantarillado_pluvial_epm]
 *
 * R4-PR-1: --proposito (lista cerrada de HF_MARCO_NORMATIVO_PROPOSITO) agrega a ContratoCuenca el bloque
 * marco_normativo (marco_normativo.cjs): Tr exigidos y permitidos con su cita, sus caudales (Tr 15 con la IDF
 * interpolada en la variable de Gumbel entre 10 y 25), reglas que el motor no cumple, casos sin Tr de diseño
 * en las fuentes y, para ocupación y ronda, sensibilidad ARC III (AR-M3) que no reemplaza el diseño (ARC II).
 * Propósito inválido → código 2. Sin la opción, nada cambia.
 *
 * R4-C3-8 (decisiones 45 y 46): --contraste-iguana escribe contraste_caudales.json (percentil de cada Tr en la
 * nube de HF_CONTRASTE_IGUANA, aviso fuera del rango SCS-comparable, y caudal de diseño normativo = envolvente de
 * los métodos que calcula el motor × factor del §3.6.2 del PIOM con el nivel calculado; la nube no entra en el
 * normativo). Contraste, no validación. Sin la opción, nada cambia.
 * La reproducción de la corrida 3 del PIOM (decisión 47: Chicago, Ia explícita, subcuencas) vive aparte, en
 * src/dominio/reproduccionPiom.js y proxy/reproduccion_piom.cjs: nunca son valores por defecto de esta CLI.
 *
 * R4-C4-3 (decisión 38): hietograma por defecto = tabla 4 de EPM GT-AS-004 con interpolación lineal (dato
 * gobernado HF_DIST_EPM_GT_AS_004_T4, src/dominio/distEpmGtAs004.js); el polinomio EPM_Q1 (Ecuación 2 del
 * mismo documento) solo con --hietograma polinomio.
 *
 * R4-C4-2 (decisiones 36, 39, 40 y 43): HU adimensional de NEH-630 cap. 16 (tabla 16-1, dato
 * gobernado HF_HU_NEH630_T16_1) por defecto; el HU anterior solo con --hu legado. Convergencia de Δt por
 * extrapolación de Richardson (≤ 1 %).
 * D de diseño fuera del rango de la IDF → advertencia fuerte (también en ContratoCuenca).
 *
 * R4-C4-1 (decisiones 33, 34, 35 y 37): sin D ni Δt por defecto ocultos. Por defecto D = Tc y Δt por
 * convergencia (tormenta_c4.cjs); --duracion-min y --dt (minutos) los imponen para reproducir
 * configuraciones anteriores (--duracion, en horas, se conserva por compatibilidad). La traza de D, Δt,
 * convergencia, ARC (fuente de la conversión: NEH-630 cap. 10, tabla 10-1) y sensibilidades
 * 0,5/1/2·Tc y ARC I/II/III va en tormenta_diseno.json; ContratoCuenca.json no cambia de estructura.
 *
 * R4-C3-5: el CN no tiene valor por defecto (cn_origen.cjs). --cn es una imposición del usuario;
 * --cn-json es el CN de C3 (hf_geo.producir_cn), sin mezcla con CN 98 y, si es provisional, solo con
 * --aceptar-cn-provisional. Sin CN → código 2. La trazabilidad del CN va en cn_origen.json.
 */

const fs = require('fs');
const path = require('path');

// ═══════════════════════════════════════════════════════
// IDF — red oficial EPM (HF_IDF_RED_EPM_2024.json) y regla de selección en
// idf_estaciones.cjs (R4-C2b-2): estación impuesta (w = 1) o pesos de Thiessen.
// ═══════════════════════════════════════════════════════
const { resolverEstacion, validarPesos, cargarRed, mensajeEstacionRequerida, EstacionIDFError } = require('./idf_estaciones.cjs');
const { CNError, resolverCN, registroOrigen } = require('./cn_origen.cjs');
const tormenta = require('./tormenta_c4.cjs');
const { verificarTablaARC, ARCGobernadoError } = require('./arc_gobernado.cjs');
const { verificarTablaHU, HUGobernadoError } = require('./hu_gobernado.cjs');
const { verificarTablaDist, DistGobernadoError } = require('./dist_gobernado.cjs');
const { evaluarContraste } = require('./contraste_iguana.cjs');
// R4-PR-1: propósito de la obra y marco normativo gobernado (solo se usa con --proposito).
const marcoNormativo = require('./marco_normativo.cjs');
const { MarcoNormativoError } = marcoNormativo;

// ═══════════════════════════════════════════════════════
// IDF
// ═══════════════════════════════════════════════════════
/**
 * Intensidad de una estación (mm/h). Tr fuera de tabla: interpolación log-log entre Tr vecinos; con
 * interp = 'gumbel' (R4-PR-1, D1: solo para los Tr del marco normativo, p. ej. 15), lineal en la variable
 * reducida de Gumbel y = −ln(−ln(1 − 1/T)) entre los Tr tabulados vecinos (10 y 25 para Tr 15).
 */
function idfI(est, d_min, Tr, interp = 'loglog') {
  const d_h = d_min / 60;
  const keys = Object.keys(est.params).map(Number).sort((a,b) => a - b);
  if (est.params[String(Tr)]) {
    const {k, n, c} = est.params[String(Tr)];
    return k / Math.pow(c + d_h, n);
  }
  const lo = keys.filter(t => t <= Tr).pop() || keys[0];
  const hi = keys.filter(t => t >= Tr)[0] || keys[keys.length - 1];
  if (lo === hi) { const {k, n, c} = est.params[String(lo)]; return k / Math.pow(c + d_h, n); }
  const {k: k1, n: n1, c: c1} = est.params[String(lo)];
  const {k: k2, n: n2, c: c2} = est.params[String(hi)];
  const I1 = k1 / Math.pow(c1 + d_h, n1), I2 = k2 / Math.pow(c2 + d_h, n2);
  if (interp === 'gumbel') return marcoNormativo.interpolarGumbel(Tr, lo, I1, hi, I2);
  const f = (Math.log(Tr) - Math.log(lo)) / (Math.log(hi) - Math.log(lo));
  return I1 * Math.pow(I2 / I1, f);
}

/**
 * C2: i(D,T) = Σ w_k · i_k(D,T). Cada estación se evalúa con su propia curva
 * (y su propia interpolación de Tr); nunca se promedian k-n-c.
 */
function idfPonderada(componentes, d_min, Tr, interp) {
  return componentes.reduce((s, c) => s + c.peso * idfI(c.est, d_min, Tr, interp), 0);
}

// ═══════════════════════════════════════════════════════
// HIETOGRAMA
// ═══════════════════════════════════════════════════════
// R4-C4-3 (decisión 38): la distribución temporal (tabla 4 de EPM GT-AS-004 con interpolación lineal, o la
// Ecuación 2 del mismo documento, el polinomio que antes era distPolyQ1) sale de una sola implementación,
// src/dominio/distEpmGtAs004.js. Antes la tabla estaba copiada aquí como DIST_TEMPORAL_Q1 (sin uso).
// pAcumPct: T (%) → P acumulada (%).
function calcHietograma(componentes, Tr, dur_h, dt_min, distType, pAcumPct, interp) {
  const Ptotal = idfPonderada(componentes, dur_h * 60, Tr, interp) * dur_h;
  const steps = Math.round(dur_h * 60 / dt_min);
  const data = [];
  for (let i = 0; i <= steps; i++) {
    const tPct = (i / steps) * 100;
    const pPct = pAcumPct(tPct);
    data.push({ t: +(i * dt_min).toFixed(1), tPct: +tPct.toFixed(1), pAcum: +(pPct / 100 * Ptotal).toFixed(3) });
  }
  for (let i = 1; i < data.length; i++) {
    data[i].pIncrem = +(data[i].pAcum - data[i - 1].pAcum).toFixed(4);
    data[i].iBloque = +(data[i].pIncrem / (dt_min / 60)).toFixed(3);
  }
  data[0].pIncrem = 0; data[0].iBloque = 0;
  return { data, Ptotal: +Ptotal.toFixed(2), steps, dur_h, dt_min, Tr, distType };
}

// ═══════════════════════════════════════════════════════
// HIDROGRAMA UNITARIO SCS
// ═══════════════════════════════════════════════════════
function normalizarHUaMm(uh, areaKm2, dt_min) {
  const volObj = areaKm2 * 1000;
  const volUH = (uh || []).reduce((s, q) => s + Number(q || 0) * (dt_min * 60), 0);
  if (!Number.isFinite(volObj) || volObj <= 0 || !Number.isFinite(volUH) || volUH <= 0) {
    return { uh, qp: Math.max(...(uh || [0])), factor: 1 };
  }
  const factor = volObj / volUH;
  const uhNorm = uh.map(q => +(Number(q || 0) * factor).toFixed(7));
  return { uh: uhNorm, qp: +Math.max(...uhNorm).toFixed(7), factor };
}

function calcHUSCS(area, tc_h, dt_min) {
  const dh = dt_min / 60, tp = 0.5 * dh + 0.6 * tc_h, qp = 2.08 * area / tp;
  const n = Math.ceil(2.67 * tp / dh) + 12;
  const uh = Array.from({ length: n }, (_, i) => {
    const t = i * dh, tr = t / tp;
    return +(tr <= 1 ? qp * Math.pow(tr, 2.208) : qp * Math.exp(-1.3 * (tr - 1))).toFixed(7);
  });
  const norm = normalizarHUaMm(uh, area, dt_min);
  return { tp, qp: norm.qp, Tc: tc_h * 60, uh: norm.uh, factorNormalizacion: norm.factor, metadata: { nombre: "SCS" } };
}

// ═══════════════════════════════════════════════════════
// CONVOLUCION
// ═══════════════════════════════════════════════════════
function convolucion(uh_ord, pe_list, dt_min) {
  const nOut = pe_list.length + uh_ord.length + 4;
  const Q = new Array(nOut).fill(0);
  pe_list.forEach((pe, j) => uh_ord.forEach((u, k) => {
    if (j + k < nOut) Q[j + k] += pe * u;
  }));
  return Q.map((q, i) => ({ t: +(i * dt_min).toFixed(2), Q: +Math.max(q, 0).toFixed(6) }));
}

// ═══════════════════════════════════════════════════════
// HIDROGRAMA COMPLETO
// ═══════════════════════════════════════════════════════
function calcHidroCompleto(lluvRows, uh_struct, dt_min) {
  const peAll = lluvRows.slice(1).map(r => Math.max(r.PeIncrem || 0, 0));
  const qSeries = convolucion(uh_struct.uh, peAll, dt_min);
  const Qpico = Math.max(...qSeries.map(r => r.Q));
  const tPico = qSeries.find(r => r.Q >= Qpico * 0.9999)?.t || 0;
  const volTotal = qSeries.reduce((s, r) => s + r.Q * (dt_min * 60), 0);
  return { qSeries, Qpico: +Qpico.toFixed(6), tPico: +tPico.toFixed(2), volTotal: +volTotal.toFixed(1), metodo: uh_struct.metadata.nombre };
}

// ═══════════════════════════════════════════════════════
// SELECCIÓN IDF (R4-C2b-2)
// ═══════════════════════════════════════════════════════
/**
 * --estacion X      → solo admisibles, w = 1, criterio "usuario".
 * --pesos-idf F     → pesos_idf.json de hf_geo/thiessen_idf.py, criterio "thiessen".
 * Ninguno, o ambos  → error (EstacionIDFError).
 */
function advertirRangoIdf(red, durH, advertencias) {
  const [dMin, dMax] = red.rango_duraciones_h;
  if (Number.isFinite(dMin) && (durH < dMin || durH > dMax)) {
    advertencias.push(`Duración ${durH} h fuera del rango publicado de la curva IDF (${dMin}-${dMax} h): extrapolación.`);
  }
}

// ═══════════════════════════════════════════════════════
// UN Tr: hietograma → lluvia efectiva → HU → hidrograma
// ═══════════════════════════════════════════════════════
// ═══════════════════════════════════════════════════════
// MÉTODOS DE HU E HIETOGRAMA (R4-C4-2, decisiones 36 y 38): explícitos, sin defaults ocultos
// ═══════════════════════════════════════════════════════
const METODOS_HU = {
  neh630: { metodo_hu: 'SCS_NEH630_T16_1', descripcion: 'HU adimensional curvilíneo de NEH-630 cap. 16, tabla 16-1 (decisión 36)' },
  legado: { metodo_hu: 'SCS', descripcion: 'HU anterior a R4-C4-2: forma analítica (t/tp)^2,208 · exp(−1,3·(t/tp − 1)), ceil(2,67·tp/Δt) + 12 ordenadas, normalizado a 1 mm' },
};
// Decisión 38 (R4-C4-3): tabla 4 de GT-AS-004 con interpolación lineal por defecto; el polinomio
// (Ecuación 2 del mismo documento) solo explícito. distType 'EPM_Q1' se conserva para el polinomio
// (ContratoCuenca.hidrogramas.distribucion_temporal y huella de control).
const METODOS_HIETOGRAMA = {
  tabla: { distType: 'EPM_GT_AS_004_T4', funcion: 'porcentajeAcumuladoTabla',
    descripcion: 'EPM GT-AS-004, tabla 4 (primer cuartil), interpolación lineal en T (dato gobernado HF_DIST_EPM_GT_AS_004_T4; P(100) = 100 %)' },
  polinomio: { distType: 'EPM_Q1', funcion: 'porcentajeAcumuladoPolinomio',
    descripcion: 'EPM GT-AS-004, Ecuación 2: polinomio de 5.º grado ajustado a la tabla 4 (antes distPolyQ1; suma 99,51 % en T = 100 %)' },
};
const DOCUMENTO_GT_AS_004 = 'EPM GT-AS-004 "Guía de Diseño de Sistemas de Almacenamiento y Regulación de Aguas Lluvias", '
  + 'Versión 1, Revisión 0 (SHA-256 2da7006c…27b66eb1), tabla 4';

function resolverMetodo(valor, opciones, nombre, porDefecto, origenDefecto) {
  if (valor == null) return { id: porDefecto, origen: origenDefecto };
  const v = String(valor).trim().toLowerCase();
  if (!Object.prototype.hasOwnProperty.call(opciones, v)) {
    throw new tormenta.TormentaError(`${nombre} inválido: "${valor}" (permitido: ${Object.keys(opciones).join(' | ')})`);
  }
  return { id: v, origen: 'usuario' };
}

function calcularTr(engine, componentes, area, tcH, Tr, durH, dtMin, cnEfectivo, metodos, interpIdf) {
  const mh = METODOS_HIETOGRAMA[metodos.hietograma];
  const hiet = calcHietograma(componentes, Tr, durH, dtMin, mh.distType, metodos.modDist[mh.funcion], interpIdf);
  const lluvEfect = engine.calcLluviaEfectiva(hiet, cnEfectivo);
  const hu = metodos.hu === 'legado' ? calcHUSCS(area, tcH, dtMin) : metodos.modHu.construirHUNeh630(area, tcH, dtMin);
  const hidro = calcHidroCompleto(lluvEfect, hu, dtMin);
  return { hiet, lluvEfect, hu, hidro };
}

function resolverIdf(entradaEstacion, rutaPesos, durH) {
  const { red } = cargarRed();
  const hayEstacion = entradaEstacion != null && String(entradaEstacion).trim() !== '';
  if (hayEstacion && rutaPesos) {
    throw new EstacionIDFError('PESOS_INVALIDOS', 'Use --estacion o --pesos-idf, no ambos.');
  }
  let componentes, criterioEstacion, estacionNombre, fraccionFuera = null;
  const advertencias = [];
  if (hayEstacion) {
    const e = resolverEstacion(entradaEstacion);
    componentes = [{ est: e.est, peso: 1, area_km2: null, entrada: e.entrada }];
    criterioEstacion = 'usuario';
    estacionNombre = e.nombre;
  } else if (rutaPesos) {
    let pesos;
    try {
      pesos = JSON.parse(fs.readFileSync(rutaPesos, 'utf-8'));
    } catch (e) {
      throw new EstacionIDFError('PESOS_INVALIDOS', `No se pudo leer ${rutaPesos}: ${e.message}`);
    }
    const v = validarPesos(pesos);
    componentes = v.componentes;
    criterioEstacion = 'thiessen';
    estacionNombre = 'THIESSEN';
    fraccionFuera = pesos.fraccion_fuera_dominio;
    advertencias.push(...(pesos.advertencias || []));
  } else {
    throw new EstacionIDFError('ESTACION_REQUERIDA', mensajeEstacionRequerida());
  }
  // R4-C4-1: la D de diseño se conoce después de Tc; sin durH la advertencia de rango la añade
  // advertirRangoIdf() con el mismo texto.
  if (durH != null) advertirRangoIdf(red, durH, advertencias);
  return {
    rangoDuracionesH: red.rango_duraciones_h,
    componentes, criterioEstacion, estacionNombre, advertencias, fraccionFuera,
    red: { nombre: red.nombre, archivo: red.archivo, sha256: red.sha256 },
    estacionesRegistro: componentes.map(c => ({
      nombre: c.est.nombre, codigo: c.est.codigo, peso: c.peso,
      ...(c.area_km2 != null ? { area_km2: c.area_km2 } : {}),
      ...(c.entrada != null ? { entrada: c.entrada } : {}),
    })),
  };
}

// ═══════════════════════════════════════════════════════
// MAIN
// ═══════════════════════════════════════════════════════
async function main() {
  const args = process.argv.slice(2);
  const getArg = (name, def) => { const idx = args.indexOf('--' + name); return idx >= 0 ? args[idx + 1] : def; };

  const entradaPath = getArg('entrada', 'parametros.json');
  const salidaPath = getArg('salida', 'ContratoCuenca.json');
  // ── CN (R4-C3-5): origen explícito, sin valores por defecto; se resuelve antes que todo ──
  const cnSel = resolverCN({
    cn: getArg('cn', null),
    cnJson: getArg('cn-json', null),
    aceptarProvisional: args.includes('--aceptar-cn-provisional'),
    impermeable: getArg('impermeable', null),
    amc: getArg('amc', null),
  });
  const esC3 = cnSel.origen === 'c3';
  const cnBaseInput = cnSel.cnBase;
  const amcInput = cnSel.amc;
  // Fracción impermeable de la mezcla: la del usuario con --cn; 0 con el CN de C3 (§6).
  const pctImpInput = esC3 ? 0 : cnSel.pctImpMezcla;
  // ── D y Δt (R4-C4-1): sin valores por defecto ocultos (antes 3 h y 5 min con parseInt) ──
  // Por defecto D = Tc y Δt por convergencia (se resuelven después de Tc). Explícitos en minutos:
  // --duracion-min y --dt; --duracion (horas) se conserva por compatibilidad (no con --duracion-min).
  const argDurMin = getArg('duracion-min', null);
  const argDurH = getArg('duracion', null);
  if (argDurMin != null && argDurH != null) {
    throw new tormenta.TormentaError('Use --duracion-min (min) o --duracion (h), no ambos.');
  }
  let duracionUsrMin = argDurMin;
  if (argDurH != null) {
    const h = Number(argDurH);
    if (String(argDurH).trim() === '' || !Number.isFinite(h) || h <= 0) {
      throw new tormenta.TormentaError(`--duracion debe ser un número positivo (h); se recibió "${argDurH}"`);
    }
    duracionUsrMin = h * 60;
  }
  const dtUsr = getArg('dt', null);
  const argDtMinimo = getArg('dt-minimo', null);
  const dtMinimo = argDtMinimo == null ? undefined : Number(argDtMinimo);
  if (dtMinimo !== undefined && !(Number.isFinite(dtMinimo) && dtMinimo > 0)) {
    throw new tormenta.TormentaError(`--dt-minimo debe ser un número positivo (min); se recibió "${argDtMinimo}"`);
  }
  // ── HU e hietograma (R4-C4-2/3): HU de NEH-630 cap. 16 por defecto (decisión 36); el anterior solo con
  // --hu legado. Hietograma: tabla 4 de GT-AS-004 por defecto (decisión 38); el polinomio solo con
  // --hietograma polinomio.
  const selHu = resolverMetodo(getArg('hu', null), METODOS_HU, '--hu', 'neh630', 'por_defecto_decision_36');
  const selHiet = resolverMetodo(getArg('hietograma', null), METODOS_HIETOGRAMA, '--hietograma', 'tabla',
    'por_defecto_decision_38');
  // ── Propósito de la obra (R4-PR-1): lista cerrada de HF_MARCO_NORMATIVO_PROPOSITO; sin --proposito no se
  // carga el marco y la salida no cambia. Inválido → código 2; dato gobernado alterado → código 1.
  const hayProposito = args.includes('--proposito');
  const proposito = hayProposito ? marcoNormativo.resolverProposito(getArg('proposito', null)) : null;
  const marcoCargado = hayProposito ? marcoNormativo.cargarMarco() : null;

  // ── IDF (R4-C2b-2): estación impuesta (w = 1) o pesos de Thiessen ──
  // Se resuelve antes de cualquier cálculo para fallar pronto.
  const idf = resolverIdf(getArg('estacion', null), getArg('pesos-idf', null), null);
  const { componentes, criterioEstacion, estacionNombre } = idf;

  // ── Cargar parametros HF-GEO ──
  const geoRaw = JSON.parse(fs.readFileSync(entradaPath, 'utf-8'));
  const cu = geoRaw.cuenca || {};
  const cp = geoRaw.cauce_principal || {};
  const rl = geoRaw.relieve || {};

  // ── Cargar hidroEngine ──
  const enginePath = path.resolve(__dirname, '..', 'src', 'services', 'hidroEngine.js');
  const engine = await import('file://' + enginePath);
  // R4-C4-1 (decisión 33): la conversión ARC del motor es la del dato gobernado (tabla 10-1 de NEH-630
  // cap. 10). Se verifica antes de calcular; si no coincide, error.
  const modArc = await import('file://' + path.resolve(__dirname, '..', 'src', 'dominio', 'arcNeh630.js'));
  const arcGobernado = verificarTablaARC(modArc);
  // R4-C4-2 (decisión 36): HU de NEH-630 cap. 16 verificado contra su dato gobernado antes de calcular.
  const modHu = await import('file://' + path.resolve(__dirname, '..', 'src', 'dominio', 'huNeh630.js'));
  const huGobernado = selHu.id === 'neh630' ? verificarTablaHU(modHu) : null;
  // R4-C4-3 (decisión 38): distribución temporal de GT-AS-004 verificada contra su dato gobernado (tabla y
  // coeficientes de la Ecuación 2) antes de calcular, con cualquiera de los dos métodos.
  const modDist = await import('file://' + path.resolve(__dirname, '..', 'src', 'dominio', 'distEpmGtAs004.js'));
  const distGobernado = verificarTablaDist(modDist);
  const metodos = { hu: selHu.id, hietograma: selHiet.id, modHu, modDist };

  // ── Parametros ──
  const area = cu.area_km2 || 50.67;
  const lcp = cp.lcp_km || 15.67;
  const hmax = rl.hmax_msnm || 3142;
  const hmin = rl.hmin_msnm || 1479;
  const cotaMayor = cp.cota_max_cauce_msnm || 3135;
  const cotaMenor = cp.cota_min_cauce_msnm || 1479;

  let pendCuencaPct = 34;
  try {
    const issPath = path.join(path.dirname(entradaPath), 'iss_susceptibilidad_sedimentaria.json');
    if (fs.existsSync(issPath)) {
      const iss = JSON.parse(fs.readFileSync(issPath, 'utf-8'));
      const pendMM = iss.variables?.pendiente_cuenca?.valor;
      if (pendMM) pendCuencaPct = +(pendMM * 100).toFixed(1);
    }
  } catch (e) {}

  // D2: Lcp_div (HF_LCP_DIV_DEFINITION_001) es obligatorio para calcTc (CATALOGO_TC_OFICIAL_001).
  const lcpDivPath = path.join(path.dirname(entradaPath), 'lcp_div.json');
  if (!fs.existsSync(lcpDivPath)) {
    throw new Error(`Falta ${lcpDivPath}: Lcp_div es obligatorio para calcTc (HF_LCP_DIV_DEFINITION_001)`);
  }
  const lcpDiv = JSON.parse(fs.readFileSync(lcpDivPath, 'utf-8')).valor_km;

  const params = {
    longitud_cauce: lcp, area: area, pendiente_cuenca: pendCuencaPct,
    cota_max: hmax, cota_min: hmin,
    cota_mayor_cauce: cotaMayor, cota_menor_cauce: cotaMenor, CN: cnBaseInput,
    longitud_cauce_hasta_divisoria: lcpDiv,
  };

  // ── CN ──
  const cnEfectivo = esC3
    ? engine.calcCNdinamico({ amcActual: amcInput, cnBase: cnBaseInput, origenCN: engine.ORIGEN_CN_C3 })
    : engine.calcCNdinamico({ amcActual: amcInput, porcentajeImpermeable: pctImpInput, cnBase: cnBaseInput });
  const retencion = engine.calcRetencionSCS(cnEfectivo);

  // ── Tc ──
  const tcList = engine.calcTc(params);
  const tcSummary = engine.resumirTc(tcList);
  const metodosTc = {};
  for (const r of tcList) if (r.min != null) metodosTc[r.m] = +r.min.toFixed(3);
  const tcH = tcSummary.promedio_h;
  const tcMin = tcSummary.promedio_min;

  // ── Tormenta de diseño (R4-C4-1, decisiones 34 y 35) ──
  const Trs = [2.33, 5, 10, 25, 50, 100];
  const qpCon = (Tr, dMin, dt, cn) => calcularTr(engine, componentes, area, tcH, Tr, dMin / 60, dt, cn, metodos).hidro.Qpico;
  const torm = tormenta.resolverTormenta({
    tcMin, duracionMin: duracionUsrMin, dtMin: dtUsr, dtMinimo,
    qp100: (dMin, dt) => qpCon(tormenta.TR_CONVERGENCIA, dMin, dt, cnEfectivo),
  });
  const dtMin = torm.dt_min;
  const durH = torm.duracion_min / 60;
  // Decisión 39: D de diseño fuera del rango de la IDF → advertencia fuerte (aquí, en advertencias_idf
  // y en hidrogramas.advertencia_fuerte_d_fuera_rango_idf de ContratoCuenca). Dentro del rango no cambia nada.
  const rangoIdfMin = (idf.rangoDuracionesH || []).map(h => h * 60);
  const advFuerteD = tormenta.advertenciaDisenoFueraRango(torm.duracion_min, rangoIdfMin, torm.duracion_origen);
  if (advFuerteD) idf.advertencias.push(advFuerteD.mensaje);
  for (const a of idf.advertencias) console.log(`  ADVERTENCIA IDF: ${a}`);
  const metodoHu = METODOS_HU[selHu.id].metodo_hu;

  // ── Calcular hidrogramas por Tr ──
  const resumenHidrogramas = [];
  let hidrogramaPrincipal = null;
  let huDiseno = null;

  for (const Tr of Trs) {
    const { hiet, lluvEfect, hu, hidro } = calcularTr(engine, componentes, area, tcH, Tr, durH, dtMin, cnEfectivo, metodos);
    huDiseno = hu;

    resumenHidrogramas.push({
      Tr: Tr,
      metodo_hu: metodoHu,
      Ptotal_mm: hiet.Ptotal,
      Pe_total_mm: +(lluvEfect.reduce((s, r) => s + (r.PeIncrem || 0), 0)).toFixed(2),
      Qp_m3s: hidro.Qpico,
      Tp_min: hidro.tPico,
      Vol_m3: hidro.volTotal,
    });

    if (Tr === 100) {
      hidrogramaPrincipal = {
        Tr: 100,
        metodo_hu: metodoHu,
        Qp_m3s: hidro.Qpico,
        Tp_min: hidro.tPico,
        Vol_m3: hidro.volTotal,
        serie: hidro.qSeries.map(r => ({ t_min: r.t, Q_m3s: r.Q })),
      };
    }
  }

  // ── R4-PR-1: marco normativo según el propósito (solo con --proposito) ──
  // D1: Tr del marco que no están en la tabla (15) con la IDF interpolada en la variable de Gumbel.
  // D3: ARC III como sensibilidad (AR-M3) para ocupación y ronda; el caudal de diseño sigue con ARC II.
  let bloqueMarco = null;
  if (proposito) {
    const peTotal = (lluv) => +(lluv.reduce((s, r) => s + (r.PeIncrem || 0), 0)).toFixed(2);
    const caudalDiseno = (Tr) => {
      const r = resumenHidrogramas.find(x => x.Tr === Tr);
      if (r) return { Qp_m3s: r.Qp_m3s, Ptotal_mm: r.Ptotal_mm, Pe_total_mm: r.Pe_total_mm, idf: 'tabulado', fuente: 'hidrogramas.resumen' };
      const par = marcoNormativo.TR_INTERPOLADOS[Tr];
      if (!par) throw new MarcoNormativoError('DATO_INVALIDO', `Tr ${Tr} del marco sin regla de interpolación de la IDF`);
      const { hiet, lluvEfect, hidro } = calcularTr(engine, componentes, area, tcH, Tr, durH, dtMin, cnEfectivo, metodos, 'gumbel');
      const dMin = durH * 60;
      return {
        Qp_m3s: hidro.Qpico, Tp_min: hidro.tPico, Vol_m3: hidro.volTotal,
        Ptotal_mm: hiet.Ptotal, Pe_total_mm: peTotal(lluvEfect),
        idf: 'interpolado_idf',
        interpolacion_idf: {
          metodo: 'lineal en la variable reducida de Gumbel, y = −ln(−ln(1 − 1/T)), sobre la intensidad de cada estación (R4-PR-1, D1)',
          caso_idf: 'tabulada_por_tr (HF_IDF_RED_EPM_2024: k-n-c por Tr; la ecuación no incluye T)',
          tr_inferior: par[0], tr_superior: par[1],
          y_tr: +marcoNormativo.variableGumbel(Tr).toFixed(6),
          y_inferior: +marcoNormativo.variableGumbel(par[0]).toFixed(6),
          y_superior: +marcoNormativo.variableGumbel(par[1]).toFixed(6),
          duracion_min: dMin,
          intensidad_mm_h: +idfPonderada(componentes, dMin, Tr, 'gumbel').toFixed(6),
          intensidad_inferior_mm_h: +idfPonderada(componentes, dMin, par[0]).toFixed(6),
          intensidad_superior_mm_h: +idfPonderada(componentes, dMin, par[1]).toFixed(6),
        },
      };
    };
    const conArcIII = proposito === 'ocupacion_cauce_natural' || proposito === 'acotamiento_ronda_hidrica';
    const cnArcIII = esC3
      ? engine.calcCNdinamico({ amcActual: 'III', cnBase: cnBaseInput, origenCN: engine.ORIGEN_CN_C3 })
      : engine.calcCNdinamico({ amcActual: 'III', porcentajeImpermeable: pctImpInput, cnBase: cnBaseInput });
    const caudalArcIII = (Tr) => {
      const { hidro } = calcularTr(engine, componentes, area, tcH, Tr, durH, dtMin, cnArcIII, metodos, 'gumbel');
      return { Qp_m3s: hidro.Qpico, cn_efectivo: cnArcIII };
    };
    bloqueMarco = marcoNormativo.construirMarco({
      proposito, cargado: marcoCargado, areaKm2: area, caudalDiseno, caudalArcIII: conArcIII ? caudalArcIII : null,
    });
  }

  // ── Construir ContratoCuenca ──
  const contrato = {
    version: '1.1.0',
    fuente: 'HF-HYDRO portable CLI (extendido)',
    fecha: new Date().toISOString(),
    entrada_hf_geo: entradaPath,

    cuenca: {
      nombre: 'La_Iguana_PC80', id: 'iguana_pc80',
      area_km2: area, longitud_cauce_km: lcp,
      desnivel_m: +(hmax - hmin).toFixed(1),
      cota_mayor_cauce_msnm: cotaMayor, cota_menor_cauce_msnm: cotaMenor,
      pendiente_cauce_pct: +((cp.pendiente_cauce_m_m || 0.106) * 100).toFixed(2),
      perimetro_km: cu.perimetro_km || null,
    },

    // R4-C3-5: con --cn el bloque conserva sus campos (huellas de §5); el origen, estado y SHA-256
    // del CN van en cn_origen.json. Con el CN de C3 el bloque los declara además aquí.
    cn: esC3 ? {
      cnBase: cnBaseInput, cnAjustado: cnBaseInput, cnEfectivo: cnEfectivo,
      amc: amcInput, porcentajeImpermeable: 0,
      S_mm: +retencion.S.toFixed(2), Ia_mm: +retencion.Ia.toFixed(2),
      trazabilidad: `CN de C3 (coberturas × HSG, cn.json): ${cnSel.estado}`
        + `${cnSel.aceptado ? ' (aceptado con --aceptar-cn-provisional)' : ''}. `
        + `Decision 31: ${cnSel.c3.d31.faltantes.length ? 'faltan ' + cnSel.c3.d31.faltantes.map(f => f.id).join(', ') : 'cuatro condiciones cumplidas'}. `
        + `Suelo: ${cnSel.c3.doc.suelo?.fuente ?? '?'}. AMC=${amcInput} (${cnSel.amcOrigen}). `
        + `Sin mezcla con CN 98 (%imp de la mezcla = 0; el derivado ${cnSel.c3.doc.pct_impermeable_derivado?.valor}% `
        + `solo se informa). Estacion IDF: ${estacionNombre}`,
      origen: 'c3', estado: cnSel.estado, aceptacion_cn_provisional: cnSel.aceptado,
      cn_json_sha256: cnSel.c3.sha256, registro: 'cn_origen.json',
      condiciones_d31_faltantes: cnSel.c3.d31.faltantes.map(f => f.id),
    } : {
      cnBase: cnBaseInput, cnAjustado: cnBaseInput, cnEfectivo: cnEfectivo,
      amc: amcInput, porcentajeImpermeable: pctImpInput,
      S_mm: +retencion.S.toFixed(2), Ia_mm: +retencion.Ia.toFixed(2),
      // R4-C3-6: el texto declara el origen real (CN manual por --cn). Cambio de huella por diseño
      // (VARIABLES_ENTORNO_HIDROFLOW.md §5); antes decía "CN base del catalogo HidroFlow", que era falso.
      trazabilidad: `CN manual por --cn (impuesto por el usuario; no proviene de coberturas x HSG de C3). `
        + `AMC=${amcInput} (${cnSel.amcOrigen}). %imp=${pctImpInput}% (--impermeable, mezcla con CN 98). `
        + `Estacion IDF: ${estacionNombre}`,
    },

    tc: {
      Tc_final_min: +tcSummary.promedio_min.toFixed(1),
      tc_h: +tcSummary.promedio_h.toFixed(3),
      metodosTc: metodosTc,
      metodosCompetentes: ['Temez', 'Kirpich', 'California', 'Giandotti', 'SCS-Ranser', 'Perez-Montg'],
      metodoPonderacion: 'Promedio aritmetico',
      metodosValidos: Object.keys(metodosTc), metodosExcluidos: [],
      rango_min: tcSummary.min_min, rango_max: tcSummary.max_min,
      mediana_min: tcSummary.mediana_min,
    },

    hidrogramas: {
      distribucion_temporal: METODOS_HIETOGRAMA[selHiet.id].distType,
      duracion_h: durH, dt_min: dtMin, estacion_idf: estacionNombre,
      // R4-C2b-2: trazabilidad IDF (red oficial, criterio y pesos).
      criterio_estacion: criterioEstacion,
      red_idf: idf.red,
      estaciones_idf: idf.estacionesRegistro,
      fraccion_fuera_dominio: idf.fraccionFuera,
      advertencias_idf: idf.advertencias,
      principal: hidrogramaPrincipal,
      resumen: resumenHidrogramas,
      // R4-C4-2: solo cuando aplican (sin ellos el contrato conserva su estructura y su huella).
      // Decisión 39: D de diseño fuera del rango de la IDF.
      ...(advFuerteD ? { advertencia_fuerte_d_fuera_rango_idf: advFuerteD } : {}),
      // Decisión 43: estado de la convergencia de Δt (solo si Δt se fijó por convergencia).
      ...(torm.convergencia ? {
        convergencia_dt: {
          estado: torm.convergencia.estado, criterio: 'richardson', umbral: torm.convergencia.umbral_convergencia,
          error_estimado_rel: torm.convergencia.error_estimado_rel, dt_min: torm.dt_min,
          dt_minimo_min: torm.convergencia.dt_minimo_min, registro: 'tormenta_diseno.json',
        },
      } : {}),
    },
    // R4-PR-1: solo con --proposito (sin él, el contrato conserva su estructura y su huella).
    ...(bloqueMarco ? { marco_normativo: bloqueMarco } : {}),
  };

  // ── Escribir ──
  fs.writeFileSync(salidaPath, JSON.stringify(contrato, null, 2), 'utf-8');
  const origenPath = path.join(path.dirname(salidaPath), 'cn_origen.json');
  fs.writeFileSync(origenPath, JSON.stringify(registroOrigen(cnSel, { cnEfectivo, retencion }), null, 2), 'utf-8');

  // ── R4-C4-1: traza de la tormenta de diseño y sensibilidades (tormenta_diseno.json) ──
  // Fuera de ContratoCuenca.json para no cambiar su huella; el diseño (Qp de resumen) no cambia.
  const sensD = tormenta.sensibilidadDuracion({
    tcMin, dtMin, trs: Trs,
    rangoIdfMin,
    qp: (dMin, Tr) => (Math.abs(dMin - torm.duracion_min) <= 1e-9 * dMin
      ? resumenHidrogramas.find(r => r.Tr === Tr).Qp_m3s
      : qpCon(Tr, dMin, dtMin, cnEfectivo)),
  });
  const sensArc = ['I', 'II', 'III'].map(arc => {
    const cnPerm = engine.limitarNumero(cnBaseInput, engine.CN_MIN, engine.CN_MAX);
    const cnConv = engine.convertirCNPorARC(cnPerm, arc);
    const cnSinLimite = esC3 ? cnConv : engine.mezclaImpermeable(cnConv, pctImpInput, 98);
    const cnEf = esC3
      ? engine.calcCNdinamico({ amcActual: arc, cnBase: cnBaseInput, origenCN: engine.ORIGEN_CN_C3 })
      : engine.calcCNdinamico({ amcActual: arc, porcentajeImpermeable: pctImpInput, cnBase: cnBaseInput });
    const porTr = Trs.map(Tr => {
      if (cnEf === cnEfectivo) {
        const r = resumenHidrogramas.find(x => x.Tr === Tr);
        return { Tr, Ptotal_mm: r.Ptotal_mm, Pe_total_mm: r.Pe_total_mm, Qp_m3s: r.Qp_m3s };
      }
      const { hiet, lluvEfect, hidro } = calcularTr(engine, componentes, area, tcH, Tr, durH, dtMin, cnEf, metodos);
      return {
        Tr, Ptotal_mm: hiet.Ptotal,
        Pe_total_mm: +(lluvEfect.reduce((s, r) => s + (r.PeIncrem || 0), 0)).toFixed(2),
        Qp_m3s: hidro.Qpico,
      };
    });
    return {
      arc, es_diseno: arc === 'II',
      cn_permeable_convertido: +cnConv.toFixed(4),
      cn_efectivo: cnEf,
      cn_efectivo_sin_limite: +cnSinLimite.toFixed(4),
      recortado_a_30_98: cnSinLimite < engine.CN_MIN || cnSinLimite > engine.CN_MAX,
      por_tr: porTr,
    };
  });
  const advertenciasTormenta = [...(advFuerteD ? [advFuerteD.mensaje] : []), ...torm.advertencias, ...sensD.advertencias];
  // NEH-630 cap. 16, p. 16A-3: ΔD no mayor que 0,25·Tp; si no, la forma del HU no se representa bien.
  if (selHu.id === 'neh630' && huDiseno.dtSobreTp > modHu.DD_MAX_SOBRE_TP + 1e-12) {
    advertenciasTormenta.push(`Δt = ${dtMin} min es ${+huDiseno.dtSobreTp.toFixed(4)}·Tp > 0,25·Tp (NEH-630 cap. 16, `
      + 'p. 16A-3): la forma del HU adimensional no se representa con precisión.');
  }
  if (selHu.id === 'legado') {
    advertenciasTormenta.push('HU legado impuesto (--hu legado): no es el HU de diseño (decisión 36, NEH-630 cap. 16).');
  }
  const compDist = modDist.compararPolinomioTabla(0.01);
  if (selHiet.id === 'polinomio') {
    advertenciasTormenta.push('Hietograma por polinomio impuesto (--hietograma polinomio): no es el de diseño (decisión 38, '
      + `tabla 4 de GT-AS-004); acumula ${+compDist.p_polinomio_en_100.toFixed(2)} % de P en T = D.`);
  }
  for (const s of sensArc) {
    if (s.recortado_a_30_98) {
      advertenciasTormenta.push(`ARC ${s.arc}: CN efectivo ${s.cn_efectivo_sin_limite} fuera de 30-98, `
        + `recortado a ${s.cn_efectivo} (límites del motor).`);
    }
  }
  if (amcInput !== 'II') {
    advertenciasTormenta.push(`La corrida usa ARC ${amcInput}; el valor de diseño es ARC II (decisión 37).`);
  }
  const trazaTormenta = {
    version: 'R4-C4-3',
    descripcion: 'Tormenta de diseño (C4): D, Δt, convergencia, HU, hietograma, ARC y sensibilidades. Complementa ContratoCuenca.json (hidrogramas.duracion_h, dt_min, resumen).',
    decisiones: {
      33: 'Conversión ARC: NEH-630 cap. 10, tabla 10-1, interpolación lineal (dato gobernado HF_ARC_NEH630_T10_1). ARC II no se convierte.',
      34: 'D = Tc; sensibilidad a 0,5/1/2·Tc con advertencia si el Qp máximo supera en más de 5 % al de D = Tc.',
      35: 'Δt por convergencia: Δt0 = 0,133·Tc ajustado a D múltiplo de Δt; mitades hasta converger (criterio de la decisión 43).',
      36: 'HU adimensional curvilíneo de NEH-630 cap. 16, tabla 16-1 (dato gobernado HF_HU_NEH630_T16_1); el anterior solo con --hu legado.',
      37: 'ARC II es el valor de diseño; ARC I y III son sensibilidad.',
      38: 'Distribución temporal EPM: tabla 4 de GT-AS-004 (Versión 1, Revisión 0; SHA-256 2da7006c…27b66eb1) con interpolación lineal (dato gobernado HF_DIST_EPM_GT_AS_004_T4); el polinomio (Ecuación 2) solo con --hietograma polinomio.',
      39: 'D fuera del rango de la IDF: en la sensibilidad se extrapola y se marca; en el diseño, advertencia fuerte en las salidas y en ContratoCuenca.',
      40: 'Δt > 0,133·Tc impuesto por el usuario: advertencia, no error.',
      41: 'Sensibilidad ARC I/II/III en cada corrida, con la D y el Δt de diseño, para los 6 Tr.',
      42: 'Tc que define D: promedio de los 7 métodos, PROVISIONAL hasta una unidad de Tc.',
      43: 'Convergencia de Δt: error estimado por extrapolación de Richardson ≤ 1 % de Qp100; Δt mínimo 0,1 min; sin converger → "no_convergido" con el error estimado.',
      ratificada_impermeable: 'Con --cn y --impermeable se convierte por ARC solo la parte permeable (lo impermeable es CN 98 en cualquier ARC).',
    },
    tc_min_usado: torm.tc_min_usado,
    tc_fuente: `promedio de ${tcSummary.n} métodos (ContratoCuenca.tc)`,
    tc_estado: 'provisional',
    tc_nota: 'Decisión 42: el promedio de métodos con dominios distintos no está justificado; queda PROVISIONAL hasta una unidad de Tc.',
    duracion_min: torm.duracion_min,
    duracion_h: durH,
    duracion_origen: torm.duracion_origen,
    dt_min: torm.dt_min,
    dt_origen: torm.dt_origen,
    n_bloques: torm.n_bloques,
    d_multiplo_de_dt: torm.d_multiplo_de_dt,
    cota_0133_tc_min: torm.cota_0133_tc_min,
    dt_le_0133tc: torm.dt_le_0133tc,
    convergencia: torm.convergencia,
    constantes: {
      factor_dt_tc: tormenta.FACTOR_DT_TC, umbral_convergencia: tormenta.UMBRAL_CONVERGENCIA,
      dt_minimo_min: dtMinimo ?? tormenta.DT_MINIMO_MIN, dt_minimo_origen: dtMinimo != null ? 'usuario' : 'constante_declarada',
      tr_convergencia: tormenta.TR_CONVERGENCIA, criterio_convergencia: 'richardson',
      p_max_richardson: tormenta.P_MAX_RICHARDSON,
      factores_sensibilidad_d: tormenta.FACTORES_SENS_D, umbral_sensibilidad_d: tormenta.UMBRAL_SENS_D,
    },
    advertencia_fuerte_d_fuera_rango_idf: advFuerteD,
    hidrograma_unitario: {
      metodo: selHu.id, metodo_hu: metodoHu, origen: selHu.origen,
      descripcion: METODOS_HU[selHu.id].descripcion,
      ...(selHu.id === 'neh630' ? {
        fuente: { implementacion: 'src/dominio/huNeh630.js', ...modHu.fuenteHU(), verificacion_dato_gobernado: huGobernado },
        tp_min: +(huDiseno.tp * 60).toFixed(6),
        tp_formula: 'Tp = Δt/2 + 0,6·Tc (ec. 16A-7 y 16A-9)',
        qp_teorico_m3s_mm: +huDiseno.qpTeorico.toFixed(6),
        qp_normalizado_m3s_mm: +huDiseno.qp.toFixed(6),
        factor_normalizacion: +huDiseno.factorNormalizacion.toFixed(9),
        dt_sobre_tp: +huDiseno.dtSobreTp.toFixed(6),
        n_ordenadas: huDiseno.uh.length,
      } : {
        tp_min: +(huDiseno.tp * 60).toFixed(6),
        qp_normalizado_m3s_mm: huDiseno.qp,
        factor_normalizacion: huDiseno.factorNormalizacion,
        n_ordenadas: huDiseno.uh.length,
      }),
    },
    hietograma: {
      metodo: selHiet.id, origen: selHiet.origen, distribucion_temporal: METODOS_HIETOGRAMA[selHiet.id].distType,
      descripcion: METODOS_HIETOGRAMA[selHiet.id].descripcion,
      fuente: { implementacion: 'src/dominio/distEpmGtAs004.js (motor y app)', ...modDist.fuenteDistribucion(),
        verificacion_dato_gobernado: distGobernado },
      decision_38: {
        estado: 'implementada',
        regla: 'Tabla 4 de GT-AS-004 con interpolación lineal por defecto; el polinomio (Ecuación 2) solo con --hietograma polinomio.',
        polinomio_frente_a_tabla: {
          error_max_pp: +compDist.malla.max_abs_pp.toFixed(4),
          en_fraccion_d: +compDist.malla.fraccion_d.toFixed(4),
          tabla_pct: +compDist.malla.tabla_pct.toFixed(4), polinomio_pct: +compDist.malla.polinomio_pct.toFixed(4),
          malla_paso_fraccion_d: compDist.paso_malla_pct / 100,
          p_polinomio_en_d_pct: +compDist.p_polinomio_en_100.toFixed(4),
        },
        ...(selHiet.id === 'polinomio' ? {
          defecto_del_polinomio: `El polinomio acumula ${+compDist.p_polinomio_en_100.toFixed(2)} % de P en T = D (pierde `
            + `el ${+(100 - compDist.p_polinomio_en_100).toFixed(2)} %) y se aparta hasta ${+compDist.malla.max_abs_pp.toFixed(2)} puntos `
            + `de la tabla 4 (en ${+compDist.malla.fraccion_d.toFixed(4)}·D).`,
        } : {}),
      },
    },
    distribucion_temporal: METODOS_HIETOGRAMA[selHiet.id].distType,
    qp_diseno: resumenHidrogramas.map(r => ({ Tr: r.Tr, Qp_m3s: r.Qp_m3s })),
    arc: {
      arc_corrida: amcInput, amc_origen: cnSel.amcOrigen, arc_diseno: 'II',
      conversion: { implementacion: 'src/dominio/arcNeh630.js (motor, CLI y app)', ...modArc.fuenteConversionARC(), verificacion_dato_gobernado: arcGobernado },
      aplicacion: esC3
        ? 'CN de C3: se convierte el CN completo (sin mezcla con CN 98)'
        : `CN manual: se convierte la parte permeable y luego se mezcla con CN 98 al ${pctImpInput} %`,
      cn_base: cnBaseInput,
      sensibilidad: sensArc,
    },
    sensibilidad_duracion: sensD,
    advertencias: advertenciasTormenta,
  };
  const tormentaPath = path.join(path.dirname(salidaPath), 'tormenta_diseno.json');
  fs.writeFileSync(tormentaPath, JSON.stringify(trazaTormenta, null, 2), 'utf-8');

  // ── R4-C3-8 (decisiones 45 y 46): contraste con la nube de La Iguaná y caudal de diseño normativo ──
  // Solo con --contraste-iguana; va en contraste_caudales.json (ContratoCuenca y tormenta_diseno no cambian).
  if (args.includes('--contraste-iguana')) {
    const contraste = evaluarContraste({ qpDiseno: trazaTormenta.qp_diseno, tormentaDoc: trazaTormenta,
      cuencaSha256: getArg('cuenca-sha256', null) });
    const contrastePath = path.join(path.dirname(salidaPath), 'contraste_caudales.json');
    fs.writeFileSync(contrastePath, JSON.stringify(contraste, null, 2), 'utf-8');
    const dn = contraste.diseno_normativo;
    console.log(`  Contraste La Iguaná (decisión 45, no validación): ${contraste.contraste_nube.avisos.length} avisos · `
      + `diseño normativo (decisión 46): nivel ${dn.nivel}, ×${dn.factor}, Q100${dn.filas.find(f => f.tr === '100')?.q_diseno_normativo_m3s} m³/s · ${contrastePath}`);
  }

  console.log(`ContratoCuenca generado: ${salidaPath}`);
  if (bloqueMarco) {
    const qs = Array.isArray(bloqueMarco.caudales)
      ? bloqueMarco.caudales.map(c => `Q${c.Tr}=${c.Qp_m3s.toFixed(2)} m3/s (${c.idf})`).join(' · ')
      : `caudales ${bloqueMarco.caudales} (${bloqueMarco.dominio_epm.estado})`;
    console.log(`  Marco normativo (R4-PR-1): propósito ${proposito} · ${qs}`);
  }
  console.log(`  CN: ${cnBaseInput} → efectivo ${cnEfectivo} · origen ${cnSel.origen} (${cnSel.estado}`
    + `${cnSel.aceptado ? ', aceptado' : ''}) · AMC ${amcInput} (${cnSel.amcOrigen}) · %imp mezcla ${pctImpInput}`);
  console.log(`  Trazabilidad del CN: ${origenPath}`);
  console.log(`  Tc: ${tcSummary.promedio_min} min (promedio de ${tcSummary.n} metodos)`);
  console.log(`  IDF: red ${idf.red.nombre} (sha256 ${idf.red.sha256.slice(0, 12)}…) · criterio: ${criterioEstacion} · `
    + idf.estacionesRegistro.map(e => `${e.nombre} ${e.peso.toFixed(4)}`).join(', '));
  console.log(`  Tormenta (C4): D=${+torm.duracion_min.toFixed(4)} min (${torm.duracion_origen}) · `
    + `Δt=${+torm.dt_min.toFixed(6)} min (${torm.dt_origen}) · ${torm.n_bloques} bloques · `
    + `Δt ≤ 0,133·Tc: ${torm.dt_le_0133tc ? 'sí' : 'NO'}`);
  if (torm.convergencia) {
    console.log(`    Convergencia de Δt (Richardson): ${torm.convergencia.estado} — ${torm.convergencia.motivo}`);
    for (const h of torm.convergencia.historial) {
      const r = h.richardson;
      console.log(`      Δt=${h.dt_min.toFixed(6)} min  Qp100=${h.qp100_m3s.toFixed(4)}`
        + `${h.cambio_rel == null ? '' : `  cambio=${(100 * h.cambio_rel).toFixed(3)} %`}`
        + `${r == null ? '' : `  p=${r.orden_observado == null ? '—' : r.orden_observado.toFixed(3)}  error Richardson=${(100 * r.error_estimado_rel).toFixed(3)} %`
          + `${r.orden_determinado ? '' : ' (orden no determinado)'}`}`);
    }
  }
  console.log(`  ARC: conversión ${arcGobernado.archivo} (sha256_contenido ${arcGobernado.sha256_contenido.slice(0, 12)}…)`);
  for (const a of advertenciasTormenta) console.log(`  ADVERTENCIA C4: ${a}`);
  console.log(`  Traza de la tormenta: ${tormentaPath}`);
  console.log(`  HU: ${metodoHu} (${selHu.origen})${huGobernado ? ` · ${huGobernado.archivo} (sha256_contenido ${huGobernado.sha256_contenido.slice(0, 12)}…)` : ''}`
    + ` · Tp HU=${+(huDiseno.tp * 60).toFixed(3)} min · Tp hidrograma Tr100=${hidrogramaPrincipal.Tp_min} min`);
  console.log(`  Hietograma: ${selHiet.id} (${selHiet.origen}) · ${METODOS_HIETOGRAMA[selHiet.id].distType} · `
    + `${distGobernado.archivo} (sha256_contenido ${distGobernado.sha256_contenido.slice(0, 12)}…) · ${DOCUMENTO_GT_AS_004}`);
  console.log(`  Hidrogramas calculados para Tr = ${Trs.join(', ')}:`);
  for (const r of resumenHidrogramas) {
    console.log(`    Tr=${r.Tr}: Qp=${r.Qp_m3s.toFixed(2)} m3/s  Tp=${r.Tp_min.toFixed(1)} min  Vol=${(r.Vol_m3/1000).toFixed(0)} m3`);
  }

  // ── Exportar CSV ──
  if (hidrogramaPrincipal) {
    const csvDir = path.dirname(salidaPath);
    const csvPath = path.join(csvDir, 'hidrograma_qt.csv');
    const csvLines = ['t_min,Q_m3s'];
    for (const r of hidrogramaPrincipal.serie) {
      if (r.Q_m3s > 0.001 || csvLines.length < 5) {
        csvLines.push(`${r.t_min},${r.Q_m3s}`);
      }
    }
    fs.writeFileSync(csvPath, csvLines.join('\n'), 'utf-8');
    console.log(`  CSV exportado: ${csvPath} (${csvLines.length - 1} puntos)`);
  }

  // ── HF-SCI-002: ÁRBOL DE DECISIÓN CIENTÍFICA PERSISTENTE ──
  // Persiste por caso "MÉTODOS CONSIDERADOS" (no solo ejecutados), con
  // competencia, restricciones, criterios, adopción, justificación y evidencia.
  // El Método Racional aparece SIEMPRE que sea metodológicamente relevante.
  // Regla de honestidad: no ejecutado → estado "considerado_no_ejecutado";
  // resultado inexistente → estado "no_evaluado_en_caso". Nunca se inventa.
  const arbol = construirDecisionTree({
    area, lcp, hmax, hmin, cotaMayor, cotaMenor, pendCuencaPct,
    cnBase: cnBaseInput, cnAjustado: cnBaseInput, cnEfectivo,
    amc: amcInput, pctImp: pctImpInput, retencion, cnSel,
    tcList, tcSummary, metodosTc,
    estacionNombre, idf, dtMin, durH,
    resumenHidrogramas, hidrogramaPrincipal, Trs,
    geoRaw, salidaPath, metodoHu, selHu, selHiet,
  });
  const treePath = path.join(path.dirname(salidaPath), 'decision_tree.json');
  fs.writeFileSync(treePath, JSON.stringify(arbol, null, 2), 'utf-8');
  console.log(`  HF-SCI-002: decision_tree.json generado (${arbol.resultados.length} resultados)`);
}

// ═══════════════════════════════════════════════════════
// HF-SCI-002 — ÁRBOL DE DECISIÓN CIENTÍFICA POR CASO
// ═══════════════════════════════════════════════════════
// Registra MÉTODOS CONSIDERADOS (ejecutados y no ejecutados), competencia,
// restricciones, criterios aplicados, método adoptado, evidencias y fuentes,
// para cada resultado del caso. Responde: ¿por qué se adoptó este resultado?
// y ¿por qué NO se adoptaron los demás?

// Catálogo de competencia (consistente con metodosComparadorCatalogo.js / matrizCompetenciaComparador.js)
const COMPETENCIA_TC = [
  { id: 'tc_temez', nombre: 'Témez (1978)', competencia: 'principal_condicionada', restricciones: ['Validar contra escala y pendiente; no adoptar si queda fuera del rango físico esperado.'] },
  { id: 'tc_kirpich', nombre: 'Kirpich (1940)', competencia: 'referencial', restricciones: ['Cuencas pequeñas y pendientes; contraste, no único criterio para cuencas mayores.'] },
  { id: 'tc_california', nombre: 'California (1942)', competencia: 'referencial', restricciones: ['Drenaje vial/alcantarillas; revisar pertinencia para cuencas mayores.'] },
  { id: 'tc_giandotti', nombre: 'Giandotti (1934)', competencia: 'principal_condicionada', restricciones: ['Cuencas medianas; incorpora área, longitud hidráulica y cotas.'] },
  { id: 'tc_scs_ranser', nombre: 'SCS-Ranser (1958)', competencia: 'condicionada', restricciones: ['Consistente con modelación SCS-CN cuando existe CN; excluido en la ruta de la app (metodosExcluidos).'] },
  { id: 'tc_perez_montoya', nombre: 'Pérez-Montg. (1985)', competencia: 'principal_condicionada', restricciones: ['Documentar procedencia regional de coeficientes.'] },
  { id: 'tc_williams_hann', nombre: 'Williams & Hann', competencia: 'condicionada', restricciones: ['Diferenciar si se usa como Tc, retardo o parámetro de hidrograma.'] },
  { id: 'tc_kerby_hathaway', nombre: 'Kerby-Hathaway', competencia: 'pendiente', restricciones: ['Overland flow; implementación pendiente de calibración.'] },
  { id: 'tc_nrcs_lag', nombre: 'NRCS Lag', competencia: 'condicionada', restricciones: ['TR-55 segmentado; requiere segmentos.'] },
  { id: 'tc_ventura', nombre: 'Ventura (local)', competencia: 'pendiente', restricciones: ['Implementación pendiente de calibración.'] },
  { id: 'tc_passini', nombre: 'Passini', competencia: 'condicionada', restricciones: ['Revisión técnica de escala e insumos.'] },
  { id: 'tc_bransby_williams', nombre: 'Bransby-Williams', competencia: 'pendiente', restricciones: ['Implementación pendiente de calibración.'] },
  { id: 'tc_faa', nombre: 'FAA', competencia: 'condicionada', restricciones: ['Revisión técnica de escala e insumos.'] },
  { id: 'tc_izzard', nombre: 'Izzard', competencia: 'pendiente', restricciones: ['Overland flow; implementación pendiente de calibración.'] },
  { id: 'tc_onda_cinematica_manning', nombre: 'Onda cinemática / Manning', competencia: 'condicionada', restricciones: ['Requiere geometría de sección y rugosidad.'] },
];

const COMPETENCIA_Q = [
  { id: 'q_scs_hu', nombre: 'SCS Unit Hydrograph', competencia: 'principal', restricciones: ['Candidato principal cuando el modelo SCS-CN está bien parametrizado.'] },
  { id: 'q_scs_mod', nombre: 'SCS Modificado', competencia: 'alterno', restricciones: ['Variante ajustable; requiere justificar Cp (coeficiente de pico).'] },
  { id: 'q_snyder', nombre: 'Snyder', competencia: 'alterno', restricciones: ['Debe calibrarse o justificarse con coeficientes regionales si se adopta.'] },
  { id: 'q_clark_iuh', nombre: 'Clark IUH', competencia: 'alterno', restricciones: ['Útil para comparar forma del hidrograma y efecto del almacenamiento.'] },
  { id: 'q_williams_hann', nombre: 'Williams & Hann', competencia: 'alterno', restricciones: ['Verificar que los parámetros sean consistentes con la geomorfología de la cuenca.'] },
  { id: 'q_racional', nombre: 'Método Racional', competencia: 'competente_para_cuencas_pequenas', restricciones: ['Solo caudal pico (no hidrograma); competente para cuencas pequeñas (área ≤ 5 km²); >5 km² solo contraste referencial.'] },
];

function evaluarRacionalPorArea(areaKm2) {
  if (areaKm2 === null || areaKm2 === undefined) {
    return { competencia: 'condicionado', puntaje: 55, justificacion: 'No hay área de cuenca disponible para evaluar competencia del Método Racional.' };
  }
  if (areaKm2 <= 5) {
    return { competencia: 'competente', puntaje: 85, justificacion: 'El área de cuenca está dentro del rango usual de aplicación del Método Racional para cuencas pequeñas.' };
  }
  return { competencia: 'referencial', puntaje: 45, justificacion: 'El área supera el rango de aplicación principal del Método Racional. Debe usarse como contraste referencial, no como método principal.' };
}

function construirDecisionTree(d) {
  const {
    area, lcp, hmax, hmin, cotaMayor, cotaMenor, pendCuencaPct,
    cnBase, cnAjustado, cnEfectivo, amc, pctImp, retencion, cnSel,
    tcList, tcSummary, metodosTc,
    estacionNombre, idf, dtMin, durH,
    resumenHidrogramas, hidrogramaPrincipal, Trs,
    geoRaw, salidaPath, metodoHu, selHu, selHiet,
  } = d;
  const distTypeAdoptado = METODOS_HIETOGRAMA[selHiet.id].distType;
  const cnC3 = cnSel?.origen === 'c3';
  const docC3 = cnC3 ? cnSel.c3.doc : null;
  const textoEstadoC3 = cnC3 ? `${cnSel.estado}${cnSel.aceptado ? ', aceptado con --aceptar-cn-provisional' : ''}` : null;
  const esThiessen = idf.criterioEstacion === 'thiessen';
  const textoPesos = idf.estacionesRegistro.map(e => `${e.nombre} (${e.codigo}) w=${e.peso.toFixed(4)}`).join(', ');

  const principal = hidrogramaPrincipal || (resumenHidrogramas || []).find(r => r.Tr === 100) || null;
  const qp = principal?.Qp_m3s ?? null;
  const tp = principal?.Tp_min ?? null;
  const vol = principal?.Vol_m3 ?? null;
  const peTotal = resumenHidrogramas?.find(r => r.Tr === 100)?.Pe_total_mm ?? null;
  const ptTotal = resumenHidrogramas?.find(r => r.Tr === 100)?.Ptotal_mm ?? null;

  // Tc: 15 considerados (catálogo), 6 ejecutados (calcTc)
  const ejecutadosTc = new Set((tcList || []).map(r => r.m));
  const metodosTcConsiderados = COMPETENCIA_TC.map(mc => {
    const ejecutado = ejecutadosTc.has(mc.nombre);
    return {
      ...mc,
      estado: ejecutado ? 'ejecutado' : 'considerado_no_ejecutado',
      valorMin: ejecutado && metodosTc ? (metodosTc[mc.nombre] ?? null) : null,
      evidencia: ejecutado ? 'hf_hydro_cli.cjs → calcTc (hidroEngine.calcTc)' : 'Catálogo metodosComparadorCatalogo.js (no ejecutado en el caso)',
    };
  });

  // Q: 6 considerados (5 HU + Racional)
  const racionalEval = evaluarRacionalPorArea(area);
  const metodosQConsiderados = COMPETENCIA_Q.map(mc => {
    const esRacional = mc.id === 'q_racional';
    return {
      ...mc,
      competencia: esRacional ? racionalEval.competencia : mc.competencia,
      puntajeCompetencia: esRacional ? racionalEval.puntaje : null,
      estado: esRacional
        ? 'considerado_no_ejecutado_en_caso'
        : (mc.id === 'q_scs_hu' ? 'ejecutado' : 'considerado_no_ejecutado'),
      justificacionCompetencia: esRacional ? racionalEval.justificacion : null,
      evidencia: esRacional
        ? 'Catálogo matrizCompetenciaComparador.js (evaluación por área); no ejecutado en el CLI'
        : (mc.id === 'q_scs_hu'
            ? 'ContratoCuenca.json → hidrogramas.principal/resumen (metodo_hu: SCS)'
            : 'Motor ModHidrogramas (app) implementa el método; NO ejecutado en el CLI del caso'),
    };
  });

  const resultados = [];

  // 1. Tc
  resultados.push({
    resultado: 'Tc',
    descripcion: 'Tiempo de concentración (min)',
    valor: tcSummary?.promedio_min ?? null,
    unidad: 'min',
    metodosConsiderados: metodosTcConsiderados,
    criterioAdopcion: 'Promedio aritmético de los métodos Tc ejecutados (6 métodos de calcTc)',
    metodoAdoptado: tcSummary?.n ? `Promedio de ${tcSummary.n} métodos` : null,
    porQueEste: 'El CLI adopta el promedio aritmético de los métodos Tc ejecutados como Tc_final_min (ruta CLI). En la app la selección puede diferir (mediana/ponderada por modo).',
    porQueNoOtros: 'Los métodos del catálogo no ejecutados en el caso (Kerby-Hathaway, NRCS Lag, Ventura, Passini, Bransby-Williams, FAA, Izzard, Onda cinemática) no participan porque calcTc (hidroEngine) solo implementa 6; SCS-Ranser se excluye en la ruta de la app (metodosExcluidos).',
    competencia: 'Promedio aritmético',
    restricciones: COMPETENCIA_TC.filter(mc => ejecutadosTc.has(mc.nombre)).map(mc => mc.restricciones[0]),
    justificacion: tcSummary?.promedio_min != null ? `Tc adoptado = ${tcSummary.promedio_min.toFixed(1)} min (promedio de ${tcSummary.n} métodos ejecutados)` : 'No disponible',
    evidencia: 'ContratoCuenca.json → tc.Tc_final_min, tc.metodosTc, tc.metodoPonderacion',
    fuentes: ['hf_hydro_cli.cjs → engine.calcTc + resumirTc', 'ContratoCuenca.json (tc.*)'],
  });

  // 2. CN
  resultados.push({
    resultado: 'CN',
    descripcion: 'Número de Curva (CN base → ajustado → efectivo)',
    valor: { cnBase, cnAjustado, cnEfectivo, amc, porcentajeImpermeable: pctImp, S_mm: retencion?.S ?? null, Ia_mm: retencion?.Ia ?? null },
    unidad: 'adimensional',
    metodosConsiderados: [
      { id: 'scs_cn', nombre: 'SCS-CN', competencia: 'principal', estado: 'ejecutado', restricciones: ['Abstracción inicial Ia = 0.2·S; retención S = 25400/CN − 254'], evidencia: 'hidroEngine.calcRetencionSCS + calcCNdinamico' },
      { id: 'amc_ajuste', nombre: 'Ajuste por AMC', competencia: 'principal', estado: 'ejecutado', restricciones: ['AMC I/II/III según humedad (dinámica SIATA pendiente)', 'Conversión ARC: NEH-630 cap. 10, tabla 10-1, interpolación lineal (decisión 33); ARC II de diseño (decisión 37)'], evidencia: 'hidroEngine.cnIIaCNI/III → src/dominio/arcNeh630.js (HF_ARC_NEH630_T10_1); tormenta_diseno.json → arc' },
      cnC3
        ? { id: 'impermeable_mezcla', nombre: 'Mezcla por % impermeable', competencia: 'principal', estado: 'no_aplicado', restricciones: ['CN de C3: el % impermeable ya está en las filas urbanas de TR-55; no se mezcla con CN 98 (doble conteo, §6)'], evidencia: 'hidroEngine.calcCNdinamico (origenCN = c3)' }
        : { id: 'impermeable_mezcla', nombre: 'Mezcla por % impermeable', competencia: 'principal', estado: 'ejecutado', restricciones: ['CN_imperv = 98; mezcla por porcentaje impermeable'], evidencia: 'hidroEngine.calcCNdinamico' },
      cnC3
        ? { id: 'cobertura_cn', nombre: 'CN desde coberturas × HSG (C3)', competencia: 'principal', estado: 'ejecutado', restricciones: [`Estado ${textoEstadoC3} (decisión 7)`, `Suelo: ${docC3.suelo?.fuente ?? '?'}`], evidencia: 'hf_geo.producir_cn → cn.json (cn_origen.json)' }
        : { id: 'cobertura_cn', nombre: 'CN desde coberturas × HSG (C3)', competencia: 'principal', estado: 'considerado_no_ejecutado_en_caso', restricciones: ['El usuario impuso el CN con --cn; el CN de C3 entra con --cn-json (hf_geo.producir_cn)'], evidencia: 'hf_geo.producir_cn (no usado en este caso)' },
    ],
    criterioAdopcion: cnC3
      ? `CN de C3 (${cnBase}, ${textoEstadoC3}) + ajuste mecánico AMC (${amc}), sin mezcla con CN 98 → efectivo ${cnEfectivo}`
      : `CN base impuesto por el usuario (--cn ${cnBase}) + ajuste mecánico AMC (${amc}) + mezcla % impermeable (${pctImp}%) → efectivo ${cnEfectivo}`,
    metodoAdoptado: cnC3 ? 'SCS-CN (CN de coberturas × HSG, C3)' : 'SCS-CN (CN impuesto por el usuario)',
    porQueEste: cnC3
      ? 'El CN base es el de C3 (cn.json de hf_geo.producir_cn: cobertura × suelo, AMC II); el ajuste AMC es mecánico y no hay mezcla con CN 98 porque las filas urbanas de TR-55 ya incluyen el impermeable. El CN efectivo alimenta lluvia efectiva e hidrogramas.'
      : 'El CN base es el valor impuesto por el usuario con --cn (sin valor por defecto desde R4-C3-5); el ajuste AMC/%impermeable es mecánico (calcCNdinamico). El CN efectivo alimenta lluvia efectiva e hidrogramas.',
    porQueNoOtros: cnC3
      ? 'Un CN impuesto (--cn) no se usó: el caso pidió el CN de C3 de forma explícita (--cn-json).'
      : 'El CN de coberturas × HSG (C3) no se usó porque el usuario impuso el CN con --cn.',
    competencia: 'SCS-CN (principal)',
    restricciones: ['Límites CN 30–98', 'AMC debe ajustarse desde humedad SIATA (dinámica pendiente)'],
    justificacion: `CN base ${cnBase}, efectivo ${cnEfectivo} (AMC=${amc}, %imp=${pctImp})`,
    evidencia: 'ContratoCuenca.json → cn.* (cnBase, cnEfectivo, S_mm, Ia_mm, trazabilidad); cn_origen.json (origen, estado, SHA-256)',
    fuentes: cnC3
      ? ['hf_hydro_cli.cjs → --cn-json/--aceptar-cn-provisional/--amc', 'hf_geo.producir_cn (cn.json)', 'hidroEngine.calcCNdinamico (origenCN = c3)', 'cn_origen.json']
      : ['hf_hydro_cli.cjs → --cn/--amc/--impermeable', 'hidroEngine.calcCNdinamico', 'ContratoCuenca.json (cn.*)', 'cn_origen.json'],
  });

  // 3. IDF
  resultados.push({
    resultado: 'IDF',
    descripcion: 'Intensidad de lluvia de diseño (k/(c+d)^n)',
    valor: { estacion: estacionNombre, criterio: idf.criterioEstacion, red: idf.red, estaciones: idf.estacionesRegistro, fraccion_fuera_dominio: idf.fraccionFuera },
    unidad: 'mm/h',
    metodosConsiderados: [
      { id: 'idf_epm', nombre: 'IDF EPM de una estación (k-n-c por Tr)', competencia: 'principal', estado: esThiessen ? 'considerado_no_ejecutado' : 'ejecutado', restricciones: ['Solo estaciones admisibles de la red oficial EPM 2024-11-05'], evidencia: 'idf_estaciones.cjs (HF_IDF_RED_EPM_2024.json) + idfI' },
      { id: 'idf_thiessen', nombre: 'IDF ponderada por Thiessen (R4 C2)', competencia: 'principal', estado: esThiessen ? 'ejecutado' : 'considerado_no_ejecutado', restricciones: ['Dominio: casco convexo de la red + 5000 m; error si más del 10 % de la cuenca queda fuera', 'i(D,T) = Σ w_k·i_k(D,T); nunca se promedian k-n-c'], evidencia: 'hf_geo/thiessen_idf.py → pesos_idf.json + idfPonderada' },
    ],
    criterioAdopcion: esThiessen
      ? `Sin estación impuesta: ponderación por Thiessen de la red ${idf.red.nombre}. Pesos: ${textoPesos}`
      : `Estación impuesta por el usuario (--estacion), w = 1: ${textoPesos}`,
    metodoAdoptado: esThiessen ? 'IDF EPM ponderada por Thiessen' : `IDF EPM · ${estacionNombre}`,
    porQueEste: esThiessen
      ? 'Criterio C2: la intensidad de la cuenca se pondera por los polígonos de Thiessen de las estaciones IDF admisibles.'
      : `El usuario impuso la estación ${estacionNombre}; la imposición queda registrada (criterio_estacion = usuario).`,
    porQueNoOtros: esThiessen
      ? 'No se impuso estación (--estacion); C2 adopta Thiessen por defecto.'
      : 'Thiessen no se aplicó porque el usuario impuso una estación.',
    competencia: 'IDF EPM (principal)',
    restricciones: ['Solo estaciones admisibles (R4 C2, Ingeniería BIAR)', 'Duraciones publicadas: 0,25-6 h'],
    justificacion: `IDF ${idf.criterioEstacion}: ${textoPesos}`,
    evidencia: 'ContratoCuenca.json → hidrogramas.criterio_estacion, red_idf, estaciones_idf, fraccion_fuera_dominio, advertencias_idf',
    fuentes: ['hf_hydro_cli.cjs → resolverIdf + idfPonderada', 'idf_estaciones.cjs', 'HF_IDF_RED_EPM_2024.json'],
  });

  // 4. Distribución temporal
  resultados.push({
    resultado: 'Distribución temporal',
    descripcion: 'Distribución temporal de la lluvia en el hietograma',
    valor: distTypeAdoptado,
    unidad: 'adimensional',
    metodosConsiderados: [
      { id: 'dt_epm_gt_as_004_t4', nombre: 'EPM GT-AS-004 tabla 4 (primer cuartil), interpolación lineal', competencia: 'principal', estado: selHiet.id === 'tabla' ? 'ejecutado' : 'considerado_no_ejecutado', restricciones: ['Decisión 38: método de diseño; dato gobernado HF_DIST_EPM_GT_AS_004_T4'], evidencia: 'distEpmGtAs004.porcentajeAcumuladoTabla' },
      { id: 'dt_epm_q1', nombre: 'EPM_Q1 (Ecuación 2 de GT-AS-004, polinomio)', competencia: 'referencial', estado: selHiet.id === 'polinomio' ? 'ejecutado' : 'considerado_no_ejecutado', restricciones: ['Solo explícito (--hietograma polinomio): acumula 99,51 % de P en T = D'], evidencia: 'distEpmGtAs004.porcentajeAcumuladoPolinomio' },
      { id: 'dt_huff_q1_q4', nombre: 'Huff Q1–Q4 (Illinois, p=50%)', competencia: 'condicionada', estado: 'considerado_no_ejecutado', restricciones: ['Adaptación de Illinois, no derivada de datos locales'], evidencia: 'ModHietogramas (app) — selección manual, no usada en el CLI' },
    ],
    criterioAdopcion: `${selHiet.id} (${selHiet.origen}); decisión 38: tabla 4 de GT-AS-004 con interpolación lineal por defecto`,
    metodoAdoptado: distTypeAdoptado,
    porQueEste: selHiet.id === 'tabla'
      ? 'Decisión 38: la tabla 4 de GT-AS-004 (documento con SHA-256) es la distribución de diseño; conserva P total.'
      : 'El usuario impuso --hietograma polinomio (reproducir configuraciones anteriores).',
    porQueNoOtros: 'El polinomio es un ajuste de la misma tabla y pierde el 0,49 % de P; Huff Q1–Q4 es una adaptación de Illinois sin regla de aplicabilidad local.',
    competencia: `${distTypeAdoptado} (principal)`,
    restricciones: ['Huff es adaptación de Illinois, no derivada de datos locales'],
    justificacion: 'Distribución oficial EPM (GT-AS-004, numeral 3.3, tabla 4)',
    evidencia: 'ContratoCuenca.json → hidrogramas.distribucion_temporal; tormenta_diseno.json → hietograma',
    fuentes: ['hf_hydro_cli.cjs → calcHietograma', 'src/dominio/distEpmGtAs004.js', 'HF_DIST_EPM_GT_AS_004_T4.json'],
  });

  // 5. Lluvia efectiva
  resultados.push({
    resultado: 'Lluvia efectiva',
    descripcion: 'Lluvia efectiva total (mm) que genera escorrentía',
    valor: { peTotalTr100: peTotal, ptTotalTr100: ptTotal },
    unidad: 'mm',
    metodosConsiderados: [
      { id: 'scs_cn_pe', nombre: 'SCS-CN lluvia efectiva', competencia: 'principal', estado: 'ejecutado', restricciones: ['Pe = (P − Ia)² / (P − Ia + S); usa CN efectivo'], evidencia: 'hidroEngine.calcLluviaEfectiva' },
    ],
    criterioAdopcion: `Pe total del hietograma ${distTypeAdoptado} aplicando SCS-CN con CN efectivo`,
    metodoAdoptado: 'SCS-CN (Pe)',
    porQueEste: `La lluvia efectiva se deriva del hietograma (${distTypeAdoptado}) aplicando pérdidas SCS-CN con el CN efectivo del caso.`,
    porQueNoOtros: 'No hay método alternativo de pérdidas ejecutado en el caso (solo SCS-CN).',
    competencia: 'SCS-CN (principal)',
    restricciones: ['Depende de CN efectivo y de la distribución temporal'],
    justificacion: peTotal != null ? `Pe total Tr100 = ${peTotal} mm` : 'No disponible (Tr100 no en resumen)',
    evidencia: 'ContratoCuenca.json → hidrogramas.resumen[*].Pe_total_mm',
    fuentes: ['hidroEngine.calcLluviaEfectiva', 'ContratoCuenca.json (resumen.Pe_total_mm)'],
  });

  // 6. Q(t)
  resultados.push({
    resultado: 'Q(t)',
    descripcion: 'Hidrograma de caudal — serie temporal Q(t)',
    valor: principal?.serie ? { Tr: principal.Tr, puntos: principal.serie.length } : null,
    unidad: 'm3/s (serie temporal)',
    metodosConsiderados: metodosQConsiderados,
    criterioAdopcion: `Hidrograma SCS con HU ${metodoHu} (${selHu.origen}; decisión 36: NEH-630 cap. 16, tabla 16-1); Tr100 como principal`,
    metodoAdoptado: 'q_scs_hu (SCS Unit Hydrograph)',
    porQueEste: 'El CLI calcula únicamente el HU SCS y lo fija como hidrograma activo; Tr=100 se adopta como principal del caso (hidrogramaPrincipal.serie).',
    porQueNoOtros: 'SCS Modificado, Snyder, Clark IUH y Williams & Hann están implementados en el motor de la app (ModHidrogramas) pero NO se ejecutaron en el CLI del caso (solo SCS). El Método Racional es competente para cuencas pequeñas (área 0.49 km²) pero solo aporta Qp (sin hidrograma).',
    competencia: 'SCS (principal)',
    restricciones: ['Racional: solo caudal pico, no hidrograma', 'Snyder requiere calibración regional si se adopta', 'W&H requiere verificación geomorfológica'],
    justificacion: principal?.serie ? `Hidrograma SCS Tr${principal.Tr}: ${principal.serie.length} puntos de serie` : 'No disponible',
    evidencia: 'ContratoCuenca.json → hidrogramas.principal.serie; hidrograma_qt.csv',
    fuentes: ['hf_hydro_cli.cjs → calcHUSCS + calcHidroCompleto', 'hidrograma_qt.csv'],
  });

  // 7. Qp
  resultados.push({
    resultado: 'Qp',
    descripcion: 'Caudal pico',
    valor: qp,
    unidad: 'm3/s',
    metodosConsiderados: metodosQConsiderados,
    criterioAdopcion: 'Qp del hidrograma activo SCS Tr100',
    metodoAdoptado: 'q_scs_hu (SCS Unit Hydrograph)',
    porQueEste: 'El Qp se lee del pico del hidrograma SCS Tr100 (principal del caso).',
    porQueNoOtros: 'Los otros 4 HU (SCS Mod, Snyder, Clark, W&H) no se ejecutaron en el CLI; el Racional no produce hidrograma.',
    competencia: 'SCS (principal)',
    restricciones: ['Qp depende del CN efectivo, de la IDF y de la distribución temporal'],
    justificacion: qp != null ? `Qp = ${qp} m3/s (SCS, Tr100)` : 'No disponible',
    evidencia: 'ContratoCuenca.json → hidrogramas.principal.Qp_m3s',
    fuentes: ['hf_hydro_cli.cjs → calcHidroCompleto.Qpico', 'ContratoCuenca.json (principal.Qp_m3s)'],
  });

  // 8. Tp
  resultados.push({
    resultado: 'Tp',
    descripcion: 'Tiempo al pico',
    valor: tp,
    unidad: 'min',
    metodosConsiderados: metodosQConsiderados,
    criterioAdopcion: 'Tp del hidrograma activo SCS Tr100',
    metodoAdoptado: 'q_scs_hu (SCS Unit Hydrograph)',
    porQueEste: 'El Tp se lee del pico del hidrograma SCS Tr100 (principal del caso).',
    porQueNoOtros: 'Los otros 4 HU no se ejecutaron en el CLI; el Racional no produce Tp (solo Qp).',
    competencia: 'SCS (principal)',
    restricciones: ['Tp depende de la forma del HU y del Tc'],
    justificacion: tp != null ? `Tp = ${tp} min (SCS, Tr100)` : 'No disponible',
    evidencia: 'ContratoCuenca.json → hidrogramas.principal.Tp_min',
    fuentes: ['hf_hydro_cli.cjs → calcHidroCompleto.tPico', 'ContratoCuenca.json (principal.Tp_min)'],
  });

  // 9. Q-Tr
  resultados.push({
    resultado: 'Q-Tr',
    descripcion: 'Caudal de diseño por período de retorno',
    valor: (resumenHidrogramas || []).map(r => ({ Tr: r.Tr, Qp_m3s: r.Qp_m3s, Tp_min: r.Tp_min, Vol_m3: r.Vol_m3, Pe_total_mm: r.Pe_total_mm })),
    unidad: 'm3/s',
    metodosConsiderados: [
      { id: 'qtr_scs', nombre: 'SCS por Tr (2.33, 5, 10, 25, 50, 100)', competencia: 'principal', estado: 'ejecutado', restricciones: ['Misma HU SCS, IDF por Tr'], evidencia: 'resumenHidrogramas por Tr' },
      { id: 'qtr_multiescenario', nombre: 'Q-Tr multi-escenario (5 HU × Tr)', competencia: 'alterno', estado: 'considerado_no_ejecutado_en_caso', restricciones: ['construirQTrMultiEscenario existe en la app; no se persiste en el CLI'], evidencia: 'construirQTrMultiEscenario.js (app) — no ejecutado en el CLI' },
    ],
    criterioAdopcion: 'Hidrograma SCS para cada Tr de TR_LIST [2.33, 5, 10, 25, 50, 100]; Tr100 como principal',
    metodoAdoptado: 'SCS (todos los Tr)',
    porQueEste: 'El CLI genera el hidrograma SCS para cada Tr y adopta Tr100 como el principal del caso.',
    porQueNoOtros: 'El Q-Tr multi-escenario (5 HU por Tr) está implementado en la app pero no se persiste en el CLI del caso.',
    competencia: 'SCS (principal)',
    restricciones: ['TR_LIST actual llega a Tr100; Tr500 es futuro'],
    justificacion: `${resumenHidrogramas?.length ?? 0} períodos de retorno evaluados (SCS)`,
    evidencia: 'ContratoCuenca.json → hidrogramas.resumen (Q por Tr)',
    fuentes: ['hf_hydro_cli.cjs → loop Trs', 'ContratoCuenca.json (resumen)'],
  });

  // 10. Método Racional
  resultados.push({
    resultado: 'Método Racional',
    descripcion: 'Caudal pico por el Método Racional (Q = C·I·A/3.6)',
    valor: null,
    unidad: 'm3/s',
    metodosConsiderados: [
      { id: 'q_racional', nombre: 'Método Racional', competencia: racionalEval.competencia, puntajeCompetencia: racionalEval.puntaje, estado: 'considerado_no_ejecutado_en_caso', restricciones: ['Solo caudal pico, no hidrograma', 'Competente para cuencas pequeñas (≤5 km²); >5 km² solo contraste'], justificacionCompetencia: racionalEval.justificacion, evidencia: 'matrizCompetenciaComparador.js (evaluación por área); no ejecutado en el CLI' },
    ],
    criterioAdopcion: 'El Racional se registra como método CONSIDERADO por relevancia metodológica; no se ejecuta en el CLI del caso',
    metodoAdoptado: null,
    porQueEste: 'No se adoptó en el caso: el flujo del CLI usa el bloque Q-5 (SCS). Se registra por relevancia metodológica para cuencas pequeñas.',
    porQueNoOtros: 'El Racional es metodológicamente COMPETENTE para esta cuenca (área 0.49 km² ≤ 5 km², según evaluarMetodoRacional puntaje 85), pero NO se adoptó porque solo aporta caudal pico (sin hidrograma) y el caso se resuelve con el bloque Q-5 de hidrogramas.',
    competencia: racionalEval.competencia,
    restricciones: ['Solo caudal pico, no hidrograma', 'Competente para cuencas pequeñas; contraste referencial para cuencas mayores'],
    justificacion: `Racional evaluado por área = ${area} km² → ${racionalEval.competencia} (puntaje ${racionalEval.puntaje}). ${racionalEval.justificacion}`,
    evidencia: 'No ejecutado en el caso; evaluación de competencia por área (matrizCompetenciaComparador)',
    fuentes: ['matrizCompetenciaComparador.js → evaluarMetodoRacional', 'clasificacionCuenca.js (escala de aplicación)'],
  });

  // 11. Geomorfología
  resultados.push({
    resultado: 'Geomorfología',
    descripcion: 'Parámetros geomorfológicos de la cuenca (HF-GEO)',
    valor: { area_km2: area, lcp_km: lcp, cota_max_msnm: hmax, cota_min_msnm: hmin, cota_mayor_cauce_msnm: cotaMayor, cota_menor_cauce_msnm: cotaMenor, pendiente_cuenca_pct: pendCuencaPct },
    unidad: 'km² · km · msnm · %',
    metodosConsiderados: [
      { id: 'hf_geo_m01_m11', nombre: 'HF-GEO M01–M11 (delimitación y morfometría)', competencia: 'principal', estado: 'ejecutado', restricciones: ['DEM operativo (ALOS 12.5 m / Copernicus GLO-30)'], evidencia: 'parametros.json (HF-GEO)' },
    ],
    criterioAdopcion: 'Resultado derivado directo de HF-GEO (medición del DEM); sin criterio de adopción de método',
    metodoAdoptado: 'HF-GEO (MDT)',
    porQueEste: 'La geomorfología es medición del DEM operativo por HF-GEO (M01-M11); no hay decisión de método, es el territorio delimitado.',
    porQueNoOtros: 'No hay métodos alternativos ejecutados; la delimitación es HF-GEO (fuente oficial).',
    competencia: 'HF-GEO (principal)',
    restricciones: ['DEM: diferencias entre ALOS 12.5 m y Copernicus GLO-30 (30 m)'],
    justificacion: `Área ${area} km² · Lcp ${lcp} km · cota máx ${hmax} msnm · cota mín ${hmin} msnm`,
    evidencia: 'parametros.json (cuenca, cauce_principal, relieve)',
    fuentes: ['HF-GEO parametros.json', 'expediente.md (Modelo de Cuenca)'],
  });

  // 12. Coberturas
  resultados.push({
    resultado: 'Coberturas',
    descripcion: 'Clases de cobertura del suelo (CORINE N3 / %)',
    valor: cnC3 ? (docC3.cobertura_pct_cuenca ?? null) : null,
    unidad: '%',
    metodosConsiderados: [
      cnC3
        ? { id: 'cobertura_corine', nombre: 'CORINE N3 → filas TR-55 (C3-2) × HSG POMCA (C3-3)', competencia: 'principal', estado: 'ejecutado', restricciones: [`Cobertura ${docC3.fuentes?.cobertura?.id ?? '?'} (${docC3.fuentes?.cobertura?.estado ?? '?'})`], evidencia: 'hf_geo.producir_cn → cn.json' }
        : { id: 'cobertura_corine', nombre: 'CORINE N3 → filas TR-55 (C3-2) × HSG POMCA (C3-3)', competencia: 'principal', estado: 'no_evaluado_en_caso', restricciones: ['Entra con --cn-json (hf_geo.producir_cn)'], evidencia: 'hf_geo.producir_cn (no usado en este caso)' },
      { id: 'cobertura_sentinel', nombre: 'Sentinel-2 10 m (cobertura viva, futura)', competencia: 'pendiente', estado: 'considerado_no_ejecutado_en_caso', restricciones: ['Pipeline mod_13_satelite (futuro, HF-EPS-SAT-001)'], evidencia: 'HF-EPS-005 (diseño, no implementado)' },
    ],
    criterioAdopcion: cnC3 ? `Coberturas de C3 (cn.json, ${textoEstadoC3})` : 'No evaluado en el caso (CN impuesto por el usuario)',
    metodoAdoptado: cnC3 ? 'CORINE N3 × HSG (C3)' : null,
    porQueEste: cnC3
      ? 'La cobertura entra en el CN de C3 (cobertura × suelo, hf_geo.producir_cn).'
      : 'No se adoptó ningún resultado de cobertura porque el usuario impuso el CN con --cn.',
    porQueNoOtros: 'Sentinel-2 está considerado como fuente, pero no se ejecutó (pipeline satelital futuro).',
    competencia: cnC3 ? 'CORINE N3 (principal)' : 'No evaluado',
    restricciones: [cnC3
      ? `El CN del caso es el de coberturas × HSG (C3), estado ${textoEstadoC3}`
      : `El CN del caso es el impuesto por el usuario (--cn ${cnBase}), no el de coberturas`],
    justificacion: cnC3 ? `CN de C3 ${cnBase} (${textoEstadoC3})` : 'Coberturas no usadas: CN impuesto por el usuario',
    evidencia: cnC3 ? 'cn.json, hsg_cn.json y cn_origen.json (SHA-256)' : 'cn_origen.json (origen usuario)',
    fuentes: ['hf_geo.producir_cn', 'hf_geo.producir_hsg', 'HF_CN_MAPEO_CORINE_N3', 'HF_HSG_UCS'],
  });

  const pc = (geoRaw?.punto ?? geoRaw?.punto_salida ?? null);
  // PC (GOV-003): leer el punto de salida del caso desde caso_entrada.json si existe
  let pcCaso = pc ? { lat: pc.lat ?? null, lon: pc.lon ?? null } : null;
  try {
    const casoDir = path.dirname(salidaPath); // .../salida_X/hf_geo
    const entradaCasoPath = path.join(casoDir, '..', 'caso_entrada.json');
    if (fs.existsSync(entradaCasoPath) && !pcCaso) {
      const entradaCaso = JSON.parse(fs.readFileSync(entradaCasoPath, 'utf-8'));
      const cw = entradaCaso?.punto?.coordenadaWGS84;
      if (cw && cw.lat != null && cw.lon != null) {
        pcCaso = { lat: cw.lat, lon: cw.lon };
      }
    }
  } catch (_) { /* ignorar: PC opcional */ }
  return {
    version: 'HF-SCI-002',
    descripcion: 'Árbol de Decisión Científica por caso — persiste métodos considerados, competencia, criterios, adopción, justificación y evidencia',
    caso: {
      out: path.basename(path.dirname(salidaPath)) === 'hf_geo' ? path.basename(path.dirname(path.dirname(salidaPath))) : path.basename(path.dirname(salidaPath)),
      salidaPath,
      area_km2: area,
      pc: pcCaso,
    },
    gobernanza: {
      HF_EPS_GOV_001: 'No disminuir capacidades',
      HF_EPS_GOV_002: 'HF = Sistema Operativo Territorial del Agua',
      HF_EPS_GOV_003: 'Todo debe servir al Punto de Control',
    },
    reglas: {
      metodosConsiderados: 'Se registran todos los métodos metodológicamente relevantes, ejecutados o no',
      racional: 'El Método Racional se registra siempre que sea metodológicamente relevante para la cuenca, aunque no sea adoptado',
      honestidad: 'No ejecutado → considerado_no_ejecutado; resultado inexistente → no_evaluado_en_caso; nunca inventar',
    },
    generado_en: new Date().toISOString(),
    fuente: 'hf_hydro_cli.cjs → construirDecisionTree (HF-SCI-002)',
    resultados,
  };
}

main().catch(e => {
  if (e instanceof CNError) {
    console.error(`ERROR: CN: ${e.message}`);
    process.exit(2);
  }
  if (e instanceof tormenta.TormentaError) {
    console.error(`ERROR: TORMENTA: ${e.message}`);
    process.exit(2);
  }
  if (e instanceof ARCGobernadoError) {
    console.error(`ERROR: ARC: ${e.message}`);
    process.exit(1);
  }
  if (e instanceof HUGobernadoError) {
    console.error(`ERROR: HU: ${e.message}`);
    process.exit(1);
  }
  if (e instanceof DistGobernadoError) {
    console.error(`ERROR: DISTRIBUCION: ${e.message}`);
    process.exit(1);
  }
  if (e instanceof MarcoNormativoError) {
    console.error(`ERROR: MARCO NORMATIVO: ${e.message}`);
    process.exit(e.codigo === 'PROPOSITO_INVALIDO' ? 2 : 1);
  }
  console.error('Error:', e.message);
  process.exit(e instanceof EstacionIDFError ? 2 : 1);
});
