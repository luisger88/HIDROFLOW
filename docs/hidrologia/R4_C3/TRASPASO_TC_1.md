# Traspaso R4-TC-1 · Tc contrastado con el retardo observado lluvia → nivel (decisión 42)

Rama `ot-hf-r4-valores-fijos`, base `8183b01`. Sesiones del 2026-12-09 y del 2026-12-11. **Sin git add, commit ni push** (los hace el responsable). **Unidad INTERRUMPIDA** por límite de contexto: este documento basta para continuar sin leer la conversación.

## Reglas de la unidad

- `D:\HidroFlow` (MAIN) es solo lectura, salvo la excepción autorizada `01_DEM_HIDRO\SIATA_EVENTOS\` (ignorada por git: `.gitignore:55`).
- **MAIN `git status --short` = 479**, comprobado al cerrar el 2026-12-11.
- Preguntar antes de lo que no se pueda deshacer.
- **Valores esperados de las pruebas:** salen de la definición sellada, nunca de la salida del código. Si la definición es ambigua, se pregunta al responsable y no se cambia sin su respuesta.
- Nadie declara ganador: el motor calcula la compatibilidad y el responsable adopta.

## 1. Estado de cada tarea

| # | Tarea | Estado | Siguiente paso exacto |
|---|---|---|---|
| 1 | Criterios sellados v1.0 y aclaración v1.1 | **Hecha** | — |
| 2 | Descargas SIATA con manifiesto | **Hecha** | — |
| 3 | Cuencas de estación y Tc del motor | **Hecha** | Opcional: volver a delimitar y comprobar que salen los mismos SHA-256 de `cuenca.geojson` (§3) |
| 4 | Eventos v1.1 y tL observado | **Hecha** | — |
| 5 | Las 5 pruebas que fallaban | **Hecha** (valores a mano desde v1.1; 22 pasan) | Correr el archivo completo (§5), que incluye las 2 pruebas que usan el dato gobernado y la reconstrucción de 333 |
| 6 | Compatibilidad v1.1 guardada en el repo | **Hecha** (`salidas/compatibilidad_tc1.json`) | — |
| 7 | Comparación v1.0 / v1.1 | **Hecha** (`salidas/comparacion_v1_0_v1_1.json`) | — |
| 8 | Paridad Python-proxy | **Escrita, sin correr** (`proxy/tests/tc_retardo_tc_1.test.cjs`, 9 pruebas) | `cd 01_APP/HIDROFLOW; node --test proxy/tests/tc_retardo_tc_1.test.cjs` y corregir lo que falle (sin cambiar los esperados calculados a mano) |
| 9 | Remanso S2: receptor | **Hecha** (DEM, `salidas/remanso_tc1.json`) | — |
| 10 | Remanso S2: estructuras locales | **Pendiente.** Overpass (OpenStreetMap) devolvió 502 en `overpass-api.de` y error en `overpass.kumi.systems`. Un intento en cada uno; no se reintentó | Consultar OSM más tarde (coberturas `tunnel`/`covered`, `weir`/`dam` a ≤ 1,5 km y puentes a ≤ 300 m de cada estación), o pedir a SIATA (`solicitud.datos@siata.gov.co`) la ficha de sitio de 333, 238, 754 y 182. En 182 (Santa Elena, tramo urbano) es lo más urgente |
| 11 | Remanso S2: histéresis (cota de Jones) | **En curso, detenida sin resultado.** Script escrito: `docs/hidrologia/R4_TC/histeresis_jones.py`. Se detuvo antes de terminar y no escribió salida | Desde la raíz: `python docs/hidrologia/R4_TC/histeresis_jones.py` (unos 5 min). Escribe `salidas/histeresis_tc1.json`; comparar Δ mediano con el tL mediano de cada estación |
| 12 | Suites completas con exit codes | **Pendiente** | Comandos en §5 |
| 13 | Documentación en el diagnóstico | **Pendiente** | En `docs/hidrologia/R4_C4_DIAGNOSTICO.md` §8.4, nota en la fila 42 que remita a R4-TC-1. Crear `docs/hidrologia/R4_TC/R4_TC_DIAGNOSTICO.md` (lo cita `HF_TC_RETARDO_CRITERIOS.decision.documento`) con las §2-§4 de este traspaso. Crear también `docs/hidrologia/R4_TC/README.md` con los comandos de reproducción (§6) |
| 14 | Reporte final y verificación de MAIN = 479 | **Pendiente** | Tras 8 y 10-13 |

## 2. Criterios

| Versión | Archivo | `sha256_contenido` | SHA-256 del archivo |
|---|---|---|---|
| **v1.1 (vigente)** | `07_TOOLBOX/datos_gobernados/HF_TC_RETARDO_CRITERIOS.json` | **`99f243affb9c7dcbd5c6d51739c7073d624b249b79a818fd0d40d32585baaec1`** | `a4661ed87921f48d6811f30b39dffc5f5952ff9ac69638c740966ae20914eb39` |
| v1.0 (sellada el 2026-12-10T04:00:51Z, antes de descargar series; historia) | `docs/hidrologia/R4_TC/salidas/historia_v1_0/HF_TC_RETARDO_CRITERIOS_v1.0.json` | `3d2fd1cb6c6e6ba4b2f1aeec28b83b982e1fbb360d7127915ab623ca4afc6d08` | `c4107bc26163ebee09cf500f17ec9d5807a6fe833456fe4db504c02544e792f1` |

**La v1.1 aclara dos ambigüedades detectadas después de la v1.0.** Lo decidió el responsable el 2026-12-11. Ningún umbral cambia: lo comprueba la prueba `test_v1_1_solo_aclara_respecto_de_v1_0`. La genera `docs/hidrologia/R4_TC/escribir_criterios_v1_1.py` desde la copia sellada de la v1.0.

1. **Núcleo por masa continua.**
   - El minuto i lleva la lluvia del tramo (A(i−1), A(i)] de la acumulada A, y su peso es w(i) = max(0; min(A(i); 0,9·P) − max(A(i−1); 0,1·P)).
   - Con la acumulada 0,1,3,7,9,10, el núcleo son los minutos 2..4, con pesos 2, 4 y 2.
   - En un minuto de borde entra solo la fracción de su lluvia que cae dentro del rango.
   - El centroide es la media de las `fecha_hora` ponderada por w.
   - La v1.0 usaba, en la práctica, "primer minuto con acumulada ≥ umbral". El código lo implementaba así, pero el texto sellado no lo decía.
2. **Lista cerrada de estados de la regla común.** El motor calcula el estado; nunca se declara.
   - `regla_comun_encontrada`: al menos un candidato (método, o método con coeficiente común) es compatible en todas las cuencas admisibles.
   - `sin_regla_comun_incompatible`: hay ≥ 2 cuencas admisibles y ningún candidato es compatible en todas.
   - `insuficiente`: hay menos de 2 cuencas admisibles; se indica cuántas hay y por qué las demás no son admisibles.

**Supuestos S1-S5 (sin cambio).**
- S1: nivel-caudal monótona.
- S2: sin remanso ni histéresis.
- S3: `fecha_hora` = fin del minuto.
- S4: tL = 0,6·Tc (NEH-630 cap. 15, citado en cap. 16 ec. 16A-9).
- S5: sesgo por usar la lluvia total.

## 3. Descargas, cuencas y Tc

- **Descargas:** `D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS\`, 2,8 GB.
  - 1 969 archivos, 0 errores, cada uno comparado con el MD5 que publica el Dataverse.
  - Carpetas: `metadatos\` (2 CSV de red, con SHA-256 iguales a C3-9, y las 2 fichas PDF), `nivel\{333,238,754,182}\` y `lluvia\<cod>\` (27 pluviómetros).
  - Un `MANIFIESTO_SHA256.csv` por carpeta (32), con `Archivo`, `Bytes`, `SHA256`, `URL`, `Fecha_descarga`, `DOI`, `Version_dataset`, `Datafile_id` y `MD5_publicado`.
  - Script: `docs/hidrologia/R4_TC/descargar_siata_tc1.py` (solo acepta ese destino; idempotente).
- **Cuencas:** `hf_geo.cli delimitar` en la estación, más `producir_lcp_div`. Copiadas en `docs/hidrologia/R4_TC/salidas/cuencas/E<cod>/`.

| Estación | Cuenca de diseño | Área (km²) | Pluviómetros dentro | Tc promedio (min) | Tc de separación (Témez) | SHA-256 de `cuenca.geojson` |
|---|---|---|---|---|---|---|
| 333 | V1 | 4,9131 | 1 (189) | 38,65 | 93 | `1b85026b…a393fd` |
| 238 | La Iguana | 42,1506 | 8 | 79,89 | 185 | `dfe31799…058cc6` |
| 754 | La Iguana | 50,3649 | 9 | 93,92 | 220 | `a0b78498…4eb90c` |
| 182 | V2 | 37,5633 | 17 | 84,17 | 193 | `87a83f70…1c99c` |

## 4. Resultados

**Eventos v1.1 (oficiales).** `07_TOOLBOX/datos_gobernados/HF_EVENTOS_RETARDO_TC.json` v1.1:
- `sha256_contenido` **`714cc5b2a9dc42e56124ea64b194d61886936d175fa2ea9690a4cd7fdb7fbaf6`**;
- SHA-256 del archivo `0e7e901058f73e429570f41c5cf13d42c7b90502844a41d4b41d16ede2715065`.

Los eventos v1.0 (`sha256_contenido` `66e2a748…928214`) están en `salidas/historia_v1_0/HF_EVENTOS_RETARDO_TC_v1.0.json`.

| Estación | v1.0: n · mediana · IC 90 % (min) | **v1.1: n · mediana · IC 90 % (min)** | Compatibles (iguales en v1.0 y v1.1) |
|---|---|---|---|
| 333 (V1) | 183 · 22,40 · [19,70; 24,70] | **183 · 22,30 · [19,80; 24,70]** | Promedio (k = 0,962 [0,854; 1,065]). **Estación no admisible: 1 pluviómetro** |
| 238 (La Iguana) | 197 · 82,50 · [76,00; 88,20] | **197 · 82,40 · [75,90; 88,10]** | ninguno (promedio k = 1,719 [1,584; 1,837]) |
| 754 (La Iguana) | 21 · 74,70 · [50,70; 96,00] | **21 · 74,50 · [49,50; 95,80]** | Giandotti, Johnstone y Cross, Promedio (k = 1,322 [0,879; 1,699]) |
| 182 (V2) | 159 · 24,30 · [20,40; 27,80] | **160 · 23,95 · [20,70; 27,80]** | Bransby-Williams, Pérez-Monteagudo (promedio k = 0,474 [0,410; 0,550]) |

**Estado de compatibilidad que calculó el motor (v1.1):**
- Fuente: `node proxy/tc_retardo.cjs evaluar` → `docs/hidrologia/R4_TC/salidas/compatibilidad_tc1.json`.
- Por cuenca de diseño: La Iguana sin candidatos compatibles (238 no tiene ninguno); V2 con Bransby-Williams y Pérez-Monteagudo; V1 no admisible (`333: 1 pluviómetro en la cuenca (< 2)`).
- **Regla común: `sin_regla_comun_incompatible`**. Hay 2 cuencas admisibles (La Iguana y V2) y las intersecciones de k están vacías para los 8 candidatos.
- **Comparación v1.0 → v1.1** (`salidas/comparacion_v1_0_v1_1.json`): **no cambia ninguna conclusión** (`cambia_alguna_conclusion: false`). Las medianas se mueven ≤ 0,35 min. En 182 entra un evento que en v1.0 tenía tL ≤ 0.

**Remanso S2, receptor** (`salidas/remanso_tc1.json`; D8 hasta la primera celda con acumulación ≥ 5×): desde la estación hasta el cauce receptor hay 85,6 m en 2 236 m (333), 112,7 m en 4 434 m (238), 26,8 m en 1 731 m (754) y 60,9 m en 3 512 m (182). Un remanso desde el río Medellín es poco plausible. Las estructuras y la histéresis quedan pendientes (tareas 10 y 11).

**Otros datos:**
- **Sesgo S5.** Con lluvia por encima de Ia el centroide se retrasa y tL baja mucho (con Ia = 0,20·S hay valores negativos). Es informativo.
- **Revisión visual de 12 eventos de la v1.0.** Dos suben en escalón brusco: 238 del 2019-05-21 y 754 del 2025-06-06.
- **Pico de la prueba sintética.** La regla "primer minuto del máximo suavizado" adelanta 1 min un pico triangular agudo (meseta de 3 min).
- **Lectura por confirmar con el responsable.** La "subida" se mide con el pico de la serie suavizada; los criterios no lo dicen con esas palabras.

## 5. Pruebas

| Archivo | Estado | Comando |
|---|---|---|
| `07_TOOLBOX/hf_geo/tests/test_retardo_tc.py` (24 pruebas) | **22 pasan** (sin las 2 de dato gobernado y reconstrucción). Las 2 que faltan **no se han corrido con v1.1** | `cd D:\HidroFlow-R0\07_TOOLBOX; $env:PYTHONDONTWRITEBYTECODE='1'; $env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'; python -m pytest -q hf_geo/tests/test_retardo_tc.py` (la reconstrucción de 333 tarda unos 30 s) |
| `01_APP/HIDROFLOW/proxy/tests/tc_retardo_tc_1.test.cjs` (9 pruebas, paridad incluida) | **Sin correr** | `cd D:\HidroFlow-R0\01_APP\HIDROFLOW; node --test proxy/tests/tc_retardo_tc_1.test.cjs` (necesita `python` en el PATH) |
| Suite hf_geo completa (antes 363) | **Sin correr** | `cd D:\HidroFlow-R0\07_TOOLBOX; $env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'; python -m pytest -q; $LASTEXITCODE` |
| Suite proxy completa (antes 74) | **Sin correr** | `cd D:\HidroFlow-R0\01_APP\HIDROFLOW; node --test proxy/tests/*.test.cjs; $LASTEXITCODE` |

