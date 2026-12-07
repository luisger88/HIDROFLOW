/**
 * idf_estaciones.cjs — Red IDF del motor y regla de selección (R4-C2b-2).
 *
 * Fuente única: 07_TOOLBOX/datos_gobernados/HF_IDF_RED_EPM_2024.json (red oficial
 * EPM, curvas del 2024-11-05), generado por build_idf_red_epm_2024.py. No hay
 * tabla interna: k-n-c y coordenadas se leen de ese archivo y se registra su
 * SHA-256. Solo participan las estaciones con `admisible: true`
 * (R4_CRITERIOS_HIDROLOGICOS.md §C2, criterio de Ingeniería BIAR).
 *
 * Selección (C2b):
 *   - Con estación impuesta (--estacion): debe ser admisible; w = 1,
 *     criterio_estacion = "usuario". Nombre desconocido o no admisible → error con
 *     la lista. Se acepta el nombre de la curva, el de la tabla de coordenadas o el
 *     código, sin distinguir mayúsculas, tildes ni espacios; sin coincidencias parciales.
 *   - Sin estación: ponderación por Thiessen (hf_geo/thiessen_idf.py) → pesos que
 *     se validan aquí con validarPesos().
 *
 * HF_IDF_001.json deja de ser fuente de la estación: es dato histórico del
 * expediente gobernado de La Iguana.
 *
 * Uso como CLI (lo llama hidroflow_cli.py):
 *   node idf_estaciones.cjs --listar
 *   node idf_estaciones.cjs --validar "<nombre>"   → JSON en stdout, código 0;
 *                                                     error en stderr, código 2.
 *   node idf_estaciones.cjs --red                  → JSON con archivo, sha256 y red.
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ARCHIVO_RED = 'HF_IDF_RED_EPM_2024.json';
const TOL_SUMA_PESOS = 1e-9;

class EstacionIDFError extends Error {
  constructor(codigo, mensaje) {
    super(mensaje);
    this.name = 'EstacionIDFError';
    // ESTACION_REQUERIDA | ESTACION_DESCONOCIDA | ESTACION_NO_ADMISIBLE |
    // PESOS_INVALIDOS | RED_IDF_INVALIDA
    this.codigo = codigo;
  }
}

function rutaRed() {
  const dir = process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'datos_gobernados');
  return path.join(dir, ARCHIVO_RED);
}

/** Mayúsculas, sin tildes, '_' y espacios (incluido NBSP) colapsados. */
function normalizarNombre(s) {
  return String(s ?? '')
    .replace(/[ _]/g, ' ')
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .toUpperCase().replace(/\s+/g, ' ').trim();
}

let _cache = null;

/**
 * Carga la red oficial. Devuelve { red, estaciones (admisibles), noAdmisibles }.
 * Cualquier inconsistencia del archivo → RED_IDF_INVALIDA.
 */
function cargarRed() {
  if (_cache) return _cache;
  const ruta = rutaRed();
  let bytes, doc;
  try {
    bytes = fs.readFileSync(ruta);
    doc = JSON.parse(bytes.toString('utf-8'));
  } catch (e) {
    throw new EstacionIDFError('RED_IDF_INVALIDA', `No se pudo leer la red IDF ${ruta}: ${e.message}`);
  }
  const fechas = doc.fecha_curvas || [];
  if (doc.identificador !== 'HF_IDF_RED_EPM_2024' || fechas.length !== 1 || !Array.isArray(doc.estaciones)) {
    throw new EstacionIDFError('RED_IDF_INVALIDA',
      `${ruta}: se esperaba HF_IDF_RED_EPM_2024 con una sola fecha de curva y la lista de estaciones.`);
  }
  const red = {
    nombre: `EPM ${fechas[0]}`,
    archivo: `07_TOOLBOX/datos_gobernados/${ARCHIVO_RED}`,
    sha256: crypto.createHash('sha256').update(bytes).digest('hex'),
    sha256_contenido: doc.sha256_contenido ?? null,
    ecuacion: doc.ecuacion?.forma ?? null,
    rango_duraciones_h: (doc.ecuacion?.rango_duraciones_publicado_min || []).map(m => m / 60),
    dominio_thiessen: doc.dominio_thiessen ?? null,
  };
  const estaciones = [];
  const noAdmisibles = [];
  for (const e of doc.estaciones) {
    const params = {};
    for (const [tr, p] of Object.entries(e.params || {})) {
      if (![p.k, p.n, p.c].every(Number.isFinite)) {
        throw new EstacionIDFError('RED_IDF_INVALIDA', `${ruta}: k-n-c no numéricos en ${e.codigo} Tr=${tr}`);
      }
      params[tr] = { k: p.k, n: p.n, c: p.c };
    }
    const item = {
      nombre: e.nombre_curva,
      codigo: e.codigo,
      alias: [...new Set([e.nombre_curva, e.nombre_coordenadas, e.codigo].map(normalizarNombre))],
      lat: e.coordenadas?.epsg_4326?.lat ?? null,
      lon: e.coordenadas?.epsg_4326?.lon ?? null,
      alt: e.coordenadas?.elevacion_msnm ?? null,
      fecha_curva: e.fecha_curva,
      documento_fuente: e.registro?.documento_fuente ?? null,
      params,
      admisible: e.admisible === true,
      motivos_no_admisible: e.motivos_no_admisible || [],
    };
    (item.admisible ? estaciones : noAdmisibles).push(item);
  }
  // Un alias no puede señalar a dos estaciones.
  const vistos = new Map();
  for (const e of [...estaciones, ...noAdmisibles]) for (const a of e.alias) {
    if (vistos.has(a) && vistos.get(a) !== e.codigo) {
      throw new EstacionIDFError('RED_IDF_INVALIDA', `${ruta}: el nombre '${a}' es ambiguo (${vistos.get(a)} y ${e.codigo}).`);
    }
    vistos.set(a, e.codigo);
  }
  _cache = { red, estaciones, noAdmisibles, ruta };
  return _cache;
}

