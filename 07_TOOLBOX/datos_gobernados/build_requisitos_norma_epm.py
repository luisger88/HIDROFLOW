"""build_requisitos_norma_epm.py — escribe HF_REQUISITOS_NORMA_EPM.json (R4-NM-1) con su sha256_contenido.

Requisitos de la norma EPM GD-AS002 "Normas de Diseño de Sistemas de Alcantarillado" sobre el caudal de diseño
pluvial: métodos y rango de aplicación, períodos de retorno, IDF, tiempo de concentración, coeficientes de escorrentía
y CN, factores de seguridad y cuencas rurales o naturales. Solo lectura de la norma: este dato no cambia el motor.

Identidad del documento: el SHA-256 del PDF (verificado contra MANIFIESTO_SHA256.csv de su carpeta). El nombre del
archivo dice "RevB"; el cuadro "Control de cambios" de la portada (página 1 del PDF) da como última fila la Versión 2,
Revisión 0 (2025-02-14, "Actualización Anexo 6.1 y capítulo 8.6"). Manda el SHA-256, no el nombre.

Reglas del contenido:
  - Cada requisito cita numeral y página (del PDF y la impresa en el encabezado) o, si la norma no lo establece,
    numeral = pagina_pdf = pagina_impresa = "no_establecido" y cita_textual = null. Nada se supone.
  - cita_textual: menos de 15 palabras, copiadas del PDF; el resto del requisito va parafraseado.
  - Unidades enteras, como en los demás datos gobernados: coeficientes en milésimas, períodos de retorno no enteros
    en centésimas de año, áreas en hectáreas (centésimas cuando no son enteras). Las ecuaciones van como texto,
    transcritas de la imagen de la página (el texto extraído del PDF las desordena).

Dominio: cada requisito lleva uno de alcantarillado_urbano, canal, cuenca_natural o general (DOMINIO_REQUISITO).
Cotejo de CN (R37): la tabla A.6-2 se compara celda por celda con HF_CN_CATALOGO_TR55 en las filas que usa el mapeo
HF_CN_MAPEO_CORINE_N3; ambos se leen del repo con su sha256_contenido verificado. Si cambian, este dato se regenera.

Verificación contra el PDF (al escribir, obligatoria; con --comprobar, si el PDF está disponible):
  SHA-256 del PDF contra el manifiesto y contra el valor sellado; cada cita_textual está en su página; el encabezado
  impreso de la página es el registrado; el numeral aparece en esa página o en una de las tres anteriores.

Uso (desde 07_TOOLBOX):
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python datos_gobernados/build_requisitos_norma_epm.py [--salida X.json] [--comprobar] [--pdf-dir DIR]
--comprobar no escribe: compara el documento construido con el archivo del repo. Código de salida: 0 bien · 1 distinto
o cita no verificada · 2 error de entrada (PDF ausente al escribir, SHA-256 distinto).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLBOX = HERE.parent
sys.path.insert(0, str(TOOLBOX))

from hf_geo import catalogo_cn as cc  # noqa: E402

ID = "HF_REQUISITOS_NORMA_EPM"
RUTA = HERE / f"{ID}.json"
SUBDIR_FUENTE = "NORMAS_EPM"
ARCHIVO_PDF = "GD-AS002-NormaDisenoAlcantarillado_RevB.pdf"
SHA256_PDF = "f2d6f9e3428015ebc3b39b4181fcb2bcfbcc9c06edc34d051329389cac30147f"
BYTES_PDF = 3316415
PAGINAS_PDF = 204
NE = "no_establecido"
MAX_PALABRAS_CITA = 14  # "menos de 15 palabras"
RUTA_CATALOGO_CN = HERE / "HF_CN_CATALOGO_TR55.json"
RUTA_MAPEO_CN = HERE / "HF_CN_MAPEO_CORINE_N3.json"

DOMINIOS = {
    "alcantarillado_urbano": "redes de alcantarillado: Racional (A < 80 ha), Tc = tiempo de entrada + tiempo de recorrido, "
                             "C de la tabla 6-3 y tramos de la tabla 6-1",
    "canal": "canales de drenaje: numeral 8.7 y filas de la tabla 6-1 para más de 1000 ha",
    "cuenca_natural": "métodos para áreas donde no aplica el Racional (6.4, 6.5 y Anexo 6.2) y lo que la norma no trata "
                      "de cuencas naturales o rurales: es el dominio del motor",
    "general": "aplica a cualquier dominio (IDF, período de retorno general, áreas de drenaje, factores, alcance)",
}

# Dominio de cada requisito (decisión de ingeniería de R4-NM-1, previa al commit).
DOMINIO_REQUISITO = {
    "R01": "general", "R02": "general", "R03": "alcantarillado_urbano", "R04": "alcantarillado_urbano",
    "R05": "alcantarillado_urbano", "R06": "cuenca_natural", "R07": "cuenca_natural", "R08": "cuenca_natural",
    "R09": "cuenca_natural", "R10": "cuenca_natural", "R11": "cuenca_natural", "R12": "cuenca_natural",
    "R13": "general", "R14": "cuenca_natural", "R15": "general", "R16": "alcantarillado_urbano", "R17": "canal",
    "R18": "general", "R19": "alcantarillado_urbano", "R20": "general", "R21": "general", "R22": "general",
    "R23": "alcantarillado_urbano", "R24": "cuenca_natural", "R25": "alcantarillado_urbano",
    "R26": "alcantarillado_urbano", "R27": "alcantarillado_urbano", "R28": "alcantarillado_urbano",
    "R29": "alcantarillado_urbano", "R30": "alcantarillado_urbano", "R31": "alcantarillado_urbano",
    "R32": "cuenca_natural", "R33": "alcantarillado_urbano", "R34": "alcantarillado_urbano",
    "R35": "alcantarillado_urbano", "R36": "cuenca_natural", "R37": "cuenca_natural", "R38": "cuenca_natural",
    "R39": "cuenca_natural", "R40": "cuenca_natural", "R41": "cuenca_natural", "R42": "general", "R43": "general",
    "R44": "general", "R45": "general", "R46": "cuenca_natural", "R47": "canal",
}

# Tabla A.6-2 (página 107 del PDF): (id, descripción, texto exacto que la precede en el PDF, CN A-B-C-D).
# En las filas residenciales el texto incluye el % impermeable, que el PDF pone antes de los CN.
TABLA_A_6_2 = [
    ("cultivada_sin_conservacion", "Tierra cultivada sin tratamiento de conservación",
     "Tierra cultivada1 sin tratamiento de conservación", (72, 81, 88, 91)),
    ("cultivada_con_conservacion", "Tierra cultivada con tratamiento de conservación",
     "Tierra cultivada1 con tratamiento de conservación", (62, 71, 78, 81)),
    ("pastizales_pobres", "Pastizales, condiciones pobres", "Pastizales condiciones pobres", (68, 79, 86, 89)),
    ("pastizales_optimas", "Pastizales, condiciones óptimas", "Pastizales condiciones óptimas", (39, 61, 74, 80)),
    ("vegas_optimas", "Vegas de ríos, condiciones óptimas", "Vegas de ríos condiciones óptimas", (30, 58, 71, 78)),
    ("bosque_pobre", "Bosques: troncos delgados, cubierta pobre, sin hierbas",
     "Bosques: troncos delgados, cubierta pobre, sin hierbas", (45, 66, 77, 83)),
    ("bosque_buena", "Bosques: cubierta buena", "Bosques: cubierta buena2", (25, 55, 70, 77)),
    ("abiertas_optimas", "Áreas abiertas, césped, parques: óptimas condiciones (pasto en el 75 % o más)",
     "Óptimas condiciones:cubierta de pasto en el 75% o más", (39, 61, 74, 80)),
    ("abiertas_aceptables", "Áreas abiertas, césped, parques: condiciones aceptables (pasto en el 50 % al 75 %)",
     "Condiciones aceptables: cubierta de pasto en el 50% al 75%.", (49, 69, 79, 84)),
    ("comercial_85", "Áreas comerciales de negocios (85 % impermeables)",
     "Áreas comerciales de negocios (85% impermeables)", (89, 92, 94, 95)),
    ("industrial_72", "Distritos industriales (72 % impermeables)", "Distritos industriales (72% impermeables)",
     (81, 88, 91, 93)),
    ("parqueaderos_techos", "Parqueaderos pavimentados, techos, accesos, etc.",
     "Parqueaderos pavimentados, techos, accesos, etc5", (98, 98, 98, 98)),
    ("calles_pavimentadas", "Calles y carreteras pavimentadas con cunetas y alcantarillados",
     "Calles y carreteras pavimentadas con cunetas y alcantarillados5", (98, 98, 98, 98)),
    ("calles_grava", "Calles y carreteras en grava", "Calles y carreteras en grava", (76, 85, 89, 91)),
    ("calles_tierra", "Calles y carreteras en tierra", "Calles y carreteras en tierra", (72, 82, 87, 89)),
    ("residencial_506", "Residencial, lote de 506 m² o menos (65 % impermeable)", "506 m2 o menos 65",
     (77, 85, 90, 92)),
    ("residencial_1012", "Residencial, lote de 1012 m² (38 % impermeable)", "1012 m2 38", (61, 75, 83, 87)),
    ("residencial_1349", "Residencial, lote de 1349 m² (30 % impermeable)", "1349 m2 30", (57, 72, 81, 86)),
    ("residencial_2024", "Residencial, lote de 2024 m² (25 % impermeable)", "2024 m2 25", (54, 70, 80, 85)),
    ("residencial_4047", "Residencial, lote de 4047 m² (20 % impermeable)", "4047 m2 20", (51, 68, 79, 84)),
]
PAGINA_TABLA_A_6_2 = 107
GRUPOS = ("A", "B", "C", "D")

# Fila del catálogo del motor → fila equivalente de la tabla A.6-2 por descripción (None: la A.6-2 no la tiene).
CORRESPONDENCIA_A_6_2 = {
    "urbano_comercial_85": ("comercial_85", None),
    "urbano_industrial_72": ("industrial_72", None),
    "urbano_residencial_65": ("residencial_506", "1/8 acre = 506 m², 65 % impermeable"),
    "vial_pavimentada": ("calles_pavimentadas", None),
    "afloramiento_roca": ("parqueaderos_techos", "analogía del propio catálogo (superficie impermeable)"),
    "bosque_buena": ("bosque_buena", None),
    "bosque_pastos_huerto_buena": (None, "la A.6-2 no tiene combinación bosque-pastos"),
    "matorral_buena": (None, "la A.6-2 no tiene matorral"),
    "pastos_buena": ("pastizales_optimas", None),
    "pastos_regular": (None, "la A.6-2 no tiene pastizales en condición regular; la fila de áreas abiertas en "
                             "condiciones aceptables tiene los mismos valores, pero es otro uso"),
    "pastos_pobre": ("pastizales_pobres", None),
    "cultivos_hilera_recta_buena": ("cultivada_sin_conservacion",
                                    "la A.6-2 no distingue condición hidrológica en tierra cultivada"),
    "cultivos_curvas_terrazas_buena": ("cultivada_con_conservacion",
                                       "la A.6-2 no distingue condición hidrológica en tierra cultivada"),
    "suelo_desnudo": (None, "la A.6-2 no tiene barbecho ni suelo desnudo"),
    "agua": (None, "la A.6-2 no tiene cuerpos de agua (el catálogo tampoco tiene fila TR-55 para el agua)"),
}


class RequisitosError(RuntimeError):
    pass


def _leer_gobernado(ruta: Path) -> dict:
    doc = json.loads(ruta.read_text(encoding="utf-8"))
    if doc.get("sha256_contenido") != cc.sha256_contenido(doc):
        raise RequisitosError(f"{ruta.name}: sha256_contenido no corresponde al contenido")
    return doc


def uso_filas_motor(catalogo: dict, mapeo: dict) -> dict:
    """Uso de cada fila del catálogo según el mapeo CORINE: 'diseno' (asignada a una clase, directa o por
    equivalencia), 'sensibilidad' (solo como sensibilidad de una equivalencia) o 'no_usada'."""
    diseno, sens = set(), set()
    eq = catalogo["equivalencias"]
    for clase in mapeo["clases"].values():
        for a in clase.get("asignacion", []):
            if "fila" in a:
                diseno.add(a["fila"])
            elif "equivalencia" in a:
                e = eq[a["equivalencia"]]
                diseno.update(e["filas"])
                if e.get("sensibilidad"):
                    sens.add(e["sensibilidad"])
    return {f: ("diseno" if f in diseno else "sensibilidad" if f in sens else "no_usada") for f in catalogo["filas"]}


def cotejo_cn() -> dict:
    """Tabla A.6-2 de la norma frente al catálogo CN del motor, celda por celda (grupos A-D)."""
    catalogo = _leer_gobernado(RUTA_CATALOGO_CN)
    mapeo = _leer_gobernado(RUTA_MAPEO_CN)
    if set(CORRESPONDENCIA_A_6_2) != set(catalogo["filas"]):
        raise RequisitosError("la correspondencia con la tabla A.6-2 no cubre exactamente las filas del catálogo")
    norma = {i: dict(zip(GRUPOS, cn)) for i, _d, _c, cn in TABLA_A_6_2}
    uso = uso_filas_motor(catalogo, mapeo)
    filas = []
    for fila, (fila_norma, nota) in CORRESPONDENCIA_A_6_2.items():
        cn_motor = catalogo["filas"][fila]["cn"]
        r = {"fila_motor": fila, "uso_en_motor": uso[fila], "fila_a_6_2": fila_norma, "cn_motor": cn_motor}
        if fila_norma is None:
            r["estado"] = "sin_fila_en_a_6_2"
        else:
            r["cn_a_6_2"] = norma[fila_norma]
            dif = [{"grupo": g, "motor": cn_motor[g], "norma": norma[fila_norma][g]} for g in GRUPOS
                   if cn_motor[g] != norma[fila_norma][g]]
            r["estado"] = "difiere" if dif else "coincide"
            if dif:
                r["diferencias"] = dif
        if nota:
            r["nota"] = nota
        filas.append(r)
    usadas = [f for f in filas if f["uso_en_motor"] != "no_usada"]
    resumen = {
        "filas_catalogo": len(filas),
        "filas_usadas_por_el_motor": len(usadas),
        "usadas_coinciden": sum(f["estado"] == "coincide" for f in usadas),
        "usadas_difieren": sum(f["estado"] == "difiere" for f in usadas),
        "usadas_sin_fila_en_a_6_2": sum(f["estado"] == "sin_fila_en_a_6_2" for f in usadas),
        "celdas_usadas_comparadas": 4 * sum(f["estado"] != "sin_fila_en_a_6_2" for f in usadas),
        "celdas_usadas_distintas": sum(len(f.get("diferencias", [])) for f in usadas),
    }
    todas = resumen["usadas_coinciden"] == resumen["filas_usadas_por_el_motor"]
    return {
        "regla": "cumple si todas las celdas de las filas que usa el motor coinciden con la tabla A.6-2; si no, se "
                 "listan las diferencias (decisión de ingeniería de R4-NM-1)",
        "estado": "cumple" if todas else "no_cumple",
        "catalogo": {"archivo": f"07_TOOLBOX/datos_gobernados/{RUTA_CATALOGO_CN.name}",
                     "version": catalogo["version"], "sha256_contenido": catalogo["sha256_contenido"]},
        "mapeo": {"archivo": f"07_TOOLBOX/datos_gobernados/{RUTA_MAPEO_CN.name}", "version": mapeo["version"],
                  "sha256_contenido": mapeo["sha256_contenido"]},
        "uso": "diseno = fila asignada a una clase CORINE (directa o por equivalencia); sensibilidad = solo como "
               "sensibilidad de una equivalencia; no_usada = ninguna clase la asigna",
        "origen": "La tabla A.6-2 es de Ven T. Chow y su nota 1 remite a Soil Conservation Service 1972, cap. 9; el "
                  "catálogo del motor es TR-55 (1986). No son la misma edición",
        "tabla_a_6_2": [{"id": i, "descripcion": d, "cn": dict(zip(GRUPOS, cn))} for i, d, _c, cn in TABLA_A_6_2],
        "filas": filas,
        "resumen": resumen,
    }


def req(id_, tema, exigencia, requisito, *, cita=None, numeral=NE, pagina_pdf=NE, pagina_impresa=NE, valores=None,
        notas=None, citas_adicionales=None) -> dict:
    d = {"id": id_, "dominio": DOMINIO_REQUISITO[id_], "tema": tema, "exigencia": exigencia, "requisito": requisito,
         "cita_textual": cita, "numeral": numeral, "pagina_pdf": pagina_pdf, "pagina_impresa": pagina_impresa}
    if citas_adicionales is not None:
        d["citas_adicionales"] = citas_adicionales
    if valores is not None:
        d["valores"] = valores
    if notas is not None:
        d["notas"] = notas
    return d


ESTACIONES_ANEXO_6_1 = [
    # nombre en la tabla de coeficientes (p. 104), código y nombre en la tabla de coordenadas (p. 105), período.
    {"nombre": "CALDAS", "codigo": "2701036", "periodo": "2000-2023"},
    {"nombre": "PALMAS", "codigo": "2308023", "periodo": "1996-2023"},
    {"nombre": "RIONEGRO LA MACARENA", "codigo": "2308027", "periodo": "2000-2023"},
    {"nombre": "MEDELLIN", "codigo": "2701517", "periodo": "2000-2023"},
    {"nombre": "ALTO SAN ANDRÉS", "codigo": "2701053", "periodo": "2001-2023"},
    {"nombre": "AYURÁ", "codigo": "2701093", "periodo": "2000-2023"},
    {"nombre": "REBOSE PANTANILLO", "codigo": "2308760", "periodo": "2001-2023"},
    {"nombre": "CHORRILLOS", "codigo": "2701035", "periodo": "2000-2023"},
    {"nombre": "SAN ANTONIO DE PRADO", "codigo": "2701038", "periodo": "2000-2023"},
    {"nombre": "MAZO", "codigo": "2701034", "periodo": "2000-2023"},
    {"nombre": "PLANTA VILLA HERMOSA", "codigo": "2701045", "periodo": "2000-2023"},
    {"nombre": "SAN CRISTÓBAL", "codigo": "2701046", "periodo": "2000-2023"},
    {"nombre": "VASCONIA", "codigo": "2308024", "periodo": "2000-2023"},
    {"nombre": "FABRICATO", "codigo": "2701037", "periodo": "2000-2023"},
]


def requisitos() -> list[dict]:
    return [
        # ------------------------------------------------------------------------------------------- alcance y marco
        req("R01", "alcance", "informa",
            "El capítulo 6 fija los parámetros de diseño de las redes de alcantarillado de aguas lluvias que se diseñen "
            "y construyan dentro de los sistemas de drenaje urbano de EPM.",
            cita="como parte de los sistemas de drenaje urbano de EPM", numeral="6.1", pagina_pdf=88,
            pagina_impresa="6-103",
            notas="El encabezado impreso de la página 88 del PDF dice 6-103 (la página siguiente es la 6-89)."),
        req("R02", "periodo_diseno", "exige",
            "El período de diseño de las redes de aguas lluvias es de 30 años; dentro de él deben considerarse los "
            "cambios de impermeabilidad y de producción de escorrentía de la cuenca.",
            cita="El período de diseño de las redes de alcantarillado de aguas lluvias", numeral="6.2.1",
            pagina_pdf=88, pagina_impresa="6-103", valores={"periodo_diseno_anios": 30}),
        # -------------------------------------------------------------------------------- métodos y rango de aplicación
        req("R03", "metodo_principal", "exige",
            "El caudal de diseño de las redes de aguas lluvias se calcula con el Método Racional (numeral 6.3), "
            "teniendo en cuenta el área y las características de la cuenca.",
            cita="se debe hacer uso del Método Racional, descrito en el numeral 6.3", numeral="6.2.4",
            pagina_pdf=89, pagina_impresa="6-89"),
        req("R04", "rango_racional", "exige",
            "Dominio del Método Racional: A < 80 ha.",
            cita="el área de la cuenca de drenaje sea menor que 80 hectáreas", numeral="6.3", pagina_pdf=92,
            pagina_impresa="6-92",
            citas_adicionales=[{"cita_textual": "el método se debe limitar para áreas de máximo 80 hectáreas",
                                "numeral": "6.3", "pagina_pdf": 93, "pagina_impresa": "6-93"}],
            valores={"dominio_racional": "A < 80 ha", "area_max_ha": 80, "borde": "menor_que",
                     "lecturas": {"pagina_92": "A < 80 ha (menor que 80)", "pagina_93": "A ≤ 80 ha (máximo 80)"}},
            notas="Las dos citas del numeral 6.3 difieren en el borde: «menor que 80» (p. 92) y «máximo 80» (p. 93). "
                  "Se adopta la lectura en la que ambas coinciden, A < 80 ha; A = 80 ha queda fuera del Racional "
                  "(decisión de ingeniería de R4-NM-1)."),
        req("R05", "rango_racional", "informa",
            "Limitaciones declaradas del Racional: solo da el caudal pico; sobrestima en terreno quebrado y complejo; no "
            "representa almacenamiento; supone lluvia uniforme y se limita a 80 ha como máximo; puede subestimar con "
            "lluvias de pico alto; no es confiable en cuencas de forma irregular.",
            cita="Cuando el terreno se vuelve quebrado y complejo", numeral="6.3", pagina_pdf=93,
            pagina_impresa="6-93", notas="El borde de 80 ha lo fija R04 (A < 80 ha)."),
        req("R06", "metodos_alternos", "exige",
            "Si la zona no es adecuada para el Racional, se usan los métodos de los numerales 6.4 y 6.5: hietograma de "
            "precipitación efectiva con un modelo de infiltración del Anexo 6.2 y luego un modelo lluvia-escorrentía.",
            cita="se deben utilizar los métodos descritos en el Numerales 6.4 y 6.5", numeral="6.2.4",
            pagina_pdf=89, pagina_impresa="6-89"),
        req("R07", "metodos_alternos", "exige",
            "Para áreas donde no aplica el Racional, EPM define cuál o cuáles de los métodos del numeral 6.5 debe usar "
            "el diseñador.",
            cita="EPM debe establecer cuál o cuáles de los métodos deben ser utilizados", numeral="6.5",
            pagina_pdf=99, pagina_impresa="6-99"),
        req("R08", "metodo_swmm", "permite",
            "Se permite calcular los caudales con el método del programa EPA SWMM: cuenca idealizada como canal "
            "rectangular (ancho y longitud según captación simétrica o asimétrica), continuidad y Manning, solución por "
            "Newton-Raphson. La norma no fija rango de área para este método.",
            cita="se puede utilizar el método desarrollado e implementado en el programa SWMM", numeral="6.4",
            pagina_pdf=97, pagina_impresa="6-97",
            valores={"rango_area": NE, "ecuaciones": ["6-13", "6-14", "6-15", "6-16", "6-17", "6-18", "6-19", "6-20"]}),
        req("R09", "metodo_hu", "permite",
            "Hidrograma unitario de la cuenca por convolución discreta (tabla 6-6), válido entre 0,5 y 2500 ha. "
            "Requiere mediciones de campo de la escorrentía directa de un evento y su precipitación efectiva.",
            cita="el método es válido para áreas entre 0.5 y 2500 ha", numeral="6.5.1", pagina_pdf=99,
            pagina_impresa="6-99", valores={"area_min_centesimas_ha": 50, "area_max_ha": 2500,
                                            "requiere_caudal_medido": True}),
        req("R10", "metodo_hu", "exige",
            "Para el hidrograma unitario el diseñador debe tener mediciones de campo de la escorrentía directa.",
            cita="el diseñador debe tener mediciones de campo de la escorrentía directa", numeral="6.5.1",
            pagina_pdf=99, pagina_impresa="6-99"),
        req("R11", "metodo_hus", "permite",
            "Hidrograma unitario sintético (forma de Snyder) para puntos de una cuenca con HU disponible en EPM o de una "
            "cuenca morfológicamente parecida a una monitoreada. Constantes: C1 = 0,75; C2 = 0,75; Cw = 1,22 (75 %) y "
            "2,14 (50 %); C3 = 5,56; Td = tp/5,5. Ct y Cp salen de una cuenca instrumentada. La norma no fija rango de "
            "área propio para el HUS.",
            cita="de una cuenca morfológicamente parecida a una que se encuentre monitoreada", numeral="6.5.2.1",
            pagina_pdf=101, pagina_impresa="6-101",
            valores={"c1_milesimas": 750, "c2_milesimas": 750, "cw75_centesimas": 122, "cw50_centesimas": 214,
                     "c3_centesimas": 556, "tp_sobre_td_decimas": 55, "rango_area": NE,
                     "ecuaciones": {"6-22": "tp = 5.5·Td", "6-23": "tp = C1·Ct·(L·Lc)^0.3",
                                    "6-24": "qp = C2·Cp/tp", "6-25": "tpR = tp + (tR − Td)/4",
                                    "6-26": "qpR = qp·tp/tpR", "6-27": "W = Cw·qpR^−1.08", "6-28": "tb = C3/qpR"}},
            notas="Ct y Cp se describen como basados en cuencas de los montes Apalaches (p. 6-101); para una cuenca no "
                  "instrumentada se toman de una instrumentada similar (p. 6-102)."),
        req("R12", "infiltracion", "exige",
            "Con métodos distintos del Racional, la precipitación efectiva se obtiene con uno de los modelos de "
            "infiltración del Anexo 6.2: Horton (A.6.2.1), SCS (A.6.2.2) o Green y Ampt (A.6.2.3).",
            cita="el diseñador debe utilizar alguno de los métodos de cálculo de infiltración", numeral="Anexo 6.2",
            pagina_pdf=106, pagina_impresa="6-106",
            valores={"modelos": ["Horton A.6.2.1", "SCS A.6.2.2", "Green y Ampt A.6.2.3"]}),
        req("R13", "envolvente", "no_establecido",
            "La norma no exige calcular más de un método ni adoptar una envolvente de métodos: asigna un método por área "
            "(Racional < 80 ha; si no aplica, 6.4 o 6.5 según EPM)."),
        req("R14", "area_mayor_2500_ha", "no_establecido",
            "La norma no establece método para cuencas de más de 2500 ha: el Racional se limita a 80 ha y el hidrograma "
            "unitario a 0,5-2500 ha; SWMM y el HUS no tienen rango declarado."),
        # ------------------------------------------------------------------------------------- períodos de retorno
        req("R15", "periodo_retorno", "exige",
            "El período de retorno se justifica con un balance costo-daño y lo aprueba EPM; sin ese estudio se usan los "
            "de la tabla 6-1.",
            cita="el diseñador debe utilizar los períodos mostrados en la Tabla 6-1", numeral="6.2.2",
            pagina_pdf=88, pagina_impresa="6-103"),
        req("R16", "periodo_retorno", "exige",
            "Tabla 6-1, filas de tramos de alcantarillado: Tr 5 años con área tributaria < 10 ha y 10 años entre 10 y "
            "1000 ha. Las filas de canales (> 1000 ha) están en R47; la tabla completa queda en los valores.",
            cita="Tramos de alcantarillado con áreas tributarias menores que 10 ha", numeral="6.2.2 (Tabla 6-1)",
            pagina_pdf=89, pagina_impresa="6-89",
            valores={"tabla_6_1": [
                {"obra": "tramo de alcantarillado", "area_tributaria": "< 10 ha", "tr_anios": 5},
                {"obra": "tramo de alcantarillado", "area_tributaria": "≥ 10 ha y < 1000 ha", "tr_anios": 10},
                {"obra": "canal abierto en zona plana", "area_tributaria": "> 1000 ha", "tr_anios": 100},
                {"obra": "canal abierto en zona montañosa o a media ladera", "area_tributaria": "> 1000 ha",
                 "tr_anios": 100}],
                "vacios": "tramo de alcantarillado ≥ 1000 ha y canal con área = 1000 ha: " + NE}),
        req("R17", "periodo_retorno", "exige",
            "En canales de drenaje, el perfil de flujo gradualmente variado del caudal máximo se calcula con el período "
            "de retorno que fije la autoridad competente.",
            cita="definido por un período de retorno establecido por la autoridad competente", numeral="8.7.3.1",
            pagina_pdf=141, pagina_impresa="8-141"),
        req("R18", "periodo_retorno", "exige",
            "La estructura de una estación elevadora o de bombeo debe protegerse contra la creciente de 50 años.",
            cita="una creciente de un período de retorno de 50 años", numeral="9.3.1", pagina_pdf=159,
            pagina_impresa="9-159", valores={"tr_anios": 50}),
        req("R19", "periodo_retorno", "exige",
            "En alcantarillado combinado, el caudal de diseño es el de aguas lluvias del período de retorno de diseño "
            "más el de aguas residuales.",
            cita="es igual al caudal de diseño de aguas lluvias", numeral="7.3", pagina_pdf=111,
            pagina_impresa="7-111"),
        # ------------------------------------------------------------------------------------------------------ IDF
        req("R20", "idf_fuente", "exige",
            "El diseñador verifica que existan curvas IDF actualizadas de EPM para la zona (Anexo 6.1). Si no existen o "
            "están desactualizadas, debe calcularlas con información pluviográfica de estaciones dentro de la zona o "
            "microcuenca del proyecto.",
            cita="El diseñador debe verificar la existencia de curvas IDF actualizadas en EPM", numeral="6.3.1",
            pagina_pdf=93, pagina_impresa="6-93"),
        req("R21", "idf_fuente", "permite",
            "Si calcula las IDF: análisis puntual de frecuencia y regional si hay más de una estación pluviográfica en "
            "el municipio; puede usar Gumbel u otras distribuciones. Forma i = k/(c + d)^n, i en mm/h y d en horas.",
            cita="puede hacer uso de la distribución de probabilidad de Gumbel", numeral="6.3.1", pagina_pdf=94,
            pagina_impresa="6-94", valores={"forma": "i = k/(c + d)^n", "unidades": {"i": "mm/h", "d": "h"}}),
        req("R22", "idf_fuente", "exige",
            "Anexo 6.1: coeficientes 2024 de las curvas IDF de 14 estaciones (Gumbel, i = k/(c + d)^n, c = 0,4, "
            "Tr = 2,33-100 años); se usa la última actualización de los coeficientes.",
            cita="Se debe utilizar la última actualización de los coeficientes.", numeral="Anexo 6.1",
            pagina_pdf=104, pagina_impresa="6-104",
            valores={"anio_coeficientes": 2024, "tr_centesimas_anio": [233, 500, 1000, 2500, 5000, 10000],
                     "c_decimas": 4, "distribucion": "Gumbel", "estaciones": ESTACIONES_ANEXO_6_1,
                     "pagina_coordenadas_pdf": 105},
            notas="Códigos tomados de la tabla de coordenadas de la página 105; nombres y períodos, de la tabla de "
                  "coeficientes de la página 104."),
        req("R23", "intensidad", "exige",
            "En el Racional la intensidad es la media de la IDF para el período de retorno de diseño (6.2.2) y una "
            "duración igual al tiempo de concentración (6.3.4).",
            cita="una duración de lluvia equivalente al tiempo de concentración de la escorrentía", numeral="6.3.2",
            pagina_pdf=94, pagina_impresa="6-94"),
        req("R24", "hietograma", "exige",
            "Para los métodos de infiltración, el diseñador escoge una curva de precipitación para la zona teniendo en "
            "cuenta el período de retorno; la norma no fija la distribución temporal.",
            cita="a partir de una curva de precipitación que el diseñador debe escoger", numeral="A.6.2.3",
            pagina_pdf=110, pagina_impresa="6-110"),
        # ---------------------------------------------------------------------------------- tiempo de concentración
        req("R25", "tc", "exige",
            "Tc = Te + Tt (ecuación 6-7): tiempo de entrada más tiempo de recorrido en la red, en minutos.",
            cita="Para calcular el tiempo de concentración se debe utilizar la", numeral="6.3.4", pagina_pdf=95,
            pagina_impresa="6-95", valores={"ecuacion_6_7": "Tc = Te + Tt (min)"}),
        req("R26", "tc", "exige",
            "Tiempo de entrada con la ecuación de la FAA (6-8): Te = 0,707·(1,1 − C)·L^(1/2)/S^(1/3), Te en min, L "
            "longitud máxima de flujo superficial en m, S pendiente en m/m, C coeficiente de escorrentía.",
            cita="el diseñador debe utilizar la siguiente ecuación", numeral="6.3.4.1", pagina_pdf=95,
            pagina_impresa="6-95", valores={"ecuacion_6_8": "Te = 0.707·(1.1 − C)·L^(1/2) / S^(1/3)"}),
        req("R27", "tc", "permite",
            "Solo con aprobación previa de EPM, Te también puede calcularse con la ecuación del SCS (6-9 y 6-10: "
            "Te = L/(60·vs), vs = a·S^(1/2), constante a de la tabla 6-4) o con Kerby (6-11: "
            "Te = 1,44·(L·m/S^(1/2))^0,467, m de la tabla 6-5). Ambas tablas citan el Título D del RAS 2012.",
            cita="Alternativamente y solo con la aprobación previa de EPM", numeral="6.3.4.1", pagina_pdf=95,
            pagina_impresa="6-95",
            valores={"ecuacion_6_9": "Te = L/(60·vs)", "ecuacion_6_10": "vs = a·S^(1/2)",
                     "ecuacion_6_11": "Te = 1.44·(L·m / S^(1/2))^0.467",
                     "tabla_6_4_a_centesimas": {"bosque con sotobosque denso": 70, "pastos y patios": 200,
                                                "áreas cultivadas en surcos": 270, "suelos desnudos": 315,
                                                "áreas pavimentadas y tramos iniciales de quebradas": 650},
                     "tabla_6_5_m_centesimas": {"impermeable": 2, "suelo sin cobertura, compacto y liso": 10,
                                                "superficie sin cobertura moderadamente rugosa": 20, "pastos": 30,
                                                "terrenos arborizados": 70, "pastos densos": 80}},
            notas="Las tablas 6-4 y 6-5 están en la página 96 (6-96)."),
        req("R28", "tc", "exige",
            "Tiempo de recorrido Tt = L/(60·v) (ecuación 6-12), con la velocidad de flujo uniforme en la tubería "
            "(Darcy-Weisbach con Colebrook-White, o Manning).",
            cita="Una vez conocida esta velocidad, el tiempo de recorrido se calcula", numeral="6.3.4.2",
            pagina_pdf=97, pagina_impresa="6-97", valores={"ecuacion_6_12": "Tt = L/(60·v)"}),
        req("R29", "tc_minimo", "exige",
            "Tc mínimo: si en las cámaras iniciales Tc < 3 min se adopta 3 min.",
            cita="se debe adoptar como tiempo de concentración 3 minutos", numeral="6.3.4.3", pagina_pdf=97,
            pagina_impresa="6-97", valores={"tc_minimo_min": 3}),
        req("R30", "tc_maximo", "exige",
            "Tc máximo: 15 min.",
            cita="el tiempo de concentración máximo debe ser 15 minutos", numeral="6.3.4.3", pagina_pdf=97,
            pagina_impresa="6-97", valores={"tc_maximo_min": 15}),
        req("R31", "tc", "exige",
            "Cálculo iterativo de velocidad, Tc, intensidad y caudal hasta que la velocidad difiera menos de 1 %; en una "
            "confluencia se toma el mayor Tc de las tuberías que llegan.",
            cita="el diseñador debe considerar como tiempo de concentración en ese punto", numeral="6.3.4.3",
            pagina_pdf=97, pagina_impresa="6-97", valores={"tolerancia_velocidad_pct": 1}),
        req("R32", "tc_cuencas_naturales", "no_establecido",
            "La norma no da fórmulas de Tc para cuencas naturales (Kirpich, Témez, Giandotti u otras): solo Te + Tt "
            "para el Racional y el retardo del HUS."),
        # ------------------------------------------------------------------------- coeficientes de escorrentía y CN
        req("R33", "coeficiente_escorrentia", "exige",
            "C depende del suelo, la permeabilidad y la pendiente; se estima para el final del período de diseño con el "
            "POT y los planes de desarrollo; en áreas mixtas, promedio ponderado por área (ecuación 6-5).",
            cita="calcularse como el promedio ponderado de los coeficientes de escorrentía individuales",
            numeral="6.3.3", pagina_pdf=94, pagina_impresa="6-94", valores={"ecuacion_6_5": "C = Σ(C·A)/ΣA"}),
        req("R34", "coeficiente_escorrentia", "exige",
            "Coeficientes de impermeabilidad I de la tabla 6-3 (la tabla no cita fuente).",
            cita="El diseñador debe utilizar los coeficientes de impermeabilidad expresados en la Tabla 6-3",
            numeral="6.3.3 (Tabla 6-3)", pagina_pdf=94, pagina_impresa="6-94",
            valores={"tabla_6_3_i_milesimas": {
                "cubiertas": 900, "pavimentos asfálticos y superficies de concreto": 900, "vías adoquinadas": 850,
                "zonas comerciales o industriales": 900,
                "residencial, con casas contiguas, predominio de zonas duras": 750,
                "residencial multifamiliar, con bloques contiguos y zonas duras entre éstos": 750,
                "residencial unifamiliar, con casas contiguas y predominio de jardines": 600,
                "residencial, con casas rodeadas de jardines o multifamiliares apreciablemente separados": 450,
                "residencial, con predominio de zonas verdes y parques-cementerios": 300,
                "laderas sin vegetación": 600, "laderas con vegetación": 300, "parques recreacionales": 300},
                "fuente_tabla": NE},
            notas="La tabla sigue en la página 95 (6-95)."),
        req("R35", "coeficiente_escorrentia", "exige",
            "C = 0,85·I + 0,15 (ecuación 6-6), con I el coeficiente de impermeabilidad promedio de la cuenca.",
            cita="la fórmula tiene en cuenta el coeficiente de impermeabilidad promedio", numeral="6.3.3",
            pagina_pdf=95, pagina_impresa="6-95", valores={"ecuacion_6_6": "C = 0.85·I + 0.15"}),
        req("R36", "cn", "exige",
            "Modelo SCS: P = (Pt − 0,2·S)²/(Pt + 0,8·S) (A.6-2), S = 25,4·(1000/CN − 10) (A.6-3); Ia = 0,2·S.",
            cita="El método asigna una Curva Número característica a cada tipo de suelo", numeral="A.6.2.2",
            pagina_pdf=106, pagina_impresa="6-106",
            valores={"ecuacion_a_6_2": "P = (Pt − 0.2·S)^2 / (Pt + 0.8·S)",
                     "ecuacion_a_6_3": "S = 25.4·(1000/CN − 10)", "lambda_decimas": 2},
            notas="La norma define P, S y Pt en metros, pero la constante 25,4 de A.6-3 da S en milímetros. Ia = 0,2·S "
                  "figura en el título de la tabla A.6-2 (página 107)."),
        req("R37", "cn", "informa",
            "Valores de CN para humedad antecedente II en la tabla A.6-2 (usos agrícolas, suburbanos y urbanos por grupo "
            "hidrológico A-D), tomada de Ven T. Chow. La norma presenta la tabla sin verbo imperativo.",
            cita="Nota: tabla tomada de Ven T Chow", numeral="A.6.2.2 (Tabla A.6-2)", pagina_pdf=PAGINA_TABLA_A_6_2,
            pagina_impresa="6-107", valores={"fuente_tabla": "Ven T. Chow (Hidrología aplicada)",
                                             "cotejo_con_motor": cotejo_cn()}),
        req("R38", "cn", "exige",
            "Conversión por humedad antecedente: CN I = CN − 2,45·(100 − CN)^0,62 (A.6-4) para suelos muy secos y "
            "CN III = CN + 0,6·(100 − CN)^0,953 (A.6-5) para humedad alta.",
            cita="se deben calcular con la Ecuación A.6–4", numeral="A.6.2.2", pagina_pdf=107,
            pagina_impresa="6-107", valores={"ecuacion_a_6_4": "CNI = CN − 2.45·(100 − CN)^0.62",
                                             "ecuacion_a_6_5": "CNIII = CN + 0.6·(100 − CN)^0.953"}),
        req("R39", "cn", "no_establecido",
            "La norma no fija con qué condición de humedad antecedente (I, II o III) se diseña."),
        req("R40", "cn", "exige",
            "En zona urbana con sectores permeables e impermeables se usa un CN equivalente ponderado por el porcentaje "
            "impermeable (A.6-6): CNequi = %I·CNimper/100 + (100 − %I)·CNperm/100.",
            cita="el diseñador debe estimar un valor de Curva Número equivalente", numeral="A.6.2.2",
            pagina_pdf=108, pagina_impresa="6-108",
            valores={"ecuacion_a_6_6": "CNequi = %I·CNimper/100 + (100 − %I)·CNperm/100", "cn_impermeable": NE}),
        req("R41", "infiltracion", "permite",
            "Horton (A.6-1) con tasas inicial y final de la tabla A.6-1 y Green y Ampt (A.6-7 a A.6-13) con parámetros "
            "de la tabla A.6-3; se recomienda medirlos en campo y laboratorio.",
            cita="Los valores de f∞ y fo están definidos para cada tipo de suelo", numeral="A.6.2.1",
            pagina_pdf=106, pagina_impresa="6-106"),
        # ---------------------------------------------------------------------------- factores de seguridad
        req("R42", "factor_seguridad", "no_establecido",
            "La norma no fija factor de seguridad ni de mayoración para el caudal de diseño pluvial.",
            notas="Otros factores de la norma, que no son del caudal pluvial: factor de mayoración F de aguas residuales "
                  "(numeral 5.2.6, páginas 69-70, F ≥ 1,4) y factor de seguridad Fs = 2 de la capacidad de sumideros "
                  "(numeral 8.5, página 132)."),
        # ---------------------------------------------------------------------------- cuencas rurales o naturales
        req("R43", "areas_drenaje", "exige",
            "Las áreas de drenaje se miden directamente en planos con técnicas SIG, de forma consistente con el drenaje "
            "natural del municipio.",
            cita="su delimitación debe ser consistente con el sistema de drenaje natural del municipio",
            numeral="6.2.3", pagina_pdf=89, pagina_impresa="6-89"),
        req("R44", "areas_drenaje", "exige",
            "La medición de las áreas usa la información geográfica de EPM o de Planeación Municipal (fuera del Valle de "
            "Aburrá).",
            cita="utilizando la información geográfica disponible en EPM", numeral="6.2.3", pagina_pdf=89,
            pagina_impresa="6-89"),
        req("R45", "areas_drenaje", "exige",
            "El límite de la cuenca hidrográfica y sanitaria del proyecto lo aprueba EPM antes y debe concordar con el "
            "perímetro urbano del POT.",
            cita="debe ser previamente aprobado por EPM", numeral="3.3.1", pagina_pdf=44, pagina_impresa="3-44"),
        req("R46", "cuencas_rurales", "no_establecido",
            "La norma no tiene exigencias específicas para cuencas rurales o naturales que aportan a la red: no fija "
            "método, Tc, coeficiente ni período de retorno propios para ellas.",
            notas="Lo más cercano: la tabla 6-1 (canales > 1000 ha, Tr 100), la tabla 6-3 (laderas con y sin "
                  "vegetación) y la tabla A.6-2 (usos agrícolas y bosques)."),
        req("R47", "periodo_retorno", "exige",
            "Tabla 6-1, filas de canales abiertos: Tr 100 años para canales que drenan más de 1000 ha, en zona plana o "
            "montañosa (a media ladera).",
            cita="Canales abiertos en zonas planas que drenen áreas mayores que 1000 ha", numeral="6.2.2 (Tabla 6-1)",
            pagina_pdf=89, pagina_impresa="6-89",
            valores={"area_min_excl_ha": 1000, "tr_anios": 100},
            notas="R16 recoge la misma tabla completa; R47 separa las filas de canales para el dominio canal."),
    ]


def documento() -> dict:
    return {
        "identificador": ID,
        "version": "1.0",
        "unidad": "R4-NM-1",
        "fecha": "2026-12-11",
        "descripcion": "Requisitos de la norma EPM GD-AS002 sobre el caudal de diseño pluvial. Solo lectura de la "
                       "norma; no cambia el motor. Brechas frente al motor: docs/hidrologia/R4_NM/BRECHAS_MOTOR_NORMA.md.",
        "fuente": {
            "documento": "Normas de Diseño de Sistemas de Alcantarillado de las Empresas Públicas de Medellín E.S.P.",
            "codigo": "GD-AS002",
            "entidad": "Empresas Públicas de Medellín E.S.P., Centros de Excelencia Técnica, Unidad CET Normalización y "
                       "Laboratorios",
            "control_de_cambios": [
                {"version": 0, "revision": 0, "fecha": "2013-01-01", "naturaleza": "Creación"},
                {"version": 1, "revision": 0, "fecha": "2024-05-08", "naturaleza": "Modificación capítulo 8.6"},
                {"version": 2, "revision": 0, "fecha": "2025-02-14",
                 "naturaleza": "Actualización Anexo 6.1 y capítulo 8.6"},
            ],
            "control_de_cambios_pagina_pdf": 1,
            "observacion_nombre_archivo": "El nombre del archivo dice «RevB»; la última fila del control de cambios es "
                                          "la Versión 2, Revisión 0. La identidad del documento la fija el SHA-256.",
            "archivo": f"{SUBDIR_FUENTE}/{ARCHIVO_PDF}",
            "sha256": SHA256_PDF,
            "bytes": BYTES_PDF,
            "paginas_pdf": PAGINAS_PDF,
            "manifiesto": f"{SUBDIR_FUENTE}/MANIFIESTO_SHA256.csv",
            "paginacion": "La página impresa es «capítulo-número» y el número coincide con la página del PDF, salvo la "
                          "88, cuyo encabezado dice 6-103. La tabla de contenido da para el capítulo 6 números una "
                          "página menores que los reales (p. ej. 6.2.4 en 6-88; está en 6-89).",
            "lectura": "07_TOOLBOX/datos_gobernados/build_requisitos_norma_epm.py (verifica cada cita en su página con "
                       "pymupdf); ecuaciones transcritas de la imagen de la página",
        },
        "dominios": DOMINIOS,
        "reglas": {
            "dominio": "cada requisito lleva uno de: " + ", ".join(DOMINIOS),
            "no_establecido": f"si la norma no establece el requisito: numeral, pagina_pdf y pagina_impresa = '{NE}' y "
                              "cita_textual = null",
            "cita_textual": "menos de 15 palabras, copiadas del PDF; el resto del requisito, parafraseado",
            "exigencia": {"exige": "verbo imperativo (debe, se deben, deberá)",
                          "permite": "opción admitida (puede, alternativamente)",
                          "informa": "dato o tabla presentados sin verbo imperativo",
                          "no_establecido": "la norma no lo trata"},
            "unidades": "enteros: coeficientes en milésimas o centésimas, Tr no enteros en centésimas de año, áreas en "
                        "ha (centésimas si no son enteras); ecuaciones como texto",
        },
        "requisitos": requisitos(),
        "cambios": [
            {"version": "1.0", "unidad": "R4-NM-1", "fecha": "2026-12-11",
             "cambio": "Creación: lectura del capítulo 6 y sus anexos, y de los numerales 3.3.1, 5.2.6, 7.3, 8.5, "
                       "8.7.3.1 y 9.3.1 de GD-AS002. Incluye los ajustes del responsable previos al commit: dominio de "
                       "cada requisito (R47 separa las filas de canales de la tabla 6-1), borde del Racional A < 80 ha "
                       "con las dos citas (R04) y cotejo celda por celda de la tabla A.6-2 con el catálogo CN del "
                       "motor (R37)."},
        ],
    }


# ----------------------------------------------------------------------------------------------- verificación PDF

def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.replace("\u00a0", " ")).strip()


def leer_manifiesto(dir_pdf: Path) -> dict:
    ruta = dir_pdf / "MANIFIESTO_SHA256.csv"
    if not ruta.exists():
        raise RequisitosError(f"falta {ruta}")
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    out = {}
    for r in filas:
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items()}
        out[r["archivo"]] = {"sha256": r["sha256"].lower(), "bytes": int(r["bytes"])}
    return out


def verificar_pdf(dir_pdf: Path, doc: dict) -> list[str]:
    """Errores de la verificación contra el PDF (lista vacía = todo bien)."""
    try:
        import pymupdf  # noqa: PLC0415
    except ImportError as e:  # pragma: no cover
        raise RequisitosError("se requiere pymupdf para verificar el PDF") from e
    man = leer_manifiesto(dir_pdf)
    if ARCHIVO_PDF not in man:
        raise RequisitosError(f"{ARCHIVO_PDF} no está en el manifiesto")
    pdf = dir_pdf / ARCHIVO_PDF
    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if sha != man[ARCHIVO_PDF]["sha256"]:
        raise RequisitosError(f"SHA-256 de {ARCHIVO_PDF} ({sha}) distinto del manifiesto")
    if sha != SHA256_PDF or man[ARCHIVO_PDF]["bytes"] != BYTES_PDF:
        raise RequisitosError(f"el PDF del manifiesto ({sha}) no es el sellado en este dato ({SHA256_PDF})")
    d = pymupdf.open(pdf)
    if d.page_count != PAGINAS_PDF:
        raise RequisitosError(f"el PDF tiene {d.page_count} páginas; se esperaban {PAGINAS_PDF}")
    paginas = [normalizar(p.get_text()) for p in d]
    errores = []
    portada = paginas[0]
    for esperado in ("GD-AS002 Normas de Diseño de Sistemas de Alcantarillado", "Control de cambios",
                     "2025-02-14", "Actualización Anexo 6.1 y capítulo 8.6"):
        if esperado not in portada:
            errores.append(f"portada: falta '{esperado}'")
    for r in doc["requisitos"]:
        if r["numeral"] == NE:
            continue
        for c in [r] + r.get("citas_adicionales", []):
            i = c["pagina_pdf"] - 1
            texto = paginas[i]
            if c["cita_textual"] not in texto:
                errores.append(f"{r['id']}: la cita no está en la página {c['pagina_pdf']}: {c['cita_textual']!r}")
            if not re.search(rf"(?<![\d-]){re.escape(c['pagina_impresa'])}(?!\d)", texto[:200]):
                errores.append(f"{r['id']}: el encabezado de la página {c['pagina_pdf']} no es {c['pagina_impresa']}")
            numeral = c["numeral"].split(" (")[0]
            ventana = " ".join(paginas[max(0, i - 3): i + 1])
            if numeral.lower() not in ventana.lower():
                errores.append(f"{r['id']}: el numeral {numeral} no aparece en las páginas {max(1, i - 2)}-{i + 1}")
    for i, _d, clave, cn in TABLA_A_6_2:
        if f"{clave} {' '.join(map(str, cn))}" not in paginas[PAGINA_TABLA_A_6_2 - 1]:
            errores.append(f"tabla A.6-2: la fila {i} ({clave} {cn}) no está en la página {PAGINA_TABLA_A_6_2}")
    est = next(r for r in doc["requisitos"] if r["id"] == "R22")["valores"]["estaciones"]
    for e in est:
        if not re.search(rf"{re.escape(e['nombre'])} Período {e['periodo'][:4]} ?- ?{e['periodo'][5:]}", paginas[103]):
            errores.append(f"R22: {e['nombre']} {e['periodo']} no está en la página 104")
        if e["codigo"] not in paginas[104]:
            errores.append(f"R22: el código {e['codigo']} no está en la página 105")
    return errores


def validar_forma(doc: dict) -> list[str]:
    """Reglas de forma: página y numeral o no_establecido; cita de menos de 15 palabras; ids únicos."""
    errores = []
    ids = [r["id"] for r in doc["requisitos"]]
    if len(ids) != len(set(ids)):
        errores.append("ids de requisito repetidos")
    for r in doc["requisitos"]:
        if r.get("dominio") not in DOMINIOS:
            errores.append(f"{r['id']}: dominio inválido {r.get('dominio')!r}")
        for c in r.get("citas_adicionales", []):
            if (not c.get("cita_textual") or len(c["cita_textual"].split()) > MAX_PALABRAS_CITA
                    or not isinstance(c.get("pagina_pdf"), int) or not c.get("numeral")):
                errores.append(f"{r['id']}: cita adicional sin página o numeral, o de 15 palabras o más")
        campos = (r["numeral"], r["pagina_pdf"], r["pagina_impresa"])
        if r["exigencia"] == NE:
            if campos != (NE, NE, NE) or r["cita_textual"] is not None:
                errores.append(f"{r['id']}: no_establecido exige numeral = páginas = '{NE}' y cita null")
            continue
        if NE in campos or not isinstance(r["pagina_pdf"], int) or not (1 <= r["pagina_pdf"] <= PAGINAS_PDF):
            errores.append(f"{r['id']}: falta numeral o página")
        if not r["cita_textual"] or len(r["cita_textual"].split()) > MAX_PALABRAS_CITA:
            errores.append(f"{r['id']}: cita vacía o de 15 palabras o más")
    return errores


def dir_pdf_por_defecto() -> Path | None:
    raiz = os.environ.get("HIDROFLOW_DATA_ROOT")
    return Path(raiz) / SUBDIR_FUENTE if raiz else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"Construye {ID}.json")
    ap.add_argument("--salida", default=str(RUTA))
    ap.add_argument("--comprobar", action="store_true")
    ap.add_argument("--pdf-dir", type=Path, default=None,
                    help="carpeta con el PDF y MANIFIESTO_SHA256.csv (por defecto $HIDROFLOW_DATA_ROOT/NORMAS_EPM)")
    a = ap.parse_args(argv)
    doc = cc.con_hash(documento())
    forma = validar_forma(doc)
    if forma:
        for e in forma:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    dir_pdf = a.pdf_dir or dir_pdf_por_defecto()
    pdf_ok = dir_pdf is not None and (dir_pdf / ARCHIVO_PDF).exists()
    if not pdf_ok and not a.comprobar:
        print("ERROR: para escribir se requiere el PDF (defina HIDROFLOW_DATA_ROOT o --pdf-dir).", file=sys.stderr)
        return 2
    citas = "PDF no disponible: citas no verificadas"
    if pdf_ok:
        try:
            errores = verificar_pdf(dir_pdf, doc)
        except RequisitosError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 2
        if errores:
            for e in errores:
                print(f"ERROR: {e}", file=sys.stderr)
            return 1
        n = sum(1 for r in doc["requisitos"] if r["numeral"] != NE)
        citas = f"PDF SHA-256 verificado; {n} citas verificadas en su página"
    texto = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if a.comprobar:
        actual = Path(a.salida).read_text(encoding="utf-8")
        ok = actual == texto
        print(f"{a.salida}: {'igual' if ok else 'DISTINTO'} (sha256_contenido {doc['sha256_contenido']}) · {citas}")
        return 0 if ok else 1
    Path(a.salida).write_text(texto, encoding="utf-8", newline="\n")
    print(f"{a.salida}: sha256_contenido {doc['sha256_contenido']} · {citas}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
