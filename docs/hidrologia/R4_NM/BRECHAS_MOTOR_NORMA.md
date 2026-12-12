# R4-NM-1 · Brechas del motor frente a la norma EPM GD-AS002 (caudal de diseño pluvial)

Rama `ot-hf-r4-valores-fijos`, base `a601e9b`. 2026-12-11. Solo lectura de la norma: **el motor no cambia en esta unidad**.

## Fuente y dato gobernado

- **Norma:** EPM GD-AS002, «Normas de Diseño de Sistemas de Alcantarillado», 204 páginas.
  - Control de cambios (portada): última fila Versión 2, Revisión 0 (2025-02-14), «Actualización Anexo 6.1 y capítulo 8.6».
  - El nombre del archivo dice «RevB»; la identidad del documento la fija el SHA-256.
  - **SHA-256 del PDF:** `f2d6f9e3428015ebc3b39b4181fcb2bcfbcc9c06edc34d051329389cac30147f`, verificado contra `NORMAS_EPM/MANIFIESTO_SHA256.csv`.
- **Dato gobernado:** [HF_REQUISITOS_NORMA_EPM.json](../../../07_TOOLBOX/datos_gobernados/HF_REQUISITOS_NORMA_EPM.json) v1.0, 47 requisitos (R01-R47). Cada uno lleva:
  - `dominio`;
  - numeral, página del PDF y página impresa, o `no_establecido`.
- **Build:** [build_requisitos_norma_epm.py](../../../07_TOOLBOX/datos_gobernados/build_requisitos_norma_epm.py).
  - Verifica las 41 citas en su página, con su encabezado y su numeral.
  - Verifica las 20 filas de la tabla A.6-2 en la página 107.
  - Coteja el CN con el catálogo del motor.
- **Paginación:** el número impreso coincide con la página del PDF, salvo la 88, cuyo encabezado dice 6-103.
- **Ecuaciones:** transcritas de la imagen de la página.

## Qué se leyó del motor

- **Proxy:**
  - `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs`;
  - `src/services/hidroEngine.js`;
  - `src/dominio/arcNeh630.js` y `huNeh630.js`;
  - `proxy/tormenta_c4.cjs`, `idf_estaciones.cjs` y `contraste_iguana.cjs`.
- **hf_geo:**
  - `thiessen_idf.py`;
  - `producir_cn.py`, `catalogo_cn.py` y el mapeo `HF_CN_MAPEO_CORINE_N3`;
  - `mod_01`-`mod_05` (delimitación);
  - `contraste_iguana.py`.

## Dominios y estados

| Dominio | Qué agrupa |
|---|---|
| `alcantarillado_urbano` | Redes de alcantarillado: Racional (A < 80 ha), Tc = tiempo de entrada + tiempo de recorrido, C de la tabla 6-3, tramos de la tabla 6-1 |
| `canal` | Canales de drenaje: numeral 8.7 y filas de la tabla 6-1 para más de 1000 ha |
| `cuenca_natural` | Métodos para áreas donde no aplica el Racional (6.4, 6.5, Anexo 6.2) y lo que la norma no trata de cuencas naturales o rurales. **Es el dominio del motor** |
| `general` | IDF, período de retorno general, áreas de drenaje, factores, alcance |

- **Estados:**
  - **cumple**;
  - **no_cumple**;
  - **no_aplica**: obligación fuera del cálculo de caudal, u opción que la norma permite y no exige;
  - **no_establecido_en_norma**.
- **Columna `alcance_de_la_brecha`:**
  - En `alcantarillado_urbano`, un `no_cumple` significa solo que **el motor no tiene ese dominio implementado**. No es un defecto de su cálculo de cuencas naturales.
  - En los demás dominios, un `no_cumple` es una brecha dentro del dominio en que el motor sí opera.

## Conteos por dominio

| Dominio | cumple | no_cumple | no_aplica | no_establecido_en_norma | Total |
|---|---|---|---|---|---|
| cuenca_natural | 4 | 6 | 3 | 4 | 17 |
| general | 2 | 4 | 4 | 2 | 12 |
| canal | 1 | 0 | 1 | 0 | 2 |
| alcantarillado_urbano | 0 | 13 | 3 | 0 | 16 |
| **Total** | **7** | **23** | **11** | **6** | **47** |

