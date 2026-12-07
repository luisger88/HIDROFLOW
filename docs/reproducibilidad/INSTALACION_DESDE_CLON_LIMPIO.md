# Instalación de HidroFlow desde un clon limpio

R3 · 2026-12-06 · Rama `ot-hf-r0-preservacion-motor`. Escrito a partir de lo ejecutado en R3 (clon `0213b6f`, entorno `hf_r3`) y en R1b (entorno `hf_r3b` creado desde el lock). Evidencia: `docs/reproducibilidad/R3_CLON_LIMPIO.md`.

Alcance: el motor **coordenada → Q2.33..Q100** (`hidroflow_cli.py run`) y, opcionalmente, el proxy (`POST /api/caso/ejecutar`).

> **Limitación:** probado en **una sola máquina** (Windows 11 Pro, PowerShell 7, conda 26.1.1, git 2.56.1, Node v24.22.3, npm 12.2.3). El lock de conda es solo para `win-64`. No se ha probado en otro equipo, otro usuario de Windows, Linux ni macOS.

Los tiempos son los medidos en R3 y orientativos.

---

## 0. Requisitos

- git, conda (Anaconda o Miniconda), Node.js (probado con v24) y npm. `node` debe estar en el `PATH`: la FASE 2 (`hf_hydro_cli.cjs`) se lanza con `node`.
- Internet: paquetes conda, PyPI, npm y la **primera descarga de WhiteboxTools** (§4).
- Datos pesados (no versionados), en una carpeta `01_DEM_HIDRO` que solo se lee:
  - `00_BASE\DEM_Copernicus_GLO30_Aburra.tif`: DEM del caso de control (se pasa a la CLI con `--dem`).
  - `00_BASE\ALOS_PALSAR_12_5m_full.tif`: DEM por defecto del proxy cuando la petición no trae `mdt`.

## 1. Clonar (≈ 3 s)

```powershell
git clone --branch ot-hf-r0-preservacion-motor --single-branch https://github.com/luisger88/HIDROFLOW.git D:\HF_CLON
```
```powershell
git -C D:\HF_CLON rev-parse HEAD
```

`.gitattributes` fuerza LF en los archivos de evidencia (`docs/reproducibilidad/R2_M0`, `R2_M7`), aunque Git tenga `core.autocrlf=true`. Se comprueba con `git ls-files --eol`.

## 2. Entorno Python: lock de conda + requirements

### 2.1 Vía recomendada (reproducible)

```powershell
cd D:\HF_CLON
conda create -n hidroflow --file environment.win-64.lock.txt -y
```
```powershell
$py = (conda run -n hidroflow python -c "import sys;print(sys.executable)").Trim()
& $py -m pip install -r requirements.txt
```
```powershell
& $py -m pip check
```

- `environment.win-64.lock.txt` es un archivo `@EXPLICIT`: 79 URLs exactas de `repo.anaconda.com/pkgs/main`. Conda no consulta canales, así que el `.condarc` del usuario no influye.
- `requirements.txt` fija con `==` las 11 dependencias PyPI, incluidas las transitivas. `numpy`, `pandas` y `matplotlib` ya las trae el lock; pip solo comprueba que estén.
- `pip check` debe responder `No broken requirements found.`

#### 2.1.1 Dependencias de prueba (opcional)

Solo hacen falta para correr las pruebas. El motor no las usa y el lock de conda no las incluye.

```powershell
& $py -m pip install -r requirements-dev.txt
```

- `requirements-dev.txt` fija `pytest==8.4.2` y sus transitivas PyPI. `packaging` la trae el lock y no se fija (ver `DEPENDENCIAS_HIDROFLOW.md` §1).
- Correr las pruebas de Python desde `07_TOOLBOX` (`hf_geo/tests`: catálogo CN, mapeo CORINE N3, HSG, `producir_cn` y CLI del CN de R4-C3):

```powershell
cd 07_TOOLBOX
```
```powershell
& $py -m pytest -p no:cacheprovider hf_geo/tests -q
```

