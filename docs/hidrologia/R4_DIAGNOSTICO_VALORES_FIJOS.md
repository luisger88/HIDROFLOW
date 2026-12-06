# R4 — Diagnóstico de valores fijos (La Iguana) en el motor coordenada → Q

2026-12-06 · Rama `ot-hf-r0-preservacion-motor` · HEAD `64f6ad0` (verificado) · **Solo diagnóstico: ningún archivo de código modificado.**
Contexto: `docs/reproducibilidad/HITO_H1_RECUPERACION_MOTOR.md`, `D1_D2_DIAGNOSTICO.md`, `R3_CLON_LIMPIO.md`.

**Pregunta central:** para una cuenca distinta de La Iguana, ¿el motor calcula Q con parámetros de esa cuenca o arrastra valores fijos de La Iguana?

## Respuesta corta

**Mitad y mitad.** La **geometría** (área, Lcp, Lcp_div, cotas, Sc, dH) **sí se calcula** con el DEM de la cuenca pedida. La **lluvia y las pérdidas no**: si el usuario no dice otra cosa, cualquier cuenca recibe la **estación IDF de La Iguana** (SAN CRISTOBAL, ubicada *dentro* de La Iguana), el **CN 88 y el 15 % impermeable** de `caso_real_001`, y un `ContratoCuenca.json` que se llama **`La_Iguana_PC80`**. Además, Lcp_div **asume celdas de 30 m** (las del DEM con que se validó La Iguana): con otro DEM, el Tc y la Q cambian sin aviso.

Comprobado ejecutando el motor actual, sin modificarlo, sobre tres cuencas distintas (§5.2): las tres salen con `nombre: La_Iguana_PC80`, estación SAN CRISTOBAL, CN efectivo 89,5 y un expediente que dice *"La cuenca La Iguana (PC_80) tiene un área de 5.02 km²…"*.

| Valor fijo de La Iguana | ¿Afecta Q? | Efecto medido en otras cuencas (§4) |
|---|---|---|
| Estación IDF por defecto SAN CRISTOBAL | **Sí** | Q100 de +18 % a +37 % frente a la estación más cercana (V1, V2); −10 % en V3 |
| CN 88 y 15 % impermeable por defecto | **Sí** | Factor ×1,6 a ×4 sobre Q si la cuenca real tiene CN 70-79 (ilustrativo) |
| Paso de Lcp_div fijo en 30 m | **Sí** (si el DEM no es de 30 m) | La Iguana con ALOS 12,5 m: Lcp_div 37,7 km en vez de ~15,7; Tc +79 %; Q100 −20 % |
| Respaldos geométricos (50,67 km², 15,67 km, 3142, 1479, 3135 m) | Solo si falta un campo | Q de La Iguana en otra cuenca, en silencio |
| Nombre `La_Iguana_PC80` en el contrato y textos del expediente | No | Trazabilidad falsa |
| Pendiente de cuenca 34 % | No (solo `decision_tree.json`) | Se reporta 34 % en todas las cuencas |

---

## 1. `caso_real_001` **es** la cuenca de La Iguana

### 1.1 Evidencia

| # | Evidencia | Archivo |
|---|---|---|
| E1 | "Caso `caso_real_001` (La Iguana, PC80)" | `docs/reproducibilidad/HITO_H1_RECUPERACION_MOTOR.md:73` |
| E2 | "`07_TOOLBOX/caso_real_001/hf_geo/geojson/` \| La Iguana" | `docs/interface/HF_UI_05_PREFLIGHT_AUDIT.md:96` |
| E3 | Punto de `caso_real_001`: lon −75.5852, lat 6.2624, tomado de su `pour_point.shp` (EPSG:32618 435266.78, 692247.04) | `docs/reproducibilidad/R2_M0/R2_M0_LINEA_BASE.md:11` |
| E4 | La corrida de referencia (R3b) da área **50,6718 km²**, Hmax **3142,3**, Hcmin **1479,4**, Lcp_div **15,6665 km**, outlet `[1065, 981]` | `10_LOGS/R3b/run_cli/hf_geo/parametros.json` y `lcp_div.json` (locales) |
| E5 | Los datos gobernados de `La_Iguana_PC80` tienen **exactamente** esos valores: área 50,6718 (`HF_TC_001.json:5`, `HF_QP_001.json:4`), Hmax 3142,3 y outlet `[1065, 981]` (`HF_DH_001.json:3`), Lcp_div 15,6665 (`HF_SC_001.json`) | `07_TOOLBOX/datos_gobernados/` |
| E6 | `HF_EXPEDIENTE_001.json:11`: "Quebrada La Iguana, Medellín (Valle de Aburrá)", con área 50,6718 | `07_TOOLBOX/datos_gobernados/HF_EXPEDIENTE_001.json` |
| E7 | Los respaldos de `hf_hydro_cli.cjs:175-180` (50,67 km², 15,67 km, 3142, 1479, 3135 m) son los valores redondeados de La Iguana | `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs` |
| E8 | La estación por defecto, SAN CRISTOBAL (lat 6.2814, lon −75.6363), queda **dentro** de la cuenca de `caso_real_001`, a 1,1 km de su centroide (−75.6392, 6.2912) | `hf_hydro_cli.cjs:16` + `cuenca.geojson` de R3b (cálculo §5.2) |

**Conclusión:** `caso_real_001` es La Iguana en su punto de control PC80. Es el **único** caso con el que se han validado H1, R2 y R3.

### 1.2 Por qué la validación actual no puede detectar valores fijos de La Iguana

Los criterios de H1/R2/R3 (`HITO_H1…:137-142`, `R3_CLON_LIMPIO.md` §4) son **pruebas de regresión**: comprueban que `parametros.json` y `ContratoCuenca.json` de La Iguana dan **el mismo hash** que antes. Eso detecta cambios, no generalidad. En el único caso probado, cada valor fijo coincide con el valor correcto:

