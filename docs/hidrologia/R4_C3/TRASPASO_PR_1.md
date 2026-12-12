# Traspaso R4-PR-1 · El motor recibe el propósito de la obra

Rama `ot-hf-r4-valores-fijos`, base `69f30c3`. Sesión del 2026-12-11. **Sin git add, commit ni push**: los hace el responsable.

## Reglas de la unidad

- `D:\HidroFlow` (MAIN) es solo lectura. **`git status --short` de MAIN = 479**, comprobado al cerrar con `--no-optional-locks`.
- Los valores esperados de las pruebas salen de un cálculo independiente (Python, `math`, fuera del motor), nunca de la salida del código.
- Sin `--proposito`, la salida del motor es idéntica byte a byte a la anterior (§2).

## 1. Estado

| # | Tarea | Estado |
|---|---|---|
| D1 | Tr 15 | **Hecha.** La IDF gobernada está **tabulada por Tr** (`HF_IDF_RED_EPM_2024`: k-n-c por Tr; la ecuación `i = k/(c + d)^n` no incluye T). Se aplica el segundo caso: la intensidad se interpola linealmente en y = −ln(−ln(1 − 1/T)) entre Tr 10 y Tr 25, estación por estación, y el caudal se marca `"interpolado_idf"` |
| D2 | `--proposito` y bloque `marco_normativo` | **Hecha.** Tr exigidos, permitidos e informados con su cita; caudales; `tr_diseno_por_caso` con `no_establecido_en_fuentes` (Q15 y Q100 y la nota de la autoridad); `reglas_motor` con `no_cumple_motor` y su razón |
| D3 | ARC III | **Hecha.** `sensibilidad_arc_iii` (AR-M3) para ocupación y ronda, con `reemplaza_caudal_de_diseno: false` y la nota sobre el período de retorno del caudal. El diseño sigue con ARC II |
| D4 | Dominio EPM | **Hecha.** A ≥ 80 ha → `fuera_de_dominio_norma_epm`; A < 80 ha → `metodo_racional_no_implementado`. El umbral y el borde se leen de R04 en `HF_REQUISITOS_NORMA_EPM`. No se implementa el Racional |
| D5 | Paridad JS-Python | **No aplica.** La IDF y los hidrogramas solo se calculan en `hf_hydro_cli.cjs`. `hf_geo` no evalúa la IDF; `condiciones_d31.py` solo lee `tormenta_diseno.json`. `hidroflow_cli.py` no pasa `--proposito` (§4) |
| — | Pruebas, suites, documentación y este traspaso | **Hecha** (§2 y §3) |

**Diseño del módulo** (`proxy/marco_normativo.cjs`):
- **Verificación del dato:** el marco y la norma EPM se verifican con su `sha256_contenido`, que debe coincidir con el contenido y con el valor sellado en el módulo (`c14cbcfd…eb770` y `0956c907…442641`). Si alguno falla, error con código 1.
- **Reglas evaluadas:** la tabla de qué no cumple el motor vive en el módulo, no en el dato, porque describe al motor. Cada regla que nombra debe existir en el dato con la misma exigencia; si no, error.
- **Sin `--proposito`:** el módulo se carga, pero el marco no se lee.
- **Cambio en el motor sin propósito:** solo un parámetro opcional (`interp`) en `idfI`, `idfPonderada`, `calcHietograma` y `calcularTr`. Su valor por defecto deja el cálculo como estaba.

## 2. Verificación

**Corrida de La Iguaná antes y después**:
- **Configuración:** `parametros_IGUANA.json`, `lcp_div` 15,6665 km, `--cn 79.07 --impermeable 0 --estacion "SAN CRISTOBAL"`.
- **Fecha congelada:** `Date` se congela con un `-r` de prueba para que `fecha` y `generado_en` no cambien entre corridas.
- **Referencia:** se guardó antes de tocar el motor; una segunda corrida, también antes, salió idéntica.
- **Después de los cambios:** `diff -r` sin diferencias en los 8 archivos, en dos corridas.

| Archivo | SHA-256 (antes = después) |
|---|---|
| `ContratoCuenca.json` | `82dda0ad5a4878a049e8ee070a8418ebea68c3f4817b4ec706e0ed02d1b4b63c` |
| `tormenta_diseno.json` | `acdf48e1bb11bd08edc7276564ef22ffcf30dc9f1e2066ed3b5e80549d1fcb91` |
| `decision_tree.json` | `24eb61d444fcd10e9e9df59ff95e2ac30ca8aef7e9f5e20dc53b4bd819cb14fb` |
| `hidrograma_qt.csv` | `5f82599f012681095ab4be2a6fee252b0d46d08584930c2bf7c2aa536fd95a26` |
| `cn_origen.json` | `1e1c4549339e0d82343e12186fd3220cb3c46cbaeeb223ff756ccdc6d9fd639f` |
| stdout | `f12a6969a426ecda81d9488c05c9f15bd0c3b0ebb23bad6f2e1db7669fa89b72` |

Los hashes dependen de la ruta de la corrida (`entrada_hf_geo`, `salidaPath`): sirven para comparar en la misma carpeta, no entre máquinas.

