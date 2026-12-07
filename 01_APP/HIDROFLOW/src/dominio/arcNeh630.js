/**
 * arcNeh630.js — Conversión del CN por condición de escorrentía antecedente (ARC). R4-C4-1, decisión 33.
 *
 * Única implementación de la conversión ARC II → ARC I / ARC III, usada por el motor
 * (src/services/hidroEngine.js → hf_hydro_cli.cjs) y por la app (src/dominio/scsCn.ts).
 *
 * Fuente única: NEH-630 (USDA-NRCS), capítulo 10 "Estimation of Direct Runoff from Storm Rainfall"
 * (210-VI-NEH, julio 2004), tabla 10-1, columnas 1-3, página impresa 10-6 (página 12 del PDF).
 * La tabla está transcrita en el dato gobernado 07_TOOLBOX/datos_gobernados/HF_ARC_NEH630_T10_1.json
 * (con sha256_contenido y SHA-256 del PDF), que genera build_arc_neh630.py leyendo el PDF.
 * TABLA_ARC_NEH630 es copia literal de su campo `tabla`: hf_hydro_cli.cjs y proxy/tests lo verifican
 * en cada corrida/prueba (misma tabla y mismo sha256_contenido), así que no puede divergir en silencio.
 *
 * Regla: interpolación lineal en CN II entre filas adyacentes; en una fila tabulada, el valor de la
 * tabla. ARC II no se convierte (devuelve el CN de entrada sin cambio). CN fuera de [0, 100] → error.
 * Sustituye a las dos conversiones anteriores (Chow et al. 1988 con el signo del denominador invertido
 * en ARC I, en hidroEngine.js, y las ecuaciones aproximadas de Hawkins et al. 1985, en scsCn.ts).
 */

export const ARC_NEH630_ID = 'HF_ARC_NEH630_T10_1';
/** sha256_contenido del dato gobernado del que se transcribió TABLA_ARC_NEH630. */
export const ARC_NEH630_SHA256_CONTENIDO = '29f5fa334ce20d7845fa3ab79a66e0a0cc4b01469ef252bed8f8b659679a44c4';
export const ARC_NEH630_FUENTE = Object.freeze({
  documento: 'USDA-NRCS NEH Part 630 Hydrology, Chapter 10: Estimation of Direct Runoff from Storm Rainfall',
  edicion: '210-VI-NEH, July 2004',
  tabla: 'Table 10-1 (columnas 1-3)',
  pagina_impresa: '10-6',
  pagina_pdf: 12,
  pdf: 'NORMAS_NRCS_NEH630/NEH630_cap10_7300.pdf',
  pdf_sha256: 'e12fd20d3c813dc8f8150ab92a7f31c20bab8623a51818500300ffb6392fda21',
  interpolacion: 'lineal en CN II entre filas adyacentes',
  dato_gobernado: '07_TOOLBOX/datos_gobernados/HF_ARC_NEH630_T10_1.json',
});

/** [CN ARC II, CN ARC I, CN ARC III], CN II ascendente. Copia literal del dato gobernado. */
export const TABLA_ARC_NEH630 = Object.freeze([
  [0, 0, 0], [5, 2, 13], [10, 4, 22], [15, 6, 30], [20, 9, 37], [25, 12, 43], [30, 15, 50], [31, 16, 51],
  [32, 16, 52], [33, 17, 53], [34, 18, 54], [35, 18, 55], [36, 19, 56], [37, 20, 57], [38, 21, 58], [39, 21, 59],
  [40, 22, 60], [41, 23, 61], [42, 24, 62], [43, 25, 63], [44, 25, 64], [45, 26, 65], [46, 27, 66], [47, 28, 67],
  [48, 29, 68], [49, 30, 69], [50, 31, 70], [51, 31, 70], [52, 32, 71], [53, 33, 72], [54, 34, 73], [55, 35, 74],
  [56, 36, 75], [57, 37, 75], [58, 38, 76], [59, 39, 77], [60, 40, 78], [61, 41, 78], [62, 42, 79], [63, 43, 80],
  [64, 44, 81], [65, 45, 82], [66, 46, 82], [67, 47, 83], [68, 48, 84], [69, 50, 84], [70, 51, 85], [71, 52, 86],
  [72, 53, 86], [73, 54, 87], [74, 55, 88], [75, 57, 88], [76, 58, 89], [77, 59, 89], [78, 60, 90], [79, 62, 91],
  [80, 63, 91], [81, 64, 92], [82, 66, 92], [83, 67, 93], [84, 68, 93], [85, 70, 94], [86, 72, 94], [87, 73, 95],
  [88, 75, 95], [89, 76, 96], [90, 78, 96], [91, 80, 97], [92, 81, 97], [93, 83, 98], [94, 85, 98], [95, 87, 98],
  [96, 89, 99], [97, 91, 99], [98, 94, 99], [99, 97, 100], [100, 100, 100],
].map(f => Object.freeze(f)));

export class ARCError extends Error {
  constructor(mensaje) { super(mensaje); this.name = 'ARCError'; }
}

const COLUMNA = { I: 1, III: 2 };

/**
 * CN para la ARC pedida a partir del CN en ARC II.
 * @param {number} cnII CN en ARC II (0-100)
 * @param {'I'|'II'|'III'} arc
 * @returns {number} CN convertido (ARC II: el mismo valor de entrada)
 */
export function convertirCNPorARC(cnII, arc) {
  if (arc !== 'I' && arc !== 'II' && arc !== 'III') {
    throw new ARCError(`ARC inválida: ${arc} (permitido I | II | III)`);
  }
  const cn = Number(cnII);
  if (typeof cnII === 'boolean' || cnII === null || cnII === '' || !Number.isFinite(cn)) {
    throw new ARCError(`CN II no numérico: ${cnII}`);
  }
  if (cn < 0 || cn > 100) throw new ARCError(`CN II ${cn} fuera del dominio de la tabla 10-1 (0-100)`);
  if (arc === 'II') return cnII;
  const col = COLUMNA[arc];
  const t = TABLA_ARC_NEH630;
  for (let i = 0; i < t.length - 1; i++) {
    const [x0] = t[i];
    const [x1] = t[i + 1];
    if (cn === x0) return t[i][col];
    if (cn > x0 && cn < x1) return t[i][col] + (t[i + 1][col] - t[i][col]) * (cn - x0) / (x1 - x0);
  }
  return t[t.length - 1][col]; // cn === 100
}

/** Registro de la fuente de la conversión, para las salidas. */
export function fuenteConversionARC() {
  return { id: ARC_NEH630_ID, sha256_contenido: ARC_NEH630_SHA256_CONTENIDO, ...ARC_NEH630_FUENTE };
}
