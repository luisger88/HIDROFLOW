# R2 · M7 — Auditoría final de rutas absolutas

2026-12-06 · Rama `ot-hf-r0-preservacion-motor` · **Solo auditoría: ningún código modificado.**

## 1. Commit auditado

| Dato | Valor |
|---|---|
| `docs/reproducibilidad/R2_M7/commit_auditado.txt` | `8a73d9f` |
| `git rev-parse HEAD` al auditar | `8a73d9f9bd64936a77dab803f99d6e181da229bd` (coincide) |
| Rama (`git branch --show-current`) | `ot-hf-r0-preservacion-motor` |
| Alcance | archivos **versionados** en `8a73d9f` (`git grep` sobre el commit, no sobre el disco) |

## 2. Comandos exactos

PowerShell 7.6, en `D:\HidroFlow-R0`, con `$sha = '8a73d9f'`.

Insumos entregados (generados por el usuario, citados tal cual):

```powershell
git grep -n -I -i -F -e 'C:\Users\' -e 'D:\HidroFlow' -e 'D:\HF_EVIDENCE' -e 'OneDrive' -e 'anaconda3' -e 'D:\HIDROFLOW' $sha -- . | Out-File -Encoding utf8 "docs\reproducibilidad\R2_M7\grep_patrones_conocidos.txt"   # → 6059 líneas
git grep -n -I -E '[A-Za-z]:[\\/][^ "]' $sha -- . | Out-File -Encoding utf8 "docs\reproducibilidad\R2_M7\grep_unidad_generico.txt"   # → 6987 líneas
```

Generado en esta auditoría (patrón del inventario R2, §0 de `R2_INVENTARIO_RUTAS.md`, que excluye una letra precedida de otra letra: `https:`, `file:`, `Salida:`):

```powershell
git grep -n -I -P '(?<![A-Za-z])[A-Za-z]:[\\/]' $sha -- . | Out-File -Encoding utf8 "docs\reproducibilidad\R2_M7\grep_unidad_sin_urls.txt"   # → 6487 líneas
```

En lo sucesivo: **C** = `grep_patrones_conocidos.txt`, **G** = `grep_unidad_generico.txt`, **S** = `grep_unidad_sin_urls.txt`.

Comandos de apoyo (todos sobre `8a73d9f`):

```powershell
# Definición del motor (§3)
git grep -n -E "^(from|import) |_run\(|cmd_|\.cjs|\.py'|BUILDER|pdf_builder|node" 8a73d9f -- 07_TOOLBOX/hidroflow_cli.py
git grep -n -E "require\(|import\(|enginePath *=" 8a73d9f -- 01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs
git grep -n -E "app\.(get|post)\(|hidroflow_cli|geo\.delimitar|HF_EXPEDIENTE_BUILDER|hf_hydro_cli" 8a73d9f -- 01_APP/HIDROFLOW/proxy/express-server.js
git ls-tree -r --name-only 8a73d9f -- 07_TOOLBOX/hf_geo
# Quién usa la configuración heredada (§4, regla 3)
git grep -n -I -E "hidroflow_config|hidroflow_paths" 8a73d9f -- . ':(exclude)*.md' ':(exclude)*.txt'
# Quién invoca cada herramienta heredada: por cada nombre de script
git grep -l -I -F <nombre> 8a73d9f -- '*.py' '*.js' '*.cjs' '*.mjs' '*.ps1' '*.bat' '*.json' ':(exclude)07_TOOLBOX/codemap/**'
# Rutas absolutas no Windows en el motor (Unix, ~, UNC): ambas sin resultados (exit 1)
git grep -n -I -E "[\"'\`](/(home|usr|mnt|tmp|opt|Users|var)/|~/)" 8a73d9f -- <archivos del motor>
git grep -n -I -F -e '\\server' -e "r'\\" -e 'r"\\' 8a73d9f -- <archivos del motor>
```

La agrupación y la clasificación se hacen con dos scripts guardados junto a los insumos (ver §4, "Regeneración"). `m7_parse.py` lee C, G y S, quita el prefijo `8a73d9f:` y decodifica las rutas entrecomilladas de `core.quotePath` (p. ej. `"…/PR\303\201CTICA-…"` → `PRÁCTICA`). `m7_report.py` aplica las reglas de §4 y genera las tablas de §5-§7.

**Nota para auditorías futuras:** hay que excluir `docs/reproducibilidad/R2_M7/` con el pathspec `':(exclude)docs/reproducibilidad/R2_M7/**'`. Esa carpeta contiene los propios resultados de los grep (y los scripts que citan los patrones); si se incluye, cada nueva búsqueda vuelve a encontrar miles de coincidencias de esta auditoría. Por ejemplo:

```powershell
git grep -n -I -P '(?<![A-Za-z])[A-Za-z]:[\\/]' <sha> -- . ':(exclude)docs/reproducibilidad/R2_M7/**'
```

## 3. Definición de "el motor"

El motor es el flujo **coordenada → Q**: delimitación de la cuenca (FASE 1, HF-GEO), cálculo hidrológico (FASE 2, HF-HYDRO) y expediente (FASE 3), lanzado por el CLI o por el proxy.

| Archivo (en `8a73d9f`) | Papel | Evidencia |
|---|---|---|
| `07_TOOLBOX/hidroflow_cli.py` | Orquestador `run` (FASE 1 → 2 → 3) | l.292-299 `cmd_geo`; l.377-389 `cmd_hydro`; l.396-402 `cmd_exp`; l.347-348 importa `producir_lcp_div` |
| `07_TOOLBOX/hf_geo/*.py` (22 archivos: `cli.py`, `pipeline.py`, `mod_01…mod_12`, `cap_geo.py`, `io_*.py`, `parametros_gobernado.py`, `producir_lcp_div.py`, `verificar.py`, `wbt_runner.py`, `__init__.py`) | FASE 1: relleno, D8, acumulación, cuenca, cauce, morfometría, Lcp_div | `hidroflow_cli.py:299` (`cwd=HF_GEO_DIR.parent`); `hf_geo_bridge.cjs:94` (`-m hf_geo.cli delimitar`) |
| `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs` | FASE 2: Tc, CN, hidrogramas, Q | `hidroflow_cli.py:23` (`HF_HYDRO_CLI`), l.377-389 |
| `01_APP/HIDROFLOW/src/services/hidroEngine.js` | Motor hidrológico que carga la FASE 2 | `hf_hydro_cli.cjs:171-172` (`import('file://' + enginePath)`) |
| `07_TOOLBOX/HF_EXPEDIENTE_BUILDER_V1.py` | FASE 3: expediente | `hidroflow_cli.py:24`, l.396-402; `express-server.js:197` |
| `07_TOOLBOX/pdf_builder.py` | FASE 3 opcional (`--pdf`, subcomando `pdf`) | `hidroflow_cli.py:435`, l.475 |
| `01_APP/HIDROFLOW/proxy/hf_geo_bridge.cjs` | Puente Node → HF-GEO; resuelve `PYTHON_EXE` para todo el proxy | `express-server.js:11` (`require`), l.309 (`delimitarCuencaSync`) |
| `01_APP/HIDROFLOW/proxy/express-server.js` | Proxy: `POST /api/caso/ejecutar` (l.436, invoca `hidroflow_cli.py`, l.591), `POST /api/geo/caracterizar` (l.277, invoca el puente, l.309), `POST /api/expediente/generar` (l.178, invoca el builder, l.197) y los endpoints auxiliares que leen salidas del motor o usan `PYTHON_EXE`, `PROJECT_ROOT` o `DATA_ROOT` (`/api/caso/snap` l.686, `/api/red` l.742, `/api/red/eps` l.949, `/api/red/eps/nombres` l.1050, `/api/artefacto` l.1124, `/api/caso/adoptar` l.1182, `/api/proyecto/activo` l.58/102, `/api/caso/activo` l.1277) | Se audita el archivo completo |

`hidroEngine.js` y `pdf_builder.py` no tienen ninguna coincidencia en C, G ni S. No forman parte del motor: `02_CORE/**`, `03_MODULOS/**` (flujo arcpy/ArcGIS Pro), `01_APP/HIDROFLOW/scripts/*.js` (scripts `npm` de gobierno de proyecto), `07_TOOLBOX/powershell/*.ps1`, `07_TOOLBOX/validaciones/*.mjs`, `07_TOOLBOX/codemap/**` ni la UI de `src/` (fuera de `hidroEngine.js`).

## 4. Reglas de clasificación

Categorías: **ACTIVO** (ruta absoluta que el motor usa al ejecutarse sin pasar por una variable) · **COMPATIBILIDAD** (ruta absoluta usada como default del motor cuando falta una variable) · **HERRAMIENTA HEREDADA** (código fuera del motor con rutas absolutas) · **DOCUMENTACIÓN** · **EVIDENCIA HISTÓRICA** · **EJEMPLO** · **FALSO POSITIVO**.

