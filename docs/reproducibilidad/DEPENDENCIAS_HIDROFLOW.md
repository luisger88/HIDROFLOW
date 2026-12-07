# DEPENDENCIAS HIDROFLOW — motor coordenada → Q2.33…Q100

R1 · 2026-12-06 · Rama `ot-hf-r0-preservacion-motor` (base commit `125b88f`).
Alcance: los 27 archivos de código preservados en R0. Solo se listan dependencias **encontradas** en el código o **verificadas** en el entorno que ejecuta hoy el motor.

Método:
- Imports de terceros extraídos con búsqueda de `import`/`from` en `07_TOOLBOX/hidroflow_cli.py`, `HF_EXPEDIENTE_BUILDER_V1.py`, `pdf_builder.py`, `07_TOOLBOX/hf_geo/*.py`, y en los scripts Python que `express-server.js` escribe y ejecuta (`_snap_tmp.py`, `_red_tmp.py`, etc.).
- `require`/`import` en `01_APP/HIDROFLOW/proxy/*`.
- Versiones con `importlib`, `conda list`, `package-lock.json`, `node --version`.

---

## 1. Python

Intérprete real: `C:\Users\User\anaconda3\python.exe` — **Python 3.13.9** (hardcodeado en `express-server.js` y `hf_geo_bridge.cjs`).

| Paquete | Versión instalada | Origen | Quién lo importa (evidencia) |
|---|---|---|---|
| numpy | 2.3.5 | conda (defaults) | `cap_geo`, `io_raster`, `io_geojson`, `mod_04…08`, `mod_10`, `mod_11`; scripts de `express-server.js` |
| rasterio | 1.5.0 | PyPI | `cap_geo`, `io_raster` (`rasterio.warp`), `io_geojson`, `mod_04`, `mod_06`, `mod_07`, `mod_11`, `verificar`; scripts de `express-server.js` |
| geopandas | 1.1.4 | PyPI | `cap_geo`, `io_geojson`, `mod_04`, `mod_07`, `mod_11`, `mod_12`; scripts de `express-server.js` |
| shapely | 2.1.2 | PyPI | `mod_04_snap.py` (`shapely.geometry.Point`); scripts de `express-server.js` |
| matplotlib | 3.10.6 | conda (defaults) | `mod_08_hipsometria.py`, `mod_11_perfil.py` (import dentro de función) |
| whitebox | 2.3.6 | PyPI | `wbt_runner.py` (`from whitebox import WhiteboxTools`); scripts de `express-server.js` vía `hf_geo.wbt_runner` |
| pandas | 2.3.3 | conda (defaults) | **Transitiva** (requerida por geopandas); no se importa directamente |
| pyogrio | 0.13.0 | PyPI | **Transitiva**: motor de E/S por defecto de geopandas 1.x (`geopandas.options.io_engine = None` → pyogrio) |
| pyproj | 3.7.2 | PyPI | **Transitiva** (geopandas `to_crs` en `mod_04_snap.py`); el motor no la importa directamente |
| affine, attrs, certifi, click, cligj | 3.0.1, 26.1.0, 2026.11.20, 8.5.1, 0.7.2 | PyPI | **Transitivas** de rasterio (y de pyproj, pyogrio y whitebox). Fijadas en R1b con las versiones del entorno de verificación `hf_r3` (R3) |

Biblioteca estándar usada: `argparse, subprocess, sys, os, json, time, pathlib, datetime, csv, shutil, hashlib, socket, warnings`.

### Instalados pero NO usados por el motor
| Paquete | Versión | Nota |
|---|---|---|
| fiona | 1.10.1 | No lo importa ningún archivo del motor; geopandas usa pyogrio. |
| pytest | 8.4.2 | Solo para pruebas (ver "Dependencias de desarrollo" más abajo). No está en `requirements.txt` ni en `environment.win-64.lock.txt`: va en `requirements-dev.txt`. |

### Dependencias de desarrollo (pruebas) — `requirements-dev.txt` (R4-C3-1, 2026-12-06)

El motor no las usa. Sirven para correr las pruebas de `07_TOOLBOX/hf_geo/tests` (desde R4-C3-1: `test_catalogo_cn.py`, catálogo CN TR-55 y manifiesto de fuentes).

