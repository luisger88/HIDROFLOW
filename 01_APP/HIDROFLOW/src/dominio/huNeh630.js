/**
 * huNeh630.js — Hidrograma unitario adimensional curvilíneo de NEH-630 cap. 16. R4-C4-2, decisión 36.
 *
 * Única implementación del HU por defecto del motor (proxy/hf_hydro_cli.cjs). El HU anterior (forma
 * analítica (t/tp)^2,208 / exp(−1,3·(t/tp − 1)), recortado a ceil(2,67·tp/Δt) + 12 ordenadas) sigue en
 * hf_hydro_cli.cjs solo con --hu legado.
 *
 * Fuente: NEH-630 (USDA-NRCS), capítulo 16 "Hydrographs" (210-VI-NEH, marzo 2007):
 *   - Tabla 16-1 (t/Tp, q/qp, Qa/Q), página impresa 16-4 (página 12 del PDF).
 *   - Ec. 16A-5/16A-6: qp = K·645,33·A·Q/Tp = 484·A·Q/Tp (K = 0,75), página 16A-2 (PDF 34).
 *   - Ec. 16A-7: Tp = ΔD/2 + L; ec. 16A-9: L = 0,6·Tc (página 16A-2).
 *   - Ec. 16A-13: ΔD = 0,133·Tc; ΔD no mayor que 0,25·Tp (página 16A-3, PDF 35).
 * La tabla está transcrita en el dato gobernado 07_TOOLBOX/datos_gobernados/HF_HU_NEH630_T16_1.json
 * (sha256_contenido y SHA-256 del PDF), que genera build_hu_neh630.py leyendo el PDF. TABLA_HU_NEH630 es
 * copia literal de su campo `tabla` (milésimas); proxy/hu_gobernado.cjs lo verifica en cada corrida.
 *
 * Construcción: q(t) = qp·(q/qp)(t/Tp) con interpolación lineal en t/Tp entre filas; q = 0 para
 * t/Tp ≥ 5. qp en m³/s por mm = (484/645,33)·A[km²]·1000/(3600·Tp[h]). Las ordenadas discretas se
 * escalan para que el volumen sea 1 mm sobre A (conservación de masa); el factor se devuelve.
 */

export const HU_NEH630_ID = 'HF_HU_NEH630_T16_1';
/** sha256_contenido del dato gobernado del que se transcribió TABLA_HU_NEH630. */
export const HU_NEH630_SHA256_CONTENIDO = 'ecc64b2ed2a551ce12711162cff9de7f95117835a3de259b7bffacb986e5f5fb';
export const HU_NEH630_FUENTE = Object.freeze({
  documento: 'USDA-NRCS NEH Part 630 Hydrology, Chapter 16: Hydrographs',
  edicion: '210-VI-NEH, March 2007',
  tabla: 'Table 16-1 (t/Tp, q/qp, Qa/Q)',
  pagina_impresa: '16-4',
  pagina_pdf: 12,
  pdf: 'NORMAS_NRCS_NEH630/NEH630_cap16_Hydrographs.pdf',
  pdf_sha256: '315d67fd890d0b9213b925e3bb087fa4e87ccd2d9c90ab42f55be43b3bab7fc8',
  factor_pico: 'ec. 16A-6: qp = 484·A·Q/Tp (K = 484/645,33 = 0,75), página 16A-2 (PDF 34)',
  tiempo_al_pico: 'ec. 16A-7 y 16A-9: Tp = ΔD/2 + 0,6·Tc, página 16A-2 (PDF 34)',
  intervalo: 'ec. 16A-13: ΔD = 0,133·Tc; ΔD ≤ 0,25·Tp, página 16A-3 (PDF 35)',
  interpolacion: 'lineal en t/Tp entre filas adyacentes; q = 0 para t/Tp ≥ 5',
  normalizacion: 'volumen discreto escalado a 1 mm sobre A',
  dato_gobernado: '07_TOOLBOX/datos_gobernados/HF_HU_NEH630_T16_1.json',
});

/** Constantes del documento (ec. 16A-5/16A-6, 16A-9 y 16A-13). */
export const PRF_NEH630 = 484;
export const FACTOR_CONVERSION_645_33 = 645.33;
export const LAG_SOBRE_TC = 0.6;
export const DD_MAX_SOBRE_TP = 0.25;