Resultado esperado (R4-C3-6, 2026-12-07): todas pasan (`275 passed`; eran 65 en R4-C3-1). `-p no:cacheprovider` evita que pytest cree `.pytest_cache` dentro del repo. Las pruebas de `hf_geo` usan fixtures del repo y capas sintéticas: no leen `D:\HidroFlow`.

#### 2.1.2 Pruebas de Node (R4-C3-5)

`01_APP/HIDROFLOW/proxy/tests/cn_c3.test.cjs` (14 pruebas, `node:test`, sin dependencias nuevas) cubre el CN sin valor por defecto: CN de C3 provisional con y sin aceptación, las condiciones de la decisión 31 (provisional con (b)-(d) pendientes, admisible con las cuatro, `HF_CN_CONDICIONES_D31.json` alterado), `--cn` manual (incluida la trazabilidad de R4-C3-6), `--impermeable` con CN de C3, `cn.json` alterado, `calcCNdinamico` y los errores 400 del servidor. Se corren desde `01_APP/HIDROFLOW`, con `npm ci` hecho (§6: el servidor necesita `express` y `cors`):

```powershell
cd 01_APP/HIDROFLOW
```
```powershell
node --test proxy/tests/*.test.cjs
```

o con el archivo explícito: `node --test proxy/tests/cn_c3.test.cjs`. **Node 24 no acepta una carpeta** como argumento: `node --test proxy/tests` falla (`✖ proxy\tests … 'test failed'`). El patrón `*.test.cjs` lo expande el propio Node, así que funciona igual en PowerShell y en bash.

Variables (ver `VARIABLES_ENTORNO_HIDROFLOW.md`):
- `HIDROFLOW_DATA_ROOT`: la prueba del servidor busca ahí `00_BASE\DEM_Copernicus_GLO30_Aburra.tif` (si no está definida, `D:/HidroFlow/01_DEM_HIDRO`). Si el DEM no existe, se omite solo el caso `{ "cnC3": true }` sin aceptación; los demás corren igual.
- `HIDROFLOW_PYTHON` (recomendada): ese caso lanza el CLI de Python desde el servidor. Sin ella se usa el `python.exe` del `PATH`.
- `HF_DATOS_GOBERNADOS` (opcional): carpeta de las tablas gobernadas que `cn_origen.cjs` verifica por SHA-256; por defecto `07_TOOLBOX/datos_gobernados`. Las pruebas de la decisión 31 la fijan ellas mismas, por proceso hijo, a una copia temporal de esa carpeta.
- `PORT` no hace falta: la prueba arranca el servidor en un puerto aleatorio entre 4500 y 4899.

Resultado esperado (R4-C3-6): `tests 14 · pass 14 · fail 0`. Las pruebas escriben solo en la carpeta temporal del sistema (`os.tmpdir()`).

### 2.2 Vía alternativa: `environment.yml`

```powershell
conda config --show channels channel_priority
```
```powershell
conda env create -n hidroflow -f environment.yml
```

**Cuidado:** conda **suma** los canales de su `.condarc` a los de `environment.yml` (H-R3-01). En R3 el `.condarc` tenía `conda-forge` primero y `channel_priority: strict`. Ese día todo vino de `defaults`, pero no está garantizado. Compruebe el resultado con `conda list -n hidroflow --show-channel-urls`: ningún paquete debe venir de `conda-forge`.

### 2.3 Versiones esperadas

| Paquete | Versión | Origen |
|---|---|---|
| python | 3.13.9 | conda (defaults) |
| numpy / pandas / matplotlib | 2.3.5 / 2.3.3 / 3.10.6 | conda (defaults) |
| pandoc | 3.8 | conda (defaults); solo para `--pdf` |
| rasterio (GDAL embebido) | 1.5.0 (3.12.1) | PyPI |
| pyogrio (GDAL embebido) | 0.13.0 (3.12.4) | PyPI |
| geopandas / shapely / pyproj (PROJ) | 1.1.4 / 2.1.2 / 3.7.2 (9.5.1) | PyPI |
| whitebox | 2.3.6 | PyPI |
| affine / attrs / certifi / click / cligj | 3.0.1 / 26.1.0 / 2026.11.20 / 8.5.1 / 0.7.2 | PyPI |

