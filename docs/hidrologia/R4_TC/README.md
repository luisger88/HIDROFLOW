# R4-TC-1 · Tc contrastado con el retardo observado lluvia → nivel (decisión 42)

Diagnóstico completo: `docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md` §7.11. Nota en la fila 42: `docs/hidrologia/R4_C4_DIAGNOSTICO.md` §8.2 y §8.4.

## Datos gobernados

| Archivo | Qué es |
|---|---|
| `07_TOOLBOX/datos_gobernados/HF_TC_RETARDO_CRITERIOS.json` (v1.1) | Criterios fijados antes de descargar series (v1.0) y aclarados sin cambiar umbrales (v1.1: núcleo por masa continua, estados de la regla común y serie del pico, `respuesta.serie_del_pico`) |
| `07_TOOLBOX/datos_gobernados/HF_EVENTOS_RETARDO_TC.json` (v1.1) | Eventos aceptados, tL por evento, mediana e IC 90 % por estación y Tc del motor. Lo escribe el builder |

## Reproducción (desde la raíz del repo, en este orden)

Variables: `$env:PYTHONDONTWRITEBYTECODE='1'` y `$env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'`.

1. **Descargas SIATA** (idempotente; solo acepta ese destino, que es la única escritura autorizada fuera del repo):
   `python -I docs/hidrologia/R4_TC/descargar_siata_tc1.py --destino D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS`
2. **Criterios v1.1** (desde la copia sellada de la v1.0 en `salidas/historia_v1_0/`, verificando su hash):
   `python docs/hidrologia/R4_TC/escribir_criterios_v1_1.py`
3. **Eventos** (unos 4,5 min; escribe el dato gobernado, `salidas/bitacora_qc_tc1.json` y `salidas/candidatos_rechazados_tc1.csv`):
   `cd 07_TOOLBOX; python datos_gobernados/build_eventos_retardo_tc.py`
4. **Compatibilidad** (la calcula el motor; nadie declara ganador):
   `node 01_APP/HIDROFLOW/proxy/tc_retardo.cjs evaluar --salida docs/hidrologia/R4_TC/salidas/compatibilidad_tc1.json`
5. **Comparación v1.0 / v1.1**: `node docs/hidrologia/R4_TC/comparar_v1_0_v1_1.cjs`
6. **Remanso S2, receptor** (cuencas delimitadas con `hf_geo.cli delimitar` en cada estación, con su `temp/`):
   `python -I docs/hidrologia/R4_TC/remanso_estaciones.py --cuencas <dir con E333…E182> --salida docs/hidrologia/R4_TC/salidas/remanso_tc1.json`
7. **Remanso S2, histéresis (cota de Jones)** (unos 5 min): `python docs/hidrologia/R4_TC/histeresis_jones.py` → `salidas/histeresis_tc1.json`

## Pruebas

- `cd 07_TOOLBOX; python -m pytest -p no:cacheprovider -q hf_geo/tests/test_retardo_tc.py` (con `HIDROFLOW_DATA_ROOT`; la reconstrucción de 333 tarda unos 30 s y se omite sin las descargas).
- `cd 01_APP/HIDROFLOW; node --test proxy/tests/tc_retardo_tc_1.test.cjs` (la paridad necesita `python` en el PATH).

## Salidas (`salidas/`)

| Archivo | Contenido |
|---|---|
| `compatibilidad_tc1.json` | Compatibilidad por estación, por cuenca de diseño y estado de la regla común |
| `comparacion_v1_0_v1_1.json` | Qué cambia de v1.0 a v1.1 (ninguna conclusión) |
| `bitacora_qc_tc1.json`, `candidatos_rechazados_tc1.csv` | Control de calidad y candidatos rechazados con motivo |
| `remanso_tc1.json` | Distancia y desnivel de cada estación al cauce receptor (DEM) |
| `histeresis_tc1.json` | Cota de Jones del adelanto del pico de caudal frente al de nivel |
| `historia_v1_0/` | Criterios y eventos v1.0 (historia) |
| `cuencas/E{333,238,754,182}/` | Cuencas de estación (SHA-256 de `cuenca.geojson` en el diagnóstico) |

## Pendiente

Remanso S2, estructuras locales (coberturas, vertederos, puentes): **`pendiente_sin_fuente`**. Overpass (OSM) falló en `overpass-api.de` (502) y en `overpass.kumi.systems`; no se reintentó. Fuente alternativa: ficha de sitio de SIATA (`solicitud.datos@siata.gov.co`) para 333, 238, 754 y 182 (182, tramo urbano, la más urgente).
