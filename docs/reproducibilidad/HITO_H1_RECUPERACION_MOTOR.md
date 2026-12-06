# HITO H1 — Recuperación del motor coordenada → Q

2026-12-06 · Rama `ot-hf-r0-preservacion-motor` · HEAD `00b69c2` (publicado en `origin`)

## Resumen ejecutivo

HidroFlow vuelve a ejecutar de punta a punta el flujo **coordenada → cuenca → parámetros → Tc → Q2.33 … Q100** desde un solo comando (`hidroflow_cli.py run`). El resultado es reproducible entre corridas y quedó versionado en GitHub, en tres commits sobre una rama aislada de `main`.

| | Antes de H1 | Después de H1 |
|---|---|---|
| Motor versionado en Git | No (solo en disco local) | Sí (`125b88f`) |
| Entorno declarado | No | Sí (`d09ae83`) |
| Flujo completo desde el CLI | **No**: se interrumpía en M11 | **Sí**: FASE 1, 2 y 3 terminan con código 0 |
| `ContratoCuenca.json` (caudales) | No se podía generar | Se genera y es idéntico entre corridas |
| Línea base de caudales | No existía | `5b69104a…72ceab` |

## 1. Problema encontrado

La auditoría mostró que el motor hidrológico funcional **nunca se había versionado**: vivía como archivos sin seguimiento o con cambios locales sin commit. Las más de 40 salidas con caudales que había en disco **son anteriores** a dos cambios que rompieron el flujo:

- **30-ago-2026:** el cauce principal pasa a producirse con HF-GEO-CAP-001 (`cap_geo.py`, `pipeline.py`).
- **4/12-sep-2026:** `calcTc` se reescribe según `CATALOGO_TC_OFICIAL_001` (`hidroEngine.js`).

Al ejecutar la línea base M0 (`docs/reproducibilidad/R2_M0/R2_M0_LINEA_BASE.md`) el motor **no** llegaba a los caudales. Aparecieron dos defectos encadenados.

## 2. D1 — el CLI se interrumpe en el perfil longitudinal

| | |
|---|---|
| Archivo / línea | `07_TOOLBOX/hidroflow_cli.py:325` |
| Síntoma | `KeyError: 'n_quiebres'` |
| Causa raíz | Desde HF-GEO-CAP-001, `pipeline.py` ya no produce `temp/lcp.shp`, pero el CLI sigue pasándoselo a M11. M11 devuelve un perfil vacío y el `print` falla. |
| Consecuencia | Las FASES 2 (HF-HYDRO) y 3 (expediente) nunca se ejecutaban. |
| Corrección (`00b69c2`) | Se genera `lcp.shp` a partir de `cauce_ppal.geojson` de CAP: se reproyecta al CRS del DEM y se **invierte**, porque CAP lo traza de la salida hacia aguas arriba y M11 espera divisoria → salida. El mensaje de M11 ya no falla si el perfil viene vacío. |
| Verificación | `[M11 Perfil] OK — Quiebres=15`. El perfil empieza a 3113,9 msnm y termina a 1479,4 msnm (orientación correcta). |

## 3. D2 — el cálculo hidrológico falla al calcular Tc

| | |
|---|---|
| Archivo / línea | `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:206` |
| Síntoma | `Cannot read properties of null (reading 'toFixed')` |
| Causa raíz | El `calcTc` nuevo exige `longitud_cauce_hasta_divisoria` (Lcp_div, `HF_LCP_DIV_DEFINITION_001`) en 6 de sus 8 métodos. `hf_hydro_cli.cjs` nunca lo enviaba. Además, Ventura-Heron devuelve `null` por diseño (sin coeficientes regionales). |
| Consecuencia | No se podía producir `ContratoCuenca.json`. D1 ocultaba este fallo. |
| Corrección (`00b69c2`, alternativa C) | Se incorporan sin cambios `producir_lcp_div.py` y `parametros_gobernado.py`, desde `57633c8`. El CLI calcula Lcp_div y lo escribe en `hf_geo/lcp_div.json` (aparte, para no alterar `parametros.json`). `hf_hydro_cli.cjs` lo lee y se detiene con un error explícito si falta. Se omiten los métodos con valor nulo. |
| Alternativas descartadas | A (volver a `hidroEngine.js` de `main`): reintroduce métodos descartados. B (solo tolerar `null`): Q100 = 323,0, ~13 % más alto y sin aviso. D (Lcp_div = Lcp): contradice la definición formal. Detalle en `D1_D2_DIAGNOSTICO.md`. |

## 4. Evidencia

