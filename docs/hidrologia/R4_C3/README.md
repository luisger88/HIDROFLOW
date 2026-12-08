# R4-C3 · Evidencia reproducible (C3-0 a C3-7)

Scripts y salidas pequeñas del diagnóstico `../R4_C3_DIAGNOSTICO_CN.md`. No hay rásters, shapefiles ni GeoJSON: las cuencas se regeneran y se verifican por SHA-256.

## Contenido

| Archivo | Qué es |
|---|---|
| `calcular_c3.py` | Cálculo por cuenca: `mod_12_coberturas` (sin modificar) con la capa AMVA, desglose CORINE N3, ráster Esri 2024, % impermeable derivado, reproducción del 79,07 y envolvente de CN con HSG uniforme B/C/D |
| `inspeccionar_capas.py` | Inspección de solo lectura: `listar <gdb>…` (capas con pyogrio) y `capa <ruta> [<capa>|-] [campo1,campo2]` (CRS, campos, extensión, % del dominio IDF cubierto, valores únicos) |
| `salidas/resultados_c3.json` | Salida completa de `calcular_c3.py` (fuente de las tablas §5 y §6 del diagnóstico) |
| `salidas/m12/coberturas_{IGUANA,V1,V2}.json` | `coberturas.json` que produjo `mod_12_coberturas` para cada cuenca |
| `salidas/parametros_{IGUANA,V1,V2}.json` | `parametros.json` de HF-GEO para cada cuenca. Las rutas de `archivos` son las de la corrida original, en un directorio temporal |
| **C3-0b** (suelos, §4.2 del diagnóstico) | |
| `verificar_manifiestos.py <carpeta>…` | Verifica `MANIFIESTO_SHA256.csv` (tamaño y SHA-256). Ignora los `.lock` de 0 bytes de ArcGIS |
| `dominios.py <gdb> <prefijo>…` | Lee los dominios codificados de una File GDB desde `GDB_Items` (`LIST_ALL_TABLES=YES`), sin GDAL/osgeo. Imprime los dominios con algún código que empiece por un prefijo |
| `unidades_suelo.py <cuencas> <igac.shp>` | UCS de POMCA `Suelo` y de IGAC por cuenca (% de área) y % del dominio IDF cubierto. Escribe `unidades_suelo.json` |
| `perfiles_pomca.py <cuencas> [<igac.shp>]` | Perfiles `PuntoMuestreoSuelo`: UCS del POMCA que los contiene, drenaje natural y profundidad efectiva (dominios decodificados), si caen en una cuenca y, con la ruta del IGAC, en qué UCS del IGAC caen (evidencia de la regla 7b) |
| `calcular_c3_0b.py <cuencas> <igac.shp>` | Aplica las decisiones 1-14 de §7.1 del diagnóstico. Grupo por defecto de cada UCS (regla NEH-630 de §4.2.2), distribución por componentes (`PORCENTAJE` en IGAC; componente dominante con advertencia en POMCA), catálogo TR-55 de C3-1 con las filas de la decisión 12, mapeo CORINE N3 (mosaicos ponderados), cruce cobertura AMVA × suelo y CN por cuenca. Sensibilidades: ZU = C, `MQB` = C, `AKB`/`MQA` = C, `YA`/`NQ` = D, dudosos todo B / C / D, mosaicos 70/30 y afloramientos = suelo desnudo. Escribe `resultados_c3_0b.json`. Una UCS o clase N3 sin asignar → error |
| `salidas/c3_0b/` | `manifiestos.txt`, `dominios_pomca.txt`, `unidades_suelo.{txt,json}`, `perfiles_pomca.txt`, `calcular_c3_0b.txt` (consola, con las advertencias), `resultados_c3_0b.json` (fuente de las tablas de §4.2) |
| **C3-3b** (§7.5 y §7.6 del diagnóstico) | |
| `ficha_unidades_pomca.py <salida_dir> [<gdb>]` | Ficha de las unidades POMCA que estaban sin decisión (`AKA`, `AKC`, `AKD`, `MKC`, `MLA`, `MQC`, `MQF`; decididas en C3-3c, decisión 24). Incluye: área total y en el dominio IDF; `RES_TAX_UC`, `CARACT_SUE`, relieve, clima y geomorfología; pendiente y erosión por la fase de `SIMB_U_CAR`; y perfiles distintos de `PuntoMuestreoSuelo` con sus dominios decodificados. También informa las filas repetidas de los perfiles y el recuento por unidad de todas las UCS. No asigna HSG ni toca `HF_HSG_UCS.json` |
| `siata_coberturas.py <cuencas> <salida_dir> [<carpeta_siata>] [<amva.shp>]` | Serie SIATA 2019-2026 (`HF_FUENTES_CN` → `cobertura_siata_lclu_2019_2026`, solo contraste). Primero verifica los SHA-256 de las cuencas, del manifiesto, de los 8 GeoJSON y del `.shp`/`.dbf` de AMVA. Calcula el área por clase SIATA y año en cada cuenca (EPSG:32618), el crecimiento urbano (Codigo 0 + 1) de 2022 a 2026 y, para 2022, el contraste con CORINE 1.x de AMVA 2022-2023. No calcula CN |
| `salidas/c3_3b/` | `ficha_unidades_pomca.{json,txt}`, `siata_coberturas.{json,txt}` y `manifiesto_siata.txt` (verificación de `COBERTURA_SIATA_LCLU`) |
| **C3-7** (decisión 32, §7.8 del diagnóstico) | |
| `calcular_c3_7.py <runs_dir> <salida_json>` | Con las corridas de diseño (abajo): `producir_cn --tormenta` por cuenca, verificación con el motor (`hf_hydro_cli.cjs --cn-json`) y contraste POMCA de La Iguana con CN de C3 y con CN 88 |
| `salidas/c3_7/contraste_pomca_c3_7.{json,md}` | Estados (a)-(d) de La Iguana, V1 y V2, correspondencia con las subcuencas del POMCA, tabla de contraste y estaciones del escalamiento del POMCA |