| Valor fijo | Por qué pasa la prueba en La Iguana |
|---|---|
| Estación SAN CRISTOBAL | Es la estación de La Iguana (está dentro de la cuenca). Fija y correcta coinciden. |
| CN 88, AMC II, 15 % impermeable | Son las entradas con las que se construyó la línea base (`R2_M0_LINEA_BASE.md:13`). Además, el comando de prueba las pasa explícitamente. |
| Respaldos 50,67 / 15,67 / 3142 / 1479 / 3135 | Nunca se activan: `parametros.json` trae todos los campos. Si se activaran, darían casi los mismos números. |
| `nombre: 'La_Iguana_PC80'` | Es el nombre correcto de ese caso, y está *dentro* del hash de referencia. |
| Paso de 30 m en Lcp_div | El DEM de la prueba (Copernicus GLO30) tiene exactamente 30 m. |
| Pendiente de cuenca 34 % | No entra en Q ni en el hash de caudales. |
| Duración de tormenta 3 h | No es "de La Iguana" de forma demostrable, pero tampoco se puede cuestionar con un solo caso. |

Una prueba con un solo caso no puede distinguir *"el motor calcula X para esta cuenca"* de *"el motor usa siempre el X de esta cuenca"*. Ya estaba advertido como riesgo R-5 y R-8 de H1. Hace falta al menos una cuenca **con otra estación cercana, otro tamaño y otro DEM** (§5.2).

---

## 2. Inventario de valores fijos que intervienen en el cálculo de Q

Camino real de `hidroflow_cli.py run`: `hf_geo.cli delimitar` (M01-M06 + CAP) → M08/M10/M11 (no entran en Q) → `producir_lcp_div` → `hf_hydro_cli.cjs` (usa `hidroEngine.js`: `calcCNdinamico`, `calcRetencionSCS`, `calcTc`, `resumirTc`, `calcLluviaEfectiva`) → expediente (no entra en Q).

Columnas: **Hoy** = calculado / fijo / respaldo (solo si falta el dato) / entrada con valor por defecto. **Q** = si cambia los caudales. **Clase** = §3.

### 2.1 Geometría (HF-GEO)

| ID | Archivo:línea | Valor | Qué representa | De dónde debería salir | Hoy | Q | Clase |
|---|---|---|---|---|---|---|---|
| G1 | `07_TOOLBOX/hf_geo/cap_geo.py:229` | `n_pix·res_x·res_y/1e6` | Área de la cuenca | Geometría (DEM) | **Calculado** | Sí | — (correcto) |
| G2 | `cap_geo.py:150-152`, `:260-262` | max/min del DEM | Cotas del cauce y de la cuenca | Geometría | **Calculado** | Sí | — |
| G3 | `cap_geo.py:272` | `dh_cauce/(lcp·1000)` | Sc | Geometría | **Calculado** | Sí | — |
| G4 | `cap_geo.py:144` | `EPSG:32618` | CRS para medir Lcp (UTM 18N) | Constante de proyección | Fijo | Sí (Lcp) | REGIONAL VÁLIDO (lon −78° a −72°) |
| G5 | `cap_geo.py:147` | `111.32` km/° | Respaldo si falla la reproyección | Constante geodésica | Respaldo | Solo si falla | CONSTANTE FÍSICA |
| G6 | `cap_geo.py:229`, `:242` (implícito) | resolución en metros | Supone DEM en CRS **proyectado** en metros | Metadatos del DEM | Supuesto | Sí | INDETERMINADO (falta validar el CRS) |
| G7 | `hf_geo/mod_04_snap.py:67` (y `:72`) | `snap_dist = 200` m (30 m si hay drenaje adoptado) | Radio para ajustar el punto al cauce | Entrada del usuario / criterio documentado | Fijo | Sí (puede saltar a un cauce mayor) | INDETERMINADO |
| G8 | `hf_geo/cli.py:24`, `pipeline.py:15` | `umbral = 500` celdas | Umbral de red de drenaje | Criterio regional | Fijo | **No** (solo `dd` y streamnet; CAP no lo usa) | REGIONAL VÁLIDO |
| G9 | `cap_geo.py:242` | `0.82` | Corrección del perímetro escalonado | Constante de método | Fijo | No (solo `kc`) | CONSTANTE DE MÉTODO |
| G10 | `hidroflow_cli.py:312`, `:338` | `50` clases; `30.0`, `200.0` | Hipsometría (M08), perfil (M11) | Criterio de método | Fijo | No | CONSTANTE DE MÉTODO |

### 2.2 Lcp_div

| ID | Archivo:línea | Valor | Qué representa | De dónde debería salir | Hoy | Q | Clase |
|---|---|---|---|---|---|---|---|
| L1 | `hf_geo/producir_lcp_div.py:33-36` | `_DIST_M = 30.0` y `30.0·√2` | Longitud de cada paso D8 | **Resolución del DEM** (`res`, que el propio módulo lee en `:116`) | **Fijo** | **Sí** (6 de 7 métodos de Tc) | **DATO DE LA IGUANA** (de su DEM, Copernicus 30 m) |
| L2 | `producir_lcp_div.py:138` | `"HF_MDT_OPERATIVO_001 (DEM_Copernicus_GLO30_Aburra.tif)"` | Trazabilidad del MDT | Ruta/nombre del DEM usado | Fijo | No | DATO DE LA IGUANA (texto; riesgo R-9 de H1) |
| L3 | `producir_lcp_div.py:108`, `:172` | `caso_id="iguana_pc80"` | Identificador de caso por defecto | Nombre del caso | Por defecto (el CLI pasa `out.name`, `hidroflow_cli.py:348`) | No | DATO DE LA IGUANA (inactivo en el CLI) |
| L4 | `producir_lcp_div.py:119-120` | outlet = máxima acumulación en la cuenca | Punto de salida | Geometría | Calculado | Sí | — |