Resolución de las 5 pruebas que fallaban el 2026-12-09. Esperados calculados a mano; cada comentario de la prueba cita la regla y muestra el cálculo:

| Prueba | Antes | Ahora (desde la definición) |
|---|---|---|
| `test_pesos_nucleo_desde_la_definicion` (sustituye a `test_nucleo_centroide_exceso`) | (2, 5) | pesos [0,0,2,4,2,0,0] y centroide 3,0; umbral a mitad de minuto [1,2,2,2,1] y 2,0; caso asimétrico [2,1,5] y 1,375 |
| `test_ic_mediana_y_estadistica` | k = 7 | **k = 6**: con 1 − 2·P(B ≤ 5) = 0,9586 (k = 7 da 0,8846 < 0,90) |
| `test_evento_sintetico_tl_exacto` | 305 | **295**: centroide 9,5 (minutos 2..17); pico suavizado en s+39; tL = 29,5 min exacto; subida 290 |
| `test_evento_sintetico_rechazos[otra_lluvia]` | lluvia a s+60 | El escenario contradecía la definición: 40 min secos < 60 hacen que sea la misma tormenta. Ahora hay dos pruebas: lluvia a s+60 → misma tormenta, tL = 29,0 (centroide 10,0); lluvia a s+100 → `otra_lluvia_en_la_respuesta` |
| `test_regla_comun_interseccion` | `calculada` | Sustituida por **una prueba por estado**: `insuficiente` (con cuántas y por qué), `sin_regla_comun_incompatible` y `regla_comun_encontrada` (por coeficiente [1100, 1333] / [550, 666] y por método). El esperado anterior de `compatibles_en_todas == ["A"]` también estaba mal: 30 < 33 |

