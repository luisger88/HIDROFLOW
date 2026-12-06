# R2 — INVENTARIO DE RUTAS ABSOLUTAS

2026-12-06 · Rama `ot-hf-r0-preservacion-motor` (HEAD `d09ae83`) · **Solo inventario: ningún código modificado.**

Método: búsqueda de la expresión `(?<![A-Za-z])[A-Za-z]:(\\|/)` (letra de unidad + separador) en los 27 archivos de código del motor, revisando el contexto de cada coincidencia.

## 0. Resumen

| Archivo | Rutas absolutas |
|---|---|
| `01_APP/HIDROFLOW/proxy/express-server.js` | **59** |
| `07_TOOLBOX/hidroflow_cli.py` | 3 |
| `01_APP/HIDROFLOW/proxy/hf_geo_bridge.cjs` | 1 |
| `07_TOOLBOX/hf_geo/wbt_runner.py` | 1 |
| `hf_hydro_cli.cjs`, `HF_EXPEDIENTE_BUILDER_V1.py`, `pdf_builder.py`, `hidroEngine.js`, los 20 módulos `hf_geo/*` | 0 |
| **Total** | **64** |

Hay 7 rutas base distintas:

| ID | Ruta fija | Veces | Raíz propuesta |
|---|---|---|---|
| A | `D:/HidroFlow/07_TOOLBOX` (y archivos/carpetas dentro) | 39 | `PROJECT_ROOT` |
| B | `D:/HidroFlow/02_CORE/config/…` | 6 | `PROJECT_ROOT` |
| C | `D:/HidroFlow/02_PROYECTOS/…` | 6 | `PROJECT_ROOT` |
| D | `D:/HidroFlow/01_APP/HIDROFLOW/public/geojson` | 1 | `PROJECT_ROOT` |
| E | `D:/HidroFlow/01_DEM_HIDRO/…` (DEM, GPKG, GDB) | 4 | `DATA_ROOT` |
| F | `C:\Users\User\anaconda3\python.exe` | 9 | `HIDROFLOW_PYTHON` (complementaria) |
| G | `D:\HF_EVIDENCE\` | 3 | `EVIDENCE_ROOT` |
| H | `C:\Users\User\OneDrive\Documentos` (WhiteboxTools) | 1 | `WBT_DIR` (complementaria, opcional) |

Escala de riesgo del cambio:
- **Bajo:** cambiar un texto fijo por una ruta construida; no influye en el cálculo.
- **Medio:** la ruta se inserta en código Python generado, en una comprobación de seguridad o en estado compartido; si se hace mal, rompe el servicio.
- **Alto:** puede cambiar **qué** intérprete, binario o dato se usa y, por tanto, el resultado hidrológico.

---

## 1. Inventario completo

### 1.1 `01_APP/HIDROFLOW/proxy/express-server.js`

| # | Línea | Ruta | Uso | Raíz | Riesgo |
|---|---|---|---|---|---|
| 1 | 19 | `D:/HidroFlow/02_CORE/config/caso_activo.json` | Constante `RUTA_CASO_ACTIVO`: leer y escribir el puntero del caso activo | PROJECT_ROOT | Medio (estado compartido entre endpoints) |
| 2 | 20 | `D:/HidroFlow/07_TOOLBOX` | Constante `BASE_TOOLBOX` | PROJECT_ROOT | Bajo |
| 3 | 31 | `D:/HidroFlow/02_CORE/config` | `guardarCasoActivo`: crea el directorio si no existe | PROJECT_ROOT | Bajo |
| 4 | 52 | `…/02_CORE/config/caso_activo.json` | `GET /api/proyecto/activo`: lectura (duplica la constante de l.19) | PROJECT_ROOT | Bajo |
| 5 | 69 | `D:/HidroFlow/02_PROYECTOS/${otId}/${otId}.hfproj` | `GET /api/proyecto/activo`: lee el proyecto | PROJECT_ROOT | Bajo |
| 6 | 107 | `D:/HidroFlow/02_CORE/config` | `POST /api/proyecto/activo`: directorio de config | PROJECT_ROOT | Bajo |
| 7 | 110 | `…/02_CORE/config/caso_activo.json` | `POST /api/proyecto/activo`: escritura | PROJECT_ROOT | Medio (escritura) |
| 8 | 120 | `…/02_PROYECTOS/${otId}/${otId}.hfproj` | `POST /api/proyecto/activo`: proyecto | PROJECT_ROOT | Bajo |
| 9 | 169 | `…/02_CORE/config/caso_activo.json` | `POST /api/expediente/generar`: lectura | PROJECT_ROOT | Bajo |
| 10 | 178 | `D:/HidroFlow/07_TOOLBOX/salida_${otId}` | `/api/expediente/generar`: carpeta del caso | PROJECT_ROOT | Bajo |
| 11 | 185 | `D:/HidroFlow/07_TOOLBOX/HF_EXPEDIENTE_BUILDER_V1.py` | `/api/expediente/generar`: script del expediente | PROJECT_ROOT | Bajo |
| 12 | 186 | `C:\Users\User\anaconda3\python.exe` | `/api/expediente/generar`: intérprete | HIDROFLOW_PYTHON | **Alto** |
| 13 | 195 | `…/02_PROYECTOS/${otId}/${otId}.hfproj` | `/api/expediente/generar`: identidad de la cuenca | PROJECT_ROOT | Bajo |
| 14 | 196 | `…/02_PROYECTOS/${otId}.hfproj` | ídem (segunda ruta candidata) | PROJECT_ROOT | Bajo |
| 15 | 224 | `sys.path.insert(0, r'D:/HidroFlow/07_TOOLBOX')` | Código Python **generado** en texto (M08/M11), ejecutado con `python -c` | PROJECT_ROOT | **Medio** (l.230 duplica `\`; con `\` de Windows el escape cambia) |
| 16 | 231 | `cwd: 'D:/HidroFlow/07_TOOLBOX'` | Directorio de trabajo de `execSync` (M08/M11) | PROJECT_ROOT | Bajo |
| 17 | 234 | `cwd: 'D:/HidroFlow/07_TOOLBOX'` | Directorio de trabajo del builder | PROJECT_ROOT | Bajo |
| 18 | 252 | `…/02_PROYECTOS/${otId}/${otId}.hfproj` | `/api/expediente/generar`: actualiza el proyecto | PROJECT_ROOT | Bajo |
| 19 | 285 | `D:/HidroFlow/07_TOOLBOX/${outRel}` | `POST /api/geo/caracterizar`: carpeta de salida | PROJECT_ROOT | Bajo |
| 20 | 290 | `D:/HidroFlow/07_TOOLBOX/${normalizarOut(...)}` | ídem (caso activo) | PROJECT_ROOT | Bajo |
| 21 | 292 | `D:/HidroFlow/07_TOOLBOX/salida_${otId}/hf_geo` | ídem (con otId) | PROJECT_ROOT | Bajo |
| 22 | 293 | `D:/HidroFlow/07_TOOLBOX/salida_caso_ejecutar_${ts}/hf_geo` | ídem (temporal) | PROJECT_ROOT | Bajo |
| 23 | 295 | `D:/HidroFlow/01_DEM_HIDRO/00_BASE/ALOS_PALSAR_12_5m_full.tif` | `/api/geo/caracterizar`: DEM fijo | DATA_ROOT | **Alto** (si apunta a otro DEM, cambian cuenca y caudales) |
| 24 | 357 | `D:/HidroFlow/01_APP/HIDROFLOW/public/geojson` | `/api/geo/caracterizar`: copia GeoJSON a la carpeta web | PROJECT_ROOT | Medio (escribe archivos versionados de la app) |
| 25 | 375 | `C:\Users\User\anaconda3\python.exe` | Reproyección del cauce con pyproj | HIDROFLOW_PYTHON | **Alto** |
| 26 | 410 | `…/02_PROYECTOS/${otId}/${otId}.hfproj` | `/api/geo/caracterizar`: actualiza el proyecto | PROJECT_ROOT | Bajo |
| 27 | 470 | `mdt \|\| 'D:/HidroFlow/01_DEM_HIDRO/00_BASE/ALOS_PALSAR_12_5m_full.tif'` | `POST /api/caso/ejecutar`: DEM por defecto | DATA_ROOT | **Alto** |
| 28 | 495 | comentario `(D:/HidroFlow/07_TOOLBOX)` | Solo comentario | — | Nulo |
| 29 | 498 | `path.resolve('D:/HidroFlow/07_TOOLBOX')` | `/api/caso/ejecutar`: base para resolver `out` | PROJECT_ROOT | Bajo |
| 30 | 578 | `C:\Users\User\anaconda3\python.exe` | `/api/caso/ejecutar`: **intérprete del motor completo** | HIDROFLOW_PYTHON | **Alto** |
| 31 | 579 | `D:/HidroFlow/07_TOOLBOX/hidroflow_cli.py` | `/api/caso/ejecutar`: orquestador | PROJECT_ROOT | Bajo |
| 32 | 599 | `cwd: 'D:/HidroFlow/07_TOOLBOX'` | `/api/caso/ejecutar`: directorio de trabajo | PROJECT_ROOT | Bajo |
| 33 | 678 | `path.resolve('D:/HidroFlow/07_TOOLBOX')` | `GET /api/caso/snap`: base de la **comprobación anti-salto de directorio** (`startsWith(base + path.sep)`) | PROJECT_ROOT | **Medio** |
| 34 | 687 | `C:\Users\User\anaconda3\python.exe` | `/api/caso/snap`: intérprete | HIDROFLOW_PYTHON | Alto |
| 35 | 688 | `D:/HidroFlow/07_TOOLBOX/_snap_tmp.py` | Script temporal generado | PROJECT_ROOT | Bajo |
| 36 | 720 | `cwd: 'D:/HidroFlow/07_TOOLBOX'` | cwd | PROJECT_ROOT | Bajo |
| 37 | 735 | `path.resolve('D:/HidroFlow/07_TOOLBOX')` | `GET /api/red`: base de comprobación | PROJECT_ROOT | Medio |
| 38 | 740 | `C:\Users\User\anaconda3\python.exe` | `/api/red`: intérprete | HIDROFLOW_PYTHON | Alto |
| 39 | 741 | `D:/HidroFlow/07_TOOLBOX/_red_tmp.py` | Script temporal generado | PROJECT_ROOT | Bajo |
| 40 | 748 | `D:/HidroFlow/01_DEM_HIDRO/04_STREAMS_VECTOR/streams_urban_1000_medellin.gpkg` | `/api/red`: red de drenaje de referencia | DATA_ROOT | Medio (visualización; no entra al cálculo de Q) |
| 41 | 927 | `cwd: 'D:/HidroFlow/07_TOOLBOX'` | cwd | PROJECT_ROOT | Bajo |
| 42 | 943 | `path.resolve('D:/HidroFlow/07_TOOLBOX')` | `GET /api/red/eps`: base de comprobación | PROJECT_ROOT | Medio |
| 43 | 961 | `C:\Users\User\anaconda3\python.exe` | `/api/red/eps`: intérprete | HIDROFLOW_PYTHON | Alto |
| 44 | 962 | `D:/HidroFlow/07_TOOLBOX/_red_eps_tmp.py` | Script temporal generado | PROJECT_ROOT | Bajo |
| 45 | 974 | `sys.path.insert(0, r'D:/HidroFlow/07_TOOLBOX')` | Dentro del Python **generado** (importa `hf_geo.wbt_runner`) | PROJECT_ROOT | **Medio** |
| 46 | 1026 | `cwd: 'D:/HidroFlow/07_TOOLBOX'` | cwd | PROJECT_ROOT | Bajo |
| 47 | 1044 | `path.resolve('D:/HidroFlow/07_TOOLBOX')` | `GET /api/red/eps/nombres`: base de comprobación | PROJECT_ROOT | Medio |
| 48 | 1049 | `D:/HidroFlow/01_DEM_HIDRO/00_BASE/red_hidrica_aaron.gdb` | `/api/red/eps/nombres`: nombres de quebradas | DATA_ROOT | Medio (solo nombres) |
| 49 | 1054 | `C:\Users\User\anaconda3\python.exe` | intérprete | HIDROFLOW_PYTHON | Alto |
| 50 | 1055 | `D:/HidroFlow/07_TOOLBOX/_red_nombres_tmp.py` | Script temporal generado | PROJECT_ROOT | Bajo |
| 51 | 1102 | `cwd: 'D:/HidroFlow/07_TOOLBOX'` | cwd | PROJECT_ROOT | Bajo |
| 52 | 1117 | `path.resolve('D:/HidroFlow/07_TOOLBOX')` | `GET /api/artefacto`: base de comprobación | PROJECT_ROOT | Medio |
| 53 | 1132 | `C:\Users\User\anaconda3\python.exe` | `/api/artefacto`: reproyección a 4326 | HIDROFLOW_PYTHON | Alto |
| 54 | 1133 | `D:/HidroFlow/07_TOOLBOX/_geojson_norm_tmp.py` | Script temporal generado | PROJECT_ROOT | Bajo |
| 55 | 1172 | `path.resolve('D:/HidroFlow/07_TOOLBOX')` | `POST /api/caso/adoptar`: base | PROJECT_ROOT | Medio |
| 56 | 1184 | `C:\Users\User\anaconda3\python.exe` | `/api/caso/adoptar`: intérprete | HIDROFLOW_PYTHON | Alto |
| 57 | 1185 | `D:/HidroFlow/07_TOOLBOX/_adoptar_proy_tmp.py` | Script temporal generado | PROJECT_ROOT | Bajo |
| 58 | 1233 | `C:\Users\User\anaconda3\python.exe` | `/api/caso/adoptar`: intérprete (punto de salida adoptado → EPSG:32618) | HIDROFLOW_PYTHON | **Alto** (el punto de salida adoptado cambia la cuenca) |
| 59 | 1234 | `D:/HidroFlow/07_TOOLBOX/_adoptar_tmp.py` | Script temporal generado | PROJECT_ROOT | Bajo |

### 1.2 `01_APP/HIDROFLOW/proxy/hf_geo_bridge.cjs`

| # | Línea | Ruta | Uso | Raíz | Riesgo |
|---|---|---|---|---|---|
| 60 | 17 | `C:\Users\User\anaconda3\python.exe` | `PYTHON_EXE` para `delimitarCuencaSync` (`/api/geo/caracterizar`) | HIDROFLOW_PYTHON | **Alto** |

Nota: en l.16, `HF_GEO_DIR = path.resolve(__dirname, '..','..','..','07_TOOLBOX','hf_geo')` **ya es relativa** al archivo; es el patrón que debe imitarse.

### 1.3 `07_TOOLBOX/hidroflow_cli.py`

| # | Línea | Ruta | Uso | Raíz | Riesgo |
|---|---|---|---|---|---|
| 61 | 39 | `D:\HF_EVIDENCE\exec_<ts>` | `_run()`: evidencia si hay timeout | EVIDENCE_ROOT | Medio (sin unidad `D:`, `mkdir` falla y aborta la fase) |
| 62 | 104 | ídem | `_run()`: evidencia si hay `FileNotFoundError` | EVIDENCE_ROOT | Medio |
| 63 | 173 | ídem | `_run()`: evidencia en ejecución normal | EVIDENCE_ROOT | Medio (**hoy rompe el CLI en máquinas sin `D:`**) |

Nota: `PROJECT_ROOT = Path(__file__).resolve().parent.parent` (l.~18) **ya es portable**; el resto de rutas del CLI derivan de ella.

### 1.4 `07_TOOLBOX/hf_geo/wbt_runner.py`

| # | Línea | Ruta | Uso | Raíz | Riesgo |
|---|---|---|---|---|---|
| 64 | 7 (+8) | `C:\Users\User\OneDrive\Documentos` → `…\WBT\whitebox_tools` | Primera opción para el binario WhiteboxTools | WBT_DIR | **Alto si se cambia la prioridad**: hoy esa ruta no existe y se usa el binario del paquete `whitebox` (v2.4.0). Si la migración apuntara a otro binario, podrían cambiar los resultados del relleno, D8 y acumulación. |

---

## 2. Hallazgos relacionados (no son rutas fijas, pero afectan la portabilidad)

| Hallazgo | Ubicación | Comentario |
|---|---|---|
| Separadores mixtos `/` y `\` | express l.20, 498, 678… | Hoy `path.resolve('D:/…')` devuelve `D:\…`; las comprobaciones `startsWith(base + path.sep)` dependen de esa normalización. Hay que conservar `path.resolve`. |
| El cliente decide rutas | express l.175-176 (`req.body.out`, sin comprobar), l.500 (`out` absoluto aceptado), l.470 (`mdt` del cliente) | Fuera del alcance de R2 (es seguridad, no portabilidad), pero el cambio de raíz no debe ampliar lo que se permite. |
| URL fija `http://localhost:4000` | `src/` (5 apariciones en 4 archivos) | No es una ruta de archivo; es configuración de la UI (posible `VITE_API_BASE`). Fuera del motor. |
| Mecanismo de configuración existente | `02_CORE/config/hidroflow_paths.json`, `hidroflow_config.py` (con `D:\HIDROFLOW` fijo), `.hidroflow.local.example.json` (`hf_root`) | El motor no los usa. `.hidroflow.local.example.json` ya define una clave `hf_root` y su archivo local ya está en `.gitignore`. |
| `caso_activo.json` versionado | `02_CORE/config/caso_activo.json` | Es estado y se escribe en tiempo de ejecución. |

