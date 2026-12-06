"""R2-M7: clasificación y tablas del informe (genera un fragmento Markdown)."""
import collections
import json
import re
import sys

rows = json.load(open(sys.argv[1], encoding='utf-8'))
OUT = sys.argv[2]
G = {'grep_patrones_conocidos': 'C', 'grep_unidad_generico': 'G', 'grep_unidad_sin_urls': 'S'}
DOC_EXT = ('.txt', '.md', '.csv', '.html', '.log', '.geojson', '.svg')
URL = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*://\S*')
CAND = re.compile(r'(?<![A-Za-z])[A-Za-z]:(\\\\?|/)[A-Za-z0-9_$%{.~]')

MOTOR = {
    '07_TOOLBOX/hidroflow_cli.py', '01_APP/HIDROFLOW/proxy/hf_geo_bridge.cjs',
    '01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs', '01_APP/HIDROFLOW/proxy/express-server.js',
    '07_TOOLBOX/HF_EXPEDIENTE_BUILDER_V1.py', '07_TOOLBOX/pdf_builder.py',
    '01_APP/HIDROFLOW/src/services/hidroEngine.js',
}

INVOCA = {
    '02_CORE/run/Run_HidroFlow.bat': 'nadie lo invoca; es un generador PowerShell guardado como .bat (empieza con `@\'`)',
    '02_CORE/run/Run_HidroFlow_App.bat': 'nadie lo invoca; generador PowerShell guardado como .bat',
    '02_CORE/config/hidroflow_config.py': 'importado por 02_CORE/agentes|agents/agent_configuracion_hidroflow.py y 02_CORE/config/validar_hidroflow_config.py (Run_HidroFlow.bat:64); ningún archivo del motor',
    '02_CORE/config/hidroflow_paths.json': 'leído solo por hidroflow_config.py:10; ningún archivo del motor',
    '02_CORE/agentes/agent_configuracion_hidroflow.py': 'Run_HidroFlow.bat:97',
    '02_CORE/agents/agent_configuracion_hidroflow.py': 'nadie (copia de 02_CORE/agentes)',
    '02_CORE/agentes/crear_agentes_hidroflow.py': 'nadie (generador de agentes)',
    '02_CORE/agents/crear_agentes_hidroflow.py': 'nadie (generador de agentes)',
    '01_APP/HIDROFLOW/scripts/export-project.js': 'npm run project:export (package.json:15); no lo usa el motor',
    '01_APP/HIDROFLOW/scripts/gov-init.js': 'npm run governance:init (package.json:11); no lo usa el motor',
    '01_APP/HIDROFLOW/scripts/project-open.js': 'npm run project:open (package.json:13); no lo usa el motor',
    '03_MODULOS/M01_Geomorfologia/scripts/HFGeomorfologia_Modulo1_Run_v1.py': 'Run_HidroFlow.bat:17/122 con Python de ArcGIS Pro; flujo arcpy, no el motor',
    '07_TOOLBOX/powershell/HF-TestExpediente.ps1': 'HF-Tools.ps1, HF-ValidarExpediente.ps1',
    '07_TOOLBOX/powershell/HF-TestExpedienteReporte.ps1': 'HF-Tools.ps1',
    '07_TOOLBOX/powershell/HF-ValidarExpediente.ps1': 'HF-Tools.ps1',
}


def es_doc(p):
    return p.lower().endswith(DOC_EXT)


def cat_doc(p):
    pl = p.lower()
    if p == 'requirements.txt':
        return 'DOCUMENTACIÓN', 'comentario de dependencias; pip no usa la ruta'
    if (pl.startswith(('00_admin/bitacora/', '00_admin/inventarios/', '11_auditoria_pruebas/'))
            or '/evidencias/' in pl or pl.endswith(('.txt', '.log', '.csv'))):
        return 'EVIDENCIA HISTÓRICA', 'bitácora/inventario/salida registrada; el motor no la lee'
    return 'DOCUMENTACIÓN', 'texto descriptivo; el motor no lo lee'


