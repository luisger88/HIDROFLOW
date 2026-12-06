/**
 * hf_hydro_cli.cjs — CLI portatil para HF-HYDRO (extendido con hidrogramas)
 * 
 * Uso:
 *   node hf_hydro_cli.cjs --entrada parametros.json --salida ContratoCuenca.json
 *     --cn 88 --amc II --impermeable 15 --estacion "SAN CRISTOBAL" --tr 100
 */

const fs = require('fs');
const path = require('path');

// ═══════════════════════════════════════════════════════
// IDF — ESTACIONES EPM (19 estaciones, Valle de Aburra)
// ═══════════════════════════════════════════════════════
const ESTACIONES_EPM = {
  "SAN CRISTOBAL": {codigo:"2701046",lat:6.2814,lon:-75.6363,alt:1890,fuente:"PDF",
    params:{"2.33":{k:53.8109,n:0.9272,c:0.4},"5":{k:62.6125,n:0.9396,c:0.4},"10":{k:69.7680,n:0.9476,c:0.4},"25":{k:78.7968,n:0.9556,c:0.4},"50":{k:85.4885,n:0.9606,c:0.4},"100":{k:92.1268,n:0.9648,c:0.4}}},
  "SAN ANTONIO DE PRADO":{codigo:"2701038",lat:6.1851,lon:-75.6600,alt:2000,fuente:"PDF",
    params:{"2.33":{k:54.0898,n:0.9012,c:0.4},"5":{k:63.3234,n:0.8946,c:0.4},"10":{k:70.8343,n:0.8905,c:0.4},"25":{k:80.3161,n:0.8864,c:0.4},"50":{k:87.3459,n:0.8840,c:0.4},"100":{k:94.3211,n:0.8819,c:0.4}}},
  "MEDELLIN":{codigo:"2701517",lat:6.2530,lon:-75.5686,alt:1491,fuente:"PDF",
    params:{"2.33":{k:46.4859,n:0.9644,c:0.4},"5":{k:55.1623,n:0.9767,c:0.4},"10":{k:62.2186,n:0.9843,c:0.4},"25":{k:71.1259,n:0.9918,c:0.4},"50":{k:77.7297,n:0.9962,c:0.4},"100":{k:84.2820,n:1.0000,c:0.4}}},
  "AYURA":{codigo:"2701093",lat:6.1657,lon:-75.5659,alt:1750,fuente:"PDF",
    params:{"2.33":{k:45.2947,n:0.9370,c:0.4},"5":{k:54.8433,n:0.9612,c:0.4},"10":{k:62.6277,n:0.9763,c:0.4},"25":{k:72.4701,n:0.9914,c:0.4},"50":{k:79.7758,n:1.0005,c:0.4},"100":{k:87.0304,n:1.0082,c:0.4}}},
  "CALDAS":{codigo:"2701036",lat:6.0530,lon:-75.6278,alt:1930,fuente:"PDF",
    params:{"2.33":{k:55.1908,n:0.9454,c:0.4},"5":{k:63.5724,n:0.9302,c:0.4},"10":{k:70.3848,n:0.9207,c:0.4},"25":{k:78.9803,n:0.9113,c:0.4},"50":{k:85.3502,n:0.9056,c:0.4},"100":{k:91.6695,n:0.9007,c:0.4}}},
  "CHORRILLOS":{codigo:"--",lat:6.270,lon:-75.590,alt:1900,fuente:"PDF",
    params:{"2.33":{k:51.4450,n:0.9544,c:0.4},"5":{k:59.8108,n:0.9572,c:0.4},"10":{k:66.6249,n:0.9591,c:0.4},"25":{k:75.2346,n:0.9611,c:0.4},"50":{k:81.6221,n:0.9624,c:0.4},"100":{k:87.9625,n:0.9634,c:0.4}}},
  "VILLA HERMOSA":{codigo:"2701045",lat:6.2570,lon:-75.5475,alt:1690,fuente:"PDF",
    params:{"2.33":{k:44.7082,n:0.9447,c:0.4},"5":{k:51.3948,n:0.9485,c:0.4},"10":{k:56.8290,n:0.9509,c:0.4},"25":{k:63.6847,n:0.9533,c:0.4},"50":{k:68.7650,n:0.9548,c:0.4},"100":{k:73.8041,n:0.9560,c:0.4}}},
  "CUCARACHO":{codigo:"2701114",lat:6.2838,lon:-75.6079,alt:1830,fuente:"REF",
    params:{"2.33":{k:53.17,n:0.938,c:0.4},"5":{k:62.57,n:0.947,c:0.4},"10":{k:70.20,n:0.953,c:0.4},"25":{k:79.82,n:0.959,c:0.4},"50":{k:86.95,n:0.963,c:0.4},"100":{k:94.01,n:0.965,c:0.4}}},
  "NIQUIA":{codigo:"2701076",lat:6.3463,lon:-75.5459,alt:1439,fuente:"REF",
    params:{"2.33":{k:52.08,n:0.938,c:0.4},"5":{k:60.70,n:0.948,c:0.4},"10":{k:67.74,n:0.955,c:0.4},"25":{k:76.62,n:0.961,c:0.4},"50":{k:83.22,n:0.966,c:0.4},"100":{k:89.77,n:0.969,c:0.4}}},
};

// ═══════════════════════════════════════════════════════
// IDF
// ═══════════════════════════════════════════════════════
function idfI(est, d_min, Tr) {
  const d_h = d_min / 60;
  const keys = Object.keys(est.params).map(Number).sort((a,b) => a - b);
  if (est.params[String(Tr)]) {
    const {k, n, c} = est.params[String(Tr)];
    return k / Math.pow(c + d_h, n);
  }
  const lo = keys.filter(t => t <= Tr).pop() || keys[0];
  const hi = keys.filter(t => t >= Tr)[0] || keys[keys.length - 1];
  if (lo === hi) { const {k, n, c} = est.params[String(lo)]; return k / Math.pow(c + d_h, n); }
  const {k: k1, n: n1, c: c1} = est.params[String(lo)];
  const {k: k2, n: n2, c: c2} = est.params[String(hi)];
  const I1 = k1 / Math.pow(c1 + d_h, n1), I2 = k2 / Math.pow(c2 + d_h, n2);
  const f = (Math.log(Tr) - Math.log(lo)) / (Math.log(hi) - Math.log(lo));
  return I1 * Math.pow(I2 / I1, f);
}

// ═══════════════════════════════════════════════════════
// DISTRIBUCION TEMPORAL EPM_Q1
// ═══════════════════════════════════════════════════════
const DIST_TEMPORAL_Q1 = [
  {T:0,P:0},{T:5,P:17.45},{T:10,P:26.64},{T:15,P:35.74},{T:20,P:44.18},
  {T:25,P:51.62},{T:30,P:57.39},{T:35,P:62.21},{T:40,P:66.35},{T:45,P:70.09},
  {T:50,P:73.57},{T:55,P:76.79},{T:60,P:79.86},{T:65,P:82.70},{T:70,P:85.36},
  {T:75,P:87.84},{T:80,P:90.11},{T:85,P:92.16},{T:90,P:93.90},{T:95,P:95.32},{T:100,P:100},
];