## 3. Variables de entorno (solo en la sesión)

```powershell
$env:HIDROFLOW_ROOT          = 'D:\HF_CLON'
$env:HIDROFLOW_DATA_ROOT     = '<carpeta>\01_DEM_HIDRO'
$env:HIDROFLOW_EVIDENCE_ROOT = 'D:\HF_CLON\10_LOGS\HF_EVIDENCE'
$env:HIDROFLOW_PYTHON        = $py
# HIDROFLOW_WBT_DIR: no la defina. Se usa la carpeta del paquete whitebox del entorno.
```

- No hace falta activar el entorno: se llama a su `python.exe` por ruta. R3 y R1b se ejecutaron con el `PATH` **sin** carpetas del Anaconda base, para no depender de él.
- Si define `HIDROFLOW_WBT_DIR`, la carpeta debe contener `whitebox_tools.exe`; si no, `wbt_runner.py` se detiene con error.
- Detalle de cada variable: `VARIABLES_ENTORNO_HIDROFLOW.md`.

## 4. Primera ejecución: descarga de WhiteboxTools (y navegador)

`pip install whitebox==2.3.6` **no** instala el binario. En la **primera** corrida, el paquete:

1. Descarga `https://www.whiteboxgeo.com/WBT_Windows/WhiteboxTools_win_amd64.zip` (binario de ≈ 29 MB) y `testdata` en `<env>\Lib\site-packages\whitebox\`.
2. **Abre el navegador** en `https://www.whiteboxgeo.com/` (`whitebox/whitebox_tools.py:250`, `webbrowser.open`, llamado desde `WhiteboxTools.__init__`, l.314). Es un comportamiento del paquete, no de HidroFlow. Puede cerrar la pestaña.

La URL **no lleva versión**: sirve la última publicada. Verifique el binario después de la primera corrida:

```powershell
$w = Join-Path (Split-Path $env:HIDROFLOW_PYTHON) 'Lib\site-packages\whitebox\whitebox_tools.exe'
& $w --version
(Get-FileHash $w -Algorithm SHA256).Hash
```

Esperado:
- `WhiteboxTools v2.4.0 (c) Dr. John Lindsay 2017-2023`
- `1212C668F89048E3189B9AD73F2670E60F8CD4B7A976272FC27F502C5157C925` (28 864 000 bytes)

**Si la versión o el SHA-256 no coinciden, detenga y repórtelo:** los resultados podrían cambiar. Como alternativa, copie un binario verificado a una carpeta y apunte `HIDROFLOW_WBT_DIR` a ella.

## 5. Caso de control `caso_real_001` por CLI (≈ 50 s la primera vez, ≈ 30 s después)

```powershell
& $env:HIDROFLOW_PYTHON "$env:HIDROFLOW_ROOT\07_TOOLBOX\hidroflow_cli.py" run --dem "$env:HIDROFLOW_DATA_ROOT\00_BASE\DEM_Copernicus_GLO30_Aburra.tif" --lon -75.5852 --lat 6.2624 --out "$env:HIDROFLOW_ROOT\10_LOGS\control\run_cli" --cn 88 --amc II --impermeable 15 --estacion "SAN CRISTOBAL"
```

> **Estación IDF opcional desde R4-C2b.** El caso de control mantiene `--estacion "SAN CRISTOBAL"` (criterio `usuario`, w = 1). Sin `--estacion`, la intensidad se pondera por Thiessen con las estaciones admisibles de la red oficial EPM 2024-11-05 (`HF_IDF_RED_EPM_2024.json`); los pesos quedan en `hf_geo/pesos_idf.json` y en `ContratoCuenca.json → hidrogramas`. Más del 10 % de la cuenca fuera del dominio de la red (casco convexo + 5000 m) → código 2; un nombre desconocido o no admisible → código 2 con la lista de admisibles.

