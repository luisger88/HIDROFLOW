/**
 * hidroEngine.js
 * Motor hidrológico base de HidroFlow
 *
 * Fase 1 de modularización:
 * - Extrae funciones puras CN / AMC / SCS-CN / Tc desde HidroFlow.jsx.
 * - No contiene componentes React.
 * - No renderiza interfaz.
 * - No depende de estilos ni de Recharts.
 *
 * Regla Senior:
 * HidroFlow.jsx debe visualizar y orquestar.
 * hidroEngine.js debe calcular.
 */

import { convertirCNPorARC, fuenteConversionARC } from "../dominio/arcNeh630.js";

export { convertirCNPorARC, fuenteConversionARC };

// ─────────────────────────────────────────────────────────────
// Constantes SCS-CN
// ─────────────────────────────────────────────────────────────

export const SCS_RETENCION_MM = 25400;
export const SCS_ABSTRACCION_LAMBDA = 0.2;
export const CN_MIN = 30;
export const CN_MAX = 98;

export function limitarNumero(valor, min, max) {
  const n = Number(valor);
  if (!Number.isFinite(n)) return min;
  return Math.max(min, Math.min(max, n));
}

// ─────────────────────────────────────────────────────────────
// CN dinámico / AMC / impermeabilidad
// ─────────────────────────────────────────────────────────────

/**
 * Conversión CNII → CNI (R4-C4-1, decisión 33).
 *
 * Fuente única: NEH-630 cap. 10, tabla 10-1, con interpolación lineal (src/dominio/arcNeh630.js,
 * dato gobernado HF_ARC_NEH630_T10_1). Sustituye a 4,2·CN/(10 + 0,058·CN), que tenía invertido el
 * signo del denominador de Chow et al. (1988) y daba CN I ≈ 24 para CN II 88.
 */
export function cnIIaCNI(cnII) {
  return convertirCNPorARC(cnII, "I");
}

/**
 * Conversión CNII → CNIII (R4-C4-1, decisión 33): NEH-630 cap. 10, tabla 10-1 (arcNeh630.js).
 * Sustituye a 23·CN/(10 + 0,13·CN) (Chow et al. 1988).
 */
export function cnIIaCNIII(cnII) {
  return convertirCNPorARC(cnII, "III");
}

/**
 * Alias temporal por compatibilidad con módulos existentes.
 * Mantener mientras se limpian referencias antiguas.
 */
export function cnII_to_III(cnII) {
  return cnIIaCNIII(cnII);
}

/**
 * CN mixto por urbanización.
 */
export function cnMixto(SI) {
  return 0.12 * SI + 86;
}

/**
 * Mezcla explícita entre superficie permeable e impermeable.
 */
export function mezclaImpermeable(cnPermeable, porcentajeImp, cnImperv = 98) {
  const w = limitarNumero(porcentajeImp, 0, 100) / 100;
  return cnPermeable * (1 - w) + cnImperv * w;
}

/**
 * CN dinámico efectivo.
 *
 * Entradas:
 * - amcActual: "I", "II" o "III"
 * - porcentajeImpermeable: 0 a 100
 * - cnBase: CNII base
 * - origenCN (opcional): ORIGEN_CN_C3 cuando el CN viene de coberturas × HSG (R4-C3-5).
 *
 * R4-C3-5 (doble conteo, diagnóstico §6): con origenCN = ORIGEN_CN_C3 el % impermeable ya está en
 * las filas urbanas de TR-55, así que NO se mezcla con CN 98 (fracción impermeable = 0). Pasar
 * porcentajeImpermeable con un CN de C3 es un error, igual que un cnBase no numérico (sin el 75 por
 * defecto). Sin origenCN el cálculo es el de siempre.
 */
export const ORIGEN_CN_C3 = "c3";

export function calcCNdinamico({ amcActual, porcentajeImpermeable, cnBase, origenCN }) {
  const esC3 = origenCN === ORIGEN_CN_C3;
  if (esC3) {
    if (!Number.isFinite(cnBase)) {
      throw new Error(`calcCNdinamico: CN de C3 no numérico (${cnBase})`);
    }
    if (porcentajeImpermeable !== undefined && porcentajeImpermeable !== null) {
      throw new Error(
        "calcCNdinamico: con CN de C3 no se mezcla con CN 98 (doble conteo, §6); no pase porcentajeImpermeable"
      );
    }
  }
  let cnPermeable_CNII = Number.isFinite(cnBase) ? +cnBase : 75;
  cnPermeable_CNII = limitarNumero(cnPermeable_CNII, CN_MIN, CN_MAX);

  let cnAjustado =
    amcActual === "I"
      ? cnIIaCNI(cnPermeable_CNII)
      : amcActual === "III"
      ? cnIIaCNIII(cnPermeable_CNII)
      : cnPermeable_CNII;

  const cnEfectivo = esC3
    ? cnAjustado
    : mezclaImpermeable(
        cnAjustado,
        porcentajeImpermeable,
        98
      );

  return +limitarNumero(cnEfectivo, CN_MIN, CN_MAX).toFixed(1);
}

