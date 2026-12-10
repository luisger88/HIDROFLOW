"""catalogo_cn.py — Catálogo CN TR-55 versionado y manifiesto de fuentes de C3 (R4-C3-1).

Criterio C3 (docs/hidrologia/R4_CRITERIOS_HIDROLOGICOS.md) y unidad C3-1 de
docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §8, con las decisiones 12 y 15-18 de §7.1.

Datos (07_TOOLBOX/datos_gobernados/):
  HF_CN_CATALOGO_TR55.json  filas TR-55 (1986) con la cita de cada valor, equivalencias de
                            coberturas sin fila propia y regla de mosaicos.
  HF_FUENTES_CN.json        fuentes de cobertura y suelo con su admisibilidad (mismo esquema
                            que la red IDF de C2: entidad, documento fuente con SHA-256, ...).

Este módulo solo lee y valida. El motor todavía NO usa este catálogo (eso es C3-5).

Reglas:
  - Fila, grupo hidrológico o término de cobertura desconocidos → CatalogoCNError (nunca un
    valor por defecto ni una fila "parecida").
  - Una fuente es admisible solo si trae entidad responsable, documento fuente con SHA-256,
    escala o resolución, año, CRS, SHA-256 de sus archivos y ningún bloqueo documental. El campo
    `admisible` del JSON debe coincidir con esa evaluación; si no, error al cargar.
  - Decisión 23 (R4-C3-3c): la admisibilidad es solo documental. El rol (principal, respaldo,
    contraste, histórica, descartada) decide el uso, no la admisibilidad; los límites de uso van
    en `condiciones`, no en `bloqueos`. Las fuentes históricas y descartadas llevan su rol como estado.
  - El contenido de cada JSON se verifica con `sha256_contenido`.

Uso:
  python -m hf_geo.catalogo_cn            valida ambos archivos e imprime un resumen
Código de salida: 0 válido · 2 inválido.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path

DIR_DATOS = Path(__file__).resolve().parent.parent / "datos_gobernados"
RUTA_CATALOGO = DIR_DATOS / "HF_CN_CATALOGO_TR55.json"
RUTA_FUENTES = DIR_DATOS / "HF_FUENTES_CN.json"

GRUPOS = ("A", "B", "C", "D")
CN_MIN, CN_MAX = 30, 98  # límites del motor (hidroEngine.js:22-23)
MODOS_MOSAICO = ("base", "primero70", "ultimo70")

ROLES = ("principal", "respaldo", "secundaria", "contraste", "historica", "descartada")
COMPONENTES = ("cobertura", "suelo")
ESTADOS = ("admisible", "admisible_con_condiciones", "pendiente", "solicitada", "no_admisible", "historica",
           "descartada")
# Estado "solicitada" (R4-C3-9): la fuente se pidió formalmente a la entidad. Exige el registro de la solicitud
# (entidad, radicado y fecha); nunca guarda credenciales de consulta (PIN, clave, token).
CAMPOS_SOLICITUD = ("entidad", "radicado", "fecha")
CAMPOS_SOLICITUD_PROHIBIDOS = ("pin", "pin_consulta", "clave", "contrasena", "token")
RX_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RX_SHA = re.compile(r"^[0-9a-f]{64}$")


class CatalogoCNError(ValueError):
    """Fila, grupo, término o estructura del catálogo CN no válidos."""


class FuentesCNError(ValueError):
    """Manifiesto de fuentes no válido o fuente no admisible."""


# ---------------------------------------------------------------------------------------------
# Comunes

def sha256_contenido(doc: dict) -> str:
    """SHA-256 del JSON canónico sin el propio campo `sha256_contenido`."""
    cuerpo = {k: v for k, v in doc.items() if k != "sha256_contenido"}
    canon = json.dumps(cuerpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _leer_json(ruta: Path, identificador: str, error) -> dict:
    ruta = Path(ruta)
    try:
        doc = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise error(f"{ruta}: no se pudo leer: {e}") from e
    if doc.get("identificador") != identificador:
        raise error(f"{ruta}: identificador {doc.get('identificador')!r}, se esperaba {identificador!r}")
    if doc.get("sha256_contenido") != sha256_contenido(doc):
        raise error(f"{ruta}: sha256_contenido no coincide con el contenido (archivo editado sin regenerar el hash)")
    return doc


# ---------------------------------------------------------------------------------------------
# Catálogo TR-55

def validar_catalogo(cat: dict) -> None:
    filas = cat.get("filas")
    if not isinstance(filas, dict) or not filas:
        raise CatalogoCNError("catálogo sin filas")
    for fid, f in filas.items():
        cn = f.get("cn")
        if not isinstance(cn, dict) or tuple(sorted(cn)) != GRUPOS:
            raise CatalogoCNError(f"fila {fid!r}: el CN debe tener exactamente los grupos A, B, C y D")
        for g, v in cn.items():
            if not isinstance(v, int) or not CN_MIN <= v <= CN_MAX:
                raise CatalogoCNError(f"fila {fid!r}, grupo {g}: CN {v!r} fuera de [{CN_MIN}, {CN_MAX}] o no entero")
        if [cn[g] for g in GRUPOS] != sorted(cn[g] for g in GRUPOS):
            raise CatalogoCNError(f"fila {fid!r}: el CN debe crecer de A a D")
        fuente = f.get("fuente") or {}
        if not all(fuente.get(k) for k in ("documento", "tabla", "fila", "condicion")):
            raise CatalogoCNError(f"fila {fid!r}: falta la cita (documento, tabla, fila y condición)")
        if not isinstance(f.get("supuesto"), bool):
            raise CatalogoCNError(f"fila {fid!r}: falta la marca booleana `supuesto`")
        just = f.get("justificacion_sin_sensibilidad")
        if just is not None and not (isinstance(just, str) and just.strip()):
            raise CatalogoCNError(f"fila {fid!r}: justificacion_sin_sensibilidad vacía")
        if f["supuesto"] and not f.get("sensibilidad") and not just:
            raise CatalogoCNError(f"fila {fid!r}: un supuesto debe declarar su fila de sensibilidad "
                                  "o, si no puede tenerla, una justificacion_sin_sensibilidad no vacía")
        sens = f.get("sensibilidad")
        if sens is not None and sens not in filas:
            raise CatalogoCNError(f"fila {fid!r}: sensibilidad {sens!r} no es una fila del catálogo")
    for termino, eq in (cat.get("equivalencias") or {}).items():
        for fid in list(eq.get("filas") or []) + ([eq["sensibilidad"]] if eq.get("sensibilidad") else []):
            if fid not in filas:
                raise CatalogoCNError(f"equivalencia {termino!r}: fila {fid!r} no existe en el catálogo")
        if not eq.get("filas") or not eq.get("decision"):
            raise CatalogoCNError(f"equivalencia {termino!r}: faltan filas o la decisión que la respalda")


def cargar_catalogo(ruta: Path | str = RUTA_CATALOGO) -> dict:
    cat = _leer_json(Path(ruta), "HF_CN_CATALOGO_TR55", CatalogoCNError)
    validar_catalogo(cat)
    return cat


def fila(cat: dict, fila_id: str) -> dict:
    try:
        return cat["filas"][fila_id]
    except KeyError:
        raise CatalogoCNError(
            f"fila de cobertura sin mapear en el catálogo CN: {fila_id!r} "
            f"(filas válidas: {', '.join(sorted(cat['filas']))})") from None


def cn(cat: dict, fila_id: str, grupo: str) -> int:
    """CN (AMC II) de una fila del catálogo para un grupo hidrológico A-D. Sin valor por defecto."""
    f = fila(cat, fila_id)
    if grupo not in GRUPOS:
        raise CatalogoCNError(f"grupo hidrológico de suelo sin mapear: {grupo!r} (válidos: A, B, C, D; "
                              "los duales A/D, B/D y C/D se resuelven a D antes, decisión 1)")
    return f["cn"][grupo]


def equivalencia(cat: dict, termino: str) -> dict:
    """Filas de una cobertura sin fila propia en TR-55 (decisiones 12, 16 y 18)."""
    try:
        return cat["equivalencias"][termino]
    except KeyError:
        raise CatalogoCNError(
            f"cobertura sin fila ni equivalencia en el catálogo CN: {termino!r} "
            f"(equivalencias válidas: {', '.join(sorted(cat['equivalencias']))})") from None


def pesos_mosaico(componentes: list[str] | tuple[str, ...], modo: str = "base") -> dict[str, float]:
    """Pesos de las filas de un mosaico (decisiones 12 y 17).
    base: partes iguales (½ o ⅓). primero70 / ultimo70: 70 % a ese componente y el resto repartido."""
    comp = list(componentes)
    if not comp or len(set(comp)) != len(comp):
        raise CatalogoCNError(f"mosaico con componentes vacíos o repetidos: {comp!r}")
    if modo not in MODOS_MOSAICO:
        raise CatalogoCNError(f"modo de mosaico desconocido: {modo!r} (válidos: {', '.join(MODOS_MOSAICO)})")
    n = len(comp)
    if n == 1:
        return {comp[0]: 1.0}
    if modo == "base":
        return {c: 1.0 / n for c in comp}
    i = 0 if modo == "primero70" else n - 1
    return {c: (0.7 if j == i else 0.3 / (n - 1)) for j, c in enumerate(comp)}


# ---------------------------------------------------------------------------------------------
# Manifiesto de fuentes

REQUISITOS = {
    "entidad": "entidad responsable",
    "documento_fuente": "documento fuente identificado por SHA-256",
    "escala_o_resolucion": "escala o resolución",
    "anio": "año",
    "crs": "CRS",
    "archivos": "SHA-256 de cada archivo",
}


def _sha_ok(x) -> bool:
    return isinstance(x, str) and bool(RX_SHA.match(x))


def evaluar_fuente(f: dict) -> list[str]:
    """Motivos documentales por los que una fuente NO es admisible (lista vacía = admisible).
    El rol no cuenta (decisión 23): decide el uso, no la admisibilidad."""
    motivos = []
    for k, etiqueta in REQUISITOS.items():
        v = f.get(k)
        if k == "documento_fuente":
            ok = isinstance(v, dict) and bool(v.get("archivo")) and _sha_ok(v.get("sha256"))
        elif k == "archivos":
            ok = (isinstance(v, list) and bool(v) and all(_sha_ok(a.get("sha256")) and a.get("archivo") for a in v))
            m = f.get("manifiesto")
            ok = ok or (isinstance(m, dict) and _sha_ok(m.get("sha256")) and bool(m.get("archivo")))
        else:
            ok = bool(v)
        if not ok:
            motivos.append(f"falta {etiqueta}")
    motivos += [f"bloqueo: {b}" for b in (f.get("bloqueos") or [])]
    return motivos


def validar_fuentes(doc: dict) -> None:
    fuentes = doc.get("fuentes")
    if not isinstance(fuentes, list) or not fuentes:
        raise FuentesCNError("manifiesto sin fuentes")
    ids = [f.get("id") for f in fuentes]
    if len(set(ids)) != len(ids) or not all(ids):
        raise FuentesCNError(f"ids de fuente vacíos o repetidos: {ids!r}")
    for f in fuentes:
        fid = f["id"]
        if f.get("componente") not in COMPONENTES:
            raise FuentesCNError(f"fuente {fid!r}: componente {f.get('componente')!r} no válido {COMPONENTES}")
        if f.get("rol") not in ROLES:
            raise FuentesCNError(f"fuente {fid!r}: rol {f.get('rol')!r} no válido {ROLES}")
        if f.get("estado") not in ESTADOS:
            raise FuentesCNError(f"fuente {fid!r}: estado {f.get('estado')!r} no válido {ESTADOS}")
        motivos = evaluar_fuente(f)
        if f.get("admisible") is not (not motivos):
            raise FuentesCNError(
                f"fuente {fid!r}: declara admisible={f.get('admisible')!r} y la evaluación da "
                f"{not motivos} ({'; '.join(motivos) or 'sin motivos'})")
        if sorted(f.get("motivos_no_admisible") or []) != sorted(motivos):
            raise FuentesCNError(f"fuente {fid!r}: motivos_no_admisible no coincide con la evaluación: {motivos!r}")
        if f["rol"] in ("historica", "descartada"):
            # Decisión 23: el rol decide el uso; el estado de estas fuentes es su rol.
            if f["estado"] != f["rol"]:
                raise FuentesCNError(f"fuente {fid!r}: rol {f['rol']!r} con estado {f['estado']!r} "
                                     "(el estado de una fuente histórica o descartada es su rol)")
            continue
        sol = f.get("solicitud")
        if f["estado"] == "solicitada" or sol is not None:
            if not isinstance(sol, dict) or not all(isinstance(sol.get(k), str) and sol[k].strip()
                                                    for k in CAMPOS_SOLICITUD):
                raise FuentesCNError(f"fuente {fid!r}: estado 'solicitada' exige solicitud con {CAMPOS_SOLICITUD}")
            if not RX_FECHA.match(sol["fecha"]):
                raise FuentesCNError(f"fuente {fid!r}: solicitud.fecha {sol['fecha']!r} no es AAAA-MM-DD")
            prohibidos = [k for k in sol if k.lower() in CAMPOS_SOLICITUD_PROHIBIDOS]
            if prohibidos:
                raise FuentesCNError(f"fuente {fid!r}: la solicitud no registra credenciales de consulta {prohibidos}")
            if f["estado"] != "solicitada" and not f["admisible"]:
                raise FuentesCNError(f"fuente {fid!r}: tiene solicitud registrada y estado {f['estado']!r} "
                                     "(debe ser 'solicitada' hasta que la fuente sea admisible)")
        if f["admisible"] and f["estado"] not in ("admisible", "admisible_con_condiciones"):
            raise FuentesCNError(f"fuente {fid!r}: admisible con estado {f['estado']!r}")
        if not f["admisible"] and f["estado"] in ("admisible", "admisible_con_condiciones"):
            raise FuentesCNError(f"fuente {fid!r}: estado {f['estado']!r} pero no es admisible")
    for comp in COMPONENTES:
        principales = [f["id"] for f in fuentes if f["componente"] == comp and f["rol"] == "principal"]
        if len(principales) != 1:
            raise FuentesCNError(f"{comp}: debe haber exactamente una fuente principal, hay {principales!r}")


def cargar_fuentes(ruta: Path | str = RUTA_FUENTES) -> dict:
    doc = _leer_json(Path(ruta), "HF_FUENTES_CN", FuentesCNError)
    validar_fuentes(doc)
    return doc


def fuente(doc: dict, fuente_id: str) -> dict:
    for f in doc["fuentes"]:
        if f["id"] == fuente_id:
            return f
    raise FuentesCNError(f"fuente sin registrar en el manifiesto: {fuente_id!r}")


def exigir_admisible(doc: dict, fuente_id: str) -> dict:
    """Devuelve la fuente si es admisible; si no, error con los motivos (para C3-3/C3-4)."""
    f = fuente(doc, fuente_id)
    if not f["admisible"]:
        raise FuentesCNError(f"fuente {fuente_id!r} ({f['rol']}, {f['estado']}) no admisible: "
                             + "; ".join(f["motivos_no_admisible"]))
    return f


def con_hash(doc: dict) -> dict:
    """Copia del documento con `sha256_contenido` recalculado (para regenerar tras una edición)."""
    d = copy.deepcopy(doc)
    d["sha256_contenido"] = sha256_contenido(d)
    return d


def main(argv=None) -> int:
    try:
        cat = cargar_catalogo()
        doc = cargar_fuentes()
    except (CatalogoCNError, FuentesCNError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"{RUTA_CATALOGO.name} v{cat['version']}: {len(cat['filas'])} filas, "
          f"{len(cat['equivalencias'])} equivalencias · sha256_contenido {cat['sha256_contenido']}")
    print(f"{RUTA_FUENTES.name} v{doc['version']}: sha256_contenido {doc['sha256_contenido']}")
    for f in doc["fuentes"]:
        print(f"  {f['componente']:9s} {f['rol']:10s} {f['estado']:25s} admisible={str(f['admisible']):5s} {f['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