### 2.3 Tiempo de concentración (`hidroEngine.js` y su llamada)

| ID | Archivo:línea | Valor | Qué representa | De dónde debería salir | Hoy | Q | Clase |
|---|---|---|---|---|---|---|---|
| T1 | `hidroEngine.js:205-237` | Coeficientes de Témez, California, Giandotti, SCS-Ranser, Johnstone-Cross, Bransby-Williams, Pérez-Monteagudo | Fórmulas empíricas de Tc | `CATALOGO_TC_OFICIAL_001` (Contrato 260-2022, AMVA) | Fijo | Sí | CONSTANTE DE MÉTODO; catálogo = REGIONAL VÁLIDO (Valle de Aburrá) |
| T2 | `hidroEngine.js:227` | Ventura-Heron `h: null` | Método excluido (α y T1 sin calibrar) | Parámetros regionales | Fijo (excluido) | Sí (no participa) | REGIONAL (pendiente) |
| T3 | `hidroEngine.js:252-283` (+ `hf_hydro_cli.cjs:215`) | Promedio aritmético | Tc adoptado | Criterio de adopción (`tcSelector.js`) | Fijo | Sí | REGIONAL VÁLIDO (decisión de catálogo) |
| T4 | `hf_hydro_cli.cjs:199-204` | `area`, `lcp`, `cota_*`, `lcpDiv` | Insumos de Tc | `parametros.json` + `lcp_div.json` | **Calculado** (con los respaldos de O1) | Sí | — |
| T5 | `hf_hydro_cli.cjs:182`, `:184-189` | `pendCuencaPct = 34` | Pendiente media de la cuenca (%) | Geometría (pendiente media del DEM) | **Fijo siempre**: `iss_susceptibilidad_sedimentaria.json` no se genera en el CLI (no está en `R3b/run_cli/hf_geo`) | **No**: `calcTc` no usa `pendiente_cuenca` (`hidroEngine.js:196-238`); solo va a `decision_tree.json` (`:643`) | **DATO DE LA IGUANA** (sin efecto en Q) |

### 2.4 CN y pérdidas

| ID | Archivo:línea | Valor | Qué representa | De dónde debería salir | Hoy | Q | Clase |
|---|---|---|---|---|---|---|---|
| C1 | `hidroflow_cli.py:457`; `hf_hydro_cli.cjs:157`; `express-server.js:488` | **CN = 88** | CN base (CNII) | Coberturas (M12) + HSG, o el usuario | **Entrada con valor por defecto** | **Sí** | **DATO DE LA IGUANA** (por defecto) / ENTRADA DEL USUARIO |
| C2 | `hidroflow_cli.py:459`; `hf_hydro_cli.cjs:159`; `express-server.js:489` | **15 %** impermeable | Fracción impermeable | Coberturas (clase urbana) o el usuario | Entrada con valor por defecto | **Sí** | **DATO DE LA IGUANA** (por defecto) / ENTRADA DEL USUARIO |
| C3 | `hidroflow_cli.py:458`; `hf_hydro_cli.cjs:158`; `express-server.js:490` | AMC `II` | Humedad antecedente | Usuario / SIATA (`derivarAMCDesdeSIATA`) | Entrada con valor por defecto | Sí | ENTRADA DEL USUARIO (II es la condición normal de diseño) |
| C4 | `hidroEngine.js:20-23` | 25400, λ = 0,2, CN 30-98 | SCS-CN: S, Ia, límites | TR-55 | Fijo | Sí | CONSTANTE DE MÉTODO |
| C5 | `hidroEngine.js:43`, `:50` | 4,2/(10+0,058·CN); 23/(10+0,13·CN) | Conversión AMC I/III | Chow et al. | Fijo | Sí (si AMC ≠ II) | CONSTANTE DE MÉTODO |
| C6 | `hidroEngine.js:71`, `:98` | CN impermeable = 98 | CN de superficies selladas | TR-55 | Fijo | Sí | CONSTANTE DE MÉTODO |
| C7 | `hidroEngine.js:85` | CN = 75 si `cnBase` no es número | Respaldo | — | Respaldo (inalcanzable desde el CLI) | No | INDETERMINADO |

### 2.5 Lluvia de diseño

