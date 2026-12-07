"""hidroflow — CLI unificado de HidroFlow MVP V1.

Orquesta HF-GEO → HF-HYDRO → HF-INTEGRATION sin modificar baselines.

Uso:
  python hidroflow_cli.py run --dem DEM.tif --lon -75.5852 --lat 6.2622 --out ./salida/
"""

import argparse
import subprocess
import sys
import os
import json
import time
from pathlib import Path

# ── Rutas fijas del proyecto ──────────────────────────
# R2: PROJECT_ROOT = env HIDROFLOW_ROOT o, en su ausencia, la raíz derivada de este archivo.
PROJECT_ROOT = Path(os.environ.get('HIDROFLOW_ROOT') or Path(__file__).resolve().parent.parent).resolve()
# R2: EVIDENCE_ROOT = env HIDROFLOW_EVIDENCE_ROOT o, en su ausencia, PROJECT_ROOT/10_LOGS/HF_EVIDENCE.
EVIDENCE_ROOT = Path(os.environ.get('HIDROFLOW_EVIDENCE_ROOT') or PROJECT_ROOT / '10_LOGS' / 'HF_EVIDENCE')
HF_GEO_DIR = PROJECT_ROOT / '07_TOOLBOX' / 'hf_geo'
HF_HYDRO_CLI = PROJECT_ROOT / '01_APP' / 'HIDROFLOW' / 'proxy' / 'hf_hydro_cli.cjs'
IDF_ESTACIONES = PROJECT_ROOT / '01_APP' / 'HIDROFLOW' / 'proxy' / 'idf_estaciones.cjs'
EXPEDIENTE_BUILDER = PROJECT_ROOT / '07_TOOLBOX' / 'HF_EXPEDIENTE_BUILDER_V1.py'
PYTHON_EXE = sys.executable
NODE_EXE = 'node'


