"""hsg_ucs.py — Tabla versionada UCS → grupo hidrológico de suelo (HSG) del POMCA Aburrá (R4-C3-3).

Unidad C3-3 de docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §8, con la regla NRCS NEH-630 cap. 7 de §4.2.2
y las decisiones 1-4, 6, 10, 11, 13 y 15 de §7.1; revisión C3-3c con las decisiones 22 y 24 (evidencia de
perfiles DISTINTOS en las dos direcciones y unidades del POMCA que faltaban); revisión C3-3d con las
decisiones 26-30 (evidencia mixta, regla 7d, solo con perfiles de subida y de bajada, y precedencia de los
perfiles sobre los componentes cuando la evidencia contradice la descripción).

Datos: 07_TOOLBOX/datos_gobernados/HF_HSG_UCS.json (con `sha256_contenido`, mismo patrón que el
catálogo de C3-1). Cada unidad lleva su grupo, la regla aplicada, las decisiones que la respaldan,
los atributos citados del campo de origen (RES_TAX_UC, CARACT_SUE) y la marca `dudoso` con sus
grupos de sensibilidad.

Este módulo solo lee, valida y resuelve. No hace geometría (ver producir_hsg.py) y el motor todavía
NO lo usa (eso es C3-5).

Reglas:
  - Unidad sin HSG en la tabla → HSGUCSError que nombra la unidad (nunca un grupo por defecto).
  - CL_HIDROL del POMCA no se lee (decisión 6).
  - Polígono ZU con atributos de suelo → error. Polígono sin unidad y sin ZU → error.
  - Atributos del polígono distintos de los que respaldan la asignación → error.
  - Grupos duales A/D, B/D y C/D → D (decisión 1).
  - POMCA sin PORCENTAJE: componente dominante (primer taxón de RES_TAX_UC) con advertencia (decisión 11).
  - Evidencia de perfiles (decisión 22), solo con perfiles DISTINTOS de PuntoMuestreoSuelo: sube a B (regla 7b)
    con 2 o más, todos de drenaje moderado a excesivo (decisión 26: de moderadamente bien a excesivamente
    drenado) y profundidad efectiva ≥ 75 cm; baja a D (regla 7c) con 2 o más, todos con < 50 cm o drenaje pobre.
    Evidencia mixta (regla 7d, decisión 27), con 2 o más: si la fracción de bajada está en [1/3, 2/3) → C con
    sensibilidad B y D; en [2/3, 1) → D con sensibilidad C; solo si hay al menos un perfil de subida y uno de
    bajada (decisión 30: si ninguno sube, la evidencia no contradice la descripción). La tabla guarda los perfiles de cada unidad y el
    validador recalcula la evidencia: si no coincide con la declarada o con el grupo asignado → error.
  - Precedencia (decisión 29): evidencia de perfiles > asignación por componente > descripción de la UCS,
    cuando la evidencia contradice la descripción (decisión 30).

Uso:
  python -m hf_geo.hsg_ucs            valida la tabla e imprime un resumen
Código de salida: 0 válido · 2 inválido.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from hf_geo import catalogo_cn as cc

RUTA_TABLA = cc.DIR_DATOS / "HF_HSG_UCS.json"
GRUPOS = cc.GRUPOS
ZU = "ZU"
CLAVE_DUDOSOS = "dudosos"


class HSGUCSError(ValueError):
    """Unidad de suelo sin HSG, atributos inconsistentes o tabla UCS → HSG no válida."""


# ---------------------------------------------------------------------------------------------
# Carga y validación

def _grupos_ok(x) -> bool:
    return isinstance(x, list) and all(g in GRUPOS for g in x) and len(set(x)) == len(x)


# ---------------------------------------------------------------------------------------------
# Evidencia de perfiles distintos (decisión 22)

# Clases de drenaje natural del POMCA (Dom_DreSuelo) por su código entre paréntesis.
# "Bien drenado" (decisión 26) = de moderadamente bien drenado (M) a excesivamente drenado (E).
DRENAJE_MOD_A_EXC = {"E", "mE", "B", "M"}    # excesivo, moderadamente excesivo, bien drenado, moderado
DRENAJE_POBRE = {"Pa", "mP", "MP", "P"}      # pantanoso, muy pobre (el dominio lo escribe 'mP'), pobre
# Regla 7d (decisión 27): fracción de perfiles distintos que cumplen la bajada, con 2 o más perfiles.
#   1/3 ≤ f < 2/3 → C (sensibilidad B y D) · 2/3 ≤ f < 1 → D (sensibilidad C) · f = 1 → regla 7c.
#   Solo con al menos un perfil de subida y uno de bajada (decisión 30).
SENS_7D = {"C": ["B", "D"], "D": ["C"]}
REGLAS_PERFILES = ("7b", "7c", "7d")
RX_COD_DRENAJE = re.compile(r"\(([A-Za-z]+)\)\s*$")
RX_PROF = re.compile(r"(<|>)?\s*(\d+)\s*(?:-\s*(\d+))?\s*cm", re.I)


def _codigo_drenaje(txt: str) -> str:
    m = RX_COD_DRENAJE.search(str(txt or "").strip())
    if not m:
        raise HSGUCSError(f"perfil: drenaje {txt!r} sin código de clase entre paréntesis (Dom_DreSuelo)")
    return m.group(1)


def _rango_profundidad(txt: str) -> tuple[float, float]:
    """'Mod. profunda, 75-100 cm' → (75, 100); 'Muy superficial, <25cm' → (0, 25); '> 150 cm' → (150, inf)."""
    m = RX_PROF.search(str(txt or ""))
    if not m:
        raise HSGUCSError(f"perfil: profundidad efectiva {txt!r} sin rango en cm (Dom_ProfEfec)")
    signo, a, b = m.group(1), float(m.group(2)), m.group(3)
    if signo == "<":
        return 0.0, a
    if signo == ">":
        return a, float("inf")
    return a, float(b) if b else a


def bajada_mixta(n: int, n_bajada: int, n_subida: int) -> str | None:
    """Regla 7d (decisión 27), solo con 2 o más perfiles distintos y sin que cumplan todos (eso es la 7c).
    Decisión 30: solo si la evidencia es mixta de verdad, con al menos un perfil de subida y uno de bajada; si
    ningún perfil cumple la subida, la evidencia no contradice la descripción y rige la regla por descripción.
    Fracción f = n_bajada / n: 1/3 ≤ f < 2/3 → 'C'; 2/3 ≤ f < 1 → 'D'; si no, None. Aritmética entera."""
    if n < 2 or n_subida < 1 or n_bajada < 1 or n_bajada >= n or 3 * n_bajada < n:
        return None
    return "D" if 3 * n_bajada >= 2 * n else "C"


def evidencia_perfiles(perfiles: list[dict]) -> dict:
    """Decisiones 22 y 27 con perfiles DISTINTOS (la tabla ya los trae deduplicados; un id repetido → error).
    n_subida: perfiles con drenaje moderado a excesivo (decisión 26) y profundidad efectiva ≥ 75 cm.
    n_bajada: perfiles con profundidad efectiva < 50 cm o drenaje pobre.
    sube_B: 2 o más, todos de subida (regla 7b). baja_D: 2 o más, todos de bajada (regla 7c).
    bajada_mixta: grupo de la regla 7d ('C', 'D') o None."""
    ids = [p.get("id") for p in perfiles]
    if not all(ids) or len(set(ids)) != len(ids):
        raise HSGUCSError(f"perfiles con id vacío o repetido: {ids!r} (solo cuentan perfiles distintos, decisión 22)")
    bien, mal = [], []
    for p in perfiles:
        cod = _codigo_drenaje(p.get("drenaje"))
        lo, hi = _rango_profundidad(p.get("profundidad"))
        bien.append(cod in DRENAJE_MOD_A_EXC and lo >= 75)
        mal.append(hi <= 50 or cod in DRENAJE_POBRE)
    n = len(perfiles)
    return {"n": n, "n_subida": sum(bien), "n_bajada": sum(mal),
            "sube_B": n >= 2 and all(bien), "baja_D": n >= 2 and all(mal),
            "bajada_mixta": bajada_mixta(n, sum(mal), sum(bien))}


def grupo_por_perfiles(x: dict) -> str | None:
    """Grupo que decide la evidencia de perfiles distintos (reglas 7b, 7c y 7d) o None si no decide.
    Precedencia (decisión 29): evidencia de perfiles > asignación por componente > descripción de la UCS, cuando
    la evidencia la contradice (decisión 30: una 7d sin perfiles de subida no decide)."""
    pe = x.get("perfiles_distintos") or {}
    if pe.get("sube_B"):
        return "B"
    if pe.get("baja_D"):
        return "D"
    return pe.get("bajada_mixta")


CLAVES_EVIDENCIA = ("n", "n_subida", "n_bajada", "sube_B", "baja_D", "bajada_mixta")


def _validar_perfiles(uni: str, x: dict) -> None:
    pe = x.get("perfiles_distintos")
    if not isinstance(pe, dict) or not isinstance(pe.get("lista"), list):
        raise HSGUCSError(f"unidad {uni!r}: faltan perfiles_distintos (lista deduplicada, decisión 22)")
    ev = evidencia_perfiles(pe["lista"])
    decl = {k: pe.get(k) for k in CLAVES_EVIDENCIA}
    if decl != ev:
        raise HSGUCSError(f"unidad {uni!r}: evidencia de perfiles declarada {decl} distinta de la calculada {ev}")
    if ev["sube_B"] and x["grupo"] != "B":
        raise HSGUCSError(f"unidad {uni!r}: cumple la regla 7b (perfiles distintos) y su grupo es {x['grupo']}, no B")
    if ev["baja_D"] and x["grupo"] != "D":
        raise HSGUCSError(f"unidad {uni!r}: cumple la regla 7c (perfiles distintos) y su grupo es {x['grupo']}, no D")
    g7d = ev["bajada_mixta"]
    if g7d:
        f = f"{ev['n_bajada']} de {ev['n']}"
        if x["grupo"] != g7d or x["regla"] != "7d":
            raise HSGUCSError(f"unidad {uni!r}: cumple la regla 7d ({f} perfiles distintos de bajada) → {g7d} con "
                              f"regla 7d; la tabla dice {x['grupo']} con regla {x['regla']} (decisión 27)")
        if not set(SENS_7D[g7d]) <= set(x["sensibilidad"]):
            raise HSGUCSError(f"unidad {uni!r}: la regla 7d ({f}) exige sensibilidad {', '.join(SENS_7D[g7d])} "
                              "(decisión 27)")
    if x["regla"] == "7b" and not ev["sube_B"]:
        raise HSGUCSError(f"unidad {uni!r}: regla 7b sin 2 o más perfiles distintos que la cumplan")
    if x["regla"] == "7c" and not ev["baja_D"]:
        raise HSGUCSError(f"unidad {uni!r}: regla 7c sin 2 o más perfiles distintos que la cumplan")
    if x["regla"] == "7d" and not g7d:
        if ev["n"] >= 2 and ev["n_bajada"] and not ev["n_subida"]:
            raise HSGUCSError(f"unidad {uni!r}: regla 7d sin ningún perfil distinto de subida (bajada "
                              f"{ev['n_bajada']} de {ev['n']}, subida 0): la evidencia no contradice la descripción "
                              "y rige la regla por descripción o componente (decisión 30)")
        raise HSGUCSError(f"unidad {uni!r}: regla 7d sin 2 o más perfiles distintos con fracción de bajada "
                          "entre 1/3 y 1 (decisión 27)")


def validar_tabla(tabla: dict) -> None:
    reglas = tabla.get("reglas") or {}
    fs = tabla.get("fuente_suelo") or {}
    if not fs.get("id") or not fs.get("campo_unidad"):
        raise HSGUCSError("tabla HSG sin fuente_suelo (id y campo_unidad)")
    if "CL_HIDROL" not in (fs.get("campos_no_leidos") or {}):
        raise HSGUCSError("la tabla HSG debe declarar CL_HIDROL como campo no leído (decisión 6)")
    zu = tabla.get("zona_urbana") or {}
    unidades = tabla.get("unidades")
    if not isinstance(unidades, dict) or not unidades:
        raise HSGUCSError("tabla HSG sin unidades")
    for uni, x in [(ZU, zu)] + list(unidades.items()):
        if x.get("grupo") not in GRUPOS:
            raise HSGUCSError(f"unidad {uni!r}: grupo {x.get('grupo')!r} no válido (A, B, C o D; duales → D)")
        if x.get("regla") not in reglas:
            raise HSGUCSError(f"unidad {uni!r}: regla {x.get('regla')!r} no es una regla de la tabla")
        dec = x.get("decisiones")
        if not isinstance(dec, list) or not dec or not all(isinstance(d, str) and d for d in dec):
            raise HSGUCSError(f"unidad {uni!r}: falta la lista de decisiones que la respaldan")
        if not _grupos_ok(x.get("sensibilidad")) or x["grupo"] in x["sensibilidad"]:
            raise HSGUCSError(f"unidad {uni!r}: sensibilidad {x.get('sensibilidad')!r} no válida "
                              "(grupos A-D distintos del grupo asignado)")
    for uni, x in unidades.items():
        if uni == ZU:
            raise HSGUCSError("ZU va en zona_urbana, no en unidades")
        if not isinstance(x.get("dudoso"), bool):
            raise HSGUCSError(f"unidad {uni!r}: falta la marca booleana `dudoso`")
        if x["dudoso"] and not ({"B", "D"} - {x["grupo"]}) <= set(x["sensibilidad"]):
            raise HSGUCSError(f"unidad {uni!r}: un caso dudoso debe reportar sensibilidad B y D (decisión 10)")
        if x["dudoso"] and not x["sensibilidad"]:
            raise HSGUCSError(f"unidad {uni!r}: dudosa sin grupos de sensibilidad")
        at = x.get("atributos") or {}
        for k in ("taxonomia", "descripcion"):
            if not (at.get(k) or {}).get("campo") or not isinstance(at[k].get("valor"), str):
                raise HSGUCSError(f"unidad {uni!r}: falta el atributo citado {k} (campo y valor)")
        _validar_perfiles(uni, x)
    for eid, e in (tabla.get("escenarios") or {}).items():
        cambios = e.get("cambios")
        if not isinstance(cambios, dict) or not cambios or not e.get("decision"):
            raise HSGUCSError(f"escenario {eid!r}: faltan cambios o la decisión")
        for uni, g in cambios.items():
            if g not in GRUPOS:
                raise HSGUCSError(f"escenario {eid!r}: grupo {g!r} no válido")
            if uni not in unidades and uni not in (ZU, CLAVE_DUDOSOS):
                raise HSGUCSError(f"escenario {eid!r}: unidad {uni!r} no está en la tabla")


def cargar_tabla(ruta: Path | str = RUTA_TABLA) -> dict:
    tabla = cc._leer_json(Path(ruta), "HF_HSG_UCS", HSGUCSError)
    validar_tabla(tabla)
    return tabla


# ---------------------------------------------------------------------------------------------
# Taxonomía y componentes (decisiones 1, 11, 13 y 15)

GRAN_GRUPO = re.compile(r"(epts|ands|ents|ists?|ults|ox|alfs|olls|erts|ids)$")
CORRECCIONES = {"tipic": "typic", "tipiz": "typic", "hidric": "hydric"}


def taxones(texto: str) -> list[str]:
    """'humic  dystrudepts oxic dystrudepts' → ['humic dystrudepts', 'oxic dystrudepts']: un taxón
    termina en la palabra con sufijo de gran grupo. Corrige 'tipic'/'tipiz' → 'typic', 'hidric' → 'hydric'."""
    out, cur = [], []
    for w in str(texto or "").replace(",", " ").lower().split():
        cur.append(CORRECCIONES.get(w, w))
        if GRAN_GRUPO.search(cur[-1]):
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def grupo_componente(taxon: str, defecto: str) -> str:
    """HSG de un componente taxonómico en una UCS cuyo grupo por defecto es `defecto`.
    D: contacto lítico, orgánicos, afloramientos, plácico (Placudands, decisión 15), gran grupo
       ácuico (Aqu-, decisión 1). C como mínimo: subgrupos ácuicos. Resto: el grupo por defecto.
    El aluminio no es capa restrictiva (decisión 13): no aparece en esta regla."""
    if defecto not in GRUPOS:
        raise HSGUCSError(f"grupo por defecto no válido: {defecto!r}")
    t = str(taxon or "").strip().lower()
    if not t:
        return defecto
    ultimo = t.split()[-1]
    if (t.startswith("lithic") or re.search(r"(saprist|fibrist|hemist)s?$", t) or "afloramiento" in t
            or t.endswith("placudands") or re.search(r"\b\w*aqu(epts|ents|ults|alfs|olls|ands|ox)\b", ultimo)):
        return "D"
    if re.match(r"(aquic|fluvaquentic|aquentic|oxyaquic)\b", t):
        return max(defecto, "C")
    return defecto


# ---------------------------------------------------------------------------------------------
# Unidad de un polígono y distribución de grupos

def _txt(x) -> str:
    return "" if x is None else str(x).strip()


def unidad_de_poligono(tabla: dict, simb_u_car, observ, res_tax_uc) -> str:
    """Unidad de un polígono del POMCA: 'ZU' (SIMB_U_CAR = ZU, sin atributos de suelo) u OBSERV."""
    fs = tabla["fuente_suelo"]
    if _txt(simb_u_car) == fs.get("valor_zona_urbana", ZU):
        if _txt(observ) or _txt(res_tax_uc):
            raise HSGUCSError(f"POMCA: polígono ZU con atributos de suelo (OBSERV {_txt(observ)!r}, "
                              f"RES_TAX_UC {_txt(res_tax_uc)!r})")
        return ZU
    uni = _txt(observ)
    if not uni:
        raise HSGUCSError(f"POMCA: polígono sin unidad (OBSERV vacío) y sin SIMB_U_CAR = ZU "
                          f"(SIMB_U_CAR {_txt(simb_u_car)!r})")
    return uni


def ficha_unidad(tabla: dict, uni: str) -> dict:
    if uni == ZU:
        return tabla["zona_urbana"]
    try:
        return tabla["unidades"][uni]
    except KeyError:
        raise HSGUCSError(
            f"unidad de suelo sin HSG en la tabla HF_HSG_UCS: {uni!r} "
            f"(unidades asignadas: {', '.join(sorted(tabla['unidades']))}; agregarla con la regla "
            "de §4.2.2 y la decisión de Ingeniería BIAR que la respalde)") from None


def verificar_atributos(tabla: dict, uni: str, res_tax_uc, caract_sue) -> None:
    """Los atributos del polígono deben ser los que respaldan la asignación de la tabla."""
    if uni == ZU:
        return
    at = ficha_unidad(tabla, uni)["atributos"]
    for k, v in (("taxonomia", res_tax_uc), ("descripcion", caract_sue)):
        esperado = at[k]["valor"]
        if _txt(v) != esperado.strip():
            raise HSGUCSError(f"unidad {uni!r}: {at[k]['campo']} = {_txt(v)!r} no es el valor que respalda "
                              f"la asignación ({esperado!r}): revisar la tabla HF_HSG_UCS")


def grupo_por_defecto(tabla: dict, uni: str, escenario: dict | None = None) -> str:
    """Grupo por defecto de la unidad en un escenario de sensibilidad (cambios de la tabla)."""
    x = ficha_unidad(tabla, uni)
    cambios = escenario or {}
    if uni in cambios:
        return cambios[uni]
    if uni != ZU and x.get("dudoso") and CLAVE_DUDOSOS in cambios:
        return cambios[CLAVE_DUDOSOS]
    return x["grupo"]


def distribucion(tabla: dict, uni: str, res_tax_uc, escenario: dict | None = None) -> tuple[dict[str, float], str | None]:
    """Distribución de grupos de suelo de la unidad ({grupo: fracción}) y la advertencia de componente
    dominante (decisión 11; el POMCA no trae PORCENTAJE). ZU → un solo grupo, sin advertencia.
    Si el grupo lo decide la evidencia de perfiles distintos (reglas 7b, 7c y 7d), esa evidencia prevalece
    sobre la regla de componentes (decisión 29) y la advertencia lo dice cuando el componente diría otro grupo."""
    defecto = grupo_por_defecto(tabla, uni, escenario)
    if uni == ZU:
        return {defecto: 1.0}, None
    tax = taxones(res_tax_uc)
    dom = tax[0] if tax else ""
    g = grupo_componente(dom, defecto)
    msg = f"POMCA {uni}: sin PORCENTAJE; componente dominante '{dom}' → {g}"
    if g != defecto and grupo_por_perfiles(ficha_unidad(tabla, uni)):
        return {defecto: 1.0}, msg + f"; prevalece la evidencia de perfiles distintos → {defecto} (decisión 29)"
    return {g: 1.0}, msg


def escenario(tabla: dict, eid: str) -> dict:
    try:
        return tabla["escenarios"][eid]["cambios"]
    except KeyError:
        raise HSGUCSError(f"escenario de sensibilidad desconocido: {eid!r} "
                          f"(válidos: {', '.join(sorted(tabla['escenarios']))})") from None


def main(argv=None) -> int:
    try:
        tabla = cargar_tabla()
    except HSGUCSError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{RUTA_TABLA.name} v{tabla['version']}: {len(tabla['unidades'])} unidades + ZU · "
          f"sha256_contenido {tabla['sha256_contenido']}")
    zu = tabla["zona_urbana"]
    print(f"  ZU   {zu['grupo']}  regla {zu['regla']:3s} decisiones {','.join(zu['decisiones'])}  "
          f"sensibilidad {','.join(zu['sensibilidad'])}")
    for uni, x in sorted(tabla["unidades"].items()):
        marca = "  [dudoso]" if x["dudoso"] else ""
        pe = x["perfiles_distintos"]
        ev = ("sube a B" if pe["sube_B"] else "baja a D" if pe["baja_D"]
              else f"mixta → {pe['bajada_mixta']}" if pe["bajada_mixta"] else "sin evidencia")
        print(f"  {uni:4s} {x['grupo']}  regla {x['regla']:3s} decisiones {','.join(x['decisiones']):11s} "
              f"sensibilidad {','.join(x['sensibilidad']) or '—':4s} perfiles distintos {pe['n']} "
              f"(bajada {pe['n_bajada']}/{pe['n']}, subida {pe['n_subida']}/{pe['n']}: {ev}){marca}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
