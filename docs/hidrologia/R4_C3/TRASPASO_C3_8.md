# Traspaso R4-C3-8 · Contraste PIOM La Iguaná y corrida 3 (decisiones 45, 46 y 47)

Rama `ot-hf-r4-valores-fijos`, base `501cc59`. Fecha 2026-12-09. **Sin commit** (lo hace el responsable). No se escribió en `D:\HidroFlow`: solo se leyeron `01_DEM_HIDRO\PIOM_IGUANA`, `01_DEM_HIDRO\AMVA_IT_10602_IGUANA` y `01_DEM_HIDRO\NORMAS_CHOW_HIDROLOGIA_APLICADA`, verificados contra su `MANIFIESTO_SHA256.csv`. Detalle técnico: `R4_C3_DIAGNOSTICO_CN.md` §7.1 (filas 45-47) y §7.9.

**Estado de la unidad: cerrada.**
- 47a verifica el motor.
- 47b está **cerrada** (`cerrada_fuente_historica_no_disponible`), no pendiente.

## 1. Pruebas (código de salida)

| Suite | Comando | Resultado | Exit |
|---|---|---|---|
| hf_geo | `cd 07_TOOLBOX; $env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'; python -m pytest -q` | 345 passed (antes 337; +8) | **0** |
| proxy | `cd 01_APP/HIDROFLOW; node --test proxy/tests/*.test.cjs` | 66 tests: 66 pass, 0 skipped, 0 fail (antes 55; +11) | **0** |

Última corrida, después de la corrección de la decisión 46: pytest 345 passed, exit 0; node 66/66, exit 0.

En una corrida anterior, node salió con exit 1 por un `fetch` en `arc_tormenta_c4.test.cjs:315`, un archivo que esta unidad no toca. Las corridas siguientes salieron con 66/66 y exit 0. El fallo parece intermitente; se anota como observación.

## 2. Archivos

**Nuevos**
- `07_TOOLBOX/datos_gobernados/build_contraste_iguana.py`: constructor.
  - Verifica los PDF por manifiesto y extrae las tablas 2.15-2.20 y el §3.6.2 del PIOM, más la página 4 del IT AMVA.
  - Comprueba en la imagen de la p. 2-79 que las tres celdas de CN están vacías.
  - Escribe `corrida_3.estado_47b` con estado, motivo y cita.
  - Dos corridas dan el mismo archivo byte a byte (también hay prueba).
- `07_TOOLBOX/datos_gobernados/HF_CONTRASTE_IGUANA.json`: `sha256_contenido 8fb7756ca2788ad53c7430c49fe12d140f42a683ffc343896da36030c977c080`; SHA-256 del archivo `6f7c243dd9e3634364c451ce7dbec2e30b3ac8ba15d53de5601b3c696fa16bfb`.
- `07_TOOLBOX/hf_geo/contraste_iguana.py`: carga y validación; decisión 45 (percentil, rango SCS-comparable); decisión 46 (nivel, envolvente, factor); árbol de la corrida 3.
- `07_TOOLBOX/hf_geo/tests/test_contraste_iguana.py`: 8 pruebas, entre ellas la del cierre de 47b en el dato y la de que la nube no entra al normativo.
- `01_APP/HIDROFLOW/proxy/contraste_iguana.cjs`: el mismo cálculo de las decisiones 45 y 46 y del árbol, en el motor.
- `01_APP/HIDROFLOW/src/dominio/reproduccionPiom.js`: opciones de reproducción (Chicago, pérdidas SCS con Ia explícita, HU NEH-630 por subcuenca, tránsito Lag, Kirpich).
- `01_APP/HIDROFLOW/proxy/reproduccion_piom.cjs`: ejecutor de la atribución. Su salida `47b` lleva estado, `ejecutable: false`, motivo y cita.
- `01_APP/HIDROFLOW/proxy/tests/reproduccion_piom_c3_8.test.cjs`: 11 pruebas, sin `skip`.
- `docs/hidrologia/R4_C3/salidas/c3_8/atribucion_piom_c3_8.json` y `contraste_iguana_c3_8.json`: evidencia, regenerada con el dato nuevo. Las cifras de la atribución no cambian. `contraste_iguana_c3_8.json` trae el normativo corregido (×2, solo motor).
- `docs/hidrologia/R4_C3/TRASPASO_C3_8.md`: este documento.

**Modificados**
- `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs` (+20 líneas): opción `--contraste-iguana [--cuenca-sha256]`, que escribe `contraste_caudales.json`. Sin la opción no cambia nada: `ContratoCuenca.json` y `tormenta_diseno.json` salen iguales con y sin ella (prueba). La CLI no importa `reproduccionPiom.js`.
- `docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md`: resumen de C3-8, filas 45-47 en §7.1 y nuevo §7.9 (incluye el cierre de 47b y el alcance del ARF de Chow).

## 3. Decisiones tal como quedaron