Los 23 `no_cumple` se reparten así:
- 13 son de un dominio no implementado (`alcantarillado_urbano`);
- 10 están en el dominio del motor: 6 de `cuenca_natural` y 4 de `general`.

## Dominio cuenca_natural (el del motor)

| Req. | Norma (numeral, pág. PDF) | Qué exige o permite | Qué hace hoy el motor | Estado | alcance_de_la_brecha |
|---|---|---|---|---|---|
| R06 | 6.2.4, p. 89 | Fuera del Racional: métodos de 6.4 o 6.5 con infiltración del Anexo 6.2 | SCS-CN (modelo A.6.2.2, admitido) + HU adimensional NEH-630 cap. 16; ese HU no es SWMM (6.4), ni HU medido (6.5.1), ni HUS de 6.5.2 | no_cumple | Brecha en el dominio del motor: la transformación lluvia-escorrentía no es de las admitidas |
| R07 | 6.5, p. 99 | EPM establece cuál método de 6.5 se usa | No registra ninguna elección de EPM | no_cumple | Brecha en el dominio del motor (trazabilidad de la elección) |
| R08 | 6.4, p. 97 | Permite SWMM (sin rango de área) | No implementado | no_aplica | — |
| R09 | 6.5.1, p. 99 | HU válido entre 0,5 y 2500 ha | No comprueba el rango; aplica el HU a cualquier área (La Iguaná = 5067 ha) | no_cumple | Brecha en el dominio del motor |
| R10 | 6.5.1, p. 99 | El HU exige caudal medido en campo | HU sintético sin caudal medido | no_cumple | Brecha en el dominio del motor |
| R11 | 6.5.2.1, p. 101 | HUS tipo Snyder con Ct y Cp de una cuenca instrumentada | No implementado en la CLI | no_aplica | — |
| R12 | Anexo 6.2, p. 106 | Infiltración por Horton, SCS o Green y Ampt | SCS-CN ([hidroEngine.js:182](../../../01_APP/HIDROFLOW/src/services/hidroEngine.js:182)) | cumple | — |
| R14 | — | Sin método para A > 2500 ha | Calcula igual con SCS-CN + HU | no_establecido_en_norma | — |
| R24 | A.6.2.3, p. 110 | El diseñador escoge la curva de precipitación según el Tr | Tabla 4 de EPM GT-AS-004, interpolación lineal (decisión 38) | cumple | — |
| R32 | — | Sin fórmulas de Tc para cuencas naturales | Promedio de 7 fórmulas empíricas (decisión 42, provisional) | no_establecido_en_norma | — |
| R36 | A.6.2.2, p. 106 | P = (Pt − 0,2S)²/(Pt + 0,8S); S = 25,4(1000/CN − 10) | λ = 0,2 y S = 25400/CN − 254 mm ([hidroEngine.js:162](../../../01_APP/HIDROFLOW/src/services/hidroEngine.js:162)): idénticas | cumple | — |
| R37 | A.6.2.2 (Tabla A.6-2), p. 107 | Tabla de CN de Ven T. Chow | Catálogo `HF_CN_CATALOGO_TR55` v1.1. Cotejo celda por celda: 2 filas usadas difieren y 5 no existen en la A.6-2 (ver abajo) | no_cumple | Brecha en el dominio del motor: la fuente de CN difiere en 5 celdas de filas que el motor usa |
| R38 | A.6.2.2, p. 107 | CN I = CN − 2,45(100 − CN)^0,62; CN III = CN + 0,6(100 − CN)^0,953 | Tabla 10-1 de NEH-630 cap. 10 (decisión 33, [arcNeh630.js:61](../../../01_APP/HIDROFLOW/src/dominio/arcNeh630.js:61)); solo en la sensibilidad ARC I/III | no_cumple | Brecha en el dominio del motor; afecta solo la sensibilidad, no el diseño (ARC II) |
| R39 | — | No fija el ARC de diseño | ARC II (decisión 37) | no_establecido_en_norma | — |
| R40 | A.6.2.2, p. 108 | CN equivalente ponderado por % impermeable | Con `--cn --impermeable`, mezcla con CN 98 ([hidroEngine.js:76](../../../01_APP/HIDROFLOW/src/services/hidroEngine.js:76)). Con el CN de C3, las filas urbanas de TR-55 ya incluyen lo impermeable | cumple | — |
| R41 | A.6.2.1, p. 106 | Horton y Green y Ampt como alternativas | No implementados | no_aplica | — |
| R46 | — | Sin exigencias para cuencas rurales o naturales | El motor está hecho para ellas | no_establecido_en_norma | — |

