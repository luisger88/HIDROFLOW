# Traspaso R4-C3-9 · Condición (c): datos SIATA y criterios de la decisión 44

Rama `ot-hf-r4-valores-fijos`, base `8c62043`. Fecha 2026-12-09. **Sin commit** (lo hace el responsable). No se escribió en `D:\HidroFlow`: solo se leyó `01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif` (área drenada de diagnóstico) y `01_DEM_HIDRO\PIOM_IGUANA` (búsqueda de secciones). Detalle técnico: `R4_C3_DIAGNOSTICO_CN.md` §7.1 (fila 44) y §7.10.

**Estado de la unidad:**
- **Diagnóstico:** cerrado. **Veredicto: validación no posible hoy** en las tres cuencas.
- **Punto 2 (eventos):** no se ejecutó, porque el veredicto no lo permite.
- **Criterios de la decisión 44:** registrados y calculados por el motor.
- **(c):** sigue "pendiente: sin eventos registrados".

## 1. Pruebas (código de salida)

| Suite | Comando | Resultado | Exit |
|---|---|---|---|
| hf_geo | `cd 07_TOOLBOX; $env:HIDROFLOW_DATA_ROOT='D:\HidroFlow\01_DEM_HIDRO'; python -m pytest -q` | 363 passed (antes 345; +18) | **0** |
| proxy | `cd 01_APP/HIDROFLOW; node --test proxy/tests/*.test.cjs` | 74 tests: 74 pass, 0 skipped, 0 fail (antes 66; +8) | **0** |

- El fallo intermitente de `arc_tormenta_c4.test.cjs:315` (`fetch`) no apareció.
- La prueba de paridad de `aceptacion_c_c3_9.test.cjs` necesita `python` en el PATH, con `07_TOOLBOX` como directorio de trabajo.

## 2. Archivos

**Nuevos**
- `01_APP/HIDROFLOW/proxy/tests/aceptacion_c_c3_9.test.cjs`: 8 pruebas, sin `skip`.
  - Criterios del archivo v2.1.
  - Caso que cumple, comprobado contra una referencia escrita en la prueba.
  - Pendientes: sin eventos, sin evidencia de (b) y con eventos incompletos.
  - Independencia: 2·Tc o flujo base.
  - Umbrales y banda de la curva.
  - t de Student.
  - **Paridad con Python** en cuatro casos.
- `docs/hidrologia/R4_C3/salidas/c3_9/diagnostico_siata_c3_9.json`: evidencia del diagnóstico. SHA-256 del archivo: `13f38a931a20bc28e4b759c0f2750253fcc07a3d014c492ca116eacf17c2bd2a`. Contiene:
  - SHA-256 de los metadatos de red de SIATA;
  - estaciones con DOI, coordenadas, área drenada y meses publicados;
  - pluviómetros dentro de cada cuenca y a ≤ 500 m.
- `docs/hidrologia/R4_C3/TRASPASO_C3_9.md`: este documento.

**Modificados**
- `07_TOOLBOX/datos_gobernados/HF_FUENTES_CN.json`: v1.3 → **v1.4**.
  - `sha256_contenido`: `1bfa0ab8…7e8f0ac3` → **`f761e5208702be736b2331802578a2a34c9a869a02606c7ba68e96978efd57ca`**.
  - SHA-256 del archivo: `d8cdf035057d8a5187020f40ac7054ad84ad896746185a366c20cdd2525e266c`.
  - `cobertura_ideam_clc_2024` pasa a `estado: "solicitada"` con `solicitud` = IDEAM, radicado `20269910199724`, 2026-12-09. **Sin PIN.**
- `07_TOOLBOX/hf_geo/catalogo_cn.py`:
  - Nuevo estado `solicitada`.
  - Ese estado exige `solicitud` con entidad, radicado y fecha AAAA-MM-DD.
  - Se rechazan campos de credenciales (`pin`, `pin_consulta`, `clave`, `contrasena`, `token`).
  - Una fuente no admisible con solicitud registrada debe estar en `solicitada`.
- `07_TOOLBOX/datos_gobernados/HF_CN_CONDICIONES_D31.json`: v2.0 → **v2.1**.
  - `sha256_contenido`: `d33cc279…a14062` → **`f6babc8186b658f9548a88459fc3fc4932c9062e0f09dfbf42b71b0da97438d4`**.
  - SHA-256 del archivo: `b145cc9adac66605f09eeb9994799675453a4a979a88cef6ad508df47247fc48`.
  - Nuevo bloque `decision_44` y `criterios_aceptacion` de (c) (sección 3). Se quita `criterios_aceptacion_estado`.
  - Escrito con el formato del archivo (indent 2, LF); el hash se regeneró con `catalogo_cn.con_hash`.
- `07_TOOLBOX/hf_geo/condiciones_d31.py`:
  - `validar_aceptacion_c`: estructura, rangos y que no haya resultados declarados.
  - `t_student`.
  - `evaluar_aceptacion_c`.
  - `evaluar_c` ahora recibe la evidencia de (b) para tomar Tc y Q2,33.