## 6. Reproducción (orden)

1. Descargas: `python -I docs/hidrologia/R4_TC/descargar_siata_tc1.py --destino D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS` (idempotente).
2. Criterios v1.1: `python docs/hidrologia/R4_TC/escribir_criterios_v1_1.py` (desde la v1.0 de la historia).
3. Eventos: `cd 07_TOOLBOX; python datos_gobernados/build_eventos_retardo_tc.py` (unos 4,5 min). Escribe el dato gobernado, `bitacora_qc_tc1.json` y `candidatos_rechazados_tc1.csv`.
4. Compatibilidad: `node 01_APP/HIDROFLOW/proxy/tc_retardo.cjs evaluar --salida docs/hidrologia/R4_TC/salidas/compatibilidad_tc1.json`.
5. Comparación: `node docs/hidrologia/R4_TC/comparar_v1_0_v1_1.cjs`.
6. Remanso: `python -I docs/hidrologia/R4_TC/remanso_estaciones.py --cuencas <dir con E333…E182 delimitadas, con temp/> --salida docs/hidrologia/R4_TC/salidas/remanso_tc1.json`. Histéresis: `python docs/hidrologia/R4_TC/histeresis_jones.py`.

## 7. Archivos (todos nuevos; ningún archivo existente del repo se modificó)

