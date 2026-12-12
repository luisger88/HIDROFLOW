# R4-NM-2 · Marco normativo del caudal de diseño según el propósito de la obra

> **Actualizado en R4-NM-3 (dato v1.1):** `ocupacion_cauce_natural` tiene ahora autoridad por jurisdicción: en el perímetro urbano de Medellín rigen las reglas del AMVA (§6); fuera de él, las reglas MADS de este documento. Lo escrito abajo sobre el radicado 020738 y sobre «ninguna fuente exige varios métodos» sigue valiendo para las fuentes MADS, pero **el Documento Técnico del AMVA sí exige al menos cuatro métodos** (AMVA-08). El texto original de R4-NM-2 se conserva sin cambios.

Rama `ot-hf-r4-valores-fijos`, base `744651a`. 2026-12-11. Solo dato gobernado, prueba y documento: **el motor no cambia en esta unidad**.

## Fuentes y dato gobernado

| Clave en el dato | Fuente | SHA-256 (verificado contra su manifiesto) |
|---|---|---|
| `MADS_GUIA_RONDAS_2018` | Guía técnica de criterios para el acotamiento de las rondas hídricas en Colombia (MADS, 2018), 160 p. | `179389c1…0c9c47` |
| `MADS_RESOLUCION_957_2018` | Resolución 957 de 2018, que adopta la guía (escaneo con OCR), 2 p. | `78b0faa7…307ab2` |
| `DECRETO_2245_2017` | Decreto 2245 de 2017, acotamiento de rondas hídricas (escaneo con OCR), 4 p. | `dad3ddf9…ce98bc3` |
| `MADS_GUIA_MODELACION_2018` | Guía nacional de modelación del recurso hídrico para aguas superficiales continentales (MADS, 2018), 39 p. | `1c8138e0…67000f` |
| `AMVA_RADICADO_020738` | Respuesta del AMVA al radicado 020738 de 2021 (docx, 328 párrafos) | `3078db90…fdc82395` |
| — (excluida) | `Guia_Acotamiento Rondas_Hidricas_CP_Retiros.pdf`: borrador de consulta pública, mayo de 2017, 128 p. Solo se anotan sus diferencias (§4) | `1d95c2d7…15a47a3` |
| — (referencia) | `HF_REQUISITOS_NORMA_EPM.json` v1.0 (R4-NM-1) | `sha256_contenido` `0956c907…3aaa442641` |

- **Dato:** [HF_MARCO_NORMATIVO_PROPOSITO.json](../../../07_TOOLBOX/datos_gobernados/HF_MARCO_NORMATIVO_PROPOSITO.json) v1.0.
  - Lista cerrada de 3 propósitos y de 10 campos de regla.
  - 55 reglas: 51 con cita (56 citas en total, verificadas en su página o párrafo) y 4 `no_establecido` con su razón (OC-02, OC-06, OC-10, AR-M6).
  - Además, 5 temas del radicado quedan `no_establecido` (§3).
  - `sha256_contenido` `c14cbcfd38dc89056ae632cac6f648f851cf2d8ecfac567cc03f32090eadb770`.
- **Build:** [build_marco_normativo_proposito.py](../../../07_TOOLBOX/datos_gobernados/build_marco_normativo_proposito.py). Verifica:
  - el SHA-256 de cada fuente contra su manifiesto y contra el valor sellado;
  - cada cita en su página o párrafo;
  - el número impreso de cada página de la guía y el numeral en esa página o en una de las tres anteriores;
  - los términos ausentes del radicado;
  - los 12 marcadores del borrador de 2017.
- **Prueba:** [test_marco_normativo_proposito.py](../../../07_TOOLBOX/hf_geo/tests/test_marco_normativo_proposito.py), 19 pruebas (3 requieren las fuentes).

## 1. Tabla por propósito

