/**
 * tormenta_c4.cjs — Duración D y paso Δt de la tormenta de diseño (R4-C4-1, decisiones 34, 35 y 37).
 *
 * Decisión 34: D = Tc. Siempre se reporta la sensibilidad a D = 0,5·Tc, Tc y 2·Tc y se advierte si el
 *   Qp máximo de las tres supera en más de un 5 % al de D = Tc (por Tr).
 * Decisión 35: Δt por convergencia. Δt0 = 0,133·Tc (cota de NEH-630 cap. 16) ajustado hacia abajo para
 *   que D sea múltiplo de Δt (Δt0 = D / ceil(D / (0,133·Tc))). Se divide a la mitad hasta converger; se
 *   adopta el último Δt calculado y se registra el historial.
 * Decisión 43 (R4-C4-2): el criterio de convergencia es el error estimado por extrapolación de
 *   Richardson ≤ 1 % de Qp100 (no la diferencia entre pasos). Δt mínimo 0,1 min como piso numérico; si
 *   se alcanza sin converger, estado "no_convergido" con el error estimado, y advertencia.
 * Decisión 37: ARC II es el valor de diseño; ARC I y III son sensibilidad.
 * Decisión 39: D fuera del rango de la IDF → en la sensibilidad se extrapola y se marca; en el diseño,
 *   advertencia fuerte (advertenciaDisenoFueraRango). Decisión 40: Δt > 0,133·Tc impuesto → advertencia.
 * Entrada explícita (--duracion-min / --dt): reproduce configuraciones anteriores. D debe ser múltiplo
 *   de Δt (error; el hietograma no se estira). Si solo se da Δt, D = Tc redondeada al múltiplo
 *   superior de Δt (C4). Si solo se da D, Δt por convergencia sobre esa D.
 *
 * Sin valores ocultos: las constantes de abajo se copian en tormenta_diseno.json.
 */

const FACTOR_DT_TC = 0.133;            // NEH-630 cap. 16, ec. 16A-13: Δt ≤ 0,133·Tc
const UMBRAL_CONVERGENCIA = 0.01;      // decisión 43: error estimado por Richardson ≤ 1 % de Qp100
const DT_MINIMO_MIN = 0.1;             // decisión 43: piso numérico del refinamiento (min)
const P_MAX_RICHARDSON = 2;            // orden máximo supuesto en la extrapolación (declarado en la salida)
const FACTORES_SENS_D = [0.5, 1, 2];   // decisión 34
const UMBRAL_SENS_D = 0.05;            // decisión 34: 5 %
const TR_CONVERGENCIA = 100;
const TOL_MULTIPLO = 1e-9;

class TormentaError extends Error {
  constructor(mensaje) { super(mensaje); this.name = 'TormentaError'; }
}

function numeroPositivo(valor, nombre) {
  if (valor === null || valor === undefined) return null;
  const s = String(valor).trim();
  const n = Number(s);
  if (s === '' || !Number.isFinite(n) || n <= 0) {
    throw new TormentaError(`${nombre} debe ser un número positivo (min); se recibió "${valor}"`);
  }
  return n;
}

/** ¿D es múltiplo entero de Δt (con tolerancia relativa)? */
function esMultiplo(dMin, dtMin) {
  const k = dMin / dtMin;
  return Math.abs(k - Math.round(k)) <= TOL_MULTIPLO * Math.max(1, k) && Math.round(k) >= 1;
}

/** Δt0 = D / ceil(D / (0,133·Tc)): el mayor Δt ≤ 0,133·Tc con D múltiplo de Δt. */
function dtInicial(dMin, tcMin) {
  const cota = FACTOR_DT_TC * tcMin;
  const n = Math.max(1, Math.ceil(dMin / cota - TOL_MULTIPLO));
  return { dt0: dMin / n, n, cota };
}

/** D redondeada al múltiplo superior de Δt (C4). */
function redondearAMultiplo(dMin, dtMin) {
  return Math.max(1, Math.ceil(dMin / dtMin - TOL_MULTIPLO)) * dtMin;
}

/** Cambio relativo simétrico entre dos Qp (0 si ambos son 0). */
function cambioRelativo(qAnt, qNuevo) {
  const den = Math.max(Math.abs(qAnt), Math.abs(qNuevo));
  return den === 0 ? 0 : Math.abs(qNuevo - qAnt) / den;
}

