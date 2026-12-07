"""Pruebas del CN en hidroflow_cli.py run (R4-C3-5): sin valor por defecto, decisión 7 y doble conteo.

La validación ocurre antes de HF-GEO: ningún caso de error toca el DEM ni escribe la salida.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

TOOLBOX = Path(__file__).resolve().parents[2]
if str(TOOLBOX) not in sys.path:
    sys.path.insert(0, str(TOOLBOX))

import hidroflow_cli as cli  # noqa: E402


def _main(monkeypatch, tmp_path, *extra):
    argv = ["hidroflow_cli.py", "run", "--dem", str(tmp_path / "no_existe.tif"), "--lon", "-75.5852",
            "--lat", "6.2624", "--out", str(tmp_path / "salida"), "--estacion", "SAN CRISTOBAL", *extra]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as e:
        cli.main()
    assert not (tmp_path / "salida").exists()        # falló antes de HF-GEO
    return e.value.code


@pytest.mark.parametrize("extra,mensaje", [
    ((), r"Falta el CN: no hay valor por defecto"),
    (("--cn-c3",), r"provisional y no se usa por defecto \(decisión 7\)\. Faltan condiciones de la decisión 31: "
                   r"decisión 31 \(a\) .* · decisión 31 \(b\) .* · decisión 31 \(c\) .* · decisión 31 \(d\)"),
    (("--cn-c3", "--aceptar-cn-provisional", "--impermeable", "15"), r"se contaría dos veces|contaría dos veces"),
    (("--cn-c3", "--impermeable", "0"), r"contaría dos veces"),
    (("--cn", "88"), r"--impermeable es obligatorio"),
    (("--cn", "88", "--impermeable", "15", "--cn-c3"), r"Use --cn o --cn-c3, no ambos"),
    (("--cn", "88", "--impermeable", "15", "--aceptar-cn-provisional"), r"solo aplica al CN de C3"),
    (("--cn", "120", "--impermeable", "15"), r"entre 30 y 98"),
])
def test_errores_de_cn_salen_con_2_y_nombran_las_opciones(monkeypatch, tmp_path, capsys, extra, mensaje):
    import re

    assert _main(monkeypatch, tmp_path, *extra) == 2
    err = capsys.readouterr().err
    assert err.startswith("ERROR: CN: ")
    assert re.search(mensaje, err)
    if "dos veces" not in mensaje and "entre 30" not in mensaje and "obligatorio" not in mensaje:
        assert "--cn <valor> --impermeable" in err and "--aceptar-cn-provisional" in err   # ambas opciones


def test_sin_valores_por_defecto_88_ni_15():
    src = Path(cli.__file__).read_text(encoding="utf-8")
    assert "default=88" not in src and "default=15" not in src and "cn=88" not in src


def test_validar_cn_caminos_validos():
    assert cli.validar_cn(88.0, 15.0) == "impuesto"
    assert cli.validar_cn(88.0, 0.0) == "impuesto"
    # Decisión 31: faltan las cuatro condiciones (la cobertura AMVA no es admisible y (b)-(d) pendientes).
    estado, motivos = cli.estado_cn_c3()
    assert estado == "provisional" and len(motivos) == 4
    assert cli.validar_cn(cn_c3=True, aceptar_cn_provisional=True) == "provisional"