| Campo | `ocupacion_cauce_natural` | `acotamiento_ronda_hidrica` | `alcantarillado_pluvial_epm` |
|---|---|---|---|
| **Fuente** | Guía MADS 2018, Anexo III (pp. 158-159), que remite al apartado 6.1.2 | Decreto 2245 (art. 2.2.3.2.3A.1-3); Res. 957 (art. 1); guía MADS 2018, 4.2.2 y 6.1.2 (pp. 47, 87-101) | `HF_REQUISITOS_NORMA_EPM` v1.0 (EPM GD-AS002), solo por referencia a sus ids |
| **Alcance** | Ocupación del cauce **que también afecta la ronda** (OC-01). La que no la afecta: `no_establecido` (OC-02) | Límite físico = envolvente de los criterios geomorfológico, hidrológico y ecosistémico (AR-01). Criterio hidrológico: inundaciones más frecuentes según el grado de alteración (AR-02) | R01 |
| **Autoridad** | Autoridad Ambiental competente (caudal ambiental de captaciones, OC-A1). En Medellín, el AMVA solo en el perímetro urbano (OC-A2) | Autoridades Ambientales competentes (AR-A1); la Res. 957 adopta la guía (AR-A2); AMVA en el perímetro urbano (AR-A3) | EPM aprueba el Tr y el límite de cuenca (R07, R15, R45) |
| **Tr de diseño** | **100 años** para toda estructura hidráulica de vías, transporte y puertos (OC-03). Captaciones y presas: `no_establecido` (OC-06) | **15 años** en lóticos sin modificaciones y en lénticos (AR-T2, AR-T5). **Al menos 100 años** en lóticos con modificaciones (AR-T4). Un Tr mayor de 15 si los períodos húmedos los modula otro fenómeno (AR-T3) | R15, R16 (5 y 10 años por área), R17, R47 (canales > 1000 ha: 100 años) |
| **Tr adicionales** | **15 años:** infraestructura lineal fuera de la mancha (OC-04). **100 años** como referencia de evaluación (OC-05) | Horizonte de 100 años del nivel del mar (AR-T6). Torrenciales: componente geomorfológico, sin Tr propio (AR-T7) | R18 (bombeo, 50 años) y R19 |
| **Métodos hidrológicos** | Los de 6.1.2, por remisión (OC-08) | Serie de 100 años, directa (AR-M1). Con ≥ 15 años: lluvia-escorrentía y distribuciones de extremos (AR-M2). En toda la red: lluvia-escorrentía con el escenario de humedad más desfavorable (AR-M3). Sin datos: cuencas no instrumentadas (AR-M4). Información no sistemática integrada (AR-M5) | R03-R12, R14 |
| **Información hidrológica** | Por remisión (OC-09) | Series diarias ≥ 15 años con < 10 % de faltantes (AR-I1). Estudios de ≤ 5 años (AR-I2) | R20-R22, R24 |
| **Frecuencia de máximos** | Por remisión (OC-11) | Probar varias distribuciones con pruebas de bondad de ajuste (AR-F1). Mixta Fréchet tipo I adecuada en Colombia (AR-F2). KS, χ², AD, BIC, AIC (AR-F3) | `no_establecido` (GD-AS002 solo trata la frecuencia de lluvias, R21-R22) |
| **Calibración y validación** | Por remisión (OC-12) | Modelos calibrados y validados (AR-C1). Pruebas de Klemeš (AR-C2). ≥ 2 criterios de ajuste, recomendado (AR-C3). La guía de modelación es de calidad del agua (AR-C4) | `no_establecido` |
| **Modelación hidráulica** | Pilas que den continuidad a agua y sedimentos; modelo de 6.1.2 por remisión (OC-13) | Vía de intenso desagüe < 30 cm y < 10 % (AR-H1). Zona peligrosa ≥ 0,5 m, ≥ 0,5 m/s o ≥ 0,5 m²/s (AR-H2). Modelo 1D o 2D (AR-H3), evaluado con eventos históricos (AR-H4). Escala 1:2000 urbana y 1:5000 rural (AR-H5) | R17 |
| **N.º de métodos o envolvente** | `no_establecido` (OC-10) | `no_establecido` (AR-M6). La envolvente del decreto es de criterios, no de métodos | R13 (`no_establecido` en la norma EPM) |

**Otros propósitos:** no se agregaron. El Anexo III distingue tipos de obra (captaciones y presas, obras de protección, infraestructura vial, de transporte y portuaria), pero todos son ocupación del cauce. Quedan como reglas de `ocupacion_cauce_natural`.

## 2. Lo que el motor hace hoy y la brecha

Lo que hace el motor hoy, según el código leído:
- **Períodos de retorno:** calcula los de `TR_LIST` = 2,33, 5, 10, 25, 50 y 100 años, y toma el Tr 100 como principal ([hf_hydro_cli.cjs:379](../../../01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:379) y [hf_hydro_cli.cjs:1035](../../../01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:1035)).
- **Método:** SCS-CN con HU NEH-630, IDF de la red EPM 2024 y ARC II de diseño, con sensibilidad ARC I/III.
- **Envolvente:** la de la decisión 46 ([contraste_iguana.cjs:132](../../../01_APP/HIDROFLOW/proxy/contraste_iguana.cjs:132)).
- **Frecuencia:** el módulo de frecuencia de R4-FQ-1 (`hf_geo/frecuencia.py`) existe, pero queda fuera de la envolvente hasta la decisión 49.
- **Propósito:** **el motor no recibe ni registra el propósito de la obra.**

