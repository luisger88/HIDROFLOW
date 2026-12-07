/**
 * idf_estaciones.cjs — Estaciones IDF del motor y regla de selección (R4-C2a).
 *
 * Regla C2a (estricta): la estación IDF la impone el usuario en cada corrida.
 *   - Sin estación → error con la lista de estaciones y su procedencia.
 *   - Nombre comparado sin distinguir mayúsculas, tildes ni espacios repetidos;
 *     sin coincidencias parciales. Desconocido → error con la lista.
 *   - Thiessen (C2b) queda bloqueado hasta disponer de la fuente EPM 2025 cotejada.
 *
 * Procedencia (los valores k-n-c y coordenadas NO se modifican aquí):
 *   - GOBERNADA: está en 07_TOOLBOX/datos_gobernados/HF_IDF_001.json; sus k-n-c se
 *     verifican contra ese JSON al cargar y cualquier diferencia es un error.
 *   - PDF_EPM_NO_GOBERNADA: transcrita del PDF de EPM, sin artefacto gobernado.
 *   - ESTIMADA: valores de referencia estimados (fuente "REF"); se advierte.
 *
 * Uso como CLI (lo llama hidroflow_cli.py antes de HF-GEO):
 *   node idf_estaciones.cjs --listar
 *   node idf_estaciones.cjs --validar "<nombre>"   → JSON en stdout, código 0;
 *                                                     error en stderr, código 2.
 */

const fs = require('fs');
const path = require('path');

// ═══════════════════════════════════════════════════════
// IDF — ESTACIONES EPM (9 estaciones, Valle de Aburrá)
// Tabla trasladada sin cambios desde hf_hydro_cli.cjs (R4-C2a). NO es dato gobernado.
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

const PROCEDENCIA = {
  GOBERNADA: 'GOBERNADA',
  PDF: 'PDF_EPM_NO_GOBERNADA',
  ESTIMADA: 'ESTIMADA',
};

class EstacionIDFError extends Error {
  constructor(codigo, mensaje) {
    super(mensaje);
    this.name = 'EstacionIDFError';
    this.codigo = codigo; // ESTACION_REQUERIDA | ESTACION_DESCONOCIDA | IDF_GOBERNADA_INCONSISTENTE
  }
}

function rutaIdfGobernado() {
  const dir = process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'datos_gobernados');
  return path.join(dir, 'HF_IDF_001.json');
}

/** Mayúsculas, sin tildes, espacios colapsados. No admite coincidencias parciales. */
function normalizarNombre(s) {
  return String(s ?? '')
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .toUpperCase().replace(/\s+/g, ' ').trim();
}

let _cache = null;

/**
 * Carga la tabla con su procedencia y verifica las estaciones gobernadas
 * contra HF_IDF_001.json (k-n-c por Tr). Cualquier diferencia → error.
 */
function cargarEstaciones() {
  if (_cache) return _cache;
  const ruta = rutaIdfGobernado();
  let gob;
  try {
    gob = JSON.parse(fs.readFileSync(ruta, 'utf-8'));
  } catch (e) {
    throw new EstacionIDFError('IDF_GOBERNADA_INCONSISTENTE',
      `No se pudo leer el IDF gobernado ${ruta}: ${e.message}`);
  }
  const adoptada = gob?.estacion_adoptada;
  const gobernadas = new Map();
  if (adoptada?.nombre) gobernadas.set(normalizarNombre(adoptada.nombre), adoptada);

  for (const [clave, g] of gobernadas) {
    const nombreTabla = Object.keys(ESTACIONES_EPM).find(n => normalizarNombre(n) === clave);
    if (!nombreTabla) {
      throw new EstacionIDFError('IDF_GOBERNADA_INCONSISTENTE',
        `La estación gobernada '${g.nombre}' (${ruta}) no está en la tabla de estaciones del motor.`);
    }
    const tabla = ESTACIONES_EPM[nombreTabla].params;
    const trsTabla = Object.keys(tabla).map(Number).sort((a, b) => a - b).join(',');
    const trsGob = Object.keys(g.params || {}).map(Number).sort((a, b) => a - b).join(',');
    const difs = [];
    if (trsTabla !== trsGob) difs.push(`Tr tabla [${trsTabla}] ≠ Tr gobernado [${trsGob}]`);
    for (const tr of Object.keys(tabla)) {
      const pg = g.params?.[tr];
      if (!pg) continue;
      for (const p of ['k', 'n', 'c']) {
        if (Number(tabla[tr][p]) !== Number(pg[p])) difs.push(`Tr=${tr} ${p}: tabla ${tabla[tr][p]} ≠ gobernado ${pg[p]}`);
      }
    }
    if (difs.length) {
      throw new EstacionIDFError('IDF_GOBERNADA_INCONSISTENTE',
        `Los k-n-c de '${nombreTabla}' no coinciden con ${ruta}:\n  - ${difs.join('\n  - ')}`);
    }
  }

  const lista = Object.entries(ESTACIONES_EPM).map(([nombre, est]) => {
    let procedencia, nota = null;
    if (gobernadas.has(normalizarNombre(nombre))) procedencia = PROCEDENCIA.GOBERNADA;
    else if (est.fuente === 'REF') procedencia = PROCEDENCIA.ESTIMADA;
    else procedencia = PROCEDENCIA.PDF;
    if (procedencia === PROCEDENCIA.GOBERNADA) nota = 'k-n-c verificados contra HF_IDF_001.json';
    else if (!est.codigo || est.codigo === '--') nota = 'sin código';
    return { nombre, clave: normalizarNombre(nombre), codigo: est.codigo, procedencia, nota, est };
  });
  _cache = { lista, rutaGobernado: ruta };
  return _cache;
}