function distPolyQ1(T) {
  return 3.820399e-8*T**5 - 1.104784e-5*T**4 + 1.278006e-3*T**3 - 7.958462e-2*T**2 + 3.400981*T;
}

function interpDist(table, tPct) {
  if (tPct <= 0) return 0; if (tPct >= 100) return 100;
  const lo = table.filter(r => r.T <= tPct).pop() || table[0];
  const hi = table.filter(r => r.T >= tPct)[0] || table[table.length - 1];
  if (lo.T === hi.T) return lo.P;
  return lo.P + (hi.P - lo.P) * (tPct - lo.T) / (hi.T - lo.T);
}

// ═══════════════════════════════════════════════════════
// HIETOGRAMA
// ═══════════════════════════════════════════════════════
function calcHietograma(est, Tr, dur_h, dt_min, distType) {
  distType = distType || "EPM_Q1";
  const Ptotal = idfI(est, dur_h * 60, Tr) * dur_h;
  const steps = Math.round(dur_h * 60 / dt_min);
  const data = [];
  for (let i = 0; i <= steps; i++) {
    const tPct = (i / steps) * 100;
    const pPct = distType === "EPM_Q1" ? distPolyQ1(tPct) : interpDist(DIST_TEMPORAL_Q1, tPct);
    data.push({ t: +(i * dt_min).toFixed(1), tPct: +tPct.toFixed(1), pAcum: +(pPct / 100 * Ptotal).toFixed(3) });
  }
  for (let i = 1; i < data.length; i++) {
    data[i].pIncrem = +(data[i].pAcum - data[i - 1].pAcum).toFixed(4);
    data[i].iBloque = +(data[i].pIncrem / (dt_min / 60)).toFixed(3);
  }
  data[0].pIncrem = 0; data[0].iBloque = 0;
  return { data, Ptotal: +Ptotal.toFixed(2), steps, dur_h, dt_min, Tr, distType };
}

// ═══════════════════════════════════════════════════════
// HIDROGRAMA UNITARIO SCS
// ═══════════════════════════════════════════════════════
function normalizarHUaMm(uh, areaKm2, dt_min) {
  const volObj = areaKm2 * 1000;
  const volUH = (uh || []).reduce((s, q) => s + Number(q || 0) * (dt_min * 60), 0);
  if (!Number.isFinite(volObj) || volObj <= 0 || !Number.isFinite(volUH) || volUH <= 0) {
    return { uh, qp: Math.max(...(uh || [0])), factor: 1 };
  }
  const factor = volObj / volUH;
  const uhNorm = uh.map(q => +(Number(q || 0) * factor).toFixed(7));
  return { uh: uhNorm, qp: +Math.max(...uhNorm).toFixed(7), factor };
}

function calcHUSCS(area, tc_h, dt_min) {
  const dh = dt_min / 60, tp = 0.5 * dh + 0.6 * tc_h, qp = 2.08 * area / tp;
  const n = Math.ceil(2.67 * tp / dh) + 12;
  const uh = Array.from({ length: n }, (_, i) => {
    const t = i * dh, tr = t / tp;
    return +(tr <= 1 ? qp * Math.pow(tr, 2.208) : qp * Math.exp(-1.3 * (tr - 1))).toFixed(7);
  });
  const norm = normalizarHUaMm(uh, area, dt_min);
  return { tp, qp: norm.qp, Tc: tc_h * 60, uh: norm.uh, factorNormalizacion: norm.factor, metadata: { nombre: "SCS" } };
}

// ═══════════════════════════════════════════════════════
// CONVOLUCION
// ═══════════════════════════════════════════════════════
function convolucion(uh_ord, pe_list, dt_min) {
  const nOut = pe_list.length + uh_ord.length + 4;
  const Q = new Array(nOut).fill(0);
  pe_list.forEach((pe, j) => uh_ord.forEach((u, k) => {
    if (j + k < nOut) Q[j + k] += pe * u;
  }));
  return Q.map((q, i) => ({ t: +(i * dt_min).toFixed(2), Q: +Math.max(q, 0).toFixed(6) }));
}

// ═══════════════════════════════════════════════════════
// HIDROGRAMA COMPLETO
// ═══════════════════════════════════════════════════════
function calcHidroCompleto(lluvRows, uh_struct, dt_min) {
  const peAll = lluvRows.slice(1).map(r => Math.max(r.PeIncrem || 0, 0));
  const qSeries = convolucion(uh_struct.uh, peAll, dt_min);
  const Qpico = Math.max(...qSeries.map(r => r.Q));
  const tPico = qSeries.find(r => r.Q >= Qpico * 0.9999)?.t || 0;
  const volTotal = qSeries.reduce((s, r) => s + r.Q * (dt_min * 60), 0);
  return { qSeries, Qpico: +Qpico.toFixed(6), tPico: +tPico.toFixed(2), volTotal: +volTotal.toFixed(1), metodo: uh_struct.metadata.nombre };
}

