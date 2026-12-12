# Traspaso R4-NM-2 · Marco normativo del caudal de diseño según el propósito de la obra

Rama `ot-hf-r4-valores-fijos`, base `744651a`. Sesión del 2026-12-11. **Sin git add, commit ni push**: los hace el responsable.

## Reglas de la unidad

- `D:\HidroFlow` (MAIN) es solo lectura. **`git status --short` de MAIN = 479**, comprobado al cerrar con `--no-optional-locks`.
- Solo dato gobernado, prueba y documento: el motor no cambia.
- El SHA-256 de cada fuente se verificó contra su `MANIFIESTO_SHA256.csv` antes de leerla.
- Cada regla cita fuente, numeral y página (párrafo, en el docx) con una cita de menos de 15 palabras, o queda `no_establecido` con su razón.

## 1. Estado

| # | Tarea | Estado |
|---|---|---|
| 1 | `HF_MARCO_NORMATIVO_PROPOSITO.json` y `build_marco_normativo_proposito.py`, con `sha256_contenido` y `--comprobar` | **Hecha.** 3 propósitos, 10 campos, 55 reglas (51 con cita, 4 `no_establecido`), 56 citas verificadas |
| 2 | Criterios del AMVA en el radicado 020738 | **Hecha.** Los 5 temas pedidos quedan `no_establecido`; 5 reglas con lo que sí dice (RAD-01 a RAD-05) |
| 3 | `docs/hidrologia/R4_NM/MARCO_POR_PROPOSITO.md` | **Hecha.** Tabla por propósito, motor hoy y brecha, radicado y diferencias con el borrador de 2017 |
| 4 | `hf_geo/tests/test_marco_normativo_proposito.py` | **Hecha.** 19 pruebas (3 requieren las fuentes) |
| 5 | Suites, MAIN y este traspaso | **Hecha** (§2) |

## 2. Verificación

| Fuente | SHA-256 | Manifiesto |
|---|---|---|
| `NORMAS_MADS_RONDAS/GUIA_ACOTAMIENTO_RONDAS_MADS_2018.pdf` | `179389c12e0de732760c0a7fa80bd7c1e58636e8aa3b00691f90c29afb0c9c47` | igual |
| `NORMAS_MADS_RONDAS/RESOLUCION_957_2018.pdf` | `78b0faa7c2fab7a0e32d190166796b91dfd41621f5373d70c6ce7a8e35307ab2` | igual |
| `NORMAS_AMVA_RONDAS/Decreto_2245_29-12-2017-Ronda_Hidrica-a1.pdf` | `dad3ddf91670978399d9e592cb29c345f79743df34e1c5a1054d4bf38ce98bc3` | igual |
| `NORMAS_AMVA_RONDAS/Guía_modelación_Final_ agua superficial continental.pdf` | `1c8138e0dfb4e242fed71682a2d6bccd4ab3b8ca7a1a12738f1520447e67000f` | igual |
| `NORMAS_AMVA_RONDAS/RespuestaRadicado_020738.docx` | `3078db9007111dad0821ded59229ea65519f7a4a289f10a78a859e83fdc82395` | igual |
| `NORMAS_AMVA_RONDAS/Guia_Acotamiento Rondas_Hidricas_CP_Retiros.pdf` (excluida; solo diferencias) | `1d95c2d07d55e0aac97425add42d02f81b737bd4d4774e3e49d3f6fda15a47a3` | igual |
| `HF_REQUISITOS_NORMA_EPM.json` v1.0 (referencia) | `sha256_contenido` `0956c90776f686bd716f04d994c25458e1a749169cad8544058c7b3aaa442641` | recalculado, igual |

- **Manifiesto AMVA:** al iniciar la unidad, `NORMAS_AMVA_RONDAS/MANIFIESTO_SHA256.csv` estaba vacío (3 bytes, solo BOM) y no se leyó ninguna fuente AMVA. El responsable lo llenó (4 filas, modificado 2026-12-11 20:24:19); los 4 hashes se verificaron antes de leer.
- **Archivos sin manifiesto:** la carpeta conserva el docx con su nombre largo original, que no está en el manifiesto. Por instrucción del responsable se ignoró y se usó `RespuestaRadicado_020738.docx`; ambos tienen el mismo SHA-256.
- **Dato:** `HF_MARCO_NORMATIVO_PROPOSITO.json` v1.0.
  - `sha256_contenido`: `c14cbcfd38dc89056ae632cac6f648f851cf2d8ecfac567cc03f32090eadb770`.
  - SHA-256 del archivo: `0e25b7ce75873c9028e191b229bd8d1b69cff929e3da2e1a331f8a6f802bc961`.
- **`build_marco_normativo_proposito.py --comprobar`** (con `HIDROFLOW_DATA_ROOT`): exit 0.
  - El archivo es igual al que sale del build.
  - 6 fuentes con SHA-256 verificado, 56 citas en su página o párrafo y 12 marcadores del borrador de 2017.
- **`--comprobar` sin `HIDROFLOW_DATA_ROOT`:** exit 0 (citas no verificadas).
- **pytest** desde `07_TOOLBOX`, con `HIDROFLOW_DATA_ROOT`: 472 pasan, exit 0 (453 anteriores + 19).
- **`node --test proxy/tests/*.test.cjs`** desde `01_APP/HIDROFLOW`: 83 pasan, exit 0.

## 3. Hallazgos para decisión

1. **Tr 15 años.** Las fuentes lo exigen para la ronda en lóticos sin modificaciones y en lénticos (AR-T2, AR-T5), y para la mancha de la infraestructura lineal (OC-04). No está en la `TR_LIST` del motor (2,33-100).
2. **El motor no recibe el propósito.** Su Tr 100 principal coincide con OC-03 y AR-T4, pero no por propósito.
3. **Frecuencia de máximos.** La guía exige probar varias distribuciones con pruebas de bondad de ajuste (AR-F1). R4-FQ-1 ajusta solo GEV y Gumbel y elige por el IC90 de k.
4. **Calibración y validación.** La guía exige modelos calibrados y validados (AR-C1). El motor no se calibra; tiene contrastes.
5. **Número de métodos o envolvente:** `no_establecido` en todas las fuentes, incluido el radicado del AMVA. La envolvente del Decreto 2245 es de criterios (geomorfológico, hidrológico y ecosistémico), no de métodos hidrológicos.
6. **Humedad antecedente.** La guía pide el escenario promedio más desfavorable (AR-M3); el motor diseña con ARC II (decisión 37).
7. **Radicado 020738.** No trae criterios hidrológicos: trata la validación cartográfica de la red de drenaje. Es un concepto no vinculante, y el AMVA es autoridad ambiental en Medellín solo en el perímetro urbano.

Las interpretaciones propias están en `MARCO_POR_PROPOSITO.md` §5.

## 4. Archivos para el commit

```
07_TOOLBOX/datos_gobernados/HF_MARCO_NORMATIVO_PROPOSITO.json
07_TOOLBOX/datos_gobernados/build_marco_normativo_proposito.py
07_TOOLBOX/hf_geo/tests/test_marco_normativo_proposito.py
docs/hidrologia/R4_NM/MARCO_POR_PROPOSITO.md
docs/hidrologia/R4_NM/README.md
docs/hidrologia/R4_C3/TRASPASO_NM_2.md
```

Mensaje sugerido: `R4-NM-2: marco normativo del caudal de diseno por proposito (MADS rondas, Dec. 2245, AMVA) y brechas del motor`.