### 2.1 `ocupacion_cauce_natural`

| Regla | Exige o permite | Motor hoy | Brecha |
|---|---|---|---|
| OC-03 | Tr 100 para estructuras hidráulicas | Calcula Tr 100 y lo toma como principal | Coincide en el valor, pero no por propósito: el Tr 100 es fijo para todo caso |
| OC-04 | Mancha del caudal de 15 años | No calcula Tr 15 (no está en `TR_LIST`) ni manchas | **Falta el Tr 15.** La mancha es hidráulica y queda fuera del motor |
| OC-05 | Referencia Tr 100 | Tr 100 disponible | Sin brecha en el caudal |
| OC-08, OC-09, OC-11, OC-12 | Métodos, información, frecuencia y calibración de 6.1.2 | Ver §2.2 | Las mismas de §2.2 |
| OC-13 | Continuidad de agua y sedimentos entre pilas | Fuera del motor (hidráulica) | Fuera de alcance |
| OC-02, OC-06, OC-10 | `no_establecido` | — | El motor no debe suponer un Tr para captaciones ni para ocupaciones que no afectan la ronda |

### 2.2 `acotamiento_ronda_hidrica`

| Regla | Exige o permite | Motor hoy | Brecha |
|---|---|---|---|
| AR-T2, AR-T5 | Tr 15 (lóticos sin modificaciones y lénticos) | No calcula Tr 15 | **Brecha:** falta el Tr 15 en `TR_LIST` |
| AR-T3 | Tr mayor si domina otro fenómeno | Sin mecanismo para un Tr distinto de la lista | Brecha menor: no hay Tr configurable por la autoridad |
| AR-T4 | Al menos Tr 100 en lóticos modificados | Tr 100 principal | Sin brecha en el valor. El motor no clasifica el tramo como modificado o no |
| AR-M2, AR-M3 | Lluvia-escorrentía con ≥ 15 años en la cuenca; humedad antecedente en el **escenario promedio más desfavorable** | SCS-CN + HU con IDF; ARC II de diseño, ARC I/III solo como sensibilidad | **Revisar:** la guía pide el escenario promedio más desfavorable y el motor diseña con ARC II. No exige ni registra los 15 años de registro en la cuenca |
| AR-M4 | Cuencas no instrumentadas | El motor opera así cuando no hay registros | Sin brecha de método. No declara que la cuenca es no instrumentada |
| AR-M5 | Integrar información no sistemática | No implementado | Brecha (fuera del alcance actual) |
| AR-I1 | Series diarias ≥ 15 años, < 10 % de faltantes | R4-FQ-1 exige n ≥ 15 años válidos, con año válido ≥ 85 % y ≥ 80 % en los meses húmedos | Criterios distintos: FQ mide la completitud por año; la guía, por el total. Revisar la equivalencia |
| AR-I2 | Estudios de ≤ 5 años | No registra la antigüedad de los estudios de contraste (PIOM, POMCA) | Brecha de trazabilidad |
| AR-F1 | Probar varias distribuciones con pruebas de bondad de ajuste | FQ ajusta solo GEV y Gumbel por momentos L y elige por el IC90 de k | **Brecha:** sin pruebas de bondad de ajuste (KS, χ²) y solo dos distribuciones |
| AR-F2 | Mixta Fréchet tipo I (informa) | No implementada | Opcional, no exigida |
| AR-C1-C3 | Modelo calibrado y validado; ≥ 2 criterios de ajuste | El motor no se calibra. Hay contrastes (PIOM La Iguaná, Tc frente al retardo SIATA), pero no calibración-validación | **Brecha** |
| AR-H1-H5 | Modelación hidráulica, criterios de 30 cm, 10 % y 0,5 | Fuera del motor | Fuera de alcance: el motor entrega caudales |
| AR-M6 | Número de métodos o envolvente: `no_establecido` | Envolvente de la decisión 46 | La envolvente del motor no tiene soporte en estas fuentes; tampoco la contradicen |

### 2.3 `alcantarillado_pluvial_epm`

Sin cambios respecto de R4-NM-1. El detalle requisito por requisito está en [BRECHAS_MOTOR_NORMA.md](BRECHAS_MOTOR_NORMA.md):
- `alcantarillado_urbano` (Racional, A < 80 ha) no está implementado;
- en el dominio del motor no cumplen R02, R06, R07, R09, R10, R15, R22, R37, R38 y R44.