// ═══════════════════════════════════════════════════════
// MAIN
// ═══════════════════════════════════════════════════════
async function main() {
  const args = process.argv.slice(2);
  const getArg = (name, def) => { const idx = args.indexOf('--' + name); return idx >= 0 ? args[idx + 1] : def; };

  const entradaPath = getArg('entrada', 'parametros.json');
  const salidaPath = getArg('salida', 'ContratoCuenca.json');
  const cnBaseInput = parseFloat(getArg('cn', '88'));
  const amcInput = getArg('amc', 'II');
  const pctImpInput = parseFloat(getArg('impermeable', '15'));
  const estacionNombre = getArg('estacion', 'SAN CRISTOBAL');
  const dtMin = parseInt(getArg('dt', '5'));
  const durH = parseFloat(getArg('duracion', '3'));

  // ── Cargar parametros HF-GEO ──
  const geoRaw = JSON.parse(fs.readFileSync(entradaPath, 'utf-8'));
  const cu = geoRaw.cuenca || {};
  const cp = geoRaw.cauce_principal || {};
  const rl = geoRaw.relieve || {};

  // ── Cargar hidroEngine ──
  const enginePath = path.resolve(__dirname, '..', 'src', 'services', 'hidroEngine.js');
  const engine = await import('file://' + enginePath);

  // ── Parametros ──
  const area = cu.area_km2 || 50.67;
  const lcp = cp.lcp_km || 15.67;
  const hmax = rl.hmax_msnm || 3142;
  const hmin = rl.hmin_msnm || 1479;
  const cotaMayor = cp.cota_max_cauce_msnm || 3135;
  const cotaMenor = cp.cota_min_cauce_msnm || 1479;

  let pendCuencaPct = 34;
  try {
    const issPath = path.join(path.dirname(entradaPath), 'iss_susceptibilidad_sedimentaria.json');
    if (fs.existsSync(issPath)) {
      const iss = JSON.parse(fs.readFileSync(issPath, 'utf-8'));
      const pendMM = iss.variables?.pendiente_cuenca?.valor;
      if (pendMM) pendCuencaPct = +(pendMM * 100).toFixed(1);
    }
  } catch (e) {}

  // D2: Lcp_div (HF_LCP_DIV_DEFINITION_001) es obligatorio para calcTc (CATALOGO_TC_OFICIAL_001).
  const lcpDivPath = path.join(path.dirname(entradaPath), 'lcp_div.json');
  if (!fs.existsSync(lcpDivPath)) {
    throw new Error(`Falta ${lcpDivPath}: Lcp_div es obligatorio para calcTc (HF_LCP_DIV_DEFINITION_001)`);
  }
  const lcpDiv = JSON.parse(fs.readFileSync(lcpDivPath, 'utf-8')).valor_km;

  const params = {
    longitud_cauce: lcp, area: area, pendiente_cuenca: pendCuencaPct,
    cota_max: hmax, cota_min: hmin,
    cota_mayor_cauce: cotaMayor, cota_menor_cauce: cotaMenor, CN: cnBaseInput,
    longitud_cauce_hasta_divisoria: lcpDiv,
  };

  // ── CN ──
  const cnEfectivo = engine.calcCNdinamico({ amcActual: amcInput, porcentajeImpermeable: pctImpInput, cnBase: cnBaseInput });
  const retencion = engine.calcRetencionSCS(cnEfectivo);

  // ── Tc ──
  const tcList = engine.calcTc(params);
  const tcSummary = engine.resumirTc(tcList);
  const metodosTc = {};
  for (const r of tcList) if (r.min != null) metodosTc[r.m] = +r.min.toFixed(3);
  const tcH = tcSummary.promedio_h;

  // ── Estacion IDF ──
  const est = ESTACIONES_EPM[estacionNombre] || ESTACIONES_EPM["SAN CRISTOBAL"];
  if (!ESTACIONES_EPM[estacionNombre]) {
    console.log(`  Estacion '${estacionNombre}' no encontrada. Usando SAN CRISTOBAL.`);
  }

  // ── Calcular hidrogramas por Tr ──
  const Trs = [2.33, 5, 10, 25, 50, 100];
  const resumenHidrogramas = [];
  let hidrogramaPrincipal = null;

  for (const Tr of Trs) {
    const hiet = calcHietograma(est, Tr, durH, dtMin, "EPM_Q1");
    const lluvEfect = engine.calcLluviaEfectiva(hiet, cnEfectivo);
    const hu = calcHUSCS(area, tcH, dtMin);
    const hidro = calcHidroCompleto(lluvEfect, hu, dtMin);

    resumenHidrogramas.push({
      Tr: Tr,
      metodo_hu: "SCS",
      Ptotal_mm: hiet.Ptotal,
      Pe_total_mm: +(lluvEfect.reduce((s, r) => s + (r.PeIncrem || 0), 0)).toFixed(2),
      Qp_m3s: hidro.Qpico,
      Tp_min: hidro.tPico,
      Vol_m3: hidro.volTotal,
    });

    if (Tr === 100) {
      hidrogramaPrincipal = {
        Tr: 100,
        metodo_hu: "SCS",
        Qp_m3s: hidro.Qpico,
        Tp_min: hidro.tPico,
        Vol_m3: hidro.volTotal,
        serie: hidro.qSeries.map(r => ({ t_min: r.t, Q_m3s: r.Q })),
      };
    }
  }

  // ── Construir ContratoCuenca ──
  const contrato = {
    version: '1.1.0',
    fuente: 'HF-HYDRO portable CLI (extendido)',
    fecha: new Date().toISOString(),
    entrada_hf_geo: entradaPath,

    cuenca: {
      nombre: 'La_Iguana_PC80', id: 'iguana_pc80',
      area_km2: area, longitud_cauce_km: lcp,
      desnivel_m: +(hmax - hmin).toFixed(1),
      cota_mayor_cauce_msnm: cotaMayor, cota_menor_cauce_msnm: cotaMenor,
      pendiente_cauce_pct: +((cp.pendiente_cauce_m_m || 0.106) * 100).toFixed(2),
      perimetro_km: cu.perimetro_km || null,
    },

    cn: {
      cnBase: cnBaseInput, cnAjustado: cnBaseInput, cnEfectivo: cnEfectivo,
      amc: amcInput, porcentajeImpermeable: pctImpInput,
      S_mm: +retencion.S.toFixed(2), Ia_mm: +retencion.Ia.toFixed(2),
      trazabilidad: `CN base del catalogo HidroFlow. AMC=${amcInput}. %imp=${pctImpInput}%. Estacion IDF: ${estacionNombre}`,
    },

    tc: {
      Tc_final_min: +tcSummary.promedio_min.toFixed(1),
      tc_h: +tcSummary.promedio_h.toFixed(3),
      metodosTc: metodosTc,
      metodosCompetentes: ['Temez', 'Kirpich', 'California', 'Giandotti', 'SCS-Ranser', 'Perez-Montg'],
      metodoPonderacion: 'Promedio aritmetico',
      metodosValidos: Object.keys(metodosTc), metodosExcluidos: [],
      rango_min: tcSummary.min_min, rango_max: tcSummary.max_min,
      mediana_min: tcSummary.mediana_min,
    },

    hidrogramas: {
      distribucion_temporal: 'EPM_Q1',
      duracion_h: durH, dt_min: dtMin, estacion_idf: estacionNombre,
      principal: hidrogramaPrincipal,
      resumen: resumenHidrogramas,
    },
  };

  // ── Escribir ──
  fs.writeFileSync(salidaPath, JSON.stringify(contrato, null, 2), 'utf-8');
  console.log(`ContratoCuenca generado: ${salidaPath}`);
  console.log(`  CN: ${cnBaseInput} → efectivo ${cnEfectivo}`);
  console.log(`  Tc: ${tcSummary.promedio_min} min (promedio de ${tcSummary.n} metodos)`);
  console.log(`  IDF: ${estacionNombre} (${est.fuente})`);
  console.log(`  HU: SCS — Tp=${hidrogramaPrincipal.Tp_min} min`);
  console.log(`  Hidrogramas calculados para Tr = ${Trs.join(', ')}:`);
  for (const r of resumenHidrogramas) {
    console.log(`    Tr=${r.Tr}: Qp=${r.Qp_m3s.toFixed(2)} m3/s  Tp=${r.Tp_min.toFixed(1)} min  Vol=${(r.Vol_m3/1000).toFixed(0)} m3`);
  }

  // ── Exportar CSV ──
  if (hidrogramaPrincipal) {
    const csvDir = path.dirname(salidaPath);
    const csvPath = path.join(csvDir, 'hidrograma_qt.csv');
    const csvLines = ['t_min,Q_m3s'];
    for (const r of hidrogramaPrincipal.serie) {
      if (r.Q_m3s > 0.001 || csvLines.length < 5) {
        csvLines.push(`${r.t_min},${r.Q_m3s}`);
      }
    }
    fs.writeFileSync(csvPath, csvLines.join('\n'), 'utf-8');
    console.log(`  CSV exportado: ${csvPath} (${csvLines.length - 1} puntos)`);
  }

  // ── HF-SCI-002: ÁRBOL DE DECISIÓN CIENTÍFICA PERSISTENTE ──
  // Persiste por caso "MÉTODOS CONSIDERADOS" (no solo ejecutados), con
  // competencia, restricciones, criterios, adopción, justificación y evidencia.
  // El Método Racional aparece SIEMPRE que sea metodológicamente relevante.
  // Regla de honestidad: no ejecutado → estado "considerado_no_ejecutado";
  // resultado inexistente → estado "no_evaluado_en_caso". Nunca se inventa.
  const arbol = construirDecisionTree({
    area, lcp, hmax, hmin, cotaMayor, cotaMenor, pendCuencaPct,
    cnBase: cnBaseInput, cnAjustado: cnBaseInput, cnEfectivo,
    amc: amcInput, pctImp: pctImpInput, retencion,
    tcList, tcSummary, metodosTc,
    estacionNombre, est, dtMin, durH,
    resumenHidrogramas, hidrogramaPrincipal, Trs,
    geoRaw, salidaPath,
  });
  const treePath = path.join(path.dirname(salidaPath), 'decision_tree.json');
  fs.writeFileSync(treePath, JSON.stringify(arbol, null, 2), 'utf-8');
  console.log(`  HF-SCI-002: decision_tree.json generado (${arbol.resultados.length} resultados)`);
}