1. **Línea por línea**: todo código y configuración (`.py .js .cjs .mjs .jsx .ts .bat .ps1 .json .yml .hfproj` y los archivos sin extensión `.cursorrules` y `.gitignore`). Hay 865 líneas distintas en la unión de C, G y S.
   - **FALSO POSITIVO** si, tras quitar las URL (`[A-Za-z][A-Za-z0-9+.-]*://\S*`), no queda ningún candidato a ruta (`(?<![A-Za-z])[A-Za-z]:(\\\\?|/)[A-Za-z0-9_$%{.~]`). Esto cubre URLs, `\n` y `\s` en cadenas y regex, y literales con escape JSON (`{v:\"…`). Se revisaron a mano todas las líneas de código que esta regla marca como falso positivo fuera de `package-lock.json` y `codemap/out` (47 líneas): son URLs, `Salida:\n`, `Estado:\s*` o `file://`.
   - `package-lock.json`: se verificó que sus 321 coincidencias contienen una URL del registro npm, así que se agrupan.
   - `07_TOOLBOX/codemap/out/*.json`: **no** todas son URLs. Se revisaron línea por línea: 4 líneas de `references.json` (260772, 261139, 261797, 261808) contienen rutas reales `D:/HidroFlow/…` copiadas de `scripts/*.js` y van como EVIDENCIA HISTÓRICA (índice generado que nadie ejecuta). Las 386 restantes son falsos positivos y se agrupan en §6.1 con todos sus números de línea.
   - Un candidato a ruta en un archivo del motor sería ACTIVO o COMPATIBILIDAD según el código. **No apareció ninguno.**
2. **Archivos fuera del motor con rutas reales** → HERRAMIENTA HEREDADA, indicando quién los invoca (git grep del nombre del script en código y configuración).
3. `02_CORE/config/hidroflow_config.py` y `hidroflow_paths.json`: los usan `02_CORE/agentes|agents/agent_configuracion_hidroflow.py:13`, `02_CORE/config/validar_hidroflow_config.py:8` (invocado por `Run_HidroFlow.bat:64`) y los generadores `crear_agentes_hidroflow.py`. **Ningún archivo del motor los usa** → HERRAMIENTA HEREDADA.
4. **Por archivo**: `.md .txt .csv .html .log .geojson .svg`.
   - EVIDENCIA HISTÓRICA: bitácoras, inventarios y salidas de `00_ADMIN/bitacora/`, `00_ADMIN/inventarios/`, `11_AUDITORIA_PRUEBAS/`, `…/evidencias/` y cualquier `.txt/.log/.csv` excepto `requirements.txt`. También los JSON de evidencia: `00_ADMIN/bitacora/HF-PROD-006C/evidencia_hfproj_restaurado_v2.json` y `docs/reproducibilidad/R2_M0/parametros_referencia_M0.json`.
   - DOCUMENTACIÓN: el resto (`README.md`, `docs/`, `00_ADMIN/arquitectura`, `00_ADMIN/documentacion`, `.md` de `02_CORE` y `03_MODULOS`, `requirements.txt`), además de los comentarios de `.cursorrules`, `.gitignore` y `environment.yml`.
   - El motor no lee ninguno de estos archivos: el builder y el CLI solo abren JSON del caso (`HF_EXPEDIENTE_BUILDER_V1.py:12,16`) y escriben su evidencia.
5. **EJEMPLO**: no hay coincidencias en plantillas ni en archivos de ejemplo. `.hidroflow.local.example.json` no aparece en C, G ni S.

**Regeneración de las tablas.** Scripts:
- `docs/reproducibilidad/R2_M7/m7_parse.py`: lee los tres `.txt` de su propia carpeta y escribe un JSON intermedio.
- `docs/reproducibilidad/R2_M7/m7_report.py`: aplica las reglas 1-5 y escribe §5 (cuadre), §6 (código, línea por línea) y §7 (por archivo).

`m7_report.py` es copia literal del script usado en esta auditoría. `m7_parse.py` solo cambia `BASE`, que antes era la ruta absoluta del worktree y ahora es la carpeta del propio script.

Comando exacto (PowerShell 7.6, en `D:\HidroFlow-R0`; cualquier carpeta temporal sirve como salida):

```powershell
python -I docs/reproducibilidad/R2_M7/m7_parse.py "$env:TEMP\m7_rows.json"
python -I docs/reproducibilidad/R2_M7/m7_report.py "$env:TEMP\m7_rows.json" "$env:TEMP\m7_tablas.md"
```

`m7_report.py` imprime en consola `cuadra: True` y el conteo por categoría de cada grep. `m7_tablas.md` debe coincidir línea por línea con §5-§7 de este informe. Se verificó el 2026-12-06 desde la ruta versionada: 0 diferencias en 331 líneas; C 6059, G 6987 y S 6487.

## 5. Cuadre por búsqueda

### `grep_patrones_conocidos.txt` (C) — 6059 líneas, 81 archivos

| Categoría | Líneas | Archivos |
|---|---:|---:|
| ACTIVO | 0 | 0 |
| COMPATIBILIDAD | 0 | 0 |
| HERRAMIENTA HEREDADA | 52 | 25 |
| DOCUMENTACIÓN | 78 | 16 |
| EVIDENCIA HISTÓRICA | 5929 | 40 |
| EJEMPLO | 0 | 0 |
| FALSO POSITIVO | 0 | 0 |
| **Suma** | **6059** | — |

Comprobación: suma por categoría = 6059; suma por archivo = 6059; total del archivo = 6059 → **cuadra**.

### `grep_unidad_generico.txt` (G) — 6987 líneas, 172 archivos

| Categoría | Líneas | Archivos |
|---|---:|---:|
| ACTIVO | 0 | 0 |
| COMPATIBILIDAD | 0 | 0 |
| HERRAMIENTA HEREDADA | 100 | 47 |
| DOCUMENTACIÓN | 142 | 20 |
| EVIDENCIA HISTÓRICA | 6200 | 83 |
| EJEMPLO | 0 | 0 |
| FALSO POSITIVO | 545 | 30 |
| **Suma** | **6987** | — |

Comprobación: suma por categoría = 6987; suma por archivo = 6987; total del archivo = 6987 → **cuadra**.

### `grep_unidad_sin_urls.txt` (S) — 6487 líneas, 120 archivos

| Categoría | Líneas | Archivos |
|---|---:|---:|
| ACTIVO | 0 | 0 |
| COMPATIBILIDAD | 0 | 0 |
| HERRAMIENTA HEREDADA | 100 | 47 |
| DOCUMENTACIÓN | 140 | 20 |
| EVIDENCIA HISTÓRICA | 6036 | 52 |
| EJEMPLO | 0 | 0 |
| FALSO POSITIVO | 211 | 2 |
| **Suma** | **6487** | — |

Comprobación: suma por categoría = 6487; suma por archivo = 6487; total del archivo = 6487 → **cuadra**.

### Diferencia entre G y S (falso positivo agregado)

