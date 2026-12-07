/**
 * arc_gobernado.cjs — Verificación del dato gobernado de la conversión ARC (R4-C4-1, decisión 33).
 *
 * La conversión se calcula con src/dominio/arcNeh630.js (única implementación, también la usa la app).
 * Aquí se comprueba, en cada corrida del motor, que su tabla es la del dato gobernado
 * 07_TOOLBOX/datos_gobernados/HF_ARC_NEH630_T10_1.json: sha256_contenido válido (JSON canónico sin el
 * propio campo, mismo patrón que los demás datos gobernados) e igual al declarado por el módulo, y
 * tabla idéntica fila a fila. Cualquier diferencia → error (no se corre con una conversión sin fuente).
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ARCHIVO = 'HF_ARC_NEH630_T10_1.json';

class ARCGobernadoError extends Error {
  constructor(mensaje) { super(mensaje); this.name = 'ARCGobernadoError'; }
}

function rutaTablaARC() {
  const dir = process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'datos_gobernados');
  return path.join(dir, ARCHIVO);
}

/** JSON canónico compatible con json.dumps(sort_keys=True, ensure_ascii=False, separators=(",", ":")). */
function jsonCanonico(v) {
  if (Array.isArray(v)) return `[${v.map(jsonCanonico).join(',')}]`;
  if (v && typeof v === 'object') {
    return `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${jsonCanonico(v[k])}`).join(',')}}`;
  }
  if (typeof v === 'number' && !Number.isInteger(v)) {
    throw new ARCGobernadoError('el dato gobernado ARC solo admite números enteros (forma canónica)');
  }
  return JSON.stringify(v);
}

function sha256Contenido(doc) {
  const cuerpo = { ...doc };
  delete cuerpo.sha256_contenido;
  return crypto.createHash('sha256').update(jsonCanonico(cuerpo), 'utf8').digest('hex');
}

/**
 * @param {{TABLA_ARC_NEH630: number[][], ARC_NEH630_ID: string, ARC_NEH630_SHA256_CONTENIDO: string}} mod
 *   módulo src/dominio/arcNeh630.js
 * @param {string} [ruta]
 */
function verificarTablaARC(mod, ruta = rutaTablaARC()) {
  let bytes, doc;
  try {
    bytes = fs.readFileSync(ruta);
    doc = JSON.parse(bytes.toString('utf-8'));
  } catch (e) {
    throw new ARCGobernadoError(`No se pudo leer la tabla ARC gobernada ${ruta}: ${e.message}`);
  }
  if (doc.identificador !== mod.ARC_NEH630_ID) {
    throw new ARCGobernadoError(`${ruta}: identificador ${doc.identificador}, se esperaba ${mod.ARC_NEH630_ID}`);
  }
  const calc = sha256Contenido(doc);
  if (doc.sha256_contenido !== calc) {
    throw new ARCGobernadoError(`${ruta}: sha256_contenido no coincide con el contenido (archivo editado sin regenerar el hash)`);
  }
  if (calc !== mod.ARC_NEH630_SHA256_CONTENIDO) {
    throw new ARCGobernadoError(`${ruta}: sha256_contenido ${calc} distinto del declarado por arcNeh630.js `
      + `(${mod.ARC_NEH630_SHA256_CONTENIDO}): la tabla del motor no es la gobernada`);
  }
  const a = doc.tabla, b = mod.TABLA_ARC_NEH630;
  const igual = Array.isArray(a) && a.length === b.length
    && a.every((f, i) => f.length === 3 && f.every((x, j) => x === b[i][j]));
  if (!igual) throw new ARCGobernadoError(`${ruta}: la tabla difiere de la de arcNeh630.js`);
  return {
    archivo: `07_TOOLBOX/datos_gobernados/${ARCHIVO}`,
    sha256_archivo: crypto.createHash('sha256').update(bytes).digest('hex'),
    sha256_contenido: calc,
    version: doc.version,
    fuente: doc.fuente,
    metodo: doc.metodo,
    filas: a.length,
  };
}

module.exports = { ARCGobernadoError, rutaTablaARC, jsonCanonico, sha256Contenido, verificarTablaARC };