---

## 3. Propuesta de raíces

| Variable | Significado | Resolución (en orden) | Valor efectivo hoy en este equipo |
|---|---|---|---|
| `PROJECT_ROOT` | Raíz del repositorio | 1) env `HIDROFLOW_ROOT` → 2) `hf_root` de `.hidroflow.local.json` → 3) **derivada del archivo**: Node `path.resolve(__dirname,'..','..','..')` (proxy); Python `Path(__file__).resolve().parents[1]` (07_TOOLBOX) | `D:\HidroFlow` |
| `DATA_ROOT` | Insumos pesados no versionados (DEM, GPKG, GDB) | 1) env `HIDROFLOW_DATA_ROOT` → 2) `PROJECT_ROOT/01_DEM_HIDRO` | `D:\HidroFlow\01_DEM_HIDRO` |
| `EVIDENCE_ROOT` | Evidencia de ejecución (`exec_<ts>`) | 1) env `HIDROFLOW_EVIDENCE_ROOT` → 2) `PROJECT_ROOT/10_LOGS/HF_EVIDENCE` (ya ignorado por `.gitignore`) | **Cambia** de `D:\HF_EVIDENCE` a `D:\HidroFlow\10_LOGS\HF_EVIDENCE`, salvo que se defina la variable con el valor anterior |

