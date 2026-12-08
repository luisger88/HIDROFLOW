/**
 * distEpmGtAs004.js — Distribución temporal de la lluvia de diseño de EPM GT-AS-004. R4-C4-3, decisión 38.
 *
 * Única implementación de la distribución temporal EPM: la usan el motor (proxy/hf_hydro_cli.cjs, hietograma
 * "tabla", por defecto, y "polinomio", solo explícito) y la app (src/dominio/calcHietograma.ts).
 *
 * Fuente: EPM, Guía Técnica GT-AS-004 "Guía de Diseño de Sistemas de Almacenamiento y Regulación de Aguas
 * Lluvias", Versión 1, Revisión 0 (2026-01-07; «Control de cambios», página 1 del PDF), SHA-256 2da7006c…27b66eb1
 * (el nombre del archivo dice «RevA»; la identidad la fija el SHA-256, no el nombre),
 * numeral 3.3, "Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil", páginas 7 y 8
 * de 19, y Ecuación 2 (polinomio de 5.º grado ajustado a la tabla), página 7.
 * La tabla está transcrita en el dato gobernado 07_TOOLBOX/datos_gobernados/HF_DIST_EPM_GT_AS_004_T4.json
 * (sha256_contenido y SHA-256 del PDF), que genera build_dist_epm_gt_as_004.py leyendo el PDF.
 * TABLA_DIST_EPM es copia literal de su campo `tabla` (T en %, P acumulada en centésimas de %);
 * proxy/dist_gobernado.cjs lo verifica en cada corrida que use la tabla.
 *
 * Interpolación: lineal en T entre filas adyacentes; P(T ≤ 0) = 0 y P(T ≥ 100) = 100.
 */

export const DIST_EPM_ID = 'HF_DIST_EPM_GT_AS_004_T4';
/** sha256_contenido del dato gobernado del que se transcribió TABLA_DIST_EPM. */
export const DIST_EPM_SHA256_CONTENIDO = '7641825225576428e5d14abe78fbd067630065f34d04eec5ae49a692212f428d';
export const DIST_EPM_FUENTE = Object.freeze({
  documento: 'EPM GT-AS-004: Guía de Diseño de Sistemas de Almacenamiento y Regulación de Aguas Lluvias',
  identidad: 'EPM GT-AS-004, Versión 1, Revisión 0 (2026-01-07, Creación), según el cuadro «Control de cambios» '
    + 'de la portada (página 1 del PDF); SHA-256 2da7006cdb192201267e8eec8acbefb3c2b78994fc95a2d8a2006def27b66eb1.',
  observacion_nombre_archivo: 'El nombre del archivo dice «RevA»; la identidad del documento la fija el SHA-256, no el nombre.',
  tabla: 'Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil',
  numeral: '3.3. Distribución temporal de la lluvia',
  paginas: '7 y 8 de 19 (páginas 7 y 8 del PDF)',
  ecuacion_2: 'polinomio de 5.º grado, página 7',
  pdf: 'NORMAS_EPM_GT_AS_004/GT-AS-004GuiaSistemasAlmacenamientoRegulacionAguasLluvias_RevA.pdf',
  pdf_sha256: '2da7006cdb192201267e8eec8acbefb3c2b78994fc95a2d8a2006def27b66eb1',
  interpolacion: 'lineal en T entre filas adyacentes (paso de 5 %); P(T ≤ 0) = 0, P(T ≥ 100) = 100',
  dato_gobernado: '07_TOOLBOX/datos_gobernados/HF_DIST_EPM_GT_AS_004_T4.json',
});

/** [T %, P acumulada en centésimas de %], T ascendente. Copia literal del dato gobernado. */
export const TABLA_DIST_EPM = Object.freeze([
  [0, 0], [5, 1745], [10, 2664], [15, 3574], [20, 4418], [25, 5162], [30, 5739], [35, 6221], [40, 6635],
  [45, 7009], [50, 7357], [55, 7679], [60, 7986], [65, 8270], [70, 8536], [75, 8784], [80, 9011], [85, 9216],
  [90, 9390], [95, 9532], [100, 10000],
].map(f => Object.freeze(f)));

