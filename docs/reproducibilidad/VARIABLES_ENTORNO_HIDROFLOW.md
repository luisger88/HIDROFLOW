# R2 · M5 — Variables de entorno de HidroFlow

2026-12-06 · Rama `ot-hf-r0-preservacion-motor`, HEAD `a80380d` (R2-M4b) · **Solo documentación: ningún código modificado.**

Método: `git grep` sobre los archivos versionados del commit `0a28b9d` (no sobre el disco), revisado contra `a80380d` para los dos archivos que cambió R2-M4b (`hf_geo_bridge.cjs`, `wbt_runner.py`), con los patrones `os.environ`, `getenv`, `$env:`, `%VAR%`, `process.env`, `import.meta.env` y `GetEnvironmentVariable`. Se excluyeron `docs/` y los `.md`, y se descartaron las coincidencias que no son lecturas de entorno (`strftime("%Y%m%d…")`, `%opcion%`, inventarios de texto en `00_ADMIN/` y evidencias `.txt`). Ningún `.ps1` versionado lee `$env:`.

Fuentes cruzadas: `R2_INVENTARIO_RUTAS.md`, `R2_M0/R2_M0_LINEA_BASE.md`, `D1_D2_DIAGNOSTICO.md`, `HITO_H1_RECUPERACION_MOTOR.md` y los mensajes de los commits `3966c18`, `f4dafc8`, `2e884ba`, `0a28b9d` y `a80380d`.

---

## 1. Tabla resumen

"Obligatoria" significa: en este worktree (`D:\HidroFlow-R0`), sin la variable el motor no encuentra un insumo o cambia de comportamiento.