## 3. Lo que dice el radicado 020738 sobre criterios del AMVA

El docx se leyó completo: cuerpo, comentarios, notas al pie y encabezados. No se transcriben datos personales; la prueba verifica que ningún párrafo de destinatario, firmas, copias ni comentarios pasa al dato.

| Tema pedido | Resultado |
|---|---|
| Períodos de retorno | `no_establecido` |
| Métodos hidrológicos | `no_establecido` |
| Número de métodos | `no_establecido` |
| Envolvente | `no_establecido` |
| Validación de estudios hidrológicos | `no_establecido`. La «validación» del documento es **cartográfica** (alineamiento de la red de drenaje) |

- **Términos ausentes:** «retorno», «caudal», «envolvente», «modelaci», «frecuencia» y «crecient» no aparecen en ninguna parte del docx. El build lo verifica.
- **Lo que sí establece:**
  - RAD-01: es un concepto técnico **no vinculante**;
  - RAD-02: su objeto es la validación cartográfica de la red hidrográfica;
  - RAD-03: el AMVA es autoridad ambiental en Medellín **solo en el perímetro urbano**;
  - RAD-04: pide justificar los tramos transformados;
  - RAD-05: la escala 1:2000 basta para la cartografía del POT.
- **Ocupaciones de cauce:** las menciona solo como trámite que necesita claridad sobre el alineamiento (OC-A3).

## 4. Borrador de consulta (CP, mayo de 2017) frente a la guía de 2018

El borrador no es fuente. Cada fila se verifica con un marcador de texto en las dos versiones.

| Tema | Borrador 2017 | Guía 2018 | ¿Difiere? |
|---|---|---|---|
| Tr 15 y al menos 100 del componente hidrológico | p. 73 | 6.1.2.1.2, p. 88 | No |
| Anexo III: Tr 100 y mancha de 15 años | p. 128 | Anexo III, p. 159 | No |
| Registros de al menos 15 años | p. 47 | 4.2.2.3, p. 47 | No |
| Tabla de transectos | Primera columna «Tr = 100» (p. 83) | «Tr = > 50» (6.1.2.2.1.2.3, p. 94) | **Sí** |
| Tr de un evento histórico con testimonios | Promedio de los intervalos t1 a t4 (p. 84) | Años de registro entre número de intervalos sobre el umbral (6.1.2.2.2, p. 97) | **Sí** |
| Zona de inundación peligrosa (≥ 0,5; Tr 100) | En el manejo ambiental **prohíbe** obras y el establecimiento de personas (p. 101) | Delimita el área del componente hidrológico (6.1.2.1.2, p. 88). La frase de prohibición no aparece en ninguna página | **Sí** |

## 5. Interpretaciones mías (revisar)

1. **Remisión del Anexo III.** OC-08, OC-09, OC-11, OC-12 y OC-13 aplican a la ocupación del cauce los métodos, la información, la frecuencia, la calibración y la hidráulica de 6.1.2. Lo hacen por la remisión del Anexo III («bajo los criterios ya establecidos en el apartado 6.1.2»). El Anexo III no los repite.
2. **Tr de las estructuras hidráulicas.** El Tr 100 del Anexo III está bajo el título de infraestructura vial, de transporte y portuaria. Lo registré para esas estructuras (OC-03), no para toda ocupación.
3. **Exigencia de AR-T2.** Lo marqué `permite`: la guía dice que el límite «se puede definir» con Tr 15. AR-T5 (lénticos) dice «será» y quedó `exige`.
4. **AR-M3 frente a ARC II.** Leo «escenario promedio más desfavorable» como una brecha frente al diseño con ARC II, pero la guía no nombra la condición ARC. Queda para decisión de ingeniería.
5. **Autoridad en la ocupación de cauce.** Las fuentes no dan el régimen del permiso de ocupación de cauce. El único enlace con la autoridad es el caudal ambiental de las captaciones (OC-A1) y la jurisdicción del AMVA del radicado (OC-A2).

## 6. R4-NM-3 · El AMVA como autoridad en `ocupacion_cauce_natural` (dato v1.1)

El dato agrega `autoridad_por_jurisdiccion` al propósito, con dos jurisdicciones:
- `suelo_urbano_amva`: AMVA, perímetro urbano de Medellín (jurisdicción por AMVA-17 / OC-A2, radicado 020738). Reglas AMVA-01 a AMVA-17.
- `fuera_del_perimetro_urbano`: autoridad `no_establecido` (las fuentes no la nombran); rigen las reglas MADS OC-01, 03, 04, 05, 07, 08, 09, 11, 12 y 13.

