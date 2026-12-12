# Traspaso R4-NM-1 · Requisitos normativos de caudal de diseño (EPM GD-AS002)

Rama `ot-hf-r4-valores-fijos`, base `a601e9b`. Sesión del 2026-12-11. **Sin git add, commit ni push**: los hace el responsable.

## Reglas de la unidad

- `D:\HidroFlow` (MAIN) es solo lectura. **`git status --short` de MAIN = 479**, comprobado al cerrar con `--no-optional-locks`.
- Solo lectura de la norma y un dato gobernado: el motor no cambia.
- Cada requisito cita numeral y página o queda `no_establecido`, sin suponer. Las citas textuales tienen menos de 15 palabras; el resto va parafraseado.

## 1. Estado

| # | Tarea | Estado |
|---|---|---|
| 1 | Extraer los requisitos de caudal de diseño pluvial | **Hecha.** 47 requisitos (R01-R47) |
| 2 | `HF_REQUISITOS_NORMA_EPM.json` y `build_requisitos_norma_epm.py` con `--comprobar` | **Hecha** |
| 3 | `BRECHAS_MOTOR_NORMA.md` | **Hecha,** separada por dominio |
| 4 | Prueba en `hf_geo/tests` | **Hecha.** 14 pruebas |
| A1 | Dominio de cada requisito, tabla por dominio y `alcance_de_la_brecha` | **Hecha** |
| A2 | Cotejo celda por celda de la tabla A.6-2 con el catálogo CN del motor | **Hecha.** Hay diferencias: no_cumple |
| A3 | Borde del Racional A < 80 ha con las dos citas | **Hecha** (R04) |
| A4 | Identificación de GT-AS-004 | **Hecha** (§5) |
| A5 | README y este traspaso | **Hecha** |
| A6 | Hash, `--comprobar`, suites y MAIN | **Hecha** (§2) |

## 2. Hashes y verificación

| Archivo | Valor |
|---|---|
| PDF GD-AS002 (`NORMAS_EPM/GD-AS002-NormaDisenoAlcantarillado_RevB.pdf`) | SHA-256 `f2d6f9e3428015ebc3b39b4181fcb2bcfbcc9c06edc34d051329389cac30147f`, igual al manifiesto |
| `HF_REQUISITOS_NORMA_EPM.json` v1.0 | `sha256_contenido` `0956c90776f686bd716f04d994c25458e1a749169cad8544058c7b3aaa442641` |
| `HF_REQUISITOS_NORMA_EPM.json` v1.0 | SHA-256 del archivo `42e0460d65f57bbb5626b2fe0c6b0e1562c96c1610e6534981f94ffcdada9650` |
| Insumo del cotejo: `HF_CN_CATALOGO_TR55` v1.1 | `sha256_contenido` `d53d5322d4ca2dc846c41d49c2344850b37430c1678f6872636dc74daba941c3` |

- **`build_requisitos_norma_epm.py --comprobar`** (con `HIDROFLOW_DATA_ROOT`): exit 0.
  - El archivo es igual al que sale del build.
  - 41 citas verificadas en su página.
  - 20 filas de la tabla A.6-2 verificadas en la página 107.
- **pytest** desde `07_TOOLBOX`: 453 pasan, exit 0 (439 anteriores + 14).
- **`node --test proxy/tests/*.test.cjs`** desde `01_APP/HIDROFLOW`: 83 pasan, exit 0.

## 3. Decisiones de ingeniería aplicadas (del responsable, antes del commit)

1. **Dominio.** Cada requisito lleva `dominio`:
   - `alcantarillado_urbano`: 16 requisitos;
   - `canal`: 2;
   - `cuenca_natural`: 17;
   - `general`: 12.

   Para tener el dominio `canal`, R47 separa las filas de canales de la tabla 6-1; R16 queda con los tramos. En `alcantarillado_urbano`, un `no_cumple` significa solo que el motor no tiene ese dominio implementado (columna `alcance_de_la_brecha`).
2. **CN.** Cotejo celda por celda de la tabla A.6-2 con `HF_CN_CATALOGO_TR55`, en las filas que usa el mapeo CORINE.
   - Coinciden 6 de las 13 filas usadas.
   - Difieren 2:
     - `bosque_buena`, grupo A: 30 en el motor, 25 en la norma;
     - `cultivos_hilera_recta_buena`: 67/78/85/89 en el motor, 72/81/88/91 en la fila «tierra cultivada sin tratamiento de conservación».
   - 5 filas no existen en la A.6-2: bosque-pastos, matorral, pastos regular, suelo desnudo y agua.
   - Estado de R37: **no_cumple**.
   - Además, la A.6-2 es de Chow (nota 1: SCS 1972) y el catálogo es TR-55 de 1986: no son la misma edición.
3. **Borde del Racional.** R04 fija el dominio en A < 80 ha, con las dos citas («menor que 80», p. 92; «máximo 80», p. 93). Se adopta la lectura en la que ambas coinciden. R05 conserva las limitaciones con otra cita.

