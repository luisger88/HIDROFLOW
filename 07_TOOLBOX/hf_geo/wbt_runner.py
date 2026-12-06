"""Singleton WhiteboxTools runner."""

import os
from whitebox import WhiteboxTools

WB = None
ONE_DRIVE_REDIRECT = 'C:\\Users\\User\\OneDrive\\Documentos'
WBT_DIR_DEFAULT = os.path.join(ONE_DRIVE_REDIRECT, 'WBT', 'whitebox_tools')


def obtener_wbt(work_dir: str) -> WhiteboxTools:
    global WB
    if WB is None:
        WB = WhiteboxTools()
        WB.work_dir = work_dir
        wbt_exe = os.path.join(WBT_DIR_DEFAULT, 'whitebox_tools.exe')
        if os.path.isfile(wbt_exe):
            WB.exe_path = WBT_DIR_DEFAULT
        else:
            for d in os.environ.get('PATH', '').split(';'):
                if os.path.isfile(os.path.join(d, 'whitebox_tools.exe')):
                    WB.exe_path = d
                    break
        WB.verbose = False
    WB.work_dir = work_dir
    return WB