/**
 * Deriva condición AMC desde humedad de suelo SIATA.
 *
 * Nota:
 * Se conserva la lógica HidroFlowV5.
 * Luego se puede profesionalizar el texto del informe sin cambiar cálculo.
 */
export function derivarAMCDesdeSIATA(humedadSuelo) {
  const hs = Number.isFinite(humedadSuelo) ? +humedadSuelo : 0.35;

  const amcActual = hs < 0.25 ? "I" : hs > 0.45 ? "III" : "II";

  const informe =
    amcActual === "I"
      ? "El suelo está sequito. Absorbe más agua. Esperamos menos escorrentía."
      : amcActual === "II"
      ? "El suelo está normal. Ni muy seco ni saturado. Comportamiento intermedio."
      : "El suelo está mojadito/saturado. Absorbe menos. Aumenta la escorrentía.";

  const contexto = `HS≈${hs.toFixed(2)} → AMC ${amcActual}`;

  return {
    amcActual,
    amcFuente: "SIATA",
    amcInforme: `${contexto}. ${informe}`
  };
}

// ─────────────────────────────────────────────────────────────
// Retención, abstracción y precipitación efectiva SCS-CN
// ─────────────────────────────────────────────────────────────

export function calcRetencionSCS(CN) {
  const cn = limitarNumero(CN, CN_MIN, CN_MAX);
  const S = SCS_RETENCION_MM / cn - 254;
  const Ia = SCS_ABSTRACCION_LAMBDA * S;

  return {
    CN: +cn.toFixed(3),
    S: +S.toFixed(6),
    Ia: +Ia.toFixed(6),
    lambda: SCS_ABSTRACCION_LAMBDA
  };
}

/**
 * Lluvia efectiva acumulada Pe(t) mediante método SCS-CN.
 *
 * Entrada:
 * - hiet.data con pAcum
 * - CN efectivo
 */
export function calcLluviaEfectiva(hiet, CN) {
  const { S, Ia } = calcRetencionSCS(CN);

  const rows = hiet.data.map((r) => {
    const P = r.pAcum;
    const Pe = P > Ia ? Math.pow(P - Ia, 2) / (P - Ia + S) : 0;

    return {
      ...r,
      Pe: +Pe.toFixed(4),
      PeIncrem: 0,
      S,
      Ia
    };
  });

  for (let i = 1; i < rows.length; i++) {
    rows[i].PeIncrem = +(rows[i].Pe - rows[i - 1].Pe).toFixed(5);
  }

  rows[0].PeIncrem = 0;

  return rows;
}

// ─────────────────────────────────────────────────────────────
// Tiempo de concentración Tc
// ─────────────────────────────────────────────────────────────

/**
 * Calcula los 8 métodos empíricos de Tiempo de Concentración
 * alineados a CATALOGO_TC_OFICIAL_001 (Contrato 260-2022).
 *
 * Insumos (unidades):
 *   - Lcp_div (km), Lcp (km), Área (km²), Sc (m/m), dH (m)
 *
 * Retorna:
 *   [{ m: "Témez (1978)", h: ..., min: ... }, ...]
 *   (Ventura-Heron con h=null: requiere parámetros regionales α, T1)
 */