## 4. Interpretaciones mías (revisar)

1. Asigné el dominio `cuenca_natural` a los métodos de 6.4, 6.5 y el Anexo 6.2. La norma los da «para áreas en las cuales no pueda aplicarse el método Racional»; no los llama métodos de cuenca natural.
2. **Correspondencias del cotejo de CN, fijadas por descripción:**
   - `cultivos_hilera_recta_buena` ↔ «tierra cultivada sin tratamiento de conservación»;
   - `afloramiento_roca` ↔ «parqueaderos, techos», la misma analogía que usa el catálogo;
   - `urbano_residencial_65` ↔ «506 m² o menos (65 %)»;
   - `pastos_regular` queda sin fila: «áreas abiertas, condiciones aceptables» tiene los mismos valores, pero es otro uso.
3. **Uso de filas por el motor:** una fila cuenta como usada si una clase CORINE la asigna, directamente o por equivalencia. `pastos_pobre` y `cultivos_curvas_terrazas_buena` no las asigna ninguna clase y coinciden con la A.6-2.
4. **R47 (canales > 1000 ha, Tr 100) = cumple,** porque el motor calcula Tr 100 y lo toma como principal. El motor no clasifica la obra como canal.
5. **R38 (conversión de humedad antecedente) = no_cumple.** Solo afecta la sensibilidad ARC I/III, no el diseño en ARC II.

## 5. GT-AS-004 (solo identificación, sin extraer requisitos)

- **Archivo:** `D:\HidroFlow\01_DEM_HIDRO\NORMAS_EPM_GT_AS_004\GT-AS-004GuiaSistemasAlmacenamientoRegulacionAguasLluvias_RevA.pdf`, 19 páginas, 1 473 211 bytes.
- **Título:** EPM, Guía Técnica GT-AS-004 «Guía de Diseño de Sistemas de Almacenamiento y Regulación de Aguas Lluvias».
- **Versión:** Versión 1, Revisión 0 (2026-01-07, Creación). El archivo dice «RevA».
- **SHA-256:** `2da7006cdb192201267e8eec8acbefb3c2b78994fc95a2d8a2006def27b66eb1`, igual al de su `MANIFIESTO_SHA256.csv`.
- **Índice** (páginas 2 y 3 del PDF):
  1. Alcance; 2. Generalidades (premisas, clasificación);
  3. Diseño hidrológico:
     - 3.1 período de retorno, 3.2 IDF, 3.3 distribución temporal, 3.4 pérdidas;
     - 3.5 hidrograma, 3.6 herramientas de simulación, 3.7 caudal pico para la sección;
     - 3.8 volumen de almacenamiento, 3.9 caudal regulado, 3.10 seccionamiento;
  4. Diseño hidráulico, y siguientes.
- **Uso en el repo (`datos_gobernados`):** solo `HF_DIST_EPM_GT_AS_004_T4.json` (con `build_dist_epm_gt_as_004.py`). Es la tabla 4, distribución temporal de la lluvia, primer cuartil: el hietograma por defecto del motor (decisión 38).
- **Lo que trata el índice de los cuatro temas pedidos:**
  - **Cuencas naturales o rurales:** solo el título de la **tabla 5**, «Número de curva para suelo urbano, natural y mixto (Adaptado de Chow et al., 1994)», en la página 8 (según la lista de tablas de la página 3). El índice no tiene numeral propio para cuencas naturales o rurales.
  - **Métodos para más de 2500 ha:** el índice no los trata.
  - **Tc de cuencas naturales:** el índice no los trata.
  - **Varios métodos o envolvente:** el índice no los trata.

## 6. Pendientes

1. Decidir si el motor implementa el dominio `alcantarillado_urbano`, en particular el Racional para A < 80 ha. Le faltan:
   - un dato gobernado de C (coberturas → tabla 6-3);
   - Te por FAA y Tt;
   - límites de Tc de 3 a 15 min;
   - un nuevo umbral en `evaluarRacionalPorArea`: hoy dice 500 ha y la norma 80 ha.
2. Resolver las brechas en el dominio del motor:
   - R06, R07, R09 y R10 (métodos y rango del HU);
   - R02 (escenario de cobertura a 30 años);
   - R15 (trazabilidad del Tr);
   - R22 (IDF: 6 estaciones del Anexo 6.1 que faltan en la red);
   - R37 (CN: `bosque_buena` A y `cultivos_hilera_recta_buena`);
   - R38 (conversión ARC);
   - R44 (procedencia del DEM).
3. Para las cuencas de más de 2500 ha (La Iguaná, 5067 ha), la norma no da método. La segunda naturaleza de la envolvente de la decisión 46 tendrá que venir de otra fuente.
4. Leer la tabla 5 de GT-AS-004 (página 8) en otra unidad: es la única entrada de su índice sobre suelo natural.