/** [t/Tp, q/qp, Qa/Q] en milésimas, t/Tp ascendente. Copia literal del dato gobernado. */
export const TABLA_HU_NEH630 = Object.freeze([
  [0, 0, 0], [100, 30, 1], [200, 100, 6], [300, 190, 17], [400, 310, 35], [500, 470, 65], [600, 660, 107],
  [700, 820, 163], [800, 930, 228], [900, 990, 300], [1000, 1000, 375], [1100, 990, 450], [1200, 930, 522],
  [1300, 860, 589], [1400, 780, 650], [1500, 680, 705], [1600, 560, 751], [1700, 460, 790], [1800, 390, 822],
  [1900, 330, 849], [2000, 280, 871], [2200, 207, 908], [2400, 147, 934], [2600, 107, 953], [2800, 77, 967],
  [3000, 55, 977], [3200, 40, 984], [3400, 29, 989], [3600, 21, 993], [3800, 15, 995], [4000, 11, 997],
  [4500, 5, 999], [5000, 0, 1000],
].map(f => Object.freeze(f)));

export class HUError extends Error {
  constructor(mensaje) { super(mensaje); this.name = 'HUError'; }
}

/** q/qp para t/Tp (interpolación lineal; 0 fuera de [0, 5]). */
export function ordenadaAdimensional(tTp) {
  const x = Number(tTp) * 1000;
  if (!Number.isFinite(x)) throw new HUError(`t/Tp no numérico: ${tTp}`);
  const t = TABLA_HU_NEH630;
  if (x <= 0 || x >= t[t.length - 1][0]) return 0;
  for (let i = 0; i < t.length - 1; i++) {
    const [x0, y0] = t[i];
    const [x1, y1] = t[i + 1];
    if (x === x0) return y0 / 1000;
    if (x > x0 && x < x1) return (y0 + (y1 - y0) * (x - x0) / (x1 - x0)) / 1000;
  }
  return 0;
}

/** Tp (h) = Δt/2 + 0,6·Tc (ec. 16A-7 y 16A-9). */
export function tiempoAlPicoH(tcH, dtMin) {
  return 0.5 * (dtMin / 60) + LAG_SOBRE_TC * tcH;
}

/** qp (m³/s por mm) = (484/645,33)·A·1000/(3600·Tp) (ec. 16A-6 en SI). */
export function caudalPicoUnitario(areaKm2, tpH) {
  return (PRF_NEH630 / FACTOR_CONVERSION_645_33) * areaKm2 * 1000 / (3600 * tpH);
}

/**
 * HU de NEH-630 cap. 16 para la cuenca, a paso Δt.
 * @param {number} areaKm2
 * @param {number} tcH Tc (h)
 * @param {number} dtMin Δt (min) = ΔD
 * @returns {{tp:number, qp:number, qpTeorico:number, uh:number[], factorNormalizacion:number,
 *            dtSobreTp:number, metadata:object}}
 */
export function construirHUNeh630(areaKm2, tcH, dtMin) {
  for (const [v, n] of [[areaKm2, 'área'], [tcH, 'Tc'], [dtMin, 'Δt']]) {
    if (!(Number.isFinite(v) && v > 0)) throw new HUError(`${n} debe ser un número positivo; se recibió ${v}`);
  }
  const dh = dtMin / 60;
  const tp = tiempoAlPicoH(tcH, dtMin);
  const qpTeorico = caudalPicoUnitario(areaKm2, tp);
  const tbH = (TABLA_HU_NEH630[TABLA_HU_NEH630.length - 1][0] / 1000) * tp;
  const n = Math.ceil(tbH / dh - 1e-9) + 1;            // t = 0 … ≥ 5·Tp
  const crudo = Array.from({ length: n }, (_, i) => qpTeorico * ordenadaAdimensional((i * dh) / tp));
  const volObj = areaKm2 * 1000;                        // m³ de 1 mm sobre A
  const volCrudo = crudo.reduce((s, q) => s + q * dtMin * 60, 0);
  if (!(volCrudo > 0)) throw new HUError(`HU sin volumen (Δt = ${dtMin} min, Tp = ${tp} h)`);
  const factor = volObj / volCrudo;
  const uh = crudo.map(q => q * factor);
  return {
    tp, qp: Math.max(...uh), qpTeorico, uh, factorNormalizacion: factor, dtSobreTp: dh / tp,
    metadata: { nombre: 'SCS_NEH630_T16_1' },
  };
}

/** Registro de la fuente del HU, para las salidas. */
export function fuenteHU() {
  return { id: HU_NEH630_ID, sha256_contenido: HU_NEH630_SHA256_CONTENIDO, ...HU_NEH630_FUENTE };
}
