# R4-C4-0 · Diagnóstico del criterio C4 (tormenta de diseño: D, Δt, ARC y sensibilidad)

2026-12-07 · Rama `ot-hf-r4-valores-fijos` · HEAD `76eb3fc` (`feat(r4-c3-6)`, verificado) · **Solo diagnóstico: ningún archivo de código ni de datos modificado.**
Base: `R4_CRITERIOS_HIDROLOGICOS.md` (C4; decisión 31), `R4_DIAGNOSTICO_VALORES_FIJOS.md` (P6-P9, H1-H3, C5, §4.5), `R4_C3_DIAGNOSTICO_CN.md` (§7.7, decisión 31 (b)), `VARIABLES_ENTORNO_HIDROFLOW.md` §5. Scripts y salidas: `docs/hidrologia/R4_C4/` (ver su `README.md`).

## Respuesta corta

1. **D y Δt siguen fijos y no se pueden cambiar desde el CLI.** `hf_hydro_cli.cjs:219-220` toma `--dt 5` y `--duracion 3` por defecto, y `hidroflow_cli.py:519-526` no pasa ninguno de los dos. Toda corrida `run` usa D = 3 h y Δt = 5 min, sea cual sea el Tc.
2. **Δt = 5 min cumple Δt ≤ 0,133·Tc en La Iguana (12,8 min), pero por coincidencia.** El motor no lo comprueba. Además, el criterio solo da una cota: **dentro del rango admitido (1 a 12 min), Qp100 con D = Tc va de −6,5 % a +6,7 %** respecto de Δt = 5. C4 tiene que fijar Δt, no solo acotarlo.
3. **D = Tc (redondeada a 100 min) sube Qp100 un +18,7 % con CN 88 y un +15,3 % con el CN de C3** respecto de D = 3 h. La regla de diagnóstico de C4 (máximo de 0,5/1/2·Tc frente a Tc > 5 %) **no se activa** en La Iguana: el mayor exceso es +1,34 % (CN 88, Tr 100, D = 0,5·Tc).
4. **La conversión ARC II → ARC I del motor está mal.** `hidroEngine.js:43` usa `4,2·CN/(10 + 0,058·CN)`; la ecuación de Chow et al. (1988) lleva **menos** en el denominador. Con CN 88 da 24,5 (debería ser ≈ 76). Con el CN de C3 da 20,7, que se recorta a 30 en silencio. **Qp = 0 para todos los Tr con ARC I**, en los dos casos. ARC III es correcta: difiere de NEH-630 en menos de 0,3 unidades de CN.
5. **La sensibilidad ARC I/II/III de la condición (b) de la decisión 31 no existe en la salida.** Medida aquí con la conversión de NEH-630 cap. 10: con el CN de C3 y D = Tc, **Qp100 pasa de 21,0 (I) a 128,5 (II) y a 273,6 m³/s (III)**. Con CN 88: 222,1 / 349,6 / 444,8.
6. **La forma del HU no es la tabla adimensional de NEH-630 cap. 16.** Es una aproximación analítica, recortada a un número de ordenadas que depende de Δt y reescalada a 1 mm de volumen. Su pico unitario es un 25 % mayor que el de la tabla, pero el Qp final es **un 2 % a 4 % menor**. El recorte hace que la forma del HU cambie con Δt.

Tabla resumen. caso_real_001 (La Iguana, PC80), IDF por Thiessen (SAN CRISTOBAL 0,628 · CUCARACHO 0,261 · ASTILLERO 0,098 · MEDELLIN 0,013), Tc = 96,298 min, Qp en m³/s:

| Escenario | D (min) | Δt (min) | ARC | CN 88 / 15 %: Q2,33 | CN 88: Q100 | CN de C3 (69,1476): Q2,33 | C3: Q100 |
|---|---|---|---|---|---|---|---|
| **Actual del motor** | 180 | 5 | II | **136,74** | **294,46** | **32,54** | **111,48** |
| D = 0,5·Tc | 50 | 5 | II | 150,40 | 354,27 | 16,90 | 104,53 |
| **D = Tc (C4)** | 100 | 5 | II | **158,93** | **349,58** | **31,56** | **128,55** |
| D = 2·Tc | 195 | 5 | II | 132,84 | 285,45 | 31,82 | 108,19 |
| D actual, Δt = 1 | 180 | 1 | II | 144,44 | 311,42 | 34,13 | 117,54 |
| D actual, Δt = 12 (≤ 0,133·Tc) | 180 | 12 | II | 131,40 | 281,77 | 31,54 | 107,47 |
| D = Tc, Δt = 1 | 97 | 1 | II | 169,07 | 372,90 | 33,08 | 136,18 |
| D = Tc, Δt = 12 | 108 | 12 | II | 149,65 | 326,98 | 31,01 | 122,81 |
| ARC I, motor (D actual) | 180 | 5 | I | **0,00** | **0,00** | **0,00** | **0,00** |
| ARC I, NEH-630 (D actual) | 180 | 5 | I | 70,54 | 187,75 | 0,00 | 27,12 |
| ARC III, NEH-630 (D actual) | 180 | 5 | III | 197,73 | 376,25 | 95,55 | 230,43 |
| ARC I, NEH-630 (D = Tc) | 100 | 5 | I | 79,18 | 222,10 | 0,00 | 21,02 |
| ARC III, NEH-630 (D = Tc) | 100 | 5 | III | 230,11 | 444,81 | 109,44 | 273,64 |

El CN de C3 es **provisional** (decisión 31). Las cifras de C3 son diagnóstico, no caudales de diseño.

---

## 1. Estado actual: cómo fija hoy el motor cada elemento de C4

Camino: `hidroflow_cli.py run` → (`hf_geo` delimitación, `pesos_thiessen`) → `node hf_hydro_cli.cjs` → `hidroEngine.js`. El servidor (`express-server.js`) no calcula hietogramas: ni `duracion` ni `calcHietograma` aparecen en `proxy/*.js`.

### 1.1 Duración D

| Qué | Archivo:línea | Detalle |
|---|---|---|
| Valor | `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:220` | `durH = parseFloat(getArg('duracion', '3'))`: **3 h por defecto** |
| Entrada desde el CLI | `07_TOOLBOX/hidroflow_cli.py:519-526` | `cmd_hydro` pasa `--entrada --salida --cn/--cn-json --amc --estacion/--pesos-idf`. **No pasa `--duracion`**, así que D = 3 h siempre. `run` no tiene argumento para D (`:600-616`) |
| Relación con Tc | — | **Ninguna.** Tc se calcula (`:277-281`) después de fijar D y no se usa para D |
| Rango IDF | `hf_hydro_cli.cjs:182-185`; `idf_estaciones.cjs:87` | Si D queda fuera de 15-360 min (`HF_IDF_RED_EPM_2024.json → ecuacion.rango_duraciones_publicado_min`) se emite una advertencia de extrapolación. No hay error |
| Registro | `hf_hydro_cli.cjs:371` | `hidrogramas.duracion_h` en `ContratoCuenca.json`. No se registra el origen ("por defecto") |

### 1.2 Paso de tiempo Δt

| Qué | Archivo:línea | Detalle |
|---|---|---|
| Valor | `hf_hydro_cli.cjs:219` | `dtMin = parseInt(getArg('dt', '5'))`: **5 min por defecto**, **solo enteros** (`parseInt` trunca 2,5 a 2) |
| Entrada desde el CLI | `hidroflow_cli.py:519-526` | No se pasa `--dt`: Δt = 5 min siempre |
| Uso | `:81` (n.º de bloques), `:90` (intensidad de bloque), `:111` (tp = 0,5·Δt + 0,6·Tc), `:112` (n.º de ordenadas del HU), `:101` y `:141` (volúmenes) | Un mismo Δt para el hietograma, el HU y la convolución |
| Comprobación frente a Tc | — | **Ninguna.** Nadie verifica Δt ≤ 0,133·Tc |
| D múltiplo de Δt | `:81` | `steps = Math.round(D·60/Δt)`. Si D no es múltiplo de Δt, el hietograma se estira o se encoge en el tiempo (`t = i·Δt` en `:86`), pero P total se conserva. Con los valores fijos (180/5) no ocurre |

### 1.3 Distribución temporal del hietograma

| Qué | Archivo:línea | Detalle |
|---|---|---|
| Patrón | `hf_hydro_cli.cjs:289` | `calcHietograma(…, "EPM_Q1")`: **fijo**, no hay argumento para cambiarlo |
| Curva usada | `:63-65` | Polinomio de 5.º grado `distPolyQ1(T)` (% de P acumulada frente a % de D). Según el árbol de decisión (`:623`), viene de "Curva oficial EPM GT-AS-004 Tabla 4 + polinomio" |
| Tabla | `:56-61` | `DIST_TEMPORAL_Q1` (21 puntos). **No se usa** con `EPM_Q1` (`:85`) |
| Ajuste polinomio–tabla | (cálculo de este diagnóstico) | Diferencia máxima **2,28 puntos**, en T = 5 % (tabla 17,45 %, polinomio 15,17 %). En T = 100 %, 99,51 %: **la tormenta pierde el 0,49 % de P** (H-R4-03) |
| Forma | — | Cuartil 1 (adelantada): el 17 % de P cae en el primer 5 % de D. Es **adimensional** y se aplica igual a cualquier D |
| Alternativas registradas | `:624` | Huff Q1-Q4 de la app, `considerado_no_ejecutado` |

### 1.4 Intensidad para D desde la IDF ponderada por Thiessen

| Paso | Archivo:línea | Detalle |
|---|---|---|
| Pesos | `hidroflow_cli.py:304-321`, `:513` → `hf_geo/thiessen_idf.py` → `hf_geo/pesos_idf.json` | wₖ = área de la cuenca en el polígono k / área de la cuenca (C2). La Iguana: SAN CRISTOBAL 0,6281, CUCARACHO 0,2607, ASTILLERO 0,0981, MEDELLIN 0,0131 |
| Curva por estación | `hf_hydro_cli.cjs:28-43` | iₖ = k/(c + d)ⁿ, con d en horas y k-n-c por Tr de `HF_IDF_RED_EPM_2024.json` |
| Ponderación | `:49-51` | i(D,T) = Σ wₖ·iₖ(D,T). Nunca se promedian los k-n-c (C2) |
| P total | `:80` | **P = i(D,T)·D**, con D la duración de la tormenta (hoy 3 h). La intensidad se evalúa **una sola vez**, para D, y la distribución EPM_Q1 la reparte. No se construye un hietograma por bloques alternos a partir de la IDF |
| Interpolación de Tr | `:35-42` | Log-log, inactiva: los 6 Tr están tabulados |

Consecuencia: como P = i(D)·D crece con D, pero la intensidad media baja, Qp depende de D a través de la IDF (P100 = 63,1 / 77,0 / 86,2 / 87,2 mm para D = 50 / 100 / 180 / 195 min) y a través de la distribución, que concentra la lluvia al principio.

### 1.5 AMC/ARC y conversión del CN

