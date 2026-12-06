# R3 — Prueba de clon limpio (y verificación R1b)

2026-12-06 · Rama `ot-hf-r0-preservacion-motor` · Commit probado `0213b6f` (R2 cerrado) · **Sin cambios de código.**

**Objetivo:** demostrar coordenada → Q2.33..Q100 desde un clon limpio, sin depender del worktree `D:\HidroFlow-R0` ni del Anaconda base.

**Resultado:** ✅ Reproducido. CLI y proxy dan huellas idénticas a la referencia. La verificación R1b (entorno `hf_r3b` creado solo desde el lock + `requirements.txt`) también las reproduce.

**Limitación:** probado en **una sola máquina** (Windows 11 Pro 10.0.26300, PowerShell 7, conda 26.1.1, git 2.56.1, Node v24.22.3, npm 12.2.3).

---

## 1. Condiciones

| Ítem | Valor |
|---|---|
| Clon | `D:\HF_R3_CLON`, `git clone --branch ot-hf-r0-preservacion-motor --single-branch https://github.com/luisger88/HIDROFLOW.git`; HEAD `0213b6ff1889d00439f653997eef0dde66935825` |
| Entorno | `hf_r3`, nuevo, creado con `conda env create -n hf_r3 -f environment.yml` (en el clon) |
| `HIDROFLOW_ROOT` | `D:\HF_R3_CLON` |
| `HIDROFLOW_DATA_ROOT` | `D:\HidroFlow\01_DEM_HIDRO` (solo lectura) |
| `HIDROFLOW_EVIDENCE_ROOT` | `D:\HF_R3_CLON\10_LOGS\HF_EVIDENCE` |
| `HIDROFLOW_PYTHON` | `C:\Users\User\anaconda3\envs\hf_r3\python.exe` |
| `HIDROFLOW_WBT_DIR` | **sin definir** (se usa la carpeta del paquete `whitebox` de `hf_r3`) |
| `PATH` | el de la sesión, **sin** ninguna entrada `\anaconda3\` (sin el base) |
| Caso | `caso_real_001`: lon −75.5852, lat 6.2624, DEM Copernicus GLO30, CN 88, AMC II, 15 % impermeable |

Evidencia local (no versionada, `10_LOGS/` está en `.gitignore`): `D:\HF_R3_CLON\10_LOGS\R3\` (R3) y `D:\HidroFlow-R0\10_LOGS\R3b\` (R1b).

## 2. Pasos y tiempos (R3)

| # | Comando | Resultado | Tiempo |
|---|---|---|---|
| 1 | `git clone … D:\HF_R3_CLON` + `git rev-parse HEAD` | HEAD `0213b6f` ✅ | 2,4 s |
| 2 | `conda env create -n hf_r3 -f environment.yml` (cwd = clon) | exit 0. Canales usados: `defaults` + `conda-forge` (H-R3-01) | 103,9 s |
| 2b | `conda config --show-sources`, `conda config --show channels channel_priority`, `conda list -n hf_r3 --show-channel-urls`, `conda list -n hf_r3 --explicit` | guardados | — |
| 4 | `& $env:HIDROFLOW_PYTHON "$env:HIDROFLOW_ROOT\07_TOOLBOX\hidroflow_cli.py" run --dem "$env:HIDROFLOW_DATA_ROOT\00_BASE\DEM_Copernicus_GLO30_Aburra.tif" --lon -75.5852 --lat 6.2624 --out "$env:HIDROFLOW_ROOT\10_LOGS\R3\run_cli" --cn 88 --amc II --impermeable 15` | exit 0. Descarga de WhiteboxTools + navegador (H-R3-02) | 48,5 s |
| 4 | `r2_hash.py` sobre `run_cli\hf_geo` y sobre `parametros_referencia_M0.json` | huellas = referencia; con la referencia sola, exit 1 (H-R3-04) | — |
| 4b | `m7_parse.py` + `m7_report.py` (§4 de `R2_M7_AUDITORIA_FINAL.md`) | `cuadra: True`; C 6059 / G 6987 / S 6487; 0 diferencias frente a §5-§7 (330 líneas) | 0,6 s |
| 5 | `npm ci` en `01_APP\HIDROFLOW` | exit 0. `postinstall` bloqueados (H-R3-05) | 14,5 s |
| 5 | `node proxy/express-server.js` | `SIATA proxy on http://localhost:4000`. `PYTHON_EXE` = `…\envs\hf_r3\python.exe` (H-R3-06) | — |
| 5 | `POST /api/caso/ejecutar` `{lon:-75.5852, lat:6.2624, mdt:<Copernicus>, out:…\R3\run_proxy, cn:88, amc:"II", impermeable:15}` | `ok: true`, `status: completado`. Servidor detenido | 29,3 s |

