# Traspaso R4-NM-3 · AMVA como autoridad en `ocupacion_cauce_natural`

Rama `ot-hf-r4-valores-fijos`, base `e3825f5`. 2026-12-11. **Sin git add, commit ni push**: los hace el responsable.

## Reglas de la unidad

- `D:\HidroFlow` (MAIN) es solo lectura. **`git status --short` de MAIN = 479** (`--no-optional-locks`), comprobado al cerrar.
- Las fuentes viven fuera de git, en `01_DEM_HIDRO\NORMAS_AMVA_OCUPACION\`, con su `MANIFIESTO_SHA256.csv`. No se escribió nada en esa carpeta en esta sesión: ya estaba completa.
- Los SHA-256 no se copiaron del borrador de traspaso: se leyeron del manifiesto y se recalcularon sobre cada archivo (12 de 12 coinciden, bytes incluidos).
- Sin `--proposito`, la salida del motor es idéntica byte a byte (§3).
- `TRASPASO_R4-NM-3.md` (raíz del worktree) es el borrador parcial: **no va al commit**; queda sin rastrear.

## 1. Estado

| # | Tarea | Estado |
|---|---|---|
| 1 | Dato gobernado v1.1 y build | **Hecha.** `autoridad_por_jurisdiccion` (AMVA en el perímetro urbano de Medellín; fuera, `no_establecido` y reglas MADS), 17 reglas AMVA con cita o `no_establecido`, 6 fuentes nuevas con hash del manifiesto, 6 documentos no normativos registrados sin citar, `diferencias_entre_fuentes_amva` e historial (`cambios` 1.0 y 1.1). `--comprobar` verifica 82 citas |
| 2 | Motor y prueba de Tr | **Hecha.** `marco_normativo.cjs`: versión 1.1, sello nuevo, tabla `EVALUACION_MOTOR_AMVA` y bloque `autoridad_por_jurisdiccion` solo con `--proposito ocupacion_cauce_natural`. Prueba nueva: la lista de Tr de `hf_hydro_cli.cjs` es igual a la del dato |
| 3 | Diagnóstico de la app | **Hecho** (solo documento): `HALLAZGOS_APP_NORMATIVO.md` |
| 4 | Suites y MAIN | **Hecha** (§2) |
| 5 | Documentación | **Hecha**: `MARCO_POR_PROPOSITO.md` §6, README de `R4_NM` y este traspaso |

**Dato** `HF_MARCO_NORMATIVO_PROPOSITO.json` v1.1: `sha256_contenido` `1473704754cb06acc5dfc3bc90b918abb2a6c631c363373faf69d7c4573665a5` (v1.0: `c14cbcfd…eb770`). El motor sella el nuevo.

## 2. Verificación

**SHA-256 de las fuentes AMVA** (leídos del manifiesto, recalculados con `Get-FileHash`, 12 de 12 iguales):

| Archivo | SHA-256 | Bytes |
|---|---|---|
| `F-GAA-11_Hoja_de_Vida_Ocupacion_Cauces_2024.pdf` | `0743C08F3698B8894ECB8C0FF66C7D069A97E7CDBEF3BC1A096B92F0DE1DF39E` | 278948 |
| `Hoja_de_Vida_Permiso_Ocupacion_Cauces_AMVA.pdf` | `C1776900B1D8D69386A1A7EF68530329D818E086BE852A0431FCA627F5705A62` | 319479 |
| `AM009_Directrices_lineamientos_estudios_2019.pdf` | `81AE539BC21CF6A9550AF5BA254249D1A92C56F38563962B38C98EC04BC72B5A` | 5125902 |
| `AM009_2012_Documento_Tecnico_Directrices_REV_DEFINITIVO.doc` | `ECC95DAF2A36591628BF6E7DC22B51B4161E6E0B645DFDBF46F94A06C494024F` | 531968 |
| `ACUERDO_METROPOLITANO_009_2012.pdf` | `5F610D330111C7BE23D8C2C4086CF3064073D9D63769C0912D3BCF532B1E858E` | 568450 |
| `AM009_2012_Acuerdo_copia_OneDrive.pdf` | `97F5FB9ECC0EAA43E7EF6BDAF3742A44892C8746C20D637A1903DA1A3F6BF155` | 568459 |
| `Anexo2_Propuesta_ocupacion_cauce_2022.pdf` | `1EAD4CDAEC117D8673C246F341A18F0EE93F19FFF2FDE4BC5164D58468130E5A` | 3529292 |
| `Documentacion_solicitud_permiso_2024.pdf` | `2B7E96674086DE1EE02ED39F651BFE82AB43C476181E6B4AA92989610CAF2F56` | 1368628 |
| `Estandarizacion_permiso_ocupacion_cauce_2021.docx` | `BBD9E16DD191F36724B9D5CB574C418F7C898051F2DB9718B2BFD14E193B4943` | 2092749 |
| `Requisitos_Estudios_basicos_diseno_hidraulico_2018.docx` | `DFA4F65EDB12500BB0A15D254A592522425FC26322EF480B2AC10992AE1D8DBD` | 20610 |
| `Requisitos_minimos_2024.docx` | `19F1130F010B4F5F033CD110069B413C7F90AD97BA728C4C417C3B02E26D8D34` | 15992 |
| `Requisitos_Ocupacion_cauce_tecnicos_2018.docx` | `9C6EFAE7CC19C17272B0EEA79AFFB8DA55BDE484F1085E0D0C5D83724B731FBE` | 22713 |

**`build_marco_normativo_proposito.py --comprobar`:** con `HIDROFLOW_DATA_ROOT`, exit 0 (12 fuentes con SHA-256 verificado, 82 citas, 12 marcadores); sin la variable, exit 0 (citas no verificadas).

**Suites:**
- `node --test proxy/tests/*.test.cjs` desde `01_APP/HIDROFLOW`: **103 pasan, exit 0** (96 anteriores + 7 de `marco_normativo_nm_3.test.cjs`).
- `python -m pytest -p no:cacheprovider -q` desde `07_TOOLBOX`, con `HIDROFLOW_DATA_ROOT=D:\HidroFlow\01_DEM_HIDRO`: **483 pasan, exit 0** (472 anteriores + 11).
- **MAIN:** `git --no-optional-locks status --short` = **479**.

## 3. Regresión de la salida del motor (La Iguaná)

Mismo método de R4-PR-1: `parametros_IGUANA.json`, `lcp_div` 15,6665 km, `--cn 79.07 --impermeable 0 --estacion "SAN CRISTOBAL"`, `Date` congelada, misma carpeta de corrida antes y después, y una segunda corrida «antes» idéntica a la primera.

**Sin `--proposito`: los 7 archivos son idénticos antes y después** (6 de salida + stderr vacío; incluye stdout):

| Archivo | SHA-256 (antes = después) |
|---|---|
| `ContratoCuenca.json` | `2f6db5c97e5617593211ccf48df2e5ff5446c5ba691ce96dcaf943604ca9ee16` |
| `tormenta_diseno.json` | `acdf48e1bb11bd08edc7276564ef22ffcf30dc9f1e2066ed3b5e80549d1fcb91` |
| `decision_tree.json` | `dd8a5c87dfc4b74e904f739fcf63118a74a25d4d97bca8d82dd4e3e50b4e4b1b` |
| `hidrograma_qt.csv` | `5f82599f012681095ab4be2a6fee252b0d46d08584930c2bf7c2aa536fd95a26` |
| `cn_origen.json` | `1e1c4549339e0d82343e12186fd3220cb3c46cbaeeb223ff756ccdc6d9fd639f` |
| stdout | `ddce8634a747b634c645478feca154f7584a60d089bc091ba6070066b5db6b65` |
| stderr (vacío) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

Los hashes de `ContratoCuenca.json`, `decision_tree.json` y stdout dependen de la ruta de la corrida: sirven para comparar en la misma carpeta, no entre máquinas ni con los de `TRASPASO_PR_1.md`.

**Con `--proposito`:** solo cambia `ContratoCuenca.json`; los otros 6 archivos son idénticos.
- `acotamiento_ronda_hidrica` y `alcantarillado_pluvial_epm`: cambian solo 3 líneas, la identidad del dato (`version` 1.0→1.1, `sha256_contenido`, `sha256_archivo`). Ningún texto de salida cambia.
- `ocupacion_cauce_natural`: esas 3 líneas más el bloque nuevo `autoridad_por_jurisdiccion` (adición; ningún campo ni texto existente cambia).

## 4. Hallazgos para decisión

1. **El Documento Técnico del AMVA exige al menos cuatro métodos** para la creciente de diseño (p. 42, AMVA-08). Corrige la conclusión de R4-NM-2 («ninguna fuente exige varios métodos»), que no incluía estas fuentes. El motor usa un solo método.
2. **Lista de Tr:** F-GAA-11 pide Tr 5 y no Tr 500; el Documento Técnico, Tr 500 y no Tr 5. La del motor es la de F-GAA-11 (AMVA-02, comprobada por prueba). El motor no calcula Tr 500 ni mayora 40 % en cauces torrenciales (AMVA-05 a 07).
3. **Clasificación de las fuentes** (normativa, histórica, interna): propuesta mía, el manifiesto no trae esa columna. Confirmarla.
4. **Fuera del perímetro urbano** la autoridad queda `no_establecido`: las fuentes leídas no nombran a otra. La app lista Corantioquia y Cornare sin fuente (`HALLAZGOS_APP_NORMATIVO.md`, N3).
5. **Estados `sin_evaluar`** (AMVA-09 y AMVA-12): no se verificó contra el código si el motor los cumple (Tc con cuatro métodos; especificación de supuestos). No significan cumplimiento.
6. **Acuerdo 009, dos copias** con archivo distinto (568 450 y 568 459 bytes): contenido no comparado por costo; solo difieren en el encabezado del PDF. El articulado no aporta reglas cuantitativas. Son escaneos sin capa de texto: solo identidad.
7. **App:** `HALLAZGOS_APP_NORMATIVO.md` (7 afirmaciones sin fuente, 3 criterios `cumple: true` fijos, el HTML no usa el checklist, Decreto 1541 hoy en el 1076 de 2015). La cita del artículo del Decreto 1076 es de mi conocimiento, sin fuente en el repo: verificarla.

## 5. Archivos para el commit

Nuevos:
```
01_APP/HIDROFLOW/proxy/tests/marco_normativo_nm_3.test.cjs
docs/hidrologia/R4_C3/TRASPASO_NM_3.md
docs/hidrologia/R4_NM/HALLAZGOS_APP_NORMATIVO.md
```

Modificados:
```
01_APP/HIDROFLOW/proxy/marco_normativo.cjs
01_APP/HIDROFLOW/proxy/tests/marco_normativo_pr_1.test.cjs
07_TOOLBOX/datos_gobernados/HF_MARCO_NORMATIVO_PROPOSITO.json
07_TOOLBOX/datos_gobernados/build_marco_normativo_proposito.py
07_TOOLBOX/hf_geo/tests/test_marco_normativo_proposito.py
docs/hidrologia/R4_NM/MARCO_POR_PROPOSITO.md
docs/hidrologia/R4_NM/README.md
```

**No va al commit:** `TRASPASO_R4-NM-3.md` (raíz, sin rastrear).

Mensaje sugerido: `R4-NM-3: el AMVA como autoridad de la ocupacion de cauce en el perimetro urbano (F-GAA-11, Documento Tecnico del Acuerdo 009) y hallazgos normativos de la app`.