| Qué | Archivo:línea | Detalle |
|---|---|---|
| ARC por defecto | `proxy/cn_origen.cjs:56-60` | II si no se pasa `--amc`, registrada como `amc_origen: "por_defecto"`; I y III solo si son explícitas (`amc_diseno: 'II'`, `:224`) |
| Orden | `src/services/hidroEngine.js:104-121` | CN II → limitar a 30-98 → convertir a ARC → (solo con `--cn`) mezclar con CN 98 según `--impermeable` → **limitar a 30-98 otra vez** y redondear a 0,1 |
| ARC I | `hidroEngine.js:42-44` | `4,2·CN/(10 + 0,058·CN)`. **Error de signo:** Chow, Maidment y Mays (1988), ec. 5.5.4, es `4,2·CN/(10 − 0,058·CN)`. El comentario (`:38-40`) dice que se conserva "para no cambiar resultados" |
| ARC III | `hidroEngine.js:49-51` | `23·CN/(10 + 0,13·CN)` = Chow et al. (1988), ec. 5.5.5. Correcta |
| Con `--cn` y `--impermeable` | `:116-120` | La conversión se aplica solo a la parte permeable; el 15 % impermeable se queda en 98 |
| Con CN de C3 | `:114-115` | Conversión sin mezcla |
| Otra implementación (fuera del CLI) | `src/dominio/scsCn.ts:26-34` (la usan `hooks/useHidrograma.ts` y `useHietograma.ts` de la app) | `CN/(2,281 − 0,01281·CN)` y `CN/(0,427 + 0,00573·CN)`: las aproximaciones de la tabla 10-1 de NEH-630 cap. 10 (Hawkins et al., 1985). **La app y el CLI no convierten igual.** El comentario dice "TR-55" |
| ARC desde SIATA | `hidroEngine.js:132-151` | `derivarAMCDesdeSIATA`, con humedad por defecto 0,35 → II. No está en el camino del CLI |
| Sensibilidad ARC en la salida | — | **No existe.** `decision_tree.json` solo dice "AMC I/II/III según humedad (dinámica SIATA pendiente)" (`hf_hydro_cli.cjs:562`, `:581`) |

Conversiones medidas (`salidas/sensibilidad_c4.json → conversion_arc`):

| CN II | ARC I motor | ARC I Chow (signo −) | ARC I NEH-630 | ARC III motor (Chow) | ARC III NEH-630 |
|---|---|---|---|---|---|
| 88 (manual) | **24,47** | 75,49 | 76,28 | 94,40 | 94,50 |
| 69,1476 (C3) | **20,73** → 30 (límite) | 48,49 | 49,56 | 83,75 | 84,00 |

### 1.6 Hidrograma unitario SCS

| Qué | Archivo:línea | Detalle |
|---|---|---|
| Tc del HU | `hf_hydro_cli.cjs:277-281`, `:291` | Promedio de los 7 métodos (`resumirTc`). La Iguana: 96,298 min (de 38,9 a 226,1) |
| Tp | `:111` | `tp = 0,5·Δt + 0,6·Tc` (NEH-630 cap. 16: Tp = ΔD/2 + L, L = 0,6·Tc). La Iguana, Δt = 5: **60,28 min** |
| qp | `:111` | `2,08·A/tp`, en m³/s por cm (equivale al factor 484). **No se usa como pico:** `normalizarHUaMm` reescala el HU (`:99-108`, `:117`) |
| Forma | `:115` | Analítica: `(t/tp)^2,208` en la subida y `exp(−1,3·(t/tp − 1))` en la recesión. **No es la tabla 16-1** (§4.5) |
| Duración (tb) | `:112` | `n = ceil(2,67·tp/Δt) + 12` ordenadas, así que tb efectivo = (n − 1)·Δt. **Depende de Δt:** 2,87·tp (Δt = 1), 3,65·tp (Δt = 5), 4,89·tp (Δt = 12). En la tabla 16-1, tb = 5·tp |
| Normalización | `:99-108` | Reescala el HU recortado para que su volumen sea 1 mm sobre A. Con Δt = 5, el pico pasa a 13,09 m³/s/mm, frente a 10,49 con 2,08·A/tp |
| Convolución | `:124-131`, `:136-143` | Discreta, con un solo Δt. Qp es el máximo de la serie |

---

## 2. Valores fijos y por defecto ocultos (alcance C4)

| ID | Archivo:línea | Valor | Clase | Visible en la salida |
|---|---|---|---|---|
| C4-F1 | `hf_hydro_cli.cjs:220`; `hidroflow_cli.py:519-526` | D = 3 h | Por defecto **no configurable desde `run`** | `duracion_h: 3`, sin origen |
| C4-F2 | `hf_hydro_cli.cjs:219`; `hidroflow_cli.py:519-526` | Δt = 5 min, solo enteros | Ídem | `dt_min: 5`, sin origen |
| C4-F3 | `hf_hydro_cli.cjs:289` | Distribución `EPM_Q1` | Fija, sin argumento | `distribucion_temporal` |
| C4-F4 | `hf_hydro_cli.cjs:63-65` | Polinomio que suma 99,51 % y se aparta hasta 2,28 puntos de su tabla | Constante de método con error de ajuste | No |
| C4-F5 | `hidroEngine.js:43` | Conversión ARC I con signo erróneo | **Error** | No (solo CN efectivo) |
| C4-F6 | `hidroEngine.js:122` | Límite inferior CN 30 aplicado después de convertir | Recorte silencioso (C3 con ARC I) | No |
| C4-F7 | `hf_hydro_cli.cjs:112` | `+12` ordenadas y `2,67·tp` en el HU | Constante de método que hace depender tb de Δt | No |
| C4-F8 | `hf_hydro_cli.cjs:115` | Exponentes 2,208 y −1,3 | Forma aproximada, sin fuente citada | No |
| C4-F9 | `hf_hydro_cli.cjs:284` | Tr = 2,33…100 | Normativa | Sí |
| C4-F10 | `cn_origen.cjs:57` | ARC II por defecto | Correcto y declarado (`amc_origen: por_defecto`) | Sí |
| C4-F11 | `hf_hydro_cli.cjs:182-185` | D fuera de 15-360 min → solo advertencia | Extrapolación permitida | Sí (`advertencias_idf`) |

Fuera de C4, pero en el mismo archivo: los respaldos geométricos de La Iguana siguen en `hf_hydro_cli.cjs:239-244` (`50.67`, `15.67`, `3142`, `1479`, `3135`) y la pendiente 34 % en `:246` (R4-M1 y M8 pendientes).

---

## 3. Brechas frente a C4 y a la condición (b) de la decisión 31

| # | Criterio | Estado actual | Brecha |
|---|---|---|---|
| B1 | D = Tc | D = 3 h fija | Total. Además, D no entra por `run` |
| B2 | D redondeada al múltiplo superior de Δt | No aplica (D fija) | Falta la regla; hoy un D no múltiplo deforma el hietograma (`:81`, `:86`) |
| B3 | Δt ≤ 0,133·Tc (NEH-630 cap. 16) | 5 min fijo, sin verificar | Falta la verificación. Falta también **la regla que fije Δt** dentro de la cota: el rango admitido mueve Qp ±7 % (§4.2). Solo enteros |
| B4 | Δt ≤ el dt de entrada | No hay "dt de entrada" en `run` | Falta definir qué es (argumento del usuario o paso de la serie) |
| B5 | Distribución: curva EPM vigente sin cambio | `EPM_Q1` (polinomio) | Cumple. Defectos del polinomio (C4-F4) pendientes de decisión |
| B6 | Diagnóstico Qp para 0,5/1/2·Tc y advertencia > 5 % | No existe | Total. En La Iguana la advertencia no se activaría (§4.3) |
| B7 | (b) D31: sensibilidad ARC I/II/III con ARC II de diseño | No existe; ARC I da Qp = 0 por error | Total. Hay que corregir antes la conversión |
| B8 | (b) D31: conversiones según NEH-630 cap. 10, citando tabla o ecuación | Chow (1988) con error en ARC I; NEH solo en la app | Falta adoptar la fuente y registrarla. **El repo no tiene copia de NEH-630** (ni cap. 10 ni cap. 16): las ecuaciones y la tabla de este diagnóstico están transcritas y deben cotejarse con el documento, registrado con SHA-256 como las demás fuentes |
| B9 | Trazabilidad de D, Δt y su origen | Solo valores | Falta `duracion_origen`, `dt_origen`, Tc usado y verificación de Δt |
| B10 | HU coherente con NEH-630 cap. 16 | Forma aproximada, tb dependiente de Δt | Fuera del texto de C4, pero condiciona B3: parte de la sensibilidad a Δt es un artefacto del recorte del HU (§4.2) |

---

## 4. Cifras (caso_real_001, La Iguana)

**Corridas.** `hidroflow_cli.py run --dem <DATA_ROOT>/00_BASE/DEM_Copernicus_GLO30_Aburra.tif --lon -75.5852 --lat 6.2624 --out <tmp>/run_cn88 --cn 88 --impermeable 15 --amc II` y lo mismo con `--out <tmp>/run_c3 --cn-c3 --aceptar-cn-provisional`, en una carpeta temporal fuera del repo. Sin `--estacion`, así que la IDF es por Thiessen (C2). `parametros.json` normalizado: `09a1b921…5707ab` en las dos corridas (= huella de §5). La corrida base da Q100 = 294,46 con Thiessen, frente a 288,17 con `--estacion "SAN CRISTOBAL"` (huella de control): **esa diferencia es de C2, no de C4.**

**Sensibilidades.** `docs/hidrologia/R4_C4/sensibilidad_c4.py` llama a `hf_hydro_cli.cjs` **sin modificarlo**, con los `parametros.json`, `lcp_div.json` y `pesos_idf.json` de esas corridas y variando `--duracion`, `--dt`, `--amc` y `--cn`. Para ARC con la conversión de NEH-630 o la de Chow corregida, se pasa el CN convertido como `--cn` con ARC II: `--impermeable 15` en el caso manual, para reproducir la mezcla del motor, y `--impermeable 0` en el de C3, para reproducir "sin mezcla". La réplica en Python del mismo cálculo **reproduce el Qp del motor en los 24 casos de control (2 CN × 2 D × 6 Tr), con 6 decimales iguales**. Con esa réplica validada se midieron la forma del HU y la descomposición de Δt. Dos ejecuciones dieron la misma salida (`salidas/sensibilidad_c4_stdout.txt`).

### 4.1 Duración (Δt = 5 min, ARC II)

D = factor·Tc redondeada al múltiplo superior de Δt: 0,5·Tc = 48,15 → 50; Tc = 96,30 → 100; 2·Tc = 192,60 → 195 min.

| D | P2,33 / P100 (mm) | CN 88: Q2,33 | Δ vs actual | CN 88: Q100 | Δ | C3: Q2,33 | Δ | C3: Q100 | Δ |
|---|---|---|---|---|---|---|---|---|---|
| 180 min (actual) | 51,86 / 86,17 | 136,74 | — | 294,46 | — | 32,54 | — | 111,48 | — |
| 50 (0,5·Tc) | 36,94 / 63,10 | 150,40 | +10,0 % | 354,27 | +20,3 % | 16,90 | −48,1 % | 104,53 | −6,2 % |
| **100 (Tc)** | 45,75 / 77,04 | **158,93** | **+16,2 %** | **349,58** | **+18,7 %** | **31,56** | **−3,0 %** | **128,55** | **+15,3 %** |
| 195 (2·Tc) | 52,60 / 87,23 | 132,84 | −2,9 % | 285,45 | −3,1 % | 31,82 | −2,2 % | 108,19 | −3,0 % |