def _run(cmd, cwd=None, description=''):
    """Ejecuta un comando y muestra su salida en tiempo real. Retorna (ok, duracion_s)."""
    import json
    import os
    import sys
    from pathlib import Path
    t0 = time.perf_counter()
    print(f'  [{description}] ', end='', flush=True)
    try:
        result = subprocess.run(cmd, cwd=str(cwd) if cwd else None,
                                capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        # Evidence capture for timeout case
        evidence_dir = EVIDENCE_ROOT / "exec_{}".format(int(time.time()))
        evidence_dir.mkdir(parents=True, exist_ok=True)
        with open(evidence_dir / "stdout.txt", "w", encoding="utf-8") as f:
            f.write("")
        with open(evidence_dir / "stderr.txt", "w", encoding="utf-8") as f:
            f.write("")
        execution_result = {
            "execution_id": "timeout_{}".format(int(time.time())),
            "start_time": time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time())),
            "end_time": time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time())),
            "duration_seconds": round(time.perf_counter() - t0, 1),
            "command": cmd,
            "command_string": ' '.join(cmd) if isinstance(cmd, list) else cmd,
            "cwd": str(cwd) if cwd else None,
            "python": {
                "executable": sys.executable,
                "version": sys.version
            },
            "environment": {
                "PATH": os.environ.get("PATH", "NOT_CAPTURED"),
                "PYTHONPATH": os.environ.get("PYTHONPATH", "NOT_CAPTURED"),
                "CONDA_PREFIX": "NOT_CAPTURED",
                "CONDA_DEFAULT_ENV": "NOT_CAPTURED",
                "VIRTUAL_ENV": "NOT_CAPTURED",
                "USERPROFILE": "NOT_CAPTURED",
                "TEMP": "NOT_CAPTURED",
                "TMP": "NOT_CAPTURED",
                "HOME": "NOT_CAPTURED"
            },
            "hf_geo": {
                "module": "NOT_CAPTURED",
                "module_path": "NOT_CAPTURED",
                "dem_path": "NOT_CAPTURED",
                "output_dir": "NOT_CAPTURED",
                "work_dir": "NOT_CAPTURED"
            },
            "whitebox_tools": {
                "exe_path": "NOT_CAPTURED",
                "version": "NOT_CAPTURED",
                "work_dir": "NOT_CAPTURED",
                "verbose": "NOT_CAPTURED"
            },
            "result": {
                "return_code": -1,
                "success": False
            },
            "stdout_file": "stdout.txt",
            "stderr_file": "stderr.txt",
            "exception": {
                "type": "TimeoutExpired",
                "message": "subprocess.run timeout exceeded 300 seconds",
                "traceback": "subprocess.run exceeded timeout"
            },
            "artifacts_manifest": {
                "fill_tif_exists": False,
                "fill_tif_path": None,
                "fill_tif_size_bytes": 0,
                "fill_tif_modified_time": None
            }
        }
        with open(evidence_dir / "execution_result.json", "w", encoding="utf-8") as f:
            json.dump(execution_result, f, indent=2, ensure_ascii=False)
        return False, round(time.perf_counter() - t0, 1)
    except FileNotFoundError as e:
        # Evidence capture for file not found case
        evidence_dir = EVIDENCE_ROOT / "exec_{}".format(int(time.time()))
        evidence_dir.mkdir(parents=True, exist_ok=True)
        with open(evidence_dir / "stdout.txt", "w", encoding="utf-8") as f:
            f.write("")
        with open(evidence_dir / "stderr.txt", "w", encoding="utf-8") as f:
            f.write("")
        execution_result = {
            "execution_id": "notfound_{}".format(int(time.time())),
            "start_time": time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time())),
            "end_time": time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time())),
            "duration_seconds": round(time.perf_counter() - t0, 1),
            "command": cmd,
            "command_string": ' '.join(cmd) if isinstance(cmd, list) else cmd,
            "cwd": str(cwd) if cwd else None,
            "python": {
                "executable": sys.executable,
                "version": sys.version
            },
            "environment": {
                "PATH": os.environ.get("PATH", "NOT_CAPTURED"),
                "PYTHONPATH": os.environ.get("PYTHONPATH", "NOT_CAPTURED"),
                "CONDA_PREFIX": "NOT_CAPTURED",
                "CONDA_DEFAULT_ENV": "NOT_CAPTURED",
                "VIRTUAL_ENV": "NOT_CAPTURED",
                "USERPROFILE": "NOT_CAPTURED",
                "TEMP": "NOT_CAPTURED",
                "TMP": "NOT_CAPTURED",
                "HOME": "NOT_CAPTURED"
            },
            "hf_geo": {
                "module": "NOT_CAPTURED",
                "module_path": "NOT_CAPTURED",
                "dem_path": "NOT_CAPTURED",
                "output_dir": "NOT_CAPTURED",
                "work_dir": "NOT_CAPTURED"
            },
            "whitebox_tools": {
                "exe_path": "NOT_CAPTURED",
                "version": "NOT_CAPTURED",
                "work_dir": "NOT_CAPTURED",
                "verbose": "NOT_CAPTURED"
            },
            "result": {
                "return_code": -1,
                "success": False
            },
            "stdout_file": "stdout.txt",
            "stderr_file": "stderr.txt",
            "exception": {
                "type": "FileNotFoundError",
                "message": str(e),
                "traceback": "traceback not captured"
            },
            "artifacts_manifest": {
                "fill_tif_exists": False,
                "fill_tif_path": None,
                "fill_tif_size_bytes": 0,
                "fill_tif_modified_time": None
            }
        }
        with open(evidence_dir / "execution_result.json", "w", encoding="utf-8") as f:
            json.dump(execution_result, f, indent=2, ensure_ascii=False)
        return False, round(time.perf_counter() - t0, 1)
    # Evidence capture after successful subprocess execution
    duration = round(time.perf_counter() - t0, 1)
    stdout = result.stdout
    stderr = result.stderr
    
    # Create evidence directory outside repository
    evidence_dir = EVIDENCE_ROOT / "exec_{}".format(int(time.time()))
    evidence_dir.mkdir(parents=True, exist_ok=True)
    
    # Save stdout and stderr literally (no truncation, no cleaning)
    with open(evidence_dir / "stdout.txt", "w", encoding="utf-8") as f:
        f.write(stdout if stdout else "")
    with open(evidence_dir / "stderr.txt", "w", encoding="utf-8") as f:
        f.write(stderr if stderr else "")
    
    # Build execution result JSON
    import json
    from datetime import datetime
    
    execution_result = {
        "execution_id": "exec_{}".format(int(time.time())),
        "start_time": time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time())),
        "end_time": time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time())),
        "duration_seconds": duration,
        "command": cmd,
        "command_string": " ".join(cmd) if isinstance(cmd, list) else cmd,
        "cwd": str(cwd) if cwd else None,
        "python": {
            "executable": sys.executable,
            "version": sys.version
        },
        "environment": {
            "PATH": os.environ.get("PATH", "NOT_CAPTURED"),
            "PYTHONPATH": os.environ.get("PYTHONPATH", "NOT_CAPTURED"),
            "CONDA_PREFIX": os.environ.get("CONDA_PREFIX", "NOT_CAPTURED"),
            "CONDA_DEFAULT_ENV": os.environ.get("CONDA_DEFAULT_ENV", "NOT_CAPTURED"),
            "VIRTUAL_ENV": os.environ.get("VIRTUAL_ENV", "NOT_CAPTURED"),
            "USERPROFILE": os.environ.get("USERPROFILE", "NOT_CAPTURED"),
            "TEMP": os.environ.get("TEMP", "NOT_CAPTURED"),
            "TMP": os.environ.get("TMP", "NOT_CAPTURED"),
            "HOME": os.environ.get("HOME", "NOT_CAPTURED")
        },
        "hf_geo": {
            "module": "NOT_CAPTURED",
            "module_path": "NOT_CAPTURED",
            "dem_path": "NOT_CAPTURED",
            "output_dir": "NOT_CAPTURED",
            "work_dir": "NOT_CAPTURED"
        },
        "whitebox_tools": {
            "exe_path": "NOT_CAPTURED",
            "version": "NOT_CAPTURED",
            "work_dir": "NOT_CAPTURED",
            "verbose": "NOT_CAPTURED"
        },
        "result": {
            "return_code": result.returncode,
            "success": result.returncode == 0
        },
        "stdout_file": "stdout.txt",
        "stderr_file": "stderr.txt",
        "exception": None,
        "traceback": None,
        "artifacts_manifest": {
            "fill_tif_exists": False,
            "fill_tif_path": None,
            "fill_tif_size_bytes": 0,
            "fill_tif_modified_time": None
        }
    }
    
    # Write execution_result.json
    with open(evidence_dir / "execution_result.json", "w", encoding="utf-8") as f:
        json.dump(execution_result, f, indent=2, ensure_ascii=False)
    
    # Write artifacts manifest
    artifacts_manifest = {
        "fill_tif_exists": False,
        "fill_tif_path": None,
        "fill_tif_size_bytes": 0,
        "fill_tif_modified_time": None
        # Check for fill.tif in common locations if needed
    }
    with open(evidence_dir / "artifacts_manifest.json", "w", encoding="utf-8") as f:
        json.dump(artifacts_manifest, f, indent=2, ensure_ascii=False)
    
    # Write execution_command.txt
    with open(evidence_dir / "execution_command.txt", "w", encoding="utf-8") as f:
        f.write(" ".join(cmd) if isinstance(cmd, list) else cmd)
    
    # Original return logic
    if result.returncode == 0:
        print(f'OK ({duration}s)')
        if result.stdout:
            for line in result.stdout.strip().split('\n'):
                print(f'    {line}')
        return True, duration
    else:
        print(f'FAIL ({duration}s)')
        # Save full stderr (not truncated to 500 chars as in original)
        with open(evidence_dir / "stderr.txt", "w", encoding="utf-8") as f:
            f.write(result.stderr)
        # Also print relevant portion in console
        print(f'    STDERR: {result.stderr[:500]}')
        return False, duration