| Variable | Obligatoria / opcional | Default (literal del código) | Qué reemplaza | Commit | Archivo que la lee |
|---|---|---|---|---|---|
| `HIDROFLOW_ROOT` | Opcional | Node: `path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..')` · Python: `Path(__file__).resolve().parent.parent` | `D:/HidroFlow` en las rutas A, B, C y D del inventario (`07_TOOLBOX`, `02_CORE/config`, `02_PROYECTOS`, `public/geojson`): 52 apariciones en `express-server.js` | `3966c18` (R2-M1) | `01_APP/HIDROFLOW/proxy/express-server.js:21` · `07_TOOLBOX/hidroflow_cli.py:19` |
| `HIDROFLOW_EVIDENCE_ROOT` | Opcional | `PROJECT_ROOT / '10_LOGS' / 'HF_EVIDENCE'` | `D:\HF_EVIDENCE\` (ruta G, 3 apariciones) | `3966c18` (R2-M1) | `07_TOOLBOX/hidroflow_cli.py:21` |
| `HIDROFLOW_DATA_ROOT` | **Obligatoria en este worktree** (ver §2.3) | `path.join(PROJECT_ROOT, '01_DEM_HIDRO')` | `D:/HidroFlow/01_DEM_HIDRO/…` (ruta E: DEM ALOS, GPKG de drenaje, GDB de nombres; 4 apariciones) | `f4dafc8` (R2-M2) | `01_APP/HIDROFLOW/proxy/express-server.js:25` |
| `HIDROFLOW_PYTHON` | Opcional (recomendada) | 1) `python.exe` del `PATH` (sin `WindowsApps`; en otros sistemas `python3`/`python`) → 2) aviso `console.warn` y nombre del comando: `'python.exe'` en win32, `'python3'` en otros | `C:\Users\User\anaconda3\python.exe` (ruta F, 9 + 1 apariciones) | `2e884ba` (R2-M3) · `a80380d` (R2-M4b) | `01_APP/HIDROFLOW/proxy/hf_geo_bridge.cjs:24` (el servidor la usa vía `geo.PYTHON_EXE`) |
| `HIDROFLOW_WBT_DIR` | Opcional | `exe_path_paquete`: carpeta del paquete Python `whitebox` (`WB.exe_path`) | `C:\Users\User\OneDrive\Documentos` + `WBT\whitebox_tools` (ruta H, 1 aparición) | `0a28b9d` (R2-M4) · `a80380d` (R2-M4b) | `07_TOOLBOX/hf_geo/wbt_runner.py:20` |
| `PORT` | Opcional | `4000` | — (anterior a R2) | `84d8446` (baseline) | `01_APP/HIDROFLOW/proxy/express-server.js:15` |
| `VITE_API_BASE` | Opcional (se fija al compilar con Vite) | `'/api/'` | — (anterior a R2) | `84d8446` (baseline) | `01_APP/HIDROFLOW/src/services/apiClient.js:3` |
| `HF_GEO_PARAMETROS` | Opcional | sin default de entorno; luego `Path.cwd() / "parametros.json"` | — (gobernanza C-01, anterior a R2) | `00b69c2` | `07_TOOLBOX/hf_geo/parametros_gobernado.py:99` (constante en l.25) |
| `HF_DATOS_GOBERNADOS` | Opcional | `Path(__file__).resolve().parent.parent / "datos_gobernados"` | — (anterior a R2) | `00b69c2` | `07_TOOLBOX/hf_geo/parametros_gobernado.py:206` (constante en l.26) |
| `HF_GEO_DIR_TEMP` | Obligatoria **solo** al ejecutar `producir_lcp_div.py` como script sin `--dir_temp` | ninguno | — (anterior a R2) | `00b69c2` | `07_TOOLBOX/hf_geo/parametros_gobernado.py:221` (constante en l.27) |
| `PATH` | Del sistema | `''` (Node) · `"NOT_CAPTURED"` (Python) | — | `2e884ba` (lectura en el puente) | `hf_geo_bridge.cjs:26` · `hidroflow_cli.py:61, 126, 202` |

Solo se registran en la evidencia de ejecución (no cambian el comportamiento), todas con default `"NOT_CAPTURED"`: `PYTHONPATH` (`hidroflow_cli.py:62, 127, 203`), `CONDA_PREFIX` (l.204), `CONDA_DEFAULT_ENV` (l.205), `VIRTUAL_ENV` (l.206), `USERPROFILE` (l.207), `TEMP` (l.208), `TMP` (l.209), `HOME` (l.210).

`import.meta.env.DEV` (`src/HidroFlow.jsx`, 9 apariciones) es una constante interna de Vite, no una variable que se configure.

---

## 2. Detalle por variable: qué pasa si falta

### 2.1 `HIDROFLOW_ROOT` — raíz del proyecto (`PROJECT_ROOT`)
- **Lectura:**
  - `express-server.js:21` → `const PROJECT_ROOT = path.resolve(process.env.HIDROFLOW_ROOT || path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..'));`
  - `hidroflow_cli.py:19` → `PROJECT_ROOT = Path(os.environ.get('HIDROFLOW_ROOT') or Path(__file__).resolve().parent.parent).resolve()`
- **Si falta:** usa una **ruta relativa al archivo** (`proxy/../../..` y `07_TOOLBOX/..`). En este worktree las dos resuelven a `D:\HidroFlow-R0`. No falla.
- **Derivadas:** `HF_ROOT` (l.22), `RUTA_CASO_ACTIVO` (l.31), `BASE_TOOLBOX` (l.32); en el CLI, `HF_GEO_DIR` (l.22).
- **Ojo:** los dos lanzadores `02_CORE/run/*.bat` **no leen** esta variable: la **sobrescriben** con un valor fijo (§5).

### 2.2 `HIDROFLOW_EVIDENCE_ROOT` — evidencia de ejecución
- **Lectura:** `hidroflow_cli.py:21` → `EVIDENCE_ROOT = Path(os.environ.get('HIDROFLOW_EVIDENCE_ROOT') or PROJECT_ROOT / '10_LOGS' / 'HF_EVIDENCE')`
- **Si falta:** usa una **ruta relativa a `PROJECT_ROOT`**: `D:\HidroFlow-R0\10_LOGS\HF_EVIDENCE` (ignorada por `.gitignore`). No falla.
- Para conservar la ubicación anterior a R2, definirla como `D:\HF_EVIDENCE` (existe en esta máquina).

### 2.3 `HIDROFLOW_DATA_ROOT` — insumos pesados (DEM, GPKG, GDB)
- **Lectura:** `express-server.js:25` → `const DATA_ROOT = path.resolve(process.env.HIDROFLOW_DATA_ROOT || path.join(PROJECT_ROOT, '01_DEM_HIDRO'));`
- **Si falta:** usa una **ruta relativa a `PROJECT_ROOT`**: `D:\HidroFlow-R0\01_DEM_HIDRO`. **En este worktree esa carpeta solo contiene `README.md`**; el DEM ALOS (`00_BASE\ALOS_PALSAR_12_5m_full.tif`) no está. El servidor arranca, pero `/api/geo/caracterizar`, `/api/caso/ejecutar` (sin `mdt`), `/api/red` y `/api/red/eps/nombres` fallarán al abrir el insumo. Por eso es **obligatoria aquí**: debe apuntar a `D:\HidroFlow\01_DEM_HIDRO` (solo lectura; ese worktree no se modifica).
- Solo la lee el proxy. El CLI (`hidroflow_cli.py run`) recibe el DEM explícito con `--dem` y no usa `DATA_ROOT`.

### 2.4 `HIDROFLOW_PYTHON` — intérprete Python del proxy
- **Lectura:** `hf_geo_bridge.cjs:24` → `if (process.env.HIDROFLOW_PYTHON) return process.env.HIDROFLOW_PYTHON;`. `express-server.js` usa el resultado (`geo.PYTHON_EXE`) en l.198, 387, 590, 699, 752, 973, 1066, 1144, 1196 y 1245.
- **Si falta:** busca `python.exe` en el `PATH` (l.26-33; omite los alias de `WindowsApps`; en otros sistemas busca `python3` y `python`). Si no lo encuentra, escribe el aviso `[hf_geo_bridge] HIDROFLOW_PYTHON no definida y no hay python en el PATH; se usará el comando "python.exe". Defina HIDROFLOW_PYTHON.` y devuelve el **nombre del comando** (`'python.exe'` en win32, `'python3'` en otros; l.34-36). **No falla al cargar el módulo**; si el sistema no resuelve ese comando, cada endpoint que llama a Python falla al ejecutarse.
- **Riesgo alto:** otro intérprete puede traer otras versiones de librerías y cambiar resultados. En esta máquina el `python` del `PATH` ya es `C:\Users\User\anaconda3\python.exe`, pero conviene fijarla explícitamente.
- **No aplica al CLI:** `hidroflow_cli.py` se ejecuta con el intérprete que lo invoca.

### 2.5 `HIDROFLOW_WBT_DIR` — carpeta del binario WhiteboxTools
- **Lectura:** `wbt_runner.py:20` → `env = os.environ.get('HIDROFLOW_WBT_DIR')`
- **Si está definida y no contiene `whitebox_tools.exe`:** **falla con error** `FileNotFoundError(f'HIDROFLOW_WBT_DIR={env} no contiene {WBT_EXE}')` (l.23). No cae en otro binario.
- **Si falta:** devuelve la carpeta del paquete Python `whitebox` (`exe_path_paquete`, es decir `WB.exe_path`; l.25), tenga o no el binario. No falla: en un clon limpio el paquete `whitebox` puede descargar el binario. En esta máquina esa carpeta es `C:\Users\User\anaconda3\Lib\site-packages\whitebox` y contiene `whitebox_tools.exe` (verificado).

### 2.6 `PORT`
- **Lectura:** `express-server.js:15` → `const PORT = process.env.PORT || 4000`
- **Si falta:** puerto `4000`. Atención: la UI tiene `http://localhost:4000` fijo en `src/` (inventario §2).

### 2.7 `VITE_API_BASE`
- **Lectura:** `apiClient.js:3` → `const base = import.meta.env.VITE_API_BASE || '/api/'`
- **Si falta:** usa la **ruta relativa** `/api/` (proxy de Vite). Se resuelve al compilar o al iniciar `npm run dev`, no al ejecutar. No hay `.env` versionado.

### 2.8 `HF_GEO_PARAMETROS`
- **Lectura:** `parametros_gobernado.py:99`, dentro de `resolver_ruta_parametros()`. Orden: argumento → variable → `./parametros.json` del directorio de trabajo.
- **Si falta y no hay `parametros.json` en el directorio de trabajo:** **falla con error** `ParametrosNoDisponibleError` (l.107). No hay respaldo con la geometría histórica.
- En `a80380d` ningún módulo llama a `resolver_ruta_parametros()`: la variable no participa del flujo coordenada → Q.

### 2.9 `HF_DATOS_GOBERNADOS`
- **Lectura:** `parametros_gobernado.py:206`, en `resolver_datos_gobernados()`.
- **Si falta:** **ruta relativa al módulo**: `07_TOOLBOX/datos_gobernados` (existe). Solo se usa en `producir_lcp_div.py:179`, al ejecutarlo como script.

### 2.10 `HF_GEO_DIR_TEMP`
- **Lectura:** `parametros_gobernado.py:221`, en `resolver_dir_temp()`.
- **Si falta y no se pasa `--dir_temp`:** **falla con error** `ParametrosNoDisponibleError` (l.224).
- Solo se usa en `producir_lcp_div.py:175` como script independiente. El CLI llama a `producir_lcp_div(str(geo_temp), …)` con la ruta explícita (`hidroflow_cli.py:347-348`), así que el flujo principal **no la necesita**.

---

## 3. Ejemplo de configuración para esta máquina (PowerShell)

Valores comprobados con `Test-Path` el 2026-12-06. Todos existen.

```powershell
# --- Raíces R2 (worktree D:\HidroFlow-R0) ---
$env:HIDROFLOW_ROOT          = 'D:\HidroFlow-R0'                                  # Test-Path: True
$env:HIDROFLOW_DATA_ROOT     = 'D:\HidroFlow\01_DEM_HIDRO'                        # Test-Path: True (solo lectura; el DEM no está en R0)
$env:HIDROFLOW_EVIDENCE_ROOT = 'D:\HidroFlow-R0\10_LOGS\HF_EVIDENCE'              # Test-Path: True (= default)
$env:HIDROFLOW_PYTHON        = 'C:\Users\User\anaconda3\python.exe'               # Test-Path: True
$env:HIDROFLOW_WBT_DIR       = 'C:\Users\User\anaconda3\Lib\site-packages\whitebox' # contiene whitebox_tools.exe: True

# --- Opcionales (descomentar solo si se necesitan) ---
# $env:PORT                 = '4000'
# $env:VITE_API_BASE        = '/api/'
# $env:HF_DATOS_GOBERNADOS  = 'D:\HidroFlow-R0\07_TOOLBOX\datos_gobernados'                      # Test-Path: True (= default)
# $env:HF_GEO_DIR_TEMP      = 'D:\HidroFlow-R0\10_LOGS\R2_M4\run_A\hf_geo\temp'                 # Test-Path: True (ejemplo)
# $env:HF_GEO_PARAMETROS    = 'D:\HidroFlow-R0\10_LOGS\R2_M4\run_A\hf_geo\parametros.json'      # Test-Path: True (ejemplo)
```

Notas:
- La DEM de la línea base es `D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif` (existe). Se pasa al CLI con `--dem`, no por variable.
- `HIDROFLOW_EVIDENCE_ROOT` y `HF_DATOS_GOBERNADOS` aparecen con su valor por defecto, para que la configuración quede explícita.

Comando de la línea base (de `R2_M0_LINEA_BASE.md`, con las variables anteriores):
```powershell
& $env:HIDROFLOW_PYTHON "$env:HIDROFLOW_ROOT\07_TOOLBOX\hidroflow_cli.py" run --dem "$env:HIDROFLOW_DATA_ROOT\00_BASE\DEM_Copernicus_GLO30_Aburra.tif" --lon -75.5852 --lat 6.2624 --out "$env:HIDROFLOW_ROOT\10_LOGS\R2_M5\run" --cn 88 --amc II --impermeable 15 --estacion "SAN CRISTOBAL" --duracion 180 --dt 5
```

> **Estación IDF opcional desde R4-C2b:** el ejemplo de control mantiene `--estacion "SAN CRISTOBAL"`. Sin `--estacion`, la intensidad se pondera por Thiessen con las estaciones admisibles de la red oficial EPM 2024-11-05 (`07_TOOLBOX/datos_gobernados/HF_IDF_RED_EPM_2024.json`, que también resuelve `HF_DATOS_GOBERNADOS`). Si más del 10 % de la cuenca queda fuera del dominio de la red (casco convexo de las estaciones + 5000 m), el CLI termina con código 2; entre 0 y 10 %, advierte. Una estación desconocida o no admisible (p. ej. `CHORRILLOS`) termina con código 2 y la lista de admisibles.

---

## 4. Verificación (PowerShell)

Imprime cada variable, su valor y si la ruta existe. `PORT` y `VITE_API_BASE` no son rutas.

```powershell
$vars = [ordered]@{
  HIDROFLOW_ROOT          = 'dir'
  HIDROFLOW_DATA_ROOT     = 'dir'
  HIDROFLOW_EVIDENCE_ROOT = 'dir'
  HIDROFLOW_PYTHON        = 'file'
  HIDROFLOW_WBT_DIR       = 'wbt'
  HF_GEO_PARAMETROS       = 'file'
  HF_DATOS_GOBERNADOS     = 'dir'
  HF_GEO_DIR_TEMP         = 'dir'
  PORT                    = 'valor'
  VITE_API_BASE           = 'valor'
}
foreach ($n in $vars.Keys) {
  $v = [Environment]::GetEnvironmentVariable($n)
  if ([string]::IsNullOrEmpty($v)) { '{0,-24} (no definida: ver §2)' -f $n; continue }
  $estado = switch ($vars[$n]) {
    'dir'   { if (Test-Path -LiteralPath $v -PathType Container) { 'OK' } else { 'NO EXISTE' } }
    'file'  { if (Test-Path -LiteralPath $v -PathType Leaf)      { 'OK' } else { 'NO EXISTE' } }
    'wbt'   { if (Test-Path -LiteralPath (Join-Path $v 'whitebox_tools.exe') -PathType Leaf) { 'OK' } else { 'SIN whitebox_tools.exe (wbt_runner fallará)' } }
    default { '(no es ruta)' }
  }
  '{0,-24} {1,-12} {2}' -f $n, $estado, $v
}
# Comprobación del insumo que DATA_ROOT debe contener (DEM por defecto del proxy)
$dataRoot = if ($env:HIDROFLOW_DATA_ROOT) { $env:HIDROFLOW_DATA_ROOT } else { Join-Path ($env:HIDROFLOW_ROOT ?? (Get-Location)) '01_DEM_HIDRO' }
'DEM ALOS por defecto     {0}' -f (Test-Path -LiteralPath (Join-Path $dataRoot '00_BASE\ALOS_PALSAR_12_5m_full.tif'))
```

---

## 5. Huellas de referencia que deben conservarse

Cualquier cambio de variables o de valores por defecto debe reproducir exactamente estas huellas (entradas de `caso_real_001`: lon −75.5852, lat 6.2624, DEM Copernicus GLO30, CN 88, AMC II, 15 % impermeable, estación SAN CRISTOBAL). Hashes normalizados con `docs/reproducibilidad/R2_M0/r2_hash.py`.

| Huella | Valor de referencia | Origen |
|---|---|---|
| `parametros.json` (SHA-256 normalizado, sin `geojson`) | `09a1b921…5707ab` (`09a1b921269b82d11d5c6f07e87253485f5f7e02cbfa2d99b379c9a5fd5707ab`) | `R2_M0_LINEA_BASE.md` §3 |
| `ContratoCuenca.json` (SHA-256 normalizado, sin `fecha` ni `entrada_hf_geo`), **desde R4-C3-6** | `587e2824…432f38` (`587e28243a6689572b66d0a8c2785d30fffc61a39afdc73a3d145ba2ab432f38`) | R4-C3-6 (2026-12-07): **cambio por diseño, autorizado.** Con `--cn` manual, `cn.trazabilidad` decía "CN base del catalogo HidroFlow", que era falso; ahora declara el origen real ("CN manual por --cn (impuesto por el usuario; no proviene de coberturas x HSG de C3). AMC=II (usuario). %imp=15% (--impermeable, mezcla con CN 98). Estacion IDF: SAN CRISTOBAL"). Verificado con `caso_real_001` antes y después del cambio: `parametros.json` igual (`09a1b921…`), Q2.33…Q100 iguales y la **única** diferencia del contrato normalizado es `cn.trazabilidad` |
| `ContratoCuenca.json` normalizado, **histórico** (R4-C2b-2 → R4-C3-5) | `a27bd998…8754e7` (`a27bd9981315e9ecb88fcadf39c430dca486fb205350aabcd06ba35f2e8754e7`) | Vigente desde R4-C2b-2 (`10_LOGS\R4_C2b2`: red oficial EPM 2024-11-05, k-n-c con 5 decimales, campos `hidrogramas.red_idf`, `estaciones_idf`, `fraccion_fuera_dominio`, `advertencias_idf`) hasta R4-C3-4/5 (commit `be03119`, que lo reprodujo sin cambios). **Sustituido en R4-C3-6** solo por el texto de `cn.trazabilidad` (ver la fila de arriba). Se reproduce con el código de `be03119`. R4-C2a era `aa41ff62…1ffb17` |
| `ContratoCuenca.json` normalizado y además sin los campos IDF (`criterio_estacion`, `red_idf`, `estaciones_idf`, `fraccion_fuera_dominio`, `advertencias_idf`), desde R4-C3-6 | `b8c42ae6…90760f` (`b8c42ae611991f5981be09deea50275607b4a1908591e58f70e939b36790760f`) | Cambia solo por `cn.trazabilidad` (R4-C3-6, por diseño). Hasta R4-C3-5 era `915ca3ec…501cb5` (fila siguiente, histórico) |
| Ídem, **histórico** (hasta R4-C3-5, `be03119`) | `915ca3ec…501cb5` (`915ca3ec86d5a073ff2a146dd8fcb27353590b23169b00f2023db1ce65501cb5`) | Con los k-n-c de 4 decimales de `HF_IDF_001.json` da la referencia histórica H1 `5b69104a…72ceab` (`HITO_H1_RECUPERACION_MOTOR.md`); ver `10_LOGS\R4_C2b2\analisis_c2b2.txt` |
| Lcp_div | **15,6665 km** | `HITO_H1…` / `D1_D2_DIAGNOSTICO.md` |
| Tc | **96,3 min** (promedio de 7 métodos) | ídem |
| Q2.33 | **136,9 m³/s** (R4-C2b-2: 136,91) | ídem |
| Q5 | **169,9 m³/s** (R4-C2b-2: 169,88) | ídem |
| Q10 | **197,6 m³/s** (R4-C2b-2: 197,66) | ídem |
| Q25 | **233,5 m³/s** (R4-C2b-2: 233,49) | ídem |
| Q50 | **260,8 m³/s** (R4-C2b-2: 260,76) | ídem |
| Q100 | **288,2 m³/s** (R4-C2b-2: 288,17) | ídem |

Desde R4-C3-5 el CN no tiene valor por defecto: las huellas exigen `--cn 88 --impermeable 15 --amc II` explícitos (ver el comando de §3, que ya los pasa).

**Desde R4-C4-1 (2026-12-07) las huellas exigen además `--duracion 180 --dt 5`.** El motor ya no tiene D = 3 h ni Δt = 5 min por defecto: sin esos argumentos usa D = Tc y Δt por convergencia (decisiones 34 y 35, `docs/hidrologia/R4_C4_DIAGNOSTICO.md` §8). Con ellos, `caso_real_001` reproduce **sin cambios** las tres huellas de arriba (`parametros.json` `09a1b921…`, `ContratoCuenca.json` `587e2824…`, Q2.33…Q100 = 136,91…288,17), verificado con la corrida completa de `hidroflow_cli.py run`. `ContratoCuenca.json` **no cambia de estructura** en R4-C4-1: la traza de D, Δt, convergencia, ARC (conversión NEH-630 cap. 10, tabla 10-1, dato gobernado `HF_ARC_NEH630_T10_1`) y las sensibilidades 0,5/1/2·Tc y ARC I/II/III va en un archivo nuevo, `hf_geo/tormenta_diseno.json`, que no forma parte de las huellas. La conversión ARC corregida no afecta a las huellas (ARC II no se convierte).

| Corrida de `caso_real_001` **sin** `--duracion`/`--dt` (R4-C4-1, informativa: **no** es huella de control) | `ContratoCuenca.json` normalizado | Q2.33 … Q100 (m³/s) |
|---|---|---|
| `--cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL"` (D = 96,298 min, Δt = 0,376164 min) | `effa8609…d85635` (`effa86099e19615fabf1d30f1aafa7aa29222629d8c4592610bca40522d85635`) | 171,68 · 215,68 · 252,67 · 300,58 · 336,83 · 373,31 |

La huella de diseño con D = Tc se fijará cuando cambie el hidrograma unitario (decisión 36, unidad C4-2), para no declarar dos huellas nuevas seguidas.

**Desde R4-C4-2 (2026-12-07) las huellas exigen además `--hu legado --hietograma polinomio`.** Sin `--hu` el motor usa el HU adimensional de NEH-630 cap. 16, tabla 16-1 (decisión 36, dato gobernado `HF_HU_NEH630_T16_1`), y el Δt por convergencia usa el criterio de Richardson (decisión 43). Comando de control: `hidroflow_cli.py run … --cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL" --duracion 180 --dt 5 --hu legado --hietograma polinomio`. Con él, `caso_real_001` reproduce **sin cambios** `parametros.json` `09a1b921…`, `ContratoCuenca.json` `587e2824…` y Q2.33…Q100 = 136,91…288,17 (corrida completa, R4-C4-2). `ContratoCuenca.hidrogramas` solo gana campos cuando aplican: `advertencia_fuerte_d_fuera_rango_idf` (D de diseño fuera de 15-360 min, decisión 39) y `convergencia_dt` (Δt por convergencia); con D y Δt explícitos dentro del rango no aparece ninguno. `--hietograma polinomio` es hoy el único hietograma (decisión 38 pendiente: falta el documento GT-AS-004).

| Corrida de `caso_real_001` **sin** `--duracion`/`--dt`/`--hu` (R4-C4-2, informativa: **no** es huella de control) | `ContratoCuenca.json` normalizado | Q2.33 … Q100 (m³/s) |
|---|---|---|
| `--cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL"` (D = 96,298 min, Δt = 1,504656 min, HU NEH-630, error de Richardson 0,64 %) | `5659ce8a…82dba8` (`5659ce8aeee6cf9c7c4cf71aa09c598a74bbbf98ebf4fab2f7e471dce482dba8`) | 168,37 · 211,61 · 247,93 · 294,96 · 330,55 · 366,31 |

La de R4-C4-1 (`effa8609…`, HU legado con convergencia entre pasos) queda como histórica. La huella de diseño definitiva se fijará cuando se resuelvan la decisión 38 (GT-AS-004) y la regla de Tc (decisión 42).

**Desde R4-C4-3 (2026-12-07) el hietograma por defecto es la tabla 4 de EPM GT-AS-004** (decisión 38; documento EPM GT-AS-004, Versión 1, Revisión 0 (2026-01-07, Creación), según el cuadro «Control de cambios» de la portada (página 1 del PDF); SHA-256 `2da7006cdb192201267e8eec8acbefb3c2b78994fc95a2d8a2006def27b66eb1`; el nombre del archivo dice «RevA», pero la identidad la fija el SHA-256, no el nombre). Dato gobernado `HF_DIST_EPM_GT_AS_004_T4`, interpolación lineal. El comando de control **no cambia** (ya pasa `--hietograma polinomio`) y reproduce sin cambios `parametros.json` `09a1b921…`, `ContratoCuenca.json` `587e2824…` y Q2.33…Q100 = 136,91…288,17 (corrida completa, R4-C4-3). Con `tabla`, `ContratoCuenca.hidrogramas.distribucion_temporal` vale `EPM_GT_AS_004_T4`; con `polinomio`, `EPM_Q1` como antes.

| Corrida de `caso_real_001` **sin** `--duracion`/`--dt`/`--hu`/`--hietograma` (R4-C4-3, informativa: **no** es huella de control) | `ContratoCuenca.json` normalizado | Q2.33 … Q100 (m³/s) |
|---|---|---|
| `--cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL"` (D = 96,298 min, Δt = 1,504656 min, HU NEH-630, hietograma tabla, error de Richardson 0,56 %) | `8da55daf…17e8a8` (`8da55daf660cf2945cae9e5b35568556f837b964f20d9a07c316a664f217e8a8`) | 168,72 · 211,90 · 248,16 · 295,11 · 330,62 · 366,30 |

La de R4-C4-2 (`5659ce8a…`) queda como histórica y se reproduce añadiendo `--hietograma polinomio`. La huella de diseño definitiva queda pendiente de la regla de Tc (decisión 42).

No se comparan por hash `fill`, `flowdir`, `flowacc` ni `streams`: WhiteboxTools `fill_depressions` no es determinista (observación O1 de M0).

---

## 6. Defaults absolutos residuales (insumo para M7)

### 6.1 Defaults de variables de entorno que siguen siendo rutas absolutas

**Ninguno desde R2-M4b (`a80380d`).**

Historia: en `0a28b9d` quedaban dos respaldos absolutos, conservados como compatibilidad: `PYTHON_FALLBACK = 'C:\\Users\\User\\anaconda3\\python.exe'` (`hf_geo_bridge.cjs:22`, respaldo de `HIDROFLOW_PYTHON`) y `ONE_DRIVE_REDIRECT`/`WBT_DIR_DEFAULT` (`C:\Users\User\OneDrive\Documentos\WBT\whitebox_tools`, `wbt_runner.py:9-10`, respaldo de `HIDROFLOW_WBT_DIR`). R2-M4b los retiró; las huellas de §5 se reprodujeron sin cambios (evidencia en `10_LOGS/R2_M4b/`).

Los defaults de `HIDROFLOW_ROOT`, `HIDROFLOW_DATA_ROOT`, `HIDROFLOW_EVIDENCE_ROOT`, `HF_DATOS_GOBERNADOS`, `HF_GEO_PARAMETROS`, `PORT` y `VITE_API_BASE` son relativos o no son rutas. `HF_GEO_DIR_TEMP` no tiene default.

### 6.2 Rutas absolutas que pisan variables (fuera del motor, para revisar en M7)

| Archivo:línea | Literal | Efecto |
|---|---|---|
| `02_CORE/run/Run_HidroFlow.bat:11` | `set HIDROFLOW_ROOT=D:\HIDROFLOW` | Sobrescribe `HIDROFLOW_ROOT` en lugar de leerla |
| `02_CORE/run/Run_HidroFlow.bat:13` | `set PYTHON_ARCGIS=C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe` | Intérprete fijo de ArcGIS Pro (Módulo 1) |
| `02_CORE/run/Run_HidroFlow_App.bat:11` | `set "HIDROFLOW_APP=D:\HIDROFLOW\01_APP\HIDROFLOW"` | Carpeta fija de la app |
| `02_CORE/run/Run_HidroFlow_App.bat:72-75` | `Set-Content -Path "D:\HIDROFLOW\02_CORE\run\Run_HidroFlow_App.bat"` | El archivo es en realidad un script PowerShell (empieza con `@'`) que se reescribe en `D:\HIDROFLOW` |

Ambos `.bat` empiezan con `@'` y terminan con `'@ | Set-Content …`: son generadores PowerShell guardados con extensión `.bat`, no lanzadores ejecutables. El inventario §2 menciona además `02_CORE/config/hidroflow_config.py` con `D:\HIDROFLOW` fijo (el motor no lo usa).

### 6.3 Observación: raíz del puente y validación pendiente

- `hf_geo_bridge.cjs:16` deriva `HF_GEO_DIR` de `__dirname` (`path.resolve(__dirname, '..', '..', '..', '07_TOOLBOX', 'hf_geo')`) y **no** de `HIDROFLOW_ROOT`. Si `HIDROFLOW_ROOT` apunta a otra carpeta, el proxy (`PROJECT_ROOT`, `express-server.js:21`) y el puente (`HF_GEO_DIR`, `cwd` de `delimitarCuencaSync`) usan **raíces distintas**: el puente ejecuta el `hf_geo` del árbol donde está el archivo, y el proxy lee y escribe en la otra raíz.
- El cambio de resolución de Python del puente (R2-M4b) se validó **solo con escenarios** (variable, `PATH` normal, `PATH` vacío; `10_LOGS/R2_M4b/escenarios_python.txt`). Las corridas A/B usan `hidroflow_cli.py`, que no pasa por el puente. La prueba con el proxy en marcha queda para **R3**.