Con CN alto (89,5) manda la intensidad: las D cortas dan más Qp. Con CN bajo (69,1, Ia = 22,7 mm) manda el volumen: una D corta no supera bien la abstracción inicial (Q2,33 con 0,5·Tc: −48 %). Pasar de 3 h a Tc **no** produce el mismo cambio en todos los Tr y CN: va de −3 % a +19 %.

### 4.2 Paso de tiempo (cota C4: Δt ≤ 0,133·Tc = 12,81 min; enteros por `parseInt`)

| D | Δt | CN 88: Q2,33 | Δ vs Δt 5 | CN 88: Q100 | Δ | C3: Q2,33 | Δ | C3: Q100 | Δ |
|---|---|---|---|---|---|---|---|---|---|
| 180 | 1 | 144,44 | +5,6 % | 311,42 | +5,8 % | 34,13 | +4,9 % | 117,54 | +5,4 % |
| 180 | **5 (actual)** | 136,74 | — | 294,46 | — | 32,54 | — | 111,48 | — |
| 180 | 12 | 131,40 | −3,9 % | 281,77 | −4,3 % | 31,54 | −3,1 % | 107,47 | −3,6 % |
| Tc → 97 | 1 | 169,07 | +6,4 % | 372,90 | +6,7 % | 33,08 | +4,8 % | 136,18 | +5,9 % |
| Tc → 100 | 5 | 158,93 | — | 349,58 | — | 31,56 | — | 128,55 | — |
| Tc → 108 | 12 | 149,65 | −5,8 % | 326,98 | −6,5 % | 31,01 | −1,7 % | 122,81 | −4,5 % |

**Descomposición** (réplica; CN 88, D = Tc, Tr 100). Se fija tp en el valor de Δt = 5 (60,28 min) y se cambia solo la discretización:

| Δt | Qp motor | Qp con tp fijo | Parte de hietograma + recorte del HU | Parte de tp = Δt/2 + 0,6·Tc |
|---|---|---|---|---|
| 1 | 372,90 (+6,7 %) | 367,40 (+5,1 %) | +5,1 pts | +1,6 pts |
| 12 | 326,98 (−6,5 %) | 337,28 (−3,5 %) | −3,5 pts | −2,9 pts |

La mayor parte viene del hietograma y del HU discretizados: la curva EPM_Q1 es muy adelantada, así que el primer bloque es más intenso cuanto menor es Δt, y el HU se recorta antes. La sensibilidad a Δt no desaparece aunque se cumpla la cota de NEH-630.

### 4.3 Regla de diagnóstico de C4 (máximo de Qp(0,5·Tc), Qp(Tc), Qp(2·Tc) frente a Qp(Tc), por Tr)

| Tr | CN 88: 0,5·Tc / Tc / 2·Tc | Máx. sobre Tc | C3: 0,5·Tc / Tc / 2·Tc | Máx. sobre Tc |
|---|---|---|---|---|
| 2,33 | 150,40 / 158,93 / 132,84 | 0,00 % | 16,90 / 31,56 / 31,82 | +0,81 % |
| 5 | 194,66 / 200,54 / 166,07 | 0,00 % | 31,66 / 49,57 / 45,32 | 0,00 % |
| 10 | 232,04 / 235,53 / 193,96 | 0,00 % | 46,27 / 66,23 / 58,73 | 0,00 % |
| 25 | 280,55 / 280,58 / 230,34 | 0,00 % | 67,81 / 89,76 / 77,48 | 0,00 % |
| 50 | 317,29 / 315,02 / 257,73 | +0,72 % | 85,58 / 108,57 / 92,48 | 0,00 % |
| 100 | 354,27 / 349,58 / 285,45 | +1,34 % | 104,53 / 128,55 / 108,19 | 0,00 % |

**Ninguna advertencia** (umbral 5 %). D = Tc es el máximo, o queda a menos de un 1,4 % de él, en los 12 casos. Por debajo, la dispersión es grande: 2·Tc da de −16 % a −18 % con CN 88; 0,5·Tc da −46 % (Tr 2,33) con C3.

### 4.4 ARC I / II / III (condición (b) de la decisión 31; ARC II de diseño)

Qp en m³/s; entre paréntesis, Δ frente a ARC II con la misma D. "Motor" = `--amc I|III` tal como está; "NEH-630" = CN convertido con las aproximaciones de la tabla 10-1 (§1.5) y pasado como `--cn` con ARC II.

| CN | D | ARC I motor | ARC I NEH-630 | **ARC II** | ARC III motor | ARC III NEH-630 |
|---|---|---|---|---|---|---|
| 88 / 15 %: Q2,33 | 180 | 0,00 | 70,54 (−48 %) | **136,74** | 196,37 (+44 %) | 197,73 (+45 %) |
| 88 / 15 %: Q100 | 180 | 0,00 | 187,75 (−36 %) | **294,46** | 374,61 (+27 %) | 376,25 (+28 %) |
| 88 / 15 %: Q2,33 | Tc (100) | 0,00 | 79,18 (−50 %) | **158,93** | 228,50 (+44 %) | 230,11 (+45 %) |
| 88 / 15 %: Q100 | Tc (100) | 0,00 | 222,10 (−36 %) | **349,58** | 442,81 (+27 %) | 444,81 (+27 %) |
| C3 69,15: Q2,33 | 180 | 0,00 | 0,00 (−100 %) | **32,54** | 94,31 (+190 %) | 95,55 (+194 %) |
| C3 69,15: Q100 | 180 | 0,00 | 27,12 (−76 %) | **111,48** | 228,35 (+105 %) | 230,43 (+107 %) |
| C3 69,15: Q2,33 | Tc (100) | 0,00 | 0,00 (−100 %) | **31,56** | 107,95 (+242 %) | 109,44 (+247 %) |
| C3 69,15: Q100 | Tc (100) | 0,00 | 21,02 (−84 %) | **128,55** | 271,21 (+111 %) | 273,64 (+113 %) |

CN efectivo: CN 88 → I 35,5 (motor) / 79,5 (NEH) · II 89,5 · III 94,9 / 95,0. C3 → I 30 (motor, recortado) / 49,6 (NEH) · II 69,1 · III 83,8 / 84,0. Chow con el signo corregido da en ARC I 78,9 (CN 88) y 48,5 (C3), con Qp100 a 3 h de 182,52 y 23,70 (−3 % y −13 % frente a NEH). Ver `sensibilidad_c4.json`.

Lectura para la decisión 31 (b): con el CN de C3, **Qp de diseño depende más de ARC que de cualquier otra elección de C4**: Q100 con D = Tc va ×0,16 a ×2,13. Con el CN 88 manual el rango es ×0,64 a ×1,27, porque la mezcla con el 15 % de CN 98 no se convierte.

### 4.5 Forma del HU (réplica; Δt = 5, ARC II)

| t/tp | 0,3 | 0,5 | 0,7 | 0,9 | 1,0 | 1,2 | 1,5 | 2,0 | 3,0 | 4,0 | 5,0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Tabla 16-1 (q/qp) | 0,190 | 0,470 | 0,820 | 0,990 | 1 | 0,930 | 0,680 | 0,280 | 0,055 | 0,011 | 0 |
| Motor | 0,070 | 0,216 | 0,455 | 0,792 | 1 | 0,771 | 0,522 | 0,273 | 0,074 | 0,020 | (recortado) |

| Δt | tb del motor / tp | qp del motor (m³/s/mm) | qp tabla 16-1 (m³/s/mm) |
|---|---|---|---|
| 1 | 2,87 | 14,15 | 10,84 |
| 5 | 3,65 | 13,09 | 10,48 |
| 12 | 4,89 | 10,78 | 9,86 |

Qp con el HU de la tabla 16-1 (mismo tp, normalizado a 1 mm) frente al motor: CN 88, D = 3 h: Q2,33 141,59 frente a 136,74 (motor −3,4 %), Q100 306,17 frente a 294,46 (−3,8 %). D = Tc: Q100 363,42 frente a 349,58 (−3,8 %). C3, D = 3 h: Q100 114,02 frente a 111,48 (−2,2 %). D = Tc: 133,15 frente a 128,55 (−3,5 %). El HU del motor es más estrecho y alto, pero, convolucionado con una tormenta más larga que tp, da un Qp algo menor.

---

## 5. Propuesta de unidades C4

Regla común de R4: una unidad, un commit. **Caso de control:** `caso_real_001` con `--cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL"`. Su `ContratoCuenca.json` normalizado es `587e2824…432f38` y Q2,33…Q100 = 136,91…288,17 (`VARIABLES_ENTORNO_HIDROFLOW.md` §5). Toda unidad que no declare un cambio debe reproducirlos. Las cifras con CN de C3 son de diagnóstico mientras siga provisional.

| Unidad | Alcance | Criterio de aceptación |
|---|---|---|
| **C4-1** D y Δt explícitos y trazables (sin cambio de Q) | `hidroflow_cli.py run`: argumentos `--duracion` (min) y `--dt` (min), pasados a `hf_hydro_cli.cjs`. Validar Δt > 0, D > 0, D múltiplo de Δt (si no lo es → error, no estirar el hietograma: `:81`, `:86`). Registrar `hidrogramas.duracion_origen` y `dt_origen` (`por_defecto` \| `usuario`), `tc_min_usado` y la verificación `dt_le_0133tc` | Control: Q iguales. El hash cambia solo por los campos nuevos (declarados) y se registra la nueva huella. `--duracion 97 --dt 5` → error que nombra la regla. Pruebas en `proxy/tests` y `hf_geo/tests` |
| **C4-2** Conversión ARC corregida y con fuente | `hidroEngine.js:42-51`: conversión de la fuente que decida Ingeniería BIAR (decisión 34). Fuente registrada con SHA-256 en un `datos_gobernados/HF_ARC_CONVERSION.json` (documento, tabla o ecuación, cita). Unificar con `src/dominio/scsCn.ts`. Error, no recorte silencioso, si el CN convertido sale de 30-98 | Control (ARC II): Q y hash iguales. ARC I con CN 88 → CN convertido 76,3 ± 0,1 (NEH, ecuación) o el valor de la tabla 10-1, según la decisión; Qp ≠ 0. Pruebas: CN 88 y 69,1476 en I/III contra la tabla citada. CLI y app dan el mismo CN |
| **C4-3** Sensibilidad ARC I/II/III en la salida (condición (b) de D31) | `ContratoCuenca.json → hidrogramas.sensibilidad_arc`: Qp, P, Pe y CN efectivo por Tr para I, II y III, con la D y el Δt de diseño. Diseño = ARC II. El diagnóstico no cambia el resultado principal. Con el CN de C3, el mismo bloque va a `cn_origen.json` | Control: Qp de diseño iguales. Bloque con 3 × 6 Qp, que reproduce §4.4 (columna NEH o la fuente decidida) con 2 decimales. Tras la aceptación de Ingeniería BIAR, (b) pasa a `cumplida` en `HF_CN_CONDICIONES_D31.json` (con evidencia: commit y ruta de la tabla) y se regeneran `sha256_contenido` y `cn.json` (el estado sigue `provisional` mientras falten a, c, d) |
| **C4-4** D = Tc y Δt por regla (**cambio intencional de huella**) | Por defecto D = ceil(Tc/Δt)·Δt, y Δt según la decisión 32. Δt ≤ 0,133·Tc verificado (error, o advertencia, según la decisión 39). La entrada explícita de C4-1 sigue disponible y queda registrada | La Iguana: D = 100 min (si Δt = 5), Q100 = 349,58 con Thiessen y CN 88 (§4.1), y el equivalente con `--estacion "SAN CRISTOBAL"`, que se mide al implementar. **Nueva huella de control declarada** en `VARIABLES_ENTORNO_HIDROFLOW.md` §5. Delta atribuido a C4 por Tr. Prueba: cuenca con Tc < 37,6 min y Δt = 5 → regla aplicada |
| **C4-5** Diagnóstico 0,5/1/2·Tc | `hidrogramas.sensibilidad_duracion`: Qp por Tr para 0,5·Tc, Tc y 2·Tc (redondeadas como en C4-4) y la advertencia si el máximo supera en más de un 5 % el Qp de D = Tc. Tratamiento de D fuera de 15-360 min según la decisión 38 | La Iguana reproduce §4.3 (sin advertencia). Prueba con una entrada sintética que la active. La regla de diseño no cambia |
| **C4-6** HU y distribución (solo si Ingeniería BIAR lo decide) | Según las decisiones 36-37: HU de la tabla 16-1 (con el documento registrado) o el actual con tb fijo (sin depender de Δt); polinomio EPM_Q1 normalizado al 100 % o sustituido por la tabla | Si cambia: huella nueva declarada y delta de §4.5 reproducido (−2 % a −4 %). Si no cambia: decisión registrada y C4-F4, F7 y F8 documentados en el árbol de decisión |
| **C4-7** Validación multicuenca y tabla antes/después | La Iguana y V1-V3 con C4-1…C4-5 (y C4-6 si aplica), con CN 88 manual y con CN de C3 aceptado | Tabla Q por cuenca y Tr, con el delta **de C4 separado del de C2 y C3**. V1 (Tc 40,6) comprueba la regla de Δt (0,133·Tc = 5,4 min) y la de D < 15 min con 0,5·Tc = 20 min. V3 (Tc 139,5) comprueba 2·Tc = 279 min. Versionada en `docs/hidrologia/` |