class EstacionIDFError(Exception):
    """Estación IDF desconocida o no admisible, o Thiessen fuera de dominio (R4-C2b-2)."""


def ruta_red_idf():
    """Red IDF oficial: misma resolución que idf_estaciones.cjs (HF_DATOS_GOBERNADOS o default)."""
    base = os.environ.get('HF_DATOS_GOBERNADOS') or (PROJECT_ROOT / '07_TOOLBOX' / 'datos_gobernados')
    return Path(base).resolve() / 'HF_IDF_RED_EPM_2024.json'


def validar_estacion(estacion):
    """R4-C2b-2: la estación impuesta debe ser admisible en la red oficial.

    Delega en idf_estaciones.cjs (misma red y mensaje que HF-HYDRO y el proxy).
    Devuelve el dict de la estación resuelta; lanza EstacionIDFError con la lista
    de estaciones admisibles si es desconocida o no admisible.
    """
    r = subprocess.run([NODE_EXE, str(IDF_ESTACIONES), '--validar', estacion or ''],
                       capture_output=True, text=True, encoding='utf-8', timeout=60)
    if r.returncode != 0:
        raise EstacionIDFError((r.stderr or r.stdout).strip())
    return json.loads(r.stdout)


def pesos_thiessen(geo_dir):
    """R4-C2b-2: pesos de Thiessen de la red oficial sobre la cuenca delimitada.

    Escribe hf_geo/pesos_idf.json y hf_geo/geojson/thiessen_idf.geojson. Fracción
    de cuenca fuera del dominio > umbral (0,10) → EstacionIDFError.
    """
    from hf_geo.thiessen_idf import calcular_pesos, escribir, ThiessenError
    pesos_json = geo_dir / 'pesos_idf.json'
    try:
        r = calcular_pesos(geo_dir / 'geojson' / 'cuenca.geojson', ruta_red_idf())
    except (ThiessenError, OSError, ValueError, KeyError) as e:
        raise EstacionIDFError(f'Thiessen: {e}')
    escribir(r, pesos_json, geo_dir / 'geojson' / 'thiessen_idf.geojson')
    for adv in r['advertencias']:
        print(f'  ADVERTENCIA IDF: {adv}')
    if r['errores']:
        raise EstacionIDFError('Thiessen: ' + ' '.join(r['errores']))
    print('  [Thiessen IDF] ' + ', '.join(f"{x['nombre']} {x['peso']:.4f}" for x in r['estaciones'])
          + f" · fuera del dominio {r['fraccion_fuera_dominio'] * 100:.2f} %")
    return pesos_json


def run_hidroflow(dem, lon, lat, out_dir, cn=88, amc='II', impermeable=15, estacion=None, pdf=False):
    """Pipeline completo: HF-GEO → HF-HYDRO → HF-INTEGRATION."""
    # R4-C2b-2: con --estacion se valida antes de HF-GEO (fallar pronto);
    # sin ella, la IDF se pondera por Thiessen tras delimitar la cuenca.
    if estacion is not None and str(estacion).strip():
        est_info = validar_estacion(estacion)
        print(f'  Estación IDF (usuario): {est_info["nombre"]} ({est_info["codigo"]}) · red {est_info["red"]["nombre"]}')
    else:
        estacion = None
        print('  Estación IDF: no impuesta → ponderación por Thiessen (red oficial EPM)')

    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    geo_dir = out / 'hf_geo'
    exp_dir = out / 'expediente'

    t_total = time.perf_counter()
    ok_all = True

    # ═══════════════════════════════════════════════════
    # FASE 1: HF-GEO
    # ═══════════════════════════════════════════════════
    print('\n━━━ FASE 1: HF-GEO ━━━')
    cmd_geo = [
        PYTHON_EXE, '-m', 'hf_geo.cli', 'delimitar',
        '--mdt', str(dem),
        '--lon', str(lon),
        '--lat', str(lat),
        '--out', str(geo_dir),
    ]
    ok1, d1 = _run(cmd_geo, cwd=str(HF_GEO_DIR.parent), description='HF-GEO')
    ok_all = ok_all and ok1

    # También ejecutar M08, M10, M11 (módulos V2) si no hay error
    if ok1:
        print()
        from hf_geo import mod_08_hipsometria, mod_10_strahler, mod_11_perfil

        geo_temp = geo_dir / 'temp'

        print('  [M08 Hipsometria] ', end='', flush=True)
        t8 = time.perf_counter()
        r8 = mod_08_hipsometria.ejecutar(
            str(geo_temp / 'fill.tif'), str(geo_temp / 'cuenca.tif'), str(geo_dir), 50, True)
        d8 = round(time.perf_counter() - t8, 1)
        print(f'OK ({d8}s) HI={r8["hipsometria"]["integral_hipsometrica"]}')

        print('  [M10 Strahler] ', end='', flush=True)
        t10 = time.perf_counter()
        r10 = mod_10_strahler.ejecutar(
            str(geo_temp), str(geo_temp / 'flowdir.tif'), str(geo_temp / 'streams.tif'), str(geo_dir))
        d10 = round(time.perf_counter() - t10, 1)
        print(f'OK ({d10}s) Orden max={r10["red"]["orden_strahler_max"]}')

        # D1: HF-GEO-CAP-001 ya no produce temp/lcp.shp. M11 se alimenta con el cauce
        # principal CAP, reproyectado al CRS del DEM e invertido (CAP lo traza
        # salida → aguas arriba; M11 espera divisoria → salida).
        import geopandas as gpd
        import rasterio
        from shapely.geometry import LineString
        with rasterio.open(geo_temp / 'fill.tif') as _ds:
            _crs = _ds.crs
        _cauce = gpd.read_file(geo_dir / 'geojson' / 'cauce_ppal.geojson').to_crs(_crs)
        _cauce.geometry = [LineString(list(g.coords)[::-1]) for g in _cauce.geometry]
        _cauce[['geometry']].to_file(geo_temp / 'lcp.shp')

        print('  [M11 Perfil] ', end='', flush=True)
        t11 = time.perf_counter()
        r11 = mod_11_perfil.ejecutar(
            str(geo_temp / 'lcp.shp'), str(geo_temp / 'fill.tif'), str(geo_dir), 30.0, 200.0)
        d11 = round(time.perf_counter() - t11, 1)
        if r11.get('errores'):
            print(f'ERROR ({d11}s) {r11["errores"]}')
        else:
            print(f'OK ({d11}s) Quiebres={r11["perfil"]["n_quiebres"]}')

        # D2: Lcp_div (HF_LCP_DIV_DEFINITION_001), requerido por calcTc.
        # Se escribe aparte para no alterar parametros.json.
        from hf_geo.producir_lcp_div import producir_lcp_div
        _ld = producir_lcp_div(str(geo_temp), caso_id=out.name)
        (geo_dir / 'lcp_div.json').write_text(
            json.dumps(_ld['resultado'], ensure_ascii=False, indent=2, sort_keys=True),
            encoding='utf-8')
        print(f'  [Lcp_div] {_ld["lcp_div_km"]} km')

    # ═══════════════════════════════════════════════════
    # FASE 2: HF-HYDRO
    # ═══════════════════════════════════════════════════
    print('\n━━━ FASE 2: HF-HYDRO ━━━')
    parametros_json = geo_dir / 'parametros.json'
    contrato_json = geo_dir / 'ContratoCuenca.json'

    if not parametros_json.exists():
        print('  [HF-HYDRO] SKIP — parametros.json no encontrado')
    else:
        # R4-C2b-2: estación impuesta en ESTA corrida (validada al inicio) o, sin
        # ella, pesos de Thiessen; nunca se hereda del ContratoCuenca previo.
        if estacion is not None:
            arg_idf = ['--estacion', str(estacion)]
        else:
            arg_idf = ['--pesos-idf', str(pesos_thiessen(geo_dir))]
        cmd_hydro = [
            NODE_EXE, str(HF_HYDRO_CLI),
            '--entrada', str(parametros_json),
            '--salida', str(contrato_json),
            '--cn', str(cn),
            '--amc', amc,
            '--impermeable', str(impermeable),
            *arg_idf,
        ]
        ok2, d2 = _run(cmd_hydro, description='HF-HYDRO')
        ok_all = ok_all and ok2

    # ═══════════════════════════════════════════════════
    # FASE 3: HF-INTEGRATION
    # ═══════════════════════════════════════════════════
    print('\n━━━ FASE 3: HF-INTEGRATION ━━━')
    cmd_exp = [
        PYTHON_EXE, str(EXPEDIENTE_BUILDER),
        '--entrada', str(geo_dir),
        '--salida', str(exp_dir),
        '--cuenca', out.name,
    ]
    ok3, d3 = _run(cmd_exp, description='Expediente')
    ok_all = ok_all and ok3

    # ═══════════════════════════════════════════════════
    # RESUMEN
    # ═══════════════════════════════════════════════════
    total_s = round(time.perf_counter() - t_total, 1)
    print(f'\n{"═" * 60}')
    if ok_all:
        print(f'  ✅ HIDROFLOW COMPLETADO — {total_s}s')
    else:
        print(f'  ⚠️  HIDROFLOW CON ERRORES — {total_s}s')

    # Cargar resumen desde parametros
    if parametros_json.exists():
        p = json.loads(parametros_json.read_text(encoding='utf-8'))
        c = p.get('cuenca', {})
        cp = p.get('cauce_principal', {})
        print(f'  Cuenca:    {c.get("area_km2", "?"):.2f} km2')
        print(f'  Lcp:       {cp.get("lcp_km", "?"):.2f} km')
        print(f'  Sc:        {cp.get("pendiente_cauce_m_m", "?"):.4f} m/m')

    if contrato_json.exists():
        h = json.loads(contrato_json.read_text(encoding='utf-8'))
        tc = h.get('tc', {})
        cn_data = h.get('cn', {})
        print(f'  Tc:        {tc.get("Tc_final_min", "?")} min')
        print(f'  CN:        {cn_data.get("cnBase", "?")} → {cn_data.get("cnEfectivo", "?")}')

    exp_md = exp_dir / 'expediente.md'
    if exp_md.exists():
        print(f'  Expediente: {exp_md}')
        if pdf:
            from pdf_builder import construir_pdf
            exp_pdf = exp_dir / 'expediente.pdf'
            construir_pdf(str(exp_md), str(exp_pdf))
            print(f'  PDF: {exp_pdf}')

    print(f'{"═" * 60}\n')
    return ok_all