- **45.** El contraste (d) usa la nube completa: 16 series (PIOM tabla 2.17, corridas 1-4; EAFIT tabla 2.18, 8 métodos; Fluvial tabla 2.19; PIOM tabla 2.20 evaluada en 50,99 km²; IT AMVA y su mayorado). Para cada Tr se reporta el percentil por rango medio, 100·(n< + n=/2)/n, y se avisa si el valor cae fuera del rango SCS-comparable (corridas 1 y 3, SCS sintético de EAFIT, IT AMVA). Es contraste, no validación.
- **46 (corregida antes del commit).** La estimación central es el Qp de HidroFlow, y es la que valida (c). El caudal de diseño normativo es la envolvente **solo de los métodos que el motor calcula con entradas gobernadas**, multiplicada por el factor del §3.6.2.
  - **La nube de terceros (PIOM, EAFIT, Fluvial, IT, POMCA) es solo contraste (decisión 45) y nunca entra en el normativo** (decisión 32: el motor calcula, no hereda cifras).
  - **Qué se corrigió:** la primera versión tomaba la envolvente de la nube. Daba Q100 = 473,56, copiado de la corrida 3 del PIOM, cuya reproducción está cerrada (47b), y su ×1 se apoyaba en naturalezas que aportaban EAFIT y Fluvial, no el motor.
  - **Nivel:** lo calcula el motor con los años distintos de caudal registrado en `HF_EVENTOS_QP_OBSERVADOS` (0-9 → I; 10-25 → II; > 25 → III).
  - **Factor, regla literal de la p. 3-75:** en nivel I es ×1 solo si los métodos **del motor** cubren ≥ 2 naturalezas del catálogo gobernado **y** hay sensibilidad registrada (ARC I/II/III y D en `tormenta_diseno.json`); en otro caso ×2. Nivel II ×1,5; nivel III ×1.
  - **Hoy:** una naturaleza (hidrograma sintético SCS) → nivel I **×2**. La salida muestra `naturalezas_motor`, `nivel`, `factor`, `motivo_factor` y `cita` (p. 3-75).
  - **Catálogo de naturalezas:** hidrograma sintético, racional, regionalización y análisis de frecuencias. `no_declarada` no cuenta.
- **47.**
  - **47a, equivalencia de cálculo = verificación del motor.** El motor se compara con una referencia escrita dentro de la prueba, sin importar código del motor. Forzante común: IDF San Cristóbal de `HF_IDF_RED_EPM_2024`, ARF 1,0.
  - **47b, reproducción numérica de Q100 = 473,56 m³/s: CERRADA**, estado `cerrada_fuente_historica_no_disponible`.
    - **Motivo:** la IDF San Cristóbal 2701046 (EEPPM 1990), citada en el PIOM La Iguaná, parte 2, p. 2-74, no tiene registro verificable disponible.
    - **Prueba:** no es ejecutable por diseño. Comprueba el estado, el motivo y la cita en el dato y en la salida; no reproduce nada.
    - **Alcance:** reproducir numéricamente el PIOM no es objetivo de HidroFlow.
  - **Topología del modelo de atribución:**
    - Árbol anidado de la tabla 2.15. El resto de cada microcuenca toma los parámetros de la fila de su microcuenca; es una interpretación declarada (en la figura 2.57 son los elementos "Intermedia", sin parámetros publicados).
    - Residual de 7,43 km²: CN en [80; 98], Ia en [5; 8] mm y Tc Kirpich del motor (entrada "California Culverts", con L = Lcp_div 15,6665 km y H = 1662,9 m: 78,55 min).
    - CN vacíos → banda 60-80.
    - Tránsito Lag = Tc.
    - Sin sedimentos.
  - **Atribución:** siempre etiquetada "atribución con forzante sustituto"; nunca "reproducción PIOM". Chicago e Ia explícita solo existen en `reproduccionPiom.js` y `reproduccion_piom.cjs`.
  - **ARF de Chow, Maidment y Mays (1994):** *Hidrología aplicada*, p. 464, Fig. 14.1.3 (OMM 1983 / USWB TP-29 1958).
    - Sirve **solo para la atribución**.
    - Usarlo en el motor de diseño es una **decisión futura**, no de esta unidad.

## 4. Resultados

**47a: pasa.** El Qp y la serie coinciden con la referencia con tolerancia relativa 1e-9. Se probó con Δt 0,5 y 2 min, con Ia explícita y tránsito, y con Ia = 0,2·S sin tránsito. Además, la propiedad de Chicago (la lluvia de cada ventana es τ·i(τ)) se cumple con error ≤ 1e-9.

**47b: cerrada** (no se ejecuta). Solo como registro, con forzante sustituto, que **no es una reproducción**:
- Q100 = 361,49-418,15 m³/s en las bandas, sin sedimentos.
- Tolerancia de discretización: 5,98 %.
- 473,56 queda por encima. Esto no dice nada sobre el motor.