### R37 · Cotejo celda por celda de la tabla A.6-2 con el catálogo CN del motor

- **Insumos:**
  - Catálogo `HF_CN_CATALOGO_TR55` v1.1, `sha256_contenido` `d53d5322…`.
  - Uso de cada fila según `HF_CN_MAPEO_CORINE_N3`: asignación directa o por equivalencia.
- **Celdas:** de las 32 comparables en filas que usa el motor, **5 difieren**.
- **Origen:** la tabla A.6-2 es de Ven T. Chow y su nota 1 remite a Soil Conservation Service, 1972, cap. 9. El catálogo es TR-55 (1986). No son la misma edición, así que la regla «mismo origen SCS 1986» no se cumple.

| Fila del motor | Uso | Fila A.6-2 | Motor A/B/C/D | Norma A/B/C/D | Estado |
|---|---|---|---|---|---|
| urbano_comercial_85 | diseño | Áreas comerciales (85 %) | 89/92/94/95 | 89/92/94/95 | coincide |
| urbano_industrial_72 | diseño | Distritos industriales (72 %) | 81/88/91/93 | 81/88/91/93 | coincide |
| urbano_residencial_65 | diseño | Residencial 506 m² o menos (65 %) | 77/85/90/92 | 77/85/90/92 | coincide |
| vial_pavimentada | diseño | Calles pavimentadas con cunetas y alcantarillados | 98 | 98 | coincide |
| afloramiento_roca | diseño | Parqueaderos, techos (analogía del catálogo) | 98 | 98 | coincide |
| pastos_buena | diseño | Pastizales, condiciones óptimas | 39/61/74/80 | 39/61/74/80 | coincide |
| **bosque_buena** | diseño | Bosques: cubierta buena | **30**/55/70/77 | **25**/55/70/77 | **difiere en A** |
| **cultivos_hilera_recta_buena** | diseño | Tierra cultivada sin tratamiento de conservación | **67/78/85/89** | **72/81/88/91** | **difiere en A, B, C y D** |
| bosque_pastos_huerto_buena | diseño | — | 32/58/72/79 | — | sin fila en A.6-2 |
| matorral_buena | diseño | — | 30/48/65/73 | — | sin fila en A.6-2 |
| pastos_regular | diseño | — (áreas abiertas «aceptables» tiene los mismos valores, pero es otro uso) | 49/69/79/84 | — | sin fila en A.6-2 |
| suelo_desnudo | diseño | — | 77/86/91/94 | — | sin fila en A.6-2 |
| agua | diseño | — | 98 | — | sin fila en A.6-2 |
| pastos_pobre | no usada | Pastizales, condiciones pobres | 68/79/86/89 | 68/79/86/89 | coincide |
| cultivos_curvas_terrazas_buena | no usada | Tierra cultivada con tratamiento de conservación | 62/71/78/81 | 62/71/78/81 | coincide |

- `bosque_buena` en el grupo A da 30 en el motor y 25 en la norma.
- `cultivos_hilera_recta_buena` difiere en las cuatro celdas.
  - La A.6-2 no distingue condición hidrológica en tierra cultivada.
  - La correspondencia «hilera recta ↔ sin tratamiento de conservación» la fijé por descripción.

## Dominio general