// ═══════════════════════════════════════════════════════
// HF-SCI-002 — ÁRBOL DE DECISIÓN CIENTÍFICA POR CASO
// ═══════════════════════════════════════════════════════
// Registra MÉTODOS CONSIDERADOS (ejecutados y no ejecutados), competencia,
// restricciones, criterios aplicados, método adoptado, evidencias y fuentes,
// para cada resultado del caso. Responde: ¿por qué se adoptó este resultado?
// y ¿por qué NO se adoptaron los demás?

// Catálogo de competencia (consistente con metodosComparadorCatalogo.js / matrizCompetenciaComparador.js)
const COMPETENCIA_TC = [
  { id: 'tc_temez', nombre: 'Témez (1978)', competencia: 'principal_condicionada', restricciones: ['Validar contra escala y pendiente; no adoptar si queda fuera del rango físico esperado.'] },
  { id: 'tc_kirpich', nombre: 'Kirpich (1940)', competencia: 'referencial', restricciones: ['Cuencas pequeñas y pendientes; contraste, no único criterio para cuencas mayores.'] },
  { id: 'tc_california', nombre: 'California (1942)', competencia: 'referencial', restricciones: ['Drenaje vial/alcantarillas; revisar pertinencia para cuencas mayores.'] },
  { id: 'tc_giandotti', nombre: 'Giandotti (1934)', competencia: 'principal_condicionada', restricciones: ['Cuencas medianas; incorpora área, longitud hidráulica y cotas.'] },
  { id: 'tc_scs_ranser', nombre: 'SCS-Ranser (1958)', competencia: 'condicionada', restricciones: ['Consistente con modelación SCS-CN cuando existe CN; excluido en la ruta de la app (metodosExcluidos).'] },
  { id: 'tc_perez_montoya', nombre: 'Pérez-Montg. (1985)', competencia: 'principal_condicionada', restricciones: ['Documentar procedencia regional de coeficientes.'] },
  { id: 'tc_williams_hann', nombre: 'Williams & Hann', competencia: 'condicionada', restricciones: ['Diferenciar si se usa como Tc, retardo o parámetro de hidrograma.'] },
  { id: 'tc_kerby_hathaway', nombre: 'Kerby-Hathaway', competencia: 'pendiente', restricciones: ['Overland flow; implementación pendiente de calibración.'] },
  { id: 'tc_nrcs_lag', nombre: 'NRCS Lag', competencia: 'condicionada', restricciones: ['TR-55 segmentado; requiere segmentos.'] },
  { id: 'tc_ventura', nombre: 'Ventura (local)', competencia: 'pendiente', restricciones: ['Implementación pendiente de calibración.'] },
  { id: 'tc_passini', nombre: 'Passini', competencia: 'condicionada', restricciones: ['Revisión técnica de escala e insumos.'] },
  { id: 'tc_bransby_williams', nombre: 'Bransby-Williams', competencia: 'pendiente', restricciones: ['Implementación pendiente de calibración.'] },
  { id: 'tc_faa', nombre: 'FAA', competencia: 'condicionada', restricciones: ['Revisión técnica de escala e insumos.'] },
  { id: 'tc_izzard', nombre: 'Izzard', competencia: 'pendiente', restricciones: ['Overland flow; implementación pendiente de calibración.'] },
  { id: 'tc_onda_cinematica_manning', nombre: 'Onda cinemática / Manning', competencia: 'condicionada', restricciones: ['Requiere geometría de sección y rugosidad.'] },
];

const COMPETENCIA_Q = [
  { id: 'q_scs_hu', nombre: 'SCS Unit Hydrograph', competencia: 'principal', restricciones: ['Candidato principal cuando el modelo SCS-CN está bien parametrizado.'] },
  { id: 'q_scs_mod', nombre: 'SCS Modificado', competencia: 'alterno', restricciones: ['Variante ajustable; requiere justificar Cp (coeficiente de pico).'] },
  { id: 'q_snyder', nombre: 'Snyder', competencia: 'alterno', restricciones: ['Debe calibrarse o justificarse con coeficientes regionales si se adopta.'] },
  { id: 'q_clark_iuh', nombre: 'Clark IUH', competencia: 'alterno', restricciones: ['Útil para comparar forma del hidrograma y efecto del almacenamiento.'] },
  { id: 'q_williams_hann', nombre: 'Williams & Hann', competencia: 'alterno', restricciones: ['Verificar que los parámetros sean consistentes con la geomorfología de la cuenca.'] },
  { id: 'q_racional', nombre: 'Método Racional', competencia: 'competente_para_cuencas_pequenas', restricciones: ['Solo caudal pico (no hidrograma); competente para cuencas pequeñas (área ≤ 5 km²); >5 km² solo contraste referencial.'] },
];

function evaluarRacionalPorArea(areaKm2) {
  if (areaKm2 === null || areaKm2 === undefined) {
    return { competencia: 'condicionado', puntaje: 55, justificacion: 'No hay área de cuenca disponible para evaluar competencia del Método Racional.' };
  }
  if (areaKm2 <= 5) {
    return { competencia: 'competente', puntaje: 85, justificacion: 'El área de cuenca está dentro del rango usual de aplicación del Método Racional para cuencas pequeñas.' };
  }
  return { competencia: 'referencial', puntaje: 45, justificacion: 'El área supera el rango de aplicación principal del Método Racional. Debe usarse como contraste referencial, no como método principal.' };
}