**Orden:** C4-1 → C4-2 → C4-3 (cierra la condición (b), con Q de diseño iguales) → decisiones → C4-4 → C4-5 → C4-6 → C4-7. C4-2 y C4-3 no dependen de D = Tc y pueden ir antes. Conviene decidir C4-6 antes de C4-4, para fijar una sola vez la nueva huella.

---

## 6. Decisiones que debe tomar Ingeniería BIAR

Propuesta de numeración continua con R4-C3 (decisiones 1-31).

> **Numeración superada (2026-12-07).** Esta tabla es la propuesta original de R4-C4-0. La decisión 32 quedó tomada con otro contenido y las de esta tabla se renumeraron 33-42; las decisiones vigentes, su estado y las que siguen pendientes están en **§8**.

| # | Decisión | Opciones | Datos de este diagnóstico |
|---|---|---|---|
| 32 | **Regla para fijar Δt** (C4 solo da la cota) | (a) 5 min fijo, con error si Δt > 0,133·Tc; (b) Δt = ⌊0,133·Tc⌋ en minutos; (c) Δt fijo de 1 min; (d) otra | La Iguana, D = Tc, Q100: 372,90 (1) / 349,58 (5) / 326,98 (12). (b) da Δt = 12 (−6,5 %). Parte de la dispersión es un artefacto del HU (C4-6) |
| 33 | Δt fraccionario | Permitir decimales (quitar `parseInt`) o exigir enteros | Con Tc < 7,5 min, la cota da Δt < 1 min |
| 34 | **Conversión ARC (condición (b))** | (a) Tabla 10-1 de NEH-630 cap. 10, por interpolación; (b) sus ecuaciones de aproximación (Hawkins et al., 1985; las de `scsCn.ts`); (c) Chow et al. (1988) con el signo corregido | (a) y (b) difieren en menos de 1 unidad de CN; (c) da 0,8-1,1 menos en ARC I (Qp100 −3 % a −13 %). **Requiere el documento NEH-630 cap. 10 en disco, con SHA-256** (no está en el repo) |
| 35 | ARC con `--cn` manual y `--impermeable` | Convertir solo la parte permeable (actual) o convertir el CN compuesto | Con CN 88 / 15 %: I → 79,5 (actual) frente a ≈ 78,9 convirtiendo 89,5 (estimado con la ecuación NEH; no corrido) |
| 36 | Forma del HU | Tabla 16-1 de NEH-630 cap. 16 o forma actual con tb independiente de Δt | Qp del motor entre un 2,2 % y un 3,8 % menor que con la tabla 16-1 |
| 37 | Polinomio EPM_Q1 | Mantener; normalizar a 100 % en T = 100; usar la tabla de GT-AS-004 | Pierde el 0,49 % de P; se aparta hasta 2,28 puntos (T = 5 %). Cotejar la tabla con el documento GT-AS-004 (no verificado aquí) |
| 38 | D fuera del rango IDF (15-360 min) en el diagnóstico 0,5/1/2·Tc | Advertir y extrapolar (actual), recortar al rango u omitir el escenario | Afecta a Tc < 30 min (0,5·Tc < 15) y a Tc > 180 min (2·Tc > 360) |
| 39 | Δt > 0,133·Tc con Δt impuesto por el usuario | Error o advertencia registrada | — |
| 40 | Alcance de la sensibilidad ARC que da por cumplida (b) | D de diseño (Tc) y todos los Tr, en cada corrida (C4-3), o un informe por cuenca | Con el CN de C3, Q100 va ×0,16 a ×2,13 de ARC I a III |
| 41 | Tc que define D | Promedio de los 7 métodos (actual) u otra regla de adopción | La Iguana: Tc 96,3 min, con métodos de 38,9 a 226,1 min. D = Tc hereda esa dispersión (fuera de C4, pero la condiciona) |

---

## 7. Estado del repositorio y evidencia

- No se modificó ningún archivo de código ni de datos. Archivos nuevos: este documento y `docs/hidrologia/R4_C4/` (`README.md`, `sensibilidad_c4.py`, `salidas/sensibilidad_c4.json`, `salidas/sensibilidad_c4_stdout.txt`).
- No se escribió en `D:\HidroFlow` ni en `01_DEM_HIDRO`. Solo se leyó `D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif` y, para `--cn-c3`, las capas de cobertura y suelo que resuelve `hf_geo` (`HIDROFLOW_DATA_ROOT`). Las 2 corridas completas y las 38 salidas del motor de las sensibilidades (19 escenarios por CN) quedaron en una carpeta temporal fuera del repo (`HIDROFLOW_EVIDENCE_ROOT` apuntó también allí).
- Sin commit.

---

## 8. Decisiones de C4 (registro vigente) y unidad R4-C4-1

### 8.1 Numeración

- **Decisión 32 (tomada, 2026-12-07):** las condiciones de la decisión 31 las calcula el motor con evidencia; nunca se declaran a mano. Se implementa en una unidad propia (no en R4-C4-1). Por eso `HF_CN_CONDICIONES_D31.json` no cambia en R4-C4-1: (b) sigue `pendiente` aunque la sensibilidad ARC I/II/III ya se calcula en cada corrida (§8.3). **Implementada en R4-C3-7** (`R4_C3_DIAGNOSTICO_CN.md` §7.1 y §7.8): la sensibilidad ARC de `tormenta_diseno.json` (D = Tc y Δt por convergencia, decisión 41) es la evidencia de (b); `producir_cn --tormenta` la copia junto a `cn.json` con su SHA-256 y el motor la vuelve a evaluar. La Iguana, V1 y V2: (b) cumplida.
- Las decisiones propuestas en §6 como 32-41 se renumeran **33-42**. Las 33-37 quedaron decididas con el contenido de §8.2; 38-42 son las propuestas de §6 que siguen abiertas (§8.4).

### 8.2 Decisiones tomadas (DECIDIDAS 2026-12-07, Ingeniería BIAR)

| # | Decisión | Implementación |
|---|---|---|
| 33 | **Conversión ARC:** única fuente NEH-630 cap. 10, tabla 10-1, con interpolación lineal, transcrita a una tabla gobernada versionada (con `sha256_contenido`, página y tabla citadas y SHA-256 del PDF) y **una sola implementación** usada por el motor/CLI y por la app (`scsCn.ts`). Se elimina la fórmula con signo invertido. ARC II no se convierte | R4-C4-1 |
| 34 | **D = Tc**; se reporta siempre la sensibilidad a 0,5/1/2·Tc y la advertencia si la diferencia de Qp supera el 5 % | R4-C4-1 |
| 35 | **Δt por convergencia:** Δt0 = 0,133·Tc ajustado para que D sea múltiplo de Δt; se divide a la mitad mientras Qp100 cambie más de un 1 % entre pasos sucesivos; se registran el Δt final y el historial. Sin Δt fijo oculto | R4-C4-1 |
| 36 | **Hidrograma unitario adimensional curvilíneo de NEH-630 cap. 16** | R4-C4-2 (no en esta unidad) |
| 37 | **ARC II es el valor de diseño**; ARC I y III son sensibilidad y alimentan la condición (b) de la decisión 31 | R4-C4-1 (la evaluación de (b) por el motor es de la unidad de la decisión 32) |

**Decisiones 36 y 38-43 (DECIDIDAS 2026-12-07, Ingeniería BIAR).** Sustituyen las propuestas de §8.4.

| # | Decisión | Implementación |
|---|---|---|
| 36 | **HU adimensional curvilíneo de NEH-630 cap. 16** (`NEH630_cap16_Hydrographs.pdf`, SHA-256 verificado contra el manifiesto), transcrito desde el PDF a una tabla gobernada versionada (`sha256_contenido`, tabla y página citadas, SHA-256 del PDF, script `build_*` que la regenera byte a byte), con el factor de pico y la relación Tp/Tc del documento (ecuación y página citadas). Una sola implementación, la que usa el motor | R4-C4-2 (§8.6) |
| 38 | **Distribución temporal EPM:** tabla de GT-AS-004 con interpolación lineal en lugar del polinomio ajustado, **solo si el documento está en disco con SHA-256**; si no, se mantiene el polinomio y queda pendiente | R4-C4-2: pendiente (el documento no estaba; §8.6). **R4-C4-3: implementada** (§8.7) |
| 39 | **D fuera del rango de duraciones de la IDF:** en la sensibilidad se advierte, se extrapola y se marca el resultado; en el diseño (D = Tc fuera de rango), advertencia fuerte en las salidas y en `ContratoCuenca` | R4-C4-2 |
| 40 | **Δt > 0,133·Tc impuesto por el usuario:** advertencia, no error | R4-C4-2 (ya era el comportamiento provisional de R4-C4-1) |
| 41 | **Sensibilidad ARC en cada corrida**, con la D y el Δt de diseño, para los 6 Tr | Ya en R4-C4-1 (`tormenta_diseno.json → arc.sensibilidad`) |
| 42 | **Tc que define D:** promedio de los 7 métodos, **PROVISIONAL** hasta una unidad de Tc (promediar métodos con dominios distintos no está justificado) | R4-C4-2: `tormenta_diseno.json → tc_estado: "provisional"` |
| 43 | **Convergencia de Δt:** criterio = error estimado por extrapolación de Richardson ≤ 1 % (no la diferencia entre pasos); Δt mínimo 0,1 min como piso numérico; si se alcanza sin converger, la salida queda marcada `no_convergido` con el error estimado | R4-C4-2 |
| — | **Ratificado:** con `--impermeable` se convierte por ARC solo la parte permeable (lo impermeable es CN 98 en cualquier ARC). Cierra la "pendiente sin número" de §8.4 | Sin cambio de código (comportamiento de R4-C4-1) |

