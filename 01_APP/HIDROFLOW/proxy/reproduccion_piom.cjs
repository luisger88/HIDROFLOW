/**
 * reproduccion_piom.cjs — decisión 47 (R4-C3-8): reproducción de la corrida 3 del PIOM La Iguaná y atribución.
 *
 *   node proxy/reproduccion_piom.cjs --cn-gobernado 69.1476 --cn-origen "CN de C3 (provisional)"
 *        [--parametros docs/hidrologia/R4_C3/salidas/parametros_IGUANA.json] [--lcp-div 15.6665] [--salida X.json]
 *
 * 47a (equivalencia de cálculo) es una prueba: proxy/tests/reproduccion_piom_c3_8.test.cjs. Es la verificación
 *   del motor.
 * 47b (reproducción numérica de Q100 = 473,56 m³/s): CERRADA, estado "cerrada_fuente_historica_no_disponible"
 *   (HF_CONTRASTE_IGUANA → corrida_3.estado_47b): la IDF San Cristóbal 2701046 (EEPPM 1990), citada en el PIOM
 *   p. 2-74, no tiene registro verificable disponible. No es ejecutable por diseño y reproducir numéricamente el
 *   PIOM no es objetivo. Este ejecutor no la corre.
 * Atribución: con FORZANTE SUSTITUTO declarado (IDF San Cristóbal de HF_IDF_RED_EPM_2024, ARF en barrido 0,80-1,00,
 *   r = 0,5 en el caso base). Ningún resultado de aquí es "reproducción PIOM". El ARF de Chow, Maidment y Mays
 *   (1994) p. 464, Fig. 14.1.3, sirve solo para leer este barrido; su uso en el motor de diseño es una decisión
 *   futura, no de R4-C3-8.
 *
 * Modelo de la corrida 3 (decisión 47 de Ingeniería BIAR): árbol anidado de la tabla 2.15 (hojas + resto de cada
 * microcuenca con los parámetros de su fila + intercuenca residual); CN e Ia por subcuenca (tabla 2.16; CN vacío
 * → banda 60-80); residual sin dato: CN en [80; 98] (98 = cota física de suelo urbano impermeable, no dato del
 * PIOM), Ia en [5; 8] mm, Tc Kirpich del cauce principal calculado por el motor desde el DEM (derivado); HU SCS
 * NEH-630 (tlag = 0,6·Tc); tránsito Lag = Tc de cada microcuenca hasta la salida (p. 2-80); sin sedimentos
 * (volumen sin cifra en la fuente: resultado "sin sedimentos"); tránsito del cauce principal entre confluencias
 * sin cifra → 0 (cota superior).
 */
const fs = require('fs');
const path = require('path');
const ci = require('./contraste_iguana.cjs');
const { resolverEstacion, cargarRed } = require('./idf_estaciones.cjs');

const APP = path.resolve(__dirname, '..');
const REPO = path.resolve(APP, '..', '..');
const Q100_PIOM = 473.56;
const ETIQUETA = 'atribución con forzante sustituto (NO es reproducción PIOM)';
const DT_CALC_MIN = 0.2;

async function modulos() {
  const rp = await import('file://' + path.join(APP, 'src', 'dominio', 'reproduccionPiom.js'));
  const dist = await import('file://' + path.join(APP, 'src', 'dominio', 'distEpmGtAs004.js'));
  const engine = await import('file://' + path.join(APP, 'src', 'services', 'hidroEngine.js'));
  return { rp, dist, engine };
}

/** Tc del motor (promedio de métodos, decisión 42) y Kirpich, desde parametros.json de HF-GEO. */
function tcMotor(engine, rp, geo, lcpDivKm) {
  const cu = geo.cuenca || {}, cp = geo.cauce_principal || {}, rl = geo.relieve || {};
  const params = {
    longitud_cauce: cp.lcp_km, area: cu.area_km2, pendiente_cuenca: 34, cota_max: rl.hmax_msnm,
    cota_min: rl.hmin_msnm, cota_mayor_cauce: cp.cota_max_cauce_msnm, cota_menor_cauce: cp.cota_min_cauce_msnm,
    CN: 70, longitud_cauce_hasta_divisoria: lcpDivKm,
  };
  const lista = engine.calcTc(params);
  // El motor no tiene una entrada "Kirpich": la de California Culverts (1942), 0,0195·(L³/H)^0,385, es la misma
  // fórmula, con L = Lcp_div y H = desnivel del relieve (hmax − hmin) del DEM. Se comprueba con tcKirpichMin.
  const dh = rl.hmax_msnm - rl.hmin_msnm;
  const kirMin = rp.tcKirpichMin(lcpDivKm, dh);
  const cal = lista.find(r => /california/i.test(r.m));
  if (!cal || Math.abs(cal.min / kirMin - 1) > 1e-3) {
    throw new ci.ContrasteIguanaError(`Kirpich ${kirMin} min no coincide con ${cal?.m} ${cal?.min} min del motor`);
  }
  return { areaKm2: cu.area_km2, promedioH: engine.resumirTc(lista).promedio_h, kirpichH: cal.min / 60,
    metodoKirpich: `Kirpich (= ${cal.m} del motor: L = Lcp_div ${lcpDivKm} km, H = ${+dh.toFixed(1)} m)`,
    lcpKm: cp.lcp_km, desnivelM: dh };
}