| ID | Archivo:línea | Valor | Qué representa | De dónde debería salir | Hoy | Q | Clase |
|---|---|---|---|---|---|---|---|
| P1 | `hf_hydro_cli.cjs:15-34` | `ESTACIONES_EPM`: k, n, c de 9 estaciones (SAN CRISTOBAL … NIQUIA) | Curvas IDF `I = k/(c+d)^n` | Curvas IDF EPM 2025 (Gumbel 2000-2023, `HF_IDF_001.json`) | Fijo (tabla) | Sí | **REGIONAL VÁLIDO** (Valle de Aburrá, §3.1). CUCARACHO y NIQUIA son `fuente:"REF"` (estimadas) |
| P2 | `hf_hydro_cli.cjs:160`; `hidroflow_cli.py:460`, `:385-388` | **`'SAN CRISTOBAL'`** | Estación IDF adoptada | Geometría: estación(es) que cubren la cuenca (cercanía/Thiessen) o el usuario | **Por defecto, en silencio** | **Sí** | **DATO DE LA IGUANA** |
| P3 | `hf_hydro_cli.cjs:218-221` | Nombre desconocido → SAN CRISTOBAL | Respaldo ante una errata ("Villa Hermosa" ≠ "VILLA HERMOSA") | Error explícito | Respaldo (solo un `console.log`) | **Sí** | **DATO DE LA IGUANA** |
| P4 | `hidroflow_cli.py:367-374`; `express-server.js:519-527` | Estación del `ContratoCuenca.json` previo | Precedencia "estación adoptada" | Decisión registrada con su criterio | Hereda | Sí | INDETERMINADO: un SAN CRISTOBAL puesto **por defecto** se vuelve "adoptado" en la siguiente corrida |
| P5 | `hf_hydro_cli.cjs:13` | Comentario "19 estaciones" | — | — | — | No | Inconsistencia: la tabla tiene 9; `HF_IDF_001.json` cita "20 Estaciones EPM 2025" |
| P6 | `hf_hydro_cli.cjs:66-68` (usado en `:88`, `:229`) | Polinomio `distPolyQ1` (5.º grado) | Distribución temporal EPM_Q1 (GT-AS-004) | Norma EPM | Fijo | Sí | REGIONAL VÁLIDO (territorio EPM). Nota: `distPolyQ1(100) = 99,51 %`, la tormenta pierde 0,5 % |
| P7 | `hf_hydro_cli.cjs:59-64` | Tabla `DIST_TEMPORAL_Q1` | Misma distribución, tabulada | — | Fija, **no se usa** (`distType="EPM_Q1"` → polinomio) | No | REGIONAL VÁLIDO |
| P8 | `hf_hydro_cli.cjs:162` | **Duración = 3 h** | Duración de la tormenta de diseño | Criterio hidrológico ligado a Tc (`HF_PE_001.json` usa D = Tc) | Fijo | **Sí** | **INDETERMINADO** (no se puede atribuir a La Iguana; ver §4.5) |
| P9 | `hf_hydro_cli.cjs:161` | **dt = 5 min** | Paso de cálculo | Criterio ligado a tp (p. ej. dt ≤ 0,29·tp) | Fijo | Sí (+3 % a +6 % con dt = 1) | INDETERMINADO |
| P10 | `hf_hydro_cli.cjs:224` | Tr = 2,33 · 5 · 10 · 25 · 50 · 100 | Períodos de retorno | Norma / usuario | Fijo | Define qué Q se publican | ENTRADA DEL USUARIO (normativa) |
| P11 | `hf_hydro_cli.cjs:46-53` | Interpolación log-log entre Tr | Tr no tabulados | Método | Fijo, inactivo (los 6 Tr están tabulados) | No | CONSTANTE DE MÉTODO |

### 2.6 Hidrograma unitario y convolución

| ID | Archivo:línea | Valor | Qué representa | De dónde debería salir | Hoy | Q | Clase |
|---|---|---|---|---|---|---|---|
| H1 | `hf_hydro_cli.cjs:114` | `tp = 0,5·Δt + 0,6·Tc` | Tiempo al pico SCS | NRCS NEH-630 | Fijo | Sí | CONSTANTE DE MÉTODO |
| H2 | `hf_hydro_cli.cjs:114` | `qp = 2,08·A/tp` | Caudal pico del HU | NRCS (factor 484 en SI) | Fijo | No en la práctica: `normalizarHUaMm` reescala el HU a 1 mm | CONSTANTE DE MÉTODO |
| H3 | `hf_hydro_cli.cjs:115`, `:118` | 2,67; +12; exponente 2,208; −1,3 | Forma del HU adimensional | Aproximación del HU SCS | Fijo | Sí (forma) | CONSTANTE DE MÉTODO |
| H4 | `hf_hydro_cli.cjs:103` | `A·1000` | m³ por mm de escorrentía | Física (1 mm × 1 km² = 1000 m³) | Fijo | Sí | CONSTANTE FÍSICA |
| H5 | `hf_hydro_cli.cjs:231` | `area` de `parametros.json` | Área del HU | Geometría | **Calculado** | Sí | — |

### 2.7 Respaldos geométricos en HF-HYDRO

En JavaScript, `x || valor` usa el respaldo si `x` falta, es `null` **o vale 0**.

| ID | Archivo:línea | Valor | Qué representa | Debería | Hoy | Q | Clase |
|---|---|---|---|---|---|---|---|
| O1 | `hf_hydro_cli.cjs:175` | `50.67` | Área (km²) | `parametros.json → cuenca.area_km2` o error | Respaldo | **Sí**, si se activa | **DATO DE LA IGUANA** |
| O2 | `:176` | `15.67` | Lcp (km) | `cauce_principal.lcp_km` | Respaldo | Sí | **DATO DE LA IGUANA** |
| O3 | `:177` | `3142` | Hmax (msnm) | `relieve.hmax_msnm` | Respaldo | Sí (dH) | **DATO DE LA IGUANA** |
| O4 | `:178` | `1479` | Hmin (msnm) | `relieve.hmin_msnm` | Respaldo | Sí (dH) | **DATO DE LA IGUANA** |
| O5 | `:179` | `3135` | Cota mayor del cauce | `cauce_principal.cota_max_cauce_msnm` | Respaldo | Sí (Sc) | **DATO DE LA IGUANA** |
| O6 | `:180` | `1479` | Cota menor del cauce | `cauce_principal.cota_min_cauce_msnm` | Respaldo | Sí (Sc) | **DATO DE LA IGUANA** |
| O7 | `:268` | `0.106` | Pendiente del cauce que se reporta | `cauce_principal.pendiente_cauce_m_m` | Respaldo | No (solo informe) | **DATO DE LA IGUANA** |

Estos respaldos violan la regla C-01 que el propio proyecto ya escribió en `07_TOOLBOX/hf_geo/parametros_gobernado.py:2-16`: *"NO existe fallback silencioso a la geometría histórica de La Iguaná"*.

### 2.8 Identidad y textos (no cambian Q)