## Fuentes que se leen (solo lectura)

| Fuente | Ruta | SHA-256 |
|---|---|---|
| DEM | `D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif` | — |
| Cobertura AMVA 2022-2023 | `D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp` | `.shp 1b9f4262…62065a`, `.dbf cb4637f9…9a09f5` |
| Esri/IO LULC 2024 | `D:\Google earth\Cobertura_18N_20240101-20241231.tif` | `421a99e4…a28ad17f` |
| coberturas96 (histórica) | `D:\SIG Colombia\Coberturas\coberturas96_wgs84.shp` | `b25fc312…aec39b10` |
| Red IDF (dominio) | `07_TOOLBOX/datos_gobernados/HF_IDF_RED_EPM_2024.json` (repo) | — |
| Suelos POMCA Aburrá (C3-0b) | `D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb` (capas `Suelo`, `PuntoMuestreoSuelo`, `GDB_Items`) y `Suelo.pdf`, `_13_SUELOS.pdf` | Según `MANIFIESTO_SHA256.csv` de la carpeta (verificado: 1.262 OK, 126 `.lock` vacíos) |
| Suelos IGAC Antioquia (C3-0b) | `D:\HidroFlow\01_DEM_HIDRO\SUELOS_IGAC_ANTIOQUIA\ANTIOQUIA_SUELOS_VF\` | Según el manifiesto (6 OK). **No trae `.shx`**: los scripts leen una copia temporal |
| Zonificación (C3-0b) | `D:\HidroFlow\01_DEM_HIDRO\SUELOS_ZONIFICACION_TIERRAS\Suelos_Zonificación_Tierras.gdb` | Según el manifiesto (54 OK). GDB vacía: no la usa ningún script |
| SIATA Coberturas del Suelo 2019-2026 (C3-3b, contraste) | `D:\HidroFlow\01_DEM_HIDRO\COBERTURA_SIATA_LCLU\` (8 GeoJSON `LCLU_ValleAburra_<año>_amva.geojson`, `Generalidades_Coberturas_ValleAburra.pdf`, 2 JSON de metadatos del Dataverse). DOI `10.83041/DPUYLE`, v1.1 | `MANIFIESTO_SHA256.csv` `ec512f73…bdd6ae9f` (11 OK); SHA-256 de cada archivo en `HF_FUENTES_CN` |

Las rutas están fijas al inicio de `calcular_c3.py` (`AMVA`, `RASTER`, `COB96`). La distribución HSG de `HF_HSG_001.json` (B 11,4 / C 88,6) está copiada en la constante `HSG001`.

## Cómo reproducir

Trabajar en un directorio temporal **fuera del repo**, porque los scripts escriben junto a sí mismos (`cuencas/`, `m12/`, `resultados_c3.json`).

```powershell
$t = "$env:TEMP\r4_c3"; New-Item -ItemType Directory -Force $t | Out-Null
Copy-Item D:\HidroFlow-R0\docs\hidrologia\R4_C3\*.py $t
```

1. Delimitar las cuencas (mismo comando y DEM que R4-M0), desde `07_TOOLBOX`:

```powershell
Set-Location D:\HidroFlow-R0\07_TOOLBOX; $env:PYTHONDONTWRITEBYTECODE='1'; $dem='D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif'; python -m hf_geo.cli delimitar --mdt $dem --lon -75.5852 --lat 6.2624 --out "$t\cuencas\IGUANA"; python -m hf_geo.cli delimitar --mdt $dem --lon -75.5665 --lat 6.2083 --out "$t\cuencas\V1"; python -m hf_geo.cli delimitar --mdt $dem --lon -75.5465 --lat 6.2404 --out "$t\cuencas\V2"
```

Verificación: áreas de 50,6718 / 5,0202 / 35,1171 km² y SHA-256 de `geojson\cuenca.geojson`:

| Cuenca | SHA-256 de `cuenca.geojson` |
|---|---|
| IGUANA | `61e290d6ca6b27071d4a107c7ce6f498adb4107382ae21162a1223101eccf43e` |
| V1 | `b4707a1f07fc98377cfa10b0620787bd820dde3c53f35991cdc2c551bc301d34` |
| V2 | `26ccc5f5c35d8a5c8bc134c726984a9d85547fcc72fa3f4246634c243993a043` |

2. Calcular:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONIOENCODING='utf-8'; python "$t\calcular_c3.py"
```

