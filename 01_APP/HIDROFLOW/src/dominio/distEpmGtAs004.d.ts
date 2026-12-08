// Tipos de distEpmGtAs004.js (R4-C4-3, decisión 38).
export declare const DIST_EPM_ID: string;
export declare const DIST_EPM_SHA256_CONTENIDO: string;
export declare const DIST_EPM_FUENTE: Readonly<Record<string, string>>;
export declare const TABLA_DIST_EPM: ReadonlyArray<readonly [number, number]>;
export declare const ECUACION_2: ReadonlyArray<string>;
export declare class DistribucionError extends Error {}
export declare function porcentajeAcumuladoTabla(tPct: number): number;
export declare function porcentajeAcumuladoPolinomio(T: number): number;
export declare function fraccionesBloque(n: number): number[];
export declare function compararPolinomioTabla(paso?: number): {
  paso_malla_pct: number;
  malla: { max_abs_pp: number; t_pct: number; fraccion_d: number; tabla_pct: number; polinomio_pct: number };
  peor_nodo: { t_pct: number; fraccion_d: number; tabla_pct: number; polinomio_pct: number; dif_pp: number };
  nodos: Array<{ t_pct: number; fraccion_d: number; tabla_pct: number; polinomio_pct: number; dif_pp: number }>;
  p_polinomio_en_100: number;
};
export declare function fuenteDistribucion(): Record<string, string>;
