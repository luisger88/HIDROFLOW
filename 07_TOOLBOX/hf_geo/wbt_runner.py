"""Singleton WhiteboxTools runner."""

import os
from whitebox import WhiteboxTools

WB = None
WBT_EXE = 'whitebox_tools.exe' if os.name == 'nt' else 'whitebox_tools'
# R2: sin rutas absolutas de equipo; la carpeta sale de la variable o del paquete whitebox.


def resolver_wbt_dir(exe_path_paquete: str) -> str:
    """R2: carpeta del binario WhiteboxTools.

    Prioridad: 1) env HIDROFLOW_WBT_DIR  2) carpeta del paquete Python whitebox
    (exe_path_paquete). Si HIDROFLOW_WBT_DIR está definida pero no contiene el
    binario, se detiene con error en lugar de usar otro binario. Si el paquete
    aún no tiene el binario, se devuelve igualmente su carpeta: el paquete
    whitebox puede descargarlo en un clon limpio.
    """
    env = os.environ.get('HIDROFLOW_WBT_DIR')
    if env:
        if not os.path.isfile(os.path.join(env, WBT_EXE)):
            raise FileNotFoundError(f'HIDROFLOW_WBT_DIR={env} no contiene {WBT_EXE}')
        return env
    return exe_path_paquete


def obtener_wbt(work_dir: str) -> WhiteboxTools:
    global WB
    if WB is None:
        WB = WhiteboxTools()
        WB.work_dir = work_dir
        WB.exe_path = resolver_wbt_dir(WB.exe_path)
        WB.verbose = False
    WB.work_dir = work_dir
    return WB
