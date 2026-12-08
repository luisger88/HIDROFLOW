"""hidroflow — CLI unificado de HidroFlow MVP V1.

Orquesta HF-GEO → HF-HYDRO → HF-INTEGRATION sin modificar baselines.

Uso:
  python hidroflow_cli.py run --dem DEM.tif --lon -75.5852 --lat 6.2622 --out ./salida/ --cn 88 --impermeable 15
  python hidroflow_cli.py run ... --cn-c3 [--aceptar-cn-provisional]      (CN de C3, R4-C3-5)
El CN no tiene valor por defecto: sin --cn ni --cn-c3 la corrida termina con código 2.
"""

import argparse
import subprocess
import sys
import os
import json
import math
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


class CNError(Exception):
    """CN ausente, ambiguo o provisional sin aceptación; --impermeable con el CN de C3 (R4-C3-5)."""


OPCIONES_CN = ('Opciones: (a) CN impuesto por el usuario: --cn <valor> --impermeable <%> (0 si no hay mezcla '
               'con CN 98); (b) CN de C3 (coberturas × HSG, hf_geo.producir_cn): --cn-c3 y, si es provisional, '
               'además --aceptar-cn-provisional (decisiones 7 y 31).')
COBERTURA_C3 = 'cobertura_amva_2022_2023'


def estado_cn_c3(cobertura_id=COBERTURA_C3):
    """Decisión 31 (R4-C3-6): el CN de C3 es admisible solo con las cuatro condiciones de
    HF_CN_CONDICIONES_D31 ((a) cobertura admisible en HF_FUENTES_CN; (b)-(d) registradas).
    Devuelve (estado, motivos de las condiciones que faltan)."""
    from hf_geo import catalogo_cn as cc
    from hf_geo import condiciones_d31 as cd
    from hf_geo import producir_hsg as ph
    try:
        fuentes = cc.cargar_fuentes()
        ph.fuente_cobertura(fuentes, cobertura_id)
        ev = cd.evaluar(cd.cargar(), fuentes, cobertura_id)
    except (ph.ProducirHSGError, cc.FuentesCNError, cd.CondicionesD31Error) as e:
        raise CNError(f'C3: {e}')
    return ev['estado'], ev['motivos']


def validar_cn(cn=None, impermeable=None, cn_c3=False, aceptar_cn_provisional=False):
    """R4-C3-5: el CN no tiene valor por defecto. Devuelve el estado ('impuesto', 'provisional' o
    'admisible'); lanza CNError con las dos opciones. Se llama antes de HF-GEO (fallar pronto)."""
    if cn is not None and cn_c3:
        raise CNError('Use --cn o --cn-c3, no ambos. ' + OPCIONES_CN)
    if cn is None and not cn_c3:
        raise CNError('Falta el CN: no hay valor por defecto (R4-C3-5; el CN 88 ya no se aplica). ' + OPCIONES_CN)
    if cn_c3:
        if impermeable is not None:
            raise CNError('--impermeable no se acepta con el CN de C3 (--cn-c3): el % impermeable ya está en las '
                          'filas urbanas de TR-55 y mezclarlo otra vez con CN 98 lo contaría dos veces (§6). '
                          'Quite --impermeable, o use --cn <valor> --impermeable <%> para imponer el CN.')
        estado, motivos = estado_cn_c3()
        if estado == 'provisional' and not aceptar_cn_provisional:
            raise CNError('El CN de C3 es provisional y no se usa por defecto (decisión 7). Faltan condiciones de '
                          'la decisión 31: ' + ' · '.join(motivos) + '. ' + OPCIONES_CN)
        return estado
    if aceptar_cn_provisional:
        raise CNError('--aceptar-cn-provisional solo aplica al CN de C3 (--cn-c3); con --cn el CN es impuesto '
                      'por el usuario. ' + OPCIONES_CN)
    if not 30 <= cn <= 98:
        raise CNError(f'--cn {cn}: debe estar entre 30 y 98')
    if impermeable is None:
        raise CNError('Con --cn impuesto, --impermeable es obligatorio (0 si no hay mezcla con CN 98): no hay '
                      'valor por defecto (el 15 % ya no se aplica).')
    if not 0 <= impermeable <= 100:
        raise CNError(f'--impermeable {impermeable}: debe estar entre 0 y 100')
    return 'impuesto'


