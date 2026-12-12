# R4-NM-1 · Requisitos normativos de caudal de diseño (EPM GD-AS002)

Esta unidad lee la norma EPM GD-AS002 «Normas de Diseño de Sistemas de Alcantarillado» y fija, como dato gobernado, lo que exige o permite para el caudal de diseño pluvial. **No cambia el motor.**

La norma es el PDF con SHA-256 `f2d6f9e3428015ebc3b39b4181fcb2bcfbcc9c06edc34d051329389cac30147f`, verificado contra el manifiesto de `01_DEM_HIDRO\NORMAS_EPM\`. Su control de cambios termina en la Versión 2, Revisión 0 (2025-02-14); el archivo se llama «RevB».

## Archivos

| Archivo | Qué es |
|---|---|
| `07_TOOLBOX/datos_gobernados/HF_REQUISITOS_NORMA_EPM.json` (v1.0) | 47 requisitos (R01-R47) con dominio, numeral, página del PDF, página impresa y cita textual de menos de 15 palabras, o `no_establecido`. Lleva `sha256_contenido` |
| `07_TOOLBOX/datos_gobernados/build_requisitos_norma_epm.py` | Lo escribe. Con el PDF verifica el SHA-256, las citas en su página y las filas de la tabla A.6-2. Calcula el cotejo de CN de R37 desde `HF_CN_CATALOGO_TR55` y `HF_CN_MAPEO_CORINE_N3`. Con `--comprobar` compara el archivo del repo |
| `07_TOOLBOX/hf_geo/tests/test_requisitos_norma_epm.py` | 14 pruebas. Hash, forma de cada requisito, dominios, borde del Racional y cotejo de CN, con los valores de la A.6-2 escritos a mano. Con el PDF: citas y cita alterada |
| `docs/hidrologia/R4_NM/BRECHAS_MOTOR_NORMA.md` | Tabla requisito por requisito frente al motor, separada por dominio, con estado y `alcance_de_la_brecha` |
| `docs/hidrologia/R4_C3/TRASPASO_NM_1.md` | Traspaso de la unidad |

## Contenido del dato (resumen)

| Tema | Requisito |
|---|---|
| Método | Racional obligatorio con dominio **A < 80 ha** (R03-R05). Fuera de él: SWMM (6.4) o métodos de 6.5 que EPM elige, con infiltración por Horton, SCS o Green y Ampt (R06-R12) |
| Rangos | HU de 0,5 a 2500 ha, con caudal medido (R09-R10). Sin método para más de 2500 ha (R14) |
| Envolvente | No la exige (R13) |
| Período de retorno | Tabla 6-1: 5 años (< 10 ha), 10 años (10-1000 ha), 100 años para canales de más de 1000 ha (R16, R47). Canales: el Tr de la autoridad competente (R17). Bombeo: 50 años (R18) |
| IDF | Anexo 6.1, coeficientes 2024 de 14 estaciones, Gumbel, Tr de 2,33 a 100 años (R20-R22) |
| Tc | Tc = Te (FAA) + Tt; SCS o Kerby solo con aprobación de EPM; de 3 a 15 min (R25-R31). Nada para cuencas naturales (R32) |
| C y CN | C de la tabla 6-3 con C = 0,85·I + 0,15 (R33-R35). CN de la tabla A.6-2 de Chow (R37). Conversión por humedad antecedente con A.6-4 y A.6-5 (R38). ARC de diseño no establecido (R39) |
| Factores | No establecidos para el caudal pluvial (R42) |
| Cuencas rurales | No establecidas (R46) |

**Brechas** (detalle en `BRECHAS_MOTOR_NORMA.md`): 7 cumplen, 23 no cumplen, 11 no aplican y 6 no están en la norma. De los 23 `no_cumple`:
- 13 son del dominio `alcantarillado_urbano`, que el motor no tiene implementado;
- 10 están en el dominio del motor (`cuenca_natural` y `general`).

## R4-NM-2 · Marco normativo por propósito

[MARCO_POR_PROPOSITO.md](MARCO_POR_PROPOSITO.md) y `HF_MARCO_NORMATIVO_PROPOSITO.json` (v1.0, con `build_marco_normativo_proposito.py` y `test_marco_normativo_proposito.py`):
- lista cerrada de propósitos: `ocupacion_cauce_natural`, `acotamiento_ronda_hidrica` y `alcantarillado_pluvial_epm` (este último por referencia a este dato);
- fuentes: guía MADS de rondas 2018, Resolución 957, Decreto 2245, guía de modelación y radicado AMVA 020738;
- traspaso: `docs/hidrologia/R4_C3/TRASPASO_NM_2.md`.

## Uso

```
cd 07_TOOLBOX
$env:HIDROFLOW_DATA_ROOT = 'D:\HidroFlow\01_DEM_HIDRO'
python datos_gobernados/build_requisitos_norma_epm.py --comprobar
python -m pytest -p no:cacheprovider -q hf_geo/tests/test_requisitos_norma_epm.py
```

- Sin `HIDROFLOW_DATA_ROOT`, `--comprobar` compara el archivo pero no verifica las citas, y las dos pruebas con PDF se omiten.
- Para escribir el archivo hace falta el PDF.