| Req. | Norma (numeral, pág. PDF) | Qué exige o permite | Qué hace hoy el motor | Estado | alcance_de_la_brecha |
|---|---|---|---|---|---|
| R01 | 6.1, p. 88 | Cap. 6: redes de aguas lluvias del drenaje urbano de EPM | Calcula caudales de cuencas naturales, no redes | no_aplica | — |
| R02 | 6.2.1, p. 88 | Período de diseño 30 años; considerar cambios de impermeabilidad | CN de la cobertura actual (AMVA 2022-2023); sin escenario a 30 años | no_cumple | Brecha en el dominio del motor |
| R13 | — | No exige varios métodos ni envolvente | Envolvente de la decisión 46 con la regla del PIOM §3.6.2 ([contraste_iguana.cjs:133](../../../01_APP/HIDROFLOW/proxy/contraste_iguana.cjs:133)) | no_establecido_en_norma | — |
| R15 | 6.2.2, p. 88 | Tr justificado y aprobado por EPM, o tabla 6-1 | Calcula Tr 2,33-100 y toma Tr 100 como principal ([hf_hydro_cli.cjs:379](../../../01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:379)); no registra justificación ni aprobación | no_cumple | Brecha en el dominio del motor (trazabilidad del Tr) |
| R18 | 9.3.1, p. 159 | Estación de bombeo protegida contra Tr 50 | Fuera del motor | no_aplica | — |
| R20 | 6.3.1, p. 93 | Verificar IDF actualizadas de EPM | Red gobernada `HF_IDF_RED_EPM_2024` (curvas EPM 2024-11-05) | cumple | — |
| R21 | 6.3.1, p. 94 | Si se calculan IDF: Gumbel u otra, análisis regional | El motor no calcula IDF | no_aplica | — |
| R22 | Anexo 6.1, p. 104 | Coeficientes 2024 de 14 estaciones; última actualización | 8 estaciones idénticas en los 18 coeficientes; 6 del Anexo faltan y la red tiene 6 que el Anexo no lista (ver abajo) | no_cumple | Brecha en el dominio del motor |
| R42 | — | Sin factor de seguridad ni mayoración del caudal pluvial | Factor ×2 / ×1,5 del PIOM en el diseño normativo de la decisión 46 | no_establecido_en_norma | — |
| R43 | 6.2.3, p. 89 | Áreas por SIG, consistentes con el drenaje natural | Delimitación por DEM (`mod_01`-`mod_05`) | cumple | — |
| R44 | 6.2.3, p. 89 | Información geográfica de EPM o de Planeación Municipal | hf_geo no exige ni registra que el DEM provenga de EPM o de Planeación | no_cumple | Brecha en el dominio del motor (procedencia del DEM) |
| R45 | 3.3.1, p. 44 | Límite de cuenca aprobado previamente por EPM | Aprobación administrativa, fuera del motor | no_aplica | — |

### IDF: Anexo 6.1 frente a `HF_IDF_RED_EPM_2024`

Comparación de k, n y c para Tr de 2,33 a 100 años, sobre el texto de la página 104.

- **Iguales en los 18 coeficientes (8):**
  - Mazo 2701034, Caldas 2701036, Fabricato 2701037, San Antonio de Prado 2701038;
  - Villa Hermosa 2701045, San Cristóbal 2701046, Ayurá 2701093, Medellín 2701517.
- **En el Anexo y no en la red (6):**
  - Chorrillos 2701035, Alto San Andrés 2701053;
  - Palmas 2308023, Vasconia 2308024, Rionegro La Macarena 2308027, Rebose Pantanillo 2308760.
- **En la red y no en el Anexo (6):**
  - Girardota 2701056, Niquía 2701076, Cucaracho 2701114;
  - Astillero 2701115, Copacabana 2701122, Pedregal 2701481.

## Dominio canal

| Req. | Norma (numeral, pág. PDF) | Qué exige o permite | Qué hace hoy el motor | Estado | alcance_de_la_brecha |
|---|---|---|---|---|---|
| R17 | 8.7.3.1, p. 141 | Perfil de canales con el Tr de la autoridad competente | No calcula perfiles hidráulicos | no_aplica | — |
| R47 | 6.2.2 (Tabla 6-1), p. 89 | Tr 100 para canales que drenan > 1000 ha | Calcula Tr 100 y lo toma como principal en toda corrida | cumple | El Tr coincide; el motor no clasifica la obra como canal |

## Dominio alcantarillado_urbano (no implementado en el motor)

