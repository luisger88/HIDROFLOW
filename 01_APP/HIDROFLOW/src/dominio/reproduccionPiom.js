/**
 * reproduccionPiom.js — opciones de REPRODUCCIÓN de la corrida 3 del PIOM La Iguaná (R4-C3-8, decisión 47).
 *
 * Nada de este módulo es un valor por defecto del motor de diseño (hf_hydro_cli.cjs no lo importa): la tormenta
 * de Chicago y la pérdida inicial explícita existen solo para reproducir o atribuir.
 *
 *  - Tormenta de Chicago (Keifer y Chu, 1957; Chow, Maidment y Mays, 1994 §14.4): curva masa con la propiedad
 *    de que la lluvia en cualquier ventana de duración τ alrededor del pico (r·τ antes, (1−r)·τ después) es
 *    τ·i(τ) de la IDF. M(t) = r·F(D) − r·F((tp − t)/r) antes del pico y r·F(D) + (1−r)·F((t − tp)/(1−r))
 *    después, con F(τ) = τ·i(τ) y tp = r·D. El PIOM no publica r: es una entrada obligatoria.
 *  - Bloques del hietograma (Δt de bloque, p. ej. 10 min) repartidos uniformemente en el Δt de cálculo.
 *  - Pérdidas SCS-CN con pérdida inicial explícita (HEC-HMS "initial abstraction"): Pe = (P−Ia)²/(P−Ia+S),
 *    S = 25400/CN − 254. Con iaMm = null, Ia = 0,2·S (la del motor).
 *  - HU adimensional SCS de NEH-630 cap. 16 (huNeh630.js, tlag = 0,6·Tc), convolución por subcuenca.
 *  - Tránsito Lag (traslación pura con interpolación lineal) y suma en las confluencias.
 */
import { construirHUNeh630 } from './huNeh630.js';

export class ReproduccionError extends Error {
  constructor(m) { super(m); this.name = 'ReproduccionError'; }
}

const positivo = (v, n) => {
  if (!(Number.isFinite(v) && v > 0)) throw new ReproduccionError(`${n} debe ser un número positivo; se recibió ${v}`);
};

/** Intensidad (mm/h) de una curva i = k/(c + D_h)^n por Tr; Tr fuera de tabla: interpolación log-log. */
export function intensidadIdf(params, dMin, Tr) {
  const dH = dMin / 60;
  const f = ({ k, n, c }) => k / Math.pow(c + dH, n);
  if (params[String(Tr)]) return f(params[String(Tr)]);
  const keys = Object.keys(params).map(Number).sort((a, b) => a - b);
  const lo = keys.filter(t => t <= Tr).pop() ?? keys[0];
  const hi = keys.find(t => t >= Tr) ?? keys[keys.length - 1];
  if (lo === hi) return f(params[String(lo)]);
  const i1 = f(params[String(lo)]), i2 = f(params[String(hi)]);
  return i1 * Math.pow(i2 / i1, (Math.log(Tr) - Math.log(lo)) / (Math.log(hi) - Math.log(lo)));
}

/** Curva masa de Chicago M(t) (mm), t en min desde el inicio. */
export function masaChicago(params, Tr, durMin, r) {
  positivo(durMin, 'D');
  if (!(r > 0 && r < 1)) throw new ReproduccionError(`r (posición del pico) debe estar en (0, 1); se recibió ${r}`);
  const F = (tau) => (tau <= 0 ? 0 : (tau / 60) * intensidadIdf(params, tau, Tr));
  const tp = r * durMin;
  const Mp = r * F(durMin);
  return (t) => {
    if (t <= 0) return 0;
    if (t >= durMin) return F(durMin);
    return t <= tp ? Mp - r * F((tp - t) / r) : Mp + (1 - r) * F((t - tp) / (1 - r));
  };
}

/** Bloques (mm) de una curva masa M en n = D/Δt bloques, multiplicados por el ARF. */
export function bloquesDesdeMasa(M, durMin, dtBloqueMin, arf = 1) {
  positivo(dtBloqueMin, 'Δt de bloque');
  positivo(arf, 'ARF');
  const n = Math.round(durMin / dtBloqueMin);
  if (Math.abs(n * dtBloqueMin - durMin) > 1e-9 * durMin) {
    throw new ReproduccionError(`D = ${durMin} min no es múltiplo del Δt de bloque ${dtBloqueMin} min`);
  }
  return Array.from({ length: n }, (_, i) => arf * (M((i + 1) * dtBloqueMin) - M(i * dtBloqueMin)));
}

export function hietogramaChicago({ params, Tr, durMin, dtBloqueMin, r, arf = 1 }) {
  return bloquesDesdeMasa(masaChicago(params, Tr, durMin, r), durMin, dtBloqueMin, arf);
}

