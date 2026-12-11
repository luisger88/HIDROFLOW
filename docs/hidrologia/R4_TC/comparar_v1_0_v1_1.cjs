/**
 * comparar_v1_0_v1_1.cjs — R4-TC-1: tL observado y compatibilidad con los eventos de los criterios v1.0 (núcleo
 * "primer minuto con acumulada ≥ umbral", conservados en salidas/historia_v1_0) frente a v1.1 (núcleo por masa
 * continua, resultado OFICIAL). Las reglas de compatibilidad son las mismas en las dos versiones (la v1.1 solo
 * nombra los estados); se aplican las de proxy/tc_retardo.cjs con los criterios vigentes.
 *
 * Uso (desde la raíz del repo): node docs/hidrologia/R4_TC/comparar_v1_0_v1_1.cjs
 * Escribe docs/hidrologia/R4_TC/salidas/comparacion_v1_0_v1_1.json
 */
const fs = require('fs');
const path = require('path');
const tr = require('../../../01_APP/HIDROFLOW/proxy/tc_retardo.cjs');

const SAL = path.join(__dirname, 'salidas');
const v10 = JSON.parse(fs.readFileSync(path.join(SAL, 'historia_v1_0', 'HF_EVENTOS_RETARDO_TC_v1.0.json'), 'utf-8'));
const criterios = tr.leerGobernado(tr.ID_CRITERIOS);
const v11 = tr.leerGobernado(tr.ID_EVENTOS);

const entrada = (doc) => doc.estaciones.map((e) => ({ codigo: e.codigo, cuenca_diseno: e.cuenca_diseno,
  n_pluviometros_cuenca: e.pluviometros.length, estadistica: e.estadistica,
  candidatos: [...e.tc_motor.metodos, e.tc_motor.promedio] }));
const r10 = tr.evaluarCompatibilidad(entrada(v10), criterios);
const r11 = tr.evaluarCompatibilidad(entrada(v11), criterios);
const compatibles = (r, cod) => r.por_estacion.find((e) => e.codigo === cod).candidatos
  .filter((c) => c.compatible).map((c) => c.metodo);

const estaciones = v11.estaciones.map((e) => {
  const a = v10.estaciones.find((x) => x.codigo === e.codigo).estadistica, b = e.estadistica;
  return { codigo: e.codigo, cuenca_diseno: e.cuenca_diseno,
    v1_0: { n: a.n, mediana_min: a.mediana_centesimas_min / 100, ic90_min: [a.ic90_inf_centesimas_min / 100, a.ic90_sup_centesimas_min / 100],
      compatibles: compatibles(r10, e.codigo) },
    v1_1: { n: b.n, mediana_min: b.mediana_centesimas_min / 100, ic90_min: [b.ic90_inf_centesimas_min / 100, b.ic90_sup_centesimas_min / 100],
      compatibles: compatibles(r11, e.codigo) },
    cambia_compatibilidad: JSON.stringify(compatibles(r10, e.codigo)) !== JSON.stringify(compatibles(r11, e.codigo)) };
});
const out = {
  identificador: 'HF_TC_RETARDO_COMPARACION_V1_0_V1_1', oficial: 'v1_1',
  eventos_v1_0_sha256_contenido: v10.sha256_contenido, eventos_v1_1_sha256_contenido: v11.sha256_contenido,
  criterios_vigentes_sha256_contenido: criterios.sha256_contenido, estaciones,
  por_cuenca_diseno: r11.por_cuenca_diseno.map((c) => ({ cuenca_diseno: c.cuenca_diseno,
    v1_0: r10.por_cuenca_diseno.find((x) => x.cuenca_diseno === c.cuenca_diseno).candidatos_compatibles,
    v1_1: c.candidatos_compatibles })),
  regla_comun: { v1_0: r10.regla_comun.estado, v1_1: r11.regla_comun.estado },
  cambia_alguna_conclusion: estaciones.some((e) => e.cambia_compatibilidad) || r10.regla_comun.estado !== r11.regla_comun.estado,
};
fs.writeFileSync(path.join(SAL, 'comparacion_v1_0_v1_1.json'), JSON.stringify(out, null, 2) + '\n', 'utf-8');
console.log(JSON.stringify(out, null, 2));