/**
 * Error de discretización estimado por extrapolación de Richardson (decisión 43) a partir de tres
 * valores sucesivos con Δt, Δt/2 y Δt/4 (razón de refinamiento r = 2).
 *   d1 = q1 − q0, d2 = q2 − q1; orden observado p = log2(d1/d2) (solo si d1 y d2 tienen el mismo signo
 *   y |d2| < |d1|: convergencia monótona). p efectivo = mín(p, P_MAX_RICHARDSON) (no se supone un orden
 *   mayor que el de la discretización). Límite extrapolado q∞ = q2 + d2/(2^p − 1); error estimado de q2
 *   E = |d2|/(2^p − 1); relativo E/|q∞|.
 * Sin orden determinable (oscilación, divergencia o d1 = 0 ≠ d2) no hay estimación válida: el paso no
 * puede declararse convergido; se informa E con p = 1 como referencia.
 * @returns {{orden_observado:number|null, orden_efectivo:number|null, orden_determinado:boolean,
 *            qp_extrapolado:number|null, error_estimado:number, error_estimado_rel:number}}
 */
function richardson(q0, q1, q2) {
  const d1 = q1 - q0;
  const d2 = q2 - q1;
  if (d2 === 0 && d1 === 0) {
    return { orden_observado: null, orden_efectivo: null, orden_determinado: true, qp_extrapolado: q2, error_estimado: 0, error_estimado_rel: 0 };
  }
  if (d2 === 0) {
    return { orden_observado: Infinity, orden_efectivo: P_MAX_RICHARDSON, orden_determinado: true, qp_extrapolado: q2, error_estimado: 0, error_estimado_rel: 0 };
  }
  const monotona = d1 !== 0 && Math.sign(d1) === Math.sign(d2) && Math.abs(d2) < Math.abs(d1);
  const p = monotona ? Math.log2(d1 / d2) : null;
  const pEf = monotona ? Math.min(p, P_MAX_RICHARDSON) : 1;
  const den = 2 ** pEf - 1;
  const qInf = q2 + d2 / den;
  const err = Math.abs(d2) / den;
  const rel = qInf !== 0 ? err / Math.abs(qInf) : Infinity;
  return {
    orden_observado: p, orden_efectivo: monotona ? pEf : null, orden_determinado: monotona,
    qp_extrapolado: monotona ? qInf : null, error_estimado: err, error_estimado_rel: rel,
  };
}

/**
 * Refinamiento de Δt por mitades con criterio de Richardson (decisiones 35 y 43).
 * Desde el tercer valor, cada paso estima el error de su Qp100 por extrapolación de Richardson con los
 * tres últimos; converge cuando ese error relativo es ≤ 1 % (no la diferencia entre pasos). Δt mínimo
 * 0,1 min (piso numérico): si la siguiente mitad queda por debajo sin converger, estado "no_convergido"
 * con el último error estimado.
 * @param {number} dMin duración (min)
 * @param {number} tcMin Tc (min)
 * @param {(dt:number)=>number} qp100 Qp100 con ese Δt
 * @param {{umbral?:number, dtMinimo?:number}} [op]
 */
function convergerDt(dMin, tcMin, qp100, op = {}) {
  const umbral = op.umbral ?? UMBRAL_CONVERGENCIA;
  const dtMinimo = op.dtMinimo ?? DT_MINIMO_MIN;
  const { dt0, n, cota } = dtInicial(dMin, tcMin);
  const historial = [{ paso: 0, dt_min: dt0, n_bloques: n, qp100_m3s: qp100(dt0), cambio_rel: null, richardson: null }];
  let convergio = false;
  let motivo;
  for (;;) {
    const ult = historial[historial.length - 1];
    const dt = ult.dt_min / 2;
    if (dt < dtMinimo - TOL_MULTIPLO) {
      const r = ult.richardson;
      motivo = `la siguiente mitad (${+dt.toFixed(6)} min) queda por debajo del Δt mínimo ${dtMinimo} min`
        + (r ? `; error estimado (Richardson) ${(100 * r.error_estimado_rel).toFixed(3)} %`
          + `${r.orden_determinado ? '' : ' (orden no determinado)'} > ${100 * umbral} %` : '');
      break;
    }
    const q = qp100(dt);
    const rel = cambioRelativo(ult.qp100_m3s, q);
    const r = historial.length >= 2 ? richardson(historial[historial.length - 2].qp100_m3s, ult.qp100_m3s, q) : null;
    historial.push({ paso: historial.length, dt_min: dt, n_bloques: ult.n_bloques * 2, qp100_m3s: q, cambio_rel: rel, richardson: r });
    if (r && r.orden_determinado && r.error_estimado_rel <= umbral) {
      convergio = true;
      motivo = `error estimado por Richardson ${(100 * r.error_estimado_rel).toFixed(3)} % (≤ ${100 * umbral} %) `
        + `con Δt = ${+dt.toFixed(6)} min (orden observado ${r.orden_observado == null ? '—' : (+r.orden_observado.toFixed(3))})`;
      break;
    }
  }
  const final = historial[historial.length - 1];
  const rf = final.richardson;
  return {
    criterio: 'richardson',
    estado: convergio ? 'convergido' : 'no_convergido',
    dt_final_min: final.dt_min, convergio, motivo, historial,
    error_estimado_rel: rf ? rf.error_estimado_rel : null,
    qp100_extrapolado_m3s: rf ? rf.qp_extrapolado : null,
    dt_inicial_min: dt0, cota_0133_tc_min: cota, umbral_convergencia: umbral, dt_minimo_min: dtMinimo,
    p_max_richardson: P_MAX_RICHARDSON,
  };
}