| Req. | Norma (numeral, pág. PDF) | Qué exige o permite | Qué hace hoy el motor | Estado | alcance_de_la_brecha |
|---|---|---|---|---|---|
| R03 | 6.2.4, p. 89 | Racional obligatorio | Solo «considerado_no_ejecutado» en `decision_tree.json` ([hf_hydro_cli.cjs:1046](../../../01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:1046)) | no_cumple | Dominio no implementado en el motor |
| R04 | 6.3, p. 92 y 93 | Dominio del Racional A < 80 ha (dos citas; se adopta la lectura en que ambas coinciden) | `evaluarRacionalPorArea` califica de «competente» hasta 5 km² = 500 ha ([hf_hydro_cli.cjs:780](../../../01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:780)) | no_cumple | Dominio no implementado. Además, el árbol de decisión declara un umbral (500 ha) distinto del de la norma |
| R05 | 6.3, p. 93 | Limitaciones del Racional | No las registra | no_cumple | Dominio no implementado en el motor |
| R16 | 6.2.2 (Tabla 6-1), p. 89 | Tramos: Tr 5 (< 10 ha) y 10 (10-1000 ha) | No hay tramos de red | no_cumple | Dominio no implementado en el motor |
| R19 | 7.3, p. 111 | Combinado = Q lluvias + Q residuales | Fuera del motor | no_aplica | — |
| R23 | 6.3.2, p. 94 | Racional: i de la IDF con D = Tc | Sin Racional | no_cumple | Dominio no implementado en el motor |
| R25 | 6.3.4, p. 95 | Tc = Te + Tt | Tc = promedio de 7 fórmulas de cuenca natural | no_cumple | Dominio no implementado en el motor |
| R26 | 6.3.4.1, p. 95 | Te por FAA (ec. 6-8) | No calculado | no_cumple | Dominio no implementado en el motor |
| R27 | 6.3.4.1, p. 95 | Te por SCS o Kerby con aprobación de EPM | No calculados | no_aplica | — |
| R28 | 6.3.4.2, p. 97 | Tt = L/(60·v) en tubería | No calculado | no_cumple | Dominio no implementado en el motor |
| R29 | 6.3.4.3, p. 97 | Tc mínimo 3 min | Sin piso | no_cumple | Dominio no implementado en el motor |
| R30 | 6.3.4.3, p. 97 | Tc máximo 15 min | Sin techo | no_cumple | Dominio no implementado en el motor (el límite es de redes, no de cuencas naturales) |
| R31 | 6.3.4.3, p. 97 | Iteración ≤ 1 %; mayor Tc en confluencias | Diseño de red | no_aplica | — |
| R33 | 6.3.3, p. 94 | C ponderado por área, al final del período de diseño | No calcula C | no_cumple | Dominio no implementado en el motor |
| R34 | 6.3.3 (Tabla 6-3), p. 94 | Coeficientes de impermeabilidad de la tabla 6-3 | No los usa | no_cumple | Dominio no implementado en el motor |
| R35 | 6.3.3, p. 95 | C = 0,85·I + 0,15 | No implementada | no_cumple | Dominio no implementado en el motor |

## Métodos de naturaleza distinta al SCS que la norma admite

Las naturalezas siguen el catálogo de la decisión 46 (`HF_CONTRASTE_IGUANA.catalogo_naturalezas`). Las variantes lluvia-escorrentía son la misma naturaleza que el SCS:
- pérdidas por SCS, Horton o Green y Ampt;
- transformación por HU, HUS o SWMM.

| Método | Naturaleza | Rango de aplicación en la norma | ¿El motor podría calcularlo? |
|---|---|---|---|
| **Método Racional** (6.3, ec. 6-3: Q = 2,78·C·i·A) | racional | A < 80 ha (R04) | **Sí.** Ya tiene área, IDF (8 estaciones del Anexo) y Tr. Le faltan:<ul><li>C: tabla 6-3 y ec. 6-6, con un mapeo de coberturas a la tabla 6-3 como dato gobernado;</li><li>Te por FAA: longitud y pendiente del flujo superficial;</li><li>Tt;</li><li>límites de Tc de 3 a 15 min.</li></ul> |

Es el **único** método de naturaleza distinta que la norma admite para el caudal pluvial.

- La norma no admite el análisis de frecuencias de caudales ni la regionalización. En 6.3.1 el análisis de frecuencias es de lluvias.
- Los demás métodos admitidos son de la misma naturaleza que el SCS:
  - SWMM (6.4): sin rango de área;
  - HU medido (6.5.1): 0,5-2500 ha, con caudal medido;
  - HUS tipo Snyder (6.5.2): cuenca instrumentada o parecida.

**Consecuencia:** para La Iguaná (5067 ha) ningún método de la norma aplica.
- La envolvente con ≥ 2 naturalezas de la decisión 46 no puede armarse solo con métodos de esta norma.
- El Racional sirve como segunda naturaleza solo para cuencas o subcuencas de menos de 80 ha.
