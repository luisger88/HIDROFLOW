"""build_frecuencia_criterios.py — escribe HF_FRECUENCIA_CRITERIOS.json (R4-FQ-1) con su sha256_contenido.

Criterios del análisis de frecuencia de caudales máximos anuales y de su contraste con el motor. Se sellan ANTES de
ver ninguna serie de caudal: al escribirlos no se había leído ningún archivo de series (IDEAM DHIME u otra fuente).
Cambiar un valor exige una versión nueva de este archivo y recalcular todo; los resultados con una versión anterior
se conservan como historia.

Unidades enteras, como en los demás datos gobernados: fracciones en milésimas y periodos de retorno en centésimas de
año.

Citas: cada fórmula lleva su fuente primaria publicada. Un localizador (ecuación, tabla, apéndice) que no se pudo
leer en el texto queda con estado "cita_pendiente_verificacion" y localizador null: nunca se supone. La
documentación de software (paquete lmom) sirve para verificar una fórmula, no es la cita.

Uso (desde 07_TOOLBOX):
  python datos_gobernados/build_frecuencia_criterios.py [--salida X.json] [--comprobar]
--comprobar no escribe: compara el documento construido con el archivo del repo. Código de salida: 0 bien · 1 distinto.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLBOX = HERE.parent
sys.path.insert(0, str(TOOLBOX))

from hf_geo import catalogo_cn as cc  # noqa: E402

ID = "HF_FRECUENCIA_CRITERIOS"
RUTA = HERE / f"{ID}.json"
PENDIENTE = "cita_pendiente_verificacion"
LMOM_DOC = "https://cran.r-project.org/web/packages/lmom/refman/lmom.html"

FUENTES = {
    "HOSKING1990": {
        "referencia": "Hosking, J. R. M. (1990). L-moments: analysis and estimation of distributions using linear "
                      "combinations of order statistics. Journal of the Royal Statistical Society, Series B, 52(1), "
                      "105-124. https://doi.org/10.1111/j.2517-6161.1990.tb01775.x",
        "texto_consultado": False,
        "nota": "No se pudo leer el texto: JSTOR exige un desafío de navegador, Wiley devolvió HTTP 403 y OUP solo "
                "muestra el resumen (texto completo con suscripción). Ningún número de ecuación de este artículo "
                "está verificado",
    },
    "HW1997": {
        "referencia": "Hosking, J. R. M. y Wallis, J. R. (1997). Regional Frequency Analysis: An Approach Based on "
                      "L-Moments. Cambridge University Press. ISBN 0-521-43045-3",
        "texto_consultado": False,
        "nota": "El libro no está en disco. La documentación de lmom lo cita solo como 'chap. 2' (teoría de los "
                "momentos L) y 'Appendix' (distribuciones), sin número de subsección ni de ecuación",
    },
    "B17C": {
        "referencia": "England, J. F., Jr., Cohn, T. A., Faber, B. A., Stedinger, J. R., Thomas, W. O., Jr., "
                      "Veilleux, A. G., Kiang, J. E. y Mason, R. R., Jr. (2019). Guidelines for determining flood flow "
                      "frequency — Bulletin 17C. U.S. Geological Survey Techniques and Methods, libro 4, cap. B5. "
                      "https://doi.org/10.3133/tm4B5",
        "texto_consultado": False,
        "nota": "pubs.usgs.gov devolvió HTTP 403 al PDF",
    },
    "MANN1945": {
        "referencia": "Mann, H. B. (1945). Nonparametric tests against trend. Econometrica 13(3), 245-259",
        "texto_consultado": False,
    },
    "KENDALL1975": {
        "referencia": "Kendall, M. G. (1975). Rank Correlation Methods, 4.ª ed. Charles Griffin, Londres",
        "texto_consultado": False,
    },
    "HSS1982": {
        "referencia": "Hirsch, R. M., Slack, J. R. y Smith, R. A. (1982). Techniques of trend analysis for monthly "
                      "water quality data. Water Resources Research 18(1), 107-121",
        "texto_consultado": False,
    },
}


def cita(fuente: str, que: str) -> dict:
    """Cita con localizador por leer en el texto: nunca se supone el número."""
    return {"fuente": fuente, "que": que, "localizador": None, "estado": PENDIENTE}


def documento() -> dict:
    return {
        "identificador": ID,
        "version": "1.0",
        "unidad": "R4-FQ-1",
        "fecha": "2026-12-11",
        "descripcion": "Criterios del análisis de frecuencia de caudales máximos anuales en estaciones hidrométricas "
                       "(Aquarius/DHIME) y de su contraste con el Q_T del motor. Solo criterios: ningún resultado.",
        "fijados_antes_de_resultados": {
            "declaracion": "Todos los valores de este archivo se fijaron antes de leer ninguna serie de caudal. "
                           "Cambiar un valor exige una versión nueva y recalcular todo.",
            "series_leidas_al_fijar": 0,
        },
        "fuentes": FUENTES,
        "politica_de_citas": "Cada fórmula cita su fuente primaria publicada (HOSKING1990) y, además, HW1997 por "
                             "apéndice y ecuación. Un localizador no leído en el texto queda null con estado "
                             f"'{PENDIENTE}'. La documentación de software (lmom, StatLib) solo verifica fórmulas: "
                             "va en 'verificado_con', nunca como cita.",
        "etiquetas": {
            "regla": "a",
            "lista_cerrada": "toda etiqueta de la estación debe estar en una de estas listas; una etiqueta "
                             "desconocida es error (no se infiere nada por el nombre)",
            "pico_serie": {
                "Q_MX_D": {"tipo": "diaria", "contenido": "caudal máximo diario (instantáneo máximo del día)"},
                "CAUDAL_H": {"tipo": "continua", "contenido": "caudal instantáneo u horario"},
            },
            "pico_anual": {
                "Q_MX_A": {"tipo": "anual", "contenido": "caudal máximo anual publicado"},
            },
            "verificacion_completitud": {
                "Q_MX_D": {"tipo": "diaria"},
                "NVLG_CON": {"tipo": "continua", "contenido": "nivel continuo de limnígrafo; solo verifica "
                                                              "completitud, nunca da caudal"},
            },
            "no_admisibles": {
                "exactas": ["Q_MEDIA_D", "HIS_Q_MEDIA_D"],
                "prefijos": ["Q_MN_"],
                "sufijos": ["_M"],
                "texto": "Q_MEDIA_D, HIS_Q_MEDIA_D, Q_MN_* (mínimos) y *_M (mensuales): se descartan y se listan",
            },
            "estado_sin_pico": "no_admisible_solo_media_diaria: la estación no tiene ninguna etiqueta de pico "
                               "(pico_serie o pico_anual)",
            "coeficientes_de_conversion_media_a_pico": "no se usan",
            "origen": "decisión de ingeniería de R4-FQ-1",
            "citas": [cita("B17C", "el análisis de frecuencia de crecientes usa picos anuales instantáneos")],
        },
        "aprobacion": {
            "regla": "b",
            "campo": "aprobacion de cada dato (Aquarius/DHIME); se compara el texto exacto, sin espacios en los "
                     "extremos",
            "admisible": ["1200 - Definitivo"],
            "no_admisibles": ["900 - Preliminar", "1100 - En revisión"],
            "otra": "error (lista cerrada)",
            "no_admisible_tratamiento": "no entra al resultado; se reporta aparte por año y por aprobación (datos y "
                                       "máximo). Un día sin dato Definitivo cuenta como día sin dato",
            "inferencia_por_etiqueta": "prohibida: la aprobación nunca se deduce del nombre de la etiqueta (HIS_ u "
                                       "otro prefijo)",
            "origen": "decisión de ingeniería de R4-FQ-1",
        },
        "anio_valido": {
            "regla": "c",
            "anio": "calendario (1 de enero a 31 de diciembre)",
            "cobertura_anual_milesimas": 850,
            "meses_humedos": [4, 5, 10, 11],
            "cobertura_mensual_milesimas": 800,
            "dia_con_dato": {
                "diaria": "Q_MX_D y demás series diarias: el día tiene valor con aprobación Definitivo",
                "CAUDAL_H": {
                    "regla": "el día cuenta si al menos 20 de sus 24 horas tienen al menos un dato Definitivo (hora "
                             "= HH de la marca de tiempo del dato); es el 80 % de la regla mensual aplicado a la hora",
                    "horas_minimas": 20,
                    "horas_dia": 24,
                },
                "NVLG_CON": {
                    "regla": "registro irregular: el día cuenta si el mayor intervalo sin dato Definitivo dentro del "
                             "día no pasa de 3 h (≤ 180 min, medido al segundo). Los intervalos incluyen el tramo desde "
                             "las 00:00 hasta el primer dato Definitivo y desde el último hasta las 24:00. Un día sin "
                             "dato Definitivo tiene un intervalo de 24 h",
                    "hueco_maximo_min": 180,
                },
                "dia_que_no_cuenta": "es un día sin dato: no suma a la cobertura y sus valores no entran al máximo "
                                     "anual",
                "hora_legal": {
                    "zona": "UTC-05:00",
                    "desfase_min": -300,
                    "regla": "el día, la hora HH y el año calendario se cortan en hora legal de Colombia (UTC−05:00, "
                             "sin horario de verano). Toda marca de tiempo (fecha_hora) debe traer desfase explícito "
                             "(p. ej. 'Z', '+00:00', '-05:00') y se convierte a UTC−05:00 antes de asignarla al día y "
                             "a la hora; una marca sin desfase es error. Las series diarias (fecha AAAA-MM-DD) ya "
                             "vienen por día legal",
                    "ejemplo": "2021-03-10T04:30Z = 2021-03-09T23:30-05:00: pertenece al 9 de marzo, hora 23",
                },
                "origen": "decisión de ingeniería de R4-FQ-1 (sin fuente bibliográfica)",
            },
            "comparacion": "1000·días_con_dato ≥ umbral_milesimas·días_del_periodo (año de 365 o 366 días)",
            "motivo_meses": "temporadas húmedas bimodales del valle de Aburrá (abril-mayo y octubre-noviembre)",
            "origen": "decisión de ingeniería de R4-FQ-1 (sin fuente bibliográfica)",
        },
        "maximo_anual": {
            "regla": "k",
            "calculo": "el motor calcula el máximo anual desde Q_MX_D (mayor valor diario Definitivo del año) o, si "
                       "Q_MX_D no da año válido, desde CAUDAL_H (mayor valor Definitivo del año)",
            "orden": ["Q_MX_D", "CAUDAL_H", "Q_MX_A"],
            "q_mx_a": "Q_MX_A Definitivo solo se admite si ese mismo año pasa la regla c en Q_MX_D o en NVLG_CON "
                      "de la misma estación; si no hay con qué verificarlo, el año queda "
                      "'sin_verificacion_completitud' y no entra",
            "estados_anio": ["valido", "no_valido", "sin_verificacion_completitud"],
            "origen": "decisión de ingeniería de R4-FQ-1",
        },
        "longitud": {
            "regla": "d",
            "n_minimo_anios_validos": 15,
            "estado_si_no_cumple": "insuficiente",
            "extrapolado": "un cuantil con T > 2·n (n = años válidos) se marca extrapolado; se calcula igual",
            "factor_extrapolacion": 2,
            "origen": "decisión de ingeniería de R4-FQ-1",
        },
        "estacionariedad": {
            "regla": "e",
            "prueba": "Mann-Kendall sobre los máximos anuales de los años válidos en orden cronológico",
            "estadistico": "S = Σ_{i<j} signo(x_j − x_i)",
            "varianza": "Var(S) = [n(n−1)(2n+5) − Σ_t t(t−1)(2t+5)]/18, t = tamaño de cada grupo de empates",
            "z": "Z = (S−1)/√Var si S > 0; 0 si S = 0; (S+1)/√Var si S < 0",
            "colas": 2,
            "alfa_milesimas": 50,
            "decision": "significativa si p = 2·(1 − Φ(|Z|)) < 0,050",
            "estado_si_significativa": "no_estacionaria",
            "consecuencia": "la serie no se usa para el contraste",
            "citas": [cita("MANN1945", "estadístico S"), cita("KENDALL1975", "distribución normal de S"),
                      cita("HSS1982", "varianza con empates y corrección de continuidad")],
            "origen": "umbral del 5 % a dos colas: decisión de ingeniería de R4-FQ-1",
        },
        "momentos_l": {
            "estimadores": "PWM muestrales insesgados sobre la muestra ordenada x_(1) ≤ … ≤ x_(n): "
                           "b0 = (1/n)Σ x_(j); b1 = (1/n)Σ_{j=2..n} (j−1)/(n−1)·x_(j); "
                           "b2 = (1/n)Σ_{j=3..n} (j−1)(j−2)/((n−1)(n−2))·x_(j)",
            "momentos": "l1 = b0; l2 = 2b1 − b0; l3 = 6b2 − 6b1 + b0; t3 = l3/l2",
            "citas": [cita("HOSKING1990", "PWM muestrales insesgados b_r"),
                      cita("HOSKING1990", "momentos L muestrales l_r en función de b_r"),
                      cita("HW1997", "cap. 2, momentos L muestrales")],
            "verificado_con": "pruebas: definición de los momentos L muestrales como estadísticos U (pares y ternas)",
        },
        "ajuste": {
            "regla": "f",
            "metodo": "momentos L",
            "gev": {
                "funcion_cuantil": "x(F) = ξ + α·[1 − (−ln F)^k]/k (k > 0 cola superior acotada); k = 0 es Gumbel",
                "momentos_l": "λ1 = ξ + α[1 − Γ(1+k)]/k; λ2 = α(1 − 2^−k)Γ(1+k)/k; "
                              "τ3 = 2(1 − 3^−k)/(1 − 2^−k) − 3",
                "estimacion": "k es la raíz de τ3(k) = t3 (τ3 decrece con k), resuelta por bisección hasta "
                              "|Δk| < 1e-12; α = l2·k/[(1 − 2^−k)Γ(1+k)]; ξ = l1 − α[1 − Γ(1+k)]/k",
                "k_rango_milesimas": [-990, 50000],
                "fuera_de_rango": "muestra original: error; réplica bootstrap: k se lleva al extremo del rango y se "
                                  "cuenta en la salida",
                "citas": [cita("HOSKING1990", "momentos L de la GEV y función cuantil"),
                          cita("HW1997", "Apéndice, distribución generalizada de valores extremos: función cuantil, "
                                         "momentos L y estimación")],
                "verificado_con": f"función cuantil y convención de signo de k: documentación de lmom ({LMOM_DOC}, "
                                  "quagev); momentos L y estimación: pruebas con k = 0 y k = 1 en forma cerrada",
            },
            "gumbel": {
                "funcion_cuantil": "x(F) = ξ − α·ln(−ln F)",
                "estimacion": "α = l2/ln 2; ξ = l1 − γα, γ = 0,5772156649015329 (constante de Euler)",
                "citas": [cita("HOSKING1990", "momentos L de la Gumbel"),
                          cita("HW1997", "Apéndice, distribución de Gumbel: función cuantil, momentos L y "
                                         "estimación")],
                "verificado_con": f"función cuantil: documentación de lmom ({LMOM_DOC}, quagum); estimación: prueba "
                                  "en forma cerrada",
            },
            "eleccion": "Gumbel si el IC90 bootstrap del k de la GEV incluye 0 (extremos incluidos); si no, GEV",
            "origen": "regla de elección: decisión de ingeniería de R4-FQ-1",
        },
        "incertidumbre": {
            "regla": "g",
            "metodo": "bootstrap paramétrico",
            "replicas": 2000,
            "semilla": 20261211,
            "generador": "numpy.random.default_rng (PCG64)",
            "flujos": "IC de k: default_rng(semilla), réplicas desde la GEV ajustada y reajuste GEV. IC de cuantiles: "
                      "default_rng(semilla + 1), réplicas desde la distribución elegida y reajuste de la misma",
            "simulacion": "cada réplica: n uniformes U(0,1) en una matriz réplicas × n (fila = réplica) y "
                          "x = x(U) con la función cuantil ajustada",
            "intervalo": "IC90 por percentiles 5 y 95 de las réplicas (numpy.quantile, método 'linear')",
            "confianza_milesimas": 900,
            "origen": "decisión de ingeniería de R4-FQ-1",
        },
        "cuantiles": {
            "regla": "h",
            "periodos_retorno_centesimas": [233, 500, 1000, 2500, 5000, 10000],
            "probabilidad": "F = 1 − 1/T",
        },
        "contraste": {
            "regla": "i",
            "q_motor": "el Q_T del motor se calcula en la cuenca delimitada por el propio motor en la coordenada de la "
                       "estación (origen de cuenca 'delimitada_por_el_motor', con coordenada y cuenca.geojson); "
                       "cualquier otro origen es error",
            "dominio_motor": {
                "regla": "l",
                "texto": "la cuenca de la estación queda fuera del dominio de las IDF gobernadas del motor cuando "
                         "hf_geo.thiessen_idf.calcular_pesos la rechaza con la red HF_IDF_RED_EPM_2024: fracción de "
                         "la cuenca fuera del dominio > umbral_error_fraccion_fuera de ese dato gobernado, o sin "
                         "intersección. Entonces no hay contraste, aunque la serie sea suficiente",
                "red_idf": "07_TOOLBOX/datos_gobernados/HF_IDF_RED_EPM_2024.json",
                "estado": "fuera_de_dominio_motor",
                "origen": "decisión de ingeniería de R4-FQ-1; la regla del dominio es la del motor (R4-C2b-2)",
            },
            "estados": {
                "compatible": "Q_T del motor dentro del IC90 (extremos incluidos)",
                "motor_sobreestima": "Q_T del motor por encima del extremo superior del IC90",
                "motor_subestima": "Q_T del motor por debajo del extremo inferior del IC90",
                "insuficiente": "menos de n_minimo_anios_validos años válidos",
                "no_estacionaria": "Mann-Kendall significativa",
                "no_admisible_solo_media_diaria": "la estación no tiene ninguna etiqueta de pico admisible",
                "fuera_de_dominio_motor": "la cuenca de la estación queda fuera del dominio de las IDF gobernadas",
            },
            "precedencia": ["no_admisible_solo_media_diaria", "insuficiente", "no_estacionaria",
                            "fuera_de_dominio_motor", "compatible | motor_sobreestima | motor_subestima"],
            "por_periodo": "con serie admisible, suficiente y estacionaria y cuenca dentro del dominio, el estado se "
                           "calcula para cada T con Q_T del motor; un T extrapolado conserva su marca",
            "serie_apta": "una serie admisible, suficiente y estacionaria lleva la etiqueta 'apta_para_contraste'; "
                          "no es un estado del contraste: el estado se da por cada T",
            "estado_lo_calcula": "el motor; nunca se declara",
        },
        "alcance": {
            "regla": "j",
            "texto": "Este método no entra a la envolvente normativa de la decisión 46. Su ingreso requiere una "
                     "decisión 49 posterior, con resultados.",
            "decision_46": "docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.1 (fila 46)",
        },
        "cambios": [
            {"version": "1.0", "unidad": "R4-FQ-1", "fecha": "2026-12-11",
             "cambio": "Creación, antes de leer series de caudal. Incluye las precisiones del responsable previas al "
                       "sello: aprobación por punto (solo 1200 - Definitivo), máximo anual calculado por el motor y "
                       "Q_MX_A solo con completitud verificada, lista cerrada de etiquetas, estado "
                       "fuera_de_dominio_motor y día con dato en series continuas (CAUDAL_H ≥ 20 de 24 horas; "
                       "NVLG_CON con hueco máximo ≤ 3 h), cortados en hora legal de Colombia (UTC−05:00; marca sin "
                       "desfase = error). Citas a la fuente primaria con localizador pendiente de verificación"},
        ],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"Construye {ID}.json")
    ap.add_argument("--salida", default=str(RUTA))
    ap.add_argument("--comprobar", action="store_true")
    a = ap.parse_args(argv)
    doc = cc.con_hash(documento())
    texto = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if a.comprobar:
        actual = Path(a.salida).read_text(encoding="utf-8")
        ok = actual == texto
        print(f"{a.salida}: {'igual' if ok else 'DISTINTO'} (sha256_contenido {doc['sha256_contenido']})")
        return 0 if ok else 1
    Path(a.salida).write_text(texto, encoding="utf-8", newline="\n")
    print(f"{a.salida}: sha256_contenido {doc['sha256_contenido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