- Líneas en G y no en S: **709**. En todas, la "letra de unidad" va precedida de otra letra, que S excluye con `(?<![A-Za-z])`: esquemas de URL (`https://`, `http://`, `file://`; 587 líneas) y finales de palabra seguidos de escape (`Salida:\n`, `Estado:\s`, `122` líneas). Ninguna es una ruta de unidad.
- Categorías de esas 709 líneas en este informe: FALSO POSITIVO 543, EVIDENCIA HISTÓRICA 164, DOCUMENTACIÓN 2. Las que caen en DOCUMENTACIÓN / EVIDENCIA HISTÓRICA pertenecen a archivos clasificados por archivo (§4) y son URLs dentro de ellos.
- Líneas en S y no en G: **209**, todas en `07_TOOLBOX/codemap/out/*.json`: literales de objeto con escape JSON (`{v:\"SCS\"…`, `l:\"Compuesto\"`), donde a `x:\` le sigue una comilla, que G excluye con `[^ "]`. Categorías: FALSO POSITIVO 209.

## 6. Tabla completa: código y configuración (línea por línea)

Unión de C, G y S. Columna "Grep": en qué búsqueda aparece la línea. Texto recortado a 110 caracteres.

| Archivo:línea | Texto | Grep | Categoría | Justificación |
|---|---|---|---|---|
| `.cursorrules:14` | `- **Prohibido** usar rutas absolutas hardcodeadas ('C:\...', '/home/...', 'D:\...').` | GS | DOCUMENTACIÓN | comentario o regla de estilo; no se ejecuta |
| `.gitignore:3` | `# Ruta raíz: D:\HidroFlow` | CGS | DOCUMENTACIÓN | comentario o regla de estilo; no se ejecuta |
| `00_ADMIN/arquitectura/registrar_roadmap_opengeo.py:5` | `roadmap = Path(r"D:\HIDROFLOW\00_ADMIN\arquitectura\ROADMAP_OPERATIVIDAD_ARCPY_OPENGEO.md")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `00_ADMIN/arquitectura/registrar_roadmap_opengeo.py:19` | `D:\\HIDROFLOW\\03_MODULOS\\M01_Geomorfologia\\scripts\\HFGeomorfologia_Modulo1_Run_v1.py` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `00_ADMIN/arquitectura/registrar_roadmap_opengeo.py:23` | `C:\\Program Files\\ArcGIS\\Pro\\bin\\Python\\envs\\arcgispro-py3\\python.exe` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `00_ADMIN/bitacora/HF-PROD-006C/evidencia_hfproj_restaurado_v2.json:2` | `"archivo": "D:/HidroFlow/02_PROYECTOS/OT-HF-003/OT-HF-003.hfproj",` | GS | EVIDENCIA HISTÓRICA | artefacto JSON registrado como evidencia; el motor no lo lee |
| `01_APP/HIDROFLOW/proxy/express-server.js:1365` | `app.listen(PORT, ()=>console.log('SIATA proxy on http://localhost:${PORT}'))` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/proxy/hf_geo_bridge.cjs:113` | `throw new Error('HF-GEO no genero parametros.json\nSalida:\n${stdout}');` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:172` | `const engine = await import('file://' + enginePath);` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/scripts/export-project.js:25` | `const carpeta = "D:/HidroFlow/02_PROYECTOS";` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: npm run project:export (package.json:15); no lo usa el motor |
| `01_APP/HIDROFLOW/scripts/gov-init.js:80` | `"D:/HidroFlow/00_ADMIN/bitacora";` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: npm run governance:init (package.json:11); no lo usa el motor |
| `01_APP/HIDROFLOW/scripts/gov-init.js:107` | `D:\\HidroFlow\\00_ADMIN\\HF-ARQ-00012\\${otId}` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: npm run governance:init (package.json:11); no lo usa el motor |
| `01_APP/HIDROFLOW/scripts/project-open.js:13` | `'D:/HidroFlow/02_PROYECTOS/${otId}/${otId}.hfproj';` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: npm run project:open (package.json:13); no lo usa el motor |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:386` | `const XLSX = await import("https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js").catch(()=>nul…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:458` | `import("https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"),` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:459` | `import("https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"),` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:1759` | `/* @vite-ignore */ "https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:3454` | `const r=await fetch("https://repopruebas.siata.gov.co/datos_siata/application/index.php/estaciones/getEstacion…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:3497` | `<div style={{fontSize:11,fontWeight:700,color:C.accent3,fontFamily:mono}}>https://repopruebas.siata.gov.co/</d…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:3835` | `fetch("http://localhost:4000/api/proyecto/activo")` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:4384` | `<style>{'@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700;800&family=D…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/HidroFlow.jsx:4424` | `const r = await fetch("http://localhost:4000/api/proyecto/activo", {` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/components/ComparadorMultiMetodo.jsx:2943` | `"http://localhost:4000/api/proyecto/activo",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/components/hfExpediente/InfluenceStationsWindow.jsx:117` | `{row("URL esperada", "http://localhost:4000")}` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/dominio/calcHietograma.ts:14` | `// Validación coherente con la idea de “Control/Δt” (HMS avisa cuando el intervalo no es adecuado) [1](https:/…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/dominio/calcHietograma.ts:21` | `case "EPM_Q1":  return EPM_Q1_CUM;  // Curva oficial (GT‑AS‑004, Tabla 4) [1](https://areametro-my.sharepoint.…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/dominio/calcHietograma.ts:106` | `// Nota HMS: SCS‑UH suele usar lag≈0.6·Tc; aquí solo mostramos sustitución IDF/ponderado. [1](https://areametr…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/src/services/documentos/adaptarExpedienteDocumental.js:56` | `.replace(/^estado técnico del expediente:\s*/i, "")` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `01_APP/HIDROFLOW/src/services/gobierno/derivarContratoCuenca.js:198` | `contrato.persistencia.endpoint = "http://localhost:4000/api/proyecto/activo";` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `01_APP/HIDROFLOW/vite.config.js:6` | `server: { proxy: { '/api': { target: 'http://localhost:4000', changeOrigin: true, secure: false } } }` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `02_CORE/agentes/agent_configuracion_hidroflow.py:10` | `CONFIG_DIR = Path(r"D:\HIDROFLOW\02_CORE\config")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: Run_HidroFlow.bat:97 |
| `02_CORE/agentes/crear_agentes_hidroflow.py:5` | `# Carpeta oficial: D:\HIDROFLOW\02_CORE\agentes` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (generador de agentes) |
| `02_CORE/agentes/crear_agentes_hidroflow.py:11` | `agentes_dir = Path(r"D:\HIDROFLOW\02_CORE\agentes")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (generador de agentes) |
| `02_CORE/agentes/crear_agentes_hidroflow.py:55` | `D:\\HIDROFLOW\\02_CORE\\agentes` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (generador de agentes) |
| `02_CORE/agentes/crear_agentes_hidroflow.py:227` | `CONFIG_DIR = Path(r"D:\\HIDROFLOW\\02_CORE\\config")` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (generador de agentes) |
| `02_CORE/agents/agent_configuracion_hidroflow.py:10` | `CONFIG_DIR = Path(r"D:\HIDROFLOW\02_CORE\config")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (copia de 02_CORE/agentes) |
| `02_CORE/agents/crear_agentes_hidroflow.py:10` | `agents_dir = Path(r"D:\HIDROFLOW\02_CORE\agents")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (generador de agentes) |
| `02_CORE/agents/crear_agentes_hidroflow.py:56` | `D:\\HIDROFLOW\\02_CORE\\agents` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (generador de agentes) |
| `02_CORE/agents/crear_agentes_hidroflow.py:225` | `CONFIG_DIR = Path(r"D:\\HIDROFLOW\\02_CORE\\config")` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie (generador de agentes) |
| `02_CORE/config/hidroflow_config.py:10` | `CONFIG_PATH = Path(r"D:\HIDROFLOW\02_CORE\config\hidroflow_paths.json")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: importado por 02_CORE/agentes|agents/agent_configuracion_hidroflow.py y 02_CORE/config/validar_hidroflow_config.py (Run_HidroFlow.bat:64); ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:5` | `"raiz_hidroflow": "D:\\HIDROFLOW",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:6` | `"repositorio_app_nuevo": "D:\\HIDROFLOW\\01_APP\\HIDROFLOW",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:7` | `"repositorio_app_original": "C:\\Users\\User\\Dev\\HIDROFLOW\\HIDROFLOW-main\\HIDROFLOW",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:8` | `"modelo_terreno_actual": "D:\\Distrito_de_Medellin\\Modelo_D_Terreno",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:9` | `"gdb_oficial_actual": "D:\\Distrito_de_Medellin\\Modelo_D_Terreno\\MDT_Terreno_Base\\MDT_Terreno_Base.gdb",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:10` | `"scripts_actuales": "D:\\Distrito_de_Medellin\\Modelo_D_Terreno\\Scripts",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:11` | `"scripts_modulo1_nuevo": "D:\\HIDROFLOW\\03_MODULOS\\M01_Geomorfologia\\scripts",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:12` | `"exportaciones_actuales_iguana": "D:\\Distrito_de_Medellin\\Modelo_D_Terreno\\Exportaciones\\Iguana",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:13` | `"exportaciones_nuevas_iguana": "D:\\HIDROFLOW\\06_EXPORTACIONES\\Iguana",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:14` | `"toolbox_actual_sugerida": "D:\\Distrito_de_Medellin\\Modelo_D_Terreno\\MDT_Terreno_Base\\HidroFlow_Tools.tbx"…` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:15` | `"toolbox_nueva_sugerida": "D:\\HIDROFLOW\\07_TOOLBOX\\HidroFlow_Tools.tbx",` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:16` | `"modulo1_run_actual": "D:\\Distrito_de_Medellin\\Modelo_D_Terreno\\Scripts\\HFGeomorfologia_Modulo1_Run_v1.py"…` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/config/hidroflow_paths.json:17` | `"modulo1_run_nuevo": "D:\\HIDROFLOW\\03_MODULOS\\M01_Geomorfologia\\scripts\\HFGeomorfologia_Modulo1_Run_v1.py…` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: leído solo por hidroflow_config.py:10; ningún archivo del motor |
| `02_CORE/run/Run_HidroFlow.bat:11` | `set HIDROFLOW_ROOT=D:\HIDROFLOW` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie lo invoca; es un generador PowerShell guardado como .bat (empieza con `@'`) |
| `02_CORE/run/Run_HidroFlow.bat:13` | `set PYTHON_ARCGIS=C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie lo invoca; es un generador PowerShell guardado como .bat (empieza con `@'`) |
| `02_CORE/run/Run_HidroFlow.bat:143` | `'@ \| Set-Content -Path "D:\HIDROFLOW\02_CORE\run\Run_HidroFlow.bat" -Encoding ASCII` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie lo invoca; es un generador PowerShell guardado como .bat (empieza con `@'`) |
| `02_CORE/run/Run_HidroFlow.bat:146` | `Write-Host "D:\HIDROFLOW\02_CORE\run\Run_HidroFlow.bat"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie lo invoca; es un generador PowerShell guardado como .bat (empieza con `@'`) |
| `02_CORE/run/Run_HidroFlow_App.bat:11` | `set "HIDROFLOW_APP=D:\HIDROFLOW\01_APP\HIDROFLOW"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie lo invoca; generador PowerShell guardado como .bat |
| `02_CORE/run/Run_HidroFlow_App.bat:72` | `'@ \| Set-Content -Path "D:\HIDROFLOW\02_CORE\run\Run_HidroFlow_App.bat" -Encoding ASCII` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie lo invoca; generador PowerShell guardado como .bat |
| `02_CORE/run/Run_HidroFlow_App.bat:75` | `Get-Item "D:\HIDROFLOW\02_CORE\run\Run_HidroFlow_App.bat" \| Select-Object FullName, Length, LastWriteTime` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: nadie lo invoca; generador PowerShell guardado como .bat |
| `02_CORE/run/fix_do_top.py:6` | `hidro = Path(r"D:\HidroFlow\01_APP\HIDROFLOW\src\HidroFlow.jsx")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_do_top.py:7` | `backup_dir = Path(r"D:\HIDROFLOW\09_LEGACY\respaldo_c\app_hidroflow")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_hidroflow_do_catalogo.py:6` | `hidro = Path(r"D:\HidroFlow\01_APP\HIDROFLOW\src\HidroFlow.jsx")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_hidroflow_do_catalogo.py:7` | `backup_dir = Path(r"D:\HIDROFLOW\09_LEGACY\respaldo_c\app_hidroflow")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_remove_do_hardcoded.py:6` | `hidro = Path(r"D:\HidroFlow\01_APP\HIDROFLOW\src\HidroFlow.jsx")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_remove_do_hardcoded.py:7` | `backup_dir = Path(r"D:\HIDROFLOW\09_LEGACY\respaldo_c\app_hidroflow")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_useState_directo_catalogo.py:6` | `hidro = Path(r"D:\HidroFlow\01_APP\HIDROFLOW\src\HidroFlow.jsx")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_useState_directo_catalogo.py:7` | `backup_dir = Path(r"D:\HIDROFLOW\09_LEGACY\respaldo_c\app_hidroflow")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_usestate_do_compressed.py:6` | `hidro = Path(r"D:\HidroFlow\01_APP\HIDROFLOW\src\HidroFlow.jsx")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_CORE/run/fix_usestate_do_compressed.py:7` | `backup_dir = Path(r"D:\HIDROFLOW\09_LEGACY\respaldo_c\app_hidroflow")` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `02_PROYECTOS/OT-HF-003/OT-HF-003.hfproj:1274` | `"endpoint": "http://localhost:4000/api/proyecto/activo",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/EjePrincipal_PC_a_Nacimiento.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/HFGeomorfologia_Modulo1_Run_v1.py:21` | `GDB = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: Run_HidroFlow.bat:17/122 con Python de ArcGIS Pro; flujo arcpy, no el motor |
| `03_MODULOS/M01_Geomorfologia/scripts/HFGeomorfologia_Modulo1_Run_v1.py:76` | `EXPORT_TABLAS = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\Exportaciones\Iguana\02_Tablas"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: Run_HidroFlow.bat:17/122 con Python de ArcGIS Pro; flujo arcpy, no el motor |
| `03_MODULOS/M01_Geomorfologia/scripts/HFGeomorfologia_Modulo1_Run_v1.py:77` | `REGISTRO_MD = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\Scripts\Registro_HidroFlow_Modulo1_Geomorfologia.md"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: Run_HidroFlow.bat:17/122 con Python de ArcGIS Pro; flujo arcpy, no el motor |
| `03_MODULOS/M01_Geomorfologia/scripts/HFGeomorfologia_Modulo1_v1.py:18` | `GDB = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/HFGeomorfologia_Modulo1_v2.py:19` | `GDB = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/HFGeomorfologia_Modulo1_v2.py:57` | `EXPORT_TABLAS = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\Exportaciones\Iguana\02_Tablas"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/HF_generar_eje_principal_y_geo_LIMPIO.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/HF_generar_eje_principal_y_geo_LIMPIO.py:71` | `# Obtiene segmento near y decide nodo outlet por menor Z en extremos usando Sample [4](https://pro.arcgis.com/…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/HF_generar_eje_principal_y_geo_LIMPIO.py:85` | `Sample(dem_raster, pts_fc, tbl)  # [4](https://pro.arcgis.com/en/pro-app/latest/tool-reference/spatial-analyst…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/HF_generar_eje_principal_y_geo_LIMPIO.py:190` | `eje_pc_geom = ruta_geom.segmentAlongLine(0, dist_pc, use_percentage=False)  # [2](https://community.esri.com/t…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/HF_generar_eje_principal_y_geo_LIMPIO.py:205` | `eje_geo_geom = ruta_geom.segmentAlongLine(0, dist_fin, use_percentage=False)  # [2](https://community.esri.com…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/_activos/HFGeomorfologia_Modulo1_Run_v1.py:21` | `GDB = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_activos/HFGeomorfologia_Modulo1_Run_v1.py:76` | `EXPORT_TABLAS = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\Exportaciones\Iguana\02_Tablas"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_activos/HFGeomorfologia_Modulo1_Run_v1.py:77` | `REGISTRO_MD = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\Scripts\Registro_HidroFlow_Modulo1_Geomorfologia.md"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_activos/HFGeomorfologia_Modulo1_v1.py:18` | `GDB = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_activos/HFGeomorfologia_Modulo1_v2.py:19` | `GDB = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_activos/HFGeomorfologia_Modulo1_v2.py:57` | `EXPORT_TABLAS = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\Exportaciones\Iguana\02_Tablas"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/EjePrincipal_PC_a_Nacimiento.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/HF_generar_eje_principal_y_geo_LIMPIO.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/HF_generar_eje_principal_y_geo_LIMPIO.py:71` | `# Obtiene segmento near y decide nodo outlet por menor Z en extremos usando Sample [4](https://pro.arcgis.com/…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/HF_generar_eje_principal_y_geo_LIMPIO.py:85` | `Sample(dem_raster, pts_fc, tbl)  # [4](https://pro.arcgis.com/en/pro-app/latest/tool-reference/spatial-analyst…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/HF_generar_eje_principal_y_geo_LIMPIO.py:190` | `eje_pc_geom = ruta_geom.segmentAlongLine(0, dist_pc, use_percentage=False)  # [2](https://community.esri.com/t…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/HF_generar_eje_principal_y_geo_LIMPIO.py:205` | `eje_geo_geom = ruta_geom.segmentAlongLine(0, dist_fin, use_percentage=False)  # [2](https://community.esri.com…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/generar_eje_principal_iguana.py:16` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/generar_eje_principal_iguana1.py:16` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/generar_eje_principal_y_geomorfologico.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/generar_eje_principal_y_geomorfologico.py:43` | `dist_pc = eje_geom.measureOnLine(pc_geom)  # [2](https://gis.stackexchange.com/questions/427127/use-m-value-wi…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/generar_eje_principal_y_geomorfologico.py:59` | `geom_final = eje_geom.segmentAlongLine(0, dist_fin, use_percentage=False)  # [3](https://community.esri.com/t5…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/_legacy/recorte_geomorfologico.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/generar_eje_principal_iguana.py:16` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/generar_eje_principal_iguana1.py:16` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/generar_eje_principal_y_geomorfologico.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `03_MODULOS/M01_Geomorfologia/scripts/generar_eje_principal_y_geomorfologico.py:43` | `dist_pc = eje_geom.measureOnLine(pc_geom)  # [2](https://gis.stackexchange.com/questions/427127/use-m-value-wi…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/generar_eje_principal_y_geomorfologico.py:59` | `geom_final = eje_geom.segmentAlongLine(0, dist_fin, use_percentage=False)  # [3](https://community.esri.com/t5…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `03_MODULOS/M01_Geomorfologia/scripts/recorte_geomorfologico.py:9` | `gdb = r"D:\Distrito_de_Medellin\Modelo_D_Terreno\MDT_Terreno_Base\MDT_Terreno_Base.gdb"` | GS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/HF_EXPEDIENTE_BUILDER_V1.py:386` | `c7 += 'documentadas en 'HF_GEO_V3_REFERENCIAS.md'. Referencias clave:\n\n'` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `07_TOOLBOX/codemap/out/references.json:260772` | `"text": "\"D:/HidroFlow/02_PROYECTOS\";",` | GS | EVIDENCIA HISTÓRICA | índice generado (codemap) que copia el texto de scripts/*.js; nadie lo ejecuta |
| `07_TOOLBOX/codemap/out/references.json:261139` | `"text": "\"D:/HidroFlow/00_ADMIN/bitacora\";",` | GS | EVIDENCIA HISTÓRICA | índice generado (codemap) que copia el texto de scripts/*.js; nadie lo ejecuta |
| `07_TOOLBOX/codemap/out/references.json:261797` | `"text": "'D:/HidroFlow/02_PROYECTOS/${otId}/${otId}.hfproj';",` | GS | EVIDENCIA HISTÓRICA | índice generado (codemap) que copia el texto de scripts/*.js; nadie lo ejecuta |
| `07_TOOLBOX/codemap/out/references.json:261808` | `"text": "'D:/HidroFlow/02_PROYECTOS/${otId}/${otId}.hfproj';",` | GS | EVIDENCIA HISTÓRICA | índice generado (codemap) que copia el texto de scripts/*.js; nadie lo ejecuta |
| `07_TOOLBOX/powershell/Ejecutor-HF-V2.ps1:17` | `Set-Location "D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF-V2.ps1:19` | `$BASE = "D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF-V4.ps1:19` | `Set-Location "D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF-V4.ps1:23` | `$BASE = "D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF.ps1:16` | `Set-Location "D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF.ps1:27` | `if (-not (Test-Path "D:\HidroFlow")) {` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF.ps1:28` | `$Errores += "No existe D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF.ps1:31` | `if (-not (Test-Path "D:\HidroFlow\.git")) {` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/Ejecutor-HF.ps1:47` | `$BASE = "D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-TestExpediente.ps1:4` | `[string]$Carpeta = "D:\HidroFlow\10_LOGS\hf-test-expediente"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: HF-Tools.ps1, HF-ValidarExpediente.ps1 |
| `07_TOOLBOX/powershell/HF-TestExpediente.ps1:55` | `$lineaEstado = Obtener-Primera-Linea -Texto $Texto -Patron "^\s*Estado:\s*consistente"` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `07_TOOLBOX/powershell/HF-TestExpedienteReporte.ps1:2` | `[string]$Carpeta = "D:\HidroFlow\10_LOGS\hf-test-expediente",` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: HF-Tools.ps1 |
| `07_TOOLBOX/powershell/HF-TestExpedienteReporte.ps1:3` | `[string]$Salida = "D:\HidroFlow\10_LOGS\hf-test-expediente\HF-TestExpediente-reporte.md"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: HF-Tools.ps1 |
| `07_TOOLBOX/powershell/HF-TestExpedienteReporte.ps1:84` | `$estadoLinea = PrimeraLinea -Texto $texto -Patron "^\s*Estado:\s*consistente"` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `07_TOOLBOX/powershell/HF-Tools.ps1:7` | `-File "D:\HidroFlow\07_TOOLBOX\powershell\HF-Trace.ps1" '` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-Tools.ps1:17` | `-File "D:\HidroFlow\07_TOOLBOX\powershell\HF-Impact.ps1" '` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-Tools.ps1:27` | `-File "D:\HidroFlow\07_TOOLBOX\powershell\HF-PATCH.ps1" '` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-Tools.ps1:39` | `-File "D:\HidroFlow\07_TOOLBOX\powershell\HF-TestExpediente.ps1" '` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-Tools.ps1:44` | `-File "D:\HidroFlow\07_TOOLBOX\powershell\HF-TestExpediente.ps1" '` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-Tools.ps1:52` | `-File "D:\HidroFlow\07_TOOLBOX\powershell\HF-TestExpedienteReporte.ps1"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-Tools.ps1:57` | `-File "D:\HidroFlow\07_TOOLBOX\powershell\HF-ValidarExpediente.ps1"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF-ValidarExpediente.ps1:2` | `[string]$Raiz = "D:\HidroFlow",` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: HF-Tools.ps1 |
| `07_TOOLBOX/powershell/HF-ValidarExpediente.ps1:3` | `[string]$App = "D:\HidroFlow\01_APP\HIDROFLOW"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: HF-Tools.ps1 |
| `07_TOOLBOX/powershell/HF_Migrar_CuencaActiva.ps1:1` | `$archivo = "D:\HidroFlow\01_APP\HIDROFLOW\src\components\ComparadorMultiMetodo.jsx"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF_OT0351A_Publicar_HidrologiaActiva.ps1:3` | `$archivo = "D:\HidroFlow\01_APP\HIDROFLOW\src\HidroFlow.jsx"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF_OT0351A_Publicar_HidrologiaActiva.ps1:17` | `if ($texto -match "casoActivo:\s*\{[\s\S]*?hidrologia\s*:") {` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `07_TOOLBOX/powershell/HF_OT0351A_Publicar_HidrologiaActiva.ps1:21` | `$regex = [regex]'(?s)(casoActivo:\s*\{.*?cuenca:\s*\{.*?longitud_cauce_km:\s*.*?null\s*\r?\n\s*\})(\s*\r?\n\s*…` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `07_TOOLBOX/powershell/HF_OT0351A_Publicar_HidrologiaActiva.ps1:100` | `Push-Location "D:\HidroFlow\01_APP\HIDROFLOW"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF_OT0351B_Crear_HidrologiaActiva.ps1:3` | `$archivo = "D:\HidroFlow\01_APP\HIDROFLOW\src\components\ComparadorMultiMetodo.jsx"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF_OT0351B_Crear_HidrologiaActiva.ps1:95` | `Push-Location "D:\HidroFlow\01_APP\HIDROFLOW"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF_OT0351C_Migrar_Consumidores_HidrologiaActiva.ps1:3` | `$archivo = "D:\HidroFlow\01_APP\HIDROFLOW\src\components\ComparadorMultiMetodo.jsx"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF_OT0351C_Migrar_Consumidores_HidrologiaActiva.ps1:103` | `Push-Location "D:\HidroFlow\01_APP\HIDROFLOW"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/powershell/HF_OT0352_Validar_CASO_ACTIVO_SanAntonio.ps1:5` | `$raiz = "D:\HidroFlow"` | CGS | HERRAMIENTA HEREDADA | fuera del motor; invocado por: sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json) |
| `07_TOOLBOX/validaciones/revalidar_ot0231_expediente_criterio_ajustado_tokens.mjs:307` | `"Para ejecutar la revalidación en Node ESM sin modificar el código fuente, el import relativo sin extensión de…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0245_acople_helper_identificacion_expediente.mjs:214` | `descripcion: "El módulo temporal pudo importarse en Node ESM con imports file://",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0245_acople_helper_identificacion_expediente.mjs:357` | `salidaMarkdown.push("- Para ejecutar en Node ESM, la validación generó una copia temporal del módulo con impor…` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0258_acople_helper_parametros_hidrologicos_base.mjs:232` | `descripcion: "El módulo temporal pudo importarse en Node ESM con imports file://",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0260_revalidacion_acople_helper_parametros_hidrologicos_base.mjs:221` | `descripcion: "El módulo temporal pudo importarse en Node ESM con imports file://",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0271_acople_helper_tc_roles.mjs:212` | `descripcion: "Módulo temporal importado con imports file://",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0273_revalidacion_acople_helper_tc_roles.mjs:223` | `descripcion: "Módulo temporal importado con imports file://",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0275_runtime_tc_roles.mjs:223` | `descripcion: "Módulo temporal importado con imports file://",` | G | FALSO POSITIVO | URL (`esquema://`), no ruta de archivo |
| `07_TOOLBOX/validaciones/validar_ot0289_acople_helper_volumen_referencia.mjs:142` | `/"## 4\. Volumen de referencia",\s*'Lluvia efectiva total:\s*\$\{[\s\S]*?'Volumen esperado:\s*\$\{[\s\S]*?"Fór…` | G | FALSO POSITIVO | escape/regex/literal (`x:\n`, `x:\s`, `{m:\"…`), no ruta |
| `docs/reproducibilidad/R2_M0/parametros_referencia_M0.json:33` | `"cuenca": "D:\\HidroFlow-R0\\10_LOGS\\R2_M0\\run_a\\hf_geo\\geojson\\cuenca.geojson",` | GS | EVIDENCIA HISTÓRICA | artefacto JSON registrado como evidencia; el motor no lo lee |
| `docs/reproducibilidad/R2_M0/parametros_referencia_M0.json:34` | `"cauce_ppal": "D:\\HidroFlow-R0\\10_LOGS\\R2_M0\\run_a\\hf_geo\\geojson\\cauce_ppal.geojson",` | GS | EVIDENCIA HISTÓRICA | artefacto JSON registrado como evidencia; el motor no lo lee |
| `docs/reproducibilidad/R2_M0/parametros_referencia_M0.json:35` | `"streamnet": "D:\\HidroFlow-R0\\10_LOGS\\R2_M0\\run_a\\hf_geo\\geojson\\streamnet.geojson"` | GS | EVIDENCIA HISTÓRICA | artefacto JSON registrado como evidencia; el motor no lo lee |
| `environment.yml:3` | `#   C:\Users\User\anaconda3  (Python 3.13.9, Windows 11)` | CGS | DOCUMENTACIÓN | comentario o regla de estilo; no se ejecuta |

### 6.1 Líneas agrupadas (todas FALSO POSITIVO, verificado línea a línea con la regla de §4)

| Archivo | Líneas | Nº | Grep | Motivo |
|---|---|---:|---|---|
| `01_APP/HIDROFLOW/package-lock.json` | 31, 46, 56, 82, 87, 104, 121, 131, 145, 163, 173, 183, 193, 203, 217, 233, 249, 265, 274, 289, 308, 322, 339, 356, 373, 390, 407, 424, 441, 458, 475, 492, 509, 526, 543, 560, 577, 594, 611, 628, 645, 662, 679, 696, 713, 730, 747, 764, 775, 786, 796, 803, 814, 821, 835, 849, 863, 877, 891, 905, 919, 933, 947, 961, 975, 989, 1003, 1017, 1031, 1045, 1059, 1073, 1087, 1101, 1115, 1129, 1143, 1157, 1171, 1185, 1195, 1206, 1216, 1222, 1228, 1234, 1243, 1249, 1258, 1267, 1273, 1279, 1286, 1292, 1299, 1309, 1319, 1326, 1347, 1360, 1369, 1382, 1401, 1406, 1412, 1416, 1420, 1440, 1449, 1462, 1473, 1478, 1484, 1488, 1492, 1499, 1519, 1528, 1536, 1541, 1550, 1557, 1566, 1575, 1582, 1587, 1599, 1604, 1613, 1619, 1631, 1640, 1649, 1658, 1670, 1679, 1695, 1707, 1719, 1731, 1740, 1749, 1766, 1772, 1781, 1791, 1800, 1807, 1812, 1826, 1832, 1839, 1848, 1857, 1866, 1878, 1920, 1930, 1936, 1945, 1951, 1989, 1994, 2003, 2014, 2019, 2023, 2037, 2043, 2059, 2064, 2076, 2085, 2094, 2109, 2113, 2118, 2128, 2147, 2152, 2165, 2173, 2178, 2185, 2190, 2197, 2202, 2214, 2227, 2238, 2253, 2258, 2269, 2274, 2280, 2289, 2295, 2304, 2310, 2316, 2329, 2342, 2359, 2365, 2377, 2387, 2396, 2405, 2412, 2417, 2426, 2437, 2442, 2448, 2454, 2467, 2476, 2482, 2486, 2496, 2509, 2514, 2521, 2530, 2537, 2542, 2554, 2563, 2569, 2578, 2583, 2588, 2595, 2602, 2608, 2612, 2616, 2631, 2642, 2648, 2661, 2671, 2676, 2686, 2695, 2710, 2722, 2735, 2741, 2751, 2766, 2782, 2805, 2814, 2821, 2826, 2831, 2841, 2886, 2902, 2908, 2917, 2927, 2948, 2953, 2967, 2972, 2978, 2992, 2997, 3008, 3013, 3026, 3031, 3045, 3050, 3060, 3070, 3079, 3089, 3098, 3104, 3113, 3133, 3147, 3156, 3162, 3166, 3170, 3187, 3196, 3205, 3227, 3243, 3287, 3304, 3321, 3338, 3355, 3372, 3389, 3406, 3423, 3440, 3457, 3474, 3491, 3508, 3525, 3542, 3559, 3576, 3593, 3610, 3627, 3644, 3661, 3678, 3717, 3726, 3732 | 321 | G | todas contienen URL `https://` del registro npm |
| `07_TOOLBOX/codemap/out/props_flows.json` | 5541, 5543, 7511, 7513, 7526, 7539, 7552, 7602, 7604, 7619, 7634, 7647, 7658, 7660, 7673, 7686, 7699, 16909, 16911, 18879, 18881, 18894, 18907, 18920, 18970, 18972, 18987, 19002, 19015, 19026, 19028, 19041, 19054, 19067, 28406, 28408, 30376, 30378, 30391, 30404, 30417, 30467, 30469, 30484, 30499, 30512, 30523, 30525, 30538, 30551, 30564 | 51 | S | URLs y literales de objeto con escapes JSON (`{v:\"…`, `{m:\"…`, `h:0.3*…`) |
| `07_TOOLBOX/codemap/out/references.json` | 48454, 48467, 80348, 80359, 80370, 80381, 80392, 80403, 80414, 81815, 81829, 83132, 86160, 86174, 86188, 86199, 86210, 86221, 86232, 86243, 86256, 86269, 92204, 92218, 92232, 92246, 92260, 92274, 92288, 92302, 92316, 92330, 92344, 92358, 92372, 92386, 92400, 92414, 92428, 92442, 92456, 92470, 92484, 92498, 92512, 92526, 92540, 92554, 92568, 92582, 92596, 92610, 92624, 92638, 92652, 92666, 92680, 92694, 92708, 92722, 92736, 92750, 92764, 92778, 92792, 92806, 92820, 92834, 92848, 92862, 94963, 95747, 101949, 102074, 102087, 102111, 104148, 104163, 104178, 104785, 104798, 106915, 106928, 106941, 106954, 106967, 106980, 106993, 107006, 107019, 107032, 107045, 107058, 107071, 107084, 107097, 107110, 107123, 107136, 107149, 107301, 107368, 107420, 108508, 115346, 115357, 115368, 115379, 115390, 115401, 115412, 116813, 116827, 118130, 125699, 133397, 134181, 140383, 140508, 140521, 140545, 142582, 142597, 142612, 143219, 143232, 145349, 145362, 145375, 145388, 145401, 145414, 145427, 145440, 145453, 145466, 145479, 145492, 145505, 145518, 145531, 145544, 145557, 145570, 145583, 145735, 145802, 145854, 146942, 155286, 155300, 156603, 165955, 177016, 177800, 184013, 184138, 184151, 184175, 186212, 186227, 186242, 186849, 186862, 188979, 188992, 189005, 189018, 189031, 189044, 189057, 189070, 189083, 189096, 189109, 189122, 189135, 189148, 189161, 189174, 189187, 189200, 189213, 189365, 189432, 189484, 190247, 190261, 194379, 197144, 261257, 261268, 309654, 309668, 309682, 331530, 331544, 331558, 332213, 332227, 332241, 333485, 333499, 333513, 334151, 334165, 334179, 335446, 335460, 335474, 336112, 336126, 336140, 337301, 337315, 337329, 337973, 337987, 338001, 339622, 339636, 339650, 340294, 340308, 340322, 341528, 341542, 341556, 342200, 342214, 342228, 361101, 361114, 361127, 361140, 361153, 361166, 371183, 371197, 371211, 371327, 371341, 371355, 372066, 372080, 372094, 372607, 372621, 372635, 373187, 373201, 377149, 377163, 377177, 377680, 377694, 377708, 378599, 378613, 384279, 384293, 384307, 385029, 385043, 385057, 385851, 385865, 385879, 385893, 389273, 389287, 389301, 389979, 389993, 390007, 390665, 390679, 390693, 390707, 395281, 395295, 395309, 395972, 395986, 396000, 397371, 397385, 397399, 397413, 401649, 401663, 401677, 402859, 402873, 402887, 403993, 404007, 404021, 416611, 416622, 420544, 420555, 420566, 421994, 422007, 422020, 422033, 422046, 422059, 422072, 429982, 429993, 430004, 434848, 434859, 434870, 444600, 444611, 444622, 449272, 449283, 449294, 454252, 454263, 454274, 471751, 471765, 471779, 471793 | 329 | GS | URLs y literales de objeto con escapes JSON (`{v:\"…`, `{m:\"…`, `h:0.3*…`) |
| `07_TOOLBOX/codemap/out/symbols.json` | 7018, 9451, 11334, 14452, 16123, 20035 | 6 | G | URLs y literales de objeto con escapes JSON (`{v:\"…`, `{m:\"…`, `h:0.3*…`) |

## 7. Tabla por archivo: documentación y evidencia histórica

Clasificación por archivo (regla de §4). Rango = primera–última línea con coincidencia en la unión.

| Archivo | C | G | S | Rango | Categoría | Justificación |
|---|---:|---:|---:|---|---|---|
| `00_ADMIN/arquitectura/README_ESTRUCTURA_HIDROFLOW_20260524_133755.md` | 3 | 3 | 3 | 7–30 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `00_ADMIN/arquitectura/ROADMAP_OPERATIVIDAD_ARCPY_OPENGEO.md` | 1 | 2 | 2 | 13–17 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `00_ADMIN/bitacora/ACTA_INTEGRACION_APP_IGUANA_PC80.md` | 1 | 1 | 1 | 31–31 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/ACTA_PRUEBA_VERDAD_HIDROFLOW.md` | 3 | 3 | 3 | 9–55 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/HF-PROD-006C/build_certificacion.txt` | 0 | 1 | 0 | 16–16 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0046/OT-0046F_build_vite.txt` | 0 | 1 | 0 | 16–16 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0046/OT-0046G1_build_vite.txt` | 0 | 1 | 0 | 16–16 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0046/OT-0046G2A_build_vite.txt` | 0 | 1 | 0 | 16–16 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0046/OT-0046G2B1_build_vite.txt` | 0 | 1 | 0 | 16–16 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0046/OT-0046G2B2C/build_vite.txt` | 0 | 1 | 0 | 16–16 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0046/OT-0046G2B2C/evidencia_archivo_hfproj.txt` | 1 | 1 | 1 | 4–4 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0048/OT-0048B0_arquitectura_contexto_motor_indice.md` | 1 | 1 | 1 | 26–26 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0049/OT-0049B_corrige_duplicate_key_area_km2_20260608_010457.md` | 1 | 1 | 1 | 5–5 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0049/OT-0049B_corrige_duplicate_key_area_km2_20260608_011239.md` | 1 | 2 | 1 | 5–90 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0050/OT-0050A_auditoria_inicial_indice_hidrologico_20260608_014235.md` | 0 | 2 | 0 | 3091–3705 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0050/OT-0050B_cierre_auditoria_indice_sin_cambio_funcional_20260608_015024.md` | 1 | 1 | 1 | 15–15 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0051/OT-0051A_auditoria_runtime_geomorfologia_motor_20260608_142847.md` | 0 | 3 | 0 | 292–340 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0051/OT-0051D3_conecta_modracional_contexto_exportable_20260608_150742.md` | 0 | 1 | 0 | 62–62 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0051/OT-0051F2_corrige_fallbacks_indice_hidrologico_20260608_153036.md` | 0 | 1 | 0 | 95–95 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0051/OT-0051F_conecta_contexto_indice_hidrologico_20260608_152654.md` | 5 | 7 | 7 | 120–135 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0053/OT-0053A_auditoria_runtime_tr_tc_qp_tp_volumen_20260608_163213.md` | 0 | 7 | 0 | 937–1614 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0055/OT-0055A_auditoria_publicacion_idf_scs_cn_distribucion_indice_20260608_165813.md` | 0 | 1 | 0 | 240–240 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0056/OT-0056H_validacion_real_expediente_sello.md` | 0 | 1 | 1 | 19–19 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0068/OT-0068C_auditoria_focal_qseries_estructura_temporal.md` | 0 | 2 | 0 | 589–1536 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0069/OT-0069B_auditoria_punto_integracion_adaptador_qseries.md` | 0 | 2 | 0 | 524–1442 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0074/OT-0074A_auditoria_origen_real_series_qt.md` | 0 | 2 | 0 | 705–1906 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0077/OT-0077B_auditoria_rutas_candidatas_publicacion_qt.md` | 2 | 4 | 2 | 776–2757 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0077/OT-0077E_auditoria_focal_codigo_generacion_perdida_qt.md` | 2 | 4 | 2 | 771–2753 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0078/OT-0078B_auditoria_focal_aguas_arriba_codigo_hidrogramas.md` | 2 | 4 | 2 | 792–2862 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0078/OT-0078D_auditoria_construccion_objetos_resultados_hidrogramas.md` | 0 | 2 | 0 | 786–1814 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0078/OT-0078G_auditoria_codigo_empaquetamiento_resultados_hidrogramas.md` | 0 | 4 | 0 | 293–1459 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0078/OT-0078J_auditoria_codigo_calculo_qpico_tpico_voltotal.md` | 0 | 7 | 0 | 345–2936 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0078/OT-0078M_auditoria_codigo_estructura_uh.md` | 2 | 9 | 2 | 356–4069 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0231/OT-0231B_revalidacion_expediente_criterio_ajustado_tokens.md` | 0 | 1 | 0 | 28–28 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0245/OT-0245B_validacion_acople_helper_identificacion_expediente.md` | 0 | 2 | 0 | 48–202 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0247/OT-0247B_revalidacion_acople_helper_identificacion_expediente.md` | 0 | 2 | 0 | 48–193 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0258/OT-0258B_validacion_acople_helper_parametros_hidrologicos_base_expediente.md` | 0 | 1 | 0 | 59–59 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0260/OT-0260B_revalidacion_acople_helper_parametros_hidrologicos_base_expediente.md` | 0 | 1 | 0 | 59–59 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0271/OT-0271B_validacion_acople_helper_tiempo_concentracion_roles_tc_expediente.md` | 0 | 1 | 0 | 64–64 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0273/OT-0273B_revalidacion_acople_helper_tiempo_concentracion_roles_tc_expediente.md` | 0 | 1 | 0 | 66–66 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0275/OT-0275B_revalidacion_runtime_salida_real_helper_tiempo_concentracion_roles_tc.md` | 0 | 2 | 0 | 62–189 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0312/OT-0312B_validacion_acople_helper_bloque_resumen_q5_auditado_expediente.md` | 0 | 1 | 1 | 113–113 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0313/OT-0313B_revalidacion_salida_real_helper_bloque_resumen_q5_auditado_expediente.md` | 0 | 1 | 1 | 92–92 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0316/OT-0316B_revalidacion_salida_real_escenario_qtr_activo_expediente.md` | 0 | 1 | 1 | 84–84 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0320/OT-0320B_correccion_salida_real_metodo_racional_contraste_expediente.md` | 0 | 4 | 0 | 71–134 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/OT-0321/OT-0321B_revalidacion_salida_real_metodo_racional_corregido_expediente.md` | 0 | 4 | 0 | 71–134 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001B_auditoria_rutas_scripts_geomorfologia_20260607_183031.md` | 8 | 19 | 17 | 4–1770 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001B_contenido_GDB_rectora_MDT_Terreno_Base_20260607_190446.md` | 0 | 26 | 26 | 4–204 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001B_contenido_gdb_red_hidrica_aaron_20260607_181751.md` | 2 | 2 | 2 | 4–12 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001B_diagnostico_GDB_rectora_geomorfologia.md` | 3 | 5 | 5 | 8–126 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001B_inventario_espacial_geomorfologico_20260607_174239.md` | 129 | 153 | 143 | 4–5256 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001B_inventario_espacial_geomorfologico_LIMPIO_20260607_180118.md` | 165 | 165 | 165 | 4–207 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001C_contrato_canonico_geomorfologico.md` | 1 | 2 | 2 | 10–35 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001D_radar_independencia_arcgis_parametrizacion_coordenadas.md` | 0 | 1 | 1 | 16–16 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001E_entrada_portable_parametrizable_modulo1.md` | 4 | 5 | 5 | 18–138 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/PRÁCTICA-001F_configuracion_portable_manifiesto_proyecto.md` | 4 | 5 | 5 | 18–90 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/bitacora_V4_20260607_161132.md` | 4 | 4 | 4 | 8–26 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/bitacora_V4_20260607_161208.md` | 4 | 4 | 4 | 8–26 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-001/bitacora_V4_20260607_163339.md` | 4 | 4 | 4 | 8–26 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-002/PRÁCTICA-002A-0_auditoria_segura_inventarios_existentes_20260608_122208.md` | 160 | 195 | 195 | 42–990 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-002/PRÁCTICA-002A_consolidacion_verdad_geomorfologica_motor.md` | 0 | 1 | 1 | 48–48 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-002/PRÁCTICA-002B_lectura_parametros_geomorfologicos_reales_20260608_131415.md` | 1 | 1 | 1 | 15–15 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/bitacora/PRACTICA-IGUANA/bitacora_V4_20260607_161144.md` | 4 | 4 | 4 | 8–26 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/documentacion/MANUAL_OPERATIVO_HIDROFLOW.md` | 2 | 2 | 2 | 13–14 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `00_ADMIN/inventarios/Busqueda_App_HidroFlow_PC80_Iguana.txt` | 1956 | 1956 | 1956 | 4–1959 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/inventarios/Busqueda_SRC_Cuenca_Activa_HidroFlow.txt` | 1714 | 1714 | 1714 | 4–1717 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/inventarios/Extracto_Quirurgico_HidroFlowJSX_20260524_190108.txt` | 2 | 65 | 2 | 3–26894 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/inventarios/Inventario_HIDROFLOW_20260524_133755.txt` | 728 | 728 | 728 | 3–2910 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/inventarios/MANIFIESTO_EJECUTABLES_HIDROFLOW.md` | 0 | 1 | 1 | 43–43 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `00_ADMIN/inventarios/Radiografia_HidroFlowJSX_Cuenca_Activa.txt` | 0 | 7 | 0 | 349–2628 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `01_APP/HIDROFLOW/docs/trazabilidad/REGISTRO_TECNICO_HIDROFLOW_APP.md` | 0 | 3 | 3 | 13–117 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `01_APP/HIDROFLOW/src/agents/evidencias/HF_MISION_0001/OT_0001_AuditorTc/evidencia_busqueda_calcTc.txt` | 51 | 51 | 51 | 22–1200 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `01_APP/HIDROFLOW/src/agents/evidencias/HF_MISION_0001/OT_0001_AuditorTc/evidencia_campos_salida_calcTc.txt` | 0 | 4 | 0 | 168–1726 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `01_APP/HIDROFLOW/src/agents/evidencias/HF_MISION_0001/OT_0001_AuditorTc/evidencia_consumos_calcTc.txt` | 7 | 7 | 7 | 7–181 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `01_APP/HIDROFLOW/src/agents/evidencias/HF_MISION_0001/OT_0003_AuditorPendientes/evidencia_pendientes_scp_sc.txt` | 0 | 5 | 0 | 2437–4284 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `02_CORE/agentes/README_AGENTS_HIDROFLOW.md` | 1 | 1 | 1 | 26–26 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `02_CORE/agents/README_AGENTS_HIDROFLOW.md` | 1 | 1 | 1 | 28–28 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `03_MODULOS/M01_Geomorfologia/scripts/Registro_HidroFlow_Modulo1_Geomorfologia.md` | 0 | 2 | 2 | 304–351 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `03_MODULOS/M01_Geomorfologia/scripts/_inventario/Inventario_Scripts_HidroFlow_20260524_014743.txt` | 0 | 1 | 1 | 3–3 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `03_MODULOS/M01_Geomorfologia/scripts/_registro/Registro_HidroFlow_Modulo1_Geomorfologia.md` | 0 | 2 | 2 | 304–351 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-001/inventarios/inventario_20260607_135456.txt` | 170 | 170 | 170 | 21–200 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-001/inventarios/inventario_20260607_143615.txt` | 169 | 169 | 169 | 17–189 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-001/inventarios/inventario_20260607_145442.txt` | 169 | 169 | 169 | 18–190 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-001/inventarios/inventario_V2_20260607_153442.txt` | 170 | 170 | 170 | 17–190 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-001/inventarios/inventario_V4_20260607_161132.txt` | 2 | 2 | 2 | 4–5 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-001/inventarios/inventario_V4_20260607_161208.txt` | 2 | 2 | 2 | 4–5 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-001/inventarios/inventario_V4_20260607_163339.txt` | 174 | 174 | 174 | 4–202 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `11_AUDITORIA_PRUEBAS/PRACTICA-IGUANA/inventarios/inventario_V4_20260607_161144.txt` | 100 | 100 | 100 | 4–108 | EVIDENCIA HISTÓRICA | bitácora/inventario/salida registrada; el motor no la lee |
| `README.md` | 1 | 1 | 1 | 7–7 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `docs/reproducibilidad/COMPROBACION_REPRODUCIBILIDAD.md` | 9 | 15 | 15 | 26–92 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `docs/reproducibilidad/D1_D2_DIAGNOSTICO.md` | 1 | 1 | 1 | 125–125 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `docs/reproducibilidad/DEPENDENCIAS_HIDROFLOW.md` | 4 | 3 | 3 | 15–78 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `docs/reproducibilidad/HITO_H1_RECUPERACION_MOTOR.md` | 1 | 1 | 1 | 142–142 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `docs/reproducibilidad/R2_INVENTARIO_RUTAS.md` | 24 | 70 | 69 | 22–185 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `docs/reproducibilidad/R2_M0/R2_M0_LINEA_BASE.md` | 2 | 2 | 2 | 18–106 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `docs/reproducibilidad/VARIABLES_ENTORNO_HIDROFLOW.md` | 25 | 29 | 28 | 13–196 | DOCUMENTACIÓN | texto descriptivo; el motor no lo lee |
| `requirements.txt` | 1 | 1 | 1 | 4–4 | DOCUMENTACIÓN | comentario de dependencias; pip no usa la ruta |


## 8. Historia de R2

| Paso | Commit | Cambio |
|---|---|---|
| M0 | — (línea base, evidencia en `8a73d9f`) | Línea base de `caso_real_001`: `parametros.json` normalizado `09a1b921…5707ab` |
| M1 | `3966c18` | `PROJECT_ROOT` (`HIDROFLOW_ROOT`) y `EVIDENCE_ROOT` (`HIDROFLOW_EVIDENCE_ROOT`) en `express-server.js` y `hidroflow_cli.py` |
| M2 | `f4dafc8` | `DATA_ROOT` (`HIDROFLOW_DATA_ROOT`) para DEM, GPKG y GDB en `express-server.js` |
| M3 | `2e884ba` | `HIDROFLOW_PYTHON`: variable → `PATH` → ruta histórica (`hf_geo_bridge.cjs`, `express-server.js`) |
| M4 | `0a28b9d` | `HIDROFLOW_WBT_DIR`: variable → paquete `whitebox` → ruta histórica de OneDrive (`wbt_runner.py`) |
| M4b | `a80380d` | Retira los dos respaldos absolutos (`PYTHON_FALLBACK`, `ONE_DRIVE_REDIRECT`/`WBT_DIR_DEFAULT`); huellas idénticas en las corridas A/B |
| M5 | `f1129ae` | `VARIABLES_ENTORNO_HIDROFLOW.md` |
| Evidencia | `8a73d9f` | Versiona D1-D2, H1 y R2-M0 |
| M7 | este documento | Auditoría sobre `8a73d9f` |

Resultado neto: las 64 rutas absolutas del motor que listaba `R2_INVENTARIO_RUTAS.md` (59 en `express-server.js`, 3 en `hidroflow_cli.py`, 1 en `hf_geo_bridge.cjs`, 1 en `wbt_runner.py`) pasan a **0** en `8a73d9f` (§5-§6).

Huellas de referencia que se conservaron en M1-M4b: `parametros.json` `09a1b921…5707ab`; `ContratoCuenca.json` `5b69104a6bf33d7b07431df19a943369a848e676ec55230417750ac20772ceab`; Lcp_div 15,6665 km; Tc 96,3 min; Q2.33 136,9 · Q5 169,9 · Q10 197,6 · Q25 233,5 · Q50 260,8 · Q100 288,2 m³/s.

## 9. Limitaciones

1. **Un solo caso.** La equivalencia de resultados se probó solo con `caso_real_001` (lon −75.5852, lat 6.2624, DEM Copernicus GLO30, CN 88, AMC II, 15 % impermeable).
2. **O1: `fill_depressions` de WhiteboxTools no es determinista.** `fill`, `flowdir`, `flowacc` y `streams` varían entre corridas. En este caso la cuenca, el cauce, Lcp_div y Q no cambian, pero en otros puntos (zonas planas cerca de la salida) podrían cambiar.
3. **El puente Python solo se validó con escenarios.** El cambio de M4b en `hf_geo_bridge.cjs` se comprobó con escenarios de resolución (variable, `PATH`, `PATH` vacío). No se probó con el proxy en marcha: las corridas A/B usan `hidroflow_cli.py`, que no pasa por el puente. Además, `HF_GEO_DIR` sale de `__dirname` y no de `HIDROFLOW_ROOT` (`VARIABLES_ENTORNO_HIDROFLOW.md` §6.3).
4. **La portabilidad entre máquinas queda para R3.** Todo se ejecutó en este equipo. No se probó un clon limpio en otra máquina, otra letra de unidad ni otro sistema operativo.
5. **Alcance de la búsqueda.** Solo archivos versionados de texto (`-I`). Rutas construidas por concatenación en tiempo de ejecución, o leídas de archivos no versionados (`.hidroflow.local.json`, variables de entorno), no aparecen en un `git grep`.
6. **Herramientas heredadas sin corregir.** Las 100 líneas de HERRAMIENTA HEREDADA (§6) siguen apuntando a `D:\HIDROFLOW`, `D:/HidroFlow`, `D:\Distrito_de_Medellin` y ArcGIS Pro. No afectan al motor, pero esas herramientas no son portables.

## 10. Dictamen

| Grep | ACTIVO | COMPATIBILIDAD |
|---|---:|---:|
| C (`grep_patrones_conocidos.txt`, 6059) | 0 | 0 |
| G (`grep_unidad_generico.txt`, 6987) | 0 | 0 |
| S (`grep_unidad_sin_urls.txt`, 6487) | 0 | 0 |

Los tres conteos cuadran (suma por categoría = suma por archivo = total), y ACTIVO = 0 y COMPATIBILIDAD = 0 en las tres búsquedas. Las únicas coincidencias en archivos del motor son 4 falsos positivos: `express-server.js:1365` (URL `http://localhost`), `hf_geo_bridge.cjs:113` (`\n`), `hf_hydro_cli.cjs:172` (`file://`) y `HF_EXPEDIENTE_BUILDER_V1.py:386` (`\n`). Tampoco hay rutas absolutas Unix, `~` ni UNC en el motor (§2).

**Dictamen: No quedan rutas absolutas activas ni de compatibilidad en el motor** (commit `8a73d9f`), con las limitaciones de §9.
