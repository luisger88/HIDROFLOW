"""Pruebas de hf_geo.eventos_observados (R4-C3-7, decisión 32 (c)): archivo gobernado vacío y validador."""
from __future__ import annotations

import copy
import json

import pytest

from hf_geo import catalogo_cn as cc
from hf_geo import eventos_observados as eo

EVENTO = {"id": "E1", "cuenca_sha256": "a" * 64, "estacion": "Q. La Iguana (SIATA 123)", "fuente": "SIATA",
          "ot": "OT-0022", "inicio": "2025-05-01T14:00", "fin": "2025-05-01T18:00",
          "qp_observado_milesimas_m3s": 41000, "metodo_caudal": "curva de calibración v1",
          "lluvia": "pluviómetros SIATA (sha256 …)", "archivo": "registro.csv", "sha256": "b" * 64}


def test_archivo_del_repo_sin_eventos():
    d = eo.cargar()
    assert d["identificador"] == "HF_EVENTOS_QP_OBSERVADOS" and d["eventos"] == []
    assert d["decision"]["numero"] == 32 and "cuenca_sha256" in d["esquema_evento"]
    assert eo.eventos_de(d, "a" * 64) == [] and eo.eventos_de(d, None) == []


def test_evento_valido():
    d = copy.deepcopy(eo.cargar())
    d["eventos"] = [EVENTO]
    eo.validar(d)
    assert eo.eventos_de(d, "a" * 64) == [EVENTO] and eo.eventos_de(d, "c" * 64) == []


@pytest.mark.parametrize("cambio,mensaje", [
    ({"estacion": ""}, "falta estacion"),
    ({"cuenca_sha256": "x"}, "cuenca_sha256 no es un SHA-256"),
    ({"fin": "2025-05-01T13:00"}, "fin no es posterior"),
    ({"inicio": "1/5/2025"}, "inicio"),
    ({"qp_observado_milesimas_m3s": 41.0}, "entero > 0"),
    ({"qp_observado_milesimas_m3s": 0}, "entero > 0"),
])
def test_evento_incompleto_da_error(cambio, mensaje):
    with pytest.raises(eo.EventosError, match=mensaje):
        eo.validar_evento(dict(EVENTO, **cambio))


def test_ids_repetidos_y_archivo_alterado(tmp_path):
    d = copy.deepcopy(eo.cargar())
    d["eventos"] = [EVENTO, EVENTO]
    with pytest.raises(eo.EventosError, match="repetidos"):
        eo.validar(d)
    p = tmp_path / "e.json"
    t = eo.RUTA_EVENTOS.read_text(encoding="utf-8").replace('"eventos": []', '"eventos": [' + json.dumps(EVENTO) + "]")
    p.write_text(t, encoding="utf-8")
    with pytest.raises(eo.EventosError, match="sha256_contenido no coincide"):
        eo.cargar(p)
    p.write_text(json.dumps(cc.con_hash(dict(eo.cargar(), eventos=[EVENTO]))), encoding="utf-8")
    assert len(eo.cargar(p)["eventos"]) == 1


def test_cli(capsys):
    assert eo.main([]) == 0
    assert "0 eventos" in capsys.readouterr().out