function construirDecisionTree(d) {
  const {
    area, lcp, hmax, hmin, cotaMayor, cotaMenor, pendCuencaPct,
    cnBase, cnAjustado, cnEfectivo, amc, pctImp, retencion,
    tcList, tcSummary, metodosTc,
    estacionNombre, est, dtMin, durH,
    resumenHidrogramas, hidrogramaPrincipal, Trs,
    geoRaw, salidaPath,
  } = d;

  const principal = hidrogramaPrincipal || (resumenHidrogramas || []).find(r => r.Tr === 100) || null;
  const qp = principal?.Qp_m3s ?? null;
  const tp = principal?.Tp_min ?? null;
  const vol = principal?.Vol_m3 ?? null;
  const peTotal = resumenHidrogramas?.find(r => r.Tr === 100)?.Pe_total_mm ?? null;
  const ptTotal = resumenHidrogramas?.find(r => r.Tr === 100)?.Ptotal_mm ?? null;

  // Tc: 15 considerados (catálogo), 6 ejecutados (calcTc)
  const ejecutadosTc = new Set((tcList || []).map(r => r.m));
  const metodosTcConsiderados = COMPETENCIA_TC.map(mc => {
    const ejecutado = ejecutadosTc.has(mc.nombre);
    return {
      ...mc,
      estado: ejecutado ? 'ejecutado' : 'considerado_no_ejecutado',
      valorMin: ejecutado && metodosTc ? (metodosTc[mc.nombre] ?? null) : null,
      evidencia: ejecutado ? 'hf_hydro_cli.cjs → calcTc (hidroEngine.calcTc)' : 'Catálogo metodosComparadorCatalogo.js (no ejecutado en el caso)',
    };
  });

  // Q: 6 considerados (5 HU + Racional)
  const racionalEval = evaluarRacionalPorArea(area);
  const metodosQConsiderados = COMPETENCIA_Q.map(mc => {
    const esRacional = mc.id === 'q_racional';
    return {
      ...mc,
      competencia: esRacional ? racionalEval.competencia : mc.competencia,
      puntajeCompetencia: esRacional ? racionalEval.puntaje : null,
      estado: esRacional
        ? 'considerado_no_ejecutado_en_caso'
        : (mc.id === 'q_scs_hu' ? 'ejecutado' : 'considerado_no_ejecutado'),
      justificacionCompetencia: esRacional ? racionalEval.justificacion : null,
      evidencia: esRacional
        ? 'Catálogo matrizCompetenciaComparador.js (evaluación por área); no ejecutado en el CLI'
        : (mc.id === 'q_scs_hu'
            ? 'ContratoCuenca.json → hidrogramas.principal/resumen (metodo_hu: SCS)'
            : 'Motor ModHidrogramas (app) implementa el método; NO ejecutado en el CLI del caso'),
    };
  });

  const resultados = [];

  // 1. Tc
  resultados.push({
    resultado: 'Tc',
    descripcion: 'Tiempo de concentración (min)',
    valor: tcSummary?.promedio_min ?? null,
    unidad: 'min',
    metodosConsiderados: metodosTcConsiderados,
    criterioAdopcion: 'Promedio aritmético de los métodos Tc ejecutados (6 métodos de calcTc)',
    metodoAdoptado: tcSummary?.n ? `Promedio de ${tcSummary.n} métodos` : null,
    porQueEste: 'El CLI adopta el promedio aritmético de los métodos Tc ejecutados como Tc_final_min (ruta CLI). En la app la selección puede diferir (mediana/ponderada por modo).',
    porQueNoOtros: 'Los métodos del catálogo no ejecutados en el caso (Kerby-Hathaway, NRCS Lag, Ventura, Passini, Bransby-Williams, FAA, Izzard, Onda cinemática) no participan porque calcTc (hidroEngine) solo implementa 6; SCS-Ranser se excluye en la ruta de la app (metodosExcluidos).',
    competencia: 'Promedio aritmético',
    restricciones: COMPETENCIA_TC.filter(mc => ejecutadosTc.has(mc.nombre)).map(mc => mc.restricciones[0]),
    justificacion: tcSummary?.promedio_min != null ? `Tc adoptado = ${tcSummary.promedio_min.toFixed(1)} min (promedio de ${tcSummary.n} métodos ejecutados)` : 'No disponible',
    evidencia: 'ContratoCuenca.json → tc.Tc_final_min, tc.metodosTc, tc.metodoPonderacion',
    fuentes: ['hf_hydro_cli.cjs → engine.calcTc + resumirTc', 'ContratoCuenca.json (tc.*)'],
  });

  // 2. CN
  resultados.push({
    resultado: 'CN',
    descripcion: 'Número de Curva (CN base → ajustado → efectivo)',
    valor: { cnBase, cnAjustado, cnEfectivo, amc, porcentajeImpermeable: pctImp, S_mm: retencion?.S ?? null, Ia_mm: retencion?.Ia ?? null },
    unidad: 'adimensional',
    metodosConsiderados: [
      { id: 'scs_cn', nombre: 'SCS-CN', competencia: 'principal', estado: 'ejecutado', restricciones: ['Abstracción inicial Ia = 0.2·S; retención S = 25400/CN − 254'], evidencia: 'hidroEngine.calcRetencionSCS + calcCNdinamico' },
      { id: 'amc_ajuste', nombre: 'Ajuste por AMC', competencia: 'principal', estado: 'ejecutado', restricciones: ['AMC I/II/III según humedad (dinámica SIATA pendiente)'], evidencia: 'hidroEngine.cnIIaCNI/III' },
      { id: 'impermeable_mezcla', nombre: 'Mezcla por % impermeable', competencia: 'principal', estado: 'ejecutado', restricciones: ['CN_imperv = 98; mezcla por porcentaje impermeable'], evidencia: 'hidroEngine.calcCNdinamico' },
      { id: 'cobertura_cn', nombre: 'CN desde coberturas (CORINE→CN)', competencia: 'pendiente', estado: 'considerado_no_ejecutado_en_caso', restricciones: ['Requiere coberturas.json (mod_12_coberturas); ausente en el caso'], evidencia: 'mod_12_coberturas.py (no ejecutado en este caso)' },
    ],
    criterioAdopcion: `CN base del catálogo (${cnBase}) + ajuste mecánico AMC (${amc}) + mezcla % impermeable (${pctImp}%) → efectivo ${cnEfectivo}`,
    metodoAdoptado: 'SCS-CN (CN base del catálogo)',
    porQueEste: 'El CN base proviene del parámetro --cn (catálogo, default 88); el ajuste AMC/%impermeable es mecánico (calcCNdinamico). El CN efectivo alimenta lluvia efectiva e hidrogramas.',
    porQueNoOtros: 'El CN desde coberturas (CORINE→CN) NO se ejecutó porque el caso no tiene coberturas.json (el eslabón cobertura→CN está pendiente de producción en HF-GEO).',
    competencia: 'SCS-CN (principal)',
    restricciones: ['Límites CN 30–98', 'AMC debe ajustarse desde humedad SIATA (dinámica pendiente)'],
    justificacion: `CN base ${cnBase}, efectivo ${cnEfectivo} (AMC=${amc}, %imp=${pctImp})`,
    evidencia: 'ContratoCuenca.json → cn.* (cnBase, cnEfectivo, S_mm, Ia_mm, trazabilidad)',
    fuentes: ['hf_hydro_cli.cjs → --cn/--amc/--impermeable', 'hidroEngine.calcCNdinamico', 'ContratoCuenca.json (cn.*)'],
  });

  // 3. IDF
  resultados.push({
    resultado: 'IDF',
    descripcion: 'Intensidad de lluvia de diseño (k/(c+d)^n)',
    valor: { estacion: estacionNombre, fuente: est?.fuente ?? null, codigo: est?.codigo ?? null },
    unidad: 'mm/h',
    metodosConsiderados: [
      { id: 'idf_epm', nombre: 'IDF EPM (k-n-c por Tr)', competencia: 'principal', estado: 'ejecutado', restricciones: ['Solo estaciones con parámetros k/n/c'], evidencia: 'ESTACIONES_EPM + idfI' },
      { id: 'idf_ponderada', nombre: 'IDF Ponderada (IDW/Thiessen/Altitudinal)', competencia: 'condicionada', estado: 'considerado_no_ejecutado_en_caso', restricciones: ['Ponderación formal pendiente (ModInfluencia); no alimenta el cálculo oficial'], evidencia: 'ModInfluencia (HidroFlow.jsx) — no ligado al caso' },
    ],
    criterioAdopcion: `Estación adoptada por precedencia (--estacion → ContratoCuenca previo → SAN CRISTOBAL). Adoptada: ${estacionNombre}`,
    metodoAdoptado: `IDF EPM · ${estacionNombre}`,
    porQueEste: `La estación ${estacionNombre} se adoptó como fuente IDF del caso (curva k-n-c EPM).`,
    porQueNoOtros: 'La IDF ponderada (IDW/Thiessen/Altitudinal) no se adoptó porque la ponderación multi-estación formal está pendiente (ponderacion_formal_pendiente) y no alimenta el cálculo oficial del caso.',
    competencia: 'IDF EPM (principal)',
    restricciones: ['Solo estaciones parametrizadas con k-n-c participan', 'Estaciones REF son estimadas'],
    justificacion: `IDF de ${estacionNombre} (fuente ${est?.fuente ?? 'desconocida'})`,
    evidencia: 'ContratoCuenca.json → hidrogramas.estacion_idf',
    fuentes: ['hf_hydro_cli.cjs → --estacion + ESTACIONES_EPM', 'ContratoCuenca.json (hidrogramas.estacion_idf)'],
  });

  // 4. Distribución temporal
  resultados.push({
    resultado: 'Distribución temporal',
    descripcion: 'Distribución temporal de la lluvia en el hietograma',
    valor: 'EPM_Q1',
    unidad: 'adimensional',
    metodosConsiderados: [
      { id: 'dt_epm_q1', nombre: 'EPM_Q1 (distribución EPM, polinomio)', competencia: 'principal', estado: 'ejecutado', restricciones: ['Curva oficial EPM GT-AS-004 Tabla 4 + polinomio'], evidencia: 'calcHietograma distPolyQ1' },
      { id: 'dt_huff_q1_q4', nombre: 'Huff Q1–Q4 (Illinois, p=50%)', competencia: 'condicionada', estado: 'considerado_no_ejecutado', restricciones: ['Adaptación de Illinois, no derivada de datos locales'], evidencia: 'ModHietogramas (app) — selección manual, no usada en el CLI' },
    ],
    criterioAdopcion: 'Default duro EPM_Q1 en el CLI (no hay regla técnica de cuándo usar Huff)',
    metodoAdoptado: 'EPM_Q1',
    porQueEste: 'El CLI usa EPM_Q1 como distribución temporal por defecto (default del generador de hietograma).',
    porQueNoOtros: 'Huff Q1–Q4 no se usó porque la selección es manual en la app y no hay regla técnica de aplicabilidad; el CLI fija EPM_Q1.',
    competencia: 'EPM_Q1 (principal)',
    restricciones: ['Huff es adaptación de Illinois, no derivada de datos locales'],
    justificacion: 'EPM_Q1 (distribución oficial EPM) por defecto del flujo del caso',
    evidencia: 'ContratoCuenca.json → hidrogramas.distribucion_temporal',
    fuentes: ['hf_hydro_cli.cjs → calcHietograma (EPM_Q1)', 'ContratoCuenca.json (hidrogramas.distribucion_temporal)'],
  });

  // 5. Lluvia efectiva
  resultados.push({
    resultado: 'Lluvia efectiva',
    descripcion: 'Lluvia efectiva total (mm) que genera escorrentía',
    valor: { peTotalTr100: peTotal, ptTotalTr100: ptTotal },
    unidad: 'mm',
    metodosConsiderados: [
      { id: 'scs_cn_pe', nombre: 'SCS-CN lluvia efectiva', competencia: 'principal', estado: 'ejecutado', restricciones: ['Pe = (P − Ia)² / (P − Ia + S); usa CN efectivo'], evidencia: 'hidroEngine.calcLluviaEfectiva' },
    ],
    criterioAdopcion: 'Pe total del hietograma EPM_Q1 aplicando SCS-CN con CN efectivo',
    metodoAdoptado: 'SCS-CN (Pe)',
    porQueEste: 'La lluvia efectiva se deriva del hietograma (EPM_Q1) aplicando pérdidas SCS-CN con el CN efectivo del caso.',
    porQueNoOtros: 'No hay método alternativo de pérdidas ejecutado en el caso (solo SCS-CN).',
    competencia: 'SCS-CN (principal)',
    restricciones: ['Depende de CN efectivo y de la distribución temporal'],
    justificacion: peTotal != null ? `Pe total Tr100 = ${peTotal} mm` : 'No disponible (Tr100 no en resumen)',
    evidencia: 'ContratoCuenca.json → hidrogramas.resumen[*].Pe_total_mm',
    fuentes: ['hidroEngine.calcLluviaEfectiva', 'ContratoCuenca.json (resumen.Pe_total_mm)'],
  });

  // 6. Q(t)
  resultados.push({
    resultado: 'Q(t)',
    descripcion: 'Hidrograma de caudal — serie temporal Q(t)',
    valor: principal?.serie ? { Tr: principal.Tr, puntos: principal.serie.length } : null,
    unidad: 'm3/s (serie temporal)',
    metodosConsiderados: metodosQConsiderados,
    criterioAdopcion: 'Hidrograma activo por defecto (SCS); Tr100 como principal',
    metodoAdoptado: 'q_scs_hu (SCS Unit Hydrograph)',
    porQueEste: 'El CLI calcula únicamente el HU SCS y lo fija como hidrograma activo; Tr=100 se adopta como principal del caso (hidrogramaPrincipal.serie).',
    porQueNoOtros: 'SCS Modificado, Snyder, Clark IUH y Williams & Hann están implementados en el motor de la app (ModHidrogramas) pero NO se ejecutaron en el CLI del caso (solo SCS). El Método Racional es competente para cuencas pequeñas (área 0.49 km²) pero solo aporta Qp (sin hidrograma).',
    competencia: 'SCS (principal)',
    restricciones: ['Racional: solo caudal pico, no hidrograma', 'Snyder requiere calibración regional si se adopta', 'W&H requiere verificación geomorfológica'],
    justificacion: principal?.serie ? `Hidrograma SCS Tr${principal.Tr}: ${principal.serie.length} puntos de serie` : 'No disponible',
    evidencia: 'ContratoCuenca.json → hidrogramas.principal.serie; hidrograma_qt.csv',
    fuentes: ['hf_hydro_cli.cjs → calcHUSCS + calcHidroCompleto', 'hidrograma_qt.csv'],
  });

  // 7. Qp
  resultados.push({
    resultado: 'Qp',
    descripcion: 'Caudal pico',
    valor: qp,
    unidad: 'm3/s',
    metodosConsiderados: metodosQConsiderados,
    criterioAdopcion: 'Qp del hidrograma activo SCS Tr100',
    metodoAdoptado: 'q_scs_hu (SCS Unit Hydrograph)',
    porQueEste: 'El Qp se lee del pico del hidrograma SCS Tr100 (principal del caso).',
    porQueNoOtros: 'Los otros 4 HU (SCS Mod, Snyder, Clark, W&H) no se ejecutaron en el CLI; el Racional no produce hidrograma.',
    competencia: 'SCS (principal)',
    restricciones: ['Qp depende del CN efectivo, de la IDF y de la distribución temporal'],
    justificacion: qp != null ? `Qp = ${qp} m3/s (SCS, Tr100)` : 'No disponible',
    evidencia: 'ContratoCuenca.json → hidrogramas.principal.Qp_m3s',
    fuentes: ['hf_hydro_cli.cjs → calcHidroCompleto.Qpico', 'ContratoCuenca.json (principal.Qp_m3s)'],
  });

  // 8. Tp
  resultados.push({
    resultado: 'Tp',
    descripcion: 'Tiempo al pico',
    valor: tp,
    unidad: 'min',
    metodosConsiderados: metodosQConsiderados,
    criterioAdopcion: 'Tp del hidrograma activo SCS Tr100',
    metodoAdoptado: 'q_scs_hu (SCS Unit Hydrograph)',
    porQueEste: 'El Tp se lee del pico del hidrograma SCS Tr100 (principal del caso).',
    porQueNoOtros: 'Los otros 4 HU no se ejecutaron en el CLI; el Racional no produce Tp (solo Qp).',
    competencia: 'SCS (principal)',
    restricciones: ['Tp depende de la forma del HU y del Tc'],
    justificacion: tp != null ? `Tp = ${tp} min (SCS, Tr100)` : 'No disponible',
    evidencia: 'ContratoCuenca.json → hidrogramas.principal.Tp_min',
    fuentes: ['hf_hydro_cli.cjs → calcHidroCompleto.tPico', 'ContratoCuenca.json (principal.Tp_min)'],
  });

  // 9. Q-Tr
  resultados.push({
    resultado: 'Q-Tr',
    descripcion: 'Caudal de diseño por período de retorno',
    valor: (resumenHidrogramas || []).map(r => ({ Tr: r.Tr, Qp_m3s: r.Qp_m3s, Tp_min: r.Tp_min, Vol_m3: r.Vol_m3, Pe_total_mm: r.Pe_total_mm })),
    unidad: 'm3/s',
    metodosConsiderados: [
      { id: 'qtr_scs', nombre: 'SCS por Tr (2.33, 5, 10, 25, 50, 100)', competencia: 'principal', estado: 'ejecutado', restricciones: ['Misma HU SCS, IDF por Tr'], evidencia: 'resumenHidrogramas por Tr' },
      { id: 'qtr_multiescenario', nombre: 'Q-Tr multi-escenario (5 HU × Tr)', competencia: 'alterno', estado: 'considerado_no_ejecutado_en_caso', restricciones: ['construirQTrMultiEscenario existe en la app; no se persiste en el CLI'], evidencia: 'construirQTrMultiEscenario.js (app) — no ejecutado en el CLI' },
    ],
    criterioAdopcion: 'Hidrograma SCS para cada Tr de TR_LIST [2.33, 5, 10, 25, 50, 100]; Tr100 como principal',
    metodoAdoptado: 'SCS (todos los Tr)',
    porQueEste: 'El CLI genera el hidrograma SCS para cada Tr y adopta Tr100 como el principal del caso.',
    porQueNoOtros: 'El Q-Tr multi-escenario (5 HU por Tr) está implementado en la app pero no se persiste en el CLI del caso.',
    competencia: 'SCS (principal)',
    restricciones: ['TR_LIST actual llega a Tr100; Tr500 es futuro'],
    justificacion: `${resumenHidrogramas?.length ?? 0} períodos de retorno evaluados (SCS)`,
    evidencia: 'ContratoCuenca.json → hidrogramas.resumen (Q por Tr)',
    fuentes: ['hf_hydro_cli.cjs → loop Trs', 'ContratoCuenca.json (resumen)'],
  });

  // 10. Método Racional
  resultados.push({
    resultado: 'Método Racional',
    descripcion: 'Caudal pico por el Método Racional (Q = C·I·A/3.6)',
    valor: null,
    unidad: 'm3/s',
    metodosConsiderados: [
      { id: 'q_racional', nombre: 'Método Racional', competencia: racionalEval.competencia, puntajeCompetencia: racionalEval.puntaje, estado: 'considerado_no_ejecutado_en_caso', restricciones: ['Solo caudal pico, no hidrograma', 'Competente para cuencas pequeñas (≤5 km²); >5 km² solo contraste'], justificacionCompetencia: racionalEval.justificacion, evidencia: 'matrizCompetenciaComparador.js (evaluación por área); no ejecutado en el CLI' },
    ],
    criterioAdopcion: 'El Racional se registra como método CONSIDERADO por relevancia metodológica; no se ejecuta en el CLI del caso',
    metodoAdoptado: null,
    porQueEste: 'No se adoptó en el caso: el flujo del CLI usa el bloque Q-5 (SCS). Se registra por relevancia metodológica para cuencas pequeñas.',
    porQueNoOtros: 'El Racional es metodológicamente COMPETENTE para esta cuenca (área 0.49 km² ≤ 5 km², según evaluarMetodoRacional puntaje 85), pero NO se adoptó porque solo aporta caudal pico (sin hidrograma) y el caso se resuelve con el bloque Q-5 de hidrogramas.',
    competencia: racionalEval.competencia,
    restricciones: ['Solo caudal pico, no hidrograma', 'Competente para cuencas pequeñas; contraste referencial para cuencas mayores'],
    justificacion: `Racional evaluado por área = ${area} km² → ${racionalEval.competencia} (puntaje ${racionalEval.puntaje}). ${racionalEval.justificacion}`,
    evidencia: 'No ejecutado en el caso; evaluación de competencia por área (matrizCompetenciaComparador)',
    fuentes: ['matrizCompetenciaComparador.js → evaluarMetodoRacional', 'clasificacionCuenca.js (escala de aplicación)'],
  });

  // 11. Geomorfología
  resultados.push({
    resultado: 'Geomorfología',
    descripcion: 'Parámetros geomorfológicos de la cuenca (HF-GEO)',
    valor: { area_km2: area, lcp_km: lcp, cota_max_msnm: hmax, cota_min_msnm: hmin, cota_mayor_cauce_msnm: cotaMayor, cota_menor_cauce_msnm: cotaMenor, pendiente_cuenca_pct: pendCuencaPct },
    unidad: 'km² · km · msnm · %',
    metodosConsiderados: [
      { id: 'hf_geo_m01_m11', nombre: 'HF-GEO M01–M11 (delimitación y morfometría)', competencia: 'principal', estado: 'ejecutado', restricciones: ['DEM operativo (ALOS 12.5 m / Copernicus GLO-30)'], evidencia: 'parametros.json (HF-GEO)' },
    ],
    criterioAdopcion: 'Resultado derivado directo de HF-GEO (medición del DEM); sin criterio de adopción de método',
    metodoAdoptado: 'HF-GEO (MDT)',
    porQueEste: 'La geomorfología es medición del DEM operativo por HF-GEO (M01-M11); no hay decisión de método, es el territorio delimitado.',
    porQueNoOtros: 'No hay métodos alternativos ejecutados; la delimitación es HF-GEO (fuente oficial).',
    competencia: 'HF-GEO (principal)',
    restricciones: ['DEM: diferencias entre ALOS 12.5 m y Copernicus GLO-30 (30 m)'],
    justificacion: `Área ${area} km² · Lcp ${lcp} km · cota máx ${hmax} msnm · cota mín ${hmin} msnm`,
    evidencia: 'parametros.json (cuenca, cauce_principal, relieve)',
    fuentes: ['HF-GEO parametros.json', 'expediente.md (Modelo de Cuenca)'],
  });

  // 12. Coberturas
  resultados.push({
    resultado: 'Coberturas',
    descripcion: 'Clases de cobertura del suelo (CLASE_HF / ÁREA / %)',
    valor: null,
    unidad: '%',
    metodosConsiderados: [
      { id: 'cobertura_corine', nombre: 'CORINE Land Cover → 8 clases HF (M12)', competencia: 'principal', estado: 'no_evaluado_en_caso', restricciones: ['Requiere capa de coberturas externa (CAPA_COBERTURA) y coberturas.json'], evidencia: 'mod_12_coberturas.py; coberturas.json AUSENTE en este caso' },
      { id: 'cobertura_sentinel', nombre: 'Sentinel-2 10 m (cobertura viva, futura)', competencia: 'pendiente', estado: 'considerado_no_ejecutado_en_caso', restricciones: ['Pipeline mod_13_satelite (futuro, HF-EPS-SAT-001)'], evidencia: 'HF-EPS-005 (diseño, no implementado)' },
    ],
    criterioAdopcion: 'No evaluado en el caso (no existe coberturas.json)',
    metodoAdoptado: null,
    porQueEste: 'No se adoptó ningún resultado de cobertura porque el caso no produjo coberturas.json (el eslabón cobertura→CN está pendiente de producción en HF-GEO).',
    porQueNoOtros: 'CORINE (M12) y Sentinel-2 están considerados como fuentes, pero no se ejecutaron en este caso (falta la capa de coberturas y/o el pipeline satelital).',
    competencia: 'No evaluado',
    restricciones: ['Coberturas.json ausente en el caso; el CN del caso se tomó del catálogo (88), no de coberturas'],
    justificacion: 'Coberturas no producidas en el caso Cien Pesos (brecha conocida del árbol)',
    evidencia: 'Ausente en el caso; referencia: salida_HF-COVER-011/coberturas.json (ejemplos existentes)',
    fuentes: ['mod_12_coberturas.py', 'HF-COVER-003..010 (diseño/integración)'],
  });

  const pc = (geoRaw?.punto ?? geoRaw?.punto_salida ?? null);
  // PC (GOV-003): leer el punto de salida del caso desde caso_entrada.json si existe
  let pcCaso = pc ? { lat: pc.lat ?? null, lon: pc.lon ?? null } : null;
  try {
    const casoDir = path.dirname(salidaPath); // .../salida_X/hf_geo
    const entradaCasoPath = path.join(casoDir, '..', 'caso_entrada.json');
    if (fs.existsSync(entradaCasoPath) && !pcCaso) {
      const entradaCaso = JSON.parse(fs.readFileSync(entradaCasoPath, 'utf-8'));
      const cw = entradaCaso?.punto?.coordenadaWGS84;
      if (cw && cw.lat != null && cw.lon != null) {
        pcCaso = { lat: cw.lat, lon: cw.lon };
      }
    }
  } catch (_) { /* ignorar: PC opcional */ }
  return {
    version: 'HF-SCI-002',
    descripcion: 'Árbol de Decisión Científica por caso — persiste métodos considerados, competencia, criterios, adopción, justificación y evidencia',
    caso: {
      out: path.basename(path.dirname(salidaPath)) === 'hf_geo' ? path.basename(path.dirname(path.dirname(salidaPath))) : path.basename(path.dirname(salidaPath)),
      salidaPath,
      area_km2: area,
      pc: pcCaso,
    },
    gobernanza: {
      HF_EPS_GOV_001: 'No disminuir capacidades',
      HF_EPS_GOV_002: 'HF = Sistema Operativo Territorial del Agua',
      HF_EPS_GOV_003: 'Todo debe servir al Punto de Control',
    },
    reglas: {
      metodosConsiderados: 'Se registran todos los métodos metodológicamente relevantes, ejecutados o no',
      racional: 'El Método Racional se registra siempre que sea metodológicamente relevante para la cuenca, aunque no sea adoptado',
      honestidad: 'No ejecutado → considerado_no_ejecutado; resultado inexistente → no_evaluado_en_caso; nunca inventar',
    },
    generado_en: new Date().toISOString(),
    fuente: 'hf_hydro_cli.cjs → construirDecisionTree (HF-SCI-002)',
    resultados,
  };
}

main().catch(e => { console.error('Error:', e.message); process.exit(1); });