Las reglas del AMVA van aparte de `reglas[]` para no cambiar los Tr del marco MADS (15 y 100), que el motor lee de ahí.

**Fuentes** (SHA-256 leído del `MANIFIESTO_SHA256.csv` de `NORMAS_AMVA_OCUPACION` y recalculado sobre cada archivo; 12 de 12 coinciden):
- Primaria: F-GAA-11 (versión 01, 13/09/2023), 9 p.
- Historia: hoja de vida de 2023 (8 p.): coincide en lo hidrológico e hidráulico; se cita como cita adicional.
- Documento Técnico del Acuerdo 009 (edición PDF de 88 p.; el `.doc` solo se verifica por identidad).
- Acuerdo 009 de 2012, dos copias con archivo distinto: escaneo sin capa de texto, solo identidad y número de páginas; el articulado no aporta reglas cuantitativas.
- Seis documentos internos o no normativos quedan registrados con su hash y sin citar (`fuentes_no_normativas_amva`). La clasificación es propuesta y debe confirmarla el responsable.

| Regla | Qué dice | Fuente y página | Motor hoy |
|---|---|---|---|
| AMVA-01 | Se ocupa el cauce dentro de la mancha de Tr 100 | F-GAA-11 p. 1 | Fuera de alcance (hidráulica) |
| AMVA-02 | Estudio hidrológico con Tr 2,33, 5, 10, 25, 50 y 100 | F-GAA-11 p. 3 | **Cumple** (la lista del motor es esa; una prueba la compara) |
| AMVA-03 | Análisis de secciones con Tr 2,33, 10, 25, 50 y 100 | F-GAA-11 p. 3 | Fuera de alcance |
| AMVA-04 | Obras en cauces: capacidad para al menos Tr 100 | Doc. Técnico p. 48 | Cumple el caudal; la capacidad es hidráulica |
| AMVA-05 | Cauces torrenciales: Q de Tr 100 mayorado 40 % | Doc. Técnico p. 43 | No cumple |
| AMVA-06 / 07 | Zonas de inundación Tr 10, 100, 500; creciente para Tr 2,33, 10, 25, 50, 100 y 500 | Doc. Técnico p. 43 / 42 | No cumple (no hay Tr 500) |
| AMVA-08 | Creciente de diseño con al menos cuatro métodos | Doc. Técnico p. 42 | No cumple (un solo método, SCS-HU) |
| AMVA-09 | Tc con al menos cuatro métodos | Doc. Técnico p. 42 | Sin evaluar |
| AMVA-10, 11 | Método distinto: se justifica / lo evalúa la autoridad | Doc. Técnico p. 43; F-GAA-11 p. 3 | — (permite) |
| AMVA-12 | Especificar Tc, intensidades y supuestos | F-GAA-11 p. 3 | Sin evaluar |
| AMVA-13 | Frecuencia de registros históricos: método recomendado | Doc. Técnico p. 43 | — (permite) |
| AMVA-14, 15 | Calibración del modelo hidráulico; socavación en la mancha de 100 años | F-GAA-11 p. 4 | Fuera de alcance |
| AMVA-16 | Tabla 6: Tr mínimos 15, 20, 25, 100 según área (escorrentía, no cauces) | Doc. Técnico p. 44 | — (informa) |
| AMVA-17 | El AMVA es autoridad solo en el perímetro urbano de Medellín | Radicado 020738, párr. 81 | — |

**Diferencias entre fuentes del AMVA** (`diferencias_entre_fuentes_amva`): F-GAA-11 pide Tr 5 y no Tr 500; el Documento Técnico pide Tr 500 y no Tr 5. En F-GAA-11 el segundo viñeto de 6.1 («2,33; 10, 25, 50 y 100») omite el Tr 5 del estudio hidrológico.

**Interpretaciones mías (revisar):**
1. Tomo F-GAA-11 como lista del trámite y la del motor coincide con ella; no decido cuál prevalece si el AMVA pide ambas.
2. «Perímetro urbano» y `suelo_urbano_amva` son lo mismo para esta unidad; el radicado dice «solo el perímetro urbano» de Medellín y no habla de otros municipios del Valle.
3. Los estados `sin_evaluar` (AMVA-09 y AMVA-12) significan que no se verificó contra el código; no que cumplan.