| Archivo | `sha256_contenido` / SHA-256 |
|---|---|
| `07_TOOLBOX/datos_gobernados/HF_TC_RETARDO_CRITERIOS.json` (v1.1) | contenido `99f243af…baaec1` |
| `07_TOOLBOX/datos_gobernados/HF_EVENTOS_RETARDO_TC.json` (v1.1) | contenido `714cc5b2…fbaf6` |
| `07_TOOLBOX/datos_gobernados/build_eventos_retardo_tc.py` | builder |
| `07_TOOLBOX/hf_geo/retardo_tc.py` | `pesos_nucleo`, `ESTADOS_REGLA_COMUN`, `estaciones_para_compatibilidad` |
| `07_TOOLBOX/hf_geo/tests/test_retardo_tc.py` | 24 pruebas |
| `01_APP/HIDROFLOW/proxy/tc_retardo.cjs` | `tc` / `evaluar`; estados v1.1 |
| `01_APP/HIDROFLOW/proxy/tests/tc_retardo_tc_1.test.cjs` | 9 pruebas, sin correr |
| `docs/hidrologia/R4_TC/descargar_siata_tc1.py`, `escribir_criterios_v1_1.py`, `remanso_estaciones.py`, `histeresis_jones.py`, `comparar_v1_0_v1_1.cjs` | scripts |
| `docs/hidrologia/R4_TC/salidas/compatibilidad_tc1.json` | `9b36c473…412002` |
| `docs/hidrologia/R4_TC/salidas/comparacion_v1_0_v1_1.json` | `22aebfb1…37d0d` |
| `docs/hidrologia/R4_TC/salidas/bitacora_qc_tc1.json` (v1.1) | `1e09a623…4ea3` |
| `docs/hidrologia/R4_TC/salidas/candidatos_rechazados_tc1.csv` (v1.1) | `83f453fc…2d2d` |
| `docs/hidrologia/R4_TC/salidas/remanso_tc1.json` | `12672f96…198b` |
| `docs/hidrologia/R4_TC/salidas/historia_v1_0/` (criterios y eventos v1.0) | ver §2 y §4 |
| `docs/hidrologia/R4_TC/salidas/cuencas/E{333,238,754,182}/` | ver §3 |
| `docs/hidrologia/R4_C3/TRASPASO_TC_1.md` | este documento |

