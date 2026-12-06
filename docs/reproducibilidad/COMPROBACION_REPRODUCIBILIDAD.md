# COMPROBACIÓN DE REPRODUCIBILIDAD — motor HidroFlow

R1 · 2026-12-06 · Rama `ot-hf-r0-preservacion-motor`.
Pregunta: ¿qué necesita una máquina limpia para ejecutar `hidroflow_cli.py run` y `POST /api/caso/ejecutar` con el código tal como quedó en R0 (sin corregir rutas)?

Estado: ✅ = cubierto por los archivos de R1 · ⚠️ = cubierto con condiciones · ❌ = no reproducible sin intervención manual.

---

## 1. Dependencias Python — ✅

`conda env create -f environment.yml` (o `pip install -r requirements.txt` sobre Python 3.13).

| Paquete | Versión | Estado |
|---|---|---|
| numpy | 2.3.5 | ✅ |
| pandas | 2.3.3 | ✅ (transitiva) |
| matplotlib | 3.10.6 | ✅ |
| rasterio | 1.5.0 | ✅ |
| geopandas | 1.1.4 | ✅ |
| pyogrio | 0.13.0 | ✅ (transitiva) |
| shapely | 2.1.2 | ✅ |
| pyproj | 3.7.2 | ✅ (transitiva) |
| whitebox | 2.3.6 | ✅ |

⚠️ **Pero:** `express-server.js` y `hf_geo_bridge.cjs` llaman a `C:\Users\User\anaconda3\python.exe` literal; un entorno nuevo llamado `hidroflow` **no será el que use el proxy** salvo que exista ese ejecutable exacto. `hidroflow_cli.py` sí usa `sys.executable` (el intérprete con el que se lanza).

## 2. Dependencias Node — ⚠️

| Ítem | Requisito | Estado |
|---|---|---|
| Runtime | Node 24.22.3 verificado (Node ≥20 por CI declarado; HIPÓTESIS: funciona en 20) | ⚠️ |
| Paquetes | `npm ci` en `01_APP/HIDROFLOW` → `express` 5.2.1, `cors` 2.8.6 | ✅ |
| `hf_hydro_cli.cjs` | Solo Node + `src/services/hidroEngine.js` | ✅ |
| `package.json` `"type": "module"` | Presente en la rama | ✅ |
| Llamada desde Python | `hidroflow_cli.py` invoca `node` por nombre → debe estar en `PATH` | ⚠️ |

## 3. Dependencias WhiteboxTools — ⚠️

| Ítem | Estado |
|---|---|
| Binario v2.4.0 incluido en el paquete `whitebox` 2.3.6 (`site-packages/whitebox/whitebox_tools.exe`) | ✅ en este equipo |
| Ruta preferida `C:\Users\User\OneDrive\Documentos\WBT\whitebox_tools` (`wbt_runner.py`) | ❌ no existe ni aquí; el código cae al respaldo del paquete sin avisar |
| Instalación en máquina limpia | ⚠️ El paquete `whitebox` obtiene el binario de Internet si falta (comportamiento documentado del paquete; **no verificado** en esta auditoría). Requiere red en la primera ejecución o copiar el binario. |
| Fijación de versión del binario | ⚠️ `whitebox==2.3.6` no garantiza por sí solo el binario v2.4.0 si se descarga de nuevo. |

## 4. Dependencias GDAL — ✅

| Ítem | Estado |
|---|---|
| GDAL 3.12.1 embebido en la rueda de `rasterio` 1.5.0 | ✅ (no requiere GDAL de sistema) |
| PROJ 9.5.1 embebido en `pyproj` 3.7.2 | ✅ |
| Driver OpenFileGDB para `red_hidrica_aaron.gdb` (endpoints de red en `express-server.js`) | ⚠️ HIPÓTESIS: incluido en la rueda de pyogrio/GDAL 3.12; no verificado con lectura real |
| `osgeo` (GDAL Python), `arcpy` | No requeridos por el motor ✅ |

## 5. Variables de entorno

| Variable | Usada por | Obligatoria | Efecto |
|---|---|---|---|
| `PATH` | `hidroflow_cli.py` (`node`), `wbt_runner.py` (busca `whitebox_tools.exe`) | **Sí** | Debe contener `node`; opcionalmente WhiteboxTools |
| `PORT` | `express-server.js` | No | Puerto del proxy; por defecto 4000 |
| `HF_DATOS_GOBERNADOS` | `parametros_gobernado.py` (no está en esta rama) | No | Ruta alternativa a `07_TOOLBOX/datos_gobernados` |
| `PYTHONPATH`, `CONDA_PREFIX`, `CONDA_DEFAULT_ENV`, `VIRTUAL_ENV`, `USERPROFILE`, `TEMP`, `TMP`, `HOME` | `hidroflow_cli.py` | No | Solo se **registran** en el JSON de evidencia; no cambian el cálculo |