export function calcTc(p) {
  const L = p.longitud_cauce;                     // Lcp (km)
  const L_div = p.longitud_cauce_hasta_divisoria; // Lcp_div (km)
  const A = p.area;                               // Área (km²)
  const dH = p.cota_max - p.cota_min;             // desnivel de cuenca (m)
  const Sc =
    (p.cota_mayor_cauce - p.cota_menor_cauce) / (L * 1000); // pendiente cauce (m/m)

  const methods = [
    {
      m: "Témez (1978)",
      h: 0.3 * Math.pow(L_div / Math.pow(Sc, 0.25), 0.76)
    },
    {
      m: "California Culverts (1942)",
      h: Math.pow((0.87075 * Math.pow(L_div, 3)) / dH, 0.385)
    },
    {
      m: "Giandotti (1990)",
      h: (4 * Math.sqrt(A) + 1.5 * L) / (0.8 * Math.sqrt(dH))
    },
    {
      m: "SCS-Ranser (1958)",
      h: (0.000325 * Math.pow(L_div * 1000, 0.77)) / Math.pow(Sc, 0.385)
    },
    {
      m: "Johnstone y Cross (1949)",
      h: 0.1773 * Math.pow(L_div / Math.pow(Sc, 0.5), 0.574)
    },
    {
      m: "Ventura-Heron (1978)",
      h: null, // requiere parámetros regionales α y T1 no documentados
      observacion: "Tc = α × T1 × A^0.5; α y T1 pendientes de calibración regional"
    },
    {
      m: "Bransby-Williams",
      h: (0.083 * Math.pow(A, 0.374)) / Math.pow(Sc, 0.254)
    },
    {
      m: "Pérez-Monteagudo (1985)",
      h: 0.066 * Math.pow(L_div / Math.pow(Sc, 0.25), 0.77)
    }
  ];

  return methods.map((r) => ({
    ...r,
    min: Number.isFinite(r.h) ? +(r.h * 60).toFixed(3) : null
  }));
}



/**
 * Estadística básica de Tc.
 * Esta función no decide el Tc adoptado; solo resume.
 */
export function resumirTc(tcList) {
  const validos = (tcList || []).filter((r) => Number.isFinite(r.h) && r.h > 0);

  if (!validos.length) {
    return {
      n: 0,
      promedio_h: null,
      promedio_min: null,
      mediana_min: null,
      min_min: null,
      max_min: null
    };
  }

  const minutos = validos.map((r) => r.min).sort((a, b) => a - b);
  const promedioMin =
    minutos.reduce((s, v) => s + v, 0) / minutos.length;
  const mid = Math.floor(minutos.length / 2);
  const medianaMin =
    minutos.length % 2
      ? minutos[mid]
      : (minutos[mid - 1] + minutos[mid]) / 2;

  return {
    n: validos.length,
    promedio_h: +(promedioMin / 60).toFixed(6),
    promedio_min: +promedioMin.toFixed(3),
    mediana_min: +medianaMin.toFixed(3),
    min_min: +Math.min(...minutos).toFixed(3),
    max_min: +Math.max(...minutos).toFixed(3)
  };
}

export function mapTcResultados(tcArray) {

  const mapa = {};

  (tcArray || []).forEach(item => {

    if (item.h === null || !Number.isFinite(item.min)) {
      return;
    }

    if (item.m.includes('Témez')) {
      mapa.Temez = item.min;
    } else if (item.m.includes('California')) {
      mapa.California = item.min;
    } else if (item.m.includes('Giandotti')) {
      mapa.Giandotti = item.min;
    } else if (item.m.includes('SCS')) {
      mapa.SCS = item.min;
    } else if (item.m.includes('Johnstone')) {
      mapa.Johnstone = item.min;
    } else if (item.m.includes('Bransby')) {
      mapa.BransbyWilliams = item.min;
    } else if (item.m.includes('Pérez')) {
      mapa.Perez = item.min;
    }
  });

  return mapa;
}


// ─────────────────────────────────────────────────────────────
// Resumen técnico consolidado del motor hidrológico
// ─────────────────────────────────────────────────────────────

/**
 * resumenMotorHidrologico(params)
 *
 * Consolida en un solo objeto los principales indicadores que debe leer
 * la interfaz técnica de HidroFlow:
 *
 * - Cuenca activa
 * - IDF adoptada
 * - CN base / CN efectivo
 * - AMC
 * - S e Ia del método SCS-CN
 * - Tiempo de concentración por métodos
 * - Resumen estadístico de Tc
 * - Periodos de retorno activos
 * - Criterio de competencia del Método Racional
 *
 * Regla Senior:
 * Esta función NO renderiza interfaz.
 * Esta función NO modifica params.
 * Esta función NO reemplaza los módulos existentes.
 * Esta función consolida resultados para lectura técnica.
 */
