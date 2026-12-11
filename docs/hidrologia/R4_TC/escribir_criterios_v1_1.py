"""escribir_criterios_v1_1.py — HF_TC_RETARDO_CRITERIOS v1.0 → v1.1 (R4-TC-1, 2026-12-11).

Solo aclara tres ambigüedades detectadas DESPUÉS de la v1.0 al resolver las pruebas; ningún umbral cambia:
  1. Núcleo: definición continua por masa (decisión del responsable, 2026-12-11).
  2. Regla común: lista cerrada de estados (decisión del responsable, 2026-12-11).
  3. Serie del pico y de la subida: la suavizada (mediana móvil centrada de 5 min), transcrita del código
     (decisión del responsable, 2026-12-11).
Parte de la copia sellada de la v1.0 (salidas/historia_v1_0) y verifica su hash antes de editar.

Uso (desde la raíz del repo): python docs/hidrologia/R4_TC/escribir_criterios_v1_1.py
"""
import copy
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "07_TOOLBOX"))
from hf_geo import catalogo_cn as cc  # noqa: E402

V10 = REPO / "docs/hidrologia/R4_TC/salidas/historia_v1_0/HF_TC_RETARDO_CRITERIOS_v1.0.json"
SALIDA = REPO / "07_TOOLBOX/datos_gobernados/HF_TC_RETARDO_CRITERIOS.json"
SHA_V10 = "3d2fd1cb6c6e6ba4b2f1aeec28b83b982e1fbb360d7127915ab623ca4afc6d08"

v10 = json.loads(V10.read_text(encoding="utf-8"))
assert v10["sha256_contenido"] == SHA_V10 == cc.sha256_contenido(v10), "la copia de la v1.0 no es la sellada"
d = copy.deepcopy(v10)
d["version"] = "1.1"
# Puntero al documento (no es una regla): el diagnóstico de R4-TC-1 quedó en R4_C3_DIAGNOSTICO_CN.md §7.11.
d["decision"]["documento"] = ("docs/hidrologia/R4_C4_DIAGNOSTICO.md §8.4 (fila 42) y "
                              "docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md §7.11")
d["fecha"] = "2026-12-11"
d["fijados_antes_de_resultados"]["aclaraciones_posteriores"] = [{
    "version": "1.1", "fecha": "2026-12-11", "responsable": "Ingeniería BIAR",
    "texto": "Aclaración de ambigüedades detectadas después de la v1.0, al resolver las pruebas: (1) qué parte de "
             "los minutos de borde entra en el núcleo; (2) los nombres de los estados de la regla común; (3) sobre qué "
             "serie (suavizada, mediana móvil centrada de 5 min) se miden el pico, su tiempo y la subida. Ningún "
             "umbral cambia. La definición del núcleo se eligió por su sentido físico (masa entre el 10 % y el 90 %), "
             "no por el ajuste a los datos ni por lo que hacía el código. Los resultados con la v1.0 se conservan en "
             "docs/hidrologia/R4_TC/salidas/historia_v1_0/."}]
d["metrica"]["regla_nucleo"] = (
    "masa de lluvia areal entre el 10 % y el 90 % de la acumulada de la tormenta. Con la convención S3 (fecha_hora "
    "= fin del minuto), el minuto i lleva la lluvia del tramo (A(i−1), A(i)] de la acumulada A; su peso en el núcleo "
    "es la parte de ese tramo dentro de [0,10·P; 0,90·P]: w(i) = max(0; min(A(i); 0,90·P) − max(A(i−1); 0,10·P)). "
    "En un minuto de borde entra solo la fracción de su lluvia dentro del rango; la suma de pesos es 0,80·P")
d["metrica"]["centroide"] = ("media de los tiempos de los minutos (fecha_hora, S3) ponderada por su peso w(i) en el "
                             "núcleo")
d["metrica"]["ejemplos_nucleo"] = [
    {"lluvia_por_minuto_decimas_mm": [0, 10, 20, 40, 20, 10, 0], "pesos_decimas_mm": [0, 0, 20, 40, 20, 0, 0],
     "nota": "acumulada 0,1,3,7,9,10 mm: umbrales 1 y 9 caen en el límite de un minuto; núcleo = minutos 2..4"},
    {"lluvia_por_minuto_decimas_mm": [20, 20, 20, 20, 20], "pesos_decimas_mm": [10, 20, 20, 20, 10],
     "nota": "acumulada 2,4,6,8,10 mm: umbrales 1 y 9 caen a mitad del minuto 0 y del 4; entra la mitad de cada uno"},
]
# (3) Serie del pico y de la subida: transcribe lo que hace hf_geo.retardo_tc (_mediana_movil y detectar_eventos);
# no cambia ningún umbral (decisión del responsable, 2026-12-11).
d["respuesta"]["serie_del_pico"] = (
    "El pico de nivel, su tiempo y la subida se miden sobre la serie SUAVIZADA, no sobre la cruda. Método de "
    "suavizado: mediana móvil CENTRADA (no causal) de 5 min: el valor suavizado del minuto t es la mediana de los "
    "valores válidos de los minutos t−2, t−1, t, t+1 y t+2; con menos de 3 válidos el minuto queda sin valor "
    "suavizado. Pico = máximo de la serie suavizada en la ventana de respuesta; tiempo_pico = primer minuto en que la "
    "serie suavizada alcanza ese máximo; subida = pico suavizado − línea base, y la línea base es la mediana del nivel "
    "CRUDO en los 30 min anteriores al inicio de la tormenta. La regla_un_pico cuenta los máximos locales sobre la "
    "misma serie suavizada, omitiendo (sin rellenar) los minutos sin valor suavizado. La cobertura de ±10 min "
    "alrededor del pico (cobertura.regla_nivel) se exige sobre el nivel crudo")
d["compatibilidad"]["regla_comun"] = (
    "con ≥ 2 cuencas de diseño admisibles: (i) candidatos compatibles en todas; (ii) para cada candidato, "
    "intersección de los IC de k de todas las estaciones admisibles; no vacía → intervalo común de k")
d["compatibilidad"]["sin_datos"] = ("con menos de 2 cuencas de diseño admisibles el estado es 'insuficiente', con "
                                    "cuántas hay y por qué las demás no son admisibles")
d["compatibilidad"]["estados_regla_comun"] = {
    "regla_comun_encontrada": "al menos un candidato (método, o método con coeficiente común) compatible en todas las "
                              "cuencas admisibles",
    "sin_regla_comun_incompatible": "al menos 2 cuencas admisibles y ningún candidato compatible en todas (ni con "
                                    "coeficiente común)",
    "insuficiente": "menos de 2 cuencas admisibles; se indica cuántas hay y por qué las demás no son admisibles",
}
d["compatibilidad"]["estado_lo_calcula"] = "el motor; nunca se declara"
d["cambios"].append({"version": "1.1", "unidad": "R4-TC-1", "fecha": "2026-12-11",
                     "cambio": "Aclaración: núcleo por masa continua y lista cerrada de estados de la regla común. "
                               "Aclaración (respuesta.serie_del_pico): el pico, su tiempo y la subida se miden sobre "
                               "la serie suavizada con mediana móvil centrada de 5 min (t−2..t+2), tal como lo hace "
                               "el código. Umbrales sin cambio"})
out = cc.con_hash(d)
SALIDA.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(out["sha256_contenido"])
