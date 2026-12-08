/**
 * dist_gobernado.cjs — Verificación del dato gobernado de la distribución temporal EPM GT-AS-004, tabla 4
 * (R4-C4-3, decisión 38).
 *
 * La distribución se calcula con src/dominio/distEpmGtAs004.js. Aquí se comprueba, en cada corrida del motor
 * que use la tabla, que la del módulo es la del dato gobernado
 * 07_TOOLBOX/datos_gobernados/HF_DIST_EPM_GT_AS_004_T4.json: sha256_contenido válido (JSON canónico sin el
 * propio campo) e igual al declarado por el módulo, tabla idéntica fila a fila y coeficientes de la
 * Ecuación 2 iguales. Mismo patrón que arc_gobernado.cjs y hu_gobernado.cjs. Cualquier diferencia → error.
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { sha256Contenido } = require('./arc_gobernado.cjs');

const ARCHIVO = 'HF_DIST_EPM_GT_AS_004_T4.json';

class DistGobernadoError extends Error {
  constructor(mensaje) { super(mensaje); this.name = 'DistGobernadoError'; }
}

function rutaTablaDist() {
  const dir = process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'datos_gobernados');
  return path.join(dir, ARCHIVO);
}

/**
 * @param {{TABLA_DIST_EPM: number[][], DIST_EPM_ID: string, DIST_EPM_SHA256_CONTENIDO: string, ECUACION_2: string[]}} mod
 *   módulo src/dominio/distEpmGtAs004.js
 * @param {string} [ruta]
 */
function verificarTablaDist(mod, ruta = rutaTablaDist()) {
  let bytes, doc;
  try {
    bytes = fs.readFileSync(ruta);
    doc = JSON.parse(bytes.toString('utf-8'));
  } catch (e) {
    throw new DistGobernadoError(`No se pudo leer la tabla de distribución gobernada ${ruta}: ${e.message}`);
  }
  if (doc.identificador !== mod.DIST_EPM_ID) {
    throw new DistGobernadoError(`${ruta}: identificador ${doc.identificador}, se esperaba ${mod.DIST_EPM_ID}`);
  }
  let calc;
  try {
    calc = sha256Contenido(doc);
  } catch (e) {
    throw new DistGobernadoError(`${ruta}: ${e.message}`);
  }
  if (doc.sha256_contenido !== calc) {
    throw new DistGobernadoError(`${ruta}: sha256_contenido no coincide con el contenido (archivo editado sin regenerar el hash)`);
  }
  if (calc !== mod.DIST_EPM_SHA256_CONTENIDO) {
    throw new DistGobernadoError(`${ruta}: sha256_contenido ${calc} distinto del declarado por distEpmGtAs004.js `
      + `(${mod.DIST_EPM_SHA256_CONTENIDO}): la tabla del motor no es la gobernada`);
  }
  const a = doc.tabla, b = mod.TABLA_DIST_EPM;
  const igual = Array.isArray(a) && a.length === b.length
    && a.every((f, i) => f.length === 2 && f.every((x, j) => x === b[i][j]));
  if (!igual) throw new DistGobernadoError(`${ruta}: la tabla difiere de la de distEpmGtAs004.js`);
  const coef = (doc.ecuacion_2?.terminos || []).map((t) => t.coeficiente);
  if (coef.length !== mod.ECUACION_2.length || coef.some((c, i) => c !== mod.ECUACION_2[i])) {
    throw new DistGobernadoError(`${ruta}: coeficientes de la Ecuación 2 distintos de los de distEpmGtAs004.js`);
  }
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

module.exports = { DistGobernadoError, rutaTablaDist, verificarTablaDist };