No existe hoy ninguna variable tipo `HIDROFLOW_ROOT`: la raíz está fija en el código (ver §6).

## 6. Archivos externos obligatorios (fuera de Git)

| Archivo / ruta | Lo exige | Obligatorio para | Estado en máquina limpia |
|---|---|---|---|
| `C:\Users\User\anaconda3\python.exe` | `express-server.js`, `hf_geo_bridge.cjs` | Toda ejecución vía API | ❌ ruta fija |
| `D:/HidroFlow/07_TOOLBOX/hidroflow_cli.py`, `HF_EXPEDIENTE_BUILDER_V1.py` | `express-server.js` | API `/api/caso/ejecutar` | ❌ exige que el repo esté clonado exactamente en `D:\HidroFlow` |
| `D:/HidroFlow/01_DEM_HIDRO/00_BASE/ALOS_PALSAR_12_5m_full.tif` (72 MB) | `express-server.js` (DEM por defecto) | API sin `mdt` explícito | ❌ dato no versionado |
| DEM GeoTIFF pasado en `--dem` | `hidroflow_cli.py` | CLI | ❌ el usuario debe aportarlo |
| `D:/HidroFlow/01_DEM_HIDRO/00_BASE/red_hidrica_aaron.gdb` | `express-server.js` | Endpoints de red (`/api/red*`) | ❌ dato no versionado |
| `D:/HidroFlow/01_DEM_HIDRO/04_STREAMS_VECTOR/streams_urban_1000_medellin.gpkg` (181 MB) | `express-server.js` | Endpoints de red | ❌ dato no versionado |
| `D:/HidroFlow/02_CORE/config/caso_activo.json` | `express-server.js` | `/api/caso/activo`, resolución de estación | ⚠️ existe en Git, pero su valor apunta a una salida local |
| `D:/HidroFlow/01_APP/HIDROFLOW/public/geojson` | `express-server.js` | Publicación de GeoJSON | ⚠️ carpeta versionada; ruta absoluta |
| `D:\HF_EVIDENCE\` | `hidroflow_cli.py` (`_run`) | Toda ejecución CLI (crea carpeta) | ⚠️ se crea sola si existe la unidad `D:`; falla si no |
| `C:\Users\User\OneDrive\Documentos\WBT\whitebox_tools\` | `wbt_runner.py` | — | ⚠️ opcional en la práctica (respaldo al paquete) |
| `07_TOOLBOX/datos_gobernados/HF_*.json` | (producir_* en otras ramas) | No para el CLI | ✅ versionado en R0 |

## 7. Veredicto

| Escenario | ¿Reproducible hoy? |
|---|---|
| Este equipo, CLI `hidroflow_cli.py run --dem …` | ✅ |
| Máquina limpia Windows, repo en `D:\HidroFlow`, `environment.yml` + `npm ci` + DEM aportado, CLI | ⚠️ Sí, salvo `D:\HF_EVIDENCE` (requiere unidad `D:`) y descarga de WhiteboxTools |
| Máquina limpia, API `/api/caso/ejecutar` | ❌ requiere `C:\Users\User\anaconda3\python.exe` y DEM/GDB/GPKG en rutas fijas |
| Máquina limpia en otra ruta u otro SO | ❌ rutas `D:/HidroFlow` fijas |

**Bloqueadores restantes (corresponden a R2, no a R1):** las 4 familias de rutas absolutas (`C:\Users\User\anaconda3`, `D:/HidroFlow/...`, `D:\HF_EVIDENCE`, OneDrive WBT) y la ausencia de una variable `HIDROFLOW_ROOT`. R1 no los corrige por instrucción expresa.

## 8. Comprobación mínima sugerida (no ejecutada)

```powershell
conda env create -f environment.yml
```
```powershell
conda run -n hidroflow python -c "import rasterio, geopandas, shapely, pyproj, whitebox, matplotlib; print(rasterio.__gdal_version__)"
```
```powershell
conda run -n hidroflow python -c "from whitebox import WhiteboxTools as W; print(W().version()[:30])"
```
```powershell
npm ci --prefix 01_APP/HIDROFLOW
```