| ID | Archivo:línea | Valor | Clase |
|---|---|---|---|
| X1 | `hf_hydro_cli.cjs:264` | `nombre: 'La_Iguana_PC80', id: 'iguana_pc80'`, para **toda** cuenca | **DATO DE LA IGUANA** |
| X2 | `hf_hydro_cli.cjs:283` | `metodosCompetentes` con nombres antiguos (Kirpich…) | INDETERMINADO (riesgo R-6 de H1) |
| X3 | `hf_hydro_cli.cjs:554`, `:631` | "área 0.49 km²" (texto fijo del Racional) | DATO DE OTRO CASO |
| X4 | `hf_hydro_cli.cjs:675` | "caso Cien Pesos" | DATO DE OTRO CASO |
| X5 | `07_TOOLBOX/HF_EXPEDIENTE_BUILDER_V1.py:256`, `:317-318`, `:376`, `:396`, `:401`, `:436` | Narrativa de La Iguana (Milonita de La Iguana, Fallas Romeral, KP_04/KP_05, Contrato 260-2022) | **DATO DE LA IGUANA** (el CLI pasa `--cuenca out.name`, pero los párrafos están escritos a mano) |
| X6 | `HF_EXPEDIENTE_BUILDER_V1.py:41`, `:470` | Nombre por defecto `La_Iguana_PC80` | DATO DE LA IGUANA (inactivo desde el CLI) |
| X7 | `hidroEngine.js:401`, `:419`, `:434` | "San Cristóbal" y CN 75 en `resumenMotorHidrologico` | DATO DE LA IGUANA / INDETERMINADO. Fuera del camino del CLI (lo usa la app) |

### 2.9 Datos gobernados (`07_TOOLBOX/datos_gobernados/*`)

Los 13 `HF_*.json` son el **expediente gobernado de La Iguana** (`"caso": "La_Iguana_PC80"` en todos). **El camino coordenada → Q no lee ninguno.** Solo `producir_lcp_div.main()` *escribe* `HF_LCP_DIV_001.json` (`producir_lcp_div.py:179-188`), y el CLI no llama a `main()`. Aun así:

- No sirven como valores por defecto para otra cuenca, y R4 no debe empezar a leerlos.
- Muestran que **ni siquiera para La Iguana** los valores por defecto del CLI son los gobernados. `HF_CN_001.json` da **CN = 79,07** (coberturas + HSG C), no 88. `HF_PE_001.json` usa **duración = Tc** (P100 = 75,3 mm), no 3 h. Por eso `HF_QP_001.json` publica Q100 = 315,8 m³/s y el motor 288,2. CN 88 / 15 % son las entradas *históricas* de `caso_real_001`, no un dato gobernado.
- `HF_IDF_001.json` es la fuente válida de los k-n-c de SAN CRISTOBAL. Coinciden con `hf_hydro_cli.cjs:17`.

---

## 3. Clasificación

### 3.1 Área de cobertura de los parámetros regionales

| Parámetro regional | Cobertura en la que es válido |
|---|---|
| Curvas IDF (P1) | **Valle de Aburrá**: las 9 estaciones van de lat 6,053 (Caldas) a 6,346 (Niquía) y de lon −75,660 (San Antonio de Prado) a −75,546 (Niquía). Fuera de esa envolvente, la IDF es una extrapolación. |
| Distribución EPM_Q1 (P6) | Territorio de la norma EPM GT-AS-004 (área de servicio de EPM, Valle de Aburrá). |
| Catálogo de Tc (T1-T3) | `CATALOGO_TC_OFICIAL_001`, Contrato 260-2022 (AMVA): cuencas de montaña del Valle de Aburrá. |
| CRS EPSG:32618 (G4) | UTM 18N: lon −78° a −72° (todo el Valle de Aburrá). |
| DEM Copernicus disponible | Lon −75,85 a −75,20, lat 5,85 a 6,55 (`DEM_Copernicus_GLO30_Aburra.tif`, EPSG:32618, 30 m). **Es más amplio que la cobertura IDF**: hay cuencas delimitables sin ninguna estación representativa. |

### 3.2 Resumen

| Clase | IDs |
|---|---|
| **CONSTANTE FÍSICA / DE MÉTODO** | G5, G9, G10, T1 (coeficientes), C4, C5, C6, P11, H1, H2, H3, H4 |
| **PARÁMETRO REGIONAL VÁLIDO** (Valle de Aburrá, §3.1) | G4, G8, T1 (catálogo), T2, T3, P1, P6, P7 |
| **DATO DE LA IGUANA** (error en otras cuencas) | **Afectan Q:** P2, P3, C1, C2 (por defecto), L1 (DEM del caso), O1-O6 (si se activan). **No afectan Q:** T5, O7, X1, X5, X6, L2, L3 |
| **ENTRADA DEL USUARIO** | C1, C2 (cuando se pasan explícitamente), C3, P10 |
| **INDETERMINADO** | G6, G7, P4, P8, P9, C7, X2, X7 |
| Calculado desde la cuenca (correcto) | G1, G2, G3, L4, T4, H5 |

---

## 4. Efecto de cada DATO DE LA IGUANA sobre Q en otra cuenca

Cifras medidas con el motor **sin modificar**, ejecutado sobre copias de salida en un directorio temporal (§5.2). Los CN 79 y 70 son **ilustrativos**: no se conoce el CN real de V1-V3.

### 4.1 P2/P3 — Estación IDF SAN CRISTOBAL por defecto

**Mecanismo:** la intensidad entra de forma lineal en P y de forma más que lineal en Pe (SCS-CN). SAN CRISTOBAL está en el occidente alto (1890 msnm) y es de las más intensas de la tabla. Sus k son de 53,8 a 92,1. VILLA HERMOSA tiene de 44,7 a 73,8.

| Cuenca (estación más cercana al centroide) | Q100 con SAN CRISTOBAL | Q100 con la más cercana | Diferencia | Q2.33 SC / cercana |
|---|---|---|---|---|
| V1 ≈ 5 km² (AYURA, 5,0 km) | 37,2 | 31,5 | **+18 %** | 17,0 / 12,3 (+38 %) |
| V2 ≈ 35 km² (VILLA HERMOSA, 5,0 km) | 214,0 | 156,7 | **+37 %** | 100,8 / 71,2 (+42 %) |
| V3 ≈ 103 km² (CALDAS, dentro de la cuenca) | 508,2 | 562,6 | **−10 %** | 244,7 / 245,9 |