def producir_cn_c3(geo_dir, aceptar_cn_provisional):
    """R4-C3-4 dentro de la corrida: cn.json de la cuenca recién delimitada (hf_geo/cn.json)."""
    from hf_geo import producir_cn as pcn
    try:
        cn, shas = pcn.ejecutar(geo_dir / 'geojson' / 'cuenca.geojson', geo_dir)
    except pcn.ERRORES as e:
        raise CNError(f'C3: {e}')
    if cn['estado'] == 'provisional' and not aceptar_cn_provisional:  # defensa: validar_cn ya lo exige
        raise CNError('El CN de C3 es provisional y no se usa por defecto (decisión 7). Faltan condiciones de '
                      'la decisión 31: ' + ' · '.join(cn['motivo_estado']) + '. ' + OPCIONES_CN)
    faltan = cn['condiciones_d31']['faltantes']
    print(f"  [C3 CN] {cn['cn']['valor']} ({cn['estado']}"
          f"{'; faltan ' + ', '.join(faltan) + ' de la decisión 31' if faltan else ''}) · suelo {cn['suelo']['fuente']} · "
          f"% impermeable derivado {cn['pct_impermeable_derivado']['valor']} (informativo) · "
          f"cn.json sha256 {shas['cn.json'][:12]}…")
    return geo_dir / 'cn.json'


class TormentaError(ValueError):
    """D o Δt explícitos no válidos (R4-C4-1)."""


def validar_tormenta(duracion=None, dt=None):
    """R4-C4-1: D y Δt explícitos (min). Sin ellos, HF-HYDRO usa D = Tc y Δt por convergencia
    (decisiones 34 y 35). Con los dos, D debe ser múltiplo de Δt (el hietograma no se estira).
    La misma regla la aplica hf_hydro_cli.cjs (tormenta_c4.cjs); aquí solo se falla pronto."""
    for nombre, v in (('--duracion', duracion), ('--dt', dt)):
        if v is not None and not (math.isfinite(v) and v > 0):
            raise TormentaError(f'{nombre} debe ser un número positivo (min); se recibió {v}')
    if duracion is not None and dt is not None:
        k = duracion / dt
        if abs(k - round(k)) > 1e-9 * max(1.0, k) or round(k) < 1:
            raise TormentaError(f'D = {duracion} min no es múltiplo de Δt = {dt} min (C4: D múltiplo de Δt; '
                                'el hietograma no se estira). Use un Δt que divida a D.')


METODOS_HU = ('neh630', 'legado')
METODOS_HIETOGRAMA = ('polinomio',)
DOCUMENTO_GT_AS_004 = ('GT-AS-004 "Guía Sistemas de Almacenamiento y Regulación de Aguas Lluvias" Rev. A '
                       '(GT-AS-004GuiaSistemasAlmacenamientoRegulacionAguasLluvias_RevA.pdf), tabla 4')


def validar_metodos(hu=None, hietograma=None):
    """R4-C4-2: HU e hietograma explícitos. Sin --hu, HF-HYDRO usa el HU de NEH-630 cap. 16 (decisión 36);
    el anterior solo con --hu legado. Hietograma: solo el polinomio EPM_Q1 (decisión 38 pendiente: la tabla
    de GT-AS-004 exige el documento en disco con SHA-256, y no está). La misma regla la aplica
    hf_hydro_cli.cjs; aquí solo se falla pronto."""
    if hu is not None and hu not in METODOS_HU:
        raise TormentaError(f'--hu inválido: {hu} (permitido: {" | ".join(METODOS_HU)})')
    if hietograma == 'tabla':
        raise TormentaError(f'--hietograma tabla no está disponible: la decisión 38 exige el documento {DOCUMENTO_GT_AS_004} '
                            'en disco y registrado con SHA-256, y no está. Use --hietograma polinomio.')
    if hietograma is not None and hietograma not in METODOS_HIETOGRAMA:
        raise TormentaError(f'--hietograma inválido: {hietograma} (permitido: {" | ".join(METODOS_HIETOGRAMA)})')


