"""mapeo_corine_n3.py — Tabla CORINE nivel 3 → filas del catálogo CN TR-55 (R4-C3-2).

Unidad C3-2 de docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §8, con las decisiones 12, 16, 17, 18 y 19
de §7.1. La tabla vale igual para la capa AMVA 2022-2023 y para IDEAM Cobertura de la Tierra 100K
Periodo 2024 (misma leyenda CORINE adaptada para Colombia).

Datos: 07_TOOLBOX/datos_gobernados/HF_CN_MAPEO_CORINE_N3.json (con `sha256_contenido`, mismo
patrón que el catálogo de C3-1, y el SHA del catálogo que cita).

Este módulo solo lee, valida y resuelve. El motor todavía NO lo usa (eso es C3-5).

Reglas:
  - Clase nivel 3 desconocida (por código o por nombre) → MapeoCorineError. Nunca "Desconocido"
    ni respaldo a "Cultivos".
  - AMVA: la clase sale de N3_COBERT; OBSERV ("código nombre" o solo nombre) debe coincidir.
  - IDEAM 2024 (decisión 19): el código de `nivel_3` y los 3 primeros dígitos de `codigo` deben
    coincidir, y el nombre de `nivel_3` debe ser un nombre o alias de esa clase.
  - Mosaicos: partes iguales de los componentes en el orden de la clase; sensibilidad 70 % al
    primero o al último (catalogo_cn.pesos_mosaico).

Uso:
  python -m hf_geo.mapeo_corine_n3         valida la tabla e imprime un resumen
Código de salida: 0 válido · 2 inválido.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

from hf_geo import catalogo_cn as cc

RUTA_MAPEO = cc.DIR_DATOS / "HF_CN_MAPEO_CORINE_N3.json"
RX_CODIGO = re.compile(r"^[1-5]\.[1-9]\.[1-9]$")
# Código nivel 3 al inicio de un texto: "1.1.1 Tejido…", "1.1.1. Tejido…" o "111 Tejido…".
RX_CODIGO_INICIAL = re.compile(r"^\s*(\d)\.?(\d)\.?(\d)(?!\d)\.?\s*[-–:]?\s*(.*)$", re.S)


class MapeoCorineError(ValueError):
    """Clase CORINE sin mapear, lectura inconsistente o tabla de mapeo no válida."""


def normalizar(nombre: str) -> str:
    """Nombre comparable: sin tildes, minúsculas y solo letras y dígitos ('Ríos (50 m)' → 'rios50m')."""
    s = unicodedata.normalize("NFKD", str(nombre or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]", "", s)


def separar_codigo(texto: str) -> tuple[str | None, str]:
    """'3.1.4 Bosque de galeria…' → ('3.1.4', 'Bosque de galeria…'); sin código → (None, texto)."""
    m = RX_CODIGO_INICIAL.match(str(texto or ""))
    if not m:
        return None, str(texto or "").strip()
    return f"{m.group(1)}.{m.group(2)}.{m.group(3)}", m.group(4).strip()


# ---------------------------------------------------------------------------------------------
# Carga y validación

def validar_mapeo(mapeo: dict, cat: dict) -> None:
    ref = mapeo.get("catalogo") or {}
    if ref.get("identificador") != cat.get("identificador") or ref.get("sha256_contenido") != cat.get("sha256_contenido"):
        raise MapeoCorineError(
            f"la tabla de mapeo cita el catálogo {ref.get('identificador')!r} con sha256 "
            f"{ref.get('sha256_contenido')!r}, pero el catálogo cargado tiene "
            f"{cat.get('sha256_contenido')!r}: revisar y regenerar la tabla")
    clases = mapeo.get("clases")
    if not isinstance(clases, dict) or not clases:
        raise MapeoCorineError("tabla de mapeo sin clases")
    vistos: dict[str, str] = {}
    for cod, c in clases.items():
        if not RX_CODIGO.match(cod):
            raise MapeoCorineError(f"código nivel 3 no válido: {cod!r} (formato n.n.n)")
        if not c.get("nombre"):
            raise MapeoCorineError(f"clase {cod}: falta el nombre")
        if not (isinstance(c.get("decision"), str) and c["decision"].strip()):
            raise MapeoCorineError(f"clase {cod} ({c['nombre']}): falta la decisión que respalda la asignación")
        if not isinstance(c.get("confirmar_biar"), bool):
            raise MapeoCorineError(f"clase {cod}: falta la marca booleana `confirmar_biar`")
        for n in [c["nombre"]] + list(c.get("alias") or []):
            k = normalizar(n)
            if k in vistos and vistos[k] != cod:
                raise MapeoCorineError(f"nombre {n!r} repetido en las clases {vistos[k]} y {cod}")
            vistos[k] = cod
        asig = c.get("asignacion")
        if not isinstance(asig, list) or not asig:
            raise MapeoCorineError(f"clase {cod} ({c['nombre']}): sin asignación")
        filas = []
        for a in asig:
            if set(a) == {"fila"}:
                try:
                    cc.fila(cat, a["fila"])
                except cc.CatalogoCNError as e:
                    raise MapeoCorineError(f"clase {cod} ({c['nombre']}): {e}") from None
                filas.append(a["fila"])
            elif set(a) == {"equivalencia"}:
                try:
                    eq = cc.equivalencia(cat, a["equivalencia"])
                except cc.CatalogoCNError as e:
                    raise MapeoCorineError(f"clase {cod} ({c['nombre']}): {e}") from None
                if len(eq["filas"]) != 1:
                    raise MapeoCorineError(f"clase {cod}: la equivalencia {a['equivalencia']!r} debe dar una sola fila")
                filas.append(eq["filas"][0])
            else:
                raise MapeoCorineError(f"clase {cod}: componente de asignación no válido {a!r} "
                                       "(se espera {'fila': …} o {'equivalencia': …})")
        if len(set(filas)) != len(filas):
            raise MapeoCorineError(f"clase {cod} ({c['nombre']}): componentes repetidos {filas!r}")


def cargar_mapeo(ruta: Path | str = RUTA_MAPEO, cat: dict | None = None) -> dict:
    mapeo = cc._leer_json(Path(ruta), "HF_CN_MAPEO_CORINE_N3", MapeoCorineError)
    validar_mapeo(mapeo, cat if cat is not None else cc.cargar_catalogo())
    return mapeo


# ---------------------------------------------------------------------------------------------
# Identificación de la clase

def _indice_nombres(mapeo: dict) -> dict[str, str]:
    idx = {}
    for cod, c in mapeo["clases"].items():
        for n in [c["nombre"]] + list(c.get("alias") or []):
            idx[normalizar(n)] = cod
    return idx


def clase(mapeo: dict, codigo: str) -> dict:
    try:
        return mapeo["clases"][codigo]
    except KeyError:
        raise MapeoCorineError(f"clase CORINE nivel 3 sin mapear: código {codigo!r} "
                               f"(códigos mapeados: {', '.join(sorted(mapeo['clases']))})") from None


def codigo_por_nombre(mapeo: dict, nombre: str) -> str:
    cod = _indice_nombres(mapeo).get(normalizar(nombre))
    if cod is None:
        raise MapeoCorineError(f"clase CORINE nivel 3 sin mapear: {nombre!r} "
                               "(agregarla a HF_CN_MAPEO_CORINE_N3 con la decisión que la respalda)")
    return cod


def _nombre_de_la_clase(mapeo: dict, cod: str, nombre: str, origen: str) -> None:
    c = clase(mapeo, cod)
    if normalizar(nombre) not in {normalizar(n) for n in [c["nombre"]] + list(c.get("alias") or [])}:
        raise MapeoCorineError(f"{origen}: el nombre {nombre!r} no es el de la clase {cod} ({c['nombre']!r}) "
                               "ni uno de sus alias")


def codigo_amva(mapeo: dict, n3_cobert: str, observ: str | None = None) -> str:
    """Código nivel 3 de un registro de la capa AMVA 2022-2023 (N3_COBERT; OBSERV verifica)."""
    cod = codigo_por_nombre(mapeo, n3_cobert)
    if observ is not None and str(observ).strip():
        cod_obs, nombre_obs = separar_codigo(observ)
        if cod_obs is not None and cod_obs != cod:
            raise MapeoCorineError(f"AMVA: N3_COBERT {n3_cobert!r} es la clase {cod}, pero OBSERV "
                                   f"{observ!r} trae el código {cod_obs}")
        if nombre_obs:
            _nombre_de_la_clase(mapeo, cod, nombre_obs, f"AMVA OBSERV {observ!r}")
    return cod


def codigo_clc2024(mapeo: dict, nivel_3: str, codigo) -> str:
    """Código nivel 3 de un registro de IDEAM Cobertura de la Tierra 2024 (decisión 19):
    `nivel_3` ('código y nombre') y los 3 primeros dígitos de `codigo` deben coincidir."""
    cod_n3, nombre = separar_codigo(nivel_3)
    if cod_n3 is None:
        raise MapeoCorineError(f"CLC 2024: nivel_3 {nivel_3!r} no empieza con un código de nivel 3")
    dig = re.sub(r"\D", "", str(codigo if codigo is not None else ""))
    if len(dig) < 3:
        raise MapeoCorineError(f"CLC 2024: codigo {codigo!r} no tiene al menos 3 dígitos")
    cod_codigo = f"{dig[0]}.{dig[1]}.{dig[2]}"
    if cod_codigo != cod_n3:
        raise MapeoCorineError(f"CLC 2024: nivel_3 {nivel_3!r} da {cod_n3} y codigo {codigo!r} da {cod_codigo}")
    clase(mapeo, cod_n3)
    if nombre:
        _nombre_de_la_clase(mapeo, cod_n3, nombre, f"CLC 2024 nivel_3 {nivel_3!r}")
    return cod_n3


# ---------------------------------------------------------------------------------------------
# Filas, pesos y CN

def componentes(mapeo: dict, cat: dict, codigo: str, sensibilidades: tuple[str, ...] | list[str] = ()) -> list[str]:
    """Filas del catálogo de una clase, en el orden de la clase. `sensibilidades`: términos de
    equivalencia cuya fila de sensibilidad se usa en lugar de la base (p. ej. 'afloramientos rocosos')."""
    out = []
    for a in clase(mapeo, codigo)["asignacion"]:
        if "fila" in a:
            out.append(a["fila"])
            continue
        eq = cc.equivalencia(cat, a["equivalencia"])
        if a["equivalencia"] in sensibilidades:
            if not eq.get("sensibilidad"):
                raise MapeoCorineError(f"la equivalencia {a['equivalencia']!r} no tiene fila de sensibilidad")
            out.append(eq["sensibilidad"])
        else:
            out.append(eq["filas"][0])
    return out


def pesos(mapeo: dict, cat: dict, codigo: str, modo_mosaico: str = "base",
          sensibilidades: tuple[str, ...] | list[str] = ()) -> dict[str, float]:
    """Peso de cada fila del catálogo en la clase (1 salvo mosaicos; decisiones 12 y 17)."""
    try:
        return cc.pesos_mosaico(componentes(mapeo, cat, codigo, sensibilidades), modo_mosaico)
    except cc.CatalogoCNError as e:
        raise MapeoCorineError(f"clase {codigo}: {e}") from None


def cn_clase(mapeo: dict, cat: dict, codigo: str, grupo: str, modo_mosaico: str = "base",
             sensibilidades: tuple[str, ...] | list[str] = ()) -> float:
    """CN (AMC II) de una clase nivel 3 en un grupo hidrológico A-D: Σ_f w_f · CN(f, g)."""
    return sum(w * cc.cn(cat, f, grupo) for f, w in pesos(mapeo, cat, codigo, modo_mosaico, sensibilidades).items())


def cn_ponderado(mapeo: dict, cat: dict, areas: dict[str, float], grupo: str, modo_mosaico: str = "base",
                 sensibilidades: tuple[str, ...] | list[str] = ()) -> float:
    """CN = Σ Aₙ₃ · CN(n3, g) / Σ Aₙ₃ con un solo grupo hidrológico (envolvente de §4.2.4).
    `areas`: código nivel 3 → área. Sin redondeo."""
    tot = sum(areas.values())
    if tot <= 0:
        raise MapeoCorineError("áreas vacías o nulas")
    return sum(a * cn_clase(mapeo, cat, cod, grupo, modo_mosaico, sensibilidades) for cod, a in areas.items()) / tot


def ficha(mapeo: dict, cat: dict, codigo: str) -> dict:
    """Asignación de una clase con lo necesario para verificarla contra TR-55 (1986): tabla, fila,
    condición, % impermeable implícito y CN A-D de cada fila, peso y decisión."""
    c = clase(mapeo, codigo)
    filas = []
    for (f, w), a in zip(pesos(mapeo, cat, codigo).items(), c["asignacion"]):
        fi = cc.fila(cat, f)
        eq = cc.equivalencia(cat, a["equivalencia"]) if "equivalencia" in a else None
        filas.append({"fila": f, "peso": w, "via_equivalencia": a.get("equivalencia"),
                      "sensibilidad": eq.get("sensibilidad") if eq else fi.get("sensibilidad"),
                      "tabla": fi["fuente"]["tabla"], "fila_tr55": fi["fuente"]["fila"],
                      "condicion": fi["fuente"]["condicion"], "pct_impermeable": fi.get("pct_impermeable"),
                      "cn": dict(fi["cn"]), "supuesto": fi["supuesto"]})
    return {"codigo": codigo, "nombre": c["nombre"], "decision": c["decision"],
            "confirmar_biar": c["confirmar_biar"], "filas": filas}


def main(argv=None) -> int:
    try:
        cat = cc.cargar_catalogo()
        mapeo = cargar_mapeo(cat=cat)
    except (cc.CatalogoCNError, MapeoCorineError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{RUTA_MAPEO.name} v{mapeo['version']}: {len(mapeo['clases'])} clases nivel 3 · "
          f"sha256_contenido {mapeo['sha256_contenido']}")
    for cod in sorted(mapeo["clases"]):
        f = ficha(mapeo, cat, cod)
        filas = " + ".join(f"{x['fila']}×{x['peso']:.3g}" for x in f["filas"])
        marca = "  [confirmar BIAR]" if f["confirmar_biar"] else ""
        print(f"  {cod} {f['nombre'][:48]:48s} → {filas}{marca}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