**Sentido:** depende de la ubicación. En el oriente y el sur del valle, **sobrestima** de 20 % a 40 %. Cerca de Caldas, **subestima** cerca de 10 %. **Orden de magnitud:** ±10 % a ±40 % en Q. Una errata en el nombre (P3) produce el mismo efecto sin error: con "Villa Hermosa" en minúsculas se obtiene exactamente el Q de SAN CRISTOBAL.

**Reemplazo:**
- Lo que debe salir de la corrida: `ContratoCuenca.json → hidrogramas.estacion_idf` más un campo nuevo, `hidrogramas.criterio_estacion` (`usuario` | `geometria_cercania` | `geometria_thiessen` | `por_defecto`), con la distancia.
- Insumo geométrico: centroide (o polígono) de `geojson/cuenca.geojson`. `parametros.json` no lo publica todavía: proponer `cuenca.centroide_wgs84`.

### 4.2 C1/C2 — CN 88 y 15 % impermeable por defecto

**Mecanismo:** CN 88 con 15 % impermeable da CN efectivo **89,5** (S = 29,8 mm, Ia = 6 mm). Es un valor de cuenca urbana o arcillosa. Para lluvias de 50 a 85 mm, Pe es muy sensible a S.

| Cuenca | CN 88 / 15 % (por defecto) | CN 79 / 0 % (ilustr.) | CN 70 / 0 % (ilustr.) |
|---|---|---|---|
| V2: Q2.33 / Q100 | 100,8 / 214,0 | 49,6 / 130,6 | 25,1 / 82,5 |
| V3: Q2.33 / Q100 | 244,7 / 508,2 | 125,1 / 321,8 | 64,1 / 207,8 |

**Sentido:** en cuencas menos urbanizadas o con suelos B, **sobrestima** Q. **Orden de magnitud:** ×1,6 a ×2,6 en Q100 y ×2 a ×4 en Q2.33. Es el valor fijo de mayor efecto. Para La Iguana, el CN gobernado (79,07) también daría Q menores que los de la línea base.

**Reemplazo:**
- Lo que debe salir de la corrida: `ContratoCuenca.json → cn.cnBase` y `cn.porcentajeImpermeable`, con un campo `cn.fuente` (`usuario` | `coberturas_M12_HSG`).
- Insumo: `coberturas.json` (M12, `hf_geo/mod_12_coberturas.py`, activable con `--cobertura`) más HSG (como en `HF_HSG_001.json`).
- Mientras no exista ese insumo, **sin valor por defecto**: el usuario debe declararlo y el contrato debe registrar que lo declaró.

### 4.3 L1 — Paso D8 de 30 m en Lcp_div

**Mecanismo:** `flujo_longitud` suma 30 m (o 42,4 m en diagonal) por celda, sea cual sea el DEM. Con ALOS 12,5 m, cada paso mide 2,4 veces más de lo real. Lcp_div entra con exponentes de 0,38 a 0,77 en 6 de los 7 métodos de Tc.

Prueba realizada: La Iguana con `ALOS_PALSAR_12_5m_full.tif` (EPSG:32618, 12,5 m):

| | Copernicus 30 m (referencia) | ALOS 12,5 m |
|---|---|---|
| Área | 50,67 km² | 50,76 km² |
| Lcp CAP | 16,61 km | 15,78 km |
| **Lcp_div** | **15,67 km** | **37,70 km** (1073 celdas; contraste por máxima acumulación: 15,61 km) |
| Tc | 96,3 min | **172,5 min** (+79 %) |
| Q100 | 288,2 m³/s | **229,3 m³/s (−20 %)** |

**Sentido:** con un DEM más fino que 30 m, **subestima** Q (Tc mayor). Con uno más grueso, la sobrestima. **Orden de magnitud:** factor `30/res` sobre Lcp_div; Q de −20 % (12,5 m) a −30 % (5 m, extrapolando). **No es un dato de la geometría de La Iguana sino de su DEM**, pero pasa la validación por la misma razón (§1.2).

**Reemplazo:** usar la resolución leída del raster (`res`, que el módulo ya lee en `producir_lcp_div.py:116` y publica en `lcp_div.json → resolucion_m`). Mientras tanto, rechazar los DEM que no sean de 30 m.

### 4.4 O1-O7 — Respaldos geométricos

**Mecanismo:** se activan solo si a `parametros.json` le falta un campo o este vale 0. Por ejemplo, si CAP falla al trazar el cauce, `cap_geo.py:126-130` devuelve `lcp_km: 0.0`, aunque en ese caso hoy no se escribe `parametros.json`. Si se activan, Tc y el HU usan la geometría de La Iguana.

**Sentido y magnitud:** Q de la cuenca escalada a La Iguana (el área entra de forma casi lineal en Q). En V1 (5 km²) un área de 50,67 km² daría Q unas 10 veces mayor. En V3, la mitad. **Silencioso.**

**Reemplazo:** los mismos campos de `parametros.json` (`cuenca.area_km2`, `cauce_principal.lcp_km`, `cota_max/min_cauce_msnm`, `pendiente_cauce_m_m`, `relieve.hmax/hmin_msnm`) y **error explícito** si faltan, con la validación que ya existe en `parametros_gobernado.py` (C-01).

### 4.5 P8 — Duración de 3 h (INDETERMINADO, con efecto grande)

No se puede afirmar que 3 h salga de La Iguana. Pero el dato gobernado de La Iguana (`HF_PE_001.json`) usa **D = Tc**, y el CLI no.