| Documento / artefacto | Contenido |
|---|---|
| `docs/reproducibilidad/D1_D2_DIAGNOSTICO.md` | Diagnóstico completo, simulación de las alternativas A–D y parche propuesto |
| `docs/reproducibilidad/R2_M0/R2_M0_LINEA_BASE.md` | Línea base M0 y hashes de `parametros.json` |
| `docs/reproducibilidad/R2_M0/r2_hash.py` | Script de hashes normalizados |
| `10_LOGS/D1D2/snapshot_pre/` | Estado antes del parche: `git status`, `git diff`, HEAD y hashes de los 1606 archivos versionados |
| `10_LOGS/D1D2/run_a`, `run_b` (+ `.log`) | Las dos corridas completas de verificación |
| `10_LOGS/D1D2/parche_C.diff` | Diff exacto aplicado |

`10_LOGS/` está ignorada por Git: esa evidencia es local y no está versionada.

## 5. Commits del hito

| SHA | Mensaje | Contenido |
|---|---|---|
| `125b88f` | `feat(motor): R0 preserva motor funcional coordenada -> Q2.33..Q100` | 40 archivos (281 KB, ninguno de más de 10 MB): `hidroflow_cli.py`, el paquete `hf_geo/`, el generador del expediente, `hf_hydro_cli.cjs`, `hf_geo_bridge.cjs`, `express-server.js`, `hidroEngine.js` y 13 `HF_*.json` de datos gobernados. Sin DEM, salidas ni configuración local. |
| `d09ae83` | `docs(reproducibilidad): R1 declara entorno y dependencias reales` | `environment.yml`, `requirements.txt`, `DEPENDENCIAS_HIDROFLOW.md`, `COMPROBACION_REPRODUCIBILIDAD.md`. Sin cambios funcionales. |
| `00b69c2` | `fix(hidroflow): restaura flujo completo coordenada -> Q` | `hidroflow_cli.py` (+25/−1), `hf_hydro_cli.cjs` (+9/−1), `producir_lcp_div.py` y `parametros_gobernado.py` (nuevos, idénticos byte a byte a `57633c8`). |

Ninguno de los tres commits modifica fórmulas, `hidroEngine.js` (después de R0), CN, IDF, WhiteboxTools ni el cálculo de caudales.

## 6. Resultados reproducidos

Caso `caso_real_001` (La Iguana, PC80). Entradas reconstruidas desde sus artefactos:

- Punto: lon −75.5852, lat 6.2624.
- DEM: `DEM_Copernicus_GLO30_Aburra.tif`.
- CN 88, AMC II, 15 % impermeable, estación IDF SAN CRISTOBAL.

Comando (ejecutado dos veces):
```
python 07_TOOLBOX/hidroflow_cli.py run --dem <DEM> --lon -75.5852 --lat 6.2624 --out <run> --cn 88 --amc II --impermeable 15
```

| Producto | run_a vs run_b | Frente a M0 |
|---|---|---|
| `parametros.json` (normalizado) | idéntico | **igual** (`09a1b921…5707ab`) |
| `cuenca.geojson` | idéntico (`61E290D6CA6B2707`) | igual |
| `cauce_ppal.geojson` | idéntico (`3223BA08FF7CC18E`) | igual |
| `perfil_longitudinal.csv` | idéntico | — (antes no se generaba) |
| `lcp_div.json` | idéntico, salvo el campo `caso` (nombre de carpeta) | — |
| `ContratoCuenca.json` (normalizado) | idéntico (`5b69104a…72ceab`) | — (antes no se generaba) |
| `expediente.md` | idéntico, salvo nombre de carpeta y fecha | — |

Métodos de Tc (min): Témez 226,087 · California Culverts 78,554 · Giandotti 98,201 · SCS-Ranser 80,692 · Johnstone y Cross 100,235 · Bransby-Williams 38,897 · Pérez-Monteagudo 51,423. Ventura-Heron queda excluido por diseño.

## 7. Línea base de caudales

| Variable | Valor |
|---|---|
| Lcp_div | **15,6665 km** (447 celdas, flowacc en la salida 56 302) |
| Tc final | **96,3 min** (promedio de 7 métodos) |
| Q2.33 | **136,9 m³/s** (Tp 125 min) |
| Q5 | **169,9 m³/s** (Tp 125 min) |
| Q10 | **197,6 m³/s** (Tp 120 min) |
| Q25 | **233,5 m³/s** (Tp 120 min) |
| Q50 | **260,8 m³/s** (Tp 115 min) |
| Q100 | **288,2 m³/s** (Tp 115 min) |
| Hash normalizado `ContratoCuenca.json` | `5b69104a6bf33d7b07431df19a943369a848e676ec55230417750ac20772ceab` |