/** Hietograma GT-AS-004 tabla 4 (pAcumPct de distEpmGtAs004.js) con P = i(D)·D. */
export function hietogramaPorcentaje({ params, Tr, durMin, dtBloqueMin, pAcumPct, arf = 1 }) {
  const P = (durMin / 60) * intensidadIdf(params, durMin, Tr);
  return bloquesDesdeMasa((t) => P * pAcumPct(Math.min(100, (100 * t) / durMin)) / 100, durMin, dtBloqueMin, arf);
}

/** Reparte cada bloque uniformemente en pasos de Δt de cálculo. */
export function refinar(bloques, dtBloqueMin, dtCalcMin) {
  const m = Math.round(dtBloqueMin / dtCalcMin);
  if (Math.abs(m * dtCalcMin - dtBloqueMin) > 1e-9 * dtBloqueMin) {
    throw new ReproduccionError(`Δt de bloque ${dtBloqueMin} no es múltiplo del Δt de cálculo ${dtCalcMin}`);
  }
  return bloques.flatMap(b => Array(m).fill(b / m));
}

/** Pérdidas SCS-CN sobre incrementos de lluvia; iaMm = null → Ia = 0,2·S. Devuelve incrementos de Pe. */
export function perdidasScs(incrementos, cn, iaMm = null) {
  if (!(cn > 0 && cn <= 100)) throw new ReproduccionError(`CN no válido: ${cn}`);
  const S = 25400 / cn - 254;
  const ia = iaMm == null ? 0.2 * S : iaMm;
  if (!(ia >= 0)) throw new ReproduccionError(`Ia no válida: ${iaMm}`);
  let P = 0;
  let PePrev = 0;
  return incrementos.map((dp) => {
    P += dp;
    const Pe = P > ia ? (P - ia) ** 2 / (P - ia + S) : 0;
    const d = Pe - PePrev;
    PePrev = Pe;
    return d;
  });
}

export function convolucion(pe, uh) {
  const out = new Array(pe.length + uh.length - 1).fill(0);
  for (let j = 0; j < pe.length; j++) {
    if (pe[j] === 0) continue;
    for (let k = 0; k < uh.length; k++) out[j + k] += pe[j] * uh[k];
  }
  return out;
}

/** Hidrograma (m³/s, paso dtMin) de una subcuenca: SCS-CN (Ia explícita u opcional) + HU NEH-630. */
export function hidrogramaSubcuenca({ areaKm2, tcH, cn, iaMm = null, incrementos, dtMin }) {
  positivo(areaKm2, 'área');
  positivo(tcH, 'Tc');
  const hu = construirHUNeh630(areaKm2, tcH, dtMin);
  return convolucion(perdidasScs(incrementos, cn, iaMm), hu.uh);
}

/** Tránsito Lag: Q_out(t) = Q_in(t − lag), con interpolación lineal entre pasos. */
export function retardar(serie, lagMin, dtMin) {
  if (!(lagMin >= 0)) throw new ReproduccionError(`lag no válido: ${lagMin}`);
  if (lagMin === 0) return serie.slice();
  const s = lagMin / dtMin;
  const k = Math.floor(s);
  const f = s - k;
  const out = new Array(serie.length + k + 1).fill(0);
  for (let i = 0; i < out.length; i++) {
    const a = i - k, b = i - k - 1;
    const qa = a >= 0 && a < serie.length ? serie[a] : 0;
    const qb = b >= 0 && b < serie.length ? serie[b] : 0;
    out[i] = (1 - f) * qa + f * qb;
  }
  return out;
}

export function sumar(...series) {
  const n = Math.max(...series.map(s => s.length));
  return Array.from({ length: n }, (_, i) => series.reduce((a, s) => a + (s[i] || 0), 0));
}

/**
 * Modelo semidistribuido: grupos = [{ lagMin, miembros: [{areaKm2, tcH, cn, iaMm}] }]; los miembros se suman en
 * la confluencia del grupo y el grupo se transita con su lag hasta la salida; `directos` llegan a la salida sin
 * tránsito (p. ej. la intercuenca residual). Devuelve la serie de salida y su pico.
 */
export function simularArbol({ grupos = [], directos = [], incrementos, dtMin }) {
  const sal = [];
  for (const g of grupos) {
    const conf = sumar(...g.miembros.map(m => hidrogramaSubcuenca({ ...m, incrementos, dtMin })));
    sal.push(retardar(conf, g.lagMin || 0, dtMin));
  }
  for (const m of directos) sal.push(hidrogramaSubcuenca({ ...m, incrementos, dtMin }));
  const Q = sumar(...sal);
  const qp = Math.max(...Q);
  return { Q, qp, tPicoMin: Q.indexOf(qp) * dtMin };
}

/** Kirpich (1940): Tc (min) = 0,0195·L^0,77·S^−0,385, L en m y S = ΔH/L. */
export function tcKirpichMin(longitudKm, desnivelM) {
  positivo(longitudKm, 'L');
  positivo(desnivelM, 'ΔH');
  const L = longitudKm * 1000;
  return 0.0195 * Math.pow(L, 0.77) * Math.pow(desnivelM / L, -0.385);
}
