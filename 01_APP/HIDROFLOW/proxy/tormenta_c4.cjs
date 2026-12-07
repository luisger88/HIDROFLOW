/**
 * tormenta_c4.cjs — Duración D y paso Δt de la tormenta de diseño (R4-C4-1, decisiones 34, 35 y 37).
 *
 * Decisión 34: D = Tc. Siempre se reporta la sensibilidad a D = 0,5·Tc, Tc y 2·Tc y se advierte si el
 *   Qp máximo de las tres supera en más de un 5 % al de D = Tc (por Tr).
 * Decisión 35: Δt por convergencia. Δt0 = 0,133·Tc (cota de NEH-630 cap. 16) ajustado hacia abajo para
 *   que D sea múltiplo de Δt (Δt0 = D / ceil(D / (0,133·Tc))). Se divide a la mitad mientras Qp100 cambie
 *   más de un 1 % entre pasos sucesivos; se adopta el último Δt calculado y se registra el historial.
 *   Si la siguiente mitad quedaría por debajo del Δt mínimo declarado, se detiene sin converger
 *   (convergio = false) y se advierte.
 * Decisión 37: ARC II es el valor de diseño; ARC I y III son sensibilidad.
 * Entrada explícita (--duracion-min / --dt): reproduce configuraciones anteriores. D debe ser múltiplo
 *   de Δt (error; el hietograma no se estira). Si solo se da Δt, D = Tc redondeada al múltiplo
 *   superior de Δt (C4). Si solo se da D, Δt por convergencia sobre esa D.
 *
 * Sin valores ocultos: las constantes de abajo se copian en tormenta_diseno.json.
 */

const FACTOR_DT_TC = 0.133;            // NEH-630 cap. 16: Δt ≤ 0,133·Tc
const UMBRAL_CONVERGENCIA = 0.01;      // decisión 35: 1 % entre pasos sucesivos de Qp100
const DT_MINIMO_MIN = 0.1;             // piso del refinamiento (min); declarado en la salida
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
 * Refinamiento de Δt por mitades (decisión 35).
 * @param {number} dMin duración (min)
 * @param {number} tcMin Tc (min)
 * @param {(dt:number)=>number} qp100 Qp100 con ese Δt
 * @param {{umbral?:number, dtMinimo?:number}} [op]
 */
function convergerDt(dMin, tcMin, qp100, op = {}) {
  const umbral = op.umbral ?? UMBRAL_CONVERGENCIA;
  const dtMinimo = op.dtMinimo ?? DT_MINIMO_MIN;
  const { dt0, n, cota } = dtInicial(dMin, tcMin);
  const historial = [{ paso: 0, dt_min: dt0, n_bloques: n, qp100_m3s: qp100(dt0), cambio_rel: null }];
  let convergio = false;
  let motivo;
  for (;;) {
    const ult = historial[historial.length - 1];
    const dt = ult.dt_min / 2;
    if (dt < dtMinimo - TOL_MULTIPLO) {
      motivo = `la siguiente mitad (${+dt.toFixed(6)} min) queda por debajo del Δt mínimo ${dtMinimo} min`;
      break;
    }
    const q = qp100(dt);
    const rel = cambioRelativo(ult.qp100_m3s, q);
    historial.push({ paso: historial.length, dt_min: dt, n_bloques: ult.n_bloques * 2, qp100_m3s: q, cambio_rel: rel });
    if (rel <= umbral) {
      convergio = true;
      motivo = `Qp100 cambió ${(100 * rel).toFixed(3)} % (≤ ${100 * umbral} %) al pasar de ${+ult.dt_min.toFixed(6)} a ${+dt.toFixed(6)} min`;
      break;
    }
  }
  const final = historial[historial.length - 1];
  return {
    dt_final_min: final.dt_min, convergio, motivo, historial,
    dt_inicial_min: dt0, cota_0133_tc_min: cota, umbral_convergencia: umbral, dt_minimo_min: dtMinimo,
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
      advertencias.push(`Δt no convergió: ${convergencia.motivo}. Se adopta Δt = ${+dt.toFixed(6)} min.`);
    }
  }
  const cota = FACTOR_DT_TC * tcMin;
  const cumpleCota = dt <= cota * (1 + TOL_MULTIPLO);
  if (!cumpleCota) {
    advertencias.push(`Δt = ${dt} min supera 0,133·Tc = ${+cota.toFixed(3)} min (NEH-630 cap. 16).`);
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
    const fuera = rangoIdfMin && Number.isFinite(rangoIdfMin[0]) ? (d < rangoIdfMin[0] || d > rangoIdfMin[1]) : false;
    return { factor: f, duracion_min: d, fuera_rango_idf: fuera, qp_m3s: trs.map((Tr) => ({ Tr, Qp_m3s: qp(d, Tr) })) };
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
    if (e.fuera_rango_idf) advertencias.push(`D = ${e.factor}·Tc = ${+e.duracion_min.toFixed(3)} min fuera del rango publicado de la IDF: extrapolación.`);
  }
  return { factores: FACTORES_SENS_D, umbral: UMBRAL_SENS_D, escenarios, por_tr: porTr, advertencias };
}

module.exports = {
  FACTOR_DT_TC, UMBRAL_CONVERGENCIA, DT_MINIMO_MIN, FACTORES_SENS_D, UMBRAL_SENS_D, TR_CONVERGENCIA,
  TormentaError, esMultiplo, dtInicial, redondearAMultiplo, cambioRelativo, convergerDt,
  resolverTormenta, sensibilidadDuracion,
};