Debe terminar con `HIDROFLOW COMPLETADO` y código 0. La consola imprime `Lcp: 16.61 km`: es la Lcp de la cuenca, **no** Lcp_div.

### 5.1 Huellas con `r2_hash.py`

`docs/reproducibilidad/R2_M0/r2_hash.py` recibe **una o varias carpetas** (no archivos). Cada carpeta debe contener **`parametros.json` y `ContratoCuenca.json`**: es la carpeta `hf_geo` de una salida.

```powershell
& $env:HIDROFLOW_PYTHON -I "$env:HIDROFLOW_ROOT\docs\reproducibilidad\R2_M0\r2_hash.py" "$env:HIDROFLOW_ROOT\10_LOGS\control\run_cli\hf_geo"
```

Si la carpeta no tiene `ContratoCuenca.json`, el script imprime el hash de `parametros.json` y termina con `FileNotFoundError` (H-R3-04). Para comprobar solo la referencia `R2_M0/parametros_referencia_M0.json`, aplique la misma normalización (quitar `geojson`, JSON canónico):

```powershell
& $env:HIDROFLOW_PYTHON -I -c "import hashlib,json,sys;d=json.load(open(sys.argv[1],encoding='utf-8'));d.pop('geojson',None);print(hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest())" "$env:HIDROFLOW_ROOT\docs\reproducibilidad\R2_M0\parametros_referencia_M0.json"
```

### 5.2 Valores esperados

| Huella | Valor |
|---|---|
| `parametros.json` normalizado | `09a1b921269b82d11d5c6f07e87253485f5f7e02cbfa2d99b379c9a5fd5707ab` |
| `ContratoCuenca.json` normalizado (desde R4-C3-6) | `587e28243a6689572b66d0a8c2785d30fffc61a39afdc73a3d145ba2ab432f38`. Cambio por diseño: solo cambia `cn.trazabilidad`, que ya no dice "CN base del catalogo HidroFlow" sino "CN manual por --cn …". De R4-C2b-2 a R4-C3-5 (`be03119`) era `a27bd998…8754e7`; R4-C2a, `aa41ff62…1ffb17` (`VARIABLES_ENTORNO_HIDROFLOW.md` §5) |
| `ContratoCuenca.json` normalizado sin los campos IDF (`hidrogramas.criterio_estacion`, `red_idf`, `estaciones_idf`, `fraccion_fuera_dominio`, `advertencias_idf`) | `b8c42ae611991f5981be09deea50275607b4a1908591e58f70e939b36790760f` desde R4-C3-6 (misma razón). Hasta R4-C3-5 era `915ca3ec86d5a073ff2a146dd8fcb27353590b23169b00f2023db1ce65501cb5`, que difiere de la referencia histórica H1 `5b69104a…72ceab` solo porque la red oficial publica k-n-c con 5 decimales (H1 usaba 4): con los k-n-c de `HF_IDF_001.json` se recupera `5b69104a…` (`10_LOGS\R4_C2b2\analisis_c2b2.txt`) |
| `geojson/cuenca.geojson` (SHA-256, 16 primeros) | `61E290D6CA6B2707` |
| `geojson/cauce_ppal.geojson` (SHA-256, 16 primeros) | `3223BA08FF7CC18E` |
| Lcp_div (`hf_geo/lcp_div.json` → `valor_km`) | 15.6665 km |
| Tc (`ContratoCuenca.json` → `tc.Tc_final_min`) | 96.3 min |
| Q2.33 / Q5 / Q10 / Q25 / Q50 / Q100 (desde R4-C2b-2, red oficial EPM 2024-11-05) | 136,91 / 169,88 / 197,66 / 233,49 / 260,76 / 288,17 m³/s (H1: 136,9 / 169,9 / 197,6 / 233,5 / 260,8 / 288,2; diferencia ≤ 0,06) |