| Cuenca (Tc) | Q100, D = 3 h | Q100, D = Tc | Diferencia |
|---|---|---|---|
| V1 (40,6 min) | 37,2 | 53,3 | −30 % |
| V2 (79 min) | 214,0 | 269,3 | −21 % |
| La Iguana (96,3 min) | 288,2 | 349,6 | −18 % |
| V3 (139,5 min) | 508,2 | 548,4 | −7 % |

Con D fija en 3 h, el **sesgo crece cuanto más pequeña es la cuenca**. Elegir el criterio de duración es una decisión del responsable de hidrología, no una corrección técnica (R4-M7).

### 4.6 Sin efecto en Q, pero falsean el entregable

T5 (pendiente 34 %), O7, X1 (nombre), X5 (narrativa geológica de La Iguana en cualquier expediente), L2/L3. Reemplazo:
- X1: nombre e id del caso (`--caso` o `caso_entrada.json`) en `ContratoCuenca.json → cuenca.nombre/id`.
- T5: un campo nuevo, `parametros.json → relieve.pendiente_media_pct`, calculado del DEM, o `null`.
- X5: secciones del expediente condicionadas a datos del caso (`iss_susceptibilidad_sedimentaria.json`, M13).

---

## 5. Plan R4 (no implementado) y cuencas de validación

### 5.1 Unidades mínimas

Regla común (como en R2): una unidad, un commit. **Caso de control:** La Iguana con las entradas explícitas de siempre (`--cn 88 --amc II --impermeable 15`, más `--estacion "SAN CRISTOBAL"` desde M4). Su `ContratoCuenca.json` normalizado debe seguir siendo `5b69104a…72ceab`, salvo cuando la unidad declare un cambio intencional.

| Unidad | Alcance | Criterio de aceptación |
|---|---|---|
| **R4-M0** Línea base multicuenca (sin código) | Correr La Iguana y V1-V3 (§5.2) con el código de `64f6ad0`. Guardar `parametros.json`, `lcp_div.json` y `ContratoCuenca.json` y sus hashes (`r2_hash.py`) | 4 corridas con código 0. Hash de La Iguana = `5b69104a…`. Tabla "antes" versionada en `docs/hidrologia/` |
| **R4-M1** Sin respaldos geométricos | `hf_hydro_cli.cjs:175-180`, `:268`: leer los campos obligatorios y fallar si faltan (criterio C-01) | La Iguana: hash igual. Un `parametros.json` sin `area_km2` (o con 0) → código ≠ 0 y mensaje con el campo. `grep` de `50.67\|15.67\|3142\|3135\|0.106` en `hf_hydro_cli.cjs` → 0 resultados |
| **R4-M2** Resolución real en Lcp_div | `producir_lcp_div.py:33-36`: distancias a partir de `res` | La Iguana con Copernicus: Lcp_div = 15,6665 y hash igual. La Iguana con ALOS 12,5 m: Lcp_div entre 15 y 17 km (no 37,7), coherente con el contraste por máxima acumulación |
| **R4-M3** Identidad del caso | `hf_hydro_cli.cjs:264`: nombre e id a partir de un argumento `--caso`, que `hidroflow_cli.py` llena con `out.name` o con un `--caso` explícito | V1-V3 sin el texto "Iguana" en `ContratoCuenca.json`. La Iguana con `--caso La_Iguana_PC80`: hash igual (cambio intencional solo si no se pasa `--caso`) |
| **R4-M4** Estación explícita y trazable | `hf_hydro_cli.cjs:218-221`: un nombre desconocido es **error** con la lista de válidos. Registrar `hidrogramas.criterio_estacion`. `hidroflow_cli.py:367-388` y `express-server.js:519-527`: no heredar como "adoptada" una estación puesta por defecto | `--estacion "Villa Hermosa"` → error. V2 sin `--estacion` → aviso visible y `criterio_estacion: "por_defecto"`. La Iguana con `--estacion "SAN CRISTOBAL"`: Q iguales; el hash cambia solo por el campo nuevo (declarado) |
| **R4-M5** Estación por geometría | Elegir la estación a partir de `cuenca.geojson` (centroide más cercano o Thiessen, **decisión de hidrología**) dentro de la envolvente §3.1. Fuera de ella, aviso o error | La Iguana → SAN CRISTOBAL (Q iguales). V1 → AYURA, V2 → VILLA HERMOSA, V3 → CALDAS (si se elige cercanía). Un punto fuera de la envolvente → aviso explícito |
| **R4-M6** CN sin valor por defecto | Eliminar los defaults 88/15 en `hidroflow_cli.py:457-459`, `hf_hydro_cli.cjs:157-159` y `express-server.js:488-489`. Registrar `cn.fuente`. Frente posterior: CN derivado de M12 + HSG | Corrida sin `--cn` → error (o `cn.fuente: "por_defecto_no_valido"` según se decida). La Iguana con 88/15 explícitos: Q iguales |
| **R4-M7** Duración y dt (decisión) | Documentar y decidir el criterio de duración (3 h fija, D = Tc como en `HF_PE_001`, D = máx(Tc, …)) y el de dt (p. ej. ≤ 0,29·tp). Implementarlo solo tras la decisión | Decisión firmada en `docs/hidrologia/`. Si cambia, **nueva** línea base de La Iguana declarada (el hash cambia a propósito) y tabla §4.5 regenerada |
| **R4-M8** Textos fijos | `hf_hydro_cli.cjs:182`, `:554`, `:631`, `:675`; narrativa de `HF_EXPEDIENTE_BUILDER_V1.py`; `producir_lcp_div.py:138` (nombre real del DEM) | `decision_tree.json` y `expediente.md` de V1-V3 sin "Iguana", "Cien Pesos", "0.49 km²" ni "34 %" fijos. Q iguales |
| **R4-M9** Validación multicuenca | Repetir R4-M0 con el código final y comparar con "antes" | La Iguana: hash igual o cambio declarado (M3/M4/M7). V1-V3: ningún literal de La Iguana en los artefactos. Estación y CN con su criterio registrado. Lcp_div coherente con `res`. Tabla "antes/después" versionada |