/** Coeficientes de la Ecuación 2 (grado 5…1), como texto, tal como en el PDF y en el dato gobernado. */
export const ECUACION_2 = Object.freeze(['+3.820399E-8', '-1.104784E-5', '+1.278006E-3', '-7.958462E-2', '+3.400981']);

export class DistribucionError extends Error {
  constructor(mensaje) { super(mensaje); this.name = 'DistribucionError'; }
}

/** P acumulada (%) en T (%) por la tabla 4 con interpolación lineal. */
export function porcentajeAcumuladoTabla(tPct) {
  const x = Number(tPct);
  if (!Number.isFinite(x)) throw new DistribucionError(`T no numérico: ${tPct}`);
  const t = TABLA_DIST_EPM;
  if (x <= 0) return 0;
  if (x >= t[t.length - 1][0]) return 100;
  for (let i = 0; i < t.length - 1; i++) {
    const [x0, y0] = t[i];
    const [x1, y1] = t[i + 1];
    if (x === x0) return y0 / 100;
    if (x > x0 && x < x1) return (y0 + (y1 - y0) * (x - x0) / (x1 - x0)) / 100;
  }
  /* c8 ignore next */
  throw new DistribucionError(`T fuera de la tabla: ${tPct}`);
}

/**
 * P acumulada (%) en T (%) por la Ecuación 2 (polinomio). Misma expresión que el antiguo distPolyQ1 del
 * motor (EPM_Q1), sin recorte: en T = 100 da 99,51 %. Solo para --hietograma polinomio y comparaciones.
 */
export function porcentajeAcumuladoPolinomio(T) {
  return 3.820399e-8*T**5 - 1.104784e-5*T**4 + 1.278006e-3*T**3 - 7.958462e-2*T**2 + 3.400981*T;
}

/**
 * Fracciones de P por bloque para n bloques iguales (tabla): f_i = (P(100·i/n) − P(100·(i−1)/n))/100.
 * Suman 1 (P(100) = 100).
 */
export function fraccionesBloque(n) {
  if (!(Number.isInteger(n) && n >= 1)) throw new DistribucionError(`n de bloques debe ser un entero ≥ 1; se recibió ${n}`);
  const acum = Array.from({ length: n + 1 }, (_, i) => porcentajeAcumuladoTabla((100 * i) / n));
  return acum.slice(1).map((p, i) => (p - acum[i]) / 100);
}

/**
 * Diferencia polinomio − tabla (puntos porcentuales) en una malla de T con paso `paso` (%) y en los
 * 21 nodos de la tabla. Devuelve el máximo absoluto y dónde ocurre.
 */
export function compararPolinomioTabla(paso = 0.01) {
  const n = Math.round(100 / paso);
  let malla = { max_abs_pp: 0, t_pct: 0, tabla_pct: 0, polinomio_pct: 0 };
  for (let i = 0; i <= n; i++) {
    const T = (100 * i) / n;
    const pt = porcentajeAcumuladoTabla(T), pp = porcentajeAcumuladoPolinomio(T);
    if (Math.abs(pp - pt) > malla.max_abs_pp) {
      malla = { max_abs_pp: Math.abs(pp - pt), t_pct: T, fraccion_d: T / 100, tabla_pct: pt, polinomio_pct: pp };
    }
  }
  const nodos = TABLA_DIST_EPM.map(([T, c]) => ({ t_pct: T, fraccion_d: T / 100, tabla_pct: c / 100, polinomio_pct: porcentajeAcumuladoPolinomio(T),
    dif_pp: porcentajeAcumuladoPolinomio(T) - c / 100 }));
  const peorNodo = nodos.reduce((a, b) => (Math.abs(b.dif_pp) > Math.abs(a.dif_pp) ? b : a));
  return { paso_malla_pct: paso, malla, peor_nodo: peorNodo, nodos, p_polinomio_en_100: porcentajeAcumuladoPolinomio(100) };
}

/** Registro de la fuente, para las salidas. */
export function fuenteDistribucion() {
  return { id: DIST_EPM_ID, sha256_contenido: DIST_EPM_SHA256_CONTENIDO, ...DIST_EPM_FUENTE };
}