- `01_APP/HIDROFLOW/proxy/cn_origen.cjs`: `evaluarC`, `evaluarAceptacionC` y `tStudent`, con el mismo cálculo que Python. Un archivo de condiciones sin los criterios de la decisión 44 da `CN_JSON_DESACTUALIZADO`.
- `07_TOOLBOX/hf_geo/eventos_observados.py`: solo la docstring.
- Pruebas:
  - `test_catalogo_cn.py`: +6.
  - `test_condiciones_d31.py`: +12 netas, y se adaptan las de (c) y la validación.
  - `test_producir_cn.py`: el reemplazo de `evaluar_c` acepta la firma nueva.
- `docs/hidrologia/R4_C3_DIAGNOSTICO_CN.md`: resumen de C3-9, fila 44 en §7.1, nota en la propuesta de §7.8 y nuevo §7.10.

**No cambia:** `HF_EVENTOS_QP_OBSERVADOS.json` (v1.0, sin eventos, `sha256_contenido 9164a930…70ec06`).

## 3. Decisión 44, tal como quedó en los criterios

- **Eventos independientes:** al menos 5 por cuenca.
  - En orden de inicio, un evento cuenta si empieza al menos **2·Tc** después del fin del último evento contado. Tc es `duracion_min` de la evidencia de (b) (D de diseño = Tc).
  - Alternativa: `separacion.criterio = "flujo_base"`, con `q_inicio ≤ q_base_previo`. Se comprueba con los caudales del evento, no se declara.
- **Al menos 2 eventos con Qp observado (central) ≥ Q2,33 de diseño** (ARC II, de la evidencia de (b)).
- **Simulación de cada evento:** `simulacion.lluvia_origen = "observada"`, `arc_origen = "calculada"`, `arc_antecedente` I/II/III, y la salida del motor con su archivo y SHA-256.
- **Métrica:** eᵢ = (Qsim − Qobs)/Qobs.
- **Sesgo:** |ē| ≤ 25 % **y** el IC del 90 % contiene 0.
- **Fracción de eventos:** al menos 2/3 con |eᵢ| ≤ 30 %.
- **Incertidumbre de la curva** (banda del 90 % del pico observado, `qp_observado_min/max_milesimas_m3s`):
  - En cada evento cuenta el **peor caso** de la banda.
  - El IC del sesgo es ē ± √[(t·s/√n)² + ū²]: ū es sistemático y no se reduce con n.
  - t: tabla gobernada t(0,95) para 1-30 gl y Cornish-Fisher por encima.
- **Qué deja (c) pendiente, con el motivo calculado:**
  - sin eventos;
  - sin evidencia de (b);
  - eventos sin banda, sin simulación o con ARC supuesta;
  - no cumplir algún umbral.

## 4. Diagnóstico de datos (resumen; tabla completa en §7.10)

- **SIATA publica:**
  - nivel (cm, 1 min, dato procesado con indicador de calidad);
  - velocidad superficial (m/s, 1 min, dato crudo Doppler, solo en algunas estaciones);
  - lluvia (mm, 1 min desde 2012).
- **SIATA no publica:** caudal, curva nivel-caudal, aforos ni secciones (0 resultados al buscarlos). El radar no se puede descargar. Hay un rezago de 2 meses (último mes publicado: 2026-06).
- **Secciones en disco:** el PIOM 2001 levantó 62 secciones en La Iguaná, pero su geometría quedó en anexos que no están en disco. Ninguna coincide con una estación SIATA, y son de 2001.
- **Mejores candidatas con una curva construida:**

| Cuenca | Estación | Área drenada | Registro |
|---|---|---|---|
| V1 | 333 Vizcaya | 98 % | 2018-09 → 2026-06 |
| La Iguana | 754 Los Colores | 99 % | 19 meses |
| La Iguana (alternativa) | 238 El Pesebre (con velocidad) | 83 %: hay que delimitar la cuenca en la estación | 9 años |
| V2 | 182 Caicedo (aguas abajo) | 107 % | 9,6 años |
| V2 | 859 / 858 | 91-94 % | 6 meses |

## 5. Pendientes

1. **Curvas nivel-caudal, aforos y secciones de las estaciones 754, 238, 333, 859 y 182.** Hay que pedirlas a SIATA (`solicitud.datos@siata.gov.co`) o levantar la sección en el sitio. Sin eso, (c) no puede avanzar.
2. **Simular eventos con lluvia observada** (hietograma areal de pluviómetros cada 1 min) **y ARC antecedente calculada.** El motor todavía no lo hace. Es la entrada `simulacion` que piden los criterios.
3. **Delimitar la cuenca en la estación** cuando la estación no cierre la cuenca de diseño (238, 182). La regla de tolerancia de área (±10 %) **no está adoptada**; queda como propuesta.
4. **Dónde guardar las descargas.** El punto 2 pide guardarlas con manifiesto en `D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS`, pero la regla de la unidad es no escribir en `D:\HidroFlow`. Cuando el veredicto lo permita, el responsable crea la carpeta o autoriza la escritura.
5. **Los `cn.json` producidos antes de esta unidad quedan desactualizados.** Cambiaron los SHA de `HF_FUENTES_CN` y `HF_CN_CONDICIONES_D31`, así que el motor los rechaza con "Vuelva a correr hf_geo.producir_cn". En el repo no hay ninguno; los de La Iguana, V1 y V2 (§7.8) hay que regenerarlos.
6. **IDEAM 2024:** cuando llegue la entrega del radicado 20269910199724, registrar URL, CRS, documento (SHA-256) y SHA-256 de los archivos. Con eso la fuente pasa a admisible y (a) se puede cumplir con el respaldo.
