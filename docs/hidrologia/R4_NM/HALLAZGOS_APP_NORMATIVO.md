# R4-NM-3 · Hallazgos normativos de la app (solo diagnóstico)

Rama `ot-hf-r4-valores-fijos`, base `e3825f5`. 2026-12-11. **Solo documento:** no se tocó `generarChecklistAMVA.ts`, ni el resto de `src/`, ni el JSONL. Cada hallazgo trae archivo, línea y corrección propuesta. Lo que se contrasta usa el dato `HF_MARCO_NORMATIVO_PROPOSITO.json` v1.1 (reglas `AMVA-xx`, `OC-xx`, `AR-xx`).

Rutas relativas a `01_APP/HIDROFLOW/`.

## 1. Afirmaciones normativas sin fuente

| # | Archivo y línea | Qué afirma | Problema | Corrección propuesta |
|---|---|---|---|---|
| N1 | `src/services/reportes/generarChecklistAMVA.ts:18` | `cumple: e.Tr_normativo >= 100` («Tr normativo»; observación: «conforme a autoridad ambiental») | El umbral 100 no sale del dato. Para ocupación de cauce en el perímetro urbano de Medellín el AMVA pide, para obras hidráulicas en cauces, **al menos Tr 100** (AMVA-04, Documento Técnico p. 48), el estudio con Tr 2,33, 5, 10, 25, 50 y 100 (AMVA-02, F-GAA-11 p. 3) y, en cauces torrenciales, mayorar el caudal de Tr 100 en 40 % (AMVA-05). `Tr >= 100` ignora esas dos últimas exigencias y no distingue propósito ni jurisdicción | Leer el criterio de `autoridad_por_jurisdiccion` según el propósito y la jurisdicción; citar la regla (id, fuente, página) en la observación |
| N2 | `generarChecklistAMVA.ts:19`, `renderInformeHTML.ts:19`, `:44-46`, `generarResumenEjecutivoAmbiental.ts:14` y `:18` | «Tr conforme a autoridad ambiental», «la autoridad ambiental competente (AMVA) recomienda… Tr = N» | Ninguna fuente leída dice que la autoridad *recomiende* un Tr para «obras que descargan a fuentes hídricas bajo eventos extremos»; el AMVA *exige* Tr 100 como mínimo para obras en cauces (AMVA-04) y Tr 15 / 100 en la ronda (guía MADS). El radicado 020738 no trae criterios hidrológicos (RAD-01 a RAD-05) | Reemplazar «recomienda» por la regla exacta con su cita, o `no_establecido` si el caso no la tiene |
| N3 | `renderInformeHTML.ts:138` | «Autoridades Ambientales: AMVA, Corantioquia, Cornare» | Las fuentes leídas solo establecen la jurisdicción del AMVA (perímetro urbano de Medellín, AMVA-17). No dicen quién es la autoridad en otro lugar. `autoridadAmbiental` es un literal de tres valores (`generarInformeHidrologico.ts:48`) sin regla que lo decida | Derivar la autoridad de la jurisdicción (`suelo_urbano_amva` o `fuera_del_perimetro_urbano`, esta última con autoridad `no_establecido`); no listar Corantioquia ni Cornare sin fuente |
| N4 | `renderInformeHTML.ts:49-54`, `:106`, `:126`, `generarChecklistAMVA.ts:35`, `:42`, `generarResumenEjecutivoAmbiental.ts:27-28` | «Guía Técnica GT-AS-004 (EPM)… el caudal descargado debe corresponder a la condición pre-urbana» | El dato gobernado de EPM es la norma **GD-AS002** (`HF_REQUISITOS_NORMA_EPM`); no hay `GT-AS-004` en ningún dato gobernado. Solo aparece en la bitácora (OT-0031, OT-0049…), no como fuente verificada. Esta unidad no la leyó | Verificar contra el documento original y, si es fuente, gobernarla con SHA-256, página y cita; hasta entonces, marcar la afirmación como no verificada |
| N5 | `renderInformeHTML.ts:38-39` | «conforme a la normatividad técnica y ambiental vigente» | Afirmación global; el motor incumple reglas exigidas (`no_cumple_motor`) en cada propósito: calibración, frecuencia, series, cuatro métodos, Tr 500, mayoración | Quitar la frase o sustituirla por la lista de reglas `cumple_motor` / `no_cumple_motor` del bloque `marco_normativo` |
| N6 | `renderInformeHTML.ts:23-26`, `:82`, `generarResumenEjecutivoAmbiental.ts:22-23` | «el SAR permite limitar la descarga al régimen natural… garantizando el cumplimiento normativo»; «garantiza la no alteración del régimen natural» | Ninguna de las fuentes AMVA/MADS leídas establece la regla «Q descargado = Q pre-urbano»: es de GT-AS-004 (N4). «Garantiza» es categórico sin respaldo | Citar la regla fuente o redactar sin «garantiza» |
| N7 | `renderInformeHTML.ts:128` | «Análisis de evento extremo sin incremento del impacto aguas abajo» | Afirma un resultado, no un cálculo. Ninguna cifra del informe lo sustenta | Condicionar a un resultado calculado o eliminar |

## 2. Criterios con `cumple: true` escritos a mano