El clon quedó con `git status` limpio.

## 3. Paquetes y canales (`hf_r3`)

`.condarc` efectivo: `C:\Users\User\anaconda3\.condarc` (`channels: [defaults]`) + `C:\Users\User\.condarc` (`channels: [conda-forge, defaults, …/pkgs/main, …/pkgs/r, …/pkgs/msys2]`, `channel_priority: strict`).
Resultado: 90 paquetes; **79 de `defaults`, 11 de PyPI, 0 de `conda-forge`**.

| Paquete | Versión en R1 | Instalada | Canal |
|---|---|---|---|
| python | 3.13.9 | 3.13.9 | defaults |
| numpy | 2.3.5 | 2.3.5 | defaults |
| pandas | 2.3.3 | 2.3.3 | defaults |
| matplotlib | 3.10.6 | 3.10.6 | defaults |
| pandoc | 3.8 | 3.8 | defaults |
| rasterio (GDAL embebido) | 1.5.0 (3.12.1) | 1.5.0 (3.12.1) | pypi |
| pyogrio (GDAL embebido) | 0.13.0 (R1: 3.12.1) | 0.13.0 (**3.12.4**; igual en el base) | pypi |
| geopandas | 1.1.4 | 1.1.4 | pypi |
| shapely (GEOS) | 2.1.2 | 2.1.2 (3.13.1) | pypi |
| pyproj (PROJ) | 3.7.2 (9.5.1) | 3.7.2 (9.5.1) | pypi |
| whitebox | 2.3.6 | 2.3.6 (igual en el base) | pypi |
| binario WhiteboxTools | v2.4.0 | v2.4.0, SHA-256 = base | descarga (H-R3-02) |
| affine / attrs / certifi / click / cligj | no fijadas en R1 | 3.0.1 / 26.1.0 / 2026.11.20 / 8.5.1 / 0.7.2 | pypi |
| scipy | no declarada | no instalada (el motor no la usa) | — |

## 4. Huellas

Referencia: `VARIABLES_ENTORNO_HIDROFLOW.md` §5. Hashes normalizados con `docs/reproducibilidad/R2_M0/r2_hash.py`.

| Huella | Referencia | R3 CLI (`hf_r3`) | R3 proxy (`hf_r3`) | R1b CLI (`hf_r3b`) |
|---|---|---|---|---|
| `parametros.json` norm | `09a1b921269b82d11d5c6f07e87253485f5f7e02cbfa2d99b379c9a5fd5707ab` | = | = | = |
| `ContratoCuenca.json` norm | `5b69104a6bf33d7b07431df19a943369a848e676ec55230417750ac20772ceab` | = | = | = |
| `cuenca.geojson` | `61E290D6CA6B2707` | = | = | = |
| `cauce_ppal.geojson` | `3223BA08FF7CC18E` | = | = | = |
| Lcp_div | 15,6665 km | = | = | = |
| Tc | 96,3 min | = | = | = |
| Q2.33 | 136,9 m³/s | 136.912753 | 136.912753 | 136.912753 |
| Q5 | 169,9 m³/s | 169.890221 | 169.890221 | 169.890221 |
| Q10 | 197,6 m³/s | 197.644185 | 197.644185 | 197.644185 |
| Q25 | 233,5 m³/s | 233.504423 | 233.504423 | 233.504423 |
| Q50 | 260,8 m³/s | 260.752665 | 260.752665 | 260.752665 |
| Q100 | 288,2 m³/s | 288.176948 | 288.176948 | 288.176948 |
| `parametros_referencia_M0.json` norm (del clon, LF, 1063 B) | `09a1b921…5707ab` | = | — | — |

Los hashes crudos difieren entre corridas solo por la carpeta de salida y la fecha (campos que `r2_hash.py` excluye).

## 5. Hallazgos