function textoEstacionesDisponibles() {
  const { red, estaciones, noAdmisibles } = cargarRed();
  let t = `Estaciones admisibles de la red ${red.nombre} (nombre · código):\n`
    + estaciones.map(e => `  - ${e.nombre} · ${e.codigo}`).join('\n');
  if (noAdmisibles.length) {
    t += '\nNo admisibles:\n' + noAdmisibles.map(e =>
      `  - ${e.nombre} · ${e.codigo}: ${e.motivos_no_admisible.join(' ') || 'sin motivo registrado'}`).join('\n');
  }
  return t;
}

function mensajeEstacionRequerida() {
  return 'Falta la estación IDF. Sin --estacion el motor pondera por Thiessen (requiere '
    + 'la cuenca delimitada y los pesos de hf_geo/thiessen_idf.py).\n' + textoEstacionesDisponibles();
}

/**
 * Resuelve la estación impuesta por el usuario. Devuelve
 * { nombre, entrada, codigo, est } con est = estación de la red.
 */
function resolverEstacion(entrada) {
  const { estaciones, noAdmisibles } = cargarRed();
  const clave = normalizarNombre(entrada);
  if (!clave) throw new EstacionIDFError('ESTACION_REQUERIDA', mensajeEstacionRequerida());
  const e = estaciones.find(x => x.alias.includes(clave));
  if (!e) {
    const na = noAdmisibles.find(x => x.alias.includes(clave));
    if (na) {
      throw new EstacionIDFError('ESTACION_NO_ADMISIBLE',
        `Estación IDF no admisible: '${entrada}' (${na.codigo}). Falta: ${na.motivos_no_admisible.join(' ')}\n`
        + textoEstacionesDisponibles());
    }
    throw new EstacionIDFError('ESTACION_DESCONOCIDA',
      `Estación IDF desconocida o fuera de la red oficial: '${entrada}'. No se admiten nombres parciales.\n`
      + textoEstacionesDisponibles());
  }
  return { nombre: e.nombre, entrada: String(entrada), codigo: e.codigo, est: e };
}

/**
 * Valida el archivo de pesos de Thiessen (pesos_idf.json) contra la red cargada:
 * misma red (SHA-256), estaciones admisibles, pesos > 0 con suma 1.
 * Devuelve { componentes: [{est, peso, area_km2}], pesos } .
 */
function validarPesos(pesos) {
  const { red, estaciones } = cargarRed();
  if (!pesos || pesos.metodo !== 'thiessen') {
    throw new EstacionIDFError('PESOS_INVALIDOS', 'pesos_idf.json no es un resultado de Thiessen.');
  }
  if (pesos.estado !== 'ok') {
    throw new EstacionIDFError('PESOS_INVALIDOS', `Thiessen terminó con estado '${pesos.estado}': ${(pesos.errores || []).join(' ')}`);
  }
  if (String(pesos.red?.sha256 || '').toLowerCase() !== red.sha256) {
    throw new EstacionIDFError('PESOS_INVALIDOS',
      `Los pesos se calcularon con otra red IDF (sha256 ${pesos.red?.sha256}) que la cargada (${red.sha256}).`);
  }
  const componentes = (pesos.estaciones || []).map(p => {
    const est = estaciones.find(e => e.codigo === String(p.codigo));
    if (!est) {
      throw new EstacionIDFError('PESOS_INVALIDOS', `La estación ${p.codigo} de los pesos no es admisible o no está en la red.`);
    }
    if (!(Number.isFinite(p.peso) && p.peso > 0)) {
      throw new EstacionIDFError('PESOS_INVALIDOS', `Peso inválido para ${p.codigo}: ${p.peso}`);
    }
    return { est, peso: p.peso, area_km2: p.area_km2 ?? null };
  });
  const suma = componentes.reduce((s, c) => s + c.peso, 0);
  if (!componentes.length || Math.abs(suma - 1) > TOL_SUMA_PESOS) {
    throw new EstacionIDFError('PESOS_INVALIDOS', `Los pesos de Thiessen suman ${suma}, no 1.`);
  }
  return { componentes, pesos };
}

module.exports = {
  EstacionIDFError, normalizarNombre, rutaRed, cargarRed, resolverEstacion,
  validarPesos, textoEstacionesDisponibles, mensajeEstacionRequerida,
};

// ── CLI ──
if (require.main === module) {
  const args = process.argv.slice(2);
  try {
    if (args[0] === '--listar') {
      console.log(textoEstacionesDisponibles());
    } else if (args[0] === '--validar') {
      const r = resolverEstacion(args[1]);
      const { red } = cargarRed();
      console.log(JSON.stringify({ nombre: r.nombre, entrada: r.entrada, codigo: r.codigo,
        red: { nombre: red.nombre, sha256: red.sha256 } }));
    } else if (args[0] === '--red') {
      const { red, estaciones, noAdmisibles, ruta } = cargarRed();
      console.log(JSON.stringify({ ...red, ruta, admisibles: estaciones.map(e => e.codigo),
        no_admisibles: noAdmisibles.map(e => e.codigo) }));
    } else {
      console.error('Uso: node idf_estaciones.cjs --listar | --validar "<nombre>" | --red');
      process.exit(64);
    }
  } catch (e) {
    console.error(e.message);
    process.exit(e instanceof EstacionIDFError ? 2 : 1);
  }
}
