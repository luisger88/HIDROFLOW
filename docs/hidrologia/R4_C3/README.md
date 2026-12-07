# R4-C3-0 · Evidencia reproducible

Scripts y salidas pequeñas del diagnóstico `../R4_C3_DIAGNOSTICO_CN.md`. No hay rásters, shapefiles ni GeoJSON: las cuencas se regeneran y se verifican por SHA-256.

## Contenido

| Archivo | Qué es |
|---|---|
| `calcular_c3.py` | Cálculo por cuenca: `mod_12_coberturas` (sin modificar) con la capa AMVA, desglose CORINE N3, ráster Esri 2024, % impermeable derivado, reproducción del 79,07 y envolvente de CN con HSG uniforme B/C/D |
| `inspeccionar_capas.py` | Inspección de solo lectura: `listar <gdb>…` (capas con pyogrio) y `capa <ruta> [<capa>|-] [campo1,campo2]` (CRS, campos, extensión, % del dominio IDF cubierto, valores únicos) |
| `salidas/resultados_c3.json` | Salida completa de `calcular_c3.py` (fuente de las tablas §5 y §6 del diagnóstico) |
| `salidas/m12/coberturas_{IGUANA,V1,V2}.json` | `coberturas.json` que produjo `mod_12_coberturas` para cada cuenca |
| `salidas/parametros_{IGUANA,V1,V2}.json` | `parametros.json` de HF-GEO para cada cuenca. Las rutas de `archivos` son las de la corrida original, en un directorio temporal |

## Fuentes que se leen (solo lectura)

| Fuente | Ruta | SHA-256 |
|---|---|---|
| DEM | `D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif` | — |
| Cobertura AMVA 2022-2023 | `D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp` | `.shp 1b9f4262…62065a`, `.dbf cb4637f9…9a09f5` |
| Esri/IO LULC 2024 | `D:\Google earth\Cobertura_18N_20240101-20241231.tif` | `421a99e4…a28ad17f` |
| coberturas96 (histórica) | `D:\SIG Colombia\Coberturas\coberturas96_wgs84.shp` | `b25fc312…aec39b10` |
| Red IDF (dominio) | `07_TOOLBOX/datos_gobernados/HF_IDF_RED_EPM_2024.json` (repo) | — |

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

## Dónde está cada cifra del diagnóstico

| Cifra | Clave en `resultados_c3.json` | Cómo se calcula |
|---|---|---|
| **79,06** (La Iguana; V1 69,89; V2 72,68) | `<cuenca>.cn_coberturas96_hsg001.cn` | Método de `producir_cn.py` (`D:\HidroFlow`, commit `57633c8`): clip de `coberturas96` a la cuenca (EPSG:32618), mapeo `COV96_A_HF` (otra clase → "Cultivos"), CNᵢ = Σ_g f_g·TR55[clase][g] con f = HSG001, CN = Σ CNᵢ·Aᵢ / ΣAᵢ. La diferencia con 79,07 (0,01) viene del vector de la cuenca: 50,672 frente a 50,665 km² |
| Tabla de grupos **B / C / D** (La Iguana 66,3 / 77,5 / 82,6; V1 60,2 / 73,3 / 79,3; V2 64,8 / 76,5 / 81,8) | `<cuenca>.cn_envolvente_amva_mod12_hsg_uniforme` | Clases HF de `mod_12_coberturas` con la capa AMVA (`<cuenca>.mod12.resumen`) × tabla `TR55_CAT` (`CATALOGO_CN_OFICIAL_001`: Urbano = residencial 65 %, Pastos = buena) con un **solo** HSG en toda la cuenca. CN = Σ Aᵢ·CN(clase, g) / ΣAᵢ. **Ilustrativo, no se puede adoptar**: el catálogo tiene todavía la fila de cultivos mal etiquetada (se corrige en C3-1) y no hay HSG real (C3-0b) |
| % impermeable derivado (25,6 / 19,4 / 20,9) | `<cuenca>.imp_derivado_pct_sobre_area_cubierta` | Σ Aₙ₃·imp(N3) / área cubierta, con los supuestos `IMP_N3` (TR-55 Tabla 2-2a como guía) |
| Doble conteo (82,74 / 78,05 / 80,98) | `<cuenca>.doble_conteo_cnC_mas_mezcla` | CN(C)·(1 − imp) + 98·imp, es decir `mezclaImpermeable` de `hidroEngine.js:71-74` aplicada sobre un CN que ya incluye el impermeable |
| Clases CORINE N3 y del ráster 2024 | `amva_n3_pct_de_cuenca`, `amva_reclasificacion_mod12`, `io2024_pct` | Intersección con la cuenca (EPSG:32618) y máscara del ráster |
| Dominio IDF cubierto por la capa AMVA (86,1 %) | — (salida por consola de `inspeccionar_capas.py capa <AMVA> -`) | Unión de los polígonos que tocan el dominio (casco convexo de las estaciones admisibles + 5000 m, `thiessen_idf.leer_red`) ∩ dominio |
