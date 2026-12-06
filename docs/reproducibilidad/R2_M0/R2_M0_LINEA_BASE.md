# R2 · M0 — Línea base antes de eliminar rutas absolutas

2026-12-06 · Rama `ot-hf-r0-preservacion-motor`, HEAD `d09ae83` · **Código sin modificar.**

## 1. Entradas de `caso_real_001`

No están registradas en ningún documento. Se reconstruyeron desde los propios artefactos del caso:

| Entrada | Valor | Evidencia |
|---|---|---|
| Punto | lon **−75.5852**, lat **6.2624** (WGS84) | `07_TOOLBOX/caso_real_001/hf_geo/temp/pour_point.shp`: EPSG:32618 (435266.78, 692247.04) → 4326 |
| DEM | `01_DEM_HIDRO/00_BASE/DEM_Copernicus_GLO30_Aburra.tif` | `caso_real_001/hf_geo/temp/fill.tif` y ese DEM coinciden en CRS (EPSG:32618), tamaño (2583×2400), resolución (30 m) y límites (405900, 646620, 477900, 724110) |
| CN / AMC / % impermeable | 88 / II / 15 | `caso_real_001/hf_geo/ContratoCuenca.json` → `cn` |
| Estación IDF | SAN CRISTOBAL (valor por defecto) | `ContratoCuenca.json` → `hidrogramas.estacion_idf` |

Comando ejecutado dos veces (`run_a`, `run_b`):
```
C:\Users\User\anaconda3\python.exe 07_TOOLBOX\hidroflow_cli.py run --dem D:\HidroFlow\01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif --lon -75.5852 --lat 6.2624 --out D:\HidroFlow-R0\10_LOGS\R2_M0\<run> --cn 88 --amc II --impermeable 15
```
Las salidas quedan en `10_LOGS/R2_M0/` (ignorada por `.gitignore`).

## 2. Resultado: el motor NO completa el recorrido coordenada → Q

### Defecto D1: `hidroflow_cli.py` se interrumpe después de M10
```
File "07_TOOLBOX/hidroflow_cli.py", line 325, in run_hidroflow
    print(f'OK ({d11}s) Quiebres={r11["perfil"]["n_quiebres"]}')
KeyError: 'n_quiebres'
```
- **Causa:** la FASE 1 ya no produce `temp/lcp.shp`, porque el cauce lo genera ahora `HF-GEO-CAP-001` (`pipeline.py`: *"El cauce principal ya NO depende de longest_flowpath/lcp.shp"*). Pero `hidroflow_cli.py` sigue llamando a `mod_11_perfil.ejecutar(temp/lcp.shp, …)`. M11 devuelve `perfil: {}` con un error, y el `print` falla.
- **Consecuencia:** la FASE 2 (HF-HYDRO) y la FASE 3 (expediente) **no se ejecutan** desde el CLI.
- Ocurre igual en las dos corridas.

### Defecto D2: `hf_hydro_cli.cjs` falla con el `hidroEngine.js` preservado
Se ejecutó la FASE 2 a mano, con el mismo comando que arma el CLI:
```
node 01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs --entrada <run>/hf_geo/parametros.json --salida <run>/hf_geo/ContratoCuenca.json --cn 88 --amc II --impermeable 15
Error: Cannot read properties of null (reading 'toFixed')
```
- **Causa:** la versión de `src/services/hidroEngine.js` preservada en R0 contiene los cambios locales sin commit (+109 líneas). Esos cambios rediseñan `calcTc` en 8 métodos que exigen `p.longitud_cauce_hasta_divisoria` (Lcp_div). `hf_hydro_cli.cjs` no envía ese campo, así que 6 de los 8 métodos devuelven `min: null`, y `+r.min.toFixed(3)` falla.
- **Comprobación:** con los mismos parámetros, `calcTc` produce:

| Versión de `hidroEngine.js` | Resultado de `calcTc` |
|---|---|
| R0 (local) | Témez null, California null, **Giandotti 98.2**, SCS-Ranser null, Johnstone null, Ventura null, **Bransby 38.9**, Pérez null |
| `main` (commiteada) | Témez 236.4, Kirpich 133.2, California 84.4, Giandotti 98.2, SCS-Ranser 64.1, Pérez 11.2 (6 métodos válidos) |