**Decisiones 45 y 46 (Q de §7.8):**
- Con el CN de C3, Q100 = 135,60 cae en el percentil 20 y queda por debajo del rango SCS-comparable (199,75-473,56); lo mismo pasa en los seis Tr.
- Con CN 88, Q100 = 371,72 cae en el percentil 73,3, dentro del rango.
- **Caudal normativo (decisión 46 corregida):**
  - Nivel I. Naturalezas calculadas por el motor: solo `hidrograma_sintetico` (SCS-CN, `hidroflow_scs_cn`) → **×2** (p. 3-75).
  - Q normativo = 2 × estimación central. Con el CN de C3: 65,38 · 103,68 · 139,18 · 188,92 · 229,00 · **271,20** (Tr 2,33 a 100). Con CN 88: 337,42 … 743,44.
  - Ningún valor de la nube entra (prueba).

**Atribución con forzante sustituto** (IDF EPM 2024, Chicago r 0,5, ARF 1,0). Pasos acumulados:

| Paso | Q100 (m³/s) | Δ % |
|---|---|---|
| Base PIOM | 384,96 | — |
| Ia fija → 0,2·S | 259,83 | −32,5 |
| CN → C3 69,1476 | 264,52 | +1,8 |
| Semidistribuido → agregado | 199,25 | −24,7 |
| Área 50,99 → 50,6718 km² | 198,00 | −0,6 |
| Tc Kirpich → Tc del motor | 178,55 | −9,8 |
| Chicago → GT-AS-004 (D = Tc) | 133,45 | −25,3 |

- **Sustituciones individuales desde la base:** Ia −32,5 %; CN −0,05 %; tormenta −41,0 %; agregado −25,6 %; sin tránsito +11,8 %.
- **Barrido de ARF:** 0,80 → 258,21; 0,85 → 288,49; 0,90 → 319,74; 0,95 → 351,92; 1,00 → 384,96.
  - Con el ARF preliminar de Chow (0,915-0,923), interpolado linealmente, el caso base daría Q100 ≈ 329-335 m³/s.
  - Es una lectura de la atribución, no un resultado de diseño.
- **Barrido de r:** 0,3 → 339,02; 0,6 → 410,25.

## 5. Hallazgos de las fuentes

- El CN de La Puerta, Los Chorros y La Merced está **vacío en la fuente**, en el texto y también en la imagen: no son dígitos perdidos.
- La tabla 2.15 está anidada: sumar sus filas cuenta área dos veces.
- La figura 2.57 tiene elementos del modelo sin parámetros publicados.
- El ×1,40 del IT AMVA no está escrito: es el cociente 619,99 / 442,85.
- El factor 2 del §3.6.2 es condicional (ver la decisión 46).

## 6. Pendientes

1. **ARF de Chow, Maidment y Mays (1994):** *Hidrología aplicada*, p. 464, Fig. 14.1.3 (OMM 1983 / USWB TP-29 1958).
   - PDF: SHA-256 `90a80b1a07839ddad85d26c1b689720f577f81b72c4b3638c5916984d17389c9`, copiado en `D:\HidroFlow\01_DEM_HIDRO\NORMAS_CHOW_HIDROLOGIA_APLICADA`. El manifiesto coincide; p. 464 = página PDF 477.
   - Lectura preliminar a 50,99 km²: 1 h → 88,6 %, 3 h → 94,4 %, de donde 2 h ≈ **0,915-0,923**.
   - **Falta gobernarlo** con un build que digitalice la figura de forma determinista desde el PDF (dato con `sha256_contenido` y prueba byte a byte).
   - Alcance: **solo atribución**. Usarlo en el motor de diseño es una decisión futura, aparte.
2. **Métodos de otra naturaleza en el motor (racional, regionalización) con fuentes gobernadas, para que el ×1 se gane con cálculo propio** (decisión 46). Mientras el motor calcule una sola naturaleza, el normativo de nivel I lleva ×2. El punto de entrada es `metodos_motor_scs` / `metodosMotorScs`: cada método nuevo se añade como otra entrada con su naturaleza del catálogo.
3. Confirmar o corregir la interpretación de que los restos de microcuenca usan los parámetros de la fila de la microcuenca (afecta solo a la atribución).
3. El nivel del §3.6.2 se calcula hoy con los años de eventos de `HF_EVENTOS_QP_OBSERVADOS`; no hay series anuales de caudal gobernadas. Revisarlo cuando existan.
4. `HF_EVENTOS_QP_OBSERVADOS` sigue vacío: la condición (c) sigue pendiente.
5. Revisar si el fallo intermitente de `arc_tormenta_c4.test.cjs:315` (`fetch`) se repite. Es ajeno a C3-8.

**Ya no son pendientes:**
- 47b (cerrada).
- Lo que el PIOM no publica: r de Chicago, sedimentos de la p. 2-82, elementos Intermedia/Iguana_*, intervalo del HEC-HMS y tránsito del cauce principal. Queda solo como registro en `corrida_3.faltantes_47b`.