def run_hidroflow(dem, lon, lat, out_dir, cn=None, amc=None, impermeable=None, estacion=None, pdf=False,
                  cn_c3=False, aceptar_cn_provisional=False, duracion=None, dt=None, hu=None, hietograma=None):
    """Pipeline completo: HF-GEO → HF-HYDRO → HF-INTEGRATION.

    R4-C3-5: CN impuesto (cn + impermeable) o CN de C3 (cn_c3, con aceptar_cn_provisional si es
    provisional). Sin CN → CNError. AMC: II si no se pasa (HF-HYDRO lo declara "por_defecto").
    R4-C4-1: duracion y dt (min) opcionales; sin ellos D = Tc y Δt por convergencia.
    R4-C4-2: hu (neh630 | legado) e hietograma (polinomio) opcionales; se pasan solo si se piden."""
    estado_cn = validar_cn(cn, impermeable, cn_c3, aceptar_cn_provisional)
    validar_tormenta(duracion, dt)
    validar_metodos(hu, hietograma)
    print('  Tormenta: ' + (f'D = {duracion} min (usuario)' if duracion is not None else 'D = Tc (decisión 34)')
          + ' · ' + (f'Δt = {dt} min (usuario)' if dt is not None else 'Δt por convergencia (decisiones 35 y 43)'))
    print('  HU: ' + (f'{hu} (usuario)' if hu is not None else 'NEH-630 cap. 16, tabla 16-1 (decisión 36)')
          + ' · Hietograma: ' + (f'{hietograma} (usuario)' if hietograma is not None
                                 else 'polinomio EPM_Q1 (único disponible; decisión 38 pendiente)'))
    print(f'  CN: {"C3 (coberturas × HSG), " + estado_cn if cn_c3 else f"impuesto por el usuario {cn} (%imp {impermeable})"}')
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

    # R4-C3-4/5: CN de C3 de la cuenca delimitada en esta corrida.
    cn_json = producir_cn_c3(geo_dir, aceptar_cn_provisional) if (cn_c3 and ok1) else None

    # ═══════════════════════════════════════════════════
    # FASE 2: HF-HYDRO
    # ═══════════════════════════════════════════════════
    print('\n━━━ FASE 2: HF-HYDRO ━━━')
    parametros_json = geo_dir / 'parametros.json'
    contrato_json = geo_dir / 'ContratoCuenca.json'

    if not parametros_json.exists():
        print('  [HF-HYDRO] SKIP — parametros.json no encontrado')
    elif cn_c3 and cn_json is None:
        print('  [HF-HYDRO] SKIP — sin cn.json de C3 (HF-GEO falló)')
        ok_all = False
    else:
        # R4-C2b-2: estación impuesta en ESTA corrida (validada al inicio) o, sin
        # ella, pesos de Thiessen; nunca se hereda del ContratoCuenca previo.
        if estacion is not None:
            arg_idf = ['--estacion', str(estacion)]
        else:
            arg_idf = ['--pesos-idf', str(pesos_thiessen(geo_dir))]
        # R4-C3-5: origen del CN explícito; sin valores por defecto.
        if cn_c3:
            arg_cn = ['--cn-json', str(cn_json)] + (['--aceptar-cn-provisional'] if aceptar_cn_provisional else [])
        else:
            arg_cn = ['--cn', str(cn), '--impermeable', str(impermeable)]
        cmd_hydro = [
            NODE_EXE, str(HF_HYDRO_CLI),
            '--entrada', str(parametros_json),
            '--salida', str(contrato_json),
            *arg_cn,
            *(['--amc', amc] if amc else []),
            *arg_idf,
            # R4-C4-1: D y Δt solo si el usuario los impone (repr: sin pérdida de decimales).
            *(['--duracion-min', repr(float(duracion))] if duracion is not None else []),
            *(['--dt', repr(float(dt))] if dt is not None else []),
            # R4-C4-2: métodos solo si el usuario los pide (sin ellos, los de las decisiones 36 y 38).
            *(['--hu', hu] if hu is not None else []),
            *(['--hietograma', hietograma] if hietograma is not None else []),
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
        tormenta_json = geo_dir / 'tormenta_diseno.json'
        if tormenta_json.exists():
            t = json.loads(tormenta_json.read_text(encoding='utf-8'))
            conv = t.get('convergencia') or {}
            print(f'  Tormenta:  D {t.get("duracion_min")} min ({t.get("duracion_origen")}) · '
                  f'Δt {t.get("dt_min")} min ({t.get("dt_origen")}'
                  f'{"; " + str(conv.get("estado")) if conv else ""}) · '
                  f'ARC {t.get("arc", {}).get("arc_corrida")} · conversión {t.get("arc", {}).get("conversion", {}).get("id")}')
            hu_t = t.get('hidrograma_unitario') or {}
            hi_t = t.get('hietograma') or {}
            print(f'  HU:        {hu_t.get("metodo_hu")} ({hu_t.get("origen")}) · hietograma {hi_t.get("metodo")} ({hi_t.get("origen")})')
            for a in t.get('advertencias', []):
                print(f'  ADVERTENCIA C4: {a}')
        origen_json = geo_dir / 'cn_origen.json'
        if origen_json.exists():
            o = json.loads(origen_json.read_text(encoding='utf-8'))
            print(f'  CN origen: {o.get("origen")} · {o.get("estado")} · AMC {o.get("amc")} ({o.get("amc_origen")}) '
                  f'· %imp mezcla {o.get("pct_impermeable_mezcla")}')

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
        epilog='Ejemplo: python hidroflow_cli.py run --dem DEM.tif --lon -75.58 --lat 6.26 --out ./salida/ '
               '--cn 88 --impermeable 15   (o --cn-c3 [--aceptar-cn-provisional])'
    )
    sub = parser.add_subparsers(dest='comando')

    cmd_run = sub.add_parser('run', help='Ejecutar pipeline completo')
    cmd_run.add_argument('--dem', required=True, help='Ruta al GeoTIFF del MDT')
    cmd_run.add_argument('--lon', required=True, type=float, help='Longitud del punto de salida (WGS84)')
    cmd_run.add_argument('--lat', required=True, type=float, help='Latitud del punto de salida (WGS84)')
    cmd_run.add_argument('--out', required=True, help='Directorio de salida')
    # R4-C3-5: sin valores por defecto de CN ni de % impermeable (decisión 7, §6).
    cmd_run.add_argument('--cn', type=float, default=None,
                         help='CN impuesto por el usuario (AMC II); exige --impermeable. Sin valor por defecto')
    cmd_run.add_argument('--impermeable', type=float, default=None,
                         help='%% impermeable de la mezcla con CN 98; solo con --cn (0 si no hay mezcla)')
    cmd_run.add_argument('--cn-c3', action='store_true',
                         help='CN de C3: coberturas × HSG de la cuenca delimitada (hf_geo.producir_cn), sin mezcla con CN 98')
    cmd_run.add_argument('--aceptar-cn-provisional', action='store_true',
                         help='Acepta de forma explícita el CN de C3 con estado provisional (decisión 7)')
    cmd_run.add_argument('--amc', default=None, choices=['I', 'II', 'III'],
                         help='AMC (si no se pasa: II, declarada como por defecto en cn_origen.json)')
    cmd_run.add_argument('--estacion', default=None,
                         help='Estación IDF impuesta (opcional; solo admisibles de la red oficial EPM). '
                              'Sin ella, la IDF se pondera por Thiessen sobre la cuenca (R4-C2b)')
    # R4-C4-1: sin D ni Δt por defecto ocultos (antes 3 h y 5 min fijos en hf_hydro_cli.cjs).
    cmd_run.add_argument('--duracion', type=float, default=None,
                         help='Duración de la tormenta D (min). Sin ella: D = Tc (decisión 34)')
    cmd_run.add_argument('--dt', type=float, default=None,
                         help='Paso de tiempo Δt (min). Sin él: Δt por convergencia de Qp100 (decisión 35). '
                              'Con --duracion, D debe ser múltiplo de Δt')
    # R4-C4-2: métodos anteriores solo de forma explícita.
    cmd_run.add_argument('--hu', default=None, choices=list(METODOS_HU),
                         help='Hidrograma unitario. Sin él: NEH-630 cap. 16, tabla 16-1 (decisión 36). '
                              '"legado": el HU anterior a R4-C4-2 (reproducir configuraciones anteriores)')
    cmd_run.add_argument('--hietograma', default=None, choices=[*METODOS_HIETOGRAMA, 'tabla'],
                         help='Distribución temporal. Solo "polinomio" (EPM_Q1); "tabla" (GT-AS-004, decisión 38) '
                              'no está disponible mientras el documento no esté en disco con SHA-256')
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
                               args.cn, args.amc, args.impermeable, args.estacion, args.pdf,
                               cn_c3=args.cn_c3, aceptar_cn_provisional=args.aceptar_cn_provisional,
                               duracion=args.duracion, dt=args.dt, hu=args.hu, hietograma=args.hietograma)
        except CNError as e:
            print(f'ERROR: CN: {e}', file=sys.stderr)
            sys.exit(2)
        except TormentaError as e:
            print(f'ERROR: TORMENTA: {e}', file=sys.stderr)
            sys.exit(2)
        except EstacionIDFError as e:
            print(f'ERROR: {e}', file=sys.stderr)
            sys.exit(2)
        sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
