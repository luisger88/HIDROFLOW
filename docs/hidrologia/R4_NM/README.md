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

## R4-PR-1 · El motor recibe el propósito de la obra

`hf_hydro_cli.cjs --proposito <id>` (lista cerrada de `HF_MARCO_NORMATIVO_PROPOSITO`). Con él, `ContratoCuenca.json` lleva un bloque `marco_normativo`, que arma `proxy/marco_normativo.cjs`. Sin la opción, la salida no cambia (byte a byte).

| Propósito | Qué agrega el motor |
|---|---|
| `ocupacion_cauce_natural` | Tr 100 exigido (OC-03), Tr 15 de la mancha (OC-04) y Tr 100 de referencia (OC-05), con Q15 y Q100. `no_establecido_en_fuentes` para captaciones y presas (OC-06), obras de protección (OC-07) y ocupación que no afecta la ronda (OC-02). Reglas que el motor no cumple, por remisión. Sensibilidad ARC III |
| `acotamiento_ronda_hidrica` | Tr 15 (AR-T2 permite, AR-T5 exige) y al menos Tr 100 (AR-T4), con Q15 y Q100. AR-T3 sin Tr en las fuentes. Reglas que el motor no cumple: calibración (AR-C1), series ≥ 15 años (AR-I1, AR-I3), varias distribuciones con bondad de ajuste (AR-F1), entre otras. Sensibilidad ARC III (AR-M3) |
| `alcantarillado_pluvial_epm` | `fuera_de_dominio_norma_epm` si A ≥ 80 ha; si no, `metodo_racional_no_implementado` (R03, R04). Sin caudales |

Reglas del cálculo:
- **Tr 15:** la IDF gobernada está tabulada por Tr. Su intensidad se interpola linealmente en la variable de Gumbel entre Tr 10 y Tr 25, y el caudal se marca `interpolado_idf`.
- **ARC III:** es sensibilidad. Nunca reemplaza el caudal de diseño, que sigue con ARC II.
- **Errores:** un propósito inválido da código 2; un dato gobernado alterado (marco o norma EPM), código 1.

Resultado en La Iguaná: `R4_C3_DIAGNOSTICO_CN.md` §7.12. Traspaso: `docs/hidrologia/R4_C3/TRASPASO_PR_1.md`.

```
cd 01_APP/HIDROFLOW
node --test proxy/tests/marco_normativo_pr_1.test.cjs
```

## R4-NM-3 · AMVA como autoridad en `ocupacion_cauce_natural`

`HF_MARCO_NORMATIVO_PROPOSITO.json` pasa a **v1.1**: `autoridad_por_jurisdiccion` con las reglas AMVA-01 a AMVA-17 (perímetro urbano de Medellín) y, fuera de él, las reglas MADS. Las fuentes están en `01_DEM_HIDRO\NORMAS_AMVA_OCUPACION\` (fuera de git, con su manifiesto); su SHA-256 se lee del manifiesto, no se teclea.
- [MARCO_POR_PROPOSITO.md](MARCO_POR_PROPOSITO.md) §6: reglas, páginas y estado en el motor.
- [HALLAZGOS_APP_NORMATIVO.md](HALLAZGOS_APP_NORMATIVO.md): afirmaciones sin fuente en la app, criterios `cumple: true` fijos y el Decreto 1541 (solo diagnóstico).
- El motor agrega, con `--proposito ocupacion_cauce_natural`, el bloque `autoridad_por_jurisdiccion`. Sin `--proposito` la salida es idéntica byte a byte.
- Traspaso: `docs/hidrologia/R4_C3/TRASPASO_NM_3.md`.

## Uso

```
cd 07_TOOLBOX
$env:HIDROFLOW_DATA_ROOT = 'D:\HidroFlow\01_DEM_HIDRO'
python datos_gobernados/build_requisitos_norma_epm.py --comprobar
python -m pytest -p no:cacheprovider -q hf_geo/tests/test_requisitos_norma_epm.py
```

- Sin `HIDROFLOW_DATA_ROOT`, `--comprobar` compara el archivo pero no verifica las citas, y las dos pruebas con PDF se omiten.
- Para escribir el archivo hace falta el PDF.