Los hashes crudos cambian con la carpeta de salida y la fecha: compare solo los normalizados. No compare `fill`, `flowdir`, `flowacc` ni `streams`: WhiteboxTools `fill_depressions` no es determinista (O1).

## 6. Proxy (opcional)

```powershell
cd "$env:HIDROFLOW_ROOT\01_APP\HIDROFLOW"
npm ci
```
```powershell
node -e "console.log(require('./proxy/hf_geo_bridge.cjs').PYTHON_EXE)"
```
```powershell
node proxy/express-server.js
```

- El segundo comando muestra qué intérprete usará el proxy: debe ser `$env:HIDROFLOW_PYTHON`. El servidor **no** lo imprime al arrancar (H-R3-06). También queda registrado en `HF_EVIDENCE\exec_*\execution_result.json` (`python.executable`).
- El servidor responde `SIATA proxy on http://localhost:4000`.

En otra consola, con las mismas variables:

```powershell
$body = @{lon=-75.5852;lat=6.2624;mdt="$env:HIDROFLOW_DATA_ROOT\00_BASE\DEM_Copernicus_GLO30_Aburra.tif";out="$env:HIDROFLOW_ROOT\10_LOGS\control\run_proxy";cn=88;amc='II';impermeable=15;estacion='SAN CRISTOBAL'} | ConvertTo-Json
Invoke-RestMethod http://localhost:4000/api/caso/ejecutar -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 400
```

Esperado: `ok: true`, `status: completado` (≈ 30 s) y las huellas de §5.2 sobre `run_proxy\hf_geo`. El aviso "PDF físico no generado" es normal sin wkhtmltopdf ni LaTeX. Detenga el servidor con Ctrl+C.

> **Estación IDF opcional desde R4-C2b.** Sin `estacion` en la petición el proxy ejecuta con Thiessen (**HTTP 200**, `idf.criterio_estacion: thiessen`, estaciones y pesos en la respuesta y en `caso_entrada.json → ejecucion.idf`). Con un nombre desconocido o no admisible responde **HTTP 400** (`status: entrada_invalida`) con la lista de estaciones admisibles.

## 7. Auditoría M7 (opcional)

```powershell
cd $env:HIDROFLOW_ROOT
& $env:HIDROFLOW_PYTHON -I docs/reproducibilidad/R2_M7/m7_parse.py "$env:TEMP\m7_rows.json"
& $env:HIDROFLOW_PYTHON -I docs/reproducibilidad/R2_M7/m7_report.py "$env:TEMP\m7_rows.json" "$env:TEMP\m7_tablas.md"
```

Esperado: `cuadra: True`; C 6059, G 6987, S 6487. `m7_tablas.md` coincide línea por línea con §5-§7 de `R2_M7_AUDITORIA_FINAL.md`.

## 8. Problemas conocidos

| # | Problema | Qué hacer |
|---|---|---|
| H-R3-01 | `environment.yml` no fija canales: el `.condarc` del usuario se suma | Use el lock (§2.1) |
| H-R3-02 | WhiteboxTools se descarga de una URL sin versión y abre el navegador en la primera corrida | Verifique versión y SHA-256 (§4) |
| H-R3-04 | `r2_hash.py` exige `parametros.json` y `ContratoCuenca.json` en la carpeta | Páselo sobre `hf_geo` (§5.1) |
| H-R3-05 | npm 12 bloquea los `postinstall` de `esbuild` (×2) y `core-js` (`allowScripts`) | No afecta al proxy. Para la UI (`vite`), revise `npm install-scripts ls`; no probado en R3 |
| H-R3-06 | El proxy no imprime el `PYTHON_EXE` resuelto | Compruébelo con `node -e` (§6) o en la evidencia `exec_*` |
| — | Probado en una sola máquina, solo `win-64` | Repórtese cualquier diferencia en otro equipo |