`generarChecklistAMVA.ts` marca `cumple: true` sin evaluar nada en tres criterios, y el HTML repite lo mismo con «✔» fijos:

| Línea (TS) | Criterio | `cumple` | Observación escrita |
|---|---|---|---|
| 23 | Diferenciación entre caudal generado y caudal descargado | `true` fijo | «El informe distingue explícitamente condición post-urbana y pre-urbana» |
| 28 | Determinación del régimen natural (pre-urbano) | `true` fijo | «Se calcula caudal pre-urbano como referencia ambiental» |
| 47 | No incremento del impacto hidrológico aguas abajo | `true` fijo | «La regulación garantiza no alteración del régimen natural» |

Los tres dependen de que el informe traiga datos SAR (`generarInformeHidrologico.ts:88-90` solo exige `SAR` si `aplicaSAR`), pero ninguno lo comprueba.

Otros dos son derivados, no evaluados:
- L33 y L40: `cumple: e.aplicaSAR`. «Implementación de SAR» y «Limitación del caudal descargado al régimen natural» cumplen si la bandera `aplicaSAR` es verdadera, no porque se compruebe un caudal. Con `aplicaSAR = false` el criterio queda `false`, aunque la observación diga que no aplica: un criterio «no aplica» se muestra como incumplido.

`renderInformeHTML.ts:122-128` (`renderChecklistAMVA`) escribe los seis «✔» sin leer `generarChecklistAMVA`: **el HTML no usa el checklist del TS**. Un informe puede mostrar «✔ Implementación de sistema SAR conforme a GT-AS-004» con `aplicaSAR = false`.

**Corrección propuesta:** `cumple` con tres estados (`cumple`, `no_cumple`, `no_aplica`) más `no_evaluado`, calculados de datos del informe y de `marco_normativo.reglas_motor`; el HTML debe renderizar el resultado del checklist, no una lista fija.

## 3. Decreto 1541 de 1978

`datasets/hidroflow_normativo_ollama.jsonl:3` cita el «Decreto 1541 de 1978, artículo 104» («Toda ocupación permanente o temporal de cauces, riberas o zonas inundables requiere permiso de la autoridad ambiental»).

- Ese decreto hoy está compilado en el **Decreto 1076 de 2015** (Decreto Único Reglamentario del Sector Ambiente y Desarrollo Sostenible): lo vigente se cita por la numeración del 1076, no por la de 1978. Por mi conocimiento, la ocupación de cauces está en su artículo 2.2.3.2.12.1; **no está en las fuentes de esta unidad** y hay que verificarlo contra el texto del decreto antes de adoptarlo.
- El Decreto 2245 de 2017, que sí es fuente gobernada, «adiciona una sección al Decreto 1076 de 2015» (`HF_MARCO_NORMATIVO_PROPOSITO.json`, `fuentes.DECRETO_2245_2017.titulo`).
- La paráfrasis del JSONL (L3) incluye «riberas o zonas inundables», que no se contrastó con el texto; el AMVA define la ocupación por la mancha de Tr 100 (AMVA-01, F-GAA-11 p. 1).
- L1 (Decreto Ley 2811 de 1974, art. 102): la frase «no debe alterar significativamente el régimen hidráulico natural» no se contrastó; tampoco hay fuente en el repo.

**Corrección propuesta:** citar el Decreto 1076 de 2015 con artículo verificado, indicando que compila el 1541 de 1978; contrastar L1 y L3 con el texto original antes de usarlos como contexto de un modelo.

## 4. Otras líneas del JSONL (`datasets/hidroflow_normativo_ollama.jsonl`)

| Línea | Afirmación | Contraste |
|---|---|---|
| 5 | «La selección del caudal de diseño **debe** basarse en la comparación de metodologías lluvia-escorrentía» | Sin fuente. R4-NM-2 no encontró exigencia de varios métodos en las fuentes MADS; el Documento Técnico del AMVA sí pide **al menos cuatro métodos** (AMVA-08, p. 42). El texto debe citar esta última y decir el número |
| 7 | AMC-III «puede emplearse como escenario desfavorable… sin reemplazar el método principal» | La guía MADS (AR-M3) pide el escenario promedio más desfavorable; el motor diseña con ARC II y trata ARC III como sensibilidad. Redacción permisiva donde la guía exige |
| 9 | «El hietograma debe permitir interpretar la concentración temporal…» | Sin fuente normativa citada (el Documento Técnico del AMVA pide calcular la distribución de la lluvia en el tiempo, p. 42, sin regla propia en el dato) |
| 11 | «evitando afirmaciones categóricas sin respaldo metodológico o normativo» | Criterio de redacción correcto; es el que incumplen N1 a N7 |

## 5. Lo que queda por decidir

1. Qué Tr rige cuando F-GAA-11 (Tr 5, sin Tr 500) y el Documento Técnico (Tr 500, sin Tr 5) difieren (`diferencias_entre_fuentes_amva` en el dato). La lista del motor es la de F-GAA-11.
2. Si `GT-AS-004` es una fuente que se gobierna (N4).
3. Si el informe debe leer `marco_normativo` del motor en lugar de `estadoNormativo` manual (N1, N2).
