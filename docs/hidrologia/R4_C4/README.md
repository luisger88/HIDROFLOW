# R4_C4 · Evidencia del diagnóstico R4-C4-0

Documento: `docs/hidrologia/R4_C4_DIAGNOSTICO.md`. Solo diagnóstico: el script no modifica el motor ni los datos gobernados.

| Archivo | Qué es |
|---|---|
| `sensibilidad_c4.py` | Llama a `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs` (sin cambios) variando `--duracion`, `--dt`, `--amc` y `--cn` sobre dos corridas de `caso_real_001`. Replica el cálculo en Python (mismos redondeos), comprueba que da el mismo Qp y mide la forma del HU (tabla 16-1 de NEH-630 cap. 16, transcrita) y la descomposición del efecto de Δt |
| `salidas/sensibilidad_c4.json` | Resultados: Qp, P y Pe por Tr y escenario, conversiones ARC, réplica, HU, regla del 5 % de C4 y descomposición de Δt. Las rutas locales se sustituyen por `<run_cn88>`, `<run_c3>` y `<tmp>` |
| `salidas/sensibilidad_c4_stdout.txt` | Salida de consola. Dos ejecuciones dieron el mismo texto |

## Reproducir (PowerShell, desde la raíz del repo)

Las corridas van a una carpeta temporal **fuera del repo**. `D:\HidroFlow\01_DEM_HIDRO` solo se lee.

```powershell
$T = Join-Path $env:TEMP 'hf_r4_c4'
$env:HIDROFLOW_EVIDENCE_ROOT = "$T\evidence"
$env:HIDROFLOW_DATA_ROOT     = 'D:\HidroFlow\01_DEM_HIDRO'
$DEM = "$env:HIDROFLOW_DATA_ROOT\00_BASE\DEM_Copernicus_GLO30_Aburra.tif"
python 07_TOOLBOX\hidroflow_cli.py run --dem $DEM --lon -75.5852 --lat 6.2624 --out "$T\run_cn88" --cn 88 --impermeable 15 --amc II
python 07_TOOLBOX\hidroflow_cli.py run --dem $DEM --lon -75.5852 --lat 6.2624 --out "$T\run_c3" --cn-c3 --aceptar-cn-provisional
python docs\hidrologia\R4_C4\sensibilidad_c4.py --run-cn88 "$T\run_cn88" --run-c3 "$T\run_c3" --tmp "$T\sens" --salida docs\hidrologia\R4_C4\salidas\sensibilidad_c4.json
```

Control: `python docs\reproducibilidad\R2_M0\r2_hash.py "$T\run_cn88\hf_geo"` debe dar `parametros.json` normalizado `09a1b921…5707ab`. Las dos corridas usan IDF por Thiessen (sin `--estacion`): Q100 base = 294,46 m³/s con CN 88 y 111,48 con el CN de C3.

SHA-256 de `salidas/sensibilidad_c4.json` (2026-12-07): `3515f53c6d72d47a3564e3668eabbad672aa114e60a78338dffb00eff2b330e8`.

## Notas

- Para ARC con la conversión de NEH-630 o la de Chow corregida, el CN convertido se pasa como `--cn` con ARC II: con `--impermeable 15` en el caso manual (reproduce la mezcla del motor) y con `--impermeable 0` en el de C3 (reproduce "sin mezcla").
- La tabla 16-1 y las ecuaciones de la tabla 10-1 de NEH-630 están transcritas. El repo no tiene el documento: hay que cotejarlas con él antes de adoptarlas (decisiones 34 y 36).
- **Desde R4-C4-1** (diagnóstico §8): la conversión ARC del motor es la tabla 10-1 cotejada con el PDF (dato gobernado `HF_ARC_NEH630_T10_1`), así que la columna "ARC I/III motor" de este script ya no se reproduce con el código actual (se reproduce con el de `aea1b6f`). El script sigue funcionando: `hf_hydro_cli.cjs` conserva `--duracion` en horas y `--dt`.