### 8.3 R4-C4-1 (implementación de 33, 34, 35 y 37)

**Documentos fuente verificados** (solo lectura, `D:\HidroFlow\01_DEM_HIDRO\NORMAS_NRCS_NEH630\`, SHA-256 igual al de `MANIFIESTO_SHA256.csv`):

| Archivo | Título y edición leídos en el PDF | SHA-256 |
|---|---|---|
| `NEH630_cap10_7300.pdf` | NEH Part 630 Hydrology, **Chapter 10, Estimation of Direct Runoff from Storm Rainfall**, (210-VI-NEH, **July 2004**). 79 páginas. Tabla 10-1 en la página impresa 10-6 (página 12 del PDF) | `e12fd20d…fda21` |
| `NEH630_cap16_Hydrographs.pdf` | NEH Part 630 Hydrology, Chapter 16, Hydrographs, (210-VI-NEH, March 2007). 50 páginas | `315d67fd…b7fc8` |
| `NEH630_indice_Part630_Hydrology.pdf` | Índice de la Part 630 (cap. 10: 630.1000-630.1004; cap. 16: 630.1600-630.1605, apéndices 16A y 16B). 8 páginas | `3b8c11fc…a7ace` |

**Conversión ARC (decisión 33).**
- Dato gobernado `07_TOOLBOX/datos_gobernados/HF_ARC_NEH630_T10_1.json` (v1.0, `sha256_contenido` `29f5fa33…79a44c4`): 77 filas (CN II 100…30 de 1 en 1 y 25…0 de 5 en 5) con las columnas 1-3 de la tabla 10-1, fuente con documento, edición, tabla, páginas, SHA-256 del PDF y del manifiesto. Lo genera `build_arc_neh630.py` **leyendo el PDF** (pymupdf): comprueba el SHA-256 contra el manifiesto, el título y la edición, el encabezado de la tabla, la columna 1 completa y el ejemplo 10-2 (CN 74 → ARC I 55, ARC III 88).
- Implementación única: `01_APP/HIDROFLOW/src/dominio/arcNeh630.js` (`convertirCNPorARC`). La usan `hidroEngine.js` (`cnIIaCNI`, `cnIIaCNIII` → motor y CLI) y `scsCn.ts` (app). Se eliminaron `4,2·CN/(10 + 0,058·CN)`, `23·CN/(10 + 0,13·CN)` y las aproximaciones de `scsCn.ts`. CN fuera de 0-100 → error.
- `hf_hydro_cli.cjs` verifica en cada corrida (`proxy/arc_gobernado.cjs`) que la tabla del módulo es la del dato gobernado (hash válido, igual al declarado por el módulo, filas idénticas); si no, la corrida falla.
- Con `--cn` y `--impermeable` se sigue convirtiendo solo la parte permeable (comportamiento anterior; ver §8.4, decisión pendiente sin número). El límite 30-98 posterior se mantiene, pero ya no es silencioso: `tormenta_diseno.json` lo marca (`recortado_a_30_98`) y emite una advertencia.
- Conversiones: CN 88 → I 75 / III 95 (mezcla 15 % → 78,5 / 95,5); CN de C3 69,1476 → I 50,1476 / III 84,1476 (efectivo 50,1 / 84,1).

**D y Δt (decisiones 34 y 35).** `proxy/tormenta_c4.cjs`:
- Por defecto D = Tc (Tc del motor, promedio de los 7 métodos) y Δt0 = D / ceil(D / (0,133·Tc)); con D = Tc, Δt0 = Tc/8. Mitades mientras el cambio relativo de Qp100 entre pasos sucesivos (|ΔQ| / máx(Q)) supere el 1 %; se adopta el último Δt. D es múltiplo de Δt en todos los pasos. Piso declarado: **Δt mínimo 0,1 min** (`--dt-minimo` lo cambia); si se alcanza, `convergio: false` y advertencia.
- Explícitos: `hidroflow_cli.py run --duracion <min> --dt <min>` (pasa `--duracion-min` y `--dt` a `hf_hydro_cli.cjs`; `--duracion` en horas se conserva en el motor por compatibilidad con `R4_C4/sensibilidad_c4.py`) y, en el servidor, `duracion` y `dt` (min) en `POST /api/caso/ejecutar`. Con los dos, D debe ser múltiplo de Δt (si no → código 2 / HTTP 400 que nombra la regla). Solo Δt → D = Tc redondeada al múltiplo superior de Δt (C4). Solo D → Δt por convergencia sobre esa D. Δt admite decimales (se quitó `parseInt`). Sin defaults de 3 h ni 5 min.
- Δt > 0,133·Tc impuesto por el usuario → advertencia registrada (comportamiento provisional hasta la decisión 40).
- Sensibilidad 0,5/1/2·Tc con el Δt de diseño (D redondeada al múltiplo superior de Δt), por Tr, con la advertencia del 5 % y la marca de D fuera del rango de la IDF.
- Sensibilidad ARC I/II/III (decisión 37) con la D y el Δt de diseño: CN efectivo, P, Pe y Qp por Tr; II es el diseño.

**Trazabilidad.** Archivo nuevo `hf_geo/tormenta_diseno.json`: D, Δt, origen de cada uno (`tc`, `usuario`, `convergencia`, `tc_redondeada_al_multiplo_de_dt`), Tc usado, cota 0,133·Tc y su verificación, D múltiplo de Δt, historial de convergencia, constantes (factor 0,133, umbral 1 %, Δt mínimo, factores y umbral de la sensibilidad), ARC de la corrida y de diseño, fuente de la conversión (id, `sha256_contenido`, PDF, página, tabla y la verificación del dato gobernado), sensibilidades y advertencias. `ContratoCuenca.json` no cambia de estructura (`hidrogramas.duracion_h` y `dt_min` llevan los valores resueltos) y `parametros.json` tampoco. El servidor copia el resumen a `caso_entrada.json → ejecucion.tormenta`.

**Regresión** (`caso_real_001`, corrida completa de `hidroflow_cli.py run … --cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL" --duracion 180 --dt 5`):

| Huella | Referencia (§5) | R4-C4-1 | |
|---|---|---|---|
| `parametros.json` normalizado | `09a1b921…5707ab` | `09a1b921…5707ab` | igual |
| `ContratoCuenca.json` normalizado | `587e2824…432f38` | `587e2824…432f38` | igual |
| Q2,33 / Q5 / Q10 / Q25 / Q50 / Q100 | 136,91 / 169,88 / 197,66 / 233,49 / 260,76 / 288,17 | 136,906781 / 169,884093 / 197,662301 / 233,493151 / 260,762517 / 288,16849 | iguales |

**La Iguana con D = Tc (96,298 min) y Δt convergido** (Qp en m³/s; ARC II de diseño):

| Caso | Δt final (min) | Q2,33 | Q5 | Q10 | Q25 | Q50 | Q100 |
|---|---|---|---|---|---|---|---|
| CN 88 / 15 %, SAN CRISTOBAL | 0,376164 | 171,68 | 215,68 | 252,67 | 300,58 | 336,83 | 373,31 |
| CN 88 / 15 %, Thiessen | 0,376164 | 171,68 | 216,86 | 254,86 | 304,09 | 341,35 | 378,86 |
| CN de C3 69,1476 (provisional, aceptado), Thiessen | 0,376164 | 33,47 | 52,86 | 70,90 | 96,23 | 116,65 | 138,16 |
| CN de C3, SAN CRISTOBAL | 0,376164 | 33,48 | 52,33 | 69,82 | 94,35 | 114,12 | 134,93 |

Historial de Δt (Qp100; entre paréntesis, cambio frente al paso anterior). Los cuatro casos convergen en el paso 5 (Δt = Tc/256):

| Δt (min) | CN 88, SAN CRISTOBAL | CN 88, Thiessen | C3, Thiessen | C3, SAN CRISTOBAL |
|---|---|---|---|---|
| 12,037250 (Tc/8) | 329,37 | 334,32 | 123,00 | 120,08 |
| 6,018625 | 344,17 (4,30 %) | 349,24 (4,27 %) | 127,60 (3,60 %) | 124,57 (3,61 %) |
| 3,009313 | 355,41 (3,16 %) | 360,69 (3,18 %) | 131,64 (3,07 %) | 128,55 (3,10 %) |
| 1,504656 | 364,41 (2,47 %) | 369,82 (2,47 %) | 134,91 (2,42 %) | 131,75 (2,42 %) |
| 0,752328 | 369,90 (1,48 %) | 375,40 (1,49 %) | 136,91 (1,47 %) | 133,71 (1,47 %) |
| **0,376164** | **373,31 (0,92 %)** | **378,86 (0,91 %)** | **138,16 (0,91 %)** | **134,93 (0,90 %)** |

Sensibilidad a D (Q100; Δt de diseño). Ninguna advertencia del 5 % en los cuatro casos (mayor exceso: +1,34 %, CN 88 SAN CRISTOBAL, Tr 100, D = 0,5·Tc):

| Caso | 0,5·Tc (48,149) | Tc (96,298) | 2·Tc (192,596) |
|---|---|---|---|
| CN 88, SAN CRISTOBAL | 378,30 | 373,31 | 300,75 |
| CN 88, Thiessen | 381,64 | 378,86 | 307,61 |
| C3, Thiessen | 110,58 | 138,16 | 116,11 |
| C3, SAN CRISTOBAL | 108,84 | 134,93 | 112,17 |

Sensibilidad ARC (Q2,33 / Q100; CN efectivo entre paréntesis):

| Caso | ARC I | **ARC II (diseño)** | ARC III |
|---|---|---|---|
| CN 88, SAN CRISTOBAL | 78,69 / 224,26 (78,5) | **171,68 / 373,31 (89,5)** | 258,31 / 488,05 (95,5) |
| CN 88, Thiessen | 78,69 / 228,57 (78,5) | **171,68 / 378,86 (89,5)** | 258,30 / 494,14 (95,5) |
| C3, Thiessen | 0,00 / 23,96 (50,1) | **33,47 / 138,16 (69,1)** | 118,73 / 297,49 (84,1) |
| C3, SAN CRISTOBAL | 0,00 / 22,70 (50,1) | **33,48 / 134,93 (69,1)** | 118,73 / 292,54 (84,1) |

**Observaciones para C4-2.**
1. La convergencia es lenta (el cambio se reduce entre un 20 % y un 40 % por mitad, no un 50 %), así que "cambio < 1 % entre pasos" no equivale a "a menos de un 1 % del límite": una extrapolación geométrica de los tres últimos pasos sitúa el límite de Qp100 alrededor de un 1,5 % por encima del Δt adoptado. La causa principal es el HU actual: tp = Δt/2 + 0,6·Tc y el recorte `ceil(2,67·tp/Δt) + 12` hacen que la forma del HU cambie con Δt (§4.5, C4-F7). Con el HU de la tabla 16-1 (decisión 36) la convergencia debería medirse otra vez.
2. Con D = Tc y Δt convergido, Q100 con CN 88 / SAN CRISTOBAL pasa de 288,17 (3 h, 5 min) a 373,31 (+29,5 %): con D = 100 min y Δt = 5 da 344,34 (+19,5 % por la duración) y el Δt convergido añade un +8,4 %.

**Pruebas.** `proxy/tests/arc_tormenta_c4.test.cjs` (16; una es HTTP: `duracion`/`dt` inválidos → 400): tabla contra valores del PDF (22 CN y el ejemplo 10-2), copia literal del dato gobernado y su alteración, interpolación (incluido el tramo de 5 en 5), ARC II sin cambio, misma conversión en el motor y en `scsCn.ts`, Δt0 y D múltiplo de Δt, convergencia que converge y que llega al mínimo, parámetros explícitos (incluido Δt fraccionario, D no múltiplo y Δt > 0,133·Tc), sensibilidad con y sin advertencia, y cuatro de integración con `hf_hydro_cli.cjs`. `hf_geo/tests/test_arc_neh630.py` (4): hash y fuente, valores del PDF, columna incompleta → error y, si `HIDROFLOW_DATA_ROOT` tiene el PDF, el builder reproduce el archivo del repo byte a byte.

### 8.4 Decisiones abiertas (38-42) y propuesta

> **Superada (2026-12-07).** Las propuestas de esta tabla quedaron decididas (38-42, más la 43 y la ratificación del tratamiento de `--impermeable`): ver §8.2 y §8.6. Se conserva como registro.

| # | Decisión (de §6) | Propuesta |
|---|---|---|
| 38 | Polinomio EPM_Q1 (pierde el 0,49 % de P y se aparta hasta 2,28 puntos de su tabla) | Registrar GT-AS-004 con SHA-256 (como NEH-630) y sustituir el polinomio por la tabla 4 con interpolación lineal. Mientras no esté el documento, mantener el polinomio (C4 dice "sin cambio en R4") y declarar el defecto en la salida. Hacerlo en C4-2, junto con el HU, para fijar una sola huella nueva |
| 39 | D fuera del rango IDF (15-360 min) en el diagnóstico 0,5/1/2·Tc | Advertir y extrapolar (lo que ya hace la salida: `fuera_rango_idf` por escenario), sin recortar ni omitir: el diagnóstico no cambia el diseño. Si la D de diseño (Tc) queda fuera del rango, advertencia en el resultado principal |
| 40 | Δt > 0,133·Tc impuesto por el usuario | Advertencia registrada, no error (es lo que hace R4-C4-1 de forma provisional): los parámetros explícitos existen para reproducir configuraciones anteriores. Para el diseño, la regla de la decisión 35 siempre cumple la cota |
| 41 | Alcance de la sensibilidad ARC que da por cumplida (b) | En cada corrida, con la D y el Δt de diseño y los 6 Tr (ya está en `tormenta_diseno.json → arc.sensibilidad`). Con la decisión 32, el motor marca (b) cumplida cuando ese bloque existe y su fuente de conversión verifica el dato gobernado |
| 42 | Tc que define D | Mantener el promedio de los 7 métodos hasta que una unidad de Tc defina la regla de adopción (competencia por método y descarte de extremos). La Iguana va de 38,9 a 226,1 min: conviene que esa unidad vaya antes de la línea base R4 |

> **Nota sobre la fila 42 (R4-TC-1, 2026-12-11).** El Tc del motor se contrastó con el retardo observado lluvia → nivel en 4 estaciones SIATA (criterios `HF_TC_RETARDO_CRITERIOS` v1.1, eventos `HF_EVENTOS_RETARDO_TC` v1.1). Estado de la regla común calculado por el motor: **`sin_regla_comun_incompatible`** (La Iguana sin candidatos compatibles en 238; V2 compatible con Bransby-Williams y Pérez-Monteagudo; V1 no admisible). El promedio sigue **provisional**; la adopción es del responsable. Detalle en `R4_C3_DIAGNOSTICO_CN.md` §7.11 y reproducción en `R4_TC/README.md`.

**Pendiente sin número.** La antigua 35 de §6 (ARC con `--cn` manual y `--impermeable`: convertir solo la parte permeable o el CN compuesto) no quedó en la renumeración. R4-C4-1 conserva lo actual (parte permeable, y el 15 % impermeable sigue en 98). Con CN 88 / 15 %: ARC I 78,5 frente a 77,0 si se convierte el compuesto 89,5; ARC III 95,5 frente a 96,0. Propuesta: mantener lo actual, porque la superficie impermeable no cambia con la humedad antecedente.

### 8.5 Estado del repositorio (R4-C4-1)

- Sin commit. No se escribió en `D:\HidroFlow` ni en `01_DEM_HIDRO` (solo lectura de los PDF, el manifiesto, el DEM y las capas de C3). Las corridas quedaron en una carpeta temporal fuera del repo.

### 8.6 R4-C4-2 (implementación de 36, 39, 40 y 43; 38 pendiente; 42 marcada)

**HU de NEH-630 cap. 16 (decisión 36).** Fuente leída del PDF `NEH630_cap16_Hydrographs.pdf` (Chapter 16, Hydrographs, 210-VI-NEH, March 2007; 50 páginas; SHA-256 `315d67fd…b7fc8`, igual al del manifiesto):

| Elemento | Cita |
|---|---|
| Tabla 16-1 "Ratios for dimensionless unit hydrograph and mass curve" (t/Tp, q/qp, Qa/Q; 33 filas) | Página impresa 16-4 (página 12 del PDF) |
| Factor de pico: qp = K·645,33·A·Q/Tp = **484**·A·Q/Tp, con K = 0,75 (Tr = 1,67·Tp) | Ec. 16A-5 y 16A-6, página 16A-2 (PDF 34). La misma página dice que la tabla 16-1, por redondeo, tiene un factor de **483,4** (diferencia despreciable) |
| Tp = ΔD/2 + L; L = 0,6·Tc (NEH 630 cap. 15) → qp = 484·A·Q/(ΔD/2 + 0,6·Tc) | Ec. 16A-7 y 16A-9, página 16A-2 (PDF 34) |
| ΔD = 0,133·Tc; ΔD no mayor que 0,25·Tp | Ec. 16A-13 y texto, página 16A-3 (PDF 35) |

- Dato gobernado `07_TOOLBOX/datos_gobernados/HF_HU_NEH630_T16_1.json` (v1.0, `sha256_contenido` `ecc64b2e…e5f5fb`): las 33 filas en milésimas enteras (la forma canónica de los datos gobernados solo admite enteros), fuente (documento, edición, tabla, páginas, SHA-256 del PDF y del manifiesto) y las ecuaciones con su página. Lo genera `build_hu_neh630.py` **leyendo el PDF** (pymupdf): comprueba el SHA-256, título y edición, encabezado de la tabla, columna t/Tp completa, q/qp = 1 en t/Tp = 1, Qa/Q monótona hasta 1, y las marcas de las ecuaciones 16A-6, 16A-7, 16A-9 y 16A-13. Regenerado byte a byte en `test_hu_neh630.py`.
- Implementación única: `01_APP/HIDROFLOW/src/dominio/huNeh630.js` (`construirHUNeh630`). q(t) = qp·(q/qp)(t/Tp) con interpolación lineal en t/Tp y q = 0 para t/Tp ≥ 5; qp = (484/645,33)·A·1000/(3600·Tp) m³/s por mm (= 0,2083·A/Tp); Tp = Δt/2 + 0,6·Tc. Las ordenadas discretas se escalan a 1 mm de volumen sobre A (conservación de masa); el factor se registra (La Iguana, Δt = 1,505 min: 0,99803). `hf_hydro_cli.cjs` verifica en cada corrida con este HU (`proxy/hu_gobernado.cjs`) que la tabla y las constantes del módulo son las del dato gobernado; si no, la corrida falla (`ERROR: HU:`, código 1).
- Área de la tabla por trapecios: ∫(q/qp) d(t/Tp) = 1,33595 → factor de pico implícito 645,33/1,33595 = 483,05 (el documento declara 483,4).
- Si el Δt de la corrida supera 0,25·Tp (p. 16A-3), advertencia: la forma del HU no se representa con precisión.
- **Métodos anteriores solo explícitos:** `--hu legado` (motor y `hidroflow_cli.py run`; `hu: "legado"` en `POST /api/caso/ejecutar`). Sin `--hu`, el HU es el de NEH-630, con `origen: "por_defecto_decision_36"` en `tormenta_diseno.json → hidrograma_unitario`. `ContratoCuenca.hidrogramas.resumen[*].metodo_hu` = `SCS_NEH630_T16_1` (nuevo) o `SCS` (legado).

**Distribución temporal (decisión 38): pendiente.** `git grep` de `GT-AS-004` y `EPM_Q1` en el repo y listado de nombres en `D:\HidroFlow\01_DEM_HIDRO` (raíz, `NORMAS_NRCS_NEH630`, `IDF_EPM_2024` con `pdf`, `referencia` y `xlsx`, `IDF_POMCA_ABURRA`, `HIDROLOGIA_POMCA_ABURRA`, `00_BASE`, `PROJECTS`): **el documento no está en disco.** Solo aparece citado por nombre en `src/dominio/calcHietograma.ts` (enlace a un OneDrive/SharePoint, `GT-AS-004GuiaSistemasAlmacenamientoRegulacionAguasLluvias_RevA.pdf`) y en bitácoras. Se mantiene el polinomio `distPolyQ1`. Documento necesario: **GT-AS-004 "Guía Sistemas de Almacenamiento y Regulación de Aguas Lluvias", Rev. A (EPM), en PDF, con la tabla 4 de distribución temporal**, copiado a una carpeta de `01_DEM_HIDRO` con su `MANIFIESTO_SHA256.csv`. Mientras tanto: `--hietograma polinomio` lo pide de forma explícita; sin el argumento se usa el mismo polinomio, declarado como `origen: "unico_disponible_decision_38_pendiente"`, con el defecto (99,51 % en T = 100 %, hasta 2,28 puntos de desvío) en `tormenta_diseno.json → hietograma.decision_38`. `--hietograma tabla` → error (código 2 / HTTP 400 `HIETOGRAMA_NO_DISPONIBLE`) que nombra el documento.

**D fuera del rango de la IDF (decisión 39).** Sensibilidad 0,5/1/2·Tc: cada escenario lleva `resultado: "extrapolado_fuera_rango_idf" | "dentro_rango_idf"` y cada Qp extrapolado `extrapolado: true`, con advertencia. Diseño: si D queda fuera de 15-360 min, `ContratoCuenca.hidrogramas.advertencia_fuerte_d_fuera_rango_idf` (código `D_DISENO_FUERA_RANGO_IDF`, nivel `fuerte`), el mismo texto ("ADVERTENCIA FUERTE (decisión 39)…") en `advertencias_idf`, en `tormenta_diseno.json` y en la consola, y `caso_entrada.json → ejecucion.tormenta` en el servidor. El campo solo existe cuando aplica: dentro del rango el contrato no cambia de estructura.

**Δt (decisiones 40 y 43).** `proxy/tormenta_c4.cjs`: Δt0 = Tc/8 (D = Tc) y mitades; desde el tercer valor, error estimado por Richardson con los tres últimos: orden observado p = log2(d1/d2) (solo con convergencia monótona: d1 y d2 del mismo signo y |d2| < |d1|), p efectivo = mín(p, 2), límite q∞ = q2 + d2/(2^p − 1), error E = |d2|/(2^p − 1), relativo E/|q∞|. Converge con E/|q∞| ≤ 1 %. Sin orden determinable (oscilación o divergencia) el paso no puede darse por convergido. Piso 0,1 min: `estado: "no_convergido"` con el error estimado (traza, `ContratoCuenca.hidrogramas.convergencia_dt`, consola y advertencia). El orden máximo 2 es una constante declarada (`constantes.p_max_richardson`): no se supone un orden mayor que el de la discretización, aunque la secuencia lo sugiera. Δt > 0,133·Tc impuesto → advertencia "advertencia, no error (decisión 40)".

**Tc (decisión 42).** `tormenta_diseno.json → tc_estado: "provisional"` y `tc_nota`. El cálculo no cambia.

**Regresión** (`caso_real_001`, corrida completa: `hidroflow_cli.py run … --cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL" --duracion 180 --dt 5 --hu legado --hietograma polinomio`):

| Huella | Referencia (VARIABLES §5) | R4-C4-2 | |
|---|---|---|---|
| `parametros.json` normalizado | `09a1b921…5707ab` | `09a1b921…5707ab` | igual |
| `ContratoCuenca.json` normalizado | `587e2824…432f38` | `587e2824…432f38` | igual |
| Q2,33 / Q5 / Q10 / Q25 / Q50 / Q100 | 136,91 / 169,88 / 197,66 / 233,49 / 260,76 / 288,17 | 136,906781 / 169,884093 / 197,662301 / 233,493151 / 260,762517 / 288,16849 | iguales |

`ContratoCuenca.hidrogramas` conserva sus 11 campos (sin `advertencia_fuerte_…` ni `convergencia_dt`, que no aplican).

**La Iguana con los métodos nuevos por defecto** (D = Tc = 96,298 min; Δt por Richardson; HU de NEH-630; hietograma polinomio; ARC II; Qp en m³/s):

| Caso | Δt (min) | Q2,33 | Q5 | Q10 | Q25 | Q50 | Q100 | Error Richardson |
|---|---|---|---|---|---|---|---|---|
| CN 88 / 15 %, SAN CRISTOBAL | 1,504656 | 168,37 | 211,61 | 247,93 | 294,96 | 330,55 | 366,31 | 0,64 % |
| CN 88 / 15 %, Thiessen | 1,504656 | 168,36 | 212,76 | 250,08 | 298,42 | 334,98 | 371,76 | 0,63 % |
| CN de C3 69,1476 (provisional, aceptado), Thiessen | 1,504656 | 32,28 | 51,37 | 69,09 | 93,92 | 113,91 | 134,95 | 0,55 % |
| CN de C3, SAN CRISTOBAL | 1,504656 | 32,28 | 50,85 | 68,03 | 92,09 | 111,44 | 131,79 | 0,63 % |

Historial de Δt (Qp100; cambio frente al paso anterior; p observado y error de Richardson):

| Δt (min) | CN 88, SAN CRISTOBAL | CN 88, Thiessen | C3, Thiessen | C3, SAN CRISTOBAL |
|---|---|---|---|---|
| 12,037250 (Tc/8) | 350,02 | 355,24 | 130,06 | 127,03 |
| 6,018625 | 359,50 (2,64 %) | 364,85 (2,63 %) | 132,72 (2,00 %) | 129,63 (2,01 %) |
| 3,009313 | 364,02 (1,24 %; p 1,07; **1,12 %**) | 369,44 (1,24 %; p 1,07; **1,12 %**) | 134,21 (1,11 %; p 0,84; **1,39 %**) | 131,05 (1,08 %; p 0,88; **1,27 %**) |
| **1,504656** | **366,31 (0,63 %; p 0,98; 0,64 %)** | **371,76 (0,62 %; p 0,98; 0,63 %)** | **134,95 (0,55 %; p 0,99; 0,55 %)** | **131,79 (0,57 %; p 0,93; 0,63 %)** |
| Límite extrapolado | 368,65 | 374,13 | 135,71 | 132,62 |

Converge en el paso 3 (Δt = Tc/64), frente al paso 5 (Tc/256) de R4-C4-1, con un Qp100 a un 0,6 % del límite extrapolado (en R4-C4-1 el Δt adoptado quedaba ≈ 1,5 % por debajo). **Por qué es más rápido:** con el HU de la tabla 16-1 la forma no depende de Δt (tb = 5·Tp fijo; solo Tp = Δt/2 + 0,6·Tc), así que el error de discretización es de primer orden estable (p ≈ 1 en todos los pasos) y Richardson lo estima bien desde el tercer valor. Con el HU legado el recorte `ceil(2,67·tp/Δt) + 12` cambia la forma en cada paso: el mismo criterio de Richardson con `--hu legado` (CN 88, SAN CRISTOBAL) da p = 0,40 / 0,32 / 0,71 / 0,68 / 0,89 y necesita 7 valores (Δt = 0,188 min, Qp100 375,16). La ganancia viene sobre todo del HU; el criterio de Richardson además impide adoptar un Δt cuyo error real supera el 1 %.

**HU legado frente a NEH-630 con la misma D (96,298 min) y el mismo Δt (1,504656 min):**

| Caso | HU | Q2,33 | Q5 | Q10 | Q25 | Q50 | Q100 |
|---|---|---|---|---|---|---|---|
| CN 88, SAN CRISTOBAL | legado | 167,65 | 210,58 | 246,67 | 293,44 | 328,79 | 364,41 |
| | NEH-630 | 168,37 (+0,43 %) | 211,61 (+0,49 %) | 247,93 (+0,51 %) | 294,96 (+0,52 %) | 330,55 (+0,54 %) | 366,31 (+0,52 %) |
| CN 88, Thiessen | legado | 167,64 | 211,72 | 248,81 | 296,87 | 333,21 | 369,82 |
| | NEH-630 | 168,36 (+0,43 %) | 212,76 (+0,49 %) | 250,08 (+0,51 %) | 298,42 (+0,52 %) | 334,98 (+0,53 %) | 371,76 (+0,52 %) |
| C3, Thiessen | legado | 32,65 | 51,58 | 69,20 | 93,94 | 113,90 | 134,91 |
| | NEH-630 | 32,28 (−1,16 %) | 51,37 (−0,41 %) | 69,09 (−0,16 %) | 93,92 (−0,02 %) | 113,91 (+0,01 %) | 134,95 (+0,04 %) |
| C3, SAN CRISTOBAL | legado | 32,66 | 51,06 | 68,15 | 92,11 | 111,42 | 131,75 |
| | NEH-630 | 32,28 (−1,16 %) | 50,85 (−0,42 %) | 68,03 (−0,17 %) | 92,09 (−0,02 %) | 111,44 (+0,02 %) | 131,79 (+0,03 %) |

Pico unitario con Δt = 1,505 min: legado 14,08 m³/s/mm (116 ordenadas, tb ≈ 2,96·Tp); NEH-630 10,80 (teórico 10,82; 196 ordenadas, tb = 5·Tp). Con Δt fino la diferencia de Qp es pequeña (≤ 1,2 %) porque la tormenta (D ≈ 1,6·Tp) suaviza la forma; la diferencia de −2 % a −4 % de §4.5 era con Δt = 5 min, donde el recorte del HU legado pesa más.

**Sensibilidad a D** (Δt de diseño 1,504656 min; Q100; ninguna D fuera de 15-360 min, ninguna advertencia del 5 %; mayor exceso sobre D = Tc: +0,53 %, C3 SAN CRISTOBAL, Tr 2,33, D = 2·Tc):

| Caso | 0,5·Tc (48,149) | Tc (96,298) | 2·Tc (192,596) |
|---|---|---|---|
| CN 88, SAN CRISTOBAL | 354,22 | 366,31 | 294,73 |
| CN 88, Thiessen | 357,35 | 371,76 | 301,48 |
| C3, Thiessen | 101,41 | 134,95 | 111,92 |
| C3, SAN CRISTOBAL | 99,79 | 131,79 | 108,11 |

Con el HU de NEH-630, D = Tc es el máximo en los 12 casos de CN 88 (2 estaciones × 6 Tr) (en R4-C4-1, 0,5·Tc superaba a Tc hasta un 1,34 %).

**Sensibilidad ARC** (D y Δt de diseño; Q2,33 / Q100; CN efectivo entre paréntesis):

| Caso | ARC I | **ARC II (diseño)** | ARC III |
|---|---|---|---|
| CN 88, SAN CRISTOBAL | 76,86 / 219,56 (78,5) | **168,37 / 366,31 (89,5)** | 253,14 / 477,00 (95,5) |
| CN 88, Thiessen | 76,86 / 223,79 (78,5) | **168,36 / 371,76 (89,5)** | 253,13 / 482,94 (95,5) |
| C3, Thiessen | 0,00 / 22,22 (50,1) | **32,28 / 134,95 (69,1)** | 116,13 / 291,81 (84,1) |
| C3, SAN CRISTOBAL | 0,00 / 21,00 (50,1) | **32,28 / 131,79 (69,1)** | 116,14 / 286,95 (84,1) |

**Huella informativa de diseño (no de control).** `caso_real_001` con `--cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL"` y los métodos por defecto: `ContratoCuenca.json` normalizado `5659ce8a…82dba8` (Q en la primera fila de la tabla de arriba). Sustituye a la informativa de R4-C4-1 (`effa8609…`). La huella de control sigue siendo la de §5 con `--duracion 180 --dt 5 --hu legado --hietograma polinomio`. La huella de diseño definitiva se fijará cuando se resuelvan la decisión 38 (GT-AS-004) y la regla de Tc (decisión 42), que cambian el diseño.

**Pruebas.** `proxy/tests/hu_richardson_c4_2.test.cjs` (16; una es HTTP): tabla HU contra 18 filas del PDF y columna t/Tp completa, copia literal del dato gobernado y su alteración, área bajo el HU (tabla: factor 483,4 ± 0,5; HU discreto: 1 mm exacto con factor de normalización a ±0,5 % de 1), factor de pico (ec. 16A-6) y Tp (ec. 16A-7/16A-9), Richardson (orden 2 exacto, orden 3 limitado a 2, oscilación, divergencia), convergencia que converge antes que el criterio entre pasos y que llega al piso (`no_convergido` con error estimado; caso oscilante), decisiones 39 y 40, y seis de integración con `hf_hydro_cli.cjs` (`--hu legado --hietograma polinomio` reproduce los Q de control con el contrato sin campos nuevos; HU por defecto con origen declarado; `--hietograma tabla` y `--hu` inválido → código 2; D = 400 min → advertencia fuerte en `ContratoCuenca`; Richardson por defecto; dato HU alterado → falla, salvo con `--hu legado`) y HTTP (`hu`/`hietograma` inválidos o no disponibles → 400). `hf_geo/tests/test_hu_neh630.py` (5): hash y fuente, valores del PDF, área de la tabla, tabla incompleta → error y el builder reproduce el archivo desde el PDF byte a byte.

**Estado del repositorio.** Sin commit. Solo lectura en `D:\HidroFlow` y `01_DEM_HIDRO` (PDF del cap. 16, manifiesto, DEM y capas de C3). Las corridas quedaron en una carpeta temporal fuera del repo (`HIDROFLOW_EVIDENCE_ROOT` también allí).

### 8.7 R4-C4-3 (implementación de la decisión 38)

**Documento fuente.** `D:\HidroFlow\01_DEM_HIDRO\NORMAS_EPM_GT_AS_004\GT-AS-004GuiaSistemasAlmacenamientoRegulacionAguasLluvias_RevA.pdf` (solo lectura; 1 473 211 bytes; 19 páginas). Identidad: **EPM GT-AS-004, Versión 1, Revisión 0 (2026-01-07, Creación), según el cuadro «Control de cambios» de la portada (página 1 del PDF); SHA-256 `2da7006cdb192201267e8eec8acbefb3c2b78994fc95a2d8a2006def27b66eb1`**, igual al de `MANIFIESTO_SHA256.csv` de la misma carpeta. Observación: el nombre del archivo dice «RevA»; la identidad del documento la fija el SHA-256, no el nombre. (El manifiesto está en `01_DEM_HIDRO`, de solo lectura: no se modificó. En el repo no hay otro manifiesto de fuentes; la identidad queda en el dato gobernado con el mismo texto.)

| Elemento | Cita |
|---|---|
| "Tabla 4. Distribución temporal adimensional para lluvias – Primer Cuartil" (Tiempo (%), Precipitación Acumulada (%); 21 filas, T = 0…100 de 5 en 5) | Numeral 3.3 "Distribución temporal de la lluvia", página 7 de 19 (página 7 del PDF); las filas T = 45, 50 y 100 % siguen en la página 8 |
| Ecuación 2: P = 3.820399E−8·T⁵ − 1.104784E−5·T⁴ + 1.278006E−3·T³ − 7.958462E−2·T² + 3.400981·T | Misma página 7. El texto dice que la distribución "se puede estimar con la Ecuación 2": es el ajuste polinómico de la misma tabla |

**Origen de los valores en el código antes de esta unidad.** La tabla 4 ya estaba copiada a mano, sin trazabilidad: `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:72-77` (`DIST_TEMPORAL_Q1`, sin uso con EPM_Q1), `src/HidroFlow.jsx:120-125` (app) y `src/services/hietogramaMotor.ts:5-8` (`EPM_Q1_CUM`, usada por `src/dominio/calcHietograma.ts`). El polinomio `distPolyQ1` (`hf_hydro_cli.cjs:79-81`; `HidroFlow.jsx:127`) es la Ecuación 2 del documento, coeficiente por coeficiente: un ajuste de esa misma tabla. Los 21 valores del PDF coinciden con `DIST_TEMPORAL_Q1`.

**Polinomio frente a tabla** (tabla con interpolación lineal; malla de 0,0001·D y los 21 nodos): error máximo **2,2817 puntos porcentuales en 0,05·D** (tabla 17,45 %, polinomio 15,17 %; es también el peor nodo). En T = D el polinomio acumula 99,5138 %: la tormenta pierde el 0,49 % de P. Se registra en cada corrida (`tormenta_diseno.json → hietograma.decision_38.polinomio_frente_a_tabla`).

**Implementación.**
- Dato gobernado `07_TOOLBOX/datos_gobernados/HF_DIST_EPM_GT_AS_004_T4.json` (v1.0, `sha256_contenido` `76418252…12f428d`): las 21 filas (P en centésimas de punto porcentual enteras), los coeficientes de la Ecuación 2 como texto, fuente (documento, control de cambios y su página, identidad, observación del nombre, numeral, tabla, páginas, SHA-256 del PDF y del manifiesto). Lo genera `build_dist_epm_gt_as_004.py` **leyendo el PDF** (pymupdf, palabras con coordenadas): comprueba SHA-256, código y título, autoría EPM, control de cambios (Versión 1, Revisión 0, 2026-01-07), numeral 3.3 y título de la tabla; extrae las dos columnas de las páginas 7 y 8 y comprueba T = 0…100, P(0) = 0, P(100) = 100,00, P creciente y dos decimales.
- Implementación única: `01_APP/HIDROFLOW/src/dominio/distEpmGtAs004.js` (`porcentajeAcumuladoTabla`, interpolación lineal, P(T ≤ 0) = 0, P(T ≥ 100) = 100; `porcentajeAcumuladoPolinomio`, la misma expresión que el antiguo `distPolyQ1`; `fraccionesBloque`; `compararPolinomioTabla`). La usan `hf_hydro_cli.cjs` (se eliminaron `DIST_TEMPORAL_Q1`, `distPolyQ1` e `interpDist`), `calcHietograma.ts` (EPM_Q1 = tabla con interpolación lineal) y `hietogramaMotor.ts` (`EPM_Q1_CUM` derivada del módulo). `proxy/dist_gobernado.cjs` verifica en cada corrida que tabla y coeficientes del módulo son los del dato gobernado; si no, la corrida falla (`ERROR: DISTRIBUCION:`, código 1), con cualquiera de los dos métodos.
- **Método por defecto: `--hietograma tabla`** (`origen: "por_defecto_decision_38"`; `ContratoCuenca.hidrogramas.distribucion_temporal = "EPM_GT_AS_004_T4"`). **`--hietograma polinomio` solo explícito** (`distribucion_temporal = "EPM_Q1"`, como antes, y advertencia "Hietograma por polinomio impuesto"). Igual en `hidroflow_cli.py run --hietograma tabla|polinomio` y en `POST /api/caso/ejecutar` (`hietograma`; otro valor → 400 `HIETOGRAMA_INVALIDO`). Desaparece `HIETOGRAMA_NO_DISPONIBLE`.
- Pendiente fuera del alcance: `src/HidroFlow.jsx:120-127` (app) conserva su propia copia de la tabla y del polinomio y usa el polinomio para EPM_Q1.

**Regresión** (`caso_real_001`, corrida completa: `hidroflow_cli.py run … --cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL" --duracion 180 --dt 5 --hu legado --hietograma polinomio`):

| Huella | Referencia (VARIABLES §5) | R4-C4-3 | |
|---|---|---|---|
| `parametros.json` normalizado | `09a1b921…5707ab` | `09a1b921…5707ab` | igual |
| `ContratoCuenca.json` normalizado | `587e2824…432f38` | `587e2824…432f38` | igual |
| Q2,33 / Q5 / Q10 / Q25 / Q50 / Q100 | 136,91 / 169,88 / 197,66 / 233,49 / 260,76 / 288,17 | 136,906781 / 169,884093 / 197,662301 / 233,493151 / 260,762517 / 288,16849 | iguales |

Además, `--hietograma polinomio` con los demás métodos de diseño reproduce la huella informativa de R4-C4-2 (`5659ce8a…82dba8`) y sus Q.

**La Iguana con los métodos de diseño** (D = Tc = 96,298 min; Δt por Richardson; HU NEH-630; hietograma tabla; ARC II; Qp en m³/s):

| Caso | Δt final (min) | Q2,33 | Q5 | Q10 | Q25 | Q50 | Q100 | Error Richardson |
|---|---|---|---|---|---|---|---|---|
| CN 88 / 15 %, SAN CRISTOBAL | 1,504656 | 168,72 | 211,90 | 248,16 | 295,11 | 330,62 | 366,30 | 0,56 % |
| CN 88 / 15 %, Thiessen | 1,504656 | 168,71 | 213,05 | 250,30 | 298,55 | 335,05 | 371,72 | 0,54 % |
| CN de C3 69,1476 (provisional, aceptado), Thiessen | 1,504656 | 32,69 | 51,84 | 69,59 | 94,46 | 114,50 | 135,60 | 0,57 % |
| CN de C3, SAN CRISTOBAL | 1,504656 | 32,70 | 51,32 | 68,53 | 92,62 | 112,02 | 132,43 | 0,67 % |

Historial de Δt (Qp100; p observado y error de Richardson): CN 88 SAN CRISTOBAL 351,01 → 359,31 → 364,04 (p 0,81; 1,69 %) → **366,30 (p 1,07; 0,56 %)**; CN 88 Thiessen 356,25 → 364,66 → 369,46 (1,70 %) → **371,72 (0,54 %)**; C3 Thiessen 131,46 → 133,44 → 134,87 (2,60 %) → **135,60 (0,57 %)**; C3 SAN CRISTOBAL 128,39 → 130,34 → 131,69 (2,29 %) → **132,43 (0,67 %)**. Converge en el mismo paso que con el polinomio (Δt = Tc/64).

**Tabla frente a polinomio con todo lo demás igual** (tabla − polinomio, m³/s y %):

| Caso | Q2,33 | Q5 | Q10 | Q25 | Q50 | Q100 |
|---|---|---|---|---|---|---|
| CN 88, SAN CRISTOBAL | +0,35 (+0,21 %) | +0,29 (+0,14 %) | +0,23 (+0,09 %) | +0,14 (+0,05 %) | +0,07 (+0,02 %) | −0,01 (−0,00 %) |
| CN 88, Thiessen | +0,35 (+0,21 %) | +0,28 (+0,13 %) | +0,22 (+0,09 %) | +0,12 (+0,04 %) | +0,07 (+0,02 %) | −0,04 (−0,01 %) |
| C3, Thiessen | +0,42 (+1,29 %) | +0,47 (+0,92 %) | +0,50 (+0,72 %) | +0,54 (+0,57 %) | +0,59 (+0,52 %) | +0,65 (+0,48 %) |
| C3, SAN CRISTOBAL | +0,42 (+1,29 %) | +0,47 (+0,92 %) | +0,50 (+0,74 %) | +0,53 (+0,58 %) | +0,58 (+0,52 %) | +0,64 (+0,48 %) |

La tabla reparte el 100 % de P (Pe100 CN 88 SAN CRISTOBAL: 48,75 frente a 48,41 mm) y concentra más lluvia al principio (17,45 % frente a 15,17 % en 0,05·D). Con CN 88 el efecto en Qp es pequeño y en Q100 se compensa (≤ 0,01 %); con el CN de C3, más sensible a P, sube entre 0,5 % y 1,3 %.

**Huella informativa de diseño (no de control).** `caso_real_001` con `--cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL"` y los métodos por defecto: `ContratoCuenca.json` normalizado `8da55daf…17e8a8` (`8da55daf660cf2945cae9e5b35568556f837b964f20d9a07c316a664f217e8a8`). Sustituye a `5659ce8a…` (R4-C4-2). La de control sigue siendo la de §5. La de diseño definitiva queda pendiente de la regla de Tc (decisión 42).

**Pruebas.** `proxy/tests/dist_epm_c4_3.test.cjs` (8): tabla contra los 21 valores del PDF y la Ecuación 2, copia literal del dato gobernado (hash, filas, identidad) y su alteración, interpolación lineal y recorte, suma de las fracciones de bloque = 1 (n = 1…1000), polinomio idéntico al antiguo `distPolyQ1` y comparación (2,2817 en 0,05·D), y dos de integración con `hf_hydro_cli.cjs` (tabla por defecto con origen y fuente; polinomio explícito; misma P total; `huff` → código 2; dato alterado → código 1). `proxy/tests/hu_richardson_c4_2.test.cjs` actualizado (decisión 38 `implementada`; el contraste del HU fija `--hietograma polinomio`; ya no existe `HIETOGRAMA_NO_DISPONIBLE`). `hf_geo/tests/test_dist_epm_gt_as_004.py` (5): hash, fuente e identidad, valores del PDF y Ecuación 2, suma = 1 (y el polinomio no), extracción incompleta → error, y el builder reproduce el archivo desde el PDF byte a byte.

**Estado del repositorio.** Sin commit. Solo lectura en `D:\HidroFlow` y `01_DEM_HIDRO`. Corridas en una carpeta temporal fuera del repo.