**Con propósito:** `tormenta_diseno.json`, `decision_tree.json`, `hidrograma_qt.csv` y `cn_origen.json` quedan iguales byte a byte. `ContratoCuenca.json` sin el bloque `marco_normativo` también es igual byte a byte. Lo comprueba la prueba.

**Tr 15 a mano** (SAN CRISTOBAL, 2701046):

| d (min) | i10 (mm/h) | i25 (mm/h) | i15 (mm/h) | Motor |
|---|---|---|---|---|
| 60 | 50,721529603 | 57,130017396 | 53,583110191 | — (función) |
| 96,298 (D de La Iguaná) | 36,090618591 | 40,532746158 | 38,074160797 | 38,074161; P15 = 61,11 mm |

Con y15 = 2,673752092, y10 = 2,250367327 e y25 = 3,198534261. A 60 min, i10 e i25 coinciden con las intensidades publicadas (50,7 y 57,1 mm/h).

**La Iguaná con propósito:**
- **Caudales de diseño:** Q15 = 151,97 m³/s (`interpolado_idf`, entre Q10 = 136,62 y Q25 = 171,61) y Q100 = 226,92 m³/s.
- **ARC III (CN 91):** Q15 = 291,03 y Q100 = 391,33 m³/s.
- **Norma EPM:** 5 067 ha → `fuera_de_dominio_norma_epm`.

**Suites** (exit codes):
- `node --test proxy/tests/*.test.cjs` desde `01_APP/HIDROFLOW`: **96 pasan, exit 0** (83 anteriores + 13 de `marco_normativo_pr_1.test.cjs`).
- `python -m pytest -p no:cacheprovider -q` desde `07_TOOLBOX`, con `HIDROFLOW_DATA_ROOT=D:\HidroFlow\01_DEM_HIDRO`: **472 pasan, exit 0** (sin cambios).
- **MAIN:** `git --no-optional-locks status --short` = **479**.

## 3. Pruebas nuevas (`proxy/tests/marco_normativo_pr_1.test.cjs`, 13)

| Prueba | Qué comprueba |
|---|---|
| IDF tabulada por Tr | Forma de la ecuación, lista de Tr, k-n-c de SAN CRISTOBAL y cotejo con las intensidades publicadas |
| Tr 15 a mano | y10, y15 e y25; i15 a 60 min; extremos de la interpolación |
| Tr 15 en el motor | i10, i25 e i15 a D = 96,298 min; P15; Q10 < Q15 < Q25; marca `interpolado_idf` |
| Sin propósito | Sin bloque y reproducible byte a byte |
| Con propósito | Resto de salidas idénticas byte a byte |
| `ocupacion_cauce_natural` | Tr exigidos y permitidos, cita de OC-03, casos `no_establecido_en_fuentes`, `reglas_motor` |
| `acotamiento_ronda_hidrica` | Tr 15 y al menos Tr 100; `no_cumple_motor` de AR-C1, AR-I1, AR-F1 y otras |
| `alcantarillado_pluvial_epm` | Fuera de dominio, citas R03 y R04, sin caudales ni ARC III |
| ARC III | `hidrogramas` igual; Q de diseño intacto; ARC III > ARC II; Q100 ARC III igual al de `tormenta_diseno.json` |
| Propósito inválido | `puente_vial`, mayúsculas y sin valor → código 2, sin salidas |
| Borde EPM | 79,99 ha → `metodo_racional_no_implementado`; 80 ha → `fuera_de_dominio_norma_epm` (función y motor) |
| Dato alterado | Marco sin rehash, marco con rehash y norma EPM → error; motor → código 1; sin propósito no se lee |
| Lista cerrada | Igual en el dato y en `--proposito` |

## 4. Hallazgos y pendientes para decisión

1. **ARC III casi duplica el caudal en La Iguaná:** ×1,92 en Tr 15 y ×1,72 en Tr 100. Si se adopta la lectura de AR-M3 («escenario promedio más desfavorable»), el cambio en el diseño es grande. Sigue como sensibilidad (D3).
2. **AR-T3:** el motor no admite un Tr fijado por la autoridad. Queda `no_cumple_motor`, y en `tr_diseno_por_caso` como `no_establecido_en_fuentes`.
3. **`hidroflow_cli.py` no pasa `--proposito` al motor.** Agregarlo exige validar la lista cerrada también en Python (paridad). No se hizo en esta unidad.
4. **`decision_tree.json` no registra el propósito.** Se dejó igual para no cambiar su huella.
5. **Interpretación propia:** las reglas marcadas `fuera_de_alcance_motor` (hidráulica: AR-H1, H2, H4, H5 y OC-13) no se pidieron en D2. Se agregaron para no dejar reglas exigidas sin estado. Pueden quitarse si se prefiere solo `no_cumple_motor`.

## 5. Archivos para el commit

```
01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs
01_APP/HIDROFLOW/proxy/marco_normativo.cjs
01_APP/HIDROFLOW/proxy/tests/marco_normativo_pr_1.test.cjs
docs/hidrologia/R4_NM/README.md
docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md
docs/hidrologia/R4_C3/TRASPASO_PR_1.md
```

Mensaje sugerido: `R4-PR-1: el motor recibe el proposito de la obra y calcula el marco normativo gobernado (Tr 15 por Gumbel, ARC III de sensibilidad, dominio EPM)`.