- **Consecuencia:** no se puede producir `ContratoCuenca.json` con el código actual. **No existe línea base de caudales (Q2.33…Q100).**

### Defecto D3: los resultados históricos ya no se reproducen
El `parametros.json` histórico de `caso_real_001` (5-ago-2026) difiere del actual, aunque las entradas sean las mismas:

| Parámetro | Histórico | M0 actual |
|---|---|---|
| Área (km²) | 50.6718 | 50.6718 |
| Lcp (km) | 15.6665 | **16.6131** |
| Perímetro (km) | 37.195 | **39.2616** |
| Sc (m/m) | 0.105671 | **0.099006** |
| kc | 1.474 | **1.5559** |

Causa: el cambio de productor del cauce (`lcp.shp` → `HF-GEO-CAP-001`). Por tanto, los Q históricos de `caso_real_001` (Q100 = 285.1 m³/s) **no se pueden regenerar** con el código actual.

### Observación O1: WhiteboxTools `fill_depressions` no es determinista
Comparación de píxeles entre `run_a` y `run_b` (mismo comando):

| Ráster | Celdas distintas (de 6 199 200) | Máx. diferencia |
|---|---|---|
| fill | 2 192 | 0.0086 m |
| flowdir | 1 693 | 127 (código D8) |
| flowacc | 4 299 | 651 582 celdas |
| streams | 945 | — |
| **cuenca** | **0** | 0 |

En este caso, cuenca, cauce y parámetros resultan idénticos. En otros puntos (zonas planas cerca del punto de salida) podría no ser así. **No se corrige en R2** (prohibido modificar WhiteboxTools).

## 3. Línea base registrada (lo que sí es reproducible)

### `parametros.json` (FASE 1)
| Corrida | SHA-256 del archivo crudo | SHA-256 normalizado* |
|---|---|---|
| run_a | `f265907b2f693cc772f270225a34ccf273095dc6a895fd40818e1c6821d7888c` | `09a1b921269b82d11d5c6f07e87253485f5f7e02cbfa2d99b379c9a5fd5707ab` |
| run_b | `ca274abe706d1dc63a0b4da98122819db2e8eb109693fb89b96755a80dfb6874` | `09a1b921269b82d11d5c6f07e87253485f5f7e02cbfa2d99b379c9a5fd5707ab` |
| histórico `caso_real_001` | `5089fd1b8c54f508fb6f7e2a06527541198104613fc90ee691524bfe776f59ad` | `94e25c6bca9d177c7a854823f4875781b60d935f1cf5000dc3a5c13ee3c9a521` |

\* JSON canónico (`sort_keys`, separadores compactos) **sin el bloque `geojson`**, que contiene rutas absolutas de la carpeta de salida. El hash crudo difiere entre corridas solo por esas rutas.

Copia de referencia: `docs/reproducibilidad/R2_M0/parametros_referencia_M0.json` (de run_a).
Script de hashes: `docs/reproducibilidad/R2_M0/r2_hash.py`.

### Productos geométricos (idénticos entre corridas)
| Archivo | SHA-256 (16 primeros caracteres) |
|---|---|
| `geojson/cuenca.geojson` | `61E290D6CA6B2707` |
| `geojson/cauce_ppal.geojson` | `3223BA08FF7CC18E` |
| `temp/cuenca.tif` (archivo) | `0C651C14E55E5B89` |

### `ContratoCuenca.json` (FASE 2)
**No disponible:** D2 lo impide. Tampoco se pudo registrar hash.

## 4. Criterio de equivalencia para M6 (después de R2)

1. El `parametros.json` normalizado debe dar `09a1b921…5707ab`.
2. `cuenca.geojson` y `cauce_ppal.geojson` deben tener el mismo hash; los píxeles de `cuenca.tif` deben ser idénticos.
3. **No** se comparan por hash `fill`, `flowdir`, `flowacc` ni `streams`, por O1.
4. D1 y D2 deben reproducirse **con el mismo error**: R2 no debe cambiar el comportamiento, ni para bien ni para mal.
5. La evidencia de ejecución debe aparecer en `10_LOGS/HF_EVIDENCE/exec_*` y no en `D:\HF_EVIDENCE`.