/**
 * Resuelve D y Δt (decisiones 34 y 35, o entrada explícita).
 * @param {{tcMin:number, duracionMin?:any, dtMin?:any, qp100:(dMin:number, dtMin:number)=>number,
 *          dtMinimo?:number}} p
 */
function resolverTormenta({ tcMin, duracionMin, dtMin, qp100, dtMinimo }) {
  if (!Number.isFinite(tcMin) || tcMin <= 0) throw new TormentaError(`Tc no válido: ${tcMin}`);
  const dUsr = numeroPositivo(duracionMin, '--duracion');
  const dtUsr = numeroPositivo(dtMin, '--dt');
  const advertencias = [];
  let D, dt, duracionOrigen, dtOrigen, convergencia = null;

  if (dUsr != null && dtUsr != null) {
    if (!esMultiplo(dUsr, dtUsr)) {
      throw new TormentaError(`D = ${dUsr} min no es múltiplo de Δt = ${dtUsr} min (C4: D múltiplo de Δt; `
        + 'el hietograma no se estira). Use un Δt que divida a D.');
    }
    D = dUsr; dt = dtUsr; duracionOrigen = 'usuario'; dtOrigen = 'usuario';
  } else if (dtUsr != null) {
    dt = dtUsr; D = redondearAMultiplo(tcMin, dt);
    duracionOrigen = 'tc_redondeada_al_multiplo_de_dt'; dtOrigen = 'usuario';
  } else {
    D = dUsr != null ? dUsr : tcMin;
    duracionOrigen = dUsr != null ? 'usuario' : 'tc';
    convergencia = convergerDt(D, tcMin, (x) => qp100(D, x), { dtMinimo });
    dt = convergencia.dt_final_min; dtOrigen = 'convergencia';
    if (!convergencia.convergio) {
      advertencias.push(`Δt no convergió (no_convergido): ${convergencia.motivo}. Se adopta Δt = ${+dt.toFixed(6)} min; `
        + `Qp100 con error estimado ${convergencia.error_estimado_rel == null ? 'no disponible' : (100 * convergencia.error_estimado_rel).toFixed(3) + ' %'}.`);
    }
  }
  const cota = FACTOR_DT_TC * tcMin;
  const cumpleCota = dt <= cota * (1 + TOL_MULTIPLO);
  if (!cumpleCota) {
    // Decisión 40: con Δt impuesto por el usuario es advertencia, no error.
    advertencias.push(`Δt = ${dt} min supera 0,133·Tc = ${+cota.toFixed(3)} min (NEH-630 cap. 16, ec. 16A-13); `
      + 'advertencia, no error (decisión 40).');
  }
  return {
    duracion_min: D, dt_min: dt, duracion_origen: duracionOrigen, dt_origen: dtOrigen,
    tc_min_usado: tcMin, cota_0133_tc_min: cota, dt_le_0133tc: cumpleCota,
    d_multiplo_de_dt: esMultiplo(D, dt), n_bloques: Math.round(D / dt),
    convergencia, advertencias,
  };
}

/**
 * Sensibilidad de Qp a D = 0,5·Tc, Tc y 2·Tc (decisión 34) con el Δt de diseño.
 * @param {{tcMin:number, dtMin:number, trs:number[], qp:(dMin:number, Tr:number)=>number,
 *          rangoIdfMin?:[number,number]}} p
 */