**Orden sugerido:** M0 → M1 → M2 → M3 → M4 → M6 → M8 (sin cambiar los Q de La Iguana) → M5 y M7 (requieren decisión técnica) → M9.

### 5.2 Cuencas de validación propuestas (dentro de `DEM_Copernicus_GLO30_Aburra.tif`)

Las coordenadas son los centros de celda de máxima acumulación encontrados en el DEM. El ajuste de 200 m de M04 no las desplaza. Las áreas salen de la corrida real del motor actual. **El nombre de la quebrada es tentativo**: confirmarlo con `01_DEM_HIDRO/00_BASE/red_hidrica_aaron.gdb` o con cartografía oficial antes de adoptarlo.

| ID | Lon, lat (WGS84) | Área | Lcp_div | Tc actual | Estación más cercana al centroide | Probable cauce | Qué prueba |
|---|---|---|---|---|---|---|---|
| **V1** | **−75.5665, 6.2083** | 5,02 km² | 5,91 km | 40,6 min | AYURA (5,0 km) | Q. La Presidenta (El Poblado) | Cuenca pequeña: D fija frente a Tc, dt de 5 min, umbral del Racional (≤ 5 km²), otra estación |
| **V2** | **−75.5465, 6.2404** | 35,12 km² | 11,39 km | 79,0 min | VILLA HERMOSA (5,0 km) | Q. Santa Elena (oriente de Medellín) | Tamaño parecido al de La Iguana, en otra vertiente y con otra estación: aísla el efecto de P2 |
| **V3** | **−75.6356, 6.1135** | 102,93 km² | 19,16 km | 139,5 min | CALDAS (1,5 km, dentro de la cuenca) | Cabecera del río Aburrá (sur del valle, Caldas) | Cuenca grande: Tc cercano a la D de 3 h, estación interna distinta de SAN CRISTOBAL, Sc baja |

Resultado del motor **actual** (CN 88 / AMC II / 15 %, sin `--estacion`): las tres salen con `cuenca.nombre = "La_Iguana_PC80"`, `estacion_idf = "SAN CRISTOBAL"`, `cnEfectivo = 89,5`, `duracion_h = 3`, `pendiente_cuenca_pct = 34`, y un `expediente.md` que habla de La Iguana y de la Milonita de La Iguana.

| | Q2.33 | Q5 | Q10 | Q25 | Q50 | Q100 (m³/s) |
|---|---|---|---|---|---|---|
| V1 | 16,98 | 21,35 | 25,02 | 29,83 | 33,50 | 37,20 |
| V2 | 100,79 | 125,34 | 146,12 | 172,96 | 193,44 | 214,01 |
| V3 | 244,68 | 302,55 | 350,88 | 413,49 | 460,56 | 508,15 |

Comando usado (igual para las tres, solo cambian lon/lat y `--out`):
```
python 07_TOOLBOX/hidroflow_cli.py run --dem <DATA_ROOT>/00_BASE/DEM_Copernicus_GLO30_Aburra.tif --lon <lon> --lat <lat> --out <tmp>/<V> --cn 88 --amc II --impermeable 15
```
Las sensibilidades de §4 se obtuvieron llamando directamente a `node 01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs --entrada <V>/hf_geo/parametros.json --salida <tmp>/… [--estacion X | --cn X --impermeable Y | --duracion X | --dt X]`.

Evidencia local, **no versionada**: directorio temporal de la sesión (`runs/V1…V3`, `runs/IGUANA_ALOS`, `sens/`). R4-M0 debe regenerarla y versionarla. `HIDROFLOW_EVIDENCE_ROOT` apuntó a ese directorio: el árbol de trabajo quedó limpio.

---

## 6. Hallazgos laterales (fuera de "valores fijos", para otro frente)

| # | Hallazgo | Efecto |
|---|---|---|
| H-R4-01 | **El Lcp de CAP es mayor que Lcp_div en todas las corridas**, aunque Lcp_div es por definición el camino más largo: La Iguana 16,61 > 15,67; V1 7,33 > 5,91; V2 11,93 > 11,39; **V3 29,32 > 19,16 (+53 %, 830 frente a 548 celdas)**. Causa probable: `cap_geo.py:99-122` acepta vecinos que **no** drenan a la celda actual (respaldo "b"), y el trazado deambula por la cuenca al llegar a la cabecera | Lcp inflado → Sc menor → Tc mayor (Giandotti usa L directamente; los 7 métodos usan Sc). En V3 es material. También afecta la línea base de La Iguana (R-3 de H1: Lcp 15,67 → 16,61) |
| H-R4-02 | `calcTc` mezcla Lcp_div (longitud) con Sc calculada sobre **Lcp de CAP** (`hidroEngine.js:201-202`), mientras `HF_SC_001.json` define Sc sobre Lcp_div (0,10567 frente a 0,0990) | Inconsistencia con el dato gobernado; cambia Tc |
| H-R4-03 | `distPolyQ1(100) = 99,51 %` (`hf_hydro_cli.cjs:67`) | P total −0,5 % en todas las cuencas |
| H-R4-04 | El resumen por consola de `hf_hydro_cli.cjs:307` divide el volumen por 1000 y lo etiqueta "m3" | Solo presentación |

---

## 7. Estado del repositorio

- No se modificó ningún archivo de código ni de datos. Único archivo nuevo: este documento.
- No se escribió en `D:\HidroFlow`: de `D:\HidroFlow\01_DEM_HIDRO` solo se **leyeron** el DEM Copernicus y el DEM ALOS (`ALOS_PALSAR_12_5m_full.tif`).
- Corridas de diagnóstico: salida y evidencia en un directorio temporal fuera del repositorio.
- Sin commit.