function construirModelo(arbol, o) {
  const miembro = (m) => ({ areaKm2: m.area_centesimas_km2 / 100, tcH: m.tc_centesimas_h / 100,
    cn: o.cnUniforme ?? (m.cn ?? o.cnNull), iaMm: o.iaExplicita ? m.ia_mm : null });
  return {
    grupos: arbol.grupos.map(g => ({ lagMin: o.transito ? (g.tc_centesimas_h / 100) * 60 : 0,
      miembros: g.miembros.map(miembro) })),
    directos: [{ areaKm2: arbol.residual_centesimas_km2 / 100, tcH: o.tcResidualH, cn: o.cnUniforme ?? o.cnRes,
      iaMm: o.iaExplicita ? o.iaRes : null }],
  };
}

async function correr(argv) {
  const get = (n, d = null) => { const i = argv.indexOf('--' + n); return i >= 0 ? argv[i + 1] : d; };
  const cnGob = Number(get('cn-gobernado'));
  const cnOrigen = get('cn-origen');
  if (!(cnGob > 0 && cnGob <= 100) || !cnOrigen) {
    throw new ci.ContrasteIguanaError('--cn-gobernado <valor> y --cn-origen <texto> son obligatorios (paso CN de la atribución)');
  }
  const rutaGeo = path.resolve(get('parametros', path.join(REPO, 'docs', 'hidrologia', 'R4_C3', 'salidas', 'parametros_IGUANA.json')));
  const lcpDiv = Number(get('lcp-div', NaN));
  if (!(lcpDiv > 0)) throw new ci.ContrasteIguanaError('--lcp-div <km> es obligatorio (Lcp_div de HF_LCP_DIV_DEFINITION_001)');
  const { rp, dist, engine } = await modulos();
  const doc = ci.cargar();
  const arbol = ci.arbolSubcuencas(doc);
  if (!arbol.cierre_ok) throw new ci.ContrasteIguanaError(`cierre de área ${arbol.cierre_area_rel}`);
  const geo = JSON.parse(fs.readFileSync(rutaGeo, 'utf-8'));
  const tc = tcMotor(engine, rp, geo, lcpDiv);
  const est = resolverEstacion('SAN CRISTOBAL');
  const red = cargarRed().red;
  const params = est.est.params;
  const total = doc.cuenca_total;
  const tcKirpichTotalH = rp.tcKirpichMin(total.longitud_canal_centesimas_km / 100, total.cota_max_m - total.cota_min_m) / 60;

  const BASE = { tipo: 'chicago', durMin: 120, dtBloque: 10, r: 0.5, arf: 1, dtCalc: DT_CALC_MIN,
    modelo: 'semidistribuido', transito: true, iaExplicita: true, cnUniforme: null, cnNull: 70, cnRes: 89, iaRes: 6.5,
    tcResidualH: tc.kirpichH, areaAgregadoKm2: total.area_centesimas_km2 / 100, tcAgregadoH: tcKirpichTotalH };

  const q = (c, Tr = 100) => {
    let dtCalc = c.dtCalc;
    let inc;
    if (c.tipo === 'chicago') {
      inc = rp.refinar(rp.hietogramaChicago({ params, Tr, durMin: c.durMin, dtBloqueMin: c.dtBloque, r: c.r, arf: c.arf }),
        c.dtBloque, dtCalc);
    } else {
      const n = Math.round(c.durMin / dtCalc);
      dtCalc = c.durMin / n;
      inc = rp.hietogramaPorcentaje({ params, Tr, durMin: c.durMin, dtBloqueMin: dtCalc,
        pAcumPct: dist.porcentajeAcumuladoTabla, arf: c.arf });
    }
    if (c.modelo === 'agregado') {
      return rp.simularArbol({ directos: [{ areaKm2: c.areaAgregadoKm2, tcH: c.tcAgregadoH, cn: c.cnUniforme,
        iaMm: c.iaExplicita ? c.iaAgregado : null }], incrementos: inc, dtMin: dtCalc }).qp;
    }
    return rp.simularArbol({ ...construirModelo(arbol, c), incrementos: inc, dtMin: dtCalc }).qp;
  };
  const r2 = (x) => Math.round(x * 100) / 100;

  // ── Atribución acumulada: cada paso sustituye una entrada del PIOM por la de HidroFlow ──
  const pasos = [
    ['base', 'Caso base: entradas del PIOM con forzante sustituto (Chicago 2 h, bloques 10 min, r 0,5, ARF 1,0; '
      + 'CN vacíos 70 y residual CN 89 / Ia 6,5 mm, centros de banda)', {}],
    ['ia', 'Ia fija del PIOM (5-8 mm) → Ia = 0,2·S', { iaExplicita: false }],
    ['cn', `CN del PIOM por subcuenca → CN gobernado ${cnGob} (${cnOrigen})`, { cnUniforme: cnGob }],
    ['agregado', 'Semidistribuido (27 hojas + intercuenca residual, tránsito Lag) → cuenca única de 50,99 km² con Tc Kirpich de la '
      + 'tabla 2.15 (L 16,57 km, ΔH 1670 m)', { modelo: 'agregado' }],
    ['area', `Área PIOM 50,99 km² → área HidroFlow ${tc.areaKm2} km² (parametros.json)`, { areaAgregadoKm2: tc.areaKm2 }],
    ['tc', `Tc Kirpich ${r2(tcKirpichTotalH * 60)} min → Tc gobernado HidroFlow ${r2(tc.promedioH * 60)} min `
      + '(promedio de métodos, provisional por la decisión 42)', { tcAgregadoH: tc.promedioH }],
    ['tormenta', 'Chicago 2 h / Δt 10 min → GT-AS-004 tabla 4 con D = Tc (decisiones 34 y 38)',
      { tipo: 'gtas004', durMin: tc.promedioH * 60 }],
  ];
  let c = { ...BASE };
  let prev = null;
  const acumulada = [];
  for (const [id, cambio, mod] of pasos) {
    c = { ...c, ...mod };
    const v = q(c);
    acumulada.push({ paso: id, cambio, q100_m3s: r2(v), delta_m3s: prev == null ? null : r2(v - prev),
      delta_pct: prev == null ? null : r2(100 * (v - prev) / prev) });
    prev = v;
  }
  const q0 = q(BASE);
  const individuales = [
    ['ia', 'Ia fija → 0,2·S', { iaExplicita: false }],
    ['cn', `CN PIOM → CN gobernado ${cnGob}`, { cnUniforme: cnGob }],
    ['tormenta', 'Chicago → GT-AS-004 tabla 4 (misma D = 120 min)', { tipo: 'gtas004' }],
    ['agregado', 'Semidistribuido → agregado (CN e Ia ponderados por área, Tc Kirpich de la tabla 2.15)', null],
    ['sin_transito', 'Con tránsito Lag → sin tránsito', { transito: false }],
  ].map(([id, cambio, mod]) => {
    let v;
    if (mod) v = q({ ...BASE, ...mod });
    else {
      const hojas = construirModelo(arbol, BASE);
      const todos = [...hojas.grupos.flatMap(g => g.miembros), ...hojas.directos];
      const A = todos.reduce((s, m) => s + m.areaKm2, 0);
      const cnP = todos.reduce((s, m) => s + m.areaKm2 * m.cn, 0) / A;
      const iaP = todos.reduce((s, m) => s + m.areaKm2 * m.iaMm, 0) / A;
      v = q({ ...BASE, modelo: 'agregado', cnUniforme: cnP, iaAgregado: iaP });
    }
    return { sustitucion: id, cambio, q100_m3s: r2(v), delta_m3s: r2(v - q0), delta_pct: r2(100 * (v - q0) / q0) };
  });

  // ── Bandas de lo que la fuente no cuantifica, barridos y discretización ──
  const qMin = q({ ...BASE, cnNull: 60, cnRes: 80, iaRes: 8 });
  const qMax = q({ ...BASE, cnNull: 80, cnRes: 98, iaRes: 5 });
  const arf = [0.8, 0.85, 0.9, 0.95, 1].map(a => ({ arf: a, q100_m3s: r2(q({ ...BASE, arf: a })) }));
  const rr = [0.3, 0.4, 0.5, 0.6].map(x => ({ r: x, q100_m3s: r2(q({ ...BASE, r: x })) }));
  const disc = [0.2, 1, 2, 5, 10].map(d => ({ dt_calculo_min: d, q100_m3s: q({ ...BASE, dtCalc: d }) }));
  const tol = Math.max(...disc.map(d => Math.abs(d.q100_m3s / disc[0].q100_m3s - 1)));

  return {
    version: 'R4-C3-8', decision: 47, etiqueta: ETIQUETA,
    dato: { archivo: `${ci.IDENTIFICADOR}.json`, sha256_contenido: doc.sha256_contenido },
    forzante_sustituto: { idf: `${red.nombre} (sha256 ${red.sha256})`, estacion: `${est.nombre} ${est.codigo}`,
      chicago_r_base: 0.5, arf_base: 1, dt_bloque_min: 10, dt_calculo_min: DT_CALC_MIN,
      nota: 'sustituye a la IDF EEPPM 1990 (sin registro verificable) y al ARF de Chow p. 464 (sin valor en el '
        + 'PIOM); el ARF de Chow (1994) Fig. 14.1.3 se usa solo para leer el barrido de ARF de la atribución' },
    arbol: { hojas: arbol.hojas.length, residual_km2: arbol.residual_centesimas_km2 / 100,
      residual_fraccion: r2(100 * arbol.residual_fraccion) / 100, cierre_area_rel: arbol.cierre_area_rel,
      tc_residual_min: r2(tc.kirpichH * 60), tc_residual_origen: `${tc.metodoKirpich} del cauce principal (motor, `
        + `${path.basename(rutaGeo)}): derivado, no dato del PIOM` },
    '47a': { estado: 'prueba', verificacion_del_motor: true,
      prueba: 'proxy/tests/reproduccion_piom_c3_8.test.cjs (motor frente a referencia independiente)' },
    '47b': {
      estado: doc.corrida_3.estado_47b.estado, ejecutable: false,
      motivo: doc.corrida_3.estado_47b.motivo, cita: doc.corrida_3.estado_47b.cita,
      q100_piom_m3s: Q100_PIOM, no_publicado_en_fuente: doc.corrida_3.faltantes_47b,
      criterio_que_habria_aplicado: 'Q100 mín ≤ 473,56 ≤ Q100 máx·(1 + tolerancia), con las bandas de CN/Ia sin dato '
        + 'y la IDF y el ARF de la fuente; resultado "sin sedimentos" (el volumen de la p. 2-82 no tiene cifra) y sin '
        + 'tránsito del cauce principal. Queda solo como registro: la 47b está cerrada.',
      tolerancia_discretizacion: r2(1e4 * tol) / 1e4,
      tolerancia_justificacion: 'máxima diferencia relativa de Q100 al pasar el Δt de cálculo de 0,2 min a 1, 2, 5 y 10 '
        + 'min (el intervalo de cálculo del HEC-HMS no está en la fuente; el del hietograma es 10 min)',
      con_forzante_sustituto: { etiqueta: ETIQUETA, q100_min_m3s: r2(qMin), q100_max_m3s: r2(qMax),
        q100_piom_dentro: Q100_PIOM >= qMin && Q100_PIOM <= qMax * (1 + tol) },
    },
    atribucion: { etiqueta: ETIQUETA, acumulada, individuales_desde_base: individuales },
    sensibilidades: { arf, chicago_r: rr,
      discretizacion: disc.map(d => ({ ...d, q100_m3s: r2(d.q100_m3s) })),
      bandas: { q100_min_m3s: r2(qMin), q100_max_m3s: r2(qMax),
        min: 'CN vacíos 60, residual CN 80 / Ia 8 mm', max: 'CN vacíos 80, residual CN 98 / Ia 5 mm' } },
  };
}

async function main() {
  const argv = process.argv.slice(2);
  try {
    const r = await correr(argv);
    const i = argv.indexOf('--salida');
    const txt = JSON.stringify(r, null, 2);
    if (i >= 0) fs.writeFileSync(argv[i + 1], txt, 'utf-8');
    else console.log(txt);
  } catch (e) {
    console.error(`ERROR: ${e.message}`);
    process.exitCode = 2;
  }
}

if (require.main === module) main();

module.exports = { correr, construirModelo, Q100_PIOM, ETIQUETA };