Complementarias (sin ellas no desaparecen todas las rutas fijas):

| Variable | Resolución | Valor efectivo hoy |
|---|---|---|
| `HIDROFLOW_PYTHON` | 1) env `HIDROFLOW_PYTHON` → 2) `python` del `PATH` | Para no cambiar resultados en este equipo: definirla como `C:\Users\User\anaconda3\python.exe` |
| `WBT_DIR` | 1) env `HIDROFLOW_WBT_DIR` → 2) `PATH` → 3) binario del paquete `whitebox` (orden actual, sin la ruta de OneDrive) | Binario del paquete (v2.4.0), igual que hoy |

Derivadas, no configurables: `TOOLBOX = PROJECT_ROOT/07_TOOLBOX`, `CONFIG_DIR = PROJECT_ROOT/02_CORE/config`, `PROYECTOS_DIR = PROJECT_ROOT/02_PROYECTOS`, `PUBLIC_GEOJSON = PROJECT_ROOT/01_APP/HIDROFLOW/public/geojson`, `DEM_DEFAULT = DATA_ROOT/00_BASE/ALOS_PALSAR_12_5m_full.tif`.

---

## 4. Plan de migración mínimo (propuesto, no ejecutado)

Principio: **reemplazo mecánico** de los textos fijos por las raíces; ninguna línea de cálculo cambia. En este equipo cada ruta debe resolver **exactamente** al mismo archivo que hoy.