# ── CLI ───────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description='HidroFlow MVP V1 — CLI Unificado',
        epilog='Ejemplo: python hidroflow_cli.py run --dem DEM.tif --lon -75.58 --lat 6.26 --out ./salida/'
    )
    sub = parser.add_subparsers(dest='comando')

    cmd_run = sub.add_parser('run', help='Ejecutar pipeline completo')
    cmd_run.add_argument('--dem', required=True, help='Ruta al GeoTIFF del MDT')
    cmd_run.add_argument('--lon', required=True, type=float, help='Longitud del punto de salida (WGS84)')
    cmd_run.add_argument('--lat', required=True, type=float, help='Latitud del punto de salida (WGS84)')
    cmd_run.add_argument('--out', required=True, help='Directorio de salida')
    cmd_run.add_argument('--cn', type=float, default=88, help='CN base (default: 88)')
    cmd_run.add_argument('--amc', default='II', choices=['I', 'II', 'III'], help='AMC (default: II)')
    cmd_run.add_argument('--impermeable', type=float, default=15, help='% impermeable (default: 15)')
    cmd_run.add_argument('--estacion', default=None,
                         help='Estación IDF impuesta (opcional; solo admisibles de la red oficial EPM). '
                              'Sin ella, la IDF se pondera por Thiessen sobre la cuenca (R4-C2b)')
    cmd_run.add_argument('--pdf', action='store_true', help='Generar PDF del expediente')

    cmd_pdf = sub.add_parser('pdf', help='Convertir expediente.md a PDF')
    cmd_pdf.add_argument('--expediente', required=True, help='Ruta al expediente.md')
    cmd_pdf.add_argument('--salida', required=True, help='Ruta de salida del PDF')
    cmd_pdf.add_argument('--engine', default=None, help='Motor PDF (html, wkhtmltopdf, xelatex)')

    args = parser.parse_args()

    if not args.comando:
        parser.print_help()
        return

    if args.comando == 'pdf':
        from pdf_builder import construir_pdf
        ok = construir_pdf(args.expediente, args.salida, args.engine)
        sys.exit(0 if ok else 1)

    if args.comando == 'run':
        try:
            ok = run_hidroflow(args.dem, args.lon, args.lat, args.out,
                               args.cn, args.amc, args.impermeable, args.estacion, args.pdf)
        except EstacionIDFError as e:
            print(f'ERROR: {e}', file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
