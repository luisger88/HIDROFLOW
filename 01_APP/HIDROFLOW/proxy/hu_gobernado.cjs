/**
 * hu_gobernado.cjs — Verificación del dato gobernado del HU de NEH-630 cap. 16 (R4-C4-2, decisión 36).
 *
 * El HU se construye con src/dominio/huNeh630.js. Aquí se comprueba, en cada corrida del motor que use
 * ese HU, que su tabla es la del dato gobernado 07_TOOLBOX/datos_gobernados/HF_HU_NEH630_T16_1.json:
 * sha256_contenido válido (JSON canónico sin el propio campo) e igual al declarado por el módulo, y
 * tabla idéntica fila a fila. Mismo patrón que arc_gobernado.cjs. Cualquier diferencia → error.
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { sha256Contenido } = require('./arc_gobernado.cjs');

const ARCHIVO = 'HF_HU_NEH630_T16_1.json';

class HUGobernadoError extends Error {
  constructor(mensaje) { super(mensaje); this.name = 'HUGobernadoError'; }
}

function rutaTablaHU() {
  const dir = process.env.HF_DATOS_GOBERNADOS
    ? path.resolve(process.env.HF_DATOS_GOBERNADOS)
    : path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'datos_gobernados');
  return path.join(dir, ARCHIVO);
}

/**
 * @param {{TABLA_HU_NEH630: number[][], HU_NEH630_ID: string, HU_NEH630_SHA256_CONTENIDO: string}} mod
 *   módulo src/dominio/huNeh630.js
 * @param {string} [ruta]
 */
function verificarTablaHU(mod, ruta = rutaTablaHU()) {
  let bytes, doc;
  try {
    bytes = fs.readFileSync(ruta);
    doc = JSON.parse(bytes.toString('utf-8'));
  } catch (e) {
    throw new HUGobernadoError(`No se pudo leer la tabla HU gobernada ${ruta}: ${e.message}`);
  }
  if (doc.identificador !== mod.HU_NEH630_ID) {
    throw new HUGobernadoError(`${ruta}: identificador ${doc.identificador}, se esperaba ${mod.HU_NEH630_ID}`);
  }
  let calc;
  try {
    calc = sha256Contenido(doc);
  } catch (e) {
    throw new HUGobernadoError(`${ruta}: ${e.message}`);
  }
  if (doc.sha256_contenido !== calc) {
    throw new HUGobernadoError(`${ruta}: sha256_contenido no coincide con el contenido (archivo editado sin regenerar el hash)`);
  }
  if (calc !== mod.HU_NEH630_SHA256_CONTENIDO) {
    throw new HUGobernadoError(`${ruta}: sha256_contenido ${calc} distinto del declarado por huNeh630.js `
      + `(${mod.HU_NEH630_SHA256_CONTENIDO}): la tabla del motor no es la gobernada`);
  }
  const a = doc.tabla, b = mod.TABLA_HU_NEH630;
  const igual = Array.isArray(a) && a.length === b.length
    && a.every((f, i) => f.length === 3 && f.every((x, j) => x === b[i][j]));
  if (!igual) throw new HUGobernadoError(`${ruta}: la tabla difiere de la de huNeh630.js`);
  const ec = doc.ecuaciones || {};
  if (ec.factor_pico?.prf !== mod.PRF_NEH630
    || ec.factor_pico?.factor_conversion_645_33_centesimas !== Math.round(mod.FACTOR_CONVERSION_645_33 * 100)
    || ec.tiempo_al_pico?.lag_sobre_tc_milesimas !== Math.round(mod.LAG_SOBRE_TC * 1000)
    || ec.intervalo?.dd_max_sobre_tp_milesimas !== Math.round(mod.DD_MAX_SOBRE_TP * 1000)) {
    throw new HUGobernadoError(`${ruta}: constantes (484, 645,33, L = 0,6·Tc, 0,25·Tp) distintas de las de huNeh630.js`);
  }
  return {
    archivo: `07_TOOLBOX/datos_gobernados/${ARCHIVO}`,
    sha256_archivo: crypto.createHash('sha256').update(bytes).digest('hex'),
    sha256_contenido: calc,
    version: doc.version,
    fuente: doc.fuente,
    ecuaciones: doc.ecuaciones,
    metodo: doc.metodo,
    filas: a.length,
  };
}

module.exports = { HUGobernadoError, rutaTablaHU, verificarTablaHU };