function sensibilidadDuracion({ tcMin, dtMin, trs, qp, rangoIdfMin }) {
  const escenarios = FACTORES_SENS_D.map((f) => {
    const d = redondearAMultiplo(f * tcMin, dtMin);
    const fuera = fueraRangoIdf(d, rangoIdfMin);
    // Decisión 39: fuera del rango de la IDF se extrapola y el resultado queda marcado.
    return {
      factor: f, duracion_min: d, fuera_rango_idf: fuera,
      resultado: fuera ? 'extrapolado_fuera_rango_idf' : 'dentro_rango_idf',
      qp_m3s: trs.map((Tr) => ({ Tr, Qp_m3s: qp(d, Tr), ...(fuera ? { extrapolado: true } : {}) })),
    };
  });
  const base = escenarios.find((e) => e.factor === 1);
  const porTr = trs.map((Tr, i) => {
    const qTc = base.qp_m3s[i].Qp_m3s;
    const vals = escenarios.map((e) => e.qp_m3s[i].Qp_m3s);
    const qMax = Math.max(...vals);
    const exceso = qTc > 0 ? (qMax - qTc) / qTc : (qMax > 0 ? Infinity : 0);
    return {
      Tr, Qp_tc_m3s: qTc, Qp_max_m3s: qMax,
      factor_max: escenarios[vals.indexOf(qMax)].factor,
      exceso_max_sobre_tc: exceso,
      advertencia: exceso > UMBRAL_SENS_D,
    };
  });
  const advertencias = porTr.filter((r) => r.advertencia).map((r) =>
    `Tr ${r.Tr}: Qp con D = ${r.factor_max}·Tc supera en ${(100 * r.exceso_max_sobre_tc).toFixed(2)} % al de D = Tc (umbral ${100 * UMBRAL_SENS_D} %).`);
  for (const e of escenarios) {
    if (e.fuera_rango_idf) {
      advertencias.push(`D = ${e.factor}·Tc = ${+e.duracion_min.toFixed(3)} min fuera del rango publicado de la IDF `
        + `(${rangoIdfMin[0]}-${rangoIdfMin[1]} min): Qp extrapolado y marcado (decisión 39).`);
    }
  }
  return { factores: FACTORES_SENS_D, umbral: UMBRAL_SENS_D, escenarios, por_tr: porTr, advertencias };
}

/** ¿D (min) fuera del rango publicado de la IDF [mín, máx] (min)? */
function fueraRangoIdf(dMin, rangoIdfMin) {
  return Boolean(rangoIdfMin && Number.isFinite(rangoIdfMin[0]) && (dMin < rangoIdfMin[0] || dMin > rangoIdfMin[1]));
}

/**
 * Decisión 39: D de diseño fuera del rango de duraciones de la IDF → advertencia fuerte (salidas y
 * ContratoCuenca). El cálculo sigue (extrapolación de la curva); no es error.
 * @returns {null | {codigo:string, nivel:string, duracion_min:number, rango_idf_min:number[], mensaje:string}}
 */
function advertenciaDisenoFueraRango(dMin, rangoIdfMin, duracionOrigen) {
  if (!fueraRangoIdf(dMin, rangoIdfMin)) return null;
  return {
    codigo: 'D_DISENO_FUERA_RANGO_IDF', nivel: 'fuerte', decision: 39,
    duracion_min: dMin, duracion_origen: duracionOrigen, rango_idf_min: [rangoIdfMin[0], rangoIdfMin[1]],
    mensaje: `ADVERTENCIA FUERTE (decisión 39): la duración de diseño D = ${+dMin.toFixed(3)} min (${duracionOrigen}) `
      + `está fuera del rango publicado de la curva IDF (${rangoIdfMin[0]}-${rangoIdfMin[1]} min). `
      + 'La intensidad es una extrapolación de la curva: los caudales de diseño dependen de ella.',
  };
}

module.exports = {
  FACTOR_DT_TC, UMBRAL_CONVERGENCIA, DT_MINIMO_MIN, P_MAX_RICHARDSON, FACTORES_SENS_D, UMBRAL_SENS_D, TR_CONVERGENCIA,
  TormentaError, esMultiplo, dtInicial, redondearAMultiplo, cambioRelativo, richardson, convergerDt,
  resolverTormenta, sensibilidadDuracion, fueraRangoIdf, advertenciaDisenoFueraRango,
};