| # | Hallazgo | Estado |
|---|---|---|
| H-R3-01 | `environment.yml` no fija los canales efectivos ni `channel_priority`: conda **suma** el `.condarc` del usuario (`conda-forge` primero, `strict`). Ese día no cambió nada (0 paquetes de `conda-forge`), pero no está garantizado. Las 5 transitivas PyPI (affine, attrs, certifi, click, cligj) quedaban sin fijar. | **Resuelto en R1b**: `environment.win-64.lock.txt` (`conda list -n hf_r3 --explicit`) + `requirements.txt` con las 11 dependencias PyPI fijadas. Verificado con `hf_r3b` (§6) |
| H-R3-02 | `pip install whitebox` no trae el binario. En la primera corrida, `WhiteboxTools.__init__` (`whitebox/whitebox_tools.py:314`) llama a `download_wbt()` (l.32), que descarga `https://www.whiteboxgeo.com/WBT_Windows/WhiteboxTools_win_amd64.zip` (URL **sin versión**) más `testdata`, y abre el navegador con `webbrowser.open("https://www.whiteboxgeo.com/", new=2)` (l.250). `download_wbt.py:219` tiene la misma llamada, pero no participa. R3: descargado a las 17:04:58; 28 864 000 B; v2.4.0; SHA-256 `1212C668F89048E3189B9AD73F2670E60F8CD4B7A976272FC27F502C5157C925`, **idéntico** al binario del Anaconda base. R1b (`hf_r3b`, 17:24:23): mismo resultado. | **Documentado** (verificación de SHA-256 y aviso en `INSTALACION_DESDE_CLON_LIMPIO.md` §4). **Pendiente**: fijar el binario (URL con versión o binario verificado con `HIDROFLOW_WBT_DIR`) |
| H-R3-03 | `DEPENDENCIAS_HIDROFLOW.md` decía GDAL 3.12.1 para rasterio y pyogrio; pyogrio 0.13.0 trae 3.12.4. | **Resuelto en R1b** (`DEPENDENCIAS_HIDROFLOW.md` §4) |
| H-R3-04 | `r2_hash.py` recibe carpetas y exige `parametros.json` y `ContratoCuenca.json`. Sobre la referencia M0 sola imprime el hash correcto y termina con `FileNotFoundError` (exit 1). | **Documentado** (`INSTALACION…` §5.1). Script sin cambios |
| H-R3-05 | npm 12.2.3 bloquea los `postinstall` de `esbuild@0.27.4`, `esbuild@0.21.5` y `core-js@3.49.0` (`allowScripts`). El proxy no los usa. | **Documentado**. **Pendiente**: probar la UI (`vite`) |
| H-R3-06 | `express-server.js` no imprime el `PYTHON_EXE` resuelto. Se confirmó con `node -e "require('./proxy/hf_geo_bridge.cjs').PYTHON_EXE"` y con `HF_EVIDENCE\exec_*\execution_result.json`. | **Documentado** (`INSTALACION…` §6). **Pendiente**: registrar en el log del servidor (cambio de código, fuera de R3) |
| H-R3-07 | Git tiene `core.autocrlf=true` (`C:/Program Files/Git/etc/gitconfig`), pero `.gitattributes` fuerza `eol=lf`; los archivos de R2_M0 y R2_M7 salieron con LF (`git ls-files --eol`: `i/lf w/lf`). | **Documentado**. Sin efecto; no requiere acción |

## 6. Verificación R1b: entorno `hf_r3b` desde el lock

Código de `D:\HidroFlow-R0` (HEAD `0213b6f` + archivos R1b sin commit). Mismas condiciones que §1, salvo `HIDROFLOW_ROOT = D:\HidroFlow-R0`, `HIDROFLOW_EVIDENCE_ROOT = D:\HidroFlow-R0\10_LOGS\HF_EVIDENCE` y `HIDROFLOW_PYTHON = C:\Users\User\anaconda3\envs\hf_r3b\python.exe`. `PATH` sin `anaconda3`; `HIDROFLOW_WBT_DIR` sin definir.

| # | Comando | Resultado | Tiempo |
|---|---|---|---|
| 1 | `conda create -n hf_r3b --file environment.win-64.lock.txt -y` | exit 0 | 24,1 s |
| 2 | `C:\Users\User\anaconda3\envs\hf_r3b\python.exe -m pip install -r requirements.txt` | exit 0. Instalados: affine, attrs, certifi, click, cligj, geopandas, pyogrio, pyproj, rasterio, shapely, whitebox; numpy/pandas/matplotlib ya estaban (lock) | 6,6 s |
| 3 | `… -m pip check` | `No broken requirements found.` (exit 0) | — |
| 4 | `conda list -n hf_r3b --show-channel-urls` / `pip list --format=freeze` | 90 paquetes: 79 `defaults`, 11 `pypi`. `pip freeze` **idéntico** al de `hf_r3` | — |
| 5 | CLI `caso_real_001` → `10_LOGS\R3b\run_cli` | exit 0, `HIDROFLOW COMPLETADO`. Descargó WhiteboxTools (v2.4.0, SHA-256 `1212C668…C925`). Intérprete registrado en `exec_*`: `…\envs\hf_r3b\python.exe` | 38,2 s |
| 6 | `r2_hash.py` sobre `run_cli\hf_geo` | todas las huellas = referencia (§4, última columna) | — |

**Conclusión R1b:** la vía lock + `requirements.txt` produce el mismo entorno que `hf_r3`, sin depender del `.condarc`, y reproduce las huellas completas de `caso_real_001`.