| Paso | Cambio | Archivos | Líneas afectadas |
|---|---|---|---|
| M0 | **Línea base antes de tocar nada**: ejecutar `hidroflow_cli.py run` con el DEM ALOS y la coordenada de `caso_real_001`; guardar `parametros.json` y `ContratoCuenca.json` como referencia | — | — |
| M1 | Bloque de raíces al inicio del archivo (`PROJECT_ROOT`, `DATA_ROOT`, `TOOLBOX`, `PYTHON_EXE`) y sustitución de las 59 rutas | `express-server.js` | 1-59 de §1.1 |
| M2 | `PYTHON_EXE = process.env.HIDROFLOW_PYTHON \|\| 'python'` | `hf_geo_bridge.cjs` | 60 |
| M3 | `EVIDENCE_ROOT` desde env o `PROJECT_ROOT/10_LOGS/HF_EVIDENCE`; las 3 apariciones a una sola función | `hidroflow_cli.py` | 61-63 |
| M4 | Quitar la ruta de OneDrive; `HIDROFLOW_WBT_DIR` opcional, conservando el respaldo actual | `wbt_runner.py` | 64 |
| M5 | Documentar las variables en `.hidroflow.local.example.json` y en `COMPROBACION_REPRODUCIBILIDAD.md` | docs | — |
| M6 | **Verificación de equivalencia**: repetir M0 con `HIDROFLOW_PYTHON` apuntando al Anaconda actual; comparar `ContratoCuenca.json` (Qp, Tp, Vol para los 6 Tr; ignorando `fecha` y `entrada_hf_geo`) y `parametros.json`: deben ser **idénticos**. Probar `GET /api/caso/activo`, `/api/artefacto` y `/api/caso/snap` contra una salida existente | — | — |
| M7 | Comprobar que no quedan rutas: la búsqueda de §0 debe dar 0 coincidencias (salvo comentarios) | — | — |

Orden recomendado de commits: (1) M3+M4 (Python, más simple de verificar con el CLI), (2) M1+M2 (proxy), (3) M5 (docs). Un commit por bloque.

### Riesgos del plan y mitigación

| Riesgo | Mitigación |
|---|---|
| Cambiar de intérprete Python cambia versiones de librerías y, con ellas, los resultados | `HIDROFLOW_PYTHON` definido explícitamente en este equipo; comparación de M6 |
| Escape de `\` en el Python generado (l.224, 974) | Pasar la raíz con `/` (`.replace(/\\/g,'/')`) o como `sys.argv`; verificar los endpoints de M6 |
| Las comprobaciones `startsWith` fallan si la raíz no está normalizada | Calcular siempre con `path.resolve(...)` |
| `EVIDENCE_ROOT` cambia de ubicación | Ir con el valor por defecto nuevo, o definir `HIDROFLOW_EVIDENCE_ROOT=D:\HF_EVIDENCE` para mantener la anterior (decisión del usuario) |
| Arrancar el proxy desde otra carpeta | La raíz se deriva de `__dirname`, no del directorio actual |