Comparar `"$t\resultados_c3.json"` con `salidas/resultados_c3.json`.

### C3-0b (suelos)

Con las cuencas del paso 1 en `$t\cuencas`:

1. Copiar el IGAC a una carpeta temporal y regenerar ahí el `.shx`. **Nunca en `D:\HidroFlow`.**

```powershell
New-Item -ItemType Directory -Force "$t\igac" | Out-Null; Copy-Item D:\HidroFlow\01_DEM_HIDRO\SUELOS_IGAC_ANTIOQUIA\ANTIOQUIA_SUELOS_VF\* "$t\igac\"; $env:SHAPE_RESTORE_SHX='YES'
```

2. Ejecutar los scripts:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONIOENCODING='utf-8'; python -I "$t\verificar_manifiestos.py" D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA D:\HidroFlow\01_DEM_HIDRO\SUELOS_IGAC_ANTIOQUIA D:\HidroFlow\01_DEM_HIDRO\SUELOS_ZONIFICACION_TIERRAS; python -I "$t\unidades_suelo.py" "$t\cuencas" "$t\igac\ANTIOQUIA_SUELOS_VF.shp"; python -I "$t\perfiles_pomca.py" "$t\cuencas" "$t\igac\ANTIOQUIA_SUELOS_VF.shp"; python -I "$t\calcular_c3_0b.py" "$t\cuencas" "$t\igac\ANTIOQUIA_SUELOS_VF.shp"
```

3. Comparar `"$t\resultados_c3_0b.json"` con `salidas/c3_0b/resultados_c3_0b.json`. SHA-256 `1d9ed51b…e088536e` (decisiones BIAR 1-14 del 2026-12-06, §7.1 del diagnóstico), igual en dos corridas. El `.shx` regenerado tiene SHA-256 `3e804965…c2293cd8`.

| Cifra (C3-0b) | Clave en `resultados_c3_0b.json` |
|---|---|
| CN AMVA × POMCA 68,82 / 61,75 / 66,56 (C3-0b, con `MQB` = B; **ya no es la vigente**: en V1 y V2 es la sensibilidad `MQB` = B desde C3-3c, y en La Iguana la sensibilidad `MQA` = B desde C3-3d) | `<cuenca>.POMCA.cn_base` |
| CN AMVA × POMCA 68,82 / 67,39 / 68,11 (C3-3c, decisión 22: `MQB` = C; **ya no es la vigente en La Iguana**: desde C3-3d es 69,15) | `<cuenca>.POMCA.cn_MQB_C` (las cifras de C3-3c y C3-3d salen de `hf_geo.producir_hsg`, ver abajo) |
| CN AMVA × IGAC 73,21 / 71,90 / 69,42 (contraste) | `<cuenca>.IGAC.cn_base` |
| Sensibilidades de suelo | `cn_ZU_C`, `cn_MQB_C`, `cn_AKB_MQA_C`, `cn_YA_NQ_D`, `cn_dudosos_B`, `cn_dudosos_C`, `cn_dudosos_D` |
| Sensibilidades de cobertura | `cn_mosaicos_primero70`, `cn_mosaicos_ultimo70`, `cn_afloramientos_suelo_desnudo` |
| Envolvente con el mapeo N3, A/B/C/D | `<cuenca>.envolvente_n3_uniforme` |
| Distribución de grupos de suelo (% del área cruzada, ZU en D) | `<cuenca>.<fuente>.hsg_pct_area_cruzada` |
| Advertencias de componente dominante (decisión 11) | `advertencias` |
| Catálogo, mapeo N3, tablas UCS y escenarios | `catalogo`, `n3_a_filas`, `hsg_ucs_pomca`, `hsg_ucs_igac`, `escenarios_suelo` |
| % del dominio IDF cubierto (POMCA 80,4 %, IGAC 100 %) | `unidades_suelo.json` → `<fuente>.dominio_idf_cubierto_pct` |

### C3-3c y C3-3d (decisiones 22-30: HSG con perfiles distintos, evidencia mixta y CN provisional)

Con las cuencas del paso 1 en `$t\cuencas`, desde `07_TOOLBOX` (la GDB y la capa AMVA se verifican por SHA-256 antes de leerlas):

```powershell
Set-Location D:\HidroFlow-R0\07_TOOLBOX; $env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONIOENCODING='utf-8'; $env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'; foreach ($c in 'IGUANA','V1','V2') { python -m hf_geo.producir_hsg --cuenca "$t\cuencas\$c\geojson\cuenca.geojson" --out "$t\hsg\$c" }
```

Comparar con `07_TOOLBOX/hf_geo/tests/datos/hsg_cn_cuencas_c3_3d.json` (CN, grupos, unidades, sensibilidades y SHA-256 de `hsg_cn.json` y `hsg_cuenca.geojson`; iguales en dos corridas). CN vigente (C3-3d, `HF_HSG_UCS` v1.3) **69,15 / 67,39 / 68,11**; con la v1.1 (C3-3c) era 68,82 / 67,39 / 68,11. SHA-256 de `hsg_cn.json` desde R4-C3-6: `62eece66…8e41b080` / `beef0016…84c0b341` / `98b53ca5…4ad71395` (dos corridas iguales). En C3-3d eran `b6a0c852…ccc203be` / `1295946e…a34a26f8` / `c2d05cee…4e2ef3ce`: R4-C3-6 solo cambió el texto del campo `uso_motor` (ahora dice que la salida está conectada al motor); CN, grupos y `hsg_cuenca.geojson` son iguales, y al restituir el texto anterior se obtienen exactamente los SHA de C3-3d.

La tabla `HF_HSG_UCS` v1.3 trae, por unidad, los perfiles distintos (`perfiles_distintos`, tomados de `salidas/c3_3b/ficha_unidades_pomca.json` → `recuento_por_unidad_todas`) y la evidencia que el validador recalcula al cargar: `n`, `n_subida`, `n_bajada`, `sube_B` (regla 7b), `baja_D` (regla 7c) y `bajada_mixta` (regla 7d, decisión 27; solo con al menos un perfil de subida y uno de bajada, decisión 30). `python -m hf_geo.hsg_ucs` imprime el grupo, la regla y la fracción de bajada y subida de cada unidad.

| Cifra (C3-3d) | Clave |
|---|---|
| CN por cuenca (2 y 4 decimales) | `hsg_cn.json` → `cn`, `cn_4d` |
| Grupos (% del área cruzada) | `hsg_pct_area_cruzada` |
| Unidades de suelo con grupo, regla, decisiones, dudoso y sensibilidad | `unidades_suelo` |
| Sensibilidades (ZU = C, `MQB` = B, `MQA` = B, `AKB` = C, `MKD` = C, dudosos B / C / D, mosaicos, afloramientos, industriales) | `sensibilidades` |
| Advertencia de componente dominante (con la precedencia de la decisión 29 cuando la evidencia de perfiles decide) | `advertencias` |

### C3-4, C3-5 y C3-6 (CN de C3 en el motor; decisión 31)

`hf_geo.producir_cn` (C3-4) envuelve la salida de `producir_hsg` en `cn.json`. Con `--historico` añade la descomposición frente al 79,07 de La Iguana. Con las cuencas del paso 1 en `$t\cuencas`, desde `07_TOOLBOX`:

```powershell
Set-Location D:\HidroFlow-R0\07_TOOLBOX; $env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONIOENCODING='utf-8'; $env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'; python -m hf_geo.producir_cn --cuenca "$t\cuencas\IGUANA\geojson\cuenca.geojson" --out "$t\cn\IGUANA" --historico
```

Resultado (dos corridas iguales): CN 69,15 provisional, Σ áreas −0,143 %, delta frente a 79,07 (reproducido 79,0659) −9,9182 = tabla +5,6075, cobertura −7,1797, HSG −8,3460. SHA-256 de `cn.json` `9c6e4c3e…f1f7f2b7` desde la implementación de la decisión 31 (antes `eb8ef52f…f46614af`; cambia otra vez en C3-7 por las tablas de la decisión 32 y el bloque `condiciones_d31` calculado); de `hsg_cn.json` `62eece66…8e41b080`.

**Decisión 31:** el estado de `cn.json` sale de `07_TOOLBOX/datos_gobernados/HF_CN_CONDICIONES_D31.json` (desde C3-7, decisión 32, solo criterios: los estados se calculan con evidencia, ver C3-7 abajo). `admisible` solo con las cuatro; si no, `provisional` con `condiciones_d31.faltantes` (hoy `a, b, c, d`). `python -m hf_geo.condiciones_d31` imprime el estado de cada condición.

Motor (C3-5) con el CN de C3 aceptado (el diseño usa `--cn` manual mientras no se cumpla la decisión 31; las variables son las de `docs/reproducibilidad/VARIABLES_ENTORNO_HIDROFLOW.md` §3):

```powershell
python D:\HidroFlow-R0\07_TOOLBOX\hidroflow_cli.py run --dem D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif --lon -75.5852 --lat 6.2624 --out "$t\motor_c3" --cn-c3 --aceptar-cn-provisional --estacion "SAN CRISTOBAL"
```

CN efectivo 69,1 (mezcla 0): Q2.33 32,60 · Q5 46,35 · Q10 59,13 · Q25 77,56 · Q50 92,35 · Q100 107,83 m³/s (con `--cn 88 --impermeable 15 --amc II`: 136,91 … 288,17). La trazabilidad queda en `hf_geo\cn_origen.json` y `decision_tree.json`. Tabla completa y decisión 31 en el diagnóstico (§7.1, §7.7).

Pruebas: `python -m pytest -p no:cacheprovider hf_geo/tests -q` (desde `07_TOOLBOX`) y `node --test proxy/tests/cn_c3.test.cjs` (desde `01_APP/HIDROFLOW`). Ver `docs/reproducibilidad/INSTALACION_DESDE_CLON_LIMPIO.md` §2.1.1.

| Cifra (C3-4/C3-5) | Clave |
|---|---|
| CN, estado y motivo | `cn.json` → `cn`, `estado`, `motivo_estado` |
| Condiciones de la decisión 31 (estado, evidencia, fecha, faltantes, SHA-256 de la tabla) | `cn.json` → `condiciones_d31`, `tablas.HF_CN_CONDICIONES_D31` |
| Descomposición frente a 79,07 | `cn.json` → `delta_historico` (solo con `--historico`) |
| Origen del CN en la corrida (usuario o C3, aceptación, SHA-256, suelo) | `cn_origen.json` |
| Q por Tr | `ContratoCuenca.json` → `hidrogramas.resumen` |

### C3-7 (decisión 32: condiciones de la decisión 31 calculadas con evidencia)

Desde `07_TOOLBOX`, con `$t` una carpeta temporal fuera del repo:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONIOENCODING='utf-8'; $env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'; $env:HIDROFLOW_EVIDENCE_ROOT="$t\evidence"; $dem='D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif'
python hidroflow_cli.py run --dem $dem --lon -75.5852 --lat 6.2624 --out "$t\runs\iguana_cn88" --cn 88 --impermeable 15 --amc II
python hidroflow_cli.py run --dem $dem --lon -75.5852 --lat 6.2624 --out "$t\runs\iguana_c3" --cn-c3 --aceptar-cn-provisional
python hidroflow_cli.py run --dem $dem --lon -75.5665 --lat 6.2083 --out "$t\runs\v1_c3" --cn-c3 --aceptar-cn-provisional
python hidroflow_cli.py run --dem $dem --lon -75.5465 --lat 6.2404 --out "$t\runs\v2_c3" --cn-c3 --aceptar-cn-provisional
python ..\docs\hidrologia\R4_C3\calcular_c3_7.py "$t\runs" "$t\resultado_c3_7.json"
```