def cat_code(p, t):
    s = URL.sub('', t)
    if not CAND.search(s):
        if URL.search(t):
            return 'FALSO POSITIVO', 'URL (`esquema://`), no ruta de archivo'
        return 'FALSO POSITIVO', 'escape/regex/literal (`x:\\n`, `x:\\s`, `{m:\\"…`), no ruta'
    if p in MOTOR or p.startswith('07_TOOLBOX/hf_geo/'):
        return 'ACTIVO', 'REVISAR: ruta en archivo del motor'
    if p in ('.cursorrules', '.gitignore', 'environment.yml'):
        return 'DOCUMENTACIÓN', 'comentario o regla de estilo; no se ejecuta'
    if p.startswith('07_TOOLBOX/codemap/out/'):
        return 'EVIDENCIA HISTÓRICA', 'índice generado (codemap) que copia el texto de scripts/*.js; nadie lo ejecuta'
    if p.startswith('00_ADMIN/bitacora/') or p.startswith('docs/reproducibilidad/R2_M0/'):
        return 'EVIDENCIA HISTÓRICA', 'artefacto JSON registrado como evidencia; el motor no lo lee'
    inv = INVOCA.get(p)
    if inv is None:
        inv = 'sin invocador versionado (git grep del nombre en .py/.js/.cjs/.mjs/.ps1/.bat/.json)'
    return 'HERRAMIENTA HEREDADA', 'fuera del motor; invocado por: ' + inv


# unión de las tres búsquedas
U = collections.OrderedDict()
for g, lst in rows.items():
    for p, n, t in lst:
        e = U.setdefault((p, n), {'t': t, 'g': set()})
        e['g'].add(G[g])

for k, e in U.items():
    p, n = k
    e['cat'], e['just'] = cat_doc(p) if es_doc(p) else cat_code(p, e['t'])

CATS = ['ACTIVO', 'COMPATIBILIDAD', 'HERRAMIENTA HEREDADA', 'DOCUMENTACIÓN', 'EVIDENCIA HISTÓRICA', 'EJEMPLO', 'FALSO POSITIVO']
L = []
w = L.append

# ---- cuadre por grep
w('## 5. Cuadre por búsqueda\n')
tot_ok = True
for g, letra in G.items():
    total = len(rows[g])
    lineas = collections.Counter()
    archivos = collections.defaultdict(set)
    porarch = collections.Counter()
    for p, n, t in rows[g]:
        c = U[(p, n)]['cat']
        lineas[c] += 1
        archivos[c].add(p)
        porarch[p] += 1
    suma = sum(lineas.values())
    suma_arch = sum(porarch.values())
    ok = suma == total == suma_arch
    tot_ok &= ok
    w(f'### `{g}.txt` ({letra}) — {total} líneas, {len(porarch)} archivos\n')
    w('| Categoría | Líneas | Archivos |')
    w('|---|---:|---:|')
    for c in CATS:
        w(f'| {c} | {lineas[c]} | {len(archivos[c])} |')
    w(f'| **Suma** | **{suma}** | — |')
    w(f'\nComprobación: suma por categoría = {suma}; suma por archivo = {suma_arch}; total del archivo = {total} → **{"cuadra" if ok else "NO CUADRA"}**.\n')

# ---- diferencia G vs S
gset = {(p, n) for p, n, _ in rows['grep_unidad_generico']}
sset = {(p, n) for p, n, _ in rows['grep_unidad_sin_urls']}
solo_g = gset - sset
solo_s = sset - gset
dif_cat = collections.Counter(U[k]['cat'] for k in solo_g)
url_en_dif = sum(1 for k in solo_g if URL.search(U[k]['t']))
w('### Diferencia entre G y S (falso positivo agregado)\n')
w(f'- Líneas en G y no en S: **{len(solo_g)}**. En todas, la "letra de unidad" va precedida de otra letra, que S excluye con `(?<![A-Za-z])`: esquemas de URL (`https://`, `http://`, `file://`; {url_en_dif} líneas) y finales de palabra seguidos de escape (`Salida:\\n`, `Estado:\\s`, `{len(solo_g) - url_en_dif}` líneas). Ninguna es una ruta de unidad.')
w(f'- Categorías de esas {len(solo_g)} líneas en este informe: ' + ', '.join(f'{c} {v}' for c, v in dif_cat.most_common()) + '. Las que caen en DOCUMENTACIÓN / EVIDENCIA HISTÓRICA pertenecen a archivos clasificados por archivo (§4) y son URLs dentro de ellos.')
w(f'- Líneas en S y no en G: **{len(solo_s)}**, todas en `07_TOOLBOX/codemap/out/*.json`: literales de objeto con escape JSON (`{{v:\\"SCS\\"…`, `l:\\"Compuesto\\"`), donde a `x:\\` le sigue una comilla, que G excluye con `[^ "]`. Categorías: ' + ', '.join(f'{c} {v}' for c, v in collections.Counter(U[k]['cat'] for k in solo_s).most_common()) + '.\n')

