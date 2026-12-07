// Tipos de arcNeh630.js (R4-C4-1, decisión 33).
export type ARC = "I" | "II" | "III";
export declare const ARC_NEH630_ID: string;
export declare const ARC_NEH630_SHA256_CONTENIDO: string;
export declare const ARC_NEH630_FUENTE: Readonly<Record<string, string | number>>;
export declare const TABLA_ARC_NEH630: ReadonlyArray<readonly [number, number, number]>;
export declare class ARCError extends Error {}
export declare function convertirCNPorARC(cnII: number, arc: ARC): number;
export declare function fuenteConversionARC(): Record<string, string | number>;
