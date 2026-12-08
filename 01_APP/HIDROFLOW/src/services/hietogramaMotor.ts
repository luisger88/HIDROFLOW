// src/services/hietogramaMotor.ts
// Curva adimensional acumulada (0..100 %) por tiempo (%)

import { TABLA_DIST_EPM } from "../dominio/distEpmGtAs004.js";

// EPM · Primer Cuartil (acumulada 0..100 %, T = 0, 5, …, 100 %). R4-C4-3 (decisión 38): ya no es una copia;
// se deriva de la tabla 4 de GT-AS-004 del módulo único src/dominio/distEpmGtAs004.js (dato gobernado
// HF_DIST_EPM_GT_AS_004_T4).
export const EPM_Q1_CUM: number[] = TABLA_DIST_EPM.map(([, c]) => c / 100);

// Huff (genéricas) por cuartil
export const HUFF_Q1_CUM = [0, 5, 12, 20, 30, 41, 53, 66, 79, 90, 100];
export const HUFF_Q2_CUM = [0, 3, 8, 15, 24, 36, 50, 66, 82, 92, 100];
export const HUFF_Q3_CUM = [0, 2, 6, 12, 20, 32, 48, 66, 84, 94, 100];
export const HUFF_Q4_CUM = [0, 1, 4, 9, 16, 28, 44, 64, 84, 95, 100];