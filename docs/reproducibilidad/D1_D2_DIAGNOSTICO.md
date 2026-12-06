# D1 / D2 — Diagnóstico técnico y parche mínimo propuesto

2026-12-06 · Rama `ot-hf-r0-preservacion-motor` (HEAD `d09ae83`) · **Ningún código modificado.**
Insumo: `R2_M0/R2_M0_LINEA_BASE.md`. Todas las pruebas de alternativas se hicieron sobre **copias en un directorio temporal**, fuera del repositorio.

Objetivo: recuperar la cadena coordenada → cuenca → parámetros → Tc → Q2.33…Q100 con `hidroflow_cli.py run`.

---

# FASE A — Diagnóstico

## D1 — El CLI se interrumpe en M11 (perfil longitudinal)

| Aspecto | Detalle |
|---|---|
| **Archivo** | `07_TOOLBOX/hidroflow_cli.py` |
| **Líneas** | 320-325 (llamada a M11 en l.322-323; excepción en l.325) |
| **Síntoma** | `KeyError: 'n_quiebres'` en `print(f'OK ({d11}s) Quiebres={r11["perfil"]["n_quiebres"]}')` |
| **Causa raíz** | Contrato roto entre FASE 1 y el CLI. El CLI pasa a M11 `temp/lcp.shp` (cauce del antiguo `longest_flowpath`). Desde el cambio a **HF-GEO-CAP-001**, `pipeline.py` ya no produce ese archivo (comentario literal: *"El cauce principal ya NO depende de longest_flowpath/lcp.shp: lo produce HF-GEO-CAP-001"*). Al no encontrarlo, `mod_11_perfil.ejecutar` devuelve `perfil: {}` y `errores: ['Leer LCP: …']` (l.31-34), y el CLI accede a la clave sin comprobarla. |
| **Consecuencias** | Se aborta todo `run_hidroflow`: **FASE 2 (caudales) y FASE 3 (expediente) no se ejecutan**. Afecta también a `POST /api/caso/ejecutar`, que delega en el CLI. |
| **Defecto hermano** | `express-server.js` l.228 (`/api/expediente/generar`) también llama a M11 con `temp/lcp.shp`. No está en el camino coordenada→Q. |

**Primer commit donde aparece:** `125b88f` (R0, 2026-12-06), el primer commit que versiona estos archivos. Antes no tenían historial en Git; el origen real se reconstruye por fechas de archivo y salidas:

| Evidencia | Fecha |
|---|---|
| `mod_11_perfil.py`, última modificación (sin cambios desde entonces) | 2026-08-02 |
| Última salida con `ContratoCuenca.json` producida por el flujo completo (`07_TOOLBOX/salida_HF-CASE-CIENPESOS`) | 2026-08-22 |
| `hidroflow_cli.py`, última modificación | 2026-08-30 15:50 |
| `mod_06_streamnet.py` (deja de generar `lcp.shp`) | 2026-08-30 22:31 |
| `pipeline.py` y `cap_geo.py` (introducen HF-GEO-CAP-001) | 2026-08-30 22:48 |
| Salidas con `ContratoCuenca.json` posteriores al 2026-08-30 | **ninguna** |

**HIPÓTESIS (alta confianza):** D1 se introdujo el **2026-08-30** con HF-GEO-CAP-001; desde entonces el CLI no completa ninguna corrida.

**Impacto sobre resultados:** ninguno directo sobre Q. M11 solo produce el perfil (`perfil_longitudinal.csv/png`, quiebres), que no entra en el cálculo hidrológico. Pero bloquea la ejecución.

### Hallazgo asociado D1.1 — sentido del cauce CAP
`geojson/cauce_ppal.geojson` (EPSG:4326) está trazado **desde la salida hacia aguas arriba**: empieza en (435345, 692145), que es exactamente el punto `snapped`. `mod_11_perfil` asume divisoria → salida (`z_max_msnm = z_arr[0]`). Prueba sobre copia:

| Entrada a M11 | z_max | z_min | sc_total | quiebres |
|---|---|---|---|---|
| Cauce CAP tal cual | 1479.4 ❌ | 3113.9 ❌ | −0.098 ❌ | 12 |
| Cauce CAP invertido | 3113.9 ✅ | 1479.4 ✅ | 0.098 ✅ | 15 |

### Hallazgo asociado D1.2 — el expediente exige el perfil
`HF_EXPEDIENTE_BUILDER_V1.py` l.56: `_leer_csv_dicts(…/perfil_longitudinal.csv)` abre el archivo sin comprobar que exista. Si solo se tolera el fallo de M11, la FASE 2 correría, pero **la FASE 3 fallaría** con `FileNotFoundError`.

### Alternativas para D1

| Alt. | Cambio | Q | Perfil / expediente | Valoración |
|---|---|---|---|---|
| D1-a | Solo hacer tolerante el `print` de l.325 | Sí | ❌ FASE 3 falla (D1.2) | Insuficiente |
| **D1-b** | En el CLI, antes de M11: generar `temp/lcp.shp` a partir de `geojson/cauce_ppal.geojson`, reproyectado al CRS del `fill.tif` e **invertido** (divisoria → salida). Además, `print` tolerante | Sí | ✅ (probado: 553 puntos, 15 quiebres, sc 0.098) | **Recomendada**: no toca M11, CAP ni el builder |
| D1-c | Modificar `mod_11_perfil` para aceptar GeoJSON en otro CRS y detectar el sentido | Sí | ✅ | Toca un módulo GIS; mayor alcance |

---

## D2 — `hf_hydro_cli.cjs` falla al calcular Tc

| Aspecto | Detalle |
|---|---|
| **Archivo (falla)** | `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs` |
| **Línea (falla)** | 206: `for (const r of tcList) metodosTc[r.m] = +r.min.toFixed(3);` |
| **Archivo (cambio que lo provoca)** | `01_APP/HIDROFLOW/src/services/hidroEngine.js`, `calcTc` (versión preservada en R0) |
| **Síntoma** | `Error: Cannot read properties of null (reading 'toFixed')` |
| **Causa raíz** | Contrato roto entre el motor y su consumidor. `calcTc` fue **realineado a CATALOGO_TC_OFICIAL_001** (8 métodos; aprobado en `docs/governance/HF_TC_ALIGNMENT_VALIDATION_001.md`, 2026-09-04). Ahora 6 métodos usan `p.longitud_cauce_hasta_divisoria` (Lcp_div). `hf_hydro_cli.cjs` nunca se adaptó: arma `params` (l.~192) sin ese campo, así que esos 6 métodos dan `h = NaN → min: null`. Además, **Ventura-Heron devuelve `null` por diseño** ("requiere α y T1 no documentados"). La l.206 no admite `null`. |
| **Por qué no basta con añadir Lcp_div** | Aunque llegue Lcp_div, Ventura-Heron sigue siendo `null` y la l.206 sigue fallando. Hacen falta las dos correcciones. |
| **Fuente válida de Lcp_div** | `07_TOOLBOX/hf_geo/producir_lcp_div.py` (HF-LCP_DIV-PRODUCTION-001): camino de mayor longitud por programación dinámica sobre D8. Validado en `HF_LCP_DIV_VALIDATION_001` (R5-R7 aprobados). Está en Git en `57633c8` (`origin/ot-hf-003-cstate-001a`), pero **no en esta rama**. Su función `producir_lcp_div(dir_temp)` solo lee rásters del caso. Sobre las dos corridas M0 da **15.6665 km** (= `HF_LCP_DIV_001.json`), estable pese al no determinismo de WhiteboxTools (O1). |

**Primer commit donde aparece:** `125b88f` (R0, 2026-12-06), porque los cambios de `hidroEngine.js` nunca se habían commiteado (en `main`, `calcTc` es la versión antigua de 6 métodos y funciona con el CLI). Origen reconstruido:

| Evidencia | Fecha |
|---|---|
| `hf_hydro_cli.cjs`, última modificación | 2026-08-22 |
| Definición de Lcp_div y alineación de Tc aprobadas (`HF_LCP_DIV_DEFINITION_001`, `HF_TC_ALIGNMENT_VALIDATION_001`) | 2026-09-04 |
| `hidroEngine.js`, última modificación (cambio sin commit) | 2026-09-12 20:38 |

**HIPÓTESIS (alta confianza):** D2 existe desde la realineación de `calcTc` (entre 2026-09-04 y 2026-09-12). Quedó **oculto por D1**: el CLI ya no llegaba a la FASE 2.

### Alternativas para D2 (simuladas sobre copias; mismo `parametros.json` de M0)

| Alt. | Cambio | Tc (min) | n métodos | Q2.33 | Q5 | Q10 | Q25 | Q50 | Q100 |
|---|---|---|---|---|---|---|---|---|---|
| Actual R0 | — | — | — | **falla** | | | | | |
| A | Revertir `hidroEngine.js` a `main` | 104.6 | 6 | 133.6 | 165.6 | 192.4 | 227.4 | 253.6 | 280.1 |
| B | Solo tolerar `null` (sin Lcp_div) | 68.5 | 2 | 151.1 | 188.2 | 219.8 | 260.5 | 291.6 | 323.0 |
| **C** | **Lcp_div gobernado (15.6665) + tolerar `null`** | **96.3** | **7** | **136.9** | **169.9** | **197.6** | **233.5** | **260.8** | **288.2** |
| D | Lcp_div := Lcp CAP (16.6131) + tolerar `null` | 99.9 | 7 | 135.4 | 167.9 | 195.2 | 230.7 | 257.4 | 284.3 |
| Referencia histórica `caso_real_001` (2026-08-05; motor y GEO anteriores) | | 98.9 | 6 | 135.7 | 168.4 | 195.7 | 231.3 | 258.1 | 285.1 |

Valoración:
- **A**: vuelve a métodos desaprobados por la gobernanza (Kirpich fuera de catálogo; Pérez-Monteagudo con el bug "10.57/11.23 min" documentado) y descarta una alineación aprobada. ❌
- **B**: promedia solo Giandotti y Bransby-Williams; Tc −31 % y Q100 +13 %. Es la corrección "mínima", pero **produce caudales incorrectos en silencio**. ❌
- **C**: usa la variable definida y validada por el propio proyecto; 7 métodos del catálogo oficial (Ventura excluido por diseño); Q a ±1.1 % de la referencia histórica. ✅ **Recomendada.**
- **D**: aproxima Lcp_div con Lcp, contra la definición formal (`HF_LCP_DIV_DEFINITION_001` §3: *"Esta distinción es la que separa Lcp_div de Lcp"*). ❌

Métodos de Tc con la alternativa C: Témez 226.087 · California Culverts 78.554 · Giandotti 98.201 · SCS-Ranser 80.692 · Johnstone-Cross 100.235 · Bransby-Williams 38.897 · Pérez-Monteagudo 51.423 · Ventura-Heron excluido (`null`).

### Impacto sobre resultados (alternativa C frente a la referencia histórica)

| | Histórico | C | Δ |
|---|---|---|---|
| Tc | 98.9 min | 96.3 min | −2.6 % |
| Q2.33 | 135.7 | 136.9 | +0.9 % |
| Q100 | 285.1 | 288.2 | +1.1 % |

La diferencia **no la introduce el parche**. Viene de dos cambios aprobados antes de esta auditoría: (1) la alineación de Tc al catálogo oficial y (2) la nueva geometría del cauce HF-GEO-CAP-001 (Sc 0.0990 en vez de 0.1057). El parche solo reconecta componentes que ya existen.

### Observaciones secundarias (fuera del parche mínimo)
- **D2.1** `COMPETENCIA_TC` (`hf_hydro_cli.cjs` l.~347-357) usa los nombres antiguos (`Kirpich (1940)`, `California (1942)`, `Giandotti (1934)`…). Con los nombres nuevos del motor, la tabla de competencia del expediente mostrará varios métodos como "no ejecutados". Es cosmético: no cambia Q.
- **D2.2** `HF_TC_ALIGNMENT_VALIDATION_001` advirtió que SCS-Ranser daba 0.385 min con Lcp_div en km. El motor actual ya usa `L_div * 1000` (80.7 min, razonable). Es comportamiento existente; el parche no lo toca.
- **D2.3** El Tc adoptado sigue siendo el promedio simple (decisión existente de `tcSelector.js`). No se toca.

---

# FASE B — Parche mínimo propuesto (NO aplicado)

Alcance: **2 archivos modificados + 2 archivos traídos sin cambios desde `57633c8`**. No se tocan fórmulas, parámetros hidrológicos, WhiteboxTools, CN, IDF, el cálculo de caudales, `mod_11_perfil.py`, `cap_geo.py`, `pipeline.py`, `hidroEngine.js` ni el builder.

## P0 — Traer el productor de Lcp_div (sin modificar)
- `07_TOOLBOX/hf_geo/producir_lcp_div.py`
- `07_TOOLBOX/hf_geo/parametros_gobernado.py` (dependencia de import de la anterior)

Origen: `git show 57633c8:<ruta>`, ya publicado en `origin/ot-hf-003-cstate-001a`. Ambos son idénticos al contenido rastreado en `D:\HidroFlow` (estado limpio).

## P1 — `07_TOOLBOX/hidroflow_cli.py` (D1 + producción de Lcp_div por caso)

```diff
@@ run_hidroflow(), dentro de `if ok1:` antes de M11 (l.~320)
+        # D1: M11 requiere temp/lcp.shp; desde HF-GEO-CAP-001 el cauce lo produce CAP
+        # (geojson/cauce_ppal.geojson, EPSG:4326, trazado salida->aguas arriba).
+        # Se deriva lcp.shp en el CRS del MDT y en sentido divisoria->salida.
+        import geopandas as gpd, rasterio
+        from shapely.geometry import LineString
+        with rasterio.open(geo_temp / 'fill.tif') as _ds:
+            _crs = _ds.crs
+        _cauce = gpd.read_file(geo_dir / 'geojson' / 'cauce_ppal.geojson').to_crs(_crs)
+        _cauce.geometry = [LineString(list(g.coords)[::-1]) for g in _cauce.geometry]
+        _cauce[['geometry']].to_file(geo_temp / 'lcp.shp')
@@ l.325
-        print(f'OK ({d11}s) Quiebres={r11["perfil"]["n_quiebres"]}')
+        if r11.get('errores'):
+            print(f'ERROR ({d11}s) {r11["errores"]}')
+        else:
+            print(f'OK ({d11}s) Quiebres={r11["perfil"]["n_quiebres"]}')
+
+        # D2: Lcp_div por caso (HF_LCP_DIV_DEFINITION_001) para hf_hydro_cli
+        from hf_geo.producir_lcp_div import producir_lcp_div
+        _ld = producir_lcp_div(str(geo_temp), caso_id=out.name)
+        (geo_dir / 'lcp_div.json').write_text(
+            json.dumps(_ld['resultado'], ensure_ascii=False, indent=2, sort_keys=True),
+            encoding='utf-8')
+        print(f'  [Lcp_div] {_ld["lcp_div_km"]} km')
```
Lcp_div se escribe en un archivo **separado** (`hf_geo/lcp_div.json`, por caso), **no** dentro de `parametros.json`: así el hash de referencia de M0 no cambia y no se escribe en `datos_gobernados/`, que es global.

## P2 — `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs` (D2)

```diff
@@ tras la lectura opcional de iss_susceptibilidad (l.~185-190), mismo patrón
+  // D2: Lcp_div por caso (producido por hidroflow_cli -> producir_lcp_div)
+  const lcpDivPath = path.join(path.dirname(entradaPath), 'lcp_div.json');
+  if (!fs.existsSync(lcpDivPath)) {
+    throw new Error(`Falta ${lcpDivPath}: Lcp_div es obligatorio para calcTc (HF_LCP_DIV_DEFINITION_001)`);
+  }
+  const lcpDiv = JSON.parse(fs.readFileSync(lcpDivPath, 'utf-8')).valor_km;
@@ params (l.~192)
-    cota_mayor_cauce: cotaMayor, cota_menor_cauce: cotaMenor, CN: cnBaseInput,
+    cota_mayor_cauce: cotaMayor, cota_menor_cauce: cotaMenor, CN: cnBaseInput,
+    longitud_cauce_hasta_divisoria: lcpDiv,
@@ l.206
-  for (const r of tcList) metodosTc[r.m] = +r.min.toFixed(3);
+  for (const r of tcList) if (r.min != null) metodosTc[r.m] = +r.min.toFixed(3);
```
Si falta Lcp_div, el CLI **falla de forma explícita**, sin respaldo silencioso. Así se evita que la alternativa B vuelva por la puerta de atrás.

## Tamaño del parche
| Archivo | Tipo | Líneas aprox. |
|---|---|---|
| `hidroflow_cli.py` | modificado | +20 / −1 |
| `hf_hydro_cli.cjs` | modificado | +8 / −1 |
| `hf_geo/producir_lcp_div.py` | traído de `57633c8`, sin cambios | nuevo en la rama |
| `hf_geo/parametros_gobernado.py` | traído de `57633c8`, sin cambios | nuevo en la rama |

## Plan de verificación (tras aplicar, antes del commit)
1. Ejecutar `hidroflow_cli.py run` con las entradas de `caso_real_001` dos veces. El código de salida debe ser 0 y las tres fases deben marcar OK.
2. `parametros.json` normalizado = `09a1b921…5707ab` (M0): la FASE 1 no cambia.
3. `lcp_div.json` → `valor_km = 15.6665` en ambas corridas.
4. `ContratoCuenca.json`: Tc = 96.3 min, 7 métodos; Q = 136.9 / 169.9 / 197.6 / 233.5 / 260.8 / 288.2 (alternativa C), idéntico entre las dos corridas (hash normalizado).
5. `perfil_longitudinal.csv` con z_max ≈ 3113.9 y z_min ≈ 1479.4.
6. Se genera `expediente.md`.
7. El hash normalizado de `ContratoCuenca.json` queda como **línea base de caudales** para M6 de R2.

## Riesgos del parche
| Riesgo | Mitigación |
|---|---|
| Los Q cambian respecto al histórico (+0.9…1.1 %) | Está documentado arriba; el cambio lo explican alineaciones ya aprobadas, no el parche |
| `producir_lcp_div` depende de `flowdir`/`flowacc`, que varían entre corridas (O1) | Verificado: 15.6665 en ambas corridas M0; el paso 3 lo revalida |
| La inversión del cauce supone que CAP siempre traza salida → aguas arriba | Se puede verificar con la primera coordenada = punto `snapped`; si no coincide, aplicar la inversión de forma condicional (ajuste menor) |
| `/api/geo/caracterizar` (vía `hf_geo_bridge`) no pasa por el CLI y no genera `lcp_div.json` | Fuera del camino coordenada→Q del CLI; se documenta como pendiente. `/api/caso/ejecutar` sí queda cubierto |