| Paquete | Versión | Origen | Nota |
|---|---|---|---|
| pytest | 8.4.2 | PyPI | La que reporta `pytest --version` en el entorno de verificación |
| iniconfig / pluggy / pygments / colorama | 2.1.0 / 1.5.0 / 2.19.2 / 0.4.6 | PyPI | Transitivas de pytest 8.4.2 |
| packaging | la del lock (26.3) | conda (defaults) | Transitiva de pytest. **No se fija en `requirements-dev.txt`** para no cambiar la versión del lock (pytest pide `packaging>=20`) |

El lock de conda no se modifica. Instalación, después del lock y de `requirements.txt`:

```powershell
& $py -m pip install -r requirements-dev.txt
```

Pruebas, desde `07_TOOLBOX` (`-p no:cacheprovider` evita que pytest cree `.pytest_cache` en el repo):

```powershell
cd 07_TOOLBOX; python -m pytest -p no:cacheprovider hf_geo/tests -q
```

Resultado en R4-C3-6 (2026-12-07): `275 passed`. Las pruebas de Node se describen en §2 ("Pruebas de Node").
| arcpy, osgeo (GDAL Python) | no instalados | Solo los usan módulos fuera del motor (`03_MODULOS`, `01_APP/HIDROFLOW/sig`). |

## 2. Node.js

Runtime real: **Node v24.22.3**, npm 12.2.3. (El CI de `01_APP/HIDROFLOW/.github/workflows/ci.yml` declara Node 20, pero no se ejecuta.)

| Componente | Dependencias | Versión (package-lock.json) | Evidencia |
|---|---|---|---|
| `proxy/express-server.js` (ESM) | `express` | 5.2.1 | `import express from 'express'` |
| | `cors` | 2.8.6 | `import cors from 'cors'` |
| | núcleo: `fs`, `path`, `module`, `child_process` | — | imports/require |
| `proxy/hf_geo_bridge.cjs` | núcleo: `fs`, `path`, `child_process` | — | require |
| `proxy/hf_hydro_cli.cjs` | núcleo: `fs`, `path` + `import()` dinámico de `src/services/hidroEngine.js` | — | l.9-10, l.172 |
| `src/services/hidroEngine.js` | ninguna (sin imports) | — | archivo completo |

Requisito estructural: `01_APP/HIDROFLOW/package.json` con `"type": "module"` (hace que `hidroEngine.js` y `express-server.js` se carguen como ESM).

### Pruebas de Node (R4-C3-5 / R4-C3-6)

| Componente | Dependencias | Nota |
|---|---|---|
| `proxy/cn_origen.cjs` (R4-C3-5) | núcleo: `fs`, `path`, `crypto` | Origen del CN sin valor por defecto; verifica los SHA-256 de `cn.json` (también `HF_CN_CONDICIONES_D31.json`) y vuelve a evaluar la decisión 31 |
| `proxy/tests/cn_c3.test.cjs` | núcleo: `node:test`, `node:assert/strict`, `fs`, `os`, `path`, `crypto`, `child_process`; `fetch` global | Sin paquetes npm nuevos. Arranca `express-server.js`, que sí necesita `express` y `cors` (`npm ci`) |

Desde `01_APP/HIDROFLOW`:

```powershell
node --test proxy/tests/*.test.cjs
```

o `node --test proxy/tests/cn_c3.test.cjs`. **Node 24 no acepta una carpeta** (`node --test proxy/tests` falla); el patrón lo expande Node, no la shell. Variables: `HIDROFLOW_DATA_ROOT` (DEM del caso HTTP con `cnC3`; sin DEM ese caso se omite), `HIDROFLOW_PYTHON` (recomendada; el servidor lanza el CLI de Python en ese caso) y, opcional, `HF_DATOS_GOBERNADOS`. Resultado en R4-C3-6: `tests 14 · pass 14 · fail 0` (Node v24.22.3). Detalle en `INSTALACION_DESDE_CLON_LIMPIO.md` §2.1.2.

`dotenv` (17.3.1) figura en `package.json` pero **no lo importa** el proxy.

## 3. WhiteboxTools