Sin `--duracion/--dt/--hu/--hietograma/--estacion`: métodos de diseño (D = Tc, Δt por convergencia, HU NEH-630, tabla 4 EPM, IDF por Thiessen). Una cuenca sola: `python -m hf_geo.producir_cn --cuenca <cuenca.geojson> --out <dir> --tormenta <corrida>\hf_geo\tormenta_diseno.json`. Resultado (§7.8): (a) pendiente, (b) cumplida, (c) pendiente en las tres; (d) cumplida en La Iguana (contraste) y `no_disponible_demostrado` en V1 y V2. SHA-256 de `cn.json` con la evidencia (b): `7897db84…` / `f7a24c7d…` / `edbff071…` (iguales al repetir).

Dato POMCA: `python 07_TOOLBOX\datos_gobernados\build_pomca_caudales_max.py --salida "$t\p.json"` (desde la raíz del repo) da los mismos bytes que `HF_POMCA_CAUDALES_MAX.json`. Contraste suelto: `python -m hf_geo.contraste_pomca --cuenca <cuenca.geojson> --gdb D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb`. Eventos: `python -m hf_geo.eventos_observados` (hoy 0).

### C3-3b (unidades POMCA sin decisión y SIATA)

Con las cuencas del paso 1 en `$t\cuencas` (los SHA-256 de la tabla de arriba los comprueba el propio script):

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONIOENCODING='utf-8'; python -I "$t\verificar_manifiestos.py" D:\HidroFlow\01_DEM_HIDRO\COBERTURA_SIATA_LCLU; python -I "$t\ficha_unidades_pomca.py" "$t\c3_3b"; python -I "$t\siata_coberturas.py" "$t\cuencas" "$t\c3_3b"
```

Comparar con `salidas/c3_3b/`. SHA-256 de `ficha_unidades_pomca.json` `9c807b75…02c6ac77` y de `siata_coberturas.json` `c2203932…5952d12b`, iguales en dos corridas.

| Cifra (C3-3b) | Clave |
|---|---|
| Área en el dominio IDF, atributos y perfiles de cada unidad (§7.5) | `ficha_unidades_pomca.json` → `unidades.<UCS>` |
| Perfiles repetidos y recuento por unidad (observación de `MQB`) | `perfiles_repetidos`, `recuento_por_unidad_todas` |
| Área por clase SIATA y año (ha, % de la cuenca) | `siata_coberturas.json` → `cuencas.<cuenca>.anios.<año>` |
| Crecimiento urbano 2022 → 2026 (0 + 1, 0 y 1) | `cuencas.<cuenca>.crecimiento_2022_2026` |
| Contraste 2022 con AMVA 1.x | `cuencas.<cuenca>.contraste_2022_amva` |

## Dónde está cada cifra del diagnóstico

| Cifra (C3-0) | Clave en `resultados_c3.json` | Cómo se calcula |
|---|---|---|
| **79,06** (La Iguana; V1 69,89; V2 72,68) | `<cuenca>.cn_coberturas96_hsg001.cn` | Método de `producir_cn.py` (`D:\HidroFlow`, commit `57633c8`): clip de `coberturas96` a la cuenca (EPSG:32618), mapeo `COV96_A_HF` (otra clase → "Cultivos"), CNᵢ = Σ_g f_g·TR55[clase][g] con f = HSG001, CN = Σ CNᵢ·Aᵢ / ΣAᵢ. La diferencia con 79,07 (0,01) viene del vector de la cuenca: 50,672 frente a 50,665 km² |
| Tabla de grupos **B / C / D** (La Iguana 66,3 / 77,5 / 82,6; V1 60,2 / 73,3 / 79,3; V2 64,8 / 76,5 / 81,8) | `<cuenca>.cn_envolvente_amva_mod12_hsg_uniforme` | Clases HF de `mod_12_coberturas` con la capa AMVA (`<cuenca>.mod12.resumen`) × tabla `TR55_CAT` (`CATALOGO_CN_OFICIAL_001`: Urbano = residencial 65 %, Pastos = buena) con un **solo** HSG en toda la cuenca. CN = Σ Aᵢ·CN(clase, g) / ΣAᵢ. **Ilustrativo, no se puede adoptar**: el catálogo tiene todavía la fila de cultivos mal etiquetada (se corrige en C3-1) y no hay HSG real (C3-0b) |
| % impermeable derivado (25,6 / 19,4 / 20,9) | `<cuenca>.imp_derivado_pct_sobre_area_cubierta` | Σ Aₙ₃·imp(N3) / área cubierta, con los supuestos `IMP_N3` (TR-55 Tabla 2-2a como guía) |
| Doble conteo (82,74 / 78,05 / 80,98) | `<cuenca>.doble_conteo_cnC_mas_mezcla` | CN(C)·(1 − imp) + 98·imp, es decir `mezclaImpermeable` de `hidroEngine.js:71-74` aplicada sobre un CN que ya incluye el impermeable |
| Clases CORINE N3 y del ráster 2024 | `amva_n3_pct_de_cuenca`, `amva_reclasificacion_mod12`, `io2024_pct` | Intersección con la cuenca (EPSG:32618) y máscara del ráster |
| Dominio IDF cubierto por la capa AMVA (86,1 %) | — (salida por consola de `inspeccionar_capas.py capa <AMVA> -`) | Unión de los polígonos que tocan el dominio (casco convexo de las estaciones admisibles + 5000 m, `thiessen_idf.leer_red`) ∩ dominio |