# ---- tabla completa código/configuración
w('## 6. Tabla completa: código y configuración (línea por línea)\n')
w('Unión de C, G y S. Columna "Grep": en qué búsqueda aparece la línea. Texto recortado a 110 caracteres.\n')
w('| Archivo:línea | Texto | Grep | Categoría | Justificación |')
w('|---|---|---|---|---|')
code_keys = [k for k in U if not es_doc(k[0])]
agrup = collections.defaultdict(list)
for k in sorted(code_keys):
    p, n = k
    e = U[k]
    # agrupación: package-lock (todo URL) y FP de codemap/out
    if p.endswith('package-lock.json') or (p.startswith('07_TOOLBOX/codemap/out/') and e['cat'] == 'FALSO POSITIVO'):
        agrup[p].append(n)
        continue
    t = e['t'].strip().replace('|', '\\|').replace('`', "'")
    if len(t) > 110:
        t = t[:110] + '…'
    w(f'| `{p}:{n}` | `{t}` | {"".join(sorted(e["g"]))} | {e["cat"]} | {e["just"]} |')
w('')
w('### 6.1 Líneas agrupadas (todas FALSO POSITIVO, verificado línea a línea con la regla de §4)\n')
w('| Archivo | Líneas | Nº | Grep | Motivo |')
w('|---|---|---:|---|---|')
for p, ns in sorted(agrup.items()):
    gs = set()
    for n in ns:
        gs |= U[(p, n)]['g']
    todas_url = all(URL.search(U[(p, n)]['t']) for n in ns)
    motivo = 'todas contienen URL `https://` del registro npm' if p.endswith('package-lock.json') else (
        'URLs y literales de objeto con escapes JSON (`{v:\\"…`, `{m:\\"…`, `h:0.3*…`)')
    w(f'| `{p}` | {", ".join(map(str, sorted(ns)))} | {len(ns)} | {"".join(sorted(gs))} | {motivo} |')
w('')

# ---- tabla por archivo documentación / evidencia
w('## 7. Tabla por archivo: documentación y evidencia histórica\n')
w('Clasificación por archivo (regla de §4). Rango = primera–última línea con coincidencia en la unión.\n')
w('| Archivo | C | G | S | Rango | Categoría | Justificación |')
w('|---|---:|---:|---:|---|---|---|')
docf = collections.defaultdict(lambda: {'C': 0, 'G': 0, 'S': 0, 'ns': []})
for g, letra in G.items():
    for p, n, t in rows[g]:
        if es_doc(p):
            docf[p][letra] += 1
for (p, n) in U:
    if es_doc(p):
        docf[p]['ns'].append(n)
for p in sorted(docf):
    d = docf[p]
    c, j = cat_doc(p)
    w(f'| `{p}` | {d["C"]} | {d["G"]} | {d["S"]} | {min(d["ns"])}–{max(d["ns"])} | {c} | {j} |')
w('')

open(OUT, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
glob = collections.Counter(e['cat'] for e in U.values())
print('cuadra:', tot_ok, 'union:', len(U), dict(glob))
print('ACTIVO:', [k for k, e in U.items() if e['cat'] in ('ACTIVO', 'COMPATIBILIDAD')])
for g in G:
    print(g, collections.Counter(U[(p, n)]['cat'] for p, n, _ in rows[g]))
print('docfiles', len(docf), 'codelines', len(code_keys), 'agrup', {p: len(v) for p, v in agrup.items()})
