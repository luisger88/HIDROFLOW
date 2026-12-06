"""Singleton WhiteboxTools runner."""

import os
from whitebox import WhiteboxTools

WB = None
WBT_EXE = 'whitebox_tools.exe' if os.name == 'nt' else 'whitebox_tools'
# Ruta histórica de este equipo: solo se usa como último recurso (compatibilidad).
ONE_DRIVE_REDIRECT = 'C:\\Users\\User\\OneDrive\\Documentos'
WBT_DIR_DEFAULT = os.path.join(ONE_DRIVE_REDIRECT, 'WBT', 'whitebox_tools')


def resolver_wbt_dir(exe_path_paquete: str) -> str:
    """R2: carpeta del binario WhiteboxTools.

    Prioridad: 1) env HIDROFLOW_WBT_DIR  2) binario del paquete Python whitebox
    3) ruta histórica (compatibilidad). Si HIDROFLOW_WBT_DIR está definida pero no
    contiene el binario, se detiene con error en lugar de usar otro binario.
    """
    env = os.environ.get('HIDROFLOW_WBT_DIR')
    if env:
        if not os.path.isfile(os.path.join(env, WBT_EXE)):
            raise FileNotFoundError(f'HIDROFLOW_WBT_DIR={env} no contiene {WBT_EXE}')
        return env
    for d in (exe_path_paquete, WBT_DIR_DEFAULT):
        if d and os.path.isfile(os.path.join(d, WBT_EXE)):
            return d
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