Fuera del repo (excepción autorizada): `D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS\` (§3).

## 8. Cierre (2026-12-11, tercera sesión) — sustituye a los pendientes de §1 y a los hashes de §2, §4 y §7

- **"Subida" (pendiente de §4):** la reconstrucción usa el pico de la serie suavizada (mediana móvil centrada de 5 min). Se escribió en los criterios v1.1 (`respuesta.serie_del_pico`) como aclaración sin cambio de umbrales; `decision.documento` apunta ahora a `R4_C3_DIAGNOSTICO_CN.md §7.11`. Criterios `sha256_contenido 0ff2cfae…27becc`; eventos reconstruidos `c764de5a…cf65cf`, idénticos en tL, n, medianas e IC 90 %.
- `test_eventos_del_repo` exigía tL redondeado > 0; la definición rechaza tL ≤ 0 sin redondear (182, 2020-10-23: tL = +0,037 min → 0 décimas). Se corrigió a ≥ 0.
- Tareas 8, 11, 12, 13 y 14 hechas: Jones en `salidas/histeresis_tc1.json` (Δ mediano 0 min en las 4); estructuras `pendiente_sin_fuente`; hf_geo 388 y proxy 83 pasan; documentación en `R4_C3_DIAGNOSTICO_CN.md` §7.11, nota de la fila 42 en `R4_C4_DIAGNOSTICO.md` §8.4 y `R4_TC/README.md`. MAIN sigue en 479.
