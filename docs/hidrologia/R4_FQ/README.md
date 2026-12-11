# R4-FQ-1 · Análisis de frecuencia de caudales máximos anuales

Esta unidad fija los criterios sellados y el módulo de cálculo, probado solo con datos sintéticos. **No usa series reales.** Los criterios se sellaron antes de ver cualquier serie de caudal; la carpeta `01_DEM_HIDRO\IDEAM_DHIME_INVENTARIO\` no se abrió.

**Alcance (regla j):** este método no entra a la envolvente normativa de la decisión 46 (`R4_C3_DIAGNOSTICO_CN.md` §7.1, fila 46). Para que entre hace falta una decisión 49 posterior, tomada con resultados.

## Archivos

| Archivo | Qué es |
|---|---|
| `07_TOOLBOX/datos_gobernados/HF_FRECUENCIA_CRITERIOS.json` (v1.0) | Criterios de las reglas a-l con `sha256_contenido` |
| `07_TOOLBOX/datos_gobernados/build_frecuencia_criterios.py` | Lo escribe. Con `--comprobar` verifica que el archivo del repo es el que sale del script |
| `07_TOOLBOX/hf_geo/frecuencia.py` | Etiquetas, aprobación, años válidos, máximo anual, Mann-Kendall, momentos L, GEV y Gumbel, bootstrap, dominio del motor y estado. Verifica el hash de los criterios |
| `07_TOOLBOX/hf_geo/tests/test_frecuencia.py` | 51 pruebas con esperados calculados a mano |

## Reglas (resumen; el texto sellado está en el JSON)

| Regla | Contenido |
|---|---|
| a | **Etiquetas, lista cerrada.**<br>• Pico: `Q_MX_D` (diaria), `CAUDAL_H` (continua), `Q_MX_A` (anual).<br>• Verificación de completitud: `Q_MX_D` y `NVLG_CON`.<br>• No admisibles: `Q_MEDIA_D`, `HIS_Q_MEDIA_D`, `Q_MN_*` y `*_M`.<br>• Una etiqueta desconocida es error. Sin etiqueta de pico, el estado es `no_admisible_solo_media_diaria` |
| b | **Aprobación por punto.**<br>• Solo es admisible `1200 - Definitivo`.<br>• `900 - Preliminar` y `1100 - En revisión` se reportan aparte, por año y por aprobación.<br>• Cualquier otra aprobación es error. Nunca se infiere por la etiqueta |
| c | **Año válido** (año calendario), contando solo días con dato Definitivo: ≥ 85 % del año y ≥ 80 % en cada uno de abril, mayo, octubre y noviembre.<br>**Día con dato** (decisión de ingeniería sin fuente):<br>• series diarias: hay valor Definitivo;<br>• `CAUDAL_H`: ≥ 20 de 24 horas con dato Definitivo;<br>• `NVLG_CON`: mayor hueco sin dato Definitivo ≤ 3 h, contando 00:00 → primer dato y último dato → 24:00.<br>Un día que no cuenta no aporta al máximo.<br>**Hora legal:** día, hora y año se cortan en hora legal de Colombia (UTC−05:00). Toda `fecha_hora` lleva desfase explícito y se convierte; sin desfase es error |
| k | **Máximo anual,** lo calcula el motor:<br>• desde `Q_MX_D`; si ahí el año no es válido, desde `CAUDAL_H`;<br>• `Q_MX_A` solo entra si ese año pasa la regla c en `Q_MX_D` o en `NVLG_CON`;<br>• si no hay con qué verificarlo, el año queda `sin_verificacion_completitud` y no entra |
| d | **Longitud:** n ≥ 15 años válidos; si no, `insuficiente`. Un cuantil con T > 2n se marca `extrapolado` |
| e | **Estacionariedad:** Mann-Kendall al 5 %, a dos colas, con empates y corrección de continuidad. Si es significativo, la serie es `no_estacionaria` |
| f | **Ajuste** por momentos L: GEV (k exacto por bisección de τ3) y Gumbel. Se elige Gumbel si el IC90 bootstrap de k incluye 0 |
| g | **Bootstrap paramétrico:** 2000 réplicas, semilla 20261211 para k y 20261212 para los cuantiles, IC90 por percentiles 5 y 95 |
| h | **Periodos de retorno:** T = 2,33; 5; 10; 25; 50; 100 años |
| i | **Contraste por cada T:** `compatible`, `motor_sobreestima` o `motor_subestima`. La cuenca del motor debe tener origen `delimitada_por_el_motor`, coordenada y `cuenca.geojson` |
| l | **`fuera_de_dominio_motor`:** la cuenca queda fuera del dominio de la red IDF `HF_IDF_RED_EPM_2024`, con la regla de `hf_geo.thiessen_idf` (más del 10 % fuera, o sin intersección). En ese caso no hay contraste, aunque la serie sea suficiente |
| j | **Alcance:** fuera de la envolvente de la decisión 46 hasta que exista la decisión 49 |

**Precedencia de los estados:** `no_admisible_solo_media_diaria` → `insuficiente` → `no_estacionaria` → `fuera_de_dominio_motor` → estado por cada T.

## Citas

Las fórmulas de momentos L, GEV y Gumbel citan la fuente primaria, **Hosking (1990)**, J. R. Statist. Soc. B 52(1):105-124, y además **Hosking y Wallis (1997)**, por apéndice.

**Ningún número de ecuación está verificado.**
- No se pudo leer el texto de Hosking (1990): JSTOR exige un desafío de navegador, Wiley devolvió 403 y OUP solo muestra el resumen.
- El libro de Hosking y Wallis (1997) no está en disco.
- Por eso cada cita lleva `"localizador": null, "estado": "cita_pendiente_verificacion"`.
- La documentación de `lmom` aparece solo en `verificado_con` (función cuantil y signo de k), nunca como cita.

## Uso

```
cd 07_TOOLBOX
python datos_gobernados/build_frecuencia_criterios.py --comprobar
python -m hf_geo.frecuencia
python -m pytest -p no:cacheprovider -q hf_geo/tests/test_frecuencia.py
```

Desde Python:

```python
from hf_geo import frecuencia as fq
series = {"Q_MX_D": [{"fecha": "2001-01-01", "valor": 3.2, "aprobacion": "1200 - Definitivo"}, ...],
          "Q_MX_A": [{"anio": 2001, "valor": 95.0, "aprobacion": "1200 - Definitivo"}],
          "NVLG_CON": [{"fecha_hora": "2001-01-01T00:00-05:00", "valor": 0.41, "aprobacion": "1200 - Definitivo"}, ...]}
motor = {"cuenca": {"origen": "delimitada_por_el_motor", "coordenada": [x, y], "geojson": "…/cuenca.geojson"},
         "q_t": {10: q10, 100: q100}}
r = fq.analizar(series, motor)
r["estado_serie"], r["anios"], r["no_definitivo"], r["cuantiles"], r["dominio_motor"], r["contraste"]
```
