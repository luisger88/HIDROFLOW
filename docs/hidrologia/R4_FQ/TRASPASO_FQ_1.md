# Traspaso R4-FQ-1 · Criterios y módulo de análisis de frecuencia de caudales máximos anuales

Rama `ot-hf-r4-valores-fijos`, base `e11127e`. Sesión del 2026-12-11. **Sin git add, commit ni push**: los hace el responsable.

## Reglas de la unidad

- `D:\HidroFlow` (MAIN) es solo lectura. **`git status --short` de MAIN = 479**, comprobado al cerrar el 2026-12-11 con `--no-optional-locks`, que no escribe el índice.
- No se abrió ni se leyó nada en `D:\HidroFlow\01_DEM_HIDRO\IDEAM_DHIME_INVENTARIO\`. Los criterios se sellan antes de ver las series.
- Los valores esperados de las pruebas salen de cálculo independiente, nunca de la salida del código.
- Un localizador de cita no leído en el texto no se supone: queda `cita_pendiente_verificacion`.

## 1. Estado de cada tarea

| # | Tarea | Estado |
|---|---|---|
| 1 | Criterios v1.0, con las precisiones 1-4 del responsable previas al sello, y `build_frecuencia_criterios.py` | **Hecha** |
| 2 | `hf_geo/frecuencia.py` | **Hecha** |
| 3 | `hf_geo/tests/test_frecuencia.py`: 51 pruebas, incluidas las de las cuatro precisiones, los bordes del día continuo y la hora legal | **Hecha** |
| 4 | Suites completas | **Hecha.**<br>• pytest desde `07_TOOLBOX`: 439 pasan, exit 0 (388 anteriores + 51).<br>• `node --test proxy/tests/*.test.cjs` desde `01_APP/HIDROFLOW`: 83 pasan, exit 0.<br>• `build_frecuencia_criterios.py --comprobar`: exit 0 |
| 5 | README y este traspaso; MAIN = 479 | **Hecha** |

## 2. Criterios

| Archivo | `sha256_contenido` | SHA-256 del archivo |
|---|---|---|
| `07_TOOLBOX/datos_gobernados/HF_FRECUENCIA_CRITERIOS.json` v1.0 | `ebcff094878990950d7ffdcdd3caf37cfbcdbca52dbf25fc0815a76cb4c576e6` | `c14bc5f99a9951e0f6aa190d513095506238ce45a149a8007543488e10f4c457` |

## 3. Citas

- **Momentos L, GEV y Gumbel:** citan Hosking (1990), J. R. Statist. Soc. B 52(1):105-124 (fuente primaria), y Hosking y Wallis (1997), por capítulo o apéndice.
- **Mann-Kendall:** cita Mann (1945), Kendall (1975) y Hirsch, Slack y Smith (1982).
- **Etiquetas:** cita el Bulletin 17C.

**Todas las citas tienen `localizador: null` y `estado: "cita_pendiente_verificacion"`.**
- Hosking (1990): JSTOR exige un desafío de navegador, Wiley devolvió HTTP 403 y OUP solo muestra el resumen.
- El libro de 1997 no está en disco.
- El PDF del 17C devolvió 403.

La documentación de `lmom` en CRAN verificó dos cosas: la función cuantil de la GEV y la Gumbel, y la convención de signo de k. Va en `verificado_con`, no como cita. Las demás fórmulas las verifican las pruebas: momentos L por pares, Gumbel en forma cerrada y GEV con k = 0 y k = 1.

**Siguiente paso:** con acceso al artículo y al libro, llenar cada `localizador` y cambiar su estado. Eso cambia el hash: hay que regenerar con el build y conservar la versión anterior como historia.

## 4. Interpretaciones que tomé (revisar)

1. **Día con dato en serie continua: RESUELTO por el responsable el 2026-12-11** (decisión de ingeniería sin fuente bibliográfica, aplicada en la v1.0 en `anio_valido.dia_con_dato`).
   - **`CAUDAL_H`:** el día cuenta si al menos 20 de sus 24 horas tienen dato Definitivo. Es el 80 % de la regla mensual aplicado a la hora.
   - **`NVLG_CON`:** el día cuenta si el mayor intervalo sin dato Definitivo no pasa de 3 h. Los intervalos incluyen el tramo 00:00 → primer dato y el tramo último dato → 24:00.
   - **`Q_MX_D` y demás diarias:** sin cambio.
   - Bordes probados a mano:
     - 20 h cuenta y 19 h no;
     - un hueco de 180 min cuenta y uno de 181 min no, en medio del día, al inicio (primer dato 03:00 / 03:01) y al final (último dato 21:00 / 20:59);
     - un día sin dato no cuenta;
     - un dato Preliminar no parte un hueco.
   - Lo que interpreté al aplicarla:
     - (a) "Hora con dato" es la hora HH de la marca de tiempo; varios datos dentro de la misma hora cuentan como una sola hora.
     - (b) El hueco se mide al segundo: 03:00:01 ya pasa de 3 h.
     - (c) Un día que no cuenta es un día sin dato. No suma a la cobertura y sus valores no entran al máximo anual: un pico en un día de 19 horas no es el máximo.
     - (d) Solo las marcas Definitivo delimitan los huecos.
   - **Hora legal: RESUELTO por el responsable el 2026-12-11**, antes de sellar la v1.0 (`anio_valido.dia_con_dato.hora_legal`).
     - El día, la hora HH y el año calendario se cortan en hora legal de Colombia (UTC−05:00, sin horario de verano).
     - Toda `fecha_hora` debe traer desfase explícito (`Z`, `+00:00`, `-05:00`, …) y se convierte a UTC−05:00 antes de asignarla al día y a la hora. Una marca sin desfase es error.
     - Pruebas:
       - `2021-03-10T04:30Z` → 9 de marzo a las 23:30 (hora 23);
       - `2021-01-01T03:00Z` cae en el 31 de diciembre de 2020, es decir, en el año anterior;
       - una marca sin desfase da error, tanto sola como dentro de una serie.
     - Lo que interpreté:
       - (e) Las series diarias (`fecha` AAAA-MM-DD) no llevan hora y se toman ya como día legal.
       - (f) El desfase se lee de los criterios (`desfase_min = −300`), no de una constante del código.
       - (g) `dia_continuo_cuenta` rechaza marcas que no estén en UTC−05:00.
2. **Orden del máximo anual.**
   - Se usa `Q_MX_D` si ese año pasa la regla c. Si no, `CAUDAL_H`. Si tampoco, `Q_MX_A` verificado.
   - Cuando el año se calcula desde una serie, el `Q_MX_A` publicado se guarda solo como dato informativo (`q_mx_a_publicado`).
   - `Q_MX_A` también debe ser Definitivo.
3. **`sin_verificacion_completitud`** se usa para un `Q_MX_A` Definitivo en dos casos: no hay `Q_MX_D` ni `NVLG_CON`, o los hay pero ese año no pasan la regla c.
4. **Estado sin etiqueta de pico.** `no_admisible_solo_media_diaria` se aplica también si la estación solo tiene mínimos (`Q_MN_*`) o mensuales (`*_M`). El nombre del estado viene de la lista cerrada.
5. **Aprobación.**
   - Se compara el texto exacto (sin espacios en los extremos). `"1200"` o `"Definitivo"` sueltos son error.
   - Un registro sin aprobación también es error.
   - Una etiqueta `HIS_` de pico no listada (p. ej. `HIS_Q_MX_D`) es error, no se toma como Definitivo.
6. **Dominio del motor (regla l).**
   - Reutiliza la regla vigente de `hf_geo.thiessen_idf` con `HF_IDF_RED_EPM_2024`: dominio = casco convexo de las 14 estaciones + 5 km, y fuera si más del 10 % de la cuenca queda fuera, o si no hay intersección.
   - Va después de los estados de la serie en la precedencia.
   - Los cuantiles se calculan igual y quedan en la salida.
7. De la versión anterior siguen igual:
   - bordes de la regla c en aritmética entera;
   - Mann-Kendall con p < 0,05 estricto;
   - k exacto por bisección, en el rango [−0,99; 50];
   - "incluye 0" con los extremos incluidos;
   - dos flujos de semilla;
   - un T extrapolado se contrasta y conserva la marca.

## 5. Siguiente paso

1. El responsable verifica los localizadores de las citas.
2. Con las series de `IDEAM_DHIME_INVENTARIO` ya descargadas, se escribe un builder que lea cada estación con sus etiquetas y aprobaciones y aplique `frecuencia.analizar`. El Q_T del motor se calcula en la cuenca que el motor delimita en la coordenada de cada estación.
3. Con esos resultados, la decisión 49 resuelve si el método entra a la envolvente.