| Ítem | Valor verificado |
|---|---|
| Ruta preferida en el código | `C:\Users\User\OneDrive\Documentos\WBT\whitebox_tools\whitebox_tools.exe` (`wbt_runner.py`) → **no existe** en este equipo |
| Segunda opción en el código | cualquier carpeta del `PATH` con `whitebox_tools.exe` → **no encontrado** en `PATH` |
| Ejecutable usado realmente (respaldo por defecto del paquete) | `C:\Users\User\anaconda3\Lib\site-packages\whitebox\whitebox_tools.exe` |
| Versión del binario | **WhiteboxTools v2.4.0** |
| Envoltorio Python | `whitebox` 2.3.6 |
| Herramientas invocadas | fill, D8 pointer, D8 flow accumulation, snap pour points, watershed, extract streams, Strahler/Shreve/Hack (módulos `mod_01…06`, `mod_10`) |

## 4. GDAL / PROJ

| Ítem | Valor |
|---|---|
| GDAL | **3.12.1** embebido en la rueda de `rasterio` (`rasterio.__gdal_version__`) y **3.12.4** embebido en la rueda de `pyogrio` (`pyogrio.__gdal_version_string__`). Cada rueda trae su propia copia. No hay GDAL de sistema ni `osgeo`. *(Corregido en R1b: R1 decía 3.12.1 para las dos; H-R3-03. Medido igual en el Anaconda base y en `hf_r3`.)* |
| PROJ | **9.5.1** (embebido en `pyproj`) |
| Drivers necesarios | GTiff (DEM y rásters intermedios), GeoJSON, ESRI Shapefile (`lcp`, `pour_point`, `snapped`), GPKG y OpenFileGDB (lecturas de `streams_urban_1000_medellin.gpkg` y `red_hidrica_aaron.gdb` desde `express-server.js`) |

## 5. Herramientas externas opcionales

| Herramienta | Estado | Uso |
|---|---|---|
| pandoc | 3.8 (conda, `anaconda3\Library\bin\pandoc.exe`) | `pdf_builder.py` (solo con `--pdf` o subcomando `pdf`) |
| wkhtmltopdf | no instalado | modo "premium" de `pdf_builder.py` |
| xelatex / pdflatex | no instalados | modo LaTeX de `pdf_builder.py` |

## 6. Archivos generados en R1

- `environment.yml` (raíz): Python 3.13.9 + numpy/pandas/matplotlib/pandoc de conda + `requirements.txt` vía pip.
- `requirements.txt` (raíz): dependencias Python fijadas a las versiones verificadas.
- Node: ya cubierto por `01_APP/HIDROFLOW/package.json` y `package-lock.json` existentes (no modificados).

## 7. R1b — canales de conda y lock explícito (2026-12-06)

**Hallazgo H-R3-01 (R3).** `environment.yml` declara `channels: [defaults]`, pero no fija los canales efectivos ni `channel_priority`: conda **suma** los canales del `.condarc` del usuario. En la máquina de R3 (`C:\Users\User\.condarc`: `conda-forge` primero, `channel_priority: strict`) `conda env create` resolvió con `defaults` + `conda-forge`. Ese día todos los paquetes conda vinieron de `defaults` (79 de `defaults`, 11 de PyPI, 0 de `conda-forge`), pero con otro `.condarc` el resultado puede cambiar.

**Ajuste R1b:**
- `environment.win-64.lock.txt` (raíz): salida de `conda list -n hf_r3 --explicit`. Son 79 URLs exactas de `repo.anaconda.com/pkgs/main` (`@EXPLICIT`). `conda create --file` con ese archivo **no consulta canales**, así que el `.condarc` no influye. Solo vale para `win-64`.
- `requirements.txt`: fija con `==` las 11 dependencias PyPI de `hf_r3`, incluidas las transitivas `affine`, `attrs`, `certifi`, `click` y `cligj`.
- Vía recomendada: `conda create -n <env> --file environment.win-64.lock.txt` y luego `<python del env> -m pip install -r requirements.txt`. `environment.yml` queda como vía legible; quien lo use debe revisar antes `conda config --show channels channel_priority`.
- El lock no incluye hashes MD5/SHA de los paquetes (se generó sin `--md5`).

Verificación: `docs/reproducibilidad/R3_CLON_LIMPIO.md` (entorno `hf_r3b`). Instalación: `docs/reproducibilidad/INSTALACION_DESDE_CLON_LIMPIO.md`.
