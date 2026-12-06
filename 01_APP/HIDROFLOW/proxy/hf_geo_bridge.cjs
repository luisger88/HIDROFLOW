/**
 * hf_geo_bridge.cjs
 * Puente Node.js ↔ HF-GEO (Python)
 * 
 * Llama al CLI de HF-GEO via child_process y mapea resultados a HidroFlow.
 * 
 * Uso:
 *   const geo = require('./hf_geo_bridge.cjs');
 *   const cuenca = geo.delimitarCuenca('./MDT.tif', -75.5852, 6.2622, './salida/');
 */

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const HF_GEO_DIR = path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'hf_geo');
// R2: intérprete Python. Prioridad de resolución:
//   1) variable de entorno HIDROFLOW_PYTHON
//   2) python encontrado en el PATH (se omiten los alias de Microsoft Store en WindowsApps,
//      que no son un intérprete real)
//   3) si no hay ninguno: advertencia y nombre del comando ('python.exe' en win32,
//      'python3' en otros), para que lo resuelva el sistema al ejecutar. No falla al cargar.
function resolverPython() {
  if (process.env.HIDROFLOW_PYTHON) return process.env.HIDROFLOW_PYTHON;
  const nombres = process.platform === 'win32' ? ['python.exe'] : ['python3', 'python'];
  for (const dirRaw of (process.env.PATH || '').split(path.delimiter)) {
    const dir = dirRaw.replace(/"/g, '').trim();
    if (!dir || /[\\/]WindowsApps[\\/]?$/i.test(dir)) continue;
    for (const nombre of nombres) {
      const cand = path.join(dir, nombre);
      try { if (fs.statSync(cand).isFile()) return cand; } catch (_) { /* no está aquí */ }
    }
  }
  const comando = process.platform === 'win32' ? 'python.exe' : 'python3';
  console.warn(`[hf_geo_bridge] HIDROFLOW_PYTHON no definida y no hay python en el PATH; se usará el comando "${comando}". Defina HIDROFLOW_PYTHON.`);
  return comando;
}
const PYTHON_EXE = resolverPython();

function mapearAHidroFlow(paramsJson) {
  const c = paramsJson.cuenca || {};
  const cp = paramsJson.cauce_principal || {};
  const r = paramsJson.relieve || {};
  const rh = paramsJson.red_hidrografica || {};
  const geo = paramsJson.geojson || {};

  return {
    area: c.area_km2 ?? null,
    perimetro: c.perimetro_km ?? null,
    longitud_cauce: cp.lcp_km ?? null,
    longitud_cuenca: c.longitud_cuenca_km ?? null,
    cota_max: r.hmax_msnm ?? null,
    cota_min: r.hmin_msnm ?? null,
    cota_mayor_cauce: cp.cota_max_cauce_msnm ?? null,
    cota_menor_cauce: cp.cota_min_cauce_msnm ?? null,
    geometria: {
      area_km2: c.area_km2 ?? null,
      perimetro_km: c.perimetro_km ?? null,
      longitud_cauce_km: cp.lcp_km ?? null,
      longitud_cuenca_km: c.longitud_cuenca_km ?? null,
      ancho_cuenca_km: c.ancho_cuenca_km ?? null,
      kc: c.kc ?? null,
      f_forma: c.f_forma ?? null,
    },
    relieve: {
      cota_max_msnm: r.hmax_msnm ?? null,
      cota_min_msnm: r.hmin_msnm ?? null,
      cota_media_msnm: r.hmed_msnm ?? null,
      cota_mayor_cauce_msnm: cp.cota_max_cauce_msnm ?? null,
      cota_menor_cauce_msnm: cp.cota_min_cauce_msnm ?? null,
      desnivel_m: r.dh_msnm ?? null,
    },
    red_hidrografica: {
      dd_km_km2: rh.dd_km_km2 ?? null,
    },
    geojson: {
      cuenca: geo.cuenca ?? null,
      cauce_ppal: geo.cauce_ppal ?? null,
      streamnet: geo.streamnet ?? null,
    },
    _hf_geo: {
      version: paramsJson.hf_geo_version,
      fuente: 'HF-GEO portable (WhiteboxTools + Rasterio)',
    },
  };
}

function delimitarCuencaSync(rutaMdt, lon, lat, dirSalida, opciones) {
  const umbral = (opciones && opciones.umbral) || 500;
  const timeout = (opciones && opciones.timeout) || 120000;

  const rutaMdtAbs = path.resolve(rutaMdt);
  const dirSalidaAbs = path.resolve(dirSalida);

  const cmd = [
    `"${PYTHON_EXE}"`,
    '-m', 'hf_geo.cli', 'delimitar',
    '--mdt', `"${rutaMdtAbs}"`,
    '--lon', String(lon),
    '--lat', String(lat),
    '--out', `"${dirSalidaAbs}"`,
    '--umbral', String(umbral),
  ].join(' ');

  const stdout = execSync(cmd, {
    encoding: 'utf8',
    timeout,
    cwd: path.join(HF_GEO_DIR, '..'),
  });

  const parametrosJsonPath = path.join(dirSalidaAbs, 'parametros.json');
  if (!fs.existsSync(parametrosJsonPath)) {
    throw new Error(`HF-GEO no genero parametros.json\nSalida:\n${stdout}`);
  }

  const raw = JSON.parse(fs.readFileSync(parametrosJsonPath, 'utf-8'));
  return {
    parametros: raw,
    cuencaHidroFlow: mapearAHidroFlow(raw),
    archivos: { parametros_json: parametrosJsonPath, ...raw.geojson },
    duracion: raw._duracion_total_s || null,
  };
}

module.exports = { delimitarCuencaSync, mapearAHidroFlow, PYTHON_EXE };