function textoEstacionesDisponibles() {
  const { lista } = cargarEstaciones();
  return 'Estaciones disponibles (nombre · código · procedencia):\n' + lista.map(e =>
    `  - ${e.nombre} · ${e.codigo} · ${e.procedencia}${e.nota && e.procedencia !== PROCEDENCIA.GOBERNADA ? ` (${e.nota})` : ''}`
  ).join('\n');
}

function mensajeEstacionRequerida() {
  return 'Falta la estación IDF (--estacion). R4-C2a: no hay estación por defecto ni se hereda de un '
    + 'ContratoCuenca previo; la ponderación por Thiessen (C2b) está bloqueada hasta disponer de la '
    + 'fuente EPM 2025 cotejada. Indique una estación explícita.\n' + textoEstacionesDisponibles();
}

/**
 * Resuelve la estación impuesta por el usuario. Devuelve
 * { nombre, entrada, codigo, procedencia, nota, advertencias, est }.
 */
function resolverEstacion(entrada) {
  const { lista } = cargarEstaciones();
  const clave = normalizarNombre(entrada);
  if (!clave) throw new EstacionIDFError('ESTACION_REQUERIDA', mensajeEstacionRequerida());
  const e = lista.find(x => x.clave === clave);
  if (!e) {
    throw new EstacionIDFError('ESTACION_DESCONOCIDA',
      `Estación IDF desconocida: '${entrada}'. No se admiten nombres parciales.\n` + textoEstacionesDisponibles());
  }
  const advertencias = [];
  if (e.procedencia === PROCEDENCIA.ESTIMADA) {
    advertencias.push(`ESTIMADA: los k-n-c de ${e.nombre} son valores de referencia estimados (fuente REF), no transcritos de la fuente EPM ni gobernados.`);
  }
  return {
    nombre: e.nombre, entrada: String(entrada), codigo: e.codigo,
    procedencia: e.procedencia, nota: e.nota, advertencias, est: e.est,
  };
}

module.exports = {
  ESTACIONES_EPM, PROCEDENCIA, EstacionIDFError,
  normalizarNombre, cargarEstaciones, resolverEstacion,
  textoEstacionesDisponibles, mensajeEstacionRequerida,
};

// ── CLI ──
if (require.main === module) {
  const args = process.argv.slice(2);
  try {
    if (args[0] === '--listar') {
      console.log(textoEstacionesDisponibles());
    } else if (args[0] === '--validar') {
      const r = resolverEstacion(args[1]);
      const { est, ...sinParams } = r;
      console.log(JSON.stringify(sinParams));
    } else {
      console.error('Uso: node idf_estaciones.cjs --listar | --validar "<nombre>"');
      process.exit(64);
    }
  } catch (e) {
    console.error(e.message);
    process.exit(e instanceof EstacionIDFError ? 2 : 1);
  }
}
