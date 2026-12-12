"""build_marco_normativo_proposito.py — escribe HF_MARCO_NORMATIVO_PROPOSITO.json (R4-NM-2) con su sha256_contenido.

Marco normativo del caudal de diseño según el propósito de la obra: lista cerrada de propósitos y, para cada uno,
autoridad, Tr de diseño, Tr adicionales, métodos hidrológicos exigidos o admitidos, exigencias sobre la información
hidrológica (frecuencia de máximos, registros, calibración, modelación) y sus citas. Solo lectura de las fuentes: este
dato no cambia el motor. Lo que el motor hace hoy y la brecha: docs/hidrologia/R4_NM/MARCO_POR_PROPOSITO.md.

Fuentes (cada una se verifica por SHA-256 contra el MANIFIESTO_SHA256.csv de su carpeta y contra el valor sellado):
  NORMAS_MADS_RONDAS  Guía técnica de criterios para el acotamiento de las rondas hídricas en Colombia (MADS, 2018)
                      y Resolución 957 de 2018, que la adopta.
  NORMAS_AMVA_RONDAS  Decreto 2245 de 2017; Guía nacional de modelación del recurso hídrico para aguas superficiales
                      continentales (MADS, 2018); RespuestaRadicado_020738 (concepto del AMVA, docx).
                      La Guia_Acotamiento..._CP (borrador de consulta pública, mayo de 2017) NO es fuente: solo se
                      registran sus diferencias con la guía de 2018 (verificadas por marcadores de texto).
  HF_REQUISITOS_NORMA_EPM (repo)  propósito alcantarillado_pluvial_epm, por referencia a sus ids, sin duplicar.

Reglas del contenido:
  - Lista cerrada de propósitos (PROPOSITOS) y de campos de regla (CAMPOS).
  - Cada regla cita fuente, numeral, página del PDF (párrafo, en el docx) y una cita textual de menos de 15 palabras;
    si la fuente no lo establece, cita = "no_establecido", exigencia = "no_establecido" y una razón. Nada se supone.
  - El docx no tiene paginación fija: se ubica por el índice (base 1) del elemento w:p en word/document.xml, en orden
    de documento (xml.etree iter). No se transcriben datos personales del docx.

Verificación contra las fuentes (al escribir, obligatoria; con --comprobar, si las fuentes están disponibles):
  SHA-256 y bytes contra manifiesto y valor sellado; número de páginas o párrafos; cada cita en su página o párrafo; en
  la guía MADS, el número impreso de la página; el numeral en esa página o en una de las tres anteriores; los
  términos que el docx no contiene (base de los "no_establecido" del radicado); los marcadores del borrador de 2017.

Uso (desde 07_TOOLBOX):
  $env:HIDROFLOW_DATA_ROOT = 'D:\\HidroFlow\\01_DEM_HIDRO'
  python datos_gobernados/build_marco_normativo_proposito.py [--salida X.json] [--comprobar] [--data-root DIR]
--comprobar no escribe: compara el documento construido con el archivo del repo. Código de salida: 0 bien · 1 distinto
o cita no verificada · 2 error de entrada (fuente ausente al escribir, SHA-256 distinto).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLBOX = HERE.parent
sys.path.insert(0, str(TOOLBOX))

from hf_geo import catalogo_cn as cc  # noqa: E402

ID = "HF_MARCO_NORMATIVO_PROPOSITO"
RUTA = HERE / f"{ID}.json"
RUTA_EPM = HERE / "HF_REQUISITOS_NORMA_EPM.json"
NE = "no_establecido"
MAX_PALABRAS_CITA = 14  # "menos de 15 palabras"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class MarcoError(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------------------ fuentes

FUENTES = {
    "MADS_GUIA_RONDAS_2018": {
        "titulo": "Guía técnica de criterios para el acotamiento de las rondas hídricas en Colombia",
        "entidad": "Ministerio de Ambiente y Desarrollo Sostenible, Dirección de Gestión Integral del Recurso Hídrico",
        "anio": 2018, "tipo": "pdf", "carpeta": "NORMAS_MADS_RONDAS",
        "archivo": "GUIA_ACOTAMIENTO_RONDAS_MADS_2018.pdf",
        "sha256": "179389c12e0de732760c0a7fa80bd7c1e58636e8aa3b00691f90c29afb0c9c47", "bytes": 13786616,
        "paginas_pdf": 160,
        "paginacion": "El número impreso de cada página coincide con la página del PDF (se verifica).",
    },
    "MADS_RESOLUCION_957_2018": {
        "titulo": "Resolución 957 de 2018, por la cual se adopta la Guía técnica de criterios para el acotamiento de "
                  "las rondas hídricas en Colombia",
        "entidad": "Ministerio de Ambiente y Desarrollo Sostenible", "anio": 2018, "tipo": "pdf",
        "carpeta": "NORMAS_MADS_RONDAS", "archivo": "RESOLUCION_957_2018.pdf",
        "sha256": "78b0faa7c2fab7a0e32d190166796b91dfd41621f5373d70c6ce7a8e35307ab2", "bytes": 285585,
        "paginas_pdf": 2,
        "paginacion": "Escaneo con OCR; la página 2 dice «Hoja No. 2». Las citas se verifican sobre la capa OCR.",
    },
    "DECRETO_2245_2017": {
        "titulo": "Decreto 2245 de 2017, por el cual se reglamenta el artículo 206 de la Ley 1450 de 2011 y se adiciona "
                  "una sección al Decreto 1076 de 2015 (acotamiento de rondas hídricas)",
        "entidad": "Presidencia de la República; Ministerio de Ambiente y Desarrollo Sostenible", "anio": 2017,
        "tipo": "pdf", "carpeta": "NORMAS_AMVA_RONDAS", "archivo": "Decreto_2245_29-12-2017-Ronda_Hidrica-a1.pdf",
        "sha256": "dad3ddf91670978399d9e592cb29c345f79743df34e1c5a1054d4bf38ce98bc3", "bytes": 274886,
        "paginas_pdf": 4,
        "paginacion": "Escaneo con OCR; las páginas 2-4 dicen «Hoja No. N». Las citas se verifican sobre la capa OCR.",
    },
    "MADS_GUIA_MODELACION_2018": {
        "titulo": "Guía nacional de modelación del recurso hídrico para aguas superficiales continentales",
        "entidad": "Ministerio de Ambiente y Desarrollo Sostenible, Dirección de Gestión Integral del Recurso Hídrico",
        "anio": 2018, "tipo": "pdf", "carpeta": "NORMAS_AMVA_RONDAS",
        "archivo": "Guía_modelación_Final_ agua superficial continental.pdf",
        "sha256": "1c8138e0dfb4e242fed71682a2d6bccd4ab3b8ca7a1a12738f1520447e67000f", "bytes": 2216410,
        "paginas_pdf": 39,
        "paginacion": "Se cita por página del PDF.",
    },
    "AMVA_RADICADO_020738": {
        "titulo": "Respuesta al radicado 020738 de 2021: concepto técnico sobre el procedimiento de validación de la "
                  "información cartográfica de la red hidrográfica de Medellín con información secundaria",
        "entidad": "Área Metropolitana del Valle de Aburrá, Subdirección de Planeación Integral", "anio": NE,
        "tipo": "docx", "carpeta": "NORMAS_AMVA_RONDAS", "archivo": "RespuestaRadicado_020738.docx",
        "observacion_nombre_archivo": "Copia con nombre corto; el nombre original está en la columna nombre_original "
                                      "del manifiesto. La identidad la fija el SHA-256.",
        "sha256": "3078db9007111dad0821ded59229ea65519f7a4a289f10a78a859e83fdc82395", "bytes": 1322371,
        "parrafos_docx": 328,
        "paginacion": "Sin paginación fija: se cita el índice (base 1) del elemento w:p de word/document.xml. "
                      "El documento no trae fecha de expedición legible en su texto (anio = no_establecido).",
    },
}

FUENTE_EXCLUIDA = {
    "AMVA_GUIA_RONDAS_CP_2017": {
        "titulo": "Guía técnica de criterios para el acotamiento de las rondas hídricas en Colombia (borrador de "
                  "consulta pública, Bogotá, mayo de 2017)",
        "tipo": "pdf", "carpeta": "NORMAS_AMVA_RONDAS", "archivo": "Guia_Acotamiento Rondas_Hidricas_CP_Retiros.pdf",
        "sha256": "1d95c2d07d55e0aac97425add42d02f81b737bd4d4774e3e49d3f6fda15a47a3", "bytes": 7522877,
        "paginas_pdf": 128,
        "motivo_exclusion": "Borrador de consulta pública de 2017; manda la guía adoptada por la Resolución 957 de "
                            "2018. Solo se anotan sus diferencias en lo que toca al caudal de diseño.",
    },
}


# Fuentes del AMVA para el permiso de ocupación de cauces (R4-NM-3). Su SHA-256 y sus bytes NO se teclean aquí: se leen
# del MANIFIESTO_SHA256.csv de su carpeta al construir (o, sin las fuentes, del dato ya sellado) y se recalculan sobre
# el archivo al verificar. La naturaleza (normativa / histórica) es una clasificación propuesta, no una columna del
# manifiesto: el responsable debe confirmarla.
CARPETA_OC = "NORMAS_AMVA_OCUPACION"
_NAT = "propuesta: confirmar con el responsable (el manifiesto no trae columna de naturaleza)"
FUENTES_AMVA = {
    "AMVA_F_GAA_11": {
        "titulo": "Hoja de vida del trámite Permiso de ocupación de cauces, playas y lechos (F-GAA-11, versión 01, "
                  "fecha del formato 13/09/2023)",
        "entidad": "Área Metropolitana del Valle de Aburrá", "anio": 2023, "tipo": "pdf", "carpeta": CARPETA_OC,
        "archivo": "F-GAA-11_Hoja_de_Vida_Ocupacion_Cauces_2024.pdf", "paginas_pdf": 9,
        "naturaleza": "normativa", "clasificacion": _NAT,
        "paginacion": "Se cita por página del PDF (el pie «Página N de 9» coincide).",
        "observacion": "Fuente primaria de los requisitos hidrológicos e hidráulicos del trámite. El archivo se "
                       "llama «2024» pero el formato lleva fecha 13/09/2023.",
    },
    "AMVA_HOJA_VIDA_2023": {
        "titulo": "Hoja de vida del permiso de ocupación de cauces (sin código de formato; versión anterior a "
                  "F-GAA-11)",
        "entidad": "Área Metropolitana del Valle de Aburrá", "anio": 2023, "tipo": "pdf", "carpeta": CARPETA_OC,
        "archivo": "Hoja_de_Vida_Permiso_Ocupacion_Cauces_AMVA.pdf", "paginas_pdf": 8,
        "naturaleza": "historica", "clasificacion": _NAT,
        "paginacion": "Se cita por página del PDF.",
        "observacion": "Solo historia: en los requisitos hidrológicos e hidráulicos coincide con F-GAA-11 (se cita "
                       "como cita adicional donde el texto es el mismo). Difiere en lo administrativo.",
    },
    "AMVA_DIRECTRICES_2019": {
        "titulo": "Directrices y lineamientos para la elaboración de los estudios geológicos, geomorfológicos, "
                  "hidrológicos, hidráulicos, hidrogeológicos y geotécnicos para intervenciones en zonas de ladera, "
                  "en el Valle de Aburrá (Documento Técnico del Acuerdo Metropolitano 009 de 2012; edición PDF de 88 "
                  "páginas)",
        "entidad": "Área Metropolitana del Valle de Aburrá", "anio": 2019, "tipo": "pdf", "carpeta": CARPETA_OC,
        "archivo": "AM009_Directrices_lineamientos_estudios_2019.pdf", "paginas_pdf": 88,
        "naturaleza": "normativa", "clasificacion": _NAT,
        "paginacion": "Se cita por página del PDF (el número impreso al comienzo de la página coincide).",
        "observacion": "Hace parte del Acuerdo 009 de 2012 (art. 2, parágrafo 1). El año 2019 es el de la edición "
                       "del PDF según el manifiesto; el Acuerdo es de 2012.",
    },
    "AMVA_DIRECTRICES_2012_DOC": {
        "titulo": "Documento Técnico, directrices y lineamientos, versión REV-DEFINITIVO (.doc)",
        "entidad": "Área Metropolitana del Valle de Aburrá", "anio": 2012, "tipo": "doc", "carpeta": CARPETA_OC,
        "archivo": "AM009_2012_Documento_Tecnico_Directrices_REV_DEFINITIVO.doc",
        "naturaleza": "normativa", "clasificacion": _NAT, "solo_identidad": True,
        "observacion": "Solo se verifica su identidad (SHA-256 y bytes): no se cita. En el cotejo de R4-NM-3, "
                       "convertido a texto, coincide con el PDF de 2019 en el texto cotejado, salvo la numeración "
                       "de capítulos (4.x frente a 2.x) y guiones de fin de línea.",
    },
    "AMVA_ACUERDO_009_2012": {
        "titulo": "Acuerdo Metropolitano 009 de 2012 (25 de mayo de 2012), copia descargada del portal del AMVA",
        "entidad": "Área Metropolitana del Valle de Aburrá", "anio": 2012, "tipo": "pdf", "carpeta": CARPETA_OC,
        "archivo": "ACUERDO_METROPOLITANO_009_2012.pdf", "paginas_pdf": 13,
        "naturaleza": "normativa", "clasificacion": _NAT, "solo_identidad": True,
        "observacion": "Escaneo sin capa de texto (sin OCR): solo se verifica identidad y número de páginas; no se "
                       "cita. El articulado no aporta reglas cuantitativas de caudal (paginas_hidrologia.csv de la "
                       "carpeta): remite al Documento Técnico.",
    },
    "AMVA_ACUERDO_009_2012_COPIA_ONEDRIVE": {
        "titulo": "Acuerdo Metropolitano 009 de 2012, copia de la carpeta de trabajo del AMVA",
        "entidad": "Área Metropolitana del Valle de Aburrá", "anio": 2012, "tipo": "pdf", "carpeta": CARPETA_OC,
        "archivo": "AM009_2012_Acuerdo_copia_OneDrive.pdf", "paginas_pdf": 13,
        "naturaleza": "normativa", "clasificacion": _NAT, "solo_identidad": True,
        "observacion": "Copia del Acuerdo con archivo distinto al anterior (568 459 frente a 568 450 bytes). Su "
                       "contenido no se comparó con el de la otra copia por costo; las diferencias observadas son "
                       "de encabezado del PDF (versión, ID del trailer y fecha de modificación). No se cita.",
    },
}
FUENTES.update(FUENTES_AMVA)

# Documentos de la carpeta que NO son fuente de reglas: clasificación propuesta (interna). Su identidad se lee del
# manifiesto; no se citan. Documentacion_solicitud_permiso_2024 es un oficio a un solicitante concreto: no se cita.
FUENTES_NO_NORMATIVAS = {
    "Requisitos_Estudios_basicos_diseno_hidraulico_2018.docx": "Documento interno de 2018; pide al menos tres "
        "metodologías, lo que contradice las cuatro del Documento Técnico: no se usa para el número de métodos.",
    "Requisitos_Ocupacion_cauce_tecnicos_2018.docx": "Documento interno de 2018.",
    "Requisitos_minimos_2024.docx": "Texto con forma de respuesta de un asistente; sin autoría institucional.",
    "Anexo2_Propuesta_ocupacion_cauce_2022.pdf": "Propuesta de ajuste de trámites (socialización 2022) que agrega "
        "Tr 2; es una propuesta, no una norma vigente.",
    "Estandarizacion_permiso_ocupacion_cauce_2021.docx": "Lista de enlaces.",
    "Documentacion_solicitud_permiso_2024.pdf": "Oficio dirigido a un solicitante concreto; contiene datos "
        "personales y no se cita ni se transcribe.",
}


# ------------------------------------------------------------------------------------------------- propósitos y campos

PROPOSITOS = {
    "ocupacion_cauce_natural": "Obras que ocupan el cauce de una corriente natural (puentes, pontones, obras "
                               "hidráulicas de vías, captaciones, obras de protección, infraestructura lineal)",
    "acotamiento_ronda_hidrica": "Acotamiento del límite físico de la ronda hídrica (componente hidrológico)",
    "alcantarillado_pluvial_epm": "Redes y canales de drenaje pluvial de EPM (referencia a HF_REQUISITOS_NORMA_EPM)",
}

CAMPOS = {
    "autoridad": "quién exige, aprueba o es competente",
    "alcance": "a qué obras o situaciones aplica",
    "tr_diseno": "período de retorno de diseño",
    "tr_adicional": "período de retorno adicional exigido (por ejemplo, el de la mancha)",
    "metodo_hidrologico": "métodos hidrológicos exigidos o admitidos",
    "informacion_hidrologica": "registros exigidos: longitud, faltantes, antigüedad, calidad",
    "frecuencia_maximos": "análisis de frecuencia de máximos",
    "calibracion_validacion": "calibración y validación de modelos",
    "modelacion_hidraulica": "modelo hidráulico o criterio hidráulico asociado al caudal",
    "numero_metodos_envolvente": "número de métodos hidrológicos o envolvente de métodos",
}

EXIGENCIAS = {"exige": "verbo imperativo (debe, deberá, se deben)",
              "permite": "opción admitida (puede, se pueden, se recomienda)",
              "informa": "dato o hecho presentado sin verbo imperativo",
              NE: "la fuente no lo establece"}


def cita(fuente, numeral, ubicacion, texto) -> dict:
    d = {"fuente": fuente, "numeral": numeral, "cita_textual": texto}
    if FUENTES[fuente]["tipo"] == "docx":
        d["parrafo_docx"] = ubicacion
    else:
        d["pagina_pdf"] = ubicacion
    return d


def regla(id_, campo, exigencia, texto, c=None, *, razon=None, valores=None, notas=None, adicionales=None) -> dict:
    d = {"id": id_, "campo": campo, "exigencia": exigencia if c is not None else NE, "regla": texto,
         "cita": c if c is not None else NE}
    if c is None:
        d["razon"] = razon
    if adicionales:
        d["citas_adicionales"] = adicionales
    if valores is not None:
        d["valores"] = valores
    if notas is not None:
        d["notas"] = notas
    return d


G = "MADS_GUIA_RONDAS_2018"
R957 = "MADS_RESOLUCION_957_2018"
D = "DECRETO_2245_2017"
GM = "MADS_GUIA_MODELACION_2018"
RAD = "AMVA_RADICADO_020738"

NE_FUENTES = ("Ni la guía MADS 2018, ni la Resolución 957, ni el Decreto 2245, ni la guía de modelación, ni el "
              "radicado 020738 lo establecen")

# Párrafos del radicado (índices w:p) con lo que el AMVA sí dice; se verifican contra el docx.
RAD_ASUNTO, RAD_ESCALA, RAD_JURISDICCION, RAD_NO_VINCULANTE, RAD_OCUPACIONES, RAD_TRAMOS = 16, 107, 81, 83, 111, 127


def reglas_autoridad_amva(prefijo: str) -> list[dict]:
    return [
        regla(f"{prefijo}-A2", "autoridad", "informa",
              "En Medellín, el AMVA ejerce como autoridad ambiental solo en el perímetro urbano (así lo declara el "
              "propio concepto 020738).",
              cita(RAD, "Naturaleza de la presente respuesta", RAD_JURISDICCION,
                   "ejerce funciones de autoridad ambiental, es decir solo el perímetro urbano")),
    ]


def ocupacion_cauce() -> list[dict]:
    P = "OC"
    return [
        regla(f"{P}-01", "alcance", "exige",
              "El Anexo III de la guía fija criterios mínimos para el uso y la ocupación de los cauces cuando la "
              "ocupación también afecta la ronda hídrica.",
              cita(G, "Anexo III", 158, "ocupación de los cauces, cuando esta ocupación también afecte la ronda")),
        regla(f"{P}-02", "alcance", NE,
              "Ocupación de un cauce natural que no afecta la ronda: criterios de caudal de diseño.",
              razon=NE_FUENTES + ". El Anexo III solo cubre la ocupación que también afecta la ronda; el régimen del "
                    "permiso de ocupación de cauce no está entre las fuentes leídas."),
        regla(f"{P}-A1", "autoridad", "exige",
              "Las obras de captación deben respetar el caudal ambiental que fije la Autoridad Ambiental competente; "
              "la guía no nombra otra autoridad para el caudal de diseño de la ocupación.",
              cita(G, "Anexo III", 159, "que se respete el caudal ambiental en los términos establecidos")),
        *reglas_autoridad_amva(P),
        regla(f"{P}-A3", "autoridad", "informa",
              "El AMVA menciona los trámites de ocupación de cauce como una de las razones por las que los usuarios "
              "necesitan claridad sobre el alineamiento de las quebradas; no fija criterios de caudal para ellos.",
              cita(RAD, "Concepto general del documento", RAD_OCUPACIONES,
                   "solicitudes de trámites de ocupaciones de cauce y de licencias urbanísticas")),
        regla(f"{P}-03", "tr_diseno", "exige",
              "Puentes, pontones y obras hidráulicas de vías e infraestructura de transporte: todas las estructuras "
              "hidráulicas se diseñan para el paso del caudal máximo de 100 años, con los criterios del apartado 6.1.2.",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "paso de caudales máximos correspondientes al período de retorno de 100 años"),
              valores={"tr_anios": 100, "obras": "estructuras hidráulicas de infraestructura vial, de transporte y "
                                                 "portuaria"}),
        regla(f"{P}-04", "tr_adicional", "exige",
              "Vías e infraestructura de transporte o portuaria que ocupan longitudinalmente el cauce y sus riberas: "
              "como mínimo fuera de la mancha de inundación del caudal máximo de 15 años (componente hidrológico).",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "por fuera de la mancha de inundación del caudal máximo de los 15 años"),
              valores={"tr_anios": 15, "uso": "mancha de inundación (límite de localización)"}),
        regla(f"{P}-05", "tr_adicional", "permite",
              "Para la misma infraestructura lineal, la evaluación puede tomar como referencia las crecientes de 100 "
              "años con los criterios de 6.1.2, o la ronda hídrica.",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "las crecientes con período de retorno de 100 años bajo los criterios establecidos"),
              valores={"tr_anios": 100, "uso": "referencia de evaluación"}),
        regla(f"{P}-06", "tr_diseno", NE,
              "Obras de captación o presas: período de retorno de diseño.",
              razon="El Anexo III exige continuidad del transporte de sedimentos y respeto del caudal ambiental, pero "
                    "no da período de retorno para estas obras."),
        regla(f"{P}-07", "alcance", "exige",
              "Obras de protección hidráulica: se hacen por fuera de la ronda hídrica; la guía no les asigna período "
              "de retorno.",
              cita(G, "Anexo III (obras de protección)", 158, "se deben hacer por fuera de la ronda hídrica")),
        regla(f"{P}-08", "metodo_hidrologico", "exige",
              "El caudal de 100 años se obtiene con los criterios del apartado 6.1.2 (componente hidrológico de la "
              "ronda): los métodos son los del propósito acotamiento_ronda_hidrica (AR-M1 a AR-M5).",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "bajo los criterios ya establecidos en el apartado 6.1.2")),
        regla(f"{P}-09", "informacion_hidrologica", "exige",
              "Por la remisión al apartado 6.1.2, rigen las exigencias de información del propósito "
              "acotamiento_ronda_hidrica (AR-I1 a AR-I3).",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "bajo los criterios ya establecidos en el apartado 6.1.2")),
        regla(f"{P}-11", "frecuencia_maximos", "exige",
              "Por la remisión al apartado 6.1.2 rige el análisis de frecuencia del propósito "
              "acotamiento_ronda_hidrica (AR-F1 a AR-F3).",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "bajo los criterios ya establecidos en el apartado 6.1.2"),
              notas="Exigencia por remisión: el Anexo III no repite el contenido de 6.1.2.2.2."),
        regla(f"{P}-12", "calibracion_validacion", "exige",
              "Por la remisión al apartado 6.1.2 rigen la calibración y la validación del propósito "
              "acotamiento_ronda_hidrica (AR-C1 a AR-C3).",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "bajo los criterios ya establecidos en el apartado 6.1.2"),
              notas="Exigencia por remisión: el Anexo III no repite el contenido de 6.1.2.2.1.4."),
        regla(f"{P}-13", "modelacion_hidraulica", "exige",
              "La separación de pilas debe permitir la continuidad del transporte de agua y sedimentos para el "
              "criterio de diseño escogido; por la remisión a 6.1.2 rige el modelo hidráulico de AR-H3 y AR-H4.",
              cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)", 159,
                   "La distancia entre las pilas de los puentes debe permitir la continuidad"),
              adicionales=[cita(G, "Anexo III (ocupación del cauce por infraestructura vial, transporte y portuaria)",
                                159, "bajo los criterios ya establecidos en el apartado 6.1.2")]),
        regla(f"{P}-10", "numero_metodos_envolvente", NE,
              "Número de métodos hidrológicos o envolvente de métodos para el caudal de diseño de la ocupación.",
              razon=NE_FUENTES + "."),
    ]


FG, H23, DT = "AMVA_F_GAA_11", "AMVA_HOJA_VIDA_2023", "AMVA_DIRECTRICES_2019"
NUM_EST = "6.1 Estudios técnicos"
NUM_EST23 = "6.1. Estudios técnicos"   # la hoja de 2023 numera «6.1.»
NUM_DESC = "2. Descripción del Trámite o Servicio"
NUM_DT_HID = "Estudio hidrológico"
NUM_DT_CAUCES = "Consideraciones específicas para intervención de cauces"
# Lista de Tr del estudio hidrológico de F-GAA-11 (p. 3): es la que el motor calcula (hf_hydro_cli.cjs, Trs).
TR_ESTUDIO_AMVA = [2.33, 5, 10, 25, 50, 100]


def reglas_amva() -> list[dict]:
    """Reglas del AMVA como autoridad del permiso de ocupación de cauces en el perímetro urbano de Medellín."""
    P = "AMVA"
    return [
        regla(f"{P}-01", "alcance", "exige",
              "Se ocupa el cauce cuando las obras están dentro de la mancha de inundación de Tr 100 años; las obras "
              "aéreas con bases fuera de la mancha igual solicitan permiso para verificar el gálibo.",
              cita(FG, NUM_DESC, 1, "dentro de la mancha de inundación para un período de retorno de 100 años"),
              adicionales=[cita(H23, NUM_DESC, 1, "dentro de la mancha de inundación para un período de retorno de "
                                                   "100 años")],
              valores={"tr_anios": 100, "uso": "criterio de ocupación del cauce (mancha de inundación)"}),
        regla(f"{P}-02", "tr_diseno", "exige",
              "Estudio hidrológico de la cuenca con los caudales de las crecientes de Tr 2,33, 5, 10, 25, 50 y 100 "
              "años.",
              cita(FG, NUM_EST, 3, "crecientes con períodos de retorno de 2.33, 5, 10, 25, 50 y 100 años"),
              adicionales=[cita(H23, NUM_EST23, 3, "crecientes con períodos de retorno de 2.33, 5, 10, 25, 50 y 100 "
                                                 "años")],
              valores={"tr_anios_lista": TR_ESTUDIO_AMVA},
              notas="El segundo viñeto de 6.1 pide el análisis hidrológico para «2,33; 10, 25, 50 y 100 años» y "
                    "omite el Tr 5 de este estudio (inconsistencia interna de F-GAA-11 y de la hoja de 2023)."),
        regla(f"{P}-03", "tr_adicional", "exige",
              "Sección característica del cauce y tipo de flujo, con el análisis hidrológico de las condiciones para "
              "Tr 2,33, 10, 25, 50 y 100 años, considerando la proyección de la ocupación.",
              cita(FG, NUM_EST, 3, "periodo de retorno de 2,33; 10, 25, 50 y 100 años"),
              adicionales=[cita(H23, NUM_EST23, 3, "periodo de retorno de 2,33; 10, 25, 50 y 100 años")],
              valores={"tr_anios_lista": [2.33, 10, 25, 50, 100]}),
        regla(f"{P}-04", "tr_diseno", "exige",
              "Obras hidráulicas en cauces: los estudios hidrológicos deben garantizar que el canal tenga capacidad "
              "para evacuar, al menos, el caudal de Tr 100 años.",
              cita(DT, NUM_DT_CAUCES, 48, "al menos, el caudal correspondiente a un periodo de retorno de 100 años"),
              valores={"tr_minimo_anios": 100, "obras": "obras hidráulicas en cauces"}),
        regla(f"{P}-05", "tr_diseno", "exige",
              "En cauces torrenciales, los caudales de Tr 100 años se mayoran en un 40 % (criterio del POMCA).",
              cita(DT, NUM_DT_HID, 43, "deben ser mayorados en un 40%"),
              valores={"tr_anios": 100, "mayoracion_porcentaje": 40,
                       "condicion": "cauces con características torrenciales"},
              notas="La misma mayoración aparece en la p. 48 («En cauces con comportamiento torrencial se debe "
                    "mayorar en 40%») y en la delimitación de zonas de inundación de amenaza alta."),
        regla(f"{P}-06", "tr_adicional", "exige",
              "Delimitación de zonas de inundación: cauce a banca llena con Tr 10 años; amenaza hídrica alta con "
              "Tr 100 años (mayorado 40 % en cauces torrenciales); amenaza moderada con Tr 500 años.",
              cita(DT, NUM_DT_HID, 43, "amenaza hídrica alta, periodo de retorno de 100 años"),
              adicionales=[cita(DT, NUM_DT_HID, 43, "Cauce a banca llena, periodo de retorno de 10 años"),
                           cita(DT, NUM_DT_HID, 43, "amenaza hídrica moderada, periodo de retorno de 500 años")],
              valores={"tr_anios_lista": [10, 100, 500], "uso": "delimitación de zonas de inundación"}),
        regla(f"{P}-07", "tr_adicional", "exige",
              "Documento Técnico del Acuerdo 009: precipitación efectiva y creciente de diseño para Tr 2,33, 10, 25, "
              "50, 100 y 500 años.",
              cita(DT, NUM_DT_HID, 42, "para los períodos de retorno de 2.33, 10, 25, 50, 100 y 500 años"),
              valores={"tr_anios_lista": [2.33, 10, 25, 50, 100, 500]},
              notas="Esta lista pide Tr 500 y omite el Tr 5; la hoja de vida F-GAA-11 pide Tr 5 y omite Tr 500 "
                    "(AMVA-02). Ninguna de las dos fuentes prevalece sobre la otra en lo que dicen: es una "
                    "diferencia entre fuentes del mismo AMVA que decide el AMVA."),
        regla(f"{P}-08", "numero_metodos_envolvente", "exige",
              "La creciente de diseño se estima con al menos cuatro métodos.",
              cita(DT, NUM_DT_HID, 42, "Estimar, mediante al menos cuatro métodos, la creciente de diseño"),
              valores={"metodos_minimos": 4},
              notas="Contradice la conclusión de R4-NM-2 de que ninguna fuente exige varios métodos: esa conclusión "
                    "no incluía estas fuentes del AMVA. Un documento interno de 2018 del AMVA pide al menos tres "
                    "(no es fuente)."),
        regla(f"{P}-09", "metodo_hidrologico", "exige",
              "El tiempo de concentración se calcula con al menos cuatro métodos y se escoge el promedio, sin los "
              "inapropiados para la morfometría de la cuenca.",
              cita(DT, NUM_DT_HID, 42, "usando al menos, cuatro métodos. Escoger el promedio"),
              valores={"metodos_minimos": 4}),
        regla(f"{P}-10", "metodo_hidrologico", "permite",
              "Un método distinto de los enunciados (ecuación racional, hidrógrafas unitarias, regionalización, "
              "Gradex, índice de creciente, frecuencia de registros, modelos) debe justificarse con teoría, datos y "
              "memorias de cálculo.",
              cita(DT, NUM_DT_HID, 43, "En caso de utilizar un método diferente a los enunciados"),
              notas="Para cauces, F-GAA-11 (6.1) dice además que una metodología distinta «será evaluada por parte "
                    "de la Autoridad Ambiental» (misma redacción en la hoja de 2023)."),
        regla(f"{P}-11", "metodo_hidrologico", "permite",
              "Metodología distinta a la del estudio hidrológico de F-GAA-11: la Autoridad Ambiental la evalúa para "
              "determinar su aceptación.",
              cita(FG, NUM_EST, 3, "ésta será evaluada por parte de la Autoridad Ambiental"),
              adicionales=[cita(H23, NUM_EST23, 3, "ésta será evaluada por parte de la Autoridad Ambiental")]),
        regla(f"{P}-12", "informacion_hidrologica", "exige",
              "El estudio hidrológico debe especificar los elementos asociados (tiempo de concentración, intensidades "
              "de lluvia) y sus suposiciones y criterios.",
              cita(FG, NUM_EST, 3, "debe especificar todos los elementos asociados como tiempo de concentración"),
              adicionales=[cita(H23, NUM_EST23, 3, "debe especificar todos los elementos asociados como tiempo de "
                                                 "concentración")]),
        regla(f"{P}-13", "frecuencia_maximos", "permite",
              "El análisis de frecuencia de registros históricos figura entre los métodos recomendados para caudales "
              "máximos; no se exige.",
              cita(DT, NUM_DT_HID, 43, "análisis de frecuencia de registros históricos")),
        regla(f"{P}-14", "calibracion_validacion", "exige",
              "Se debe presentar la calibración del modelo hidráulico.",
              cita(FG, NUM_EST, 4, "Se debe presentar calibración del modelo hidráulico"),
              adicionales=[cita(H23, NUM_EST23, 3, "Se debe presentar calibración del modelo hidráulico")],
              notas="Es la calibración del modelo hidráulico; para el modelo hidrológico las fuentes del AMVA no "
                    "dicen nada."),
        regla(f"{P}-15", "modelacion_hidraulica", "exige",
              "Análisis de socavación y diseño de sus obras cuando las intervenciones quedan dentro de la mancha de "
              "inundación de los 100 años.",
              cita(FG, NUM_EST, 4, "al interior de la mancha de inundación de los 100 años"),
              adicionales=[cita(H23, NUM_EST23, 3, "al interior de la mancha de inundación de los 100 años")],
              valores={"tr_anios": 100, "uso": "mancha de inundación (socavación)"}),
        regla(f"{P}-16", "tr_diseno", "informa",
              "Tabla 6 (obras de control de escorrentía, canales recolectores y alcantarillados, no cauces): Tr "
              "mínimos de 15, 20, 25 y 100 años según el área tributaria y la complejidad.",
              cita(DT, "Tabla 6", 44, "Periodos de retorno mínimos, en años 15 20 25 100"),
              valores={"tr_minimo_anios_lista": [15, 20, 25, 100], "alcance": "obras de escorrentía, no cauces"},
              notas="Adaptada de RAS 2000. No aplica a la ocupación de cauces."),
        regla(f"{P}-17", "autoridad", "informa",
              "El AMVA solo es autoridad ambiental en Medellín dentro del perímetro urbano: fuera de él no rigen "
              "estas reglas del AMVA.",
              cita(RAD, "Naturaleza de la presente respuesta", RAD_JURISDICCION,
                   "ejerce funciones de autoridad ambiental, es decir solo el perímetro urbano")),
    ]


# Reglas de ocupacion_cauce_natural (MADS) que rigen fuera del perímetro urbano de Medellín.
REGLAS_FUERA_PERIMETRO = ["OC-01", "OC-03", "OC-04", "OC-05", "OC-07", "OC-08", "OC-09", "OC-11", "OC-12", "OC-13"]


def autoridad_por_jurisdiccion() -> dict:
    return {
        "descripcion": "La autoridad que fija el caudal de diseño de la ocupación del cauce depende de dónde está la "
                       "obra. Las reglas del AMVA van aparte de reglas[] porque no son un propósito distinto: el "
                       "motor las lee por jurisdicción.",
        "jurisdicciones": [
            {"id": "suelo_urbano_amva",
             "autoridad": "Área Metropolitana del Valle de Aburrá (AMVA)",
             "aplica": "Obras que ocupan el cauce dentro del perímetro urbano de Medellín, donde el AMVA ejerce como "
                       "autoridad ambiental.",
             "regla_de_jurisdiccion": "AMVA-17",
             "reglas": reglas_amva()},
            {"id": "fuera_del_perimetro_urbano",
             "autoridad": NE,
             "razon": "Las fuentes leídas no nombran la autoridad ambiental fuera del perímetro urbano de Medellín "
                      "ni en otros municipios; solo dicen que el AMVA no lo es fuera del perímetro (AMVA-17).",
             "reglas_vigentes": REGLAS_FUERA_PERIMETRO,
             "nota": "Rigen las reglas MADS de ocupacion_cauce_natural indicadas (guía de acotamiento de rondas "
                     "hídricas 2018, Anexo III)."},
        ],
    }


def acotamiento_ronda() -> list[dict]:
    P = "AR"
    return [
        regla(f"{P}-A1", "autoridad", "exige",
              "Las Autoridades Ambientales competentes realizan los estudios de acotamiento de las rondas hídricas en "
              "su jurisdicción, con los criterios técnicos del decreto.",
              cita(D, "Art. 2.2.3.2.3A.1", 2,
                   "las Autoridades Ambientales competentes realizarán los estudios para el acotamiento")),
        regla(f"{P}-A2", "autoridad", "exige",
              "La Resolución 957 de 2018 adopta la guía técnica, que forma parte integral de la resolución, y las "
              "Autoridades Ambientales la aplican.",
              cita(R957, "Artículo 1", 1,
                   "en adelante la Guía, la cual forma parte integral de la presente resolución"),
              adicionales=[cita(R957, "Artículo 1", 2,
                                "Las Autoridades Ambientales aplicarán lo dispuesto en la presente Guía")]),
        {**reglas_autoridad_amva(P)[0], "id": f"{P}-A3"},
        regla(f"{P}-01", "alcance", "exige",
              "El límite físico de la ronda es la envolvente de la superposición de, como mínimo, los criterios "
              "geomorfológico, hidrológico y ecosistémico. Es una envolvente de criterios, no de métodos hidrológicos.",
              cita(D, "Art. 2.2.3.2.3A.3, num. 2", 3,
                   "la envolvente que genera la superposición de mínimo los siguientes criterios")),
        regla(f"{P}-02", "alcance", "exige",
              "Criterio hidrológico del decreto: la zona ocupada por el cuerpo de agua en las inundaciones más "
              "frecuentes, según la variabilidad intra- e interanual y el grado de alteración morfológica.",
              cita(D, "Art. 2.2.3.2.3A.3, num. 2, lit. b", 3, "durante los eventos de inundaciones más frecuentes"),
              adicionales=[cita(D, "Art. 2.2.3.2.3A.3, num. 2, lit. b", 3,
                                "considerando el grado de alteración morfológica del cuerpo de agua")]),
        regla(f"{P}-03", "alcance", "informa",
              "El desarrollo de los criterios técnicos del decreto queda en la guía técnica que expida el MADS.",
              cita(D, "Art. 2.2.3.2.3A.3, parágrafo", 4,
                   "El desarrollo de los criterios técnicos de que trata el presente artículo")),
        # ---------------------------------------------------------------------------------------- períodos de retorno
        regla(f"{P}-T1", "tr_diseno", "informa",
              "Las crecidas de una temporada «normal» de La Niña se asocian a un período de retorno de 15 años.",
              cita(G, "6.1.2.1", 87, "se pueden asociar a una crecida con un período de retorno de 15 años"),
              valores={"tr_anios": 15}),
        regla(f"{P}-T2", "tr_diseno", "permite",
              "Sistemas lóticos sin modificaciones considerables en su morfología: el límite del componente "
              "hidrológico se puede definir por el nivel de aguas máximas de Tr 15 años.",
              cita(G, "6.1.2.1.1", 87, "aguas máximas de un evento con un período de retorno de 15 años"),
              valores={"tr_anios": 15, "caso": "lotico_sin_modificaciones"}),
        regla(f"{P}-T3", "tr_diseno", "exige",
              "Donde los períodos húmedos los modulan fenómenos distintos de La Niña, la Autoridad Ambiental debe "
              "considerar el Tr representativo de ese fenómeno si es mayor de 15 años.",
              cita(G, "6.1.2.1", 87, "deberá considerar el período de retorno representativo para dicho fenómeno"),
              valores={"tr_minimo_anios": 15}),
        regla(f"{P}-T4", "tr_diseno", "exige",
              "Sistemas lóticos con modificaciones considerables (presas, muros, diques; típicamente tramos urbanos): "
              "el componente hidrológico es la zona de flujo preferente para al menos Tr 100 años.",
              cita(G, "6.1.2.1.2", 88, "al menos con 100 años de período de retorno"),
              valores={"tr_minimo_anios": 100, "caso": "lotico_con_modificaciones"}),
        regla(f"{P}-T5", "tr_diseno", "exige",
              "Sistemas lénticos: área necesaria para las inundaciones de Tr 15 años con la morfología natural (sin "
              "considerar muros ni diques).",
              cita(G, "6.1.2.1.3", 89, "inundaciones con un período de retorno de 15 años"),
              valores={"tr_anios": 15, "caso": "lentico"}),
        regla(f"{P}-T6", "tr_adicional", "exige",
              "Cuerpos de agua controlados por el nivel del mar: el componente hidrológico considera el ascenso futuro "
              "del nivel del mar a un horizonte de 100 años.",
              cita(G, "6.1.2.1.4", 89, "incremento futuro del nivel del mar para un horizonte de 100 años"),
              valores={"horizonte_anios": 100, "caso": "dinamica_marina"}),
        regla(f"{P}-T7", "tr_adicional", "exige",
              "Avenidas torrenciales, flujos densos o hiperconcentrados: se aplica lo del componente geomorfológico; "
              "la guía no les asigna un período de retorno propio.",
              cita(G, "6.1.2.1", 87, "deberá considerarse lo establecido en el componente geomorfológico")),
        # ----------------------------------------------------------------------------------------- criterio hidráulico
        regla(f"{P}-H1", "modelacion_hidraulica", "exige",
              "Vía de intenso desagüe (lóticos con modificaciones): para Tr 100 en condiciones alteradas, sobreelevación "
              "menor de 30 cm y aumento de velocidad menor del 10 % frente a la condición sin alteración.",
              cita(G, "6.1.2.1.2", 88, "mayor a 30 centímetros ni se incremente en más del 10% la velocidad"),
              valores={"tr_anios": 100, "sobreelevacion_max_cm": 30, "aumento_velocidad_max_pct": 10}),
        regla(f"{P}-H2", "modelacion_hidraulica", "exige",
              "Zona de inundación peligrosa (Tr 100, sin alteración): lámina ≥ 0,5 m, o velocidad ≥ 0,5 m/s, o su "
              "producto ≥ 0,5 m²/s.",
              cita(G, "6.1.2.1.2", 88, "la lámina de agua sea mayor o igual a 0.5m"),
              valores={"tr_anios": 100, "lamina_min_cm": 50, "velocidad_min_cm_s": 50, "producto_min_cm2_s": 5000}),
        regla(f"{P}-H3", "modelacion_hidraulica", "permite",
              "Modelo hidráulico o hidrodinámico, unidimensional en tramos de montaña e híbrido o bidimensional en "
              "llanuras, para los Tr de interés (15 o 100 años).",
              cita(G, "6.1.2.2.3", 98, "eventos con los períodos de retorno de interés (15 o 100 años)"),
              adicionales=[cita(G, "6.1.2.2.3", 98, "será unidimensional en aquellos tamos de ríos")]),
        regla(f"{P}-H4", "modelacion_hidraulica", "exige",
              "La evaluación del modelo hidráulico se hace con información de eventos históricos (niveles, extensión, "
              "velocidades y registros de estaciones).",
              cita(G, "6.1.2.2.3", 101, "se debe contar con información de eventos históricos")),
        regla(f"{P}-H5", "modelacion_hidraulica", "exige",
              "Resolución horizontal mínima 1:2000 en zonas urbanas o de expansión y 1:5000 en zonas rurales; vertical "
              "10 cm (urbana) y 20 cm (rural).",
              cita(G, "6.1.2.2", 90,
                   "la resolución horizontal de la cartografía debe ser la de una escala de 1:2000"),
              valores={"escala_urbana": "1:2000", "escala_rural": "1:5000", "vertical_urbana_cm": 10,
                       "vertical_rural_cm": 20}),
        # -------------------------------------------------------------------------------------------------- métodos
        regla(f"{P}-M1", "metodo_hidrologico", "informa",
              "Con registros sistemáticos de niveles o caudales de 100 años se puede derivar directamente el evento de "
              "Tr 100.",
              cita(G, "6.1.2.2.1.4", 95, "registros sistemáticos de niveles o caudales de una longitud de 100 años")),
        regla(f"{P}-M2", "metodo_hidrologico", "permite",
              "Con al menos 15 años de niveles o caudales diarios se pueden usar modelos lluvia-escorrentía para los "
              "caudales máximos, con distribuciones de probabilidad de extremos.",
              cita(G, "6.1.2.2.1.4", 95,
                   "modelos de transformación de lluvia en escorrentía para la obtención de caudales máximos")),
        regla(f"{P}-M3", "metodo_hidrologico", "permite",
              "En toda la red de drenaje: modelo lluvia-escorrentía con las lluvias del Tr de interés, bajo distintas "
              "condiciones de humedad antecedente y el escenario promedio más desfavorable.",
              cita(G, "6.1.2.2.1.4", 95, "considerando el escenario promedio más desfavorable")),
        regla(f"{P}-M4", "metodo_hidrologico", "exige",
              "Sin información de lluvia ni de caudal en la cuenca: técnicas de modelación en cuencas no "
              "instrumentadas (Blöschl et al., 2013).",
              cita(G, "6.1.2.2.1.4", 95, "técnicas de modelación en cuencas no instrumentadas")),
        regla(f"{P}-M5", "metodo_hidrologico", "exige",
              "Información no sistemática (testimonios, huellas): enfoques que integren eventos sistemáticos y no "
              "sistemáticos en el análisis de frecuencia.",
              cita(G, "6.1.2.2.2", 97,
                   "se deben aplicar enfoques que integren información de eventos de tipo sistemática")),
        regla(f"{P}-M6", "numero_metodos_envolvente", NE,
              "Número mínimo de métodos hidrológicos o envolvente de métodos para el caudal de Tr 15 o 100.",
              razon=NE_FUENTES + ". La envolvente del decreto (AR-01) es de criterios geomorfológico, hidrológico y "
                    "ecosistémico, no de métodos hidrológicos."),
        # ----------------------------------------------------------------------------------------------- información
        regla(f"{P}-I1", "informacion_hidrologica", "exige",
              "Series hidroclimáticas diarias de al menos 15 años con menos del 10 % de faltantes, en la cuenca "
              "(niveles de zona y subzona hidrográfica), de las redes del IDEAM y regionales.",
              cita(G, "6.1.2.2.1.1", 91, "superiores a 15 años y porcentaje de datos faltantes menor al 10%"),
              adicionales=[cita(G, "4.2.2.3", 47, "registros sistemáticos en una longitud no inferior a 15 años")],
              valores={"longitud_min_anios": 15, "faltantes_max_pct": 10, "escala": "diaria"}),
        regla(f"{P}-I2", "informacion_hidrologica", "exige",
              "Los estudios hidrológicos o hidráulicos de los que se tomen caudales máximos o niveles no pueden tener "
              "más de cinco años.",
              cita(G, "4.2.2.4", 47, "no deben haber generado la información con un tiempo mayor a cinco años"),
              valores={"antiguedad_max_anios": 5}),
        regla(f"{P}-I3", "informacion_hidrologica", "exige",
              "Si en la cuenca no hay series de 100 años, el requisito para Tr 100 se cumple con al menos 15 años de "
              "registros y modelación (ver AR-M2).",
              cita(G, "6.1.2.2.1.4", 95, "registros sistemáticos de niveles o caudales de una longitud de 100 años"),
              valores={"longitud_min_anios": 15}),
        # ------------------------------------------------------------------------------------- frecuencia y calibración
        regla(f"{P}-F1", "frecuencia_maximos", "exige",
              "Con información sistemática deben probarse varias funciones de distribución y sus pruebas de bondad de "
              "ajuste, y elegir la que mejor representa la muestra.",
              cita(G, "6.1.2.2.2", 96,
                   "deberán probarse diferentes funciones de distribución de probabilidad y las respectivas pruebas de "
                   "bondad")),
        regla(f"{P}-F2", "frecuencia_maximos", "informa",
              "Para caudales máximos en Colombia se ha encontrado adecuada la función Mixta Fréchet Tipo I (Poveda y "
              "Álvarez, 2012), no estacionaria.",
              cita(G, "6.1.2.2.2", 97, "en Colombia la función Mixta Fréchét Tipo I es adecuada"),
              notas="La guía escribe «Fréchét»; la cita conserva la grafía."),
        regla(f"{P}-F3", "frecuencia_maximos", "permite",
              "Pruebas de bondad de ajuste: Kolmogorov-Smirnov y Chi cuadrado; además Anderson-Darling y criterios "
              "bayesiano y de Akaike para elegir la función.",
              cita(G, "6.1.2.2.2", 97, "la Prueba Kolmogorov-Smirnov y la Prueba Chi Cuadrado")),
        regla(f"{P}-C1", "calibracion_validacion", "exige",
              "Los modelos hidrológicos deben estar calibrados y validados, con estándares de aceptabilidad fijados a "
              "priori, representando los hidrogramas de las crecientes máximas.",
              cita(G, "6.1.2.2.1.4", 95, "Los modelos establecidos deberán estar debidamente calibrados y validados")),
        regla(f"{P}-C2", "calibracion_validacion", "permite",
              "Calibración-validación con alguna de las pruebas estándar de Klemeš (1986): división de muestra, cuencas "
              "próximas o pruebas diferenciales.",
              cita(G, "6.1.2.2.1.4", 96, "se puede utilizar alguna de las pruebas estándar sugeridas por")),
        regla(f"{P}-C3", "calibracion_validacion", "permite",
              "Se recomiendan al menos dos criterios cuantitativos de ajuste a la vez (RMSE con r², NSE o RSR).",
              cita(G, "6.1.2.2.1.4", 96, "se recomienda el uso de al menos dos criterios de ajuste cuantitativos"),
              valores={"criterios_min": 2}),
        regla(f"{P}-C4", "calibracion_validacion", "informa",
              "La guía nacional de modelación (2018) trata de modelos de calidad del agua: no da criterios para el "
              "caudal de diseño ni para validar estudios hidrológicos de crecientes.",
              cita(GM, "Presentación", 1,
                   "lineamientos mínimos para la aplicación de modelos matemáticos de simulación de la calidad")),
    ]


def alcantarillado_epm(epm: dict) -> dict:
    ref = {
        "alcance": ["R01"],
        "autoridad": ["R07", "R15", "R45"],
        "tr_diseno": ["R15", "R16", "R17", "R47"],
        "tr_adicional": ["R18", "R19"],
        "metodo_hidrologico": ["R03", "R04", "R05", "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R14"],
        "informacion_hidrologica": ["R20", "R21", "R22", "R24"],
        "frecuencia_maximos": NE,
        "calibracion_validacion": NE,
        "modelacion_hidraulica": ["R17"],
        "numero_metodos_envolvente": ["R13"],
    }
    return {
        "dato": "HF_REQUISITOS_NORMA_EPM",
        "archivo": "07_TOOLBOX/datos_gobernados/HF_REQUISITOS_NORMA_EPM.json",
        "version": epm["version"],
        "sha256_contenido": epm["sha256_contenido"],
        "requisitos_por_campo": ref,
        "notas": {
            "frecuencia_maximos": "GD-AS002 no exige análisis de frecuencia de caudales máximos; R21 y R22 tratan la "
                                  "frecuencia de lluvias (IDF).",
            "calibracion_validacion": "GD-AS002 no trata la calibración de modelos; R10 exige mediciones de campo solo "
                                      "para el hidrograma unitario.",
            "numero_metodos_envolvente": "R13 es en sí un no_establecido de la norma EPM.",
        },
    }


def propositos(epm: dict) -> list[dict]:
    return [
        {"id": "ocupacion_cauce_natural", "descripcion": PROPOSITOS["ocupacion_cauce_natural"],
         "reglas": ocupacion_cauce(), "autoridad_por_jurisdiccion": autoridad_por_jurisdiccion()},
        {"id": "acotamiento_ronda_hidrica", "descripcion": PROPOSITOS["acotamiento_ronda_hidrica"],
         "reglas": acotamiento_ronda()},
        {"id": "alcantarillado_pluvial_epm", "descripcion": PROPOSITOS["alcantarillado_pluvial_epm"],
         "referencia": alcantarillado_epm(epm)},
    ]


# --------------------------------------------------------------------------------------------- radicado 020738 (AMVA)

TERMINOS_AUSENTES_RADICADO = ["retorno", "caudal", "envolvente", "modelaci", "frecuencia", "crecient"]


def criterios_radicado() -> dict:
    razon = ("El concepto trata la validación cartográfica de la red hidrográfica de Medellín con información "
             "secundaria (POT, Acuerdo 048 de 2014); en todo el docx (cuerpo, comentarios, notas y encabezados) no "
             "aparecen los términos de terminos_ausentes.")
    temas = ["periodos_de_retorno", "metodos_hidrologicos", "numero_de_metodos", "envolvente",
             "validacion_de_estudios_hidrologicos"]
    return {
        "fuente": RAD,
        "naturaleza": regla("RAD-01", "autoridad", "informa",
                            "El AMVA emite el documento como concepto técnico no vinculante.",
                            cita(RAD, "Naturaleza de la presente respuesta", RAD_NO_VINCULANTE,
                                 "la presente comunicación se remite como un concepto técnico no vinculante")),
        "temas_pedidos": [{"tema": t, "estado": NE, "razon": razon} for t in temas],
        "nota_validacion": "La «validación» que trata el concepto es cartográfica (alineamiento de los tramos de "
                           "la red de drenaje), no de estudios hidrológicos.",
        "terminos_ausentes": TERMINOS_AUSENTES_RADICADO,
        "lo_que_si_establece": [
            regla("RAD-02", "alcance", "informa",
                  "Objeto: concepto sobre el procedimiento municipal de validación de la información cartográfica de "
                  "la red hidrográfica con información secundaria.",
                  cita(RAD, "Asunto", RAD_ASUNTO,
                       "Concepto técnico Procedimiento validación información cartográfica red hidrográfica Medellín")),
            regla("RAD-03", "autoridad", "informa",
                  "Jurisdicción del AMVA en Medellín: solo el perímetro urbano (también en OC-A2 y AR-A3).",
                  cita(RAD, "Naturaleza de la presente respuesta", RAD_JURISDICCION,
                       "ejerce funciones de autoridad ambiental, es decir solo el perímetro urbano")),
            regla("RAD-04", "alcance", "informa",
                  "Lo que el AMVA requiere es la justificación de los tramos de corriente transformados para analizar "
                  "los suelos de protección asociados.",
                  cita(RAD, "Concepto general del documento", RAD_TRAMOS,
                       "requiere en esencia es la justificación de los tramos que han sido transformados")),
            regla("RAD-05", "informacion_hidrologica", "informa",
                  "Para la cartografía que se protocoliza en el POT, la escala 1:2000 es suficiente (información "
                  "cartográfica, no hidrológica).",
                  cita(RAD, "Concepto general del documento", RAD_ESCALA,
                       "con la información a escala 1:2000 es suficiente")),
        ],
    }


# ------------------------------------------------------------------------------------- borrador de 2017 vs guía 2018

DIFERENCIAS_CP_2017 = [
    {"tema": "Tr del componente hidrológico (15 años sin modificaciones; al menos 100 con modificaciones)",
     "diferencia": False, "descripcion": "Mismos períodos de retorno en el borrador y en la guía adoptada.",
     "cp_2017": {"pagina_pdf": 73, "marcador": "al menos con 100 años de período de retorno"},
     "guia_2018": {"pagina_pdf": 88, "numeral": "6.1.2.1.2", "marcador": "al menos con 100 años de período de retorno"}},
    {"tema": "Anexo III: estructuras hidráulicas Tr 100 e infraestructura lineal fuera de la mancha de 15 años",
     "diferencia": False, "descripcion": "Mismo texto en lo que toca a los períodos de retorno.",
     "cp_2017": {"pagina_pdf": 128,
                 "marcador": "paso de caudales máximos correspondientes al período de retorno de 100 años"},
     "guia_2018": {"pagina_pdf": 159, "numeral": "Anexo III",
                   "marcador": "paso de caudales máximos correspondientes al período de retorno de 100 años"}},
    {"tema": "Series de registro: al menos 15 años",
     "diferencia": False, "descripcion": "Misma longitud mínima de registro.",
     "cp_2017": {"pagina_pdf": 47, "marcador": "longitud no inferior a 15 años"},
     "guia_2018": {"pagina_pdf": 47, "numeral": "4.2.2.3", "marcador": "longitud no inferior a 15 años"}},
    {"tema": "Tabla de transectos (ejercicios participativos)",
     "diferencia": True,
     "descripcion": "La primera columna de Tr es «Tr = 100» en el borrador y «Tr = > 50» en la guía de 2018.",
     "cp_2017": {"pagina_pdf": 83, "marcador": "Tr = 100 Tr = 50 Tr = 30 Tr =15"},
     "guia_2018": {"pagina_pdf": 94, "numeral": "6.1.2.2.1.2.3", "marcador": "Tr = > 50 Tr = 50 Tr = 30 Tr =15"}},
    {"tema": "Tr aproximado de un evento histórico a partir de testimonios",
     "diferencia": True,
     "descripcion": "El borrador lo aproxima con el promedio de los intervalos t1 a t4; la guía de 2018, con la "
                    "relación entre los años de registro y el número de intervalos sobre el umbral.",
     "cp_2017": {"pagina_pdf": 84, "marcador": "promedio de los períodos t1, t2, t3 y t4"},
     "guia_2018": {"pagina_pdf": 97, "numeral": "6.1.2.2.2", "marcador": "el número total de años de los registros"}},
    {"tema": "Zona de inundación peligrosa (lámina, velocidad o producto ≥ 0,5 para Tr 100)",
     "diferencia": True,
     "descripcion": "El borrador, en las directrices de manejo, prohíbe obras y el establecimiento de personas donde "
                    "se cumple el criterio. En la guía de 2018 el criterio delimita el área del componente "
                    "hidrológico en 6.1.2.1.2 y la frase de prohibición no aparece en ninguna página (verificado).",
     "cp_2017": {"pagina_pdf": 101, "marcador": "no se permitirá la construcción de obras"},
     "guia_2018": {"pagina_pdf": 88, "numeral": "6.1.2.1.2",
                   "marcador": "100 años de período de retorno en condiciones sin alteración"},
     "ausente_en_guia_2018": "no se permitirá la construcción de obras"},
]


DIFERENCIAS_AMVA = [
    {"tema": "Lista de períodos de retorno de la creciente",
     "reglas": ["AMVA-02", "AMVA-07"],
     "descripcion": "F-GAA-11 pide Tr 2,33, 5, 10, 25, 50 y 100; el Documento Técnico pide 2,33, 10, 25, 50, 100 y "
                    "500. Difieren en el Tr 5 (solo F-GAA-11) y el Tr 500 (solo el Documento Técnico). La lista del "
                    "motor es la de F-GAA-11."},
    {"tema": "Lista interna de F-GAA-11",
     "reglas": ["AMVA-02", "AMVA-03"],
     "descripcion": "El estudio hidrológico de 6.1 incluye el Tr 5; el análisis de las secciones del cauce, en la "
                    "misma sección, no (2,33; 10, 25, 50 y 100). Igual en la hoja de 2023."},
    {"tema": "Número de métodos",
     "reglas": ["AMVA-08"],
     "descripcion": "El Documento Técnico exige al menos cuatro métodos; F-GAA-11 no fija número y deja que la "
                    "autoridad evalúe una metodología distinta (AMVA-11)."},
]


# ------------------------------------------------------------------------------------------------------ documento

def leer_epm() -> dict:
    epm = json.loads(RUTA_EPM.read_text(encoding="utf-8"))
    if epm.get("sha256_contenido") != cc.sha256_contenido(epm):
        raise MarcoError("HF_REQUISITOS_NORMA_EPM: sha256_contenido no corresponde al contenido")
    return epm


def reglas_de(p: dict) -> list[dict]:
    """Reglas de un propósito, con las del AMVA por jurisdicción si las tiene."""
    out = list(p.get("reglas", []))
    for j in p.get("autoridad_por_jurisdiccion", {}).get("jurisdicciones", []):
        out += j.get("reglas", [])
    return out


def resumen(props: list[dict]) -> dict:
    """Resumen por propósito derivado de las reglas (no se escribe a mano)."""
    out = {}
    for p in props:
        if "referencia" in p:
            out[p["id"]] = {"ver": "referencia.requisitos_por_campo de " + p["referencia"]["dato"]}
            continue
        r = {c: sorted({x["id"] for x in p["reglas"] if x["campo"] == c}) for c in CAMPOS}
        trs = lambda c: sorted({x["valores"][k] for x in p["reglas"] if x["campo"] == c and "valores" in x  # noqa
                                for k in ("tr_anios", "tr_minimo_anios") if k in x["valores"]})
        out[p["id"]] = {"tr_diseno_anios": trs("tr_diseno"), "tr_adicionales_anios": trs("tr_adicional"),
                        "reglas_por_campo": r,
                        "campos_no_establecidos": sorted({x["campo"] for x in p["reglas"] if x["cita"] == NE})}
    return out


def documento(sello: dict) -> dict:
    """sello: {clave_fuente_amva: {"sha256", "bytes"}} (del manifiesto o del dato ya sellado)."""
    epm = leer_epm()
    props = propositos(epm)
    return {
        "identificador": ID,
        "version": "1.1",
        "unidad": "R4-NM-3",
        "fecha": "2026-12-11",
        "descripcion": "Marco normativo del caudal de diseño según el propósito de la obra. Solo lectura de las "
                       "fuentes; no cambia el motor. Lo que hace hoy el motor y las brechas: "
                       "docs/hidrologia/R4_NM/MARCO_POR_PROPOSITO.md.",
        "fuentes": {k: {**v, **sello.get(k, {}), "manifiesto": f"{v['carpeta']}/MANIFIESTO_SHA256.csv"}
                    for k, v in FUENTES.items()},
        "fuentes_no_normativas_amva": [{"archivo": a, "carpeta": CARPETA_OC, "naturaleza": "interna",
                                        "clasificacion": _NAT, "nota": n, **sello.get(a, {})}
                                       for a, n in FUENTES_NO_NORMATIVAS.items()],
        "fuente_excluida": {k: {**v, "manifiesto": f"{v['carpeta']}/MANIFIESTO_SHA256.csv"}
                            for k, v in FUENTE_EXCLUIDA.items()},
        "reglas_del_dato": {
            "propositos": "lista cerrada: " + ", ".join(PROPOSITOS),
            "campos": CAMPOS,
            "exigencia": EXIGENCIAS,
            "cita": "fuente, numeral, pagina_pdf (o parrafo_docx) y cita_textual de menos de 15 palabras, copiada de "
                    f"la fuente; si la fuente no lo establece: cita = '{NE}', exigencia = '{NE}' y razón",
            "unidades": "enteros: Tr en años, láminas en cm, velocidades en cm/s, producto en cm²/s",
            "otros_propositos": "No se agregan: el Anexo III distingue tipos de obra (captaciones, protección, "
                                "infraestructura vial), pero todos son ocupación del cauce; van como reglas de "
                                "ocupacion_cauce_natural.",
        },
        "propositos": props,
        "resumen": resumen(props),
        "criterios_amva_radicado_020738": criterios_radicado(),
        "diferencias_borrador_2017": DIFERENCIAS_CP_2017,
        "diferencias_entre_fuentes_amva": DIFERENCIAS_AMVA,
        "cambios": [
            {"version": "1.0", "unidad": "R4-NM-2", "fecha": "2026-12-11",
             "cambio": "Creación: Anexo III y numerales 4.2.2.3, 4.2.2.4, 6.1.2.1 a 6.1.2.2.4 de la guía MADS 2018; "
                       "Resolución 957; Decreto 2245; presentación de la guía de modelación; radicado 020738 completo; "
                       "referencia a HF_REQUISITOS_NORMA_EPM v1.0."},
            {"version": "1.1", "unidad": "R4-NM-3", "fecha": "2026-12-11",
             "cambio": "AMVA como autoridad en ocupacion_cauce_natural dentro del perímetro urbano de Medellín: "
                       "autoridad_por_jurisdiccion con 17 reglas AMVA-01 a AMVA-17 (F-GAA-11, hoja de vida de 2023 "
                       "como cita adicional, Documento Técnico del Acuerdo 009 en su edición PDF de 2019, radicado "
                       "020738). Fuera del perímetro, siguen las reglas MADS. Fuentes nuevas con su SHA-256 leído "
                       "del manifiesto de NORMAS_AMVA_OCUPACION; el resto de reglas y citas de la v1.0 no cambia. "
                       "Corrige R4-NM-2: el Documento Técnico del AMVA sí exige al menos cuatro métodos para la "
                       "creciente de diseño (AMVA-08)."},
        ],
    }


# ----------------------------------------------------------------------------------------------- verificación

def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.replace("\u00a0", " ")).strip()


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def leer_manifiesto(carpeta: Path) -> dict:
    ruta = carpeta / "MANIFIESTO_SHA256.csv"
    if not ruta.exists():
        raise MarcoError(f"falta {ruta}")
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    out = {}
    for r in filas:
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        out[r["archivo"]] = {"sha256": r["sha256"].lower(), "bytes": int(r["bytes"])}
    return out


def verificar_identidad(raiz: Path, f: dict) -> Path:
    carpeta = raiz / f["carpeta"]
    man = leer_manifiesto(carpeta)
    if f["archivo"] not in man:
        raise MarcoError(f"{f['archivo']} no está en {f['carpeta']}/MANIFIESTO_SHA256.csv")
    ruta = carpeta / f["archivo"]
    if not ruta.exists():
        raise MarcoError(f"falta {ruta}")
    sha = sha256_archivo(ruta)
    if sha != man[f["archivo"]]["sha256"] or ruta.stat().st_size != man[f["archivo"]]["bytes"]:
        raise MarcoError(f"SHA-256 o bytes de {f['archivo']} distintos del manifiesto")
    if sha != f["sha256"] or f["bytes"] != man[f["archivo"]]["bytes"]:
        raise MarcoError(f"{f['archivo']}: el archivo del manifiesto no es el sellado en este dato")
    return ruta


def paginas_pdf(ruta: Path, n: int) -> list[str]:
    try:
        import pymupdf  # noqa: PLC0415
    except ImportError as e:  # pragma: no cover
        raise MarcoError("se requiere pymupdf para verificar los PDF") from e
    d = pymupdf.open(ruta)
    if d.page_count != n:
        raise MarcoError(f"{ruta.name} tiene {d.page_count} páginas; se esperaban {n}")
    return [normalizar(p.get_text()) for p in d]


def textos_docx(ruta: Path) -> tuple[list[str], str]:
    """(párrafos w:p del cuerpo, texto de todas las partes: cuerpo, comentarios, notas, encabezados y pies)."""
    z = zipfile.ZipFile(ruta)

    def parrafos(nombre):
        raiz = ET.fromstring(z.read(nombre))
        return [normalizar("".join(t.text or "" for t in p.iter(W + "t"))) for p in raiz.iter(W + "p")]

    cuerpo = parrafos("word/document.xml")
    partes = [n for n in z.namelist() if re.fullmatch(r"word/(comments|footnotes|endnotes|header\d*|footer\d*)\.xml", n)]
    todo = " ".join(cuerpo + [t for n in partes for t in parrafos(n)])
    return cuerpo, todo


def todas_las_citas(doc: dict) -> list[tuple[str, dict]]:
    out = []
    for p in doc["propositos"]:
        for r in reglas_de(p):
            if r["cita"] != NE:
                out += [(r["id"], c) for c in [r["cita"]] + r.get("citas_adicionales", [])]
    rad = doc["criterios_amva_radicado_020738"]
    for r in [rad["naturaleza"]] + rad["lo_que_si_establece"]:
        out.append((r["id"], r["cita"]))
    return out


def verificar_fuentes(raiz: Path, doc: dict) -> list[str]:
    """Errores de la verificación contra las fuentes (lista vacía = todo bien)."""
    textos, errores = {}, []
    for k, f in FUENTES.items():
        # SHA-256 y bytes sellados: los del dato que se verifica (para las fuentes del AMVA no se teclean en el código)
        ruta = verificar_identidad(raiz, {**f, **{c: doc["fuentes"][k][c] for c in ("sha256", "bytes")}})
        if f["tipo"] == "pdf":
            textos[k] = paginas_pdf(ruta, f["paginas_pdf"])
        elif f["tipo"] == "doc":
            continue
        else:
            cuerpo, todo = textos_docx(ruta)
            if len(cuerpo) != f["parrafos_docx"]:
                raise MarcoError(f"{f['archivo']} tiene {len(cuerpo)} párrafos; se esperaban {f['parrafos_docx']}")
            textos[k] = cuerpo
            for t in TERMINOS_AUSENTES_RADICADO:
                if t in todo.lower():
                    errores.append(f"radicado: el término '{t}' sí aparece; revisar los no_establecido")
    for id_, c in todas_las_citas(doc):
        t = textos[c["fuente"]]
        if "parrafo_docx" in c:
            i = c["parrafo_docx"] - 1
            if c["cita_textual"] not in t[i]:
                errores.append(f"{id_}: la cita no está en el párrafo {c['parrafo_docx']}: {c['cita_textual']!r}")
            continue
        i = c["pagina_pdf"] - 1
        if c["cita_textual"] not in t[i]:
            errores.append(f"{id_}: la cita no está en la página {c['pagina_pdf']}: {c['cita_textual']!r}")
        if c["fuente"] == G and not re.search(rf"(?<!\d){c['pagina_pdf']}(?!\d)", t[i][:120]):
            errores.append(f"{id_}: la página {c['pagina_pdf']} de la guía no lleva ese número impreso")
        numeral = re.sub(r"^Art\. ", "", c["numeral"].split(" (")[0].split(",")[0])
        ventana = " ".join(t[max(0, i - 3): i + 1]).lower()
        if c["fuente"] != GM and numeral.lower() not in ventana:
            errores.append(f"{id_}: el numeral {numeral} no aparece en las páginas {max(1, i - 2)}-{i + 1}")
    man = leer_manifiesto(raiz / CARPETA_OC)
    for n in doc["fuentes_no_normativas_amva"]:
        if man.get(n["archivo"]) != {"sha256": n["sha256"], "bytes": n["bytes"]}:
            errores.append(f"{n['archivo']}: SHA-256 o bytes distintos del manifiesto")
    cp = FUENTE_EXCLUIDA["AMVA_GUIA_RONDAS_CP_2017"]
    t_cp = paginas_pdf(verificar_identidad(raiz, cp), cp["paginas_pdf"])
    for d in doc["diferencias_borrador_2017"]:
        if d["cp_2017"]["marcador"] not in t_cp[d["cp_2017"]["pagina_pdf"] - 1]:
            errores.append(f"borrador 2017 p. {d['cp_2017']['pagina_pdf']}: falta {d['cp_2017']['marcador']!r}")
        if d["guia_2018"]["marcador"] not in textos[G][d["guia_2018"]["pagina_pdf"] - 1]:
            errores.append(f"guía 2018 p. {d['guia_2018']['pagina_pdf']}: falta {d['guia_2018']['marcador']!r}")
        if "ausente_en_guia_2018" in d and any(d["ausente_en_guia_2018"] in p for p in textos[G]):
            errores.append(f"guía 2018: sí aparece {d['ausente_en_guia_2018']!r}")
    return errores


def validar_forma(doc: dict, epm: dict | None = None) -> list[str]:
    """Lista cerrada de propósitos y campos; cita o no_establecido en cada regla; referencias EPM válidas."""
    errores = []
    ids_prop = [p["id"] for p in doc["propositos"]]
    if ids_prop != list(PROPOSITOS):
        errores.append(f"propósitos {ids_prop} distintos de la lista cerrada {list(PROPOSITOS)}")
    reglas = [r for p in doc["propositos"] for r in reglas_de(p)]
    rad = doc["criterios_amva_radicado_020738"]
    reglas += [rad["naturaleza"]] + rad["lo_que_si_establece"]
    ids = [r["id"] for r in reglas]
    if len(ids) != len(set(ids)):
        errores.append("ids de regla repetidos")
    for r in reglas:
        if r["campo"] not in CAMPOS:
            errores.append(f"{r['id']}: campo inválido {r['campo']!r}")
        if r["exigencia"] not in EXIGENCIAS:
            errores.append(f"{r['id']}: exigencia inválida {r['exigencia']!r}")
        if r["cita"] == NE:
            if r["exigencia"] != NE or not r.get("razon"):
                errores.append(f"{r['id']}: sin cita exige exigencia = '{NE}' y una razón")
            continue
        if r["exigencia"] == NE:
            errores.append(f"{r['id']}: exigencia no_establecido con cita")
        for c in [r["cita"]] + r.get("citas_adicionales", []):
            if c.get("fuente") not in FUENTES or not c.get("numeral"):
                errores.append(f"{r['id']}: cita sin fuente conocida o sin numeral")
                continue
            ub = c.get("parrafo_docx") if FUENTES[c["fuente"]]["tipo"] == "docx" else c.get("pagina_pdf")
            tope = FUENTES[c["fuente"]].get("paginas_pdf") or FUENTES[c["fuente"]].get("parrafos_docx")
            if not isinstance(ub, int) or not (1 <= ub <= tope):
                errores.append(f"{r['id']}: ubicación inválida en {c['fuente']}")
            if not c.get("cita_textual") or len(c["cita_textual"].split()) > MAX_PALABRAS_CITA:
                errores.append(f"{r['id']}: cita vacía o de 15 palabras o más")
    for p in doc["propositos"]:
        for j in p.get("autoridad_por_jurisdiccion", {}).get("jurisdicciones", []):
            ids_p = {r["id"] for r in p["reglas"]}
            if "reglas" in j and j["regla_de_jurisdiccion"] not in {r["id"] for r in j["reglas"]}:
                errores.append(f"{p['id']}/{j['id']}: falta la regla de jurisdicción")
            if "reglas_vigentes" in j and not set(j["reglas_vigentes"]) <= ids_p:
                errores.append(f"{p['id']}/{j['id']}: reglas_vigentes inexistentes")
        if "reglas" in p:
            faltan = sorted(set(CAMPOS) - {r["campo"] for r in p["reglas"]})
            if faltan:
                errores.append(f"{p['id']}: campos sin regla (ni cita ni no_establecido): {faltan}")
    for t in rad["temas_pedidos"]:
        if t["estado"] != NE or not t.get("razon"):
            errores.append(f"radicado: tema {t['tema']} sin estado no_establecido o sin razón")
    for p in doc["propositos"]:
        if "referencia" not in p:
            continue
        ref = p["referencia"]
        if set(ref["requisitos_por_campo"]) != set(CAMPOS):
            errores.append("alcantarillado_pluvial_epm: requisitos_por_campo no cubre la lista cerrada de campos")
        if epm is not None:
            if (ref["version"], ref["sha256_contenido"]) != (epm["version"], epm["sha256_contenido"]):
                errores.append("alcantarillado_pluvial_epm: versión o sha256_contenido de EPM no coinciden")
            ids_epm = {r["id"] for r in epm["requisitos"]}
            for campo, v in ref["requisitos_por_campo"].items():
                if v != NE and (not v or not set(v) <= ids_epm):
                    errores.append(f"alcantarillado_pluvial_epm: {campo} referencia ids inexistentes {v}")
    return errores


def raiz_por_defecto() -> Path | None:
    r = os.environ.get("HIDROFLOW_DATA_ROOT")
    return Path(r) if r else None


def sello_amva(raiz: Path | None) -> dict:
    """SHA-256 y bytes de las fuentes de NORMAS_AMVA_OCUPACION: del manifiesto si hay fuentes; si no, del dato ya
    sellado (solo para --comprobar sin fuentes). Nunca teclados en el código."""
    nombres = {v["archivo"]: k for k, v in FUENTES_AMVA.items()} | {a: a for a in FUENTES_NO_NORMATIVAS}
    if raiz is not None and (raiz / CARPETA_OC / "MANIFIESTO_SHA256.csv").exists():
        man = leer_manifiesto(raiz / CARPETA_OC)
        faltan = sorted(set(nombres) - set(man))
        if faltan:
            raise MarcoError(f"{CARPETA_OC}/MANIFIESTO_SHA256.csv no trae: {faltan}")
        return {nombres[a]: man[a] for a in nombres}
    if not RUTA.exists():
        raise MarcoError("sin fuentes y sin dato sellado: no hay de dónde leer el SHA-256 de las fuentes del AMVA")
    ant = json.loads(RUTA.read_text(encoding="utf-8"))
    out = {k: {c: ant["fuentes"][k][c] for c in ("sha256", "bytes")} for k in FUENTES_AMVA}
    out |= {n["archivo"]: {"sha256": n["sha256"], "bytes": n["bytes"]} for n in ant["fuentes_no_normativas_amva"]}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"Construye {ID}.json")
    ap.add_argument("--salida", default=str(RUTA))
    ap.add_argument("--comprobar", action="store_true")
    ap.add_argument("--data-root", type=Path, default=None,
                    help="carpeta 01_DEM_HIDRO con NORMAS_MADS_RONDAS y NORMAS_AMVA_RONDAS "
                         "(por defecto $HIDROFLOW_DATA_ROOT)")
    a = ap.parse_args(argv)
    try:
        epm = leer_epm()
        raiz = a.data_root or raiz_por_defecto()
        doc = cc.con_hash(documento(sello_amva(raiz)))
    except MarcoError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    forma = validar_forma(doc, epm)
    if forma:
        for e in forma:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    ok_fuentes = raiz is not None and all((raiz / f["carpeta"] / f["archivo"]).exists() for f in FUENTES.values())
    if not ok_fuentes and not a.comprobar:
        print("ERROR: para escribir se requieren las fuentes (defina HIDROFLOW_DATA_ROOT o --data-root).",
              file=sys.stderr)
        return 2
    citas = "fuentes no disponibles: citas no verificadas"
    if ok_fuentes:
        try:
            errores = verificar_fuentes(raiz, doc)
        except MarcoError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 2
        if errores:
            for e in errores:
                print(f"ERROR: {e}", file=sys.stderr)
            return 1
        citas = (f"{len(FUENTES) + 1} fuentes con SHA-256 verificado; {len(todas_las_citas(doc))} citas y "
                 f"{2 * len(doc['diferencias_borrador_2017'])} marcadores verificados")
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