export function resumenMotorHidrologico(params = {}) {
  const geometria = params.geometria || {};
  const relieve = params.relieve || {};
  const hidrologia = params.hidrologia || {};
  const idf = params.idf || {};

  // ------------------------------------------------------------
  // 1. Identificación de cuenca
  // ------------------------------------------------------------
  const nombreCuenca =
    params.nombre_completo ||
    params.nombre_cuenca ||
    params.etiqueta ||
    "Cuenca activa";

  const puntoControl =
    params.punto_control ||
    hidrologia.punto_calculo ||
    "PC";

  const areaKm2 =
    geometria.area_km2 ??
    params.area ??
    null;

  const pendienteMediaPct =
    relieve.pendiente_media_pct ??
    params.pendiente_media ??
    params.pendiente_cuenca ??
    null;

  // ------------------------------------------------------------
  // 2. IDF adoptada
  // ------------------------------------------------------------
  const estacionesIDF =
    Array.isArray(idf.estaciones_influencia) &&
    idf.estaciones_influencia.length > 0
      ? idf.estaciones_influencia.map((e) => ({
          nombre: e.etiqueta || e.nombre || e.id || "Estación IDF",
          peso: Number.isFinite(e.peso_pct)
            ? e.peso_pct / 100
            : Number.isFinite(e.peso)
            ? e.peso
            : 1,
          peso_pct: Number.isFinite(e.peso_pct)
            ? e.peso_pct
            : Number.isFinite(e.peso)
            ? e.peso <= 1
              ? e.peso * 100
              : e.peso
            : 100,
          rol: e.rol || "estacion_idf_adoptada",
          estado: e.estado || "activa"
        }))
      : [
          {
            nombre:
              idf.estacion_label ||
              idf.estacion_nombre ||
              "San Cristóbal",
            peso: Number.isFinite(idf.peso_operativo_pct)
              ? idf.peso_operativo_pct / 100
              : 1,
            peso_pct: Number.isFinite(idf.peso_operativo_pct)
              ? idf.peso_operativo_pct
              : 100,
            rol: "estacion_idf_adoptada",
            estado: idf.estado || "activa"
          }
        ];

  const resumenIDF = {
    metodo_adoptado: idf.metodo_adoptado || "EPM",
    estacion_principal:
      idf.estacion_label ||
      idf.estacion_nombre ||
      estacionesIDF?.[0]?.nombre ||
      "San Cristóbal",
    estaciones: estacionesIDF,
    ponderacion_formal_pendiente: true,
    observacion:
      "La ponderación IDF multies­tación queda pendiente de cálculo formal. Solo deben participar estaciones disponibles y parametrizadas."
  };

  // ------------------------------------------------------------
  // 3. CN base, AMC y CN efectivo
  // ------------------------------------------------------------
  const CNbase =
    hidrologia.CN_base ??
    hidrologia.CN ??
    params.cnBase ??
    params.CN ??
    75;

  const amcActual =
    params.amcActual ||
    hidrologia.amcActual ||
    "II";

  const porcentajeImpermeable =
    Number.isFinite(params.porcentajeImpermeable)
      ? params.porcentajeImpermeable
      : Number.isFinite(hidrologia.porcentajeImpermeable)
      ? hidrologia.porcentajeImpermeable
      : 0;

  const CNefectivo = calcCNdinamico({
    amcActual,
    porcentajeImpermeable,
    cnBase: CNbase
  });

  const retencion = calcRetencionSCS(CNefectivo);

  const resumenCN = {
    CN_base: CNbase,
    CN_condicion_base:
      hidrologia.CN_condicion_base ||
      "CNII",
    CN_efectivo: CNefectivo,
    amc: amcActual,
    porcentaje_impermeable: porcentajeImpermeable,
    S_mm: retencion.S,
    Ia_mm: retencion.Ia,
    lambda: retencion.lambda,
    metodo: "SCS-CN",
    observacion:
      "CN efectivo calculado con ajuste AMC e impermeabilidad cuando existan insumos dinámicos."
  };

  // ------------------------------------------------------------
  // 4. Tiempo de concentración Tc
  // ------------------------------------------------------------
  const paramsTc = {
    area: areaKm2,
    longitud_cauce:
      geometria.longitud_cauce_km ??
      params.longitud_cauce,
    longitud_cauce_hasta_divisoria:
      geometria.longitud_cauce_hasta_divisoria_km ??
      params.longitud_cauce_hasta_divisoria,
    pendiente_cuenca:
      params.pendiente_cuenca ??
      pendienteMediaPct,
    cota_mayor_cauce:
      relieve.cota_mayor_cauce_msnm ??
      relieve.cota_max_msnm ??
      params.cota_mayor_cauce ??
      params.cota_max,
    cota_menor_cauce:
      relieve.cota_menor_cauce_msnm ??
      relieve.cota_min_msnm ??
      params.cota_menor_cauce ??
      params.cota_min,
    cota_max:
      relieve.cota_max_msnm ??
      params.cota_max,
    cota_min:
      relieve.cota_min_msnm ??
      params.cota_min,
    CN: CNefectivo
  };

  let tcMetodos = [];
  let tcResumen = {
    n: 0,
    promedio_h: null,
    promedio_min: null,
    mediana_min: null,
    min_min: null,
    max_min: null
  };

  const tieneInsumosTc =
    Number.isFinite(paramsTc.area) &&
    Number.isFinite(paramsTc.longitud_cauce) &&
    Number.isFinite(paramsTc.pendiente_cuenca) &&
    Number.isFinite(paramsTc.cota_mayor_cauce) &&
    Number.isFinite(paramsTc.cota_menor_cauce) &&
    Number.isFinite(paramsTc.cota_max) &&
    Number.isFinite(paramsTc.cota_min) &&
    Number.isFinite(paramsTc.CN);

  if (tieneInsumosTc) {
    tcMetodos = calcTc(paramsTc).filter(
      (r) =>
        Number.isFinite(r.h) &&
        Number.isFinite(r.min) &&
        r.h > 0 &&
        r.min > 0
    );

    tcResumen = resumirTc(tcMetodos);
  }

  const resumenTc = {
    estado: tieneInsumosTc
      ? "calculado"
      : "insumos_incompletos",
    metodos: tcMetodos,
    resumen: tcResumen,
    tc_sugerido_min:
      tcResumen.mediana_min ??
      tcResumen.promedio_min ??
      null,
    criterio_sugerido:
      "Se reportan métodos empíricos y resumen estadístico. El Tc adoptado definitivo debe definirse por criterio técnico y sensibilidad hidrológica."
  };

  // ------------------------------------------------------------
  // 5. Periodos de retorno
  // ------------------------------------------------------------
  const periodosRetorno =
    Array.isArray(hidrologia.periodos_retorno) &&
    hidrologia.periodos_retorno.length > 0
      ? hidrologia.periodos_retorno
      : Array.isArray(hidrologia.periodos_retorno_anios)
      ? hidrologia.periodos_retorno_anios.map((tr) => ({
          tr,
          etiqueta: `Tr ${tr} años`,
          tipo: tr === 2.33 ? "evento_medio_anual" : "diseno",
          activo: true
        }))
      : [2.33, 5, 10, 25, 50, 100].map((tr) => ({
          tr,
          etiqueta: `Tr ${tr} años`,
          tipo: tr === 2.33 ? "evento_medio_anual" : "diseno",
          activo: true
        }));

  // ------------------------------------------------------------
  // 6. Método Racional
  // ------------------------------------------------------------
  const umbralRacionalKm2 = 5;

  const racionalCompetente =
    Number.isFinite(areaKm2) &&
    areaKm2 <= umbralRacionalKm2;

  const resumenRacional = {
    area_km2: areaKm2,
    umbral_competencia_km2: umbralRacionalKm2,
    uso_recomendado: racionalCompetente
      ? "Método competente para cuenca menor"
      : "Solo contraste referencial",
    competencia: racionalCompetente
      ? "alta"
      : "baja_no_principal",
    C:
      hidrologia.coeficiente_escorrentia ??
      params.C_racional ??
      null,
    c_en_funcion_cn: {
      estado: "pendiente_motor",
      criterio:
        "Mantener en radar el cálculo del coeficiente C como función del Número de Curva CN."
    },
    observacion: racionalCompetente
      ? "El área de la cuenca está dentro del rango usual de aplicación referencial del Método Racional."
      : "Para esta cuenca, por área mayor a 5 km², el Método Racional no se adopta como método principal. Se conserva como contraste."
  };

  // ------------------------------------------------------------
  // 7. Salida consolidada
  // ------------------------------------------------------------
  return {
    cuenca: {
      id: params.id || null,
      nombre: nombreCuenca,
      punto_control: puntoControl,
      area_km2: areaKm2,
      pendiente_media_pct: pendienteMediaPct,
      estado_tecnico:
        params.estado_tecnico?.validacionGeomorfologica ||
        params.estado ||
        "en_validacion"
    },

    idf: resumenIDF,

    cn: resumenCN,

    tc: resumenTc,

    periodos_retorno: periodosRetorno,

    racional: resumenRacional,

    flags: {
      ponderacion_idf_formal_pendiente: true,
      c_racional_en_funcion_cn_pendiente: true,
      tc_adoptado_pendiente: true
    },

    trazabilidad: {
      fuente: "resumenMotorHidrologico",
      motor: "hidroEngine.js",
      estado: "resumen_consolidado"
    }
  };
}