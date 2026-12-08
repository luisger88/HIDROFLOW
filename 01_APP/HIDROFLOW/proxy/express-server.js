
import express from 'express'
import cors from 'cors'
import 'dotenv/config'
import fs from 'fs'
import { execSync } from 'child_process'
import path from 'path'
import { fileURLToPath } from 'url'
import { createRequire } from 'module'
const require = createRequire(import.meta.url)
const geo = require('./hf_geo_bridge.cjs')
const idfEstaciones = require('./idf_estaciones.cjs')
const tormentaC4 = require('./tormenta_c4.cjs')
const app = express()
app.use(cors())
app.use(express.json())
const PORT = process.env.PORT || 4000

// ── R2: raíces del proyecto ─────────────────────────────────────────────────
// PROJECT_ROOT = env HIDROFLOW_ROOT o, en su ausencia, la raíz del repositorio
// derivada de este archivo (01_APP/HIDROFLOW/proxy → ../../..).
// HF_ROOT es la misma ruta con '/' para construir textos (incluido Python generado).
const PROJECT_ROOT = path.resolve(process.env.HIDROFLOW_ROOT || path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..'));
const HF_ROOT = PROJECT_ROOT.replace(/\\/g, '/');
// DATA_ROOT = env HIDROFLOW_DATA_ROOT o, en su ausencia, PROJECT_ROOT/01_DEM_HIDRO (DEM, GPKG, GDB).
// HF_DATA es la misma ruta con '/'.
const DATA_ROOT = path.resolve(process.env.HIDROFLOW_DATA_ROOT || path.join(PROJECT_ROOT, '01_DEM_HIDRO'));
const HF_DATA = DATA_ROOT.replace(/\\/g, '/');

// ── CASO ACTIVO (HF-STATE-003): puntero persistente de plataforma ──────────
// caso_activo.json = { otId, out } donde out es el directorio relativo del caso
// técnico (salida_<caso>) que la plataforma debe restaurar tras un refresh.
const RUTA_CASO_ACTIVO = `${HF_ROOT}/02_CORE/config/caso_activo.json`;
const BASE_TOOLBOX = path.resolve(`${HF_ROOT}/07_TOOLBOX`);

function leerCasoActivo() {
  try {
    return JSON.parse(fs.readFileSync(RUTA_CASO_ACTIVO, 'utf8'));
  } catch (_) {
    return { otId: null, out: null };
  }
}

function guardarCasoActivo(actualizacion) {
  const configDir = `${HF_ROOT}/02_CORE/config`;
  if (!fs.existsSync(configDir)) fs.mkdirSync(configDir, { recursive: true });
  const previo = leerCasoActivo();
  const nuevo = { ...previo, ...actualizacion };
  fs.writeFileSync(RUTA_CASO_ACTIVO, JSON.stringify(nuevo, null, 2), 'utf8');
  return nuevo;
}

// Normaliza una ruta de caso a su forma relativa salida_<caso> (o null).
function normalizarOut(raw) {
  if (!raw) return null;
  const rel = String(raw).replace(/\\/g, '/').replace(/^.*\/(salida_[A-Za-z0-9_\-]+)(\/.*)?$/, '$1');
  return /^salida_[A-Za-z0-9_\-]+$/.test(rel) ? rel : null;
}

app.get('/api/proyecto/activo', async (req, res) => {

  try {

    const casoActivo = JSON.parse(
      fs.readFileSync(
        `${HF_ROOT}/02_CORE/config/caso_activo.json`,
        'utf8'
      )
    );

    const otId = casoActivo.otId;

    // HF-OPS-012: otId === null ⇒ NO EXISTE CASO ACTIVO (ausencia válida, no error)
    if (!otId) {
      return res.json({
        casoActivo: null,
        proyecto: null,
        message: 'No hay caso activo'
      });
    }

    const rutaProyecto =
      `${HF_ROOT}/02_PROYECTOS/${otId}/${otId}.hfproj`;

    const proyecto = JSON.parse(
      fs.readFileSync(
        rutaProyecto,
        'utf8'
      )
    );

    res.json(proyecto);

  } catch (e) {

    res.status(500).json({
      error: String(e)
    });

  }

});

app.post('/api/proyecto/activo', async (req, res) => {

  try {

    const casoActivo = leerCasoActivo();

    // HF-OPS-012: invalidación persistente del caso activo.
    // otId === null (o casoActivo === null) ⇒ escribir puntero {"otId": null}
    // sin tocar ningún .hfproj ni proyecto persistido.
    const otIdNuevo =
      req.body?.otId !== undefined
        ? req.body.otId
        : (req.body?.casoActivo === null || req.body?.casoActivo === false
            ? null
            : casoActivo.otId);

    if (otIdNuevo === null) {
      const configDir = `${HF_ROOT}/02_CORE/config`;
      if (!fs.existsSync(configDir)) fs.mkdirSync(configDir, { recursive: true });
      fs.writeFileSync(
        `${HF_ROOT}/02_CORE/config/caso_activo.json`,
        JSON.stringify({ otId: null, out: casoActivo.out ?? null }, null, 2),
        'utf8'
      );
      return res.json({ ok: true, casoActivo: null });
    }

    const otId = otIdNuevo;

    const rutaProyecto =
      `${HF_ROOT}/02_PROYECTOS/${otId}/${otId}.hfproj`;

    const proyecto = JSON.parse(
      fs.readFileSync(
        rutaProyecto,
        'utf8'
      )
    );

    // HF-OPS-012: otId/casoActivo son metadatos del puntero de caso activo y
    // NO deben escribirse dentro del .hfproj (el proyecto persiste íntegro).
    const { otId: _ot, casoActivo: _ca, ...camposProyecto } = (req.body ?? {});

    const actualizado = {
      ...proyecto,
      ...camposProyecto
    };

    fs.writeFileSync(
      rutaProyecto,
      JSON.stringify(
        actualizado,
        null,
        2
      ),
      'utf8'
    );

    // Sincronizar puntero de caso activo (si se especifica otId distinto).
    if (otId !== casoActivo.otId) {
      guardarCasoActivo({ otId });
    }

    res.json({
      ok: true
    });

  } catch (e) {

    res.status(500).json({
      error: String(e)
    });

  }
});

app.post('/api/expediente/generar', async (req, res) => {
  try {
    const casoActivo = JSON.parse(
      fs.readFileSync(`${HF_ROOT}/02_CORE/config/caso_activo.json`, 'utf8')
    );
    // HF-STATE-001: el CASO ACTIVO lo define la UI (out = outputDirCaso).
    // Si no viene out, se resuelve desde caso_activo.json (puntero de plataforma).
    let otId = req.body?.otId ?? casoActivo.otId;
    let baseCaso = null;
    if (req.body?.out) {
      baseCaso = String(req.body.out).replace(/\\/g, '/');
    } else if (otId) {
      baseCaso = `${HF_ROOT}/07_TOOLBOX/salida_${otId}`;
    }
    if (!baseCaso) {
      return res.status(400).json({ ok: false, error: 'No hay caso activo. Ejecute un caso primero.' });
    }
    const geoDir = `${baseCaso}/hf_geo`;
    const expDir = `${baseCaso}/expediente`;
    const builderPy = `${HF_ROOT}/07_TOOLBOX/HF_EXPEDIENTE_BUILDER_V1.py`;
    const pythonExe = geo.PYTHON_EXE;

    if (!fs.existsSync(path.join(geoDir, 'parametros.json'))) {
      return res.status(400).json({ ok: false, error: 'No hay parametros.json. Ejecute caracterizacion primero.' });
    }

    // Resolver identidad nominal del caso para la portada (--cuenca)
    let nombreCuenca = null;
    const rutaProyectoCandidatas = [
      `${HF_ROOT}/02_PROYECTOS/${otId}/${otId}.hfproj`,
      `${HF_ROOT}/02_PROYECTOS/${otId}.hfproj`,
    ];
    if (otId) {
      for (const rutaProyecto of rutaProyectoCandidatas) {
        if (fs.existsSync(rutaProyecto)) {
          const proj = JSON.parse(fs.readFileSync(rutaProyecto, 'utf-8'));
          nombreCuenca =
            proj?.contratoCuenca?.cuenca?.nombre ??
            proj?.estado_operativo?.params?.nombre_cuenca ??
            null;
          break;
        }
      }
    }
    if (!nombreCuenca) {
      // HF-STATE-001: identidad desde el ContratoCuenca del CASO ACTIVO (fuente única)
      const ccLocal = path.join(geoDir, 'ContratoCuenca.json');
      if (fs.existsSync(ccLocal)) {
        const cc = JSON.parse(fs.readFileSync(ccLocal, 'utf-8'));
        nombreCuenca = cc?.cuenca?.nombre ?? null;
      }
    }
    if (!nombreCuenca) nombreCuenca = req.body?.nombreCuenca ?? null;
    if (!nombreCuenca) {
      return res.status(500).json({ ok: false, error: `No se pudo determinar la identidad nominal del caso activo.` });
    }

    // Completar entrada minima del builder: M08 (curva hipsometrica) + M11 (perfil longitudinal)
    const pyM08M11 = `import sys; sys.path.insert(0, r'${HF_ROOT}/07_TOOLBOX'); ` +
      `from hf_geo import mod_08_hipsometria, mod_11_perfil; ` +
      `base = r'${geoDir}'; ` +
      `mod_08_hipsometria.ejecutar(base + '/temp/fill.tif', base + '/temp/cuenca.tif', base, 50, True); ` +
      `mod_11_perfil.ejecutar(base + '/temp/lcp.shp', base + '/temp/fill.tif', base, 30.0, 200.0); ` +
      `print('M08_M11_OK')`;
    const cmdM08M11 = `"${pythonExe}" -c "${pyM08M11.replace(/\\/g, '\\\\').replace(/"/g, '\\"')}"`;
    execSync(cmdM08M11, { encoding: 'utf8', timeout: 90000, cwd: `${HF_ROOT}/07_TOOLBOX` });

    const cmd = [`"${pythonExe}"`, `"${builderPy}"`, '--entrada', `"${geoDir}"`, '--salida', `"${expDir}"`, '--cuenca', `"${nombreCuenca}"`].join(' ');
    const stdout = execSync(cmd, { encoding: 'utf8', timeout: 60000, cwd: `${HF_ROOT}/07_TOOLBOX` });

    const expMd = path.join(expDir, 'expediente.md');
    const expHtml = path.join(expDir, 'expediente.html');
    const generado = fs.existsSync(expMd);

    if (!generado) {
      return res.status(500).json({ ok: false, error: 'No se genero expediente.md', stdout: stdout.slice(-300) });
    }

    res.json({
      ok: true,
      expedienteMd: expMd,
      expedienteHtml: fs.existsSync(expHtml) ? expHtml : null,
      salida: expDir,
    });

    try {
      const rutaProyecto = `${HF_ROOT}/02_PROYECTOS/${otId}/${otId}.hfproj`;
      if (fs.existsSync(rutaProyecto)) {
        const proj = JSON.parse(fs.readFileSync(rutaProyecto, 'utf-8'));
        proj.estado = 'documentado';
        proj.expediente = { md: expMd, html: expHtml || null, generadoEn: new Date().toISOString() };
        fs.writeFileSync(rutaProyecto, JSON.stringify(proj, null, 2), 'utf-8');
      }
    } catch (_) {}
  } catch (e) {
    res.status(500).json({ ok: false, error: String(e) });
  }
});

app.post('/api/geo/caracterizar', async (req, res) => {
  try {
    const { lon, lat, out } = req.body;
    if (lon == null || lat == null) {
      return res.status(400).json({ ok: false, error: 'lon y lat requeridos' });
    }

    const casoActivo = leerCasoActivo();
    const otId = casoActivo.otId;
    // HF-OPS-DECISION-015 / HF-ARCH-OPS-016:
    // CARACTERIZAR puede ejecutarse sin otId (caso técnico nuevo).
    // El caso nace de la evidencia HF-GEO (area>0). El otId es identidad
    // administrativa que se asigna al persistir el proyecto.
    // Sin otId: se usa una salida temporal (patrón vigente salida_caso_ejecutar_<ts>).
    // Con otId: comportamiento actual intacto (artefactos del proyecto).
    // HF-OUTLET-SYNC-001: si el frontend indica el caso vigente (out), se ejecuta SOBRE ese caso
    // para heredar el DRENAJE ADOPTADO (outlet_adoptado.shp) y que la UI consuma el parametros.json
    // del mismo caso que generó HF-GEO.
    const outRel = normalizarOut(out);
    const outElegido = outRel
      ? `${HF_ROOT}/07_TOOLBOX/${outRel}`
      : null;
    const dirSalida = outElegido
      ? outElegido
      : (casoActivo.out && normalizarOut(casoActivo.out)
        ? `${HF_ROOT}/07_TOOLBOX/${normalizarOut(casoActivo.out)}`
        : (otId
          ? `${HF_ROOT}/07_TOOLBOX/salida_${otId}/hf_geo`
          : `${HF_ROOT}/07_TOOLBOX/salida_caso_ejecutar_${Date.now()}/hf_geo`));
    // HF-OUTLET-SYNC-001: mismo MDT ALOS 12.5 m usado en la validación HF-OUTLET-ADOPT-001
    const mdtPath = `${HF_DATA}/00_BASE/ALOS_PALSAR_12_5m_full.tif`;

    const resultado = geo.delimitarCuencaSync(mdtPath, lon, lat, dirSalida);
    if (!resultado) {
      return res.status(500).json({ ok: false, error: 'HF-GEO no produjo resultado' });
    }

    // HF-OUTLET-SYNC-001: leer el parametros.json del caso recién ejecutado (fuente única de verdad)
    const parametrosJsonPath = path.join(dirSalida, 'parametros.json');
    let raw = null;
    if (fs.existsSync(parametrosJsonPath)) {
      raw = JSON.parse(fs.readFileSync(parametrosJsonPath, 'utf-8'));
    }
    const mapped = resultado.cuencaHidroFlow;
    const flat = {
      area: mapped.area,
      area_km2: mapped.area,
      perimetro: mapped.perimetro,
      longitud_cauce: mapped.longitud_cauce,
      longitud_cuenca: mapped.longitud_cuenca,
      cota_max: mapped.cota_max,
      cota_min: mapped.cota_min,
      cota_mayor_cauce: mapped.cota_mayor_cauce,
      cota_menor_cauce: mapped.cota_menor_cauce,
      ancho_cuenca_km: mapped.geometria?.ancho_cuenca_km ?? null,
      kc: mapped.geometria?.kc ?? null,
      f_forma: mapped.geometria?.f_forma ?? null,
      dd_km_km2: mapped.red_hidrografica?.dd_km_km2 ?? null,
      desnivel_m: mapped.relieve?.desnivel_m ?? null,
      cota_media_msnm: mapped.relieve?.cota_media_msnm ?? null,
      pendiente_cauce_m_m: mapped.relieve?.cota_mayor_cauce_msnm && mapped.relieve?.cota_menor_cauce_msnm && mapped.longitud_cauce
        ? (mapped.relieve.cota_mayor_cauce_msnm - mapped.relieve.cota_menor_cauce_msnm) / (mapped.longitud_cauce * 1000)
        : null,
    };
    // Si hay parametros.json del caso, usar sus valores (área/lcp/cotas del caso ejecutado)
    if (raw && raw.cuenca) {
      flat.area = raw.cuenca.area_km2;
      flat.area_km2 = raw.cuenca.area_km2;
      flat.perimetro = raw.cuenca.perimetro_km;
      flat.longitud_cuenca = raw.cuenca.longitud_cuenca_km;
      flat.ancho_cuenca_km = raw.cuenca.ancho_cuenca_km;
      flat.kc = raw.cuenca.kc;
      flat.f_forma = raw.cuenca.f_forma;
    }
    if (raw && raw.cauce_principal) {
      flat.longitud_cauce = raw.cauce_principal.lcp_km;
      flat.pendiente_cauce_m_m = raw.cauce_principal.pendiente_cauce_m_m;
      flat.cota_mayor_cauce = raw.cauce_principal.cota_max_cauce_msnm;
      flat.cota_menor_cauce = raw.cauce_principal.cota_min_cauce_msnm;
    }
    if (raw && raw.relieve) {
      flat.cota_max = raw.relieve.hmax_msnm;
      flat.cota_min = raw.relieve.hmin_msnm;
      flat.cota_media_msnm = raw.relieve.hmed_msnm;
      flat.desnivel_m = raw.relieve.dh_msnm;
    }
    if (raw && raw.red_hidrografica) {
      flat.dd_km_km2 = raw.red_hidrografica.dd_km_km2;
    }

    let cuencaPublic = null, caucePublic = null;
    const geojsonDir = path.join(dirSalida, 'geojson');
    const destDir = `${HF_ROOT}/01_APP/HIDROFLOW/public/geojson`;
    if (!fs.existsSync(destDir)) fs.mkdirSync(destDir, { recursive: true });

    const cuencaSrc = path.join(geojsonDir, 'cuenca.geojson');
    if (fs.existsSync(cuencaSrc)) {
      fs.copyFileSync(cuencaSrc, path.join(destDir, `cuenca_${otId || 'temporal'}.geojson`));
      fs.copyFileSync(cuencaSrc, path.join(destDir, 'cuenca.geojson'));
      cuencaPublic = '/geojson/cuenca.geojson';
    }

    const cauceSrc = path.join(geojsonDir, 'cauce_ppal.geojson');
    if (fs.existsSync(cauceSrc)) {
      const cauceData = JSON.parse(fs.readFileSync(cauceSrc, 'utf-8'));
      const crsName = cauceData.crs?.properties?.name || '';
      if (crsName.includes('CRS84') || crsName.includes('4326')) {
        fs.copyFileSync(cauceSrc, path.join(destDir, 'cauce_ppal_crs84.geojson'));
        caucePublic = '/geojson/cauce_ppal_crs84.geojson';
      } else {
        const pythonExe = geo.PYTHON_EXE;
        const pyScript = `
import json, pyproj, sys
with open(r'${cauceSrc.replace(/\\/g, '\\\\')}', 'r') as f:
    data = json.load(f)
t = pyproj.Transformer.from_crs('EPSG:32618', 'EPSG:4326', always_xy=True)
coords = data['features'][0]['geometry']['coordinates']
data['features'][0]['geometry']['coordinates'] = [[float(t.transform(e,n)[0]), float(t.transform(e,n)[1])] for e,n in coords]
data['crs'] = {'type': 'name', 'properties': {'name': 'urn:ogc:def:crs:OGC:1.3:CRS84'}}
with open(r'${path.join(destDir, 'cauce_ppal_crs84.geojson').replace(/\\/g, '\\\\')}', 'w') as f:
    json.dump(data, f)
print('OK')
`;
        try {
          const out = execSync(`"${pythonExe}" -c "${pyScript.replace(/"/g, '\\"').replace(/\n/g, ' ')}"`, { encoding: 'utf8', timeout: 30000 });
          if (out.trim() === 'OK') caucePublic = '/geojson/cauce_ppal_crs84.geojson';
        } catch (_) {}
      }
    }

    // HF-STATE-003: persistir el CASO ACTIVO caracterizado como fuente de verdad
    // de la plataforma (sobrevive refresh / cierre de visor / cambio de pestaña).
    const outPersistido = normalizarOut(dirSalida);
    if (outPersistido) guardarCasoActivo({ out: outPersistido });

    res.json({
      ok: true,
      parametros: flat,
      cuencaPath: cuencaPublic,
      caucePath: caucePublic,
      salida: dirSalida,
      outputDir: dirSalida, // HF-OUTLET-SYNC-001: la UI fija el caso vigente con este valor
    });

    try {
      const rutaProyecto = `${HF_ROOT}/02_PROYECTOS/${otId}/${otId}.hfproj`;
      if (fs.existsSync(rutaProyecto)) {
        const proj = JSON.parse(fs.readFileSync(rutaProyecto, 'utf-8'));
        proj.estado = 'caracterizado';
        proj.parametros = { ...proj.parametros, ...flat };
        proj.cuenca = { ...proj.cuenca, area_km2: flat.area, perimetro_km: flat.perimetro, lat_salida: lat, lon_salida: lon };
        fs.writeFileSync(rutaProyecto, JSON.stringify(proj, null, 2), 'utf-8');
      }
    } catch (_) {}
  } catch (e) {
    res.status(500).json({ ok: false, error: String(e) });
  }
});

app.post('/api/caso/ejecutar', async (req, res) => {
  // HF-OPERADOR (HF-INT-001): valida, delega en hidroflow_cli.py run, presenta resultado.
  const t0 = Date.now();
  const tryRespond = async (payload) => {
    if (!res.headersSent) res.json(payload);
  };

  try {
    const {
      lon,
      lat,
      mdt,
      out,
      cn,
      amc,
      impermeable,
      cnC3,
      aceptarCnProvisional,
      estacion,
      duracion,
      dt,
      hu,
      hietograma,
      pdf,
      nombreCaso,
      nombreCuenca,
      otId,
      tipoPunto,
      crsOriginal,
      coordenadaOriginal,
    } = req.body ?? {};

    const messages = [];
    const warnings = [];
    const errors = [];

    // ── Validación de entrada (reutilizando reglas del contrato HF-INT-001A) ──
    if (lon === undefined || lon === null || lat === undefined || lat === null) {
      return tryRespond({ ok: false, status: 'entrada_invalida', artifacts: [], report: null, outputDir: null, durationMs: 0, messages: [], warnings: [], errors: ['lon y lat son obligatorios'] });
    }
    const lonN = Number(lon);
    const latN = Number(lat);
    if (!Number.isFinite(lonN) || !Number.isFinite(latN)) {
      return tryRespond({ ok: false, status: 'entrada_invalida', artifacts: [], report: null, outputDir: null, durationMs: 0, messages: [], warnings: [], errors: ['lon y lat deben ser numéricos'] });
    }
    if (lonN < -180 || lonN > 180 || latN < -90 || latN > 90) {
      return tryRespond({ ok: false, status: 'entrada_invalida', artifacts: [], report: null, outputDir: null, durationMs: 0, messages: [], warnings: [], errors: ['lon fuera de [-180,180] o lat fuera de [-90,90]'] });
    }

    // MDT por defecto: reutilizar la convención existente del servidor (DEM operativo).
    // HF-OUTLET-CABLEADO-001: el flujo de ejecución usa el MISMO MDT ALOS 12.5 m de la
    // caracterización (HF-OUTLET-SYNC-001) para que parametros.json sea consistente en toda la plataforma.
    const mdtPath = mdt || `${HF_DATA}/00_BASE/ALOS_PALSAR_12_5m_full.tif`;
    if (!fs.existsSync(mdtPath)) {
      return tryRespond({ ok: false, status: 'mdt_inexistente', artifacts: [], report: null, outputDir: null, durationMs: 0, messages: [], warnings: [], errors: [`MDT no encontrado: ${mdtPath}`] });
    }

    // R4-C3-5: CN sin valor por defecto (ni 88 ni 15 %). Dos orígenes explícitos y excluyentes:
    //   - { cn, impermeable }                         → CN impuesto por el usuario.
    //   - { cnC3: true [, aceptarCnProvisional: true] } → CN de C3 (coberturas × HSG), sin mezcla con CN 98;
    //     si es provisional solo entra con aceptarCnProvisional (decisión 7; lo verifica el CLI → 400).
    // Cualquier otra combinación → HTTP 400 con las dos opciones.
    const errorCN = (msg, codigo) => res.status(400).json({ ok: false, status: 'entrada_invalida', codigo, artifacts: [], report: null, outputDir: null, durationMs: 0, messages: [], warnings: [], errors: [msg] });
    const OPCIONES_CN_HTTP = 'Opciones: (a) CN impuesto: { "cn": <valor>, "impermeable": <%> } (0 si no hay mezcla con CN 98); '
      + '(b) CN de C3: { "cnC3": true } y, si su estado es provisional, además { "aceptarCnProvisional": true } (decisión 7).';
    const hay = (v) => v !== undefined && v !== null && String(v).trim() !== '';
    const usaC3 = cnC3 === true;
    const aceptaProv = aceptarCnProvisional === true;
    let cnVal = null;
    let impermeableVal = null;
    if (hay(cn) && usaC3) return errorCN('Envíe cn o cnC3, no ambos. ' + OPCIONES_CN_HTTP, 'CN_AMBIGUO');
    if (!hay(cn) && !usaC3) return errorCN('Falta el CN: no hay valor por defecto (R4-C3-5; el CN 88 ya no se aplica). ' + OPCIONES_CN_HTTP, 'CN_REQUERIDO');
    if (usaC3) {
      if (hay(impermeable)) {
        return errorCN('impermeable no se acepta con el CN de C3: el % impermeable ya está en las filas urbanas de TR-55 y se contaría dos veces (§6). '
          + OPCIONES_CN_HTTP, 'IMPERMEABLE_CON_C3');
      }
    } else {
      if (aceptaProv) return errorCN('aceptarCnProvisional solo aplica al CN de C3 (cnC3: true). ' + OPCIONES_CN_HTTP, 'ACEPTACION_SIN_C3');
      cnVal = Number(cn);
      if (!Number.isFinite(cnVal) || cnVal < 30 || cnVal > 98) return errorCN(`cn ${cn}: debe ser un número entre 30 y 98`, 'CN_INVALIDO');
      if (!hay(impermeable)) {
        return errorCN('Con cn impuesto, impermeable es obligatorio (0 si no hay mezcla con CN 98): no hay valor por defecto. '
          + OPCIONES_CN_HTTP, 'IMPERMEABLE_REQUERIDO');
      }
      impermeableVal = Number(impermeable);
      if (!Number.isFinite(impermeableVal) || impermeableVal < 0 || impermeableVal > 100) {
        return errorCN(`impermeable ${impermeable}: debe ser un número entre 0 y 100`, 'IMPERMEABLE_INVALIDO');
      }
    }
    // AMC: II si no se envía (el CLI la declara "por_defecto" en cn_origen.json); I y III solo explícitas.
    const amcVal = hay(amc) ? String(amc).toUpperCase() : null;
    if (amcVal !== null && !['I', 'II', 'III'].includes(amcVal)) {
      return errorCN(`amc inválido: ${amcVal} (permitido I|II|III)`, 'AMC_INVALIDO');
    }

    // R4-C4-1: D y Δt de la tormenta (min), opcionales. Sin ellos el motor usa D = Tc y Δt por
    // convergencia (decisiones 34 y 35); con ellos los impone (reproducir configuraciones anteriores).
    // Con los dos, D debe ser múltiplo de Δt. La regla completa la aplica hf_hydro_cli.cjs.
    const errorTormenta = (msg, codigo) => res.status(400).json({ ok: false, status: 'entrada_invalida', codigo, artifacts: [], report: null, outputDir: null, durationMs: 0, messages: [], warnings: [], errors: [msg] });
    const duracionVal = hay(duracion) ? Number(duracion) : null;
    const dtVal = hay(dt) ? Number(dt) : null;
    if (duracionVal !== null && !(Number.isFinite(duracionVal) && duracionVal > 0)) {
      return errorTormenta(`duracion ${duracion}: debe ser un número positivo (min)`, 'DURACION_INVALIDA');
    }
    if (dtVal !== null && !(Number.isFinite(dtVal) && dtVal > 0)) {
      return errorTormenta(`dt ${dt}: debe ser un número positivo (min)`, 'DT_INVALIDO');
    }
    if (duracionVal !== null && dtVal !== null && !tormentaC4.esMultiplo(duracionVal, dtVal)) {
      return errorTormenta(`D = ${duracionVal} min no es múltiplo de Δt = ${dtVal} min (C4: D múltiplo de Δt)`, 'D_NO_MULTIPLO_DT');
    }
    // R4-C4-2: HU e hietograma, opcionales y explícitos. Sin hu → NEH-630 cap. 16 (decisión 36); "legado"
    // reproduce el HU anterior. Hietograma: solo "polinomio" (decisión 38 pendiente: la tabla de GT-AS-004
    // exige el documento en disco con SHA-256). La regla completa la aplica hf_hydro_cli.cjs.
    const huVal = hay(hu) ? String(hu).trim().toLowerCase() : null;
    const hietVal = hay(hietograma) ? String(hietograma).trim().toLowerCase() : null;
    if (huVal !== null && !['neh630', 'legado'].includes(huVal)) {
      return errorTormenta(`hu inválido: ${hu} (permitido neh630 | legado)`, 'HU_INVALIDO');
    }
    if (hietVal === 'tabla') {
      return errorTormenta('hietograma "tabla" no está disponible: la decisión 38 exige el documento GT-AS-004 (tabla 4) en disco '
        + 'y registrado con SHA-256, y no está. Use "polinomio".', 'HIETOGRAMA_NO_DISPONIBLE');
    }
    if (hietVal !== null && hietVal !== 'polinomio') {
      return errorTormenta(`hietograma inválido: ${hietograma} (permitido polinomio)`, 'HIETOGRAMA_INVALIDO');
    }

    // R4-C2b-2: estación IDF opcional (sin herencia del ContratoCuenca previo).
    //   - Sin estación → Thiessen sobre la cuenca (red oficial EPM), criterio "thiessen".
    //   - Con estación → debe ser admisible; desconocida o no admisible → 400 con la lista.
    //   - Red IDF ilegible o inconsistente → 500.
    const hayEstacion = estacion !== undefined && estacion !== null && String(estacion).trim() !== '';
    let estacionInfo = null;
    let redIdf;
    try {
      redIdf = idfEstaciones.cargarRed().red;
      if (hayEstacion) estacionInfo = idfEstaciones.resolverEstacion(estacion);
    } catch (e) {
      const esEntrada = e instanceof idfEstaciones.EstacionIDFError && e.codigo !== 'RED_IDF_INVALIDA';
      const status = esEntrada ? 'entrada_invalida' : 'red_idf_invalida';
      return res.status(esEntrada ? 400 : 500).json({ ok: false, status, codigo: e.codigo ?? null, artifacts: [], report: null, outputDir: null, durationMs: 0, messages: [], warnings: [], errors: [e.message] });
    }
    const casoActivoEjec = leerCasoActivo();
    const estacionVal = estacionInfo ? estacionInfo.nombre : null;
    const criterioEstacion = estacionInfo ? 'usuario' : 'thiessen';

    // Directorio de salida aislado, reutilizando la convención existente salida_<caso>.
    // Sin execution_id formal (decisión congelada): se usa el patrón de directorio ya usado por HidroFlow.
    // HF-OUTLET-CABLEADO-001: si `out` es relativo (p. ej. "salida_HF-CASE-REAL-004"),
    // se resuelve SIEMPRE contra el toolbox (PROJECT_ROOT/07_TOOLBOX), no contra el CWD del servidor.
    // HF-STATE-003: si no viene `out`, se ejecuta SOBRE el CASO ACTIVO persistido
    // (no se crea un caso temporal regional de 453 km²).
    const baseToolbox = path.resolve(`${HF_ROOT}/07_TOOLBOX`);
    const outDir = out
      ? (path.isAbsolute(out) ? path.resolve(out) : path.resolve(baseToolbox, out))
      : (casoActivoEjec.out && normalizarOut(casoActivoEjec.out)
        ? path.resolve(baseToolbox, normalizarOut(casoActivoEjec.out))
        : `${baseToolbox}/salida_caso_ejecutar_${Date.now()}`);

    messages.push(estacionInfo
      ? `Estación IDF: ${estacionVal} (${estacionInfo.codigo}) impuesta por el usuario · red ${redIdf.nombre}`
      : `Estación IDF no impuesta: ponderación por Thiessen · red ${redIdf.nombre}`);

    // HF-OUTLET-CABLEADO-001: heredar el DRENAJE ADOPTADO al caso de ejecución.
    // El `run` escribe en <out>/hf_geo; si el caso raíz tiene outlet_adoptado.shp,
    // se propaga a hf_geo/ para que M04 lo use como referencia de outlet.
    try {
      const outAbs = path.resolve(outDir);
      if (outAbs.startsWith(baseToolbox + path.sep)) {
        const raiz = outAbs; // caso raíz (salida_<caso>)
        const hfGeoDir = path.join(raiz, 'hf_geo');
        if (fs.existsSync(path.join(raiz, 'outlet_adoptado.shp'))) {
          fs.mkdirSync(hfGeoDir, { recursive: true });
          for (const ext of ['shp', 'shx', 'dbf', 'prj', 'cpg']) {
            const s = path.join(raiz, `outlet_adoptado.${ext}`);
            if (fs.existsSync(s)) fs.copyFileSync(s, path.join(hfGeoDir, `outlet_adoptado.${ext}`));
          }
          const jsn = path.join(raiz, 'drenaje_adoptado.json');
          if (fs.existsSync(jsn)) fs.copyFileSync(jsn, path.join(hfGeoDir, 'drenaje_adoptado.json'));
          messages.push('DRENAJE ADOPTADO propagado al caso de ejecución (outlet_adoptado.shp → hf_geo/)');
        }
      }
    } catch (e) {
      warnings.push(`No se pudo propagar el drenaje adoptado: ${String(e)}`);
    }

    messages.push(`Preparando ejecución para lon=${lonN}, lat=${latN}`);
    messages.push(`MDT: ${mdtPath}`);
    messages.push(`Salida: ${outDir}`);

    // ── Contrato de identidad y contexto de la ejecución (HF-INT-001B) ──
    // Se escribe ANTES de ejecutar el CLI para que forme parte de la evidencia.
    const casoEntrada = {
      caso: {
        nombre: nombreCaso ?? null,
        nombreCuenca: nombreCuenca ?? null,
        otId: otId ?? null,
      },
      punto: {
        tipo: tipoPunto ?? null,
        crsOriginal: crsOriginal ?? null,
        coordenadaOriginal: {
          este: coordenadaOriginal?.este ?? null,
          norte: coordenadaOriginal?.norte ?? null,
        },
        coordenadaWGS84: {
          lon: lonN,
          lat: latN,
        },
      },
      ejecucion: {
        outputDir: outDir,
        estacion_idf: estacionVal,
        criterio_estacion: criterioEstacion,
        red_idf: { nombre: redIdf.nombre, archivo: redIdf.archivo, sha256: redIdf.sha256 },
        // Resultado IDF (estaciones y pesos, fracción fuera, advertencias): se
        // completa desde ContratoCuenca.json al terminar la ejecución.
        idf: null,
        // R4-C3-5: entrada del CN tal como se pidió; el origen resuelto (cn_origen.json) se añade al terminar.
        cn_entrada: usaC3
          ? { origen: 'c3', aceptarCnProvisional: aceptaProv, amc: amcVal }
          : { origen: 'usuario', cn: cnVal, impermeable: impermeableVal, amc: amcVal },
        cn_origen: null,
        // R4-C4-1: D y Δt tal como se pidieron (null = regla de las decisiones 34 y 35); la tormenta
        // resuelta (tormenta_diseno.json) se añade al terminar.
        tormenta_entrada: { duracion_min: duracionVal, dt_min: dtVal, hu: huVal, hietograma: hietVal },
        tormenta: null,
      },
    };
    try {
      fs.mkdirSync(outDir, { recursive: true });
      fs.writeFileSync(path.join(outDir, 'caso_entrada.json'), JSON.stringify(casoEntrada, null, 2), 'utf-8');
    } catch (e) {
      warnings.push(`No se pudo escribir caso_entrada.json: ${String(e)}`);
    }

    // ── Delegación al orquestador técnico existente ──
    const pythonExe = geo.PYTHON_EXE;
    const cliPath = `${HF_ROOT}/07_TOOLBOX/hidroflow_cli.py`;
    const args = [
      cliPath, 'run',
      '--dem', mdtPath,
      '--lon', String(lonN),
      '--lat', String(latN),
      '--out', outDir,
      ...(usaC3
        ? ['--cn-c3', ...(aceptaProv ? ['--aceptar-cn-provisional'] : [])]
        : ['--cn', String(cnVal), '--impermeable', String(impermeableVal)]),
      ...(amcVal ? ['--amc', amcVal] : []),
    ];
    if (estacionVal) args.push('--estacion', estacionVal);
    if (duracionVal !== null) args.push('--duracion', String(duracionVal));
    if (dtVal !== null) args.push('--dt', String(dtVal));
    if (huVal !== null) args.push('--hu', huVal);
    if (hietVal !== null) args.push('--hietograma', hietVal);
    if (pdf === true) args.push('--pdf');

    messages.push('Ejecutando hidroflow_cli.py run (FASES: HF-GEO → HF-HYDRO → HF-EXPEDIENTE)...');

    const { spawnSync } = require('child_process');
    const proc = spawnSync(pythonExe, args, {
      encoding: 'utf8',
      timeout: 300000, // límite operativo documentado (300 s)
      cwd: `${HF_ROOT}/07_TOOLBOX`,
    });

    const durationMs = Date.now() - t0;

    if (proc.error) {
      if (proc.error.code === 'ETIMEDOUT') {
        return tryRespond({ ok: false, status: 'timeout', artifacts: [], report: null, outputDir: outDir, durationMs, messages, warnings, errors: ['Timeout: el CLI excedió el límite de 300 s'] });
      }
      return tryRespond({ ok: false, status: 'error_ejecucion_cli', artifacts: [], report: null, outputDir: outDir, durationMs, messages, warnings, errors: [`Error ejecutando CLI: ${proc.error.message}`] });
    }

    const stdout = (proc.stdout || '').toString();
    const stderr = (proc.stderr || '').toString();
    if (stdout) messages.push(stdout.trim());
    if (stderr) warnings.push(stderr.trim());

    // R4-C3-5: error de CN del CLI (código 2, "ERROR: CN: …"; p. ej. CN de C3 provisional sin
    // aceptarCnProvisional) → 400 con el mensaje del CLI.
    const erroresCN = stderr.split(/\r?\n/).filter(l => l.startsWith('ERROR: CN: ')).map(l => l.replace(/^ERROR: CN: /, ''));
    if (proc.status === 2 && erroresCN.length) {
      return res.status(400).json({ ok: false, status: 'entrada_invalida', codigo: 'CN', artifacts: [], report: null, outputDir: outDir, durationMs, messages, warnings, errors: erroresCN });
    }
    // R4-C4-1: error de D/Δt del CLI ("ERROR: TORMENTA: …", código 2) → 400.
    const erroresTorm = stderr.split(/\r?\n/).filter(l => l.startsWith('ERROR: TORMENTA: ')).map(l => l.replace(/^ERROR: TORMENTA: /, ''));
    if (proc.status === 2 && erroresTorm.length) {
      return res.status(400).json({ ok: false, status: 'entrada_invalida', codigo: 'TORMENTA', artifacts: [], report: null, outputDir: outDir, durationMs, messages, warnings, errors: erroresTorm });
    }

    // ── Verificación física de artefactos ──
    const expMd = `${outDir}/expediente/expediente.md`;
    const expPdf = `${outDir}/expediente/expediente.pdf`;
    const hfGeoDir = `${outDir}/hf_geo`;

    const artifacts = [];
    if (fs.existsSync(hfGeoDir)) {
      artifacts.push(hfGeoDir);
      const parametros = `${hfGeoDir}/parametros.json`;
      const contrato = `${hfGeoDir}/ContratoCuenca.json`;
      const hidrograma = `${hfGeoDir}/hidrograma_qt.csv`;
      if (fs.existsSync(parametros)) artifacts.push(parametros);
      if (fs.existsSync(contrato)) artifacts.push(contrato);
      if (fs.existsSync(hidrograma)) artifacts.push(hidrograma);
    }

    // R4-C2b-2: registrar en caso_entrada.json el resultado IDF de la corrida.
    let idfResultado = null;
    try {
      const contratoPath = `${hfGeoDir}/ContratoCuenca.json`;
      if (proc.status === 0 && fs.existsSync(contratoPath)) {
        const h = JSON.parse(fs.readFileSync(contratoPath, 'utf-8')).hidrogramas || {};
        idfResultado = {
          criterio_estacion: h.criterio_estacion ?? null,
          red_idf: h.red_idf ?? null,
          estaciones_idf: h.estaciones_idf ?? [],
          fraccion_fuera_dominio: h.fraccion_fuera_dominio ?? null,
          advertencias_idf: h.advertencias_idf ?? [],
        };
        for (const a of idfResultado.advertencias_idf) warnings.push(`ADVERTENCIA IDF: ${a}`);
        casoEntrada.ejecucion.idf = idfResultado;
        const origenPath = `${hfGeoDir}/cn_origen.json`;
        if (fs.existsSync(origenPath)) {
          const o = JSON.parse(fs.readFileSync(origenPath, 'utf-8'));
          casoEntrada.ejecucion.cn_origen = {
            origen: o.origen, estado: o.estado, aceptacion_cn_provisional: o.aceptacion_cn_provisional,
            cn_base: o.cn_base, cn_efectivo: o.cn_efectivo, amc: o.amc, amc_origen: o.amc_origen,
            pct_impermeable_mezcla: o.pct_impermeable_mezcla, cn_json: o.cn_json, hsg_cn: o.hsg_cn,
          };
          if (o.estado === 'provisional') warnings.push(`CN de C3 provisional (aceptado de forma explícita): ${o.cn_base}`);
        }
        // R4-C4-1: tormenta resuelta (D, Δt, origen, convergencia, ARC y fuente de la conversión).
        const tormentaPath = `${hfGeoDir}/tormenta_diseno.json`;
        if (fs.existsSync(tormentaPath)) {
          const t = JSON.parse(fs.readFileSync(tormentaPath, 'utf-8'));
          casoEntrada.ejecucion.tormenta = {
            duracion_min: t.duracion_min, duracion_origen: t.duracion_origen,
            dt_min: t.dt_min, dt_origen: t.dt_origen, dt_le_0133tc: t.dt_le_0133tc,
            convergio: t.convergencia ? t.convergencia.convergio : null,
            estado_convergencia: t.convergencia ? t.convergencia.estado : null,
            error_estimado_rel: t.convergencia ? t.convergencia.error_estimado_rel : null,
            historial_dt: t.convergencia ? t.convergencia.historial : null,
            hu: t.hidrograma_unitario ? { metodo: t.hidrograma_unitario.metodo, metodo_hu: t.hidrograma_unitario.metodo_hu, origen: t.hidrograma_unitario.origen } : null,
            hietograma: t.hietograma ? { metodo: t.hietograma.metodo, origen: t.hietograma.origen } : null,
            advertencia_fuerte_d_fuera_rango_idf: t.advertencia_fuerte_d_fuera_rango_idf ?? null,
            arc_corrida: t.arc?.arc_corrida ?? null, arc_diseno: t.arc?.arc_diseno ?? null,
            conversion_arc: t.arc?.conversion ? { id: t.arc.conversion.id, sha256_contenido: t.arc.conversion.sha256_contenido } : null,
            advertencias: t.advertencias ?? [],
          };
          for (const a of t.advertencias || []) warnings.push(`ADVERTENCIA C4: ${a}`);
        }
        fs.writeFileSync(path.join(outDir, 'caso_entrada.json'), JSON.stringify(casoEntrada, null, 2), 'utf-8');
      }
    } catch (e) {
      warnings.push(`No se pudo registrar el resultado IDF en caso_entrada.json: ${String(e)}`);
    }

    const hasMd = fs.existsSync(expMd);
    const hasPdf = fs.existsSync(expPdf);
    const expHtml = `${outDir}/expediente/expediente.html`;
    const hasHtml = fs.existsSync(expHtml);

    // HF-STATE-003: persistir el CASO ACTIVO ejecutado (sobrevive refresh).
    // Solo cuando la ejecución produjo evidencia válida (expediente.md).
    if (proc.status === 0 && hasMd) {
      const outPersistido = normalizarOut(outDir);
      if (outPersistido) guardarCasoActivo({ out: outPersistido });
    }

    if (proc.status === 0 && hasMd) {
      const report = {
        markdown: expMd,
        pdf: hasPdf ? expPdf : null,
        html: hasHtml ? expHtml : null, // fallback del motor PDF (pdf_builder modo html)
      };
      if (hasMd) artifacts.push(expMd);
      if (hasPdf) artifacts.push(expPdf);
      if (hasHtml && !hasPdf) artifacts.push(expHtml);
      if (!hasPdf) {
        warnings.push('PDF físico no generado: el motor usó modo HTML (sin wkhtmltopdf/xelatex/pdflatex). Reporte imprimible en expediente.html.');
      }
      return tryRespond({ ok: true, status: 'completado', idf: idfResultado, cn: casoEntrada.ejecucion.cn_origen, artifacts, report, outputDir: outDir, durationMs, messages, warnings, errors });
    }

    // ── Manejo de errores diferenciado ──
    // R4-C2b-2: el error de dominio de Thiessen (fracción fuera, estación más cercana,
    // cómo continuar) se expone tal cual en errors; el resto de la lógica no cambia.
    for (const linea of stderr.split(/\r?\n/)) {
      if (linea.startsWith('ERROR: Thiessen:')) errors.push(linea.replace(/^ERROR: /, ''));
    }
    if (!hasMd) {
      errors.push('Artefacto esperado inexistente: no se generó expediente.md');
      return tryRespond({ ok: false, status: 'salida_incompleta', artifacts, report: null, outputDir: outDir, durationMs, messages, warnings, errors });
    }

    errors.push(`El CLI terminó con código ${proc.status} (fallo en HF-GEO/HF-HIDRO/HF-EXPEDIENTE). Ver stderr.`);
    return tryRespond({ ok: false, status: 'error_ejecucion_cli', artifacts, report: null, outputDir: outDir, durationMs, messages, warnings, errors });
  } catch (e) {
    if (!res.headersSent) {
      res.status(500).json({ ok: false, status: 'error_interno', artifacts: [], report: null, outputDir: null, durationMs: Date.now() - t0, messages: [], warnings: [], errors: [String(e)] });
    }
  }
});

app.get('/api/caso/snap', (req, res) => {
  // HF-UI-OUTLET-001: expone el punto snapped del caso para validación visual.
  // Lectura del snapped.shp (producto de HF-GEO M04). NO modifica el motor SNAP.
  const out = String(req.query?.out || '');
  const base = path.resolve(`${HF_ROOT}/07_TOOLBOX`);
  const absDir = path.resolve(base, out);
  if (!absDir.startsWith(base + path.sep)) {
    return res.status(400).json({ ok: false, error: 'Directorio fuera de lo permitido' });
  }
  const snappedShp = path.join(absDir, 'hf_geo', 'temp', 'snapped.shp');
  const pourShp = path.join(absDir, 'hf_geo', 'temp', 'pour_point.shp');
  const snappedShp2 = path.join(absDir, 'temp', 'snapped.shp');
  const pourShp2 = path.join(absDir, 'temp', 'pour_point.shp');
  const py = geo.PYTHON_EXE;
  const scriptFile = path.join(`${HF_ROOT}/07_TOOLBOX`, '_snap_tmp.py');
  const script = `
import sys, json, os
import warnings
warnings.filterwarnings("ignore")
import geopandas as gpd, pyproj
sn_path = r"""${snappedShp}"""
pp_path = r"""${pourShp}"""
sn_path2 = r"""${snappedShp2}"""
pp_path2 = r"""${pourShp2}"""
# HF-OUTLET-SYNC-001: elegir el archivo MÁS RECIENTE entre hf_geo/temp y temp
def mas_reciente(a, b):
    if not os.path.exists(a): return b
    if not os.path.exists(b): return a
    return a if os.path.getmtime(a) >= os.path.getmtime(b) else b
sn_sel = mas_reciente(sn_path, sn_path2)
pp_sel = mas_reciente(pp_path, pp_path2)
sn = gpd.read_file(sn_sel) if os.path.exists(sn_sel) else None
pp = gpd.read_file(pp_sel) if os.path.exists(pp_sel) else None
def pt(gdf):
    if gdf is None or gdf.empty: return None
    g = gdf.geometry.iloc[0]
    x, y = g.x, g.y
    tr = pyproj.Transformer.from_crs(gdf.crs, "EPSG:4326", always_xy=True)
    x, y = tr.transform(x, y)
    return {"x": float(x), "y": float(y)}
out = {"snapped": pt(sn), "pour": pt(pp)}
print("__HF_JSON__" + json.dumps(out))
`;
  try {
    fs.writeFileSync(scriptFile, script, 'utf-8');
    const pyOut = execSync(`"${py}" "${scriptFile}"`, {
      encoding: 'utf8', timeout: 30000, cwd: `${HF_ROOT}/07_TOOLBOX`,
    });
    const marker = pyOut.lastIndexOf('__HF_JSON__');
    const parsed = JSON.parse(pyOut.slice(marker + '__HF_JSON__'.length).trim());
    return res.json({ ok: true, ...parsed, out: absDir });
  } catch (e) {
    return res.status(500).json({ ok: false, error: String(e) });
  }
});

app.get('/api/red', (req, res) => {
  // HF-UI-DRAINAGE-001: red hídrica lineal ligera para visualización.
  // Recorta streams_urban_1000_medellin.gpkg (148k LineString, EPSG:9377) al bbox
  // de la cuenca del caso y devuelve GeoJSON de líneas (filtrado, no pixel-based).
  const out = String(req.query?.out || '');
  const base = path.resolve(`${HF_ROOT}/07_TOOLBOX`);
  const absDir = path.resolve(base, out);
  if (!absDir.startsWith(base + path.sep)) {
    return res.status(400).json({ ok: false, error: 'Directorio fuera de lo permitido' });
  }
  const py = geo.PYTHON_EXE;
  const scriptFile = path.join(`${HF_ROOT}/07_TOOLBOX`, '_red_tmp.py');
  // Rutas resueltas en JS (el script Python las recibe interpoladas, no usa variables JS)
  const cuencaAbs = path.join(absDir, 'geojson', 'cuenca.geojson');
  const pourAbs = path.join(absDir, 'hf_geo', 'temp', 'pour_point.shp');
  const snapAbs = path.join(absDir, 'hf_geo', 'temp', 'snapped.shp');
  const flowaccAbs = path.join(absDir, 'hf_geo', 'temp', 'flowacc.tif');
  const flowdirAbs = path.join(absDir, 'hf_geo', 'temp', 'flowdir.tif');
  const gpkgAbs = `${HF_DATA}/04_STREAMS_VECTOR/streams_urban_1000_medellin.gpkg`;
  const script = `
import json, os, sys
import warnings
warnings.filterwarnings("ignore")
import geopandas as gpd
import shapely.geometry as _sg
import numpy as np
cuenca_path = r"""${cuencaAbs}"""
gpkg_path = r"""${gpkgAbs}"""
pour_path = r"""${pourAbs}"""
snap_path = r"""${snapAbs}"""
flowacc_path = r"""${flowaccAbs}"""
flowdir_path = r"""${flowdirAbs}"""
if not os.path.exists(cuenca_path):
    print("__HF_RED__" + json.dumps({"ok": False, "error": "cuenca.geojson no existe"}))
    sys.exit(0)
cu = gpd.read_file(cuenca_path).to_crs("EPSG:9377")
# HF-UI-DRAINAGE-LOCAL-001: punto aportado (pour) y snap, ambos en WGS84
punto_ap = None
punto_pc = None
for pshp in [snap_path, pour_path]:
    if os.path.exists(pshp):
        gdfp = gpd.read_file(pshp).to_crs("EPSG:4326")
        if not gdfp.empty:
            g0 = gdfp.geometry.iloc[0]
            if punto_pc is None:
                punto_pc = (g0.x, g0.y)
            else:
                punto_ap = (g0.x, g0.y)
# si no hay pour, usar snap como aportado (fallback)
if punto_ap is None and punto_pc is not None:
    punto_ap = punto_pc
red = gpd.read_file(gpkg_path, bbox=tuple(cu.total_bounds))
# HF-UI-CONTEXTO-LOCAL-001: marcar Río Medellín y confluencias SOBRE TODA la red del bbox,
# ANTES de priorizar, para que la vista local no pierda tributarios del cauce capturado.
red = red[red.geometry.notna()].copy()
red = red.to_crs("EPSG:4326")
cauce_path = os.path.join(os.path.dirname(cuenca_path), 'cauce_ppal.geojson')
if not os.path.exists(cauce_path):
    cauce_path = os.path.join(os.path.dirname(os.path.dirname(cuenca_path)), 'cauce_ppal.geojson')
red['es_rio'] = False
confluencias = []
try:
    if os.path.exists(cauce_path):
        ca = gpd.read_file(cauce_path).to_crs("EPSG:4326")
        if len(ca) and ca.geometry.iloc[0] is not None:
            cauce_line = ca.geometry.iloc[0]
            tol = 0.0015  # ~167 m (cauce HF-GEO vs red SIATA desalineados ~89 m)
            cb = cauce_line.bounds  # (minx,miny,maxx,maxy)
            mask = red.geometry.envelope.intersects(
                _sg.box(cb[0]-tol, cb[2]+tol, cb[1]-tol, cb[3]+tol))
            sub = red[mask].copy()
            # Río Medellín: tramos de red que están cerca del cauce capturado (tolerancia estricta)
            sub['es_rio'] = sub.geometry.distance(cauce_line) <= 0.0008
            red.loc[sub.index, 'es_rio'] = sub['es_rio']
            # confluencias: extremos de tramos tributarios que quedan pegados al cauce
            seen = set()
            for g2 in sub.geometry:
                coords = list(g2.coords)
                if len(coords) < 2: continue
                for e in [_sg.Point(coords[0]), _sg.Point(coords[-1])]:
                    if cauce_line.distance(e) <= 0.0012:
                        k = (round(e.x, 6), round(e.y, 6))
                        if k not in seen:
                            seen.add(k)
                            confluencias.append([float(e.x), float(e.y)])
except Exception:
    pass
# HF-UI-VILLASOCORRO-001: extraer la quebrada local (drenaje continuo que desemboca en el río).
# Estrategia probada: usar streams.tif del caso (red de drenaje real de HF-GEO, umbral ya aplicado),
# tomar la celda de stream más cercana al punto, trazar aguas arriba y aguas abajo hasta el río.
quebrada_local = None
try:
    if os.path.exists(flowacc_path) and os.path.exists(flowdir_path) and punto_ap:
        import rasterio
        from shapely.geometry import LineString as _LS
        streams_path = os.path.join(os.path.dirname(flowacc_path), 'streams.tif')
        if os.path.exists(streams_path):
            with rasterio.open(flowacc_path) as _acc, rasterio.open(flowdir_path) as _fd, rasterio.open(streams_path) as _st:
                acc = _acc.read(1); fdir = _fd.read(1); streams = _st.read(1)
                DD = {1:(0,1),2:(1,1),4:(1,0),8:(1,-1),16:(0,-1),32:(-1,-1),64:(-1,0),128:(-1,1)}
                # punto aportado a CRS del raster
                gdf_ap = gpd.GeoSeries([_sg.Point(punto_ap)], crs="EPSG:4326").to_crs(_acc.crs)
                apx, apy = gdf_ap.iloc[0].x, gdf_ap.iloc[0].y
                rp, cp = _acc.index(apx, apy)
                # celda de stream más cercana al punto
                rr, cc = np.where(streams == 1)
                if len(rr):
                    dd = (rr-rp)**2 + (cc-cp)**2
                    i = int(np.argmin(dd))
                    sr, sc = int(rr[i]), int(cc[i])
                    def _drena_hacia(nr, nc, rr, cc):
                        d = fdir[nr, nc]
                        if d == -32768 or d not in DD: return False
                        dr, dc = DD[d]
                        return (nr+dr == rr and nc+dc == cc)
                    # aguas arriba desde el stream: brazo principal (mayor acc)
                    arriba = []; seen = set([(sr, sc)])
                    cr, cc = sr, sc
                    while True:
                        arriba.append((cr, cc))
                        hijos = []
                        for dr in (-1,0,1):
                            for dc in (-1,0,1):
                                if dr == 0 and dc == 0: continue
                                nr, nc = cr+dr, cc+dc
                                if not (0 <= nr < streams.shape[0] and 0 <= nc < streams.shape[1]): continue
                                if (nr, nc) in seen: continue
                                if streams[nr, nc] == 1 and _drena_hacia(nr, nc, cr, cc):
                                    hijos.append((nr, nc, acc[nr, nc]))
                        if not hijos: break
                        hijos.sort(key=lambda x: -x[2])
                        cr, cc = hijos[0][0], hijos[0][1]
                        seen.add((cr, cc))
                    # aguas abajo desde el stream hasta el río (acc alta)
                    abajo = []; cr, cc = sr, sc
                    seen2 = set()
                    for _ in range(3000):
                        if acc[cr, cc] >= 100000: break
                        d = fdir[cr, cc]
                        if d == -32768 or d not in DD: break
                        dr, dc = DD[d]; nr, nc = cr+dr, cc+dc
                        if (nr, nc) in seen2: break
                        seen2.add((nr, nc)); cr, cc = nr, nc
                        abajo.append((cr, cc))
                    cauce = arriba + abajo
                    if len(cauce) > 5:
                        coords = [_acc.xy(x, y) for x, y in cauce]
                        lon = sum(np.hypot(coords[i+1][0]-coords[i][0], coords[i+1][1]-coords[i][1]) for i in range(len(coords)-1))
                        if lon > 200:
                            ql_line = _LS(coords)
                            ql_gdf = gpd.GeoSeries([ql_line], crs=_acc.crs).to_crs("EPSG:4326")
                            ql_coords = [list(c) for c in ql_gdf.iloc[0].coords]
                            dap = np.sqrt(dd[i]) * abs(_acc.transform.a)
                            quebrada_local = {
                                "coords": ql_coords,
                                "len_m": round(float(lon)),
                                "stream_ap_m": round(float(dap)),
                                "metodo": "streams.tif + flowdir (HF-GEO)",
                            }
except Exception:
    quebrada_local = None
# priorizar líneas cerca del punto aportado (drenaje local) — usa el aportado, no el snap
except Exception:
    quebrada_local = None
# priorizar líneas cerca del punto aportado (drenaje local) — usa el aportado, no el snap
if punto_pc:
    pct = _sg.Point(punto_pc)
    red['dist_pc'] = red.geometry.distance(pct)
    red = red.sort_values('dist_pc')
    red = red.head(2000)
# HF-UI-DRAINAGE-LOCAL-001: distancia al punto aportado (metros) y segmento que contiene el punto.
# El segmento del punto es el tramo NO-río más cercano (la quebrada local), no el río.
red['dist_ap'] = 1e18
seg_punto = None
if punto_ap:
    ap_pt = _sg.Point(punto_ap)
    red['dist_ap'] = red.geometry.distance(ap_pt) * 111320 * 0.9  # aprox m (cos lat ≈ 0.9)
    sub_norio = red[~red['es_rio']]
    if len(sub_norio):
        seg_punto = int(sub_norio['dist_ap'].idxmin())
# confluencias: mantener solo las que queden dentro del bbox de la muestra priorizada
if len(red) and confluencias:
    bx = red.total_bounds
    confluencias = [c for c in confluencias if bx[0]-0.001 <= c[0] <= bx[2]+0.001 and bx[1]-0.001 <= c[1] <= bx[3]+0.001]
out = red
feats = []
for i, row in out.iterrows():
    g = row.geometry
    if g is None or g.is_empty: continue
    coords = [list(c[:2]) for c in g.coords]
    feats.append({"type": "Feature", "properties": {"id": i, "order": str(row.get("Order", "")), "es_rio": bool(row.get("es_rio", False)), "dist_ap": float(row.get("dist_ap", -1)), "es_segmento_punto": bool(seg_punto is not None and int(i) == seg_punto)}, "geometry": {"type": "LineString", "coordinates": coords}})
payload = {"type": "FeatureCollection", "features": feats, "count": len(feats), "confluencias": confluencias, "punto_ap": punto_ap, "segmento_punto": seg_punto, "quebrada_local": quebrada_local, "crs_name": "EPSG:4326"}
print("__HF_RED__" + json.dumps(payload))
`;
  try {
    fs.writeFileSync(scriptFile, script, 'utf-8');
    const pyOut = execSync(`"${py}" "${scriptFile}"`, {
      encoding: 'utf8', timeout: 180000, maxBuffer: 100 * 1024 * 1024, cwd: `${HF_ROOT}/07_TOOLBOX`,
    });
    const marker = pyOut.lastIndexOf('__HF_RED__');
    const parsed = JSON.parse(pyOut.slice(marker + '__HF_RED__'.length).trim());
    return res.json(parsed);
  } catch (e) {
    return res.status(500).json({ ok: false, error: String(e) });
  }
});

app.get('/api/red/eps', (req, res) => {
  // HF-EPS-004: RED HÍDRICA EPS — fuente OFICIAL = red del caso generada por HF-GEO.
  // Vectoriza streams.tif + flowdir.tif del caso (M06) a polilíneas ligera
  // (recorte a cuenca + buffer), reproyecta a EPSG:4326 y deriva confluencias.
  // Portable: funciona con CUALQUIER DEM/ubicación (no depende del Valle de Aburrá).
  const out = String(req.query?.out || '');
  const base = path.resolve(`${HF_ROOT}/07_TOOLBOX`);
  const absDir = path.resolve(base, out);
  if (!absDir.startsWith(base + path.sep)) {
    return res.status(400).json({ ok: false, error: 'Directorio fuera de lo permitido' });
  }
  const wbtDir = path.join(absDir, 'hf_geo', 'temp');
  const streamsTif = path.join(wbtDir, 'streams.tif');
  const flowdirTif = path.join(wbtDir, 'flowdir.tif');
  const outGeojson = path.join(absDir, 'hf_geo', 'geojson', 'red_eps.geojson');
  if (!fs.existsSync(streamsTif) || !fs.existsSync(flowdirTif)) {
    return res.status(404).json({ ok: false, error: 'El caso no tiene red HF-GEO (streams.tif/flowdir.tif). Ejecute caracterización.' });
  }
  // HF-EPS-004: cache — si red_eps.geojson ya se generó para este caso, devolverlo
  // directamente (evita re-vectorizar 982k líneas en cada request).
  if (fs.existsSync(outGeojson)) {
    const payload = JSON.parse(fs.readFileSync(outGeojson, 'utf-8'));
    return res.json({ ok: true, cache: true, ...payload });
  }
  const py = geo.PYTHON_EXE;
  const scriptFile = path.join(`${HF_ROOT}/07_TOOLBOX`, '_red_eps_tmp.py');
  const wbtDirF = wbtDir.replace(/\\/g, '/');
  const cuencaAbs = path.join(absDir, 'hf_geo', 'geojson', 'cuenca.geojson');
  const script = `
import os, sys, json, warnings
warnings.filterwarnings("ignore")
import geopandas as gpd
from shapely.geometry import box, Point
wbt_dir = r"""${wbtDirF}"""
cuenca_path = r"""${cuencaAbs.replace(/\\/g, '/')}"""
out_geojson = r"""${outGeojson.replace(/\\/g, '/')}"""
buffer_m = 1000
sys.path.insert(0, r'${HF_ROOT}/07_TOOLBOX')
from hf_geo.wbt_runner import obtener_wbt
streams = os.path.join(wbt_dir, 'streams.tif')
d8 = os.path.join(wbt_dir, 'flowdir.tif')
red_shp = os.path.join(wbt_dir, '_red_eps_raw.shp')
wbt = obtener_wbt(wbt_dir)
wbt.raster_streams_to_vector(streams=streams, d8_pntr=d8, output=red_shp, esri_pntr=True)
g = gpd.read_file(red_shp)
if g.crs is None:
    g = g.set_crs('EPSG:32618')
cu = gpd.read_file(cuenca_path).to_crs('EPSG:32618')
bb = cu.total_bounds
clip = box(bb[0]-buffer_m, bb[1]-buffer_m, bb[2]+buffer_m, bb[3]+buffer_m)
g = g[g.intersects(clip)].copy()
g = g.to_crs('EPSG:4326')
g = g[g.geometry.notna() & (g.geometry.geom_type == 'LineString')].copy()
def _len_m(geom):
    return geom.length * 111320 * 0.9
g['_len_m'] = g.geometry.map(_len_m)
g = g[g['_len_m'] >= 15].copy()
g = g.sort_values('_len_m', ascending=False)
g['len_m'] = g['_len_m'].round(1)
g = g.drop(columns=['_len_m'])
tol = 0.00025
extremos = []
for geom in g.geometry:
    c = list(geom.coords)
    if len(c) >= 2:
        extremos.append(Point(c[0]))
        extremos.append(Point(c[-1]))
pts = gpd.GeoSeries(extremos, crs='EPSG:4326')
buf = pts.buffer(tol)
merged = buf.unary_union
confluencias = []
if not merged.is_empty:
    if merged.geom_type == 'MultiPolygon':
        for poly in merged.geoms:
            confluencias.append([poly.centroid.x, poly.centroid.y])
    elif merged.geom_type == 'Polygon':
        confluencias.append([merged.centroid.x, merged.centroid.y])
feats = []
for _, row in g.iterrows():
    coords = [list(c[:2]) for c in row.geometry.coords]
    feats.append({"type": "Feature", "properties": {"len_m": row['len_m']}, "geometry": {"type": "LineString", "coordinates": coords}})
payload = {"type": "FeatureCollection", "features": feats, "confluencias": confluencias, "count": len(feats), "crs": "EPSG:4326", "fuente": "HF-GEO red del caso (streams.tif + flowdir.tif vectorizado)"}
os.makedirs(os.path.dirname(out_geojson), exist_ok=True)
with open(out_geojson, 'w', encoding='utf-8') as f:
    json.dump(payload, f, ensure_ascii=False)
print('__HF_RED_EPS__' + json.dumps({"ok": True, "count": len(feats), "confluencias": len(confluencias), "size_kb": round(os.path.getsize(out_geojson)/1024, 1)}))
`;
  try {
    fs.writeFileSync(scriptFile, script, 'utf-8');
    const pyOut = execSync(`"${py}" "${scriptFile}"`, { encoding: 'utf-8', timeout: 120000, maxBuffer: 20 * 1024 * 1024, cwd: `${HF_ROOT}/07_TOOLBOX` });
    const marker = '__HF_RED_EPS__';
    const idx = pyOut.lastIndexOf(marker);
    if (idx < 0) throw new Error('Salida Python inesperada');
    const meta = JSON.parse(pyOut.slice(idx + marker.length).trim());
    const payload = JSON.parse(fs.readFileSync(outGeojson, 'utf-8'));
    return res.json({ ...meta, ...payload });
  } catch (e) {
    return res.status(500).json({ ok: false, error: String(e) });
  }
});

app.get('/api/red/eps/nombres', (req, res) => {
  // HF-EPS-007 (FASE 1): nombres de quebradas del territorio del caso.
  // Fuente: KMZ/GDB AMVA (red_hidrica_aaron.gdb, capa de referencia externa).
  // Recorta por bbox de cuenca + buffer y devuelve tramos con nombre real.
  // Regla: si no hay fuente disponible, respuesta vacía (el EPS no inventa nombres).
  const out = String(req.query?.out || '');
  const base = path.resolve(`${HF_ROOT}/07_TOOLBOX`);
  const absDir = path.resolve(base, out);
  if (!absDir.startsWith(base + path.sep)) {
    return res.status(400).json({ ok: false, error: 'Directorio fuera de lo permitido' });
  }
  const gdbPath = `${HF_DATA}/00_BASE/red_hidrica_aaron.gdb`;
  const cuencaAbs = path.join(absDir, 'hf_geo', 'geojson', 'cuenca.geojson');
  if (!fs.existsSync(cuencaAbs)) {
    return res.status(404).json({ ok: false, error: 'El caso no tiene cuenca.geojson. Ejecute caracterización.' });
  }
  const py = geo.PYTHON_EXE;
  const scriptFile = path.join(`${HF_ROOT}/07_TOOLBOX`, '_red_nombres_tmp.py');
  const script = `
import json, os, sys, warnings
warnings.filterwarnings("ignore")
import geopandas as gpd
from shapely.geometry import box
gdb_path = r"""${gdbPath}"""
cuenca_path = r"""${cuencaAbs.replace(/\\/g, '/')}"""
buffer_m = 1500
cu = gpd.read_file(cuenca_path).to_crs("EPSG:4326")
bb = cu.total_bounds
clip = box(bb[0]-buffer_m/111320/0.9, bb[1]-buffer_m/110540, bb[2]+buffer_m/111320/0.9, bb[3]+buffer_m/110540)
try:
    g = gpd.read_file(gdb_path, layer='Polylines', bbox=(clip.bounds), ignore_geometry=False)
except Exception:
    print("__HF_NOMBRES__" + json.dumps({"ok": True, "count": 0, "features": [], "error": "gdb_no_disponible"}))
    sys.exit(0)
g = g[g.geometry.notna()].copy()
g = g[g.intersects(clip)].copy()
g = g.to_crs("EPSG:4326")
# HF-EPS-007: la GDB AMVA es MultiLineString; normalizar a LineString (primera parte)
def a_linea(geom):
    if geom.geom_type == 'LineString': return geom
    if geom.geom_type == 'MultiLineString':
        try:
            for part in geom.geoms:
                if part.geom_type == 'LineString': return part
        except Exception:
            return None
    return None
g['geometry'] = g['geometry'].map(a_linea)
g = g[g.geometry.notna()].copy()
def nombre_valido(n):
    if not n or not isinstance(n, str): return False
    s = n.strip().upper()
    return s.startswith("QUEBRADA") or s.startswith("RIO") or s.startswith("CAÑO") or s.startswith("CANO")
g['nombre'] = g['Name'].map(lambda n: str(n).strip().upper() if nombre_valido(n) else None)
g = g[g['nombre'].notna()].copy()
feats = []
for _, row in g.iterrows():
    coords = [list(c[:2]) for c in row.geometry.coords]
    feats.append({"type": "Feature", "properties": {"nombre": row['nombre']}, "geometry": {"type": "LineString", "coordinates": coords}})
payload = {"type": "FeatureCollection", "features": feats, "count": len(feats), "crs": "EPSG:4326", "fuente": "KMZ/GDB AMVA (capa de referencia externa)"}
print("__HF_NOMBRES__" + json.dumps(payload, ensure_ascii=False))
`;
  try {
    fs.writeFileSync(scriptFile, script, 'utf-8');
    const pyOut = execSync(`"${py}" "${scriptFile}"`, { encoding: 'utf-8', timeout: 90000, maxBuffer: 20 * 1024 * 1024, cwd: `${HF_ROOT}/07_TOOLBOX` });
    const marker = '__HF_NOMBRES__';
    const idx = pyOut.lastIndexOf(marker);
    if (idx < 0) throw new Error('Salida Python inesperada');
    return res.json(JSON.parse(pyOut.slice(idx + marker.length).trim()));
  } catch (e) {
    return res.status(500).json({ ok: false, error: String(e) });
  }
});

app.get('/api/artefacto', async (req, res) => {
  // HF-VIS-003: lectura trazable de artefactos del caso para visualización en producto.
  // HF-UI-DRAINAGE-003: normaliza todo geojson a EPSG:4326 antes de entregarlo al frontend
  // (cuenca ya era 4326, pero cauce_ppal/otros llegaban en EPSG:32618 y rompían el fitBounds).
  const rel = String(req.query?.ruta || '');
  const base = path.resolve(`${HF_ROOT}/07_TOOLBOX`);
  const abs = path.resolve(base, rel);
  if (!abs.startsWith(base + path.sep)) {
    return res.status(400).json({ ok: false, error: 'Ruta fuera del directorio permitido' });
  }
  if (!fs.existsSync(abs)) {
    return res.status(404).json({ ok: false, error: 'Artefacto no encontrado: ' + rel });
  }
  try {
    const ext = path.extname(abs).toLowerCase();
    if (ext === '.json') {
      return res.json(JSON.parse(fs.readFileSync(abs, 'utf-8')));
    }
    if (ext === '.geojson') {
      // Reproyección a EPSG:4326 mediante geopandas/pyproj (misma infra que /api/red y /api/caso/snap)
      const py = geo.PYTHON_EXE;
      const scriptFile = path.join(`${HF_ROOT}/07_TOOLBOX`, '_geojson_norm_tmp.py');
      const absF = abs.replace(/\\/g, '/');
      const script = `
import json, sys, os
import warnings
warnings.filterwarnings("ignore")
import geopandas as gpd
src = r"""${absF}"""
out = r"""${absF}"""
gdf = gpd.read_file(src)
if gdf.crs is None:
    payload = {"type": "FeatureCollection", "features": json.load(open(src, encoding="utf-8")) if src.endswith(".geojson") else []}
    print("__HF_GEOJSON__" + json.dumps(payload, ensure_ascii=False))
    sys.exit(0)
gdf = gdf.to_crs("EPSG:4326")
feats = json.loads(gdf.to_json())
payload = {"type": "FeatureCollection", "features": feats["features"]}
print("__HF_GEOJSON__" + json.dumps(payload, ensure_ascii=False))
`;
      fs.writeFileSync(scriptFile, script, 'utf-8');
      const pyOut = execSync(`"${py}" "${scriptFile}"`, { encoding: 'utf-8', maxBuffer: 100 * 1024 * 1024, timeout: 120000 });
      const marker = '__HF_GEOJSON__';
      const idx = pyOut.indexOf(marker);
      if (idx < 0) throw new Error('Salida Python inesperada');
      return res.json(JSON.parse(pyOut.slice(idx + marker.length).trim()));
    }
    if (ext === '.csv') {
      return res.type('text/csv').send(fs.readFileSync(abs, 'utf-8'));
    }
    return res.send(fs.readFileSync(abs, 'utf-8'));
  } catch (e) {
    return res.status(500).json({ ok: false, error: String(e) });
  }
});

// HF-OUTLET-ADOPT-001: adoptar explícitamente un drenaje (quebrada local) como referencia de outlet.
// Guarda la geometría seleccionada en el caso para que HF-GEO la use como pour point.
app.post('/api/caso/adoptar', async (req, res) => {
  const { out, nombre, coords, len_m, outlet, punto_ap } = (req.body || {});
  const base = path.resolve(`${HF_ROOT}/07_TOOLBOX`);
  const absDir = path.resolve(base, out);
  if (!absDir.startsWith(base + path.sep)) {
    return res.status(400).json({ ok: false, error: 'Directorio fuera de lo permitido' });
  }
  if (!Array.isArray(coords) || coords.length < 2) {
    return res.status(400).json({ ok: false, error: 'Geometría del drenaje inválida' });
  }
  try {
    // Punto outlet adoptado (WGS84):
    // Si el usuario pasó punto_ap (punto aportado), se proyecta sobre la quebrada para que el
    // pour point quede EN la quebrada local (no en la desembocadura, que cae en el río).
    const py2 = geo.PYTHON_EXE;
    const scriptFile2 = path.join(`${HF_ROOT}/07_TOOLBOX`, '_adoptar_proy_tmp.py');
    const coordsJson = JSON.stringify(coords);
    const script2 = `
import json, sys
from shapely.geometry import LineString, Point
coords = ${coordsJson}
line = LineString(coords)
outlet_pt = None
${punto_ap && typeof punto_ap.lon === 'number' ? `
p0 = (${punto_ap.lon}, ${punto_ap.lat})
outlet_pt = list(line.interpolate(line.project(Point(p0))).coords)[0]
` : `outlet_pt = coords[-1]`}
print("__HF_ADOPTAR_PROY__" + json.dumps({"outlet_wgs84": list(outlet_pt)}))
`;
    fs.writeFileSync(scriptFile2, script2, 'utf-8');
    const pyOut2 = execSync(`"${py2}" "${scriptFile2}"`, { encoding: 'utf-8', maxBuffer: 10 * 1024 * 1024, timeout: 30000 });
    const marker2 = '__HF_ADOPTAR_PROY__';
    const idx2 = pyOut2.indexOf(marker2);
    if (idx2 < 0) throw new Error('Salida Python inesperada');
    const parsed2 = JSON.parse(pyOut2.slice(idx2 + marker2.length).trim());
    const outletPt = parsed2.outlet_wgs84;

    const metadata = {
      adoptado: true,
      fecha: new Date().toISOString(),
      nombre: nombre || 'Drenaje adoptado',
      len_m: len_m ?? null,
      coords_wgs84: coords,
      outlet_wgs84: outletPt,
      punto_ap_wgs84: punto_ap && typeof punto_ap.lon === 'number' ? [punto_ap.lon, punto_ap.lat] : null,
      fuente: 'HF-UI-VILLASOCORRO-001',
    };
    // HF-STATE-003: persistir el CASO ACTIVO al adoptar drenaje (puntero de plataforma).
    const outPersistido = normalizarOut(out);
    if (outPersistido) guardarCasoActivo({ out: outPersistido });
    // Guardar metadata
    fs.writeFileSync(path.join(absDir, 'drenaje_adoptado.json'), JSON.stringify(metadata, null, 2), 'utf-8');
    // Guardar geometría en geojson (capa DRENAJE ADOPTADO)
    const geojson = {
      type: 'FeatureCollection',
      features: [{
        type: 'Feature',
        properties: { nombre: metadata.nombre, len_m: metadata.len_m, adoptado: true },
        geometry: { type: 'LineString', coordinates: coords },
      }],
    };
    fs.writeFileSync(path.join(absDir, 'drenaje_adoptado.geojson'), JSON.stringify(geojson), 'utf-8');
    // Punto outlet para HF-GEO (reproyectar a EPSG:32618 del MDT)
    const py = geo.PYTHON_EXE;
    const scriptFile = path.join(`${HF_ROOT}/07_TOOLBOX`, '_adoptar_tmp.py');
    const dirAbs = absDir.replace(/\\/g, '/');
    const script = `
import json, os, sys
import warnings
warnings.filterwarnings("ignore")
import geopandas as gpd
from shapely.geometry import Point
outlet = ${JSON.stringify(outletPt)}
dir_caso = r"""${dirAbs}"""
g = gpd.GeoSeries([Point(outlet[0], outlet[1])], crs="EPSG:4326")
# reproyectar a 32618 (CRS del MDT ALOS del Valle de Aburrá)
try:
    gm = g.to_crs("EPSG:32618")
    gm.to_file(os.path.join(dir_caso, 'outlet_adoptado.shp'))
    print("__HF_ADOPTAR__" + json.dumps({"ok": True, "outlet_32618": [float(gm.iloc[0].x), float(gm.iloc[0].y)]}))
except Exception as e:
    print("__HF_ADOPTAR__" + json.dumps({"ok": False, "error": str(e)}))
`;
    fs.writeFileSync(scriptFile, script, 'utf-8');
    const pyOut = execSync(`"${py}" "${scriptFile}"`, { encoding: 'utf-8', maxBuffer: 50 * 1024 * 1024, timeout: 60000 });
    const marker = '__HF_ADOPTAR__';
    const idx = pyOut.indexOf(marker);
    if (idx < 0) throw new Error('Salida Python inesperada');
    const parsed = JSON.parse(pyOut.slice(idx + marker.length).trim());
    return res.json({ ok: true, metadata, python: parsed });
  } catch (e) {
    return res.status(500).json({ ok: false, error: String(e) });
  }
});

app.get('/api/caso/activo', (req, res) => {
  // HF-STATE-001: CONTRATO CASO_ACTIVO — fuente única de verdad para TODA la plataforma.
  // Materializa el contrato mínimo (parametros.json, ContratoCuenca.json, drenaje_adoptado,
  // estación, expediente) desde el CASO ACTIVO (out). Si no se pasa out, resuelve el caso
  // persistido en caso_activo.json (HF-STATE-003) y, como último recurso, el más reciente.
  const base = BASE_TOOLBOX;
  try {
    let absDir = null;
    const out = String(req.query?.out || '');
    if (out) {
      const cand = path.resolve(base, out);
      if (!cand.startsWith(base + path.sep)) {
        return res.status(400).json({ ok: false, error: 'Directorio fuera de lo permitido' });
      }
      absDir = cand;
    } else {
      // HF-STATE-003: PRIMERO el caso persistido (puntero de plataforma), NO el más reciente.
      const persistido = leerCasoActivo();
      const outPersistido = normalizarOut(persistido?.out);
      const candPersistido = outPersistido
        ? path.resolve(base, outPersistido)
        : null;
      if (candPersistido &&
          fs.existsSync(path.join(candPersistido, 'hf_geo', 'parametros.json')) &&
          fs.existsSync(path.join(candPersistido, 'hf_geo', 'ContratoCuenca.json'))) {
        absDir = candPersistido;
      } else {
        // Resolver el caso más reciente (orden por mtime descendente) — último recurso.
        const dirs = fs.readdirSync(base, { withFileTypes: true })
          .filter(d => d.isDirectory() && /^salida_/.test(d.name))
          .map(d => path.join(base, d.name))
          .filter(d => fs.existsSync(path.join(d, 'hf_geo', 'parametros.json')) &&
                       fs.existsSync(path.join(d, 'hf_geo', 'ContratoCuenca.json')))
          .sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs);
        if (dirs.length === 0) {
          return res.status(404).json({ ok: false, error: 'No hay CASO ACTIVO ejecutado' });
        }
        absDir = dirs[0];
      }
    }
    const geoDir = path.join(absDir, 'hf_geo');
    const leer = (rel, fallback) => {
      const p = path.join(geoDir, rel);
      return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf-8')) : fallback;
    };
    const parametros = leer('parametros.json', null);
    const contrato = leer('ContratoCuenca.json', null);
    const drenaje = leer('drenaje_adoptado.json', null);
    // HF-STATE-003: resolver el punto de salida del caso para que la UI lo restaure
    // tras un refresh (caso_entrada.json raíz → outlet del drenaje adoptado).
    let puntoSalida = null;
    let nombreCuenca = null;
    try {
      const entradaCaso = path.join(absDir, 'caso_entrada.json');
      if (fs.existsSync(entradaCaso)) {
        const ce = JSON.parse(fs.readFileSync(entradaCaso, 'utf8'));
        const cw = ce?.punto?.coordenadaWGS84;
        if (cw && cw.lon != null && cw.lat != null) {
          puntoSalida = { lon: cw.lon, lat: cw.lat };
        }
        // HF-RUIDO-009: exponer el nombre REAL de la cuenca del caso (caso_entrada.json).
        // El contrato persistido hereda la plantilla "La_Iguana_PC80"; aquí vive el nombre real.
        if (ce?.caso?.nombreCuenca) {
          nombreCuenca = ce.caso.nombreCuenca;
        }
      }
    } catch (_) {}
    if (!puntoSalida && drenaje?.outlet_wgs84 && Array.isArray(drenaje.outlet_wgs84) && drenaje.outlet_wgs84.length >= 2) {
      puntoSalida = { lon: drenaje.outlet_wgs84[0], lat: drenaje.outlet_wgs84[1] };
    }
    const expMd = path.join(absDir, 'expediente', 'expediente.md');
    const contratoMinimo = {
      caso: { dir: absDir, nombre: path.basename(absDir), nombreCuenca },
      parametros,
      contratoCuenca: contrato,
      drenajeAdoptado: drenaje,
      puntoSalida,
      estacion: contrato?.hidrogramas?.estacion_idf ?? null,
      expediente: fs.existsSync(expMd) ? expMd : null,
      fuente: 'HF-STATE-003 CASO_ACTIVO (persistido)',
      timestamp: new Date().toISOString(),
    };
    return res.json({ ok: true, ...contratoMinimo });
  } catch (e) {
    return res.status(500).json({ ok: false, error: String(e) });
  }
});

app.listen(PORT, ()=>console.log(`SIATA proxy on http://localhost:${PORT}`))