Frente al histórico de agosto (Tc 98,9 min; Q100 285,1 m³/s), la diferencia es de +0,9 % a +1,1 %. No la introduce el parche: viene de dos cambios que ya estaban aprobados, el catálogo oficial de Tc y el nuevo trazado del cauce (CAP).

## 8. Riesgos abiertos

| # | Riesgo | Impacto | Tratamiento sugerido |
|---|---|---|---|
| R-1 | **Rutas absolutas** (64 en 4 archivos: `express-server.js`, `hf_geo_bridge.cjs`, `hidroflow_cli.py`, `wbt_runner.py`) | El motor solo funciona en esta máquina | **R2** |
| R-2 | **WhiteboxTools `fill_depressions` no es determinista** (O1): ~2 192 celdas distintas entre corridas | En este caso no afecta la cuenca; en zonas planas cerca de la salida podría cambiar cuenca o caudales | Vigilar; no se toca WhiteboxTools |
| R-3 | **Los resultados históricos ya no se reproducen** (D3): Lcp 15,67 → 16,61 km; Sc 0,1057 → 0,0990 | Los expedientes anteriores al 30-ago no son comparables 1:1 | Documentar como cambio de método aprobado |
| R-4 | **`/api/geo/caracterizar`** (vía `hf_geo_bridge.cjs`) no genera `lcp_div.json` | Si esa vía llama a HF-HYDRO, se detendrá con el error explícito de Lcp_div | Frente posterior, fuera de H1 |
| R-5 | **Valores fijos del caso La Iguana en `hf_hydro_cli.cjs`** (nombre `La_Iguana_PC80`; respaldos de área 50,67 y Lcp 15,67, cotas) | Otra cuenca con datos faltantes recibiría silenciosamente valores de La Iguana | Revisar antes de usar el motor en otros puntos |
| R-6 | **Tabla de competencia de Tc** con nombres de métodos antiguos | Solo presentación; no cambia caudales | Frente posterior |
| R-7 | **Expediente: "41 knickpoints" frente a 15 quiebres de M11** | Inconsistencia de texto en el entregable | Revisar el criterio del generador del expediente |
| R-8 | **Validado con un solo caso** (`caso_real_001`) | No hay prueba de que el flujo funcione en otras cuencas | Añadir al menos un segundo caso de control |
| R-9 | **`lcp_div.json` declara el MDT de forma fija** ("DEM_Copernicus_GLO30_Aburra.tif") y toma `caso` del nombre de carpeta | Trazabilidad imprecisa si se usa otro DEM | Frente posterior (no altera valores) |
| R-10 | **La rama no está fusionada**: `main` sigue sin el motor | Quien clone `main` no tiene el flujo funcional | Decidir la integración después de R2 |

## 9. Próximo frente: R2 — eliminación de rutas absolutas

Objetivo: que el motor y el servicio web funcionen fuera de esta máquina **sin cambiar ningún resultado**.

- **Variables:**
  - `PROJECT_ROOT`: raíz del repositorio, calculada de forma relativa.
  - `DATA_ROOT`: DEM y datos externos.
  - `EVIDENCE_ROOT` = `HIDROFLOW_EVIDENCE_ROOT` o, si no está definida, `PROJECT_ROOT\10_LOGS\HF_EVIDENCE`.
  - Opcionales: `HIDROFLOW_PYTHON` y `HIDROFLOW_WBT_DIR`.
- **Alcance:** solo rutas, según `R2_INVENTARIO_RUTAS.md`. Sin cambios en fórmulas, parámetros, CN, IDF, WhiteboxTools ni caudales.
- **Criterio de aceptación (M6)** — repetir las dos corridas de `caso_real_001` y comprobar:
  1. `parametros.json` normalizado = `09a1b921…5707ab`.
  2. `cuenca.geojson` = `61E290D6CA6B2707` y `cauce_ppal.geojson` = `3223BA08FF7CC18E`.
  3. `ContratoCuenca.json` normalizado = `5b69104a…72ceab` (**nuevo criterio, posible gracias a H1**).
  4. Lcp_div = 15,6665 km.
  5. La evidencia de ejecución aparece en `10_LOGS/HF_EVIDENCE/exec_*` y no en `D:\HF_EVIDENCE`.

El criterio 4 de `R2_M0_LINEA_BASE.md` ("D1 y D2 deben reproducirse con el mismo error") queda **sustituido**: ahora la referencia es el flujo completo de este hito.
