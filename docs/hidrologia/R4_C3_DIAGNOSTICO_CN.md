# R4-C3-0 · Diagnóstico del CN (criterio C3)

2026-12-06 · Rama `ot-hf-r4-valores-fijos` · HEAD = origin = `dd93a5e` (verificado) · **Solo diagnóstico: ningún archivo de código modificado.**
Base: `R4_CRITERIOS_HIDROLOGICOS.md` (C3, y la admisibilidad de C2 aplicada por analogía: fuente identificada y verificable), `R4_DIAGNOSTICO_VALORES_FIJOS.md` (§2.4, §4.2).

## Respuesta corta

- **Hoy el motor no calcula el CN:** usa `--cn 88` y `--impermeable 15` por defecto y mezcla con CN 98. El CN efectivo es 89,5 en cualquier cuenca (§1).
- **`mod_12_coberturas` existe pero ningún flujo lo llama**, y aunque se llamara, solo produce porcentajes de 8 clases: no cruza con suelo ni produce CN (§2.1).
- **`producir_hsg.py` y `producir_cn.py` no están en esta rama.** Viven en `D:\HidroFlow`: el primero sin versionar y el segundo versionado en otra rama (`57633c8`) (§2.2-2.3).
- **El CN 79,07 de La Iguana no es admisible bajo C3.** Sale de `coberturas96_wgs84.shp` (cobertura de 1996, sin entidad ni escala identificadas, material de un curso de SIG) y de una **distribución global** de HSG (SoilGrids 0-5 cm, textura, recuadro de La Iguana) aplicada a todas las coberturas sin cruce espacial. **Es reproducible** (79,06 con la cuenca actual), pero no es correcto como dato (§3).
- **Cobertura (decisión §4.0):** la candidata principal es la capa AMVA `Coberturas_2022_2023.shp` (CORINE nivel 3, 33 clases en el dominio). Está en el disco, cubre el **86,1 % del dominio IDF** y más del 99,6 % de La Iguana, V1 y V2. Su admisibilidad está **PENDIENTE** del documento de fuente del AMVA. El respaldo es **IDEAM Cobertura de la Tierra 100K Periodo 2024** (1:100.000; decisión 19, sustituye a CLC 2020): misma leyenda y mismo mapeo (C3-2), pendiente de descarga. `coberturas96` queda como histórica y Esri 2024 como contraste (§4.1).
- **Suelos (cerrado en C3-0b, §4.2):**
  - **Principal: POMCA Aburrá, capa `Suelo`, 1:25.000 (Corantioquia, 2017).** Admisible con condiciones; cubre el 80,4 % del dominio IDF.
  - El HSG se asigna con la regla NEH-630 cap. 7. El campo `CL_HIDROL` de la capa es un relleno constante "Tipo C".
  - **Respaldo: IGAC `ANTIOQUIA_SUELOS_VF`.** No es admisible hasta tener la descarga oficial.
  - `Suelos_Zonificación_Tierras.gdb` está vacía.
  - HYSOGs250m: pendiente.
  - **CN AMVA × POMCA: La Iguana 69,15 · V1 67,39 · V2 68,11** (decisiones BIAR 1-30 de §7.1; C3-3d). Con IGAC: 73,21 · 71,90 · 69,42.
  - **Es CN provisional:** hereda la condición de la cobertura (decisión 7). El motor no lo usa por defecto hasta que esté en disco el documento de fuente AMVA 2022-2023 o IDEAM Cobertura de la Tierra 2024.
- **C3-3b (2026-12-07, solo diagnóstico):**
  - §7.5: propuesta de HSG para las 7 unidades del POMCA sin decisión, **pendiente de decisión de Ingeniería BIAR**.
  - Además, se observa que `PuntoMuestreoSuelo` repite 7 perfiles: `MQB` tiene 1 perfil distinto, no 2, lo que toca la decisión 4.
  - §7.6: serie SIATA 2019-2026 registrada como cobertura de **contraste**. El área urbana SIATA de 2022 supera a la de AMVA 1.x entre un 30 y un 59 %.
  - Ningún CN cambia en C3-3b.
- **C3-3c (2026-12-07): decisiones 22-25 de Ingeniería BIAR aplicadas (§7.1, §7.4):**
  - **Decisión 22:** la evidencia de perfiles solo cuenta perfiles **distintos** (clave `ID_PER_SUE` + geometría: 46 filas → 39 perfiles) y es simétrica (sube a B, regla 7b; baja a D, regla 7c). Se reevaluaron todas las unidades. **`MQB` pasa de B a C** (1 perfil distinto); B queda como sensibilidad.
  - **Decisión 24:** las siete unidades sin decisión ya tienen HSG: `AKA` B, `AKC` B, `AKD` D, `MKC` B, `MLA` B, `MQC` C, `MQF` D. Ninguna toca las tres cuencas.
  - **Decisión 23:** la admisibilidad es solo documental; el rol decide el uso. Esri 2024 sigue pendiente, ahora solo por el documento fuente.
  - **Decisión 25:** AMVA 2022-2023 sigue como cobertura principal candidata; la diferencia con SIATA queda como contraste.
  - **CN provisional:** La Iguana **68,82** (no cambia), V1 **61,75 → 67,39**, V2 **66,56 → 68,11**.
- **C3-3d (2026-12-07): decisiones 26-30 de Ingeniería BIAR aplicadas (§7.1, §7.4):**
  - **Decisión 26:** "bien drenado" = de moderadamente bien a excesivamente drenado (como en C3-3c).
  - **Decisión 27 (regla 7d, evidencia mixta):** con 2 o más perfiles distintos, si la fracción que cumple la bajada (< 50 cm o drenaje pobre) está entre 1/3 y 2/3 → C (sensibilidad B y D); si es ≥ 2/3 → D (sensibilidad C). Reevaluadas todas las unidades: **`MQA` B → C** (3 de 6), **`AKA` B → C** (1 de 3), **`MLA` B → C** (1 de 2). `MQD`, `MQE` (C) y `MKD` (D, ahora con sensibilidad C) no cambian de grupo.
  - **Decisión 28:** `MQB` sigue dudosa, sensibilidad B y D. **Decisión 29:** `MKC` → B; la evidencia de perfiles prevalece sobre el componente dominante y sobre la descripción.
  - **Decisión 30:** la regla 7d solo aplica si hay al menos un perfil de subida y uno de bajada; si ninguno sube, la evidencia no contradice la descripción y rige la regla por descripción o componente. **`MKB` sigue en D** (bajada 1/2, subida 0/2), con sensibilidad C y sin marca de duda.
  - **CN provisional:** La Iguana **68,82 → 69,15** (`MQA` → C, +0,33), V1 **67,39** y V2 **68,11** (no cambian).
- **C3-4 y C3-5 (2026-12-07, commit `be03119`): CN de C3 en el pipeline y en el motor (§7.7):**
  - `hf_geo/producir_cn.py` escribe `cn.json`. El motor ya **no tiene CN por defecto**: `--cn <valor> --impermeable <%>` (imposición registrada) o el CN de C3 (`--cn-c3` / `--cn-json`), que si es provisional solo entra con `--aceptar-cn-provisional`. Sin mezcla con CN 98 para el CN de C3.
  - **La Iguana con el CN de C3 aceptado (CN 69,1):** Q2.33 **32,60** · Q5 46,35 · Q10 59,13 · Q25 77,56 · Q50 92,35 · Q100 **107,83** m³/s, frente a 136,91 … 288,17 con CN 88 (**−63 % a −76 %**). Frente al 79,07 histórico: −9,92 puntos = tabla +5,61, cobertura −7,18, HSG −8,35.
- **C3-6 (2026-12-07): cierre de C3 y decisión 31 (§7.1, §7.7):**
  - **Decisión 31:** el CN de C3 deja de ser provisional solo con las cuatro condiciones: (a) cobertura admisible (documento AMVA/SIATA de la capa de 33 clases, o IDEAM CLC 2024 descargada); (b) sensibilidad ARC I/II/III en C4; (c) validación de Qp con caudales observados (SIATA solo para validar eventos); (d) contraste con el componente de hidrología del POMCA, si existe. **Hasta entonces el diseño usa `--cn` manual** y el CN de C3 solo con aceptación explícita.
  - Implementada en el código: `HF_CN_CONDICIONES_D31.json` (tabla gobernada con las cuatro condiciones); `cn.json` es `admisible` solo con las cuatro y lista las que faltan; el motor verifica el SHA-256 de esa tabla y vuelve a evaluar. Hoy faltan **a, b, c, d** (§7.7).
  - La trazabilidad del CN manual ya no dice "CN base del catalogo HidroFlow": declara "CN manual por --cn". Huella de `ContratoCuenca` `a27bd998…` → **`587e2824…`** por diseño; `parametros.json` y Q sin cambios.
- **C3-7 (2026-12-07): decisión 32, condiciones de la decisión 31 calculadas con evidencia (§7.8):**
  - `HF_CN_CONDICIONES_D31.json` v2.0 solo guarda criterios; los estados se calculan y el motor los vuelve a calcular. (b) con la copia de `tormenta_diseno.json` de una corrida con este CN; (c) sin eventos → pendiente (criterios de aceptación propuestos, no adoptados); (d) contraste con el POMCA (tabla 83 del Tomo II, máximos instantáneos anuales).
  - **La Iguana, V1, V2:** (a) pendiente, (b) cumplida, (c) pendiente; (d) cumplida en La Iguana (corresponde a Q. LA IGUANÁ 97,0 % / 96,9 %), `no_disponible_demostrado` en V1 y V2. Las tres siguen **provisionales** (faltan a y c).
  - **Contraste La Iguana:** Q HidroFlow / Q POMCA = 3,9-6,7 con el CN de C3 y 18-20 con CN 88, en todos los Tr: advertencia (fuera de [0,5; 2]).
- **C3-8 (2026-12-09): contraste PIOM La Iguaná y reproducción de la corrida 3 (decisiones 45, 46 y 47, §7.9):**
  - `HF_CONTRASTE_IGUANA.json`, regenerado byte a byte desde el PIOM (parte2 y metodología parte3) y el IT AMVA 10602: nube de 16 series con método, CN, Ia, tormenta, área, Tc, nivel PIOM y naturaleza; tablas 2.15/2.16 por subcuenca; regla del §3.6.2.
  - **45:** con el CN de C3, Q100 = 135,60 cae en el percentil 20 de la nube y **por debajo** del rango SCS-comparable (199,75-473,56) en todos los Tr. Contraste, no validación.
  - **46:** nivel I (sin registros de caudal). La envolvente sale solo de los métodos que calcula el motor, que hoy cubren una naturaleza (hidrograma sintético SCS) → ×2: Q100 normativo **271,20** con el CN de C3 (2 × 135,60). La nube de terceros no entra en el normativo.
  - **47:** 47a (equivalencia con una referencia independiente) pasa; es la verificación del motor. **47b queda cerrada** como `cerrada_fuente_historica_no_disponible`: la IDF EEPPM 1990 que cita el PIOM (p. 2-74) no tiene registro verificable disponible, y reproducir numéricamente el PIOM no es objetivo. Con forzante sustituto, el modelo PIOM da Q100 361-418 m³/s; la mayor parte de la caída hasta HidroFlow la explican la Ia fija frente a 0,2·S, la tormenta y el paso a cuenca agregada.
- **C3-9 (2026-12-09): condición (c), datos SIATA y decisión 44 (§7.10):**
  - **Diagnóstico:** SIATA publica nivel (cm), velocidad superficial cruda (m/s) y lluvia, todo cada 1 min. **No publica caudal, curva nivel-caudal, aforos ni secciones**, y el radar no se puede descargar. Tampoco hay en disco una sección documentada en ninguna estación.
  - **Veredicto: validación no posible hoy** en las tres cuencas. Con una curva construida serían candidatas: V1 → estación 333 (98 % del área, desde 2018); La Iguana → 754 (99 %, desde 2024-12) o 238 (83 %, desde 2017); V2 → 182 (107 %, desde 2016) o 859 (94 %, 6 meses).
  - **Decisión 44:** criterios de aceptación de (c) versionados en `HF_CN_CONDICIONES_D31.json` v2.1. El motor los calcula en Python y en JS, y la banda de la curva entra en el error. Hoy (c) sigue "pendiente: sin eventos registrados".
  - `HF_FUENTES_CN.json` v1.4: la cobertura IDEAM 2024 pasa a `solicitada` (radicado 20269910199724).
- **Doble conteo confirmado:** las filas urbanas de TR-55 ya incluyen el % impermeable. Aplicar además la mezcla de `calcCNdinamico` sube el CN entre 4,5 y 5,3 puntos en las tres cuencas (§6).

---

## 1. Cómo se calcula hoy el CN efectivo

### 1.1 Entradas y valores por defecto

| Punto de entrada | Archivo:línea | CN | % impermeable | AMC |
|---|---|---|---|---|
| CLI unificado | `07_TOOLBOX/hidroflow_cli.py:503-505` (argparse), `:324` (firma `run_hidroflow`) | `default=88` | `default=15` | `default='II'` (I/II/III) |
| Paso a HF-HYDRO | `hidroflow_cli.py:426-434` | `--cn str(cn)` | `--impermeable` | `--amc` |
| HF-HYDRO | `01_APP/HIDROFLOW/proxy/hf_hydro_cli.cjs:200-202` | `getArg('cn','88')` | `getArg('impermeable','15')` | `getArg('amc','II')` |
| Servidor de la app | `01_APP/HIDROFLOW/proxy/express-server.js:489-491` | `88` si falta | `15` si falta | `'II'` si falta |
| App (fuera del CLI) | `src/services/gobierno/derivarContratoCuenca.js:71`, `:73` | `?? 75` | `?? 60` | — |
| App (catálogo) | `src/data/cuencasCatalogo.js:195` | `cnBase: 88` | — | — |

`hidroflow_cli.py` llama a HF-GEO **sin** `--cobertura` (`:348-354`), y `hf_hydro_cli.cjs` no lee `coberturas.json`: el CN siempre es el argumento.

### 1.2 Fórmula exacta (`01_APP/HIDROFLOW/src/services/hidroEngine.js`)

Llamada: `hf_hydro_cli.cjs:255` → `engine.calcCNdinamico({ amcActual, porcentajeImpermeable, cnBase })`, y luego `calcRetencionSCS(cnEfectivo)` (`:256`).

```
cnBase  ← cnBase si es número, si no 75                        (hidroEngine.js:85)
cnBase  ← limitar(cnBase, 30, 98)                               (:86, CN_MIN/CN_MAX en :22-23)
cnAj    = AMC I  : 4,2·CN / (10 − 0,058·CN)                     (cnIIaCNI, :42-44)
          AMC III: 23·CN  / (10 + 0,13·CN)                      (cnIIaCNIII, :49-51)
          AMC II : CN                                           (:88-93)
cnEf    = cnAj·(1 − w) + 98·w,   w = limitar(%imp, 0, 100)/100  (mezclaImpermeable, :71-74; llamada :95-99)
cnEf    ← round(limitar(cnEf, 30, 98), 1)                       (:101)
S = 25400/cnEf − 254 ;  Ia = 0,2·S                              (:20-21)
```

- El ajuste por AMC se aplica **solo a la fracción permeable**. La impermeable queda en 98 sin ajuste.
- Ejemplo por defecto: 88·0,85 + 98·0,15 = **89,5** (S = 29,8 mm).
- La trazabilidad que escribe el contrato es engañosa: `hf_hydro_cli.cjs:524` dice "CN base del catálogo (default 88)" y `:731` "el CN del caso se tomó del catálogo (88)". 88 no está en ningún catálogo: `CATALOGO_CN_OFICIAL_001.md` lo declara **OBSOLETO** (`D:\HidroFlow\docs\governance\CATALOGO_CN_OFICIAL_001.md:67`).

---

## 2. Módulos de cobertura, HSG y CN

### 2.1 `07_TOOLBOX/hf_geo/mod_12_coberturas.py` (en esta rama)

| Aspecto | Hallazgo (archivo:línea) |
|---|---|
| Entradas | `cuenca.geojson` (HF-GEO) y una capa vectorial SHP/GPKG cualquiera (`:64-73`) |
| CRS | Reproyecta la cuenca al CRS de la capa (`:104-108`). Error si falta CRS |
| Campo de clase | `N3_COBERT` → `N2_COBERT` → `N1_COBERT`; si no hay, **la primera columna de texto** (`:110-121`). Respaldo silencioso |
| Reclasificación | Por subcadena a 8 clases HF (`:35-57`). Clase no reconocida → `"Desconocido"` (sin error) |
| Tabla de CN | **Ninguna.** El módulo no conoce HSG ni CN |
| Salida | `coberturas.json`: `clase_hf`, `area_ha`, `area_km2`, `porcentaje`. Σ % forzada a 100 ajustando la última clase (`:150-165`) |
| Área | `clip.geometry.area` **en el CRS de la capa** (`:142`). Con una capa geográfica (EPSG:4326, como `coberturas96`) `area_ha` sale en grados² (los % siguen bien) |
| ¿Quién lo llama? | Solo `hf_geo/pipeline.py:125-139`, y solo si `hf_geo.cli delimitar --cobertura` (`cli.py:25-26`, `:43-47`). **`hidroflow_cli.py` no pasa `--cobertura`** (`:348-354`). En el flujo actual **no se ejecuta nunca** |
| Consumo | Ninguno. `hf_hydro_cli.cjs:520`, `:723-734` solo lo mencionan como "considerado, no ejecutado" |

Problemas de la reclasificación con la leyenda CORINE de la capa AMVA (comprobado en §5):
- `Zonas verdes urbanas`, `Instalaciones recreativas` y `Zonas de extracción minera` → **Urbano**, pero son superficies permeables.
- `Tejido urbano continuo`, `discontinuo` y `Zonas industriales o comerciales` → un solo "Urbano". TR-55 los distingue por % impermeable (65 % frente a 72-85 %).
- `Mosaico de cultivos, pastos y espacios naturales` → Pastos. `Vegetación secundaria o en transición` → Matorral. Son decisiones de hidrología que no están documentadas.

### 2.2 `producir_hsg.py`: **no está en esta rama**

Ubicación: `D:\HidroFlow\07_TOOLBOX\hf_geo\producir_hsg.py`, **sin versionar** (`git ls-files` vacío en `D:\HidroFlow` y en este worktree). Salida registrada en `D:\HidroFlow\07_TOOLBOX\hf_geo\hsg1.txt`.

| Aspecto | Hallazgo (línea en ese archivo) |
|---|---|
| Fuente | SoilGrids 2.0 por WebDAV, `{sand,silt,clay}_0-5cm_mean.vrt` (`:13`, `:75-81`). Descarga en cada corrida, sin hash de la fuente |
| Extensión | **Recuadro fijo de La Iguana** (−75,684 … −75,582; 6,253 … 6,333) (`:78-79`). No usa la cuenca |
| Método | Triángulo textural USDA "aproximado" (`:16-64`) → HSG por tabla textura→grupo (`:67-72`). **No es la regla NEH-630 cap. 7** (Ksat, profundidad a capa restrictiva y a nivel freático) |
| Profundidad | Solo 0-5 cm (NEH-630 exige la capa menos permeable hasta 50-100 cm) |
| Error | El filtro de nodata compara después de normalizar (`:105`), así que no excluye nada |
| Salida | Solo una **distribución global** (`A 0 / B 11,4 / C 88,6 / D 0 %`), sin mapa. Ruta y caso fijos: `D:\HidroFlow\...\HF_HSG_001.json`, `"La_Iguana_PC80"` (`:123`, `:139-141`) |
| Coherencia documental | `CATALOGO_CN_OFICIAL_001` dice "SoilGrids Ksat". `FUENTE_GOBERNANTE_SUELOS_001` v1.1 dice "HYSOGs250m primaria". El script usa SoilGrids **textura**. Tres fuentes declaradas distintas |
| ¿Quién lo llama? | Nadie. Es un script de una sola corrida |

### 2.3 `producir_cn.py` (el que produjo el 79,07): **no está en esta rama**

`D:\HidroFlow\07_TOOLBOX\hf_geo\producir_cn.py`, versionado en `57633c8` (ramas `ot-hf-003-cstate-001a`, `…-001b`, `ot-hf-carto-diag-001…`, etc.). `git merge-base --is-ancestor 57633c8 HEAD` → **no es ancestro de esta rama**. La corrida que dio 79,07 está en `D:\HidroFlow\07_TOOLBOX\hf_geo\cn1.txt`.

| Aspecto | Hallazgo (línea en ese archivo) |
|---|---|
| Cobertura | Clip de la capa por `COBERTURA` (`:289-296`) |
| Mapeo | `COV_A_HF` con **5 clases de `coberturas96`** (`:29-35`). Cualquier otra → **"Cultivos" silencioso** (`:149`) |
| Tabla | `TR55` con 3 filas: Urbano, Bosque y Cultivos (`:38-42`) |
| HSG | La **distribución global** de `HF_HSG_001` pondera cada fila: CNᵢ = Σ_g f_g·CN(clase, g) (`:144-155`). **No hay intersección cobertura × suelo** |
| CN | Σ CNᵢ·Aᵢ / ΣAᵢ (`:167-170`) |
| Versión actual | v1.1 (C-02): `estado = CANDIDATO_SIN_ADOPCION` (`:218-222`). El `HF_CN_001.json` de esta rama es la v1.0 (`cn_final`, sin estado) |

### 2.4 Tabla TR-55 del catálogo (`CATALOGO_CN_OFICIAL_001.md:37-47`) frente a TR-55 (1986)

| Fila del catálogo | Catálogo A/B/C/D | TR-55 | Observación |
|---|---|---|---|
| Urbano residencial ~65 % imp. | 77/85/90/92 | Tabla 2-2a, lotes ≤ 1/8 acre, 65 % | ✔ (**incluye** el impermeable) |
| Urbano comercial ~85 % imp. | 89/92/94/95 | Tabla 2-2a, comercial, 85 % | ✔ (**incluye** el impermeable) |
| Bosque buena | 30/55/70/77 | Tabla 2-2c, woods good | ✔ |
| Matorral buena | 30/48/65/73 | Tabla 2-2c, brush good | ✔ |
| Herbazal/Pastos buena | 39/61/74/80 | Tabla 2-2c, pasture good | ✔ |
| Pastos pobre | 68/79/86/89 | pasture poor | ✔ |
| **Cultivos "hilera recta, buena"** | 62/71/78/81 | Tabla 2-2b, row crops **SR good = 67/78/85/89**. 62/71/78/81 es **C&T good** (curvas de nivel y terrazas) | **Etiqueta incorrecta**: en ladera andina sin terrazas, el CN queda 7 puntos bajo en HSG C. **Se corrige en C3-1** |
| Suelo desnudo | 77/86/91/94 | Tabla 2-2b, fallow bare | ✔ |
| **Agua** | 100 | TR-55 no la tabula; el uso habitual es 98 | 100 está fuera de `CN_MAX = 98` (`hidroEngine.js:23`) |

---

## 3. De dónde sale el CN 79,07 (La Iguana)

Cadena documentada en `D:\HidroFlow\docs\governance\HF_CN_TRACEABILITY_001.md:11-19` y `HF_CN_EVIDENCE_001.md`:

| Componente | Fuente real | ¿Admisible? |
|---|---|---|
| Cobertura | `D:\SIG Colombia\Coberturas\coberturas96_wgs84.shp`, SHA-256 `b25fc312…aec39b10` (coincide con `HF_COVERAGE_001`). El `.shp.xml` solo registra una reproyección en 2007 desde "Colombia Bogotá" en `C:\SIGCOLOMBIA` y el `.dbf` se modificó en 2020. Hay copias idénticas en `OneDrive\Curso SIG\Curso ArcGIS Colombiano\GISMAT\SIGCOLOMBIA\...`: es **material de un curso**. Sin entidad emisora, escala ni método | **No** (no hay entidad responsable ni documento fuente) |
| HSG | `HF_HSG_001.json`: SoilGrids 2.0, textura 0-5 cm, recuadro de La Iguana, distribución global (§2.2) | **No** como HSG de cuenca. La fuente es identificable (ISRIC), pero el método no es NEH-630 y no es espacial |
| Tabla | `CATALOGO_CN_OFICIAL_001` (TR-55), con la fila de Cultivos mal etiquetada (§2.4) | Parcial |
| Cálculo | Agroecosistema Andino 80,1 % → Cultivos 77,2. Asentamiento humano 17,2 % → Urbano 89,43. Bosque 2,7 % → 68,29. **CN 79,07** | — |

**Reproducción (esta sesión, carpeta temporal):** con la cuenca de La Iguana delimitada hoy (50,6718 km²), `coberturas96` y la misma tabla y distribución → **79,06** (la diferencia de 0,01 viene del vector de la cuenca: 50,672 frente a 50,665 km²). Con el mismo método, V1 = 69,89 y V2 = 72,68.

**Por qué 79,07 no sirve como referencia de C3:**
1. La cobertura de 1996 da a La Iguana un **17,2 % urbano**; la capa AMVA 2022-2023 da **32,8 %** (§5).
2. El HSG no se cruza con la cobertura.
3. Las fuentes no son admisibles.

Sirve como **línea base histórica**, igual que las huellas de R2/R3.

---

## 4. Inventario de datos de cobertura y suelo

`D:\HidroFlow\01_DEM_HIDRO` **no contiene ningún dato de cobertura ni de suelo**: solo DEM, flujo, cauces, IDF EPM 2024 e IDF POMCA. Lo que sigue se localizó en otras rutas del disco.

### 4.0 Decisiones de fuentes (Ingeniería BIAR, cierre de C3-0)

| Componente | Principal | Respaldo | Contraste | Histórico | Estado |
|---|---|---|---|---|---|
| Cobertura | **AMVA Coberturas 2022-2023** (CORINE N3) | **IDEAM Cobertura de la Tierra 100K Periodo 2024, 1:100.000** (decisión 19; antes CLC 2020): misma leyenda CORINE nivel 3, mismo mapeo a TR-55 (C3-2) | Esri/IO LULC 2024 (10 m) | `coberturas96` (origen del 79,07) | AMVA: admisibilidad **PENDIENTE** del documento de fuente del AMVA (entidad, escala, fecha, método). **Si el documento no aparece, C3 se implementa con la cobertura IDEAM 2024** (decisión 19). **Decisión 25:** AMVA sigue como candidata principal; SIATA 2019-2026 (contraste, §7.6) no muestra crecimiento urbano relevante 2022-2026 |
| Suelo | **POMCA Aburrá** (`GDB_POMCA_2701_01.gdb`, capa `Suelo`, **1:25.000**, Corantioquia 2017) | **IGAC `ANTIOQUIA_SUELOS_VF`**, 1:100.000 | HYSOGs250m | SoilGrids 0-5 cm (`HF_HSG_001`) | **Cerrado en C3-0b (§4.2):** POMCA admisible con condiciones (HSG por la regla NEH-630, no por `CL_HIDROL`). IGAC **no admisible** hasta la descarga oficial. HYSOGs250m **pendiente**. `Suelos_Zonificación_Tierras.gdb` vacía (descartada) |

**Linaje de la capa AMVA `Coberturas_2022_2023` (registro de Ingeniería BIAR, 2026-12-06; no cambia ningún estado).** El `.shp.xml` muestra que no es una capa de coberturas original, sino un **producto de trabajo derivado de SIATA**:
- Rutas `C:\Users\siata\Downloads\COBERTURAS\COBERTURAS` (dataset `Coberturas_CN`).
- **Cálculo de CN** (2022-11-11): en `Coberturas_con_suelos`, el campo `CN` se calcula con una función `filtro(MAX_, A, B, C, D)`: según `MAX_` toma el CN del grupo A, B, C o D; si `MAX_` es nulo, toma D.
- **Unión** (2023-05-04) de `Calculo_CN` con `Cobertura_pradera_convaloresABCD` → `Calculo_CN_Union`, y nuevo cálculo de los campos A/B/C/D.
- **Uso posterior para combustibles** (2023-08-08): campos `Tip_Combus` y `Dur_Comb` en `Coberturas_CN`.

**Consecuencia:** la admisibilidad de la cobertura AMVA requiere la **capa de coberturas original** y su **documento fuente**, no este derivado. Ingeniería BIAR los solicitará a SIATA-AMVA. Mientras tanto, el estado sigue **pendiente**, y el CN de C3 sigue **provisional** (decisión 7). El campo CN que dejó ese cálculo (borrado en la capa actual, ver §4.1) solo sirve como **contraste en C3-3** (ver §8), nunca como dato.

### 4.1 Cobertura

| Dataset | Ruta | CRS | Año | Escala / resol. | Clases | Extensión | Metadato de fuente | ¿Admisible? |
|---|---|---|---|---|---|---|---|---|
| **AMVA Coberturas 2022-2023** (primaria candidata) | `D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp` (local) | EPSG:3116 (MAGNA Colombia Bogotá) | 2022-2023 (exportada el 2023-09-19) | No declarada. La carpeta la asocia a la Ortofoto 2021 | **CORINE Land Cover Colombia, nivel 3** (`N1/N2/N3_COBERT`, código en `OBSERV`, p. ej. "1.1.1 Tejido urbano continuo"). 33 clases en el dominio | 10 municipios del Valle de Aburrá (campo `Ciudad`). **86,1 % del dominio IDF** (858 de 996 km²). La Iguana 99,99 %, V1 99,81 %, V2 99,65 % | `.shp.xml` **solo con linaje** (127 procesos de ArcGIS): 2022-11 "Coberturas_con_suelos" / "Calculo_CN" (campos A/B/C/D y CN, después borrados), 2023-08 en `D:\AFORO\…`, 2023-09 en `E:\ControlyVigilancia\…`. **Sin entidad, autor, escala ni método.** Documento acompañante en la carpeta: solo `ortofoto en formato GeoTIFF con datos multiespectrales.docx` | **Pendiente.** Fuente probable: AMVA (control y vigilancia). Falta el documento que fije entidad, escala, fecha, insumo y método |
| SHA-256 | `.shp 1b9f4262…62065a` · `.dbf cb4637f9…9a09f5` · `.shx 19445f90…a4608` · `.prj a214f5f3…cefd4` · `.cpg 3ad3031f…9824` · `.shp.xml cba8c4e6…08746` | | | | | | | |
| Cobertura_18N 2024 (contraste) | `D:\Google earth\Cobertura_18N_20240101-20241231.tif` (local, 214 MB). Copia idéntica `…-DESKTOP-P9LJHOT.tif` y otra en OneDrive | EPSG:32618 | 2024 (anual) | **10 m** | 8 valores en el dominio: 1, 2, 4, 5, 7, 8, 10, 11. Coincide con la leyenda **Esri / Impact Observatory Sentinel-2 LULC** (agua, árboles, vegetación inundada, cultivos, construido, suelo desnudo, nubes, pastizal). **No es CORINE** | Tesela completa de la zona 18N (0-8° N): **100 % del dominio IDF** | Sin metadato (solo `AREA_OR_POINT`). Identificación por nombre de archivo y leyenda. SHA-256 `421a99e4…a28ad17f` | **Pendiente.** Fuente pública verificable (Esri Living Atlas, CC BY 4.0), pero hace falta registrar la descarga (URL, versión, fecha). Las clases no sirven para TR-55: no distingue densidad urbana ni condición |
| Coberturas de la Tierra 2023 SI 1:25.000 (**descartada**) | `…\Ortofoto2021_Cobertura2022_23\Coberturas_de_la_Tierra_2023_SI_Escala_1_25000\*.shp` (318 MB) | GCS SIRGAS | 2023 | 1:25.000 | CORINE (monitoreo amazónico) | **0 % del dominio IDF.** Extensión del `.shx`: X −76,4936 a −67,7062; Y −0,1360 a 4,1676 (Amazonía) | Linaje del `.shp.xml`: `C:\sinchi\…`, `labsigysr`, `6 SIATAC\…MAC_DatosAbiertos`. Es la capa de coberturas 1:25.000 del **Instituto SINCHI** para la Amazonía | **No.** Fuera del dominio (Amazonía, SINCHI): **no cubre el Valle de Aburrá**. Registrada en `HF_FUENTES_CN` como `cobertura_sinchi_2023_amazonia`, rol `descartada` (registro de Ingeniería BIAR, 2026-12-06). No se leyó completa |
| **IDEAM Cobertura de la Tierra 100K Periodo 2024** (respaldo, decisión 19) | **No está en el disco.** Catálogo de Objetos del IDEAM: `e_cobertura_tierra_2024`, UUID `65d97271-149f-4b75-a5d0-34f86cb7518a`, v1.0, vector, oficializada (creada 2026-05-15, modificada 2026-06-25) | Por registrar | 2024 | 1:100.000 | CORINE Land Cover adaptada para Colombia, nivel 3 (misma leyenda que la capa AMVA). Campos `codigo` (nivel más detallado), `nivel_1`…`nivel_6` ("código y nombre"; dominio `Nivel3_Corine` en `nivel_3`), `area_ha`, `nom_dpto`, `nom_mpio`, `Cod_dane_mpio`, `nom_aa`, `confiabili`, `cambio` | Nacional: cubre todo el dominio IDF | Elaborador: IDEAM, Subdirección de Ecosistemas e Información Ambiental | **Pendiente de descarga** (entidad oficial y metodología publicada). Hay que descargarla y registrar URL, fecha, CRS, documento y SHA-256 (`HF_FUENTES_CN` `cobertura_ideam_clc_2024`) |
| IDEAM CLC 2020 (antiguo respaldo) | No está en el disco | — | 2020 | 1:100.000 | Misma leyenda | — | — | **Sustituida por la versión 2024 (decisión 19).** Eliminada del manifiesto: no aporta frente a la 2024 |
| `coberturas96_wgs84.shp` (histórica) | `D:\SIG Colombia\Coberturas\` | EPSG:4326 | 1996 | No declarada | ~40 clases propias | Colombia | Ver §3 | **No.** Solo como origen histórico del 79,07 |

### 4.2 Suelos (cerrado en C3-0b, 2026-12-06)

**Respuesta corta de C3-0b**
- **Fuente principal: POMCA Aburrá, capa `Suelo`, 1:25.000 (Corantioquia, 2017).** Es admisible con condiciones. Cubre el 80,4 % del dominio IDF y más del 99,6 % de La Iguana, V1 y V2. La escala es **1:25.000**, no 1:100.000 como se supuso en C3-0.
- **El campo `CL_HIDROL` del POMCA no sirve:** vale "Suelos Tipo C" en los 742 polígonos, incluidos los aluviales mal drenados. Es un valor de relleno. El HSG se asigna con la regla NEH-630 (§4.2.2).
- **Respaldo: IGAC `ANTIOQUIA_SUELOS_VF`.** Hoy **no es admisible**. Es una copia de curso sin documento fuente, aunque su linaje apunta a IGAC Agrología `SUELOS_100K`. Pasa a admisible con la descarga oficial del IGAC.
- **`Suelos_Zonificación_Tierras.gdb` está vacía:** solo tiene tablas de sistema. Queda descartada.
- **HYSOGs250m no está en el disco.** El contraste queda **pendiente**.
- **CN con cobertura AMVA × suelo, sin doble conteo (§4.2.4), con las decisiones 1-30 de §7.1:**
  - **POMCA:** La Iguana **69,15**, V1 **67,39**, V2 **68,11** (C3-3d: `MQA` = C por la decisión 27; C3-3c: 68,82 / 67,39 / 68,11; antes de la decisión 22: 68,82 / 61,75 / 66,56).
  - **IGAC:** **73,21**, **71,90** y **69,42** (solo contraste).
  - Comparación: queda entre 16 y 22 puntos por debajo de 89,5, y por debajo de la envolvente C (entre 1,7 y 9,6 puntos).
  - **Provisional:** hereda la condición de la cobertura (decisión 7 de §7.1).
  - Cota superior, si todo el suelo fuera C: 78,7 / 73,6 / 77,1.

Copias verificadas con su `MANIFIESTO_SHA256.csv` (`R4_C3/verificar_manifiestos.py`), sin diferencias:

| Carpeta | En el manifiesto | SHA-256 coincide | `.lock` de 0 bytes (ignorados) | Distintos / faltan / sobran |
|---|---|---|---|---|
| `SUELOS_POMCA_ABURRA` | 1.388 | 1.262 | 126 | 0 / 0 / 0 |
| `SUELOS_IGAC_ANTIOQUIA` | 6 | 6 | 0 | 0 / 0 / 0 |
| `SUELOS_ZONIFICACION_TIERRAS` | 54 | 54 | 0 | 0 / 0 / 0 |

#### 4.2.1 Fuentes

| | **POMCA Aburrá, capa `Suelo`** (principal) | **IGAC `ANTIOQUIA_SUELOS_VF`** (respaldo) | `Suelos_Zonificación_Tierras.gdb` | HYSOGs250m (contraste) |
|---|---|---|---|---|
| Ruta | `D:\HidroFlow\01_DEM_HIDRO\SUELOS_POMCA_ABURRA\GDB_POMCA_2701_01.gdb`, capa `Suelo` | `…\SUELOS_IGAC_ANTIOQUIA\ANTIOQUIA_SUELOS_VF\ANTIOQUIA_SUELOS_VF.shp` | `…\SUELOS_ZONIFICACION_TIERRAS\Suelos_Zonificación_Tierras.gdb` | No está en el disco |
| Entidad responsable | **Corantioquia**, Subdirección de Planeación (custodio). Ejecutó **CPA Ingeniería** | **Probable IGAC, Subdirección de Agrología** (ver la fila "Procedencia"). No consta en los metadatos | — (proyecto ArcGIS personal) | ORNL DAAC (NASA) |
| Estudio / documento | Consultoría para actualizar el POMCA del río Aburrá, NSS 2701-01, **contrato CN-1504-168-2015**. Metadatos ISO 19139: `Suelo.pdf` (SHA-256 `2d99f96d…12df5db`) y `_13_SUELOS.pdf` (`884e6314…62c9b9c04`). Según el metadato, el mapa se hizo con la cartografía IGAC, ajustes con el DTM y reconocimiento de campo. Linaje: "POMCA 2007, información Corantioquia". Método: recopilación, sensores remotos, verificación con puntos de muestreo, edición 1:25.000 | Por la leyenda y la ruta de linaje: **Estudio General de Suelos y Zonificación de Tierras de Antioquia** (IGAC). Hay asociaciones con nombre (Tequendamita, Yarumal, Zulaibar, Niquía, Llano Largo), perfiles modales `A###` y % de cada componente. **No hay documento fuente en la carpeta** | — | DOI `10.3334/ORNLDAAC/1566` |
| Procedencia de la copia | GDB del anexo cartográfico del POMCA (OneDrive AMVA) | Carpeta de un curso de ArcGIS. El `.shp.xml` registra `CopyFeatures` el **2017-12-21** desde `\\SNC01\D$\juan.mendez\geodata\agrologia\SUELOS_100K\GEODATABASE\SUELOS_100K.gdb/SUELOS/ANTIOQUIA_SUELOS_VF`, con ediciones de 2017-03 y 2017-05 | La GDB **no contiene datos**: solo las 10 tablas de sistema (`GDB_SystemCatalog` … `GDB_EditingTemplateRelationships`) y el ítem raíz, sin clases, tablas ni dominios. GDAL no la abre (no tiene capas). **No deriva de ninguna fuente: está vacía** | — |
| Escala | **1:25.000** (`SCALE DENOMINATOR 25000` y título "1:25000. 2017") | 1:100.000, inferida de `SUELOS_100K`. No está declarada | — | 250 m |
| Fecha | Creación 2017-02-08, revisión 2017-11-26 (extensión temporal 2016-02-25 a 2017-11-26). Metadato 2018-10-22 | La copia es de 2017. **El año del estudio no consta en los datos** (por verificar con la memoria del IGAC) | — | — |
| SRS | EPSG:3116 + vertical WGS84 (CRS compuesto; ESRI 115700) | EPSG:3116. El `.shp` **no trae `.shx`**: se regeneró solo en la carpeta temporal (SHA-256 `3e804965…c2293cd8`). Tampoco trae `.cpg` y el `.dbf` está en UTF-8 | — | WGS84 |
| Polígonos / unidades | 742 polígonos, 16 UCS (`OBSERV`) | 6.250 polígonos, 83 UCS (`UCS`), 422 fases (`UCS_F`) | 0 | — |
| Dominio IDF cubierto | **80,4 %** | **100 %** | 0 % | — |
| La Iguana / V1 / V2 cubiertas | 99,86 / 99,76 / 99,63 % | 100 / 100 / 100 % | — | — |
| Unidad cartográfica | `OBSERV` (= 3 primeros caracteres de `SIMB_U_CAR`, p. ej. `MKA`), `SIMB_U_CAR` (con fase), `ID_UN_GEOM` (geomorfología) | `UCS`, `UCS_F` | — | — |
| Taxonomía | `RES_TAX_UC` (los 2 taxones principales) | `COMPONENTE` (todos los taxones) + `PORCENTAJE` + `PERFIL` | — | — |
| Textura | Solo en el texto de `CARACT_SUE`, y en 2 de 12 descripciones ("texturas medias") | En el texto de `CARACTERÍ` ("texturas medias", "medias y finas", "finas a medias", "variadas") | — | — |
| Drenaje natural | En el texto de `CARACT_SUE` ("mal drenados", "imperfectamente drenados", "nivel freático alto") | En el texto de `CARACTERÍ` ("bien drenados", "moderado a bueno", "pobre a imperfecto") | — | — |
| Profundidad efectiva | En el texto de `CARACT_SUE` ("superficiales", "moderadamente profundos", "profundos") | En el texto de `CARACTERÍ` | — | — |
| Limitantes | Texto: pedregosidad, aluminio, inundación. **Sin Ksat** | Texto: erosión, aluminio, inundación. **Sin Ksat** | — | — |
| Campo de HSG | **`CL_HIDROL`** (dominio `Dom_ClaseHidrol`: 10501-10504 = Tipo A-D) = **10503 "Tipo C" en los 742 polígonos**, incluidos `MKD` ("superficiales, nivel freático alto, mal drenados") y `MQF` (aluviales "mal drenados, inundables"). **Es un relleno: no se usa.** `TIPO_UN_CA` también es constante ("Consociación"), aunque las unidades tienen 2 taxones | No hay | — | Es el propio HSG (A-D y duales) |
| Datos puntuales | `PuntoMuestreoSuelo`: 46 perfiles con drenaje natural (`Dom_DreSuelo`), profundidad efectiva (`Dom_ProfEfec`) y taxonomía. Solo 1 cae en las cuencas (LV-08, V2). `MuestreoSueloFisicasTB` y `MuestreoSueloQuimicasTB`: **0 registros** | Códigos de perfil sin datos | — | — |
| Zona urbana | `SIMB_U_CAR = "ZU"`: 16 polígonos, 14.705 ha, sin taxonomía ni características. Son el 9,9 / 11,7 / 10,2 % de La Iguana / V1 / V2 | `UCS = "ZU"`, sin datos de suelo: 11,8 / 12,5 / 11,3 % | — | — |
| **Veredicto** | **Admisible con condiciones (principal).** Tiene entidad responsable, contrato, escala, fecha, SRS y metadato identificado por SHA-256. Condiciones: (1) HSG asignado con la regla de §4.2.2, **nunca `CL_HIDROL`**; (2) ZU con la decisión explícita de §4.2.2; (3) solo vale dentro del POMCA: una cuenca que salga del 80,4 % del dominio cubierto → **error** (decisión 5 de §7.1). Recomendable, no bloqueante: obtener la memoria técnica del componente suelos del POMCA (texturas y profundidades por UCS) | **No admisible tal como está** (procedencia indirecta, sin documento fuente ni año). **Pasa a admisible** si se reemplaza por la descarga oficial del IGAC (URL, fecha, SHA-256 y memoria del estudio) y se comprueba que coincide con esta copia. Entonces se usa **solo fuera del POMCA**, marcada como **"fuente secundaria 1:100.000"** (decisión 14). Dentro del POMCA no se usa nunca como fuente | **Descartada** (vacía) | **Pendiente** (descarga del usuario con registro de URL, versión, fecha y SHA-256) |

#### 4.2.2 Regla de asignación de HSG (NRCS NEH-630, cap. 7, 2009)

**Criterios de la tabla 7-1**, aplicados en este orden:
1. Capa impermeable al agua a menos de 50 cm → **D**.
2. Nivel freático alto a menos de 60 cm → **D** si no está drenado. Si está drenado → A/D, B/D o C/D según el Ksat.
3. Capa impermeable entre 50 y 100 cm, o nivel freático entre 60 y 100 cm. Se usa el Ksat de la capa menos transmisiva entre 0 y 50 cm:
   - más de 40 µm/s → **A**
   - de 10 a 40 µm/s → **B**
   - de 1 a 10 µm/s → **C**
   - 1 µm/s o menos → **D**
4. Capa impermeable y nivel freático a más de 100 cm. Se usa el Ksat de la capa menos transmisiva entre 0 y 100 cm:
   - más de 10 µm/s → **A**
   - de 4 a 10 µm/s → **B**
   - de 0,4 a 4 µm/s → **C**
   - 0,4 µm/s o menos → **D**

**Grupos duales (A/D, B/D, C/D) → D.** Se trata el suelo como **no drenado**. El alcantarillado urbano no abate el nivel freático del suelo, y ninguna fuente documenta drenaje artificial. Es la misma decisión de C3-3 en §8.

**Ninguna fuente trae Ksat.** La regla usa las clases descriptivas de la UCS:
- **Profundidad efectiva:** sustituye la profundidad a la capa restrictiva solo cuando la limitante es física (contacto lítico o paralítico, duripán, fragipán, otra capa de Ksat muy baja o nivel freático). **Una profundidad efectiva limitada por aluminio NO es capa restrictiva** (decisión 13): es una limitación química, no hidráulica.
- **Drenaje natural:** sustituye el nivel freático.
- **Textura:** sustituye el Ksat (guía de textura de NEH-630 cap. 7 y TR-55 apéndice A).

Tabla atributo → HSG (se aplica en orden; la primera condición que se cumple decide):

| # | Condición en la UCS | HSG | Caso NEH-630 |
|---|---|---|---|
| 1 | Zona urbana sin datos de suelo (POMCA `SIMB_U_CAR = ZU`; IGAC `UCS = ZU`) | **D** (base). Sensibilidad: **C** (decisión 2) | Perfil alterado (TR-55 apéndice A): relleno urbano compactado de saprolito franco-arcilloso → D |
| 2 | Profundidad < 50 cm por contacto lítico o paralítico, capa orgánica sobre roca u otra capa de Ksat muy baja ("superficiales", taxón `Lithic`). **No cuenta la limitación por aluminio** (decisión 13) | **D** | Criterio 1 |
| 3 | Drenaje pobre o muy pobre, pantanoso, "nivel freático alto" o "mal drenados" (taxones `Aqu-`) | **D** (dual → D) | Criterio 2 |
| 4 | Drenaje imperfecto (`Aquentic`, "imperfectamente drenados") | **C** como mínimo | Criterio 3 por el nivel freático (no puede ser A ni B) |
| 5 | Profundidad ≥ 50 cm, drenaje moderado a excesivo, **texturas medias** y taxón dominante ándico (`-udands`, `Andic`; material medial de cenizas) | **B** (decisión 3) | Criterios 3 y 4: Ksat de 10 a 40 µm/s en material medial |
| 5b | Andisol **sin textura declarada**, profundo o moderadamente profundo y bien drenado | **B**; sensibilidad C, B y D (decisión 10) | Igual que la regla 5 |
| 6 | Profundidad ≥ 50 cm, bien drenado, texturas **finas**, "medias y finas" o "finas a medias", en suelos óxicos o ándicos | **C**; sensibilidad D (decisión 9). Solo es D si está mal drenado o con capa restrictiva somera | La microagregación eleva la Ksat (NEH-630 cap. 7) |
| 7 | Profundidad ≥ 50 cm, bien drenado, textura **no declarada o "variadas"**, sin Andisol dominante | **C** salvo evidencia de perfiles; sensibilidad B y D (decisión 10) | — |
| 7b | Evidencia de perfiles: **2 o más perfiles distintos** de la UCS, **todos** con drenaje moderado a excesivo (de moderadamente bien a excesivamente drenado, decisión 26) y profundidad efectiva ≥ 75 cm | **B**; sensibilidad C (decisión 4, generalizada por la decisión 10; perfiles distintos por la decisión 22) | Criterios 3 y 4 |
| 7c | Evidencia de perfiles hacia abajo: **2 o más perfiles distintos** de la UCS, **todos** con profundidad efectiva < 50 cm o drenaje pobre (decisión 22) | **D** | Criterios 1 y 2 |
| 7d | Evidencia de perfiles **mixta** (decisiones 27 y 30): **2 o más perfiles distintos**, al menos uno de subida y al menos uno de bajada, no todos de bajada (sin ningún perfil de subida la evidencia no contradice la descripción y rige la regla por descripción, decisión 30). Fracción f de perfiles distintos con < 50 cm o drenaje pobre: 1/3 ≤ f < 2/3, o f ≥ 2/3 | f en [1/3, 2/3) → **C**; sensibilidad B y D (caso dudoso). f en [2/3, 1) → **D**; sensibilidad C | Criterios 1 y 2 (en parte de la unidad) |
| 8 | Profundidad ≥ 50 cm, texturas gruesas (arenosas) | A | No aparece en las cuencas |

**Perfiles distintos (decisión 22, C3-3c).** Solo cuentan perfiles distintos de `PuntoMuestreoSuelo`. Clave: `ID_PER_SUE` + geometría del punto (WKB); las 46 filas son 39 perfiles (FG1, FG2, FG3, FG4, FG7, FG8 y FG9 están repetidos con la misma geometría y los mismos atributos). "Bien drenados" se lee como en la regla 7b: drenaje moderado a excesivo (E, mE, B, M), es decir, de moderadamente bien a excesivamente drenado (decisión 26). El drenaje pobre incluye pobre (P), muy pobre (mP) y pantanoso (Pa); ningún perfil de la capa tiene muy pobre ni pantanoso. Las reglas 7b, 7c y 7d se evalúan sobre **todas** las unidades y, si se cumplen, deciden por encima de la descripción de la UCS (decisiones 22, 24 y 27); si no, decide la primera regla 1-7. 7b y 7c siguen exigiendo **todos** los perfiles distintos; 7d (decisión 27) cubre la evidencia mixta de bajada y solo aplica si al menos un perfil cumple la subida y al menos uno la bajada (decisión 30). `HF_HSG_UCS.json` v1.3 guarda los perfiles distintos de cada unidad (`n`, `n_subida`, `n_bajada`, `sube_B`, `baja_D`, `bajada_mixta`) y `hsg_ucs.py` recalcula la evidencia al cargar.

**Precedencia (decisión 29):** evidencia de perfiles distintos (reglas 7b, 7c y 7d) > asignación por componente (decisión 11) > descripción de la UCS, **cuando la evidencia contradice la descripción** (decisión 30). Cuando el grupo de una unidad lo decide la evidencia de perfiles, el componente dominante no lo cambia: `MKC` queda en B aunque su componente dominante sea `lithic hapludands` (D); la advertencia de componente dominante lo dice. `MKB` (bajada 1/2, ningún perfil de subida) no tiene evidencia que contradiga su descripción: sigue en D por la regla 2.

**Asignación por componentes (decisión 11).** Cada UCS tiene un **grupo por defecto**: el que resulta de las reglas 1-7d. Sus componentes taxonómicos lo heredan, salvo dos casos (que no se aplican cuando el grupo lo decide la evidencia de perfiles, decisión 29):
- Pasan a **D** los componentes con capa restrictiva o nivel freático: `Lithic`, suelos orgánicos (`-saprists`, `-fibrists`, `-hemists`), "Afloramientos rocosos", horizonte plácico (`Placudands`; decisión 15) y gran grupo ácuico (`Endoaquepts`, `Fluvaquents`…; decisión 1).
- Pasan a **C como mínimo** los subgrupos ácuicos (`Aquic`, `Fluvaquentic`, `Aquentic`, `Oxyaquic`), que indican drenaje imperfecto.

Con esos grupos, la UCS se convierte en una **distribución de grupos de suelo**:
- **IGAC:** los componentes de `COMPONENTE` se ponderan por `PORCENTAJE`. Ambas listas cuadran (mismo número, Σ = 100 %) en todas las UCS de las tres cuencas.
- **POMCA:** no tiene porcentajes. Se usa el **componente dominante** (primer taxón de `RES_TAX_UC`) y la salida lleva una **advertencia** por cada UCS (8 advertencias en `salidas/c3_0b/calcular_c3_0b.txt`).

**UCS que tocan La Iguana, V1 y V2** (% del área de cada cuenca):

| Fuente | UCS | Taxonomía / descripción | La Iguana | V1 | V2 | Regla y decisión | Grupo por defecto | Distribución resultante | Sensibilidad |
|---|---|---|---|---|---|---|---|---|---|
| POMCA | `MKA` | Typic Hapludands, Typic Fulvudands; moderadamente profundos; texturas medias. Perfiles distintos: 4 de 4 bien drenados, 75-150 cm | 72,58 | 45,42 | 75,28 | 5 (D3) | **B** | B 100 % (dominante) | — |
| POMCA | `AKB` | Andic Dystrudepts, Typic Hapludands; moderadamente profundos, sin textura. Perfiles distintos: 2 de 2 con drenaje moderado, 75-150 cm | 13,93 | — | — | 5b (D10) | **B** | B 100 % | C; B y D |
| POMCA | `MQA` | Typic Hapludands, Typic Dystrudepts; moderadamente profundos, sin textura. Perfiles distintos: 3 de 6 con < 50 cm (7 filas) | 3,37 | — | — | 7d (D10, **D27**; antes 5b) | **C** (antes B) | C 100 % | B y D |
| POMCA | `MQB` | Typic y Humic Dystrudepts. **1 perfil distinto** (FG7, excesivamente drenado, 100-150 cm; 2 filas): no cumple 7b ni 7d | — | 37,37 | 11,28 | 7 (D10, **D22**, D28; antes 7b por D4) | **C** | C 100 % | B; B y D |
| POMCA | `MQD` / `MQE` | Humic y Oxic Dystrudepts; moderadamente profundos, sin textura. Perfiles distintos: 1 de 2 con < 50 cm | 0,07 | 5,29 | 1,95 | 7d (D10, D27; antes 7) | **C** | C 100 % | B y D |
| POMCA | `MKB` | Lithic Hapludands, Haplofibrists; superficiales, orgánicos. Perfiles distintos: 1 de 2 con < 50 cm (25-50 y 50-75 cm), ninguno de subida | 0,07 | — | — | 2 (D11, **D30**: no aplica 7d) | **D** | D 100 % | C |
| POMCA | `MKD` | Typic Endoaquepts, Typic Dystrudepts; superficiales, nivel freático alto, mal drenados. Perfiles distintos: 4 de 5 con < 50 cm | — | — | 0,92 | 7d (D27; coincide con 2 y 3, D1) | **D** | D 100 % | C |
| POMCA | ZU | Zona urbana | 9,85 | 11,68 | 10,19 | 1 (D2) | **D** | D 100 % | C |
| IGAC | `TE` (fases b-f) | As. Tequendamita (35/25/20/5/5/5/5 %): Hapludands, Fulvudands, Hydric Fulvudands, Andic Dystrudepts, **Typic Placudands**, Typic Dystrudepts, Thaptic Hapludands; profundos a moderadamente profundos, bien drenados, texturas medias. Perfiles POMCA: 9 de 11 con ≥ 50 cm | 58,62 | 16,91 | 70,36 | 5 (D3) | **B** | B 95 % · D 5 % (Placudands) | — |
| IGAC | `YA` | As. Yarumal (35/25/25/5/5/5 %): profundos, bien drenados, texturas medias y finas. Perfiles POMCA: 5 de 10 con < 50 cm | 17,17 | — | — | 6 (D9, D10) | **C** | C 100 % | D; B y D |
| IGAC | `ZL` | As. Zulaibar (35/30/20/5/5/5 %; incluye **Typic Placudands** 5 %): profundos, drenaje moderado a bueno, texturas variadas. 1 perfil POMCA (insuficiente) | 12,05 | — | — | 7 (D10) | **C** | C 95 % · D 5 % | B y D |
| IGAC | `NQ` | As. Niquía (50/30/20 %): Typic Dystrudepts, Udorthents, Fulvudands; profundos, bien drenados, texturas finas a medias. Sin perfiles | — | 70,59 | 18,38 | 6 (D9) | **C** | C 100 % | D; B y D |
| IGAC | `LL` | As. Llano Largo (50/35/15 %): Lithic Hapludands, Haplosaprists, afloramientos; superficiales | 0,36 | — | — | 2 | **D** | D 100 % | — |
| IGAC | ZU | Zona urbana | 11,80 | 12,50 | 11,26 | 1 (D2) | **D** | D 100 % | C |

Las decisiones 9, 10, 13, 22 (que revisa la 4) y 27-30 resuelven todos los casos dudosos (§7.1). Las unidades del POMCA que no tocan las tres cuencas (`AKA`, `AKC`, `AKD`, `MKC`, `MLA`, `MQC`, `MQF`) están en §7.5 (decisión 24) y en §7.4 (C3-3d, decisiones 27, 29 y 30). **Unidades dudosas**, que reportan sensibilidad con todo en B, todo en C y todo en D: `AKA`, `AKB`, `MKC`, `MLA`, `MQA`, `MQB`, `MQC`, `MQD`, `MQE` (POMCA; en las tres cuencas: `AKB`, `MQA`, `MQB`, `MQD`, `MQE`) y `YA`, `ZL`, `NQ` (IGAC).

#### 4.2.3 Contraste con los perfiles del POMCA (`PuntoMuestreoSuelo`)

46 filas con drenaje natural y profundidad efectiva codificados (`R4_C3/salidas/c3_0b/perfiles_pomca.txt`), que son **39 perfiles distintos** (C3-3b; decisión 22). Recuentos con perfiles distintos:
- **`MKA`** (B; 72 % de La Iguana y 75 % de V2): 4 de 4 perfiles **bien drenados, de 75 a 150 cm**. Coherente con B. Es el único perfil dentro de las cuencas: LV-08 en V2 (Typic Hapludands medial, bien drenado, 75-100 cm).
- **`AKB`** (B): 2 de 2 perfiles con drenaje moderado y 75 a 150 cm. Coherente con B.
- **`MQA`** (**C** desde la decisión 27; antes B): 3 de 6 perfiles distintos con menos de 50 cm (7 filas). No cumple la regla de bajada 7c porque no son todos, pero la fracción (1/2) está en [1/3, 2/3): regla 7d → C, dudosa, sensibilidad B y D.
- **`MQB`** (**C** desde la decisión 22; antes B por la decisión 4): **1 perfil distinto** (FG7, excesivamente drenado, 100-150 cm; aparece en 2 filas). No cumple la regla 7b. B queda como sensibilidad.
- **`MKD`** (D): 4 de 5 perfiles con menos de 50 cm. Coherente con D, por profundidad aunque no por drenaje. Desde la decisión 27 es la regla 7d (fracción ≥ 2/3) → D con sensibilidad C.
- **`MQD`** y **`MQE`** (C): 1 de 2 perfiles con 25-50 cm. No cumplen la regla 7b; desde la decisión 27, regla 7d (fracción 1/2) → C, el mismo grupo.
- **`MKB`** (D): 1 de 2 perfiles con < 50 cm (SA-15, 25-50 cm; SA-14, 50-75 cm) y ninguno de subida. La evidencia no contradice la descripción (Lithic, orgánicos, superficiales): no aplica la regla 7d y sigue en D por la regla 2, con sensibilidad C (decisión 30).
- **Perfiles del POMCA dentro de las UCS del IGAC** (`perfiles_pomca.py` con la ruta del IGAC):
  - `TE`: 9 de 11 con ≥ 50 cm. Coherente con B.
  - `YA`: 5 de 10 con < 50 cm. Sin evidencia para B.
  - `ZL`: 1 perfil (moderado, 100-150 cm). Insuficiente para la regla 7b.
  - `NQ`: ninguno.

#### 4.2.4 CN ponderado por cuenca (cobertura AMVA 2022-2023 × suelo)

`R4_C3/calcular_c3_0b.py`.

**Cálculo:**
- Intersección de polígonos cobertura × suelo dentro de la cuenca (EPSG:32618).
- CN = Σ Aᵢ · Σ_f w_f · Σ_g p_g · CN(f, g) / Σ Aᵢ sobre el área cruzada:
  - w_f = peso de la fila TR-55 f en la clase N3 (1 salvo mosaicos).
  - p_g = fracción del grupo de suelo g en la UCS (decisión 11).
- El área cruzada es el 99,55-99,99 % de la cuenca; el borde sin capa queda fuera del denominador.
- Condición AMC II.

**Tabla de CN:** el catálogo `CATALOGO_CN_OFICIAL_001` **con la corrección de C3-1** (cultivos en hilera recta, buena = 67/78/85/89; agua = 98) y las **filas añadidas por la decisión 12** (ver C3-1 en §8).

**Mapeo CORINE N3 → fila** (anticipo de C3-2, en el script; una clase sin fila da error):
- Tejido urbano continuo → comercial 85 % (89/92/94/95).
- Tejido urbano discontinuo → residencial 65 % (77/85/90/92).
- **Zonas industriales o comerciales → industrial 72 % (81/88/91/93).**
- **Red vial → 98** (calles pavimentadas con bordillo y alcantarillado).
- **Afloramientos rocosos → 98** (supuesto marcado). Sensibilidad: suelo desnudo.
- Zonas verdes, instalaciones recreativas, pastos limpios, pastos arbolados y herbazal → pastos buena (= *open space good*).
- **Pastos enmalezados → pastos regular (49/69/79/84).**
- **Mosaicos → partes iguales de los componentes que nombra la clase.** Sensibilidad 70/30 en ambos sentidos.
  - Pastos y cultivos → pastos buena + cultivos hilera recta.
  - Pastos con espacios naturales → pastos buena + "espacios naturales".
  - Cultivos y espacios naturales → cultivos + "espacios naturales".
  - Cultivos, pastos y espacios naturales → los tres, ⅓ cada uno. Sensibilidad: 70 % al primero o al último, el resto repartido.
  - "Espacios naturales" → matorral buena (decisión 16).
- Mosaico de cultivos y cultivos permanentes → cultivos hilera recta, buena.
- Bosques y plantación → bosque buena.
- Vegetación secundaria y arbustal → matorral buena.
- Extracción minera y tierras desnudas → suelo desnudo.

**Sin doble conteo:** el % impermeable está dentro de las filas urbanas de TR-55. No se mezcla con CN 98 (regla de §6), y el % derivado de §5.3 solo se informa.

**Reproducibilidad:** dos corridas dieron el mismo SHA-256 de `resultados_c3_0b.json`. Las cifras POMCA vigentes (C3-3d, decisiones 1-30) salen de `hf_geo/producir_hsg` (dos corridas, mismo SHA-256; §7.4). `resultados_c3_0b.json` se conserva como evidencia de C3-0b: su base POMCA es la que ahora es la sensibilidad `MQB` = B en V1 y V2 y `MQA` = B en La Iguana; su `cn_MQB_C` es la cifra vigente de V1 y V2.

| CN (AMC II) | La Iguana | V1 | V2 |
|---|---|---|---|
| Motor actual (`--cn 88 --impermeable 15`) | 89,5 | 89,5 | 89,5 |
| Dato gobernado `HF_CN_001` | 79,07 | — | — |
| Envolvente de §5.2 (mod_12, Urbano = residencial), C / D | 77,5 / 82,6 | 73,3 / 79,3 | 76,5 / 81,8 |
| Envolvente con el mapeo N3 de esta unidad (decisión 12), A / B / C / D | 52,5 / 68,3 / 78,7 / 83,5 | 45,1 / 60,9 / 73,6 / 79,6 | 48,0 / 65,8 / 77,1 / 82,3 |
| **AMVA × POMCA, decisiones 1-30 (CN vigente, provisional; C3-3d)** | **69,15** | **67,39** | **68,11** |
| — antes de la decisión 27 (C3-3c, decisiones 1-25: `MQA` = B) | 68,82 | 67,39 | 68,11 |
| — antes de la decisión 22 (`MQB` = B, decisiones 1-21) | 68,82 | 61,75 | 66,56 |
| — ZU = C | 69,00 | 67,26 | 67,99 |
| — `MQB` = B (decisión 4, revisada por la 22) | 69,15 | 61,75 | 66,56 |
| — `MQA` = B (decisión 10, revisada por la 27) | 68,82 | 67,39 | 68,11 |
| — `AKB` = C (sustituye a "`AKB` y `MQA` = C": `MQA` ya es C) | 70,82 | 67,39 | 68,11 |
| — `MKD` = C (sensibilidad de la regla 7d) | 69,15 | 67,39 | 68,05 |
| — dudosos (`AKB`, `MQA`, `MQB`, `MQD`, `MQE` en las cuencas) todo B / todo C / todo D | 68,82 / 70,82 / 71,77 | 61,28 / 67,39 / 70,26 | 66,31 / 68,11 / 68,95 |
| — mosaicos 70/30 (primer / último componente al 70 %) | 69,19 / 69,11 | 67,39 / 67,39 | 68,12 / 68,10 |
| — afloramientos rocosos = suelo desnudo | 69,15 | 67,39 | 68,11 |
| **AMVA × IGAC, decisiones 1-14 (solo contraste)** | **73,21** | **71,90** | **69,42** |
| — ZU = C | 73,00 | 71,72 | 69,24 |
| — `YA` y `NQ` = D | 74,15 | 76,74 | 70,59 |
| — dudosos (`YA`, `ZL`, `NQ`) todo B / todo C / todo D | 69,60 / 73,21 / 74,90 | 61,60 / 71,90 / 76,74 | 66,93 / 69,42 / 70,59 |
| — mosaicos 70/30 (primer / último componente al 70 %) | 73,24 / 73,18 | 71,90 / 71,89 | 69,43 / 69,41 |
| — afloramientos rocosos = suelo desnudo | 73,20 | 71,90 | 69,42 |

Distribución de grupos de suelo resultante (% del área cruzada; ZU incluida en D):

| Fuente | La Iguana | V1 | V2 |
|---|---|---|---|
| POMCA (C3-3d, `MQA` = C) | B 86,6 · C 3,5 · D 9,9 | B 45,4 · C 42,8 · D 11,7 | B 75,5 · C 13,3 · D 11,2 |
| POMCA (C3-3c, `MQB` = C) | B 90,0 · C 0,1 · D 9,9 | B 45,4 · C 42,8 · D 11,7 | B 75,5 · C 13,3 · D 11,2 |
| POMCA (C3-0b, `MQB` = B) | B 90,0 · C 0,1 · D 9,9 | B 83,0 · C 5,3 · D 11,7 | B 86,9 · C 2,0 · D 11,2 |
| IGAC | B 55,7 · C 28,6 · D 15,7 | B 15,9 · C 70,7 · D 13,4 | B 66,7 · C 18,5 · D 14,8 |

**Cambio frente a las cifras anteriores.**
- **C3-3d (decisiones 27 y 30):** en La Iguana `MQA` (3,38 % del área cruzada) pasa de B a C; `MKB` sigue en D (decisión 30). El CN sube 0,33 puntos (68,8203 → 69,1476). V1 y V2 no cambian: sus unidades (`MKA`, `MQB`, `MQD`, `MKD`, ZU) mantienen el grupo. En V2, `MKD` gana la sensibilidad C (68,05). En La Iguana el C sube de 0,07 a 3,45 % y el D queda en 9,93 %.
- **C3-3c (decisión 22):** `MQB` pasa de B a C. La Iguana no tiene `MQB` y no cambia. V1 sube 5,64 puntos (61,75 → 67,39; `MQB` es el 37,5 % del área cruzada) y V2 sube 1,55 (66,56 → 68,11; `MQB` es el 11,3 %). Son exactamente las cifras de la sensibilidad `MQB` = C de C3-0b.
- **C3-0b (decisiones 9-14), registro:** con `MQB` = B, el POMCA daba antes 68,45 / 61,26 / 66,26, y el IGAC 72,45 / 71,43 / 68,55. Subió entre 0,3 y 0,9 puntos por dos motivos:
  - Las filas nuevas de cobertura (decisión 12): red vial a 98, industrial 72 %, pastos enmalezados a regular, mosaicos con cultivos.
  - En el IGAC, además, la ponderación por componentes (decisión 11): el 5 % de `Typic Placudands` en `TE` y `ZL` cuenta como D.

Lectura:
- **Frente al motor:** con suelo real, el CN queda entre **67,4 y 73,2**, entre 16 y 22 puntos por debajo del 89,5 actual.
- **Frente a la envolvente C** (con el mismo mapeo): −9,6 / −6,2 / −8,9 puntos con POMCA y entre −1,7 y −7,6 con IGAC. Con POMCA, La Iguana queda cerca de la envolvente B (+0,8); V1 y V2 quedan entre B y C (+6,5 y +2,4 sobre B) porque `MQB` ya cuenta como C. Los Andisoles de cenizas (`MKA`, `TE`) dominan las laderas.
- **El dato crítico sigue siendo el grupo de los Andisoles.** Si todo fuera C, el CN sería el de la envolvente C (78,7 / 73,6 / 77,1). Ese es el techo plausible con estas fuentes. Con todos los dudosos en D, el POMCA llega a 71,8 / 70,3 / 69,0.
- **POMCA frente a IGAC:**
  - La Iguana: 4,1 puntos (antes 4,4; `MQA` ahora en C).
  - V1: 4,5 puntos (antes 10,2; IGAC `NQ`, 71 % C, frente a POMCA con `MKA` en B y `MQB` ahora en C).
  - V2: 1,3 puntos (antes 2,9).
  La diferencia viene de la escala (1:25.000 frente a 1:100.000) y de la textura declarada.
- **Coberturas:** los mosaicos (≤ 0,04 puntos) y los afloramientos (≤ 0,01) apenas pesan en estas cuencas.
- **ZU pesa poco** (≤ 0,2 puntos entre C y D). Entre el 88 y el 99,5 % del área ZU de suelo es urbana en la capa AMVA, así que la mayor parte cae en filas urbanas, que varían poco entre C y D. La mayoría del área urbana AMVA (33 % de La Iguana) está sobre UCS con suelo descrito (p. ej. `MKA`): la mancha urbana de 2022-2023 es más grande que la ZU de 2017.
- **V3 no se calculó** porque no está delimitada en este diagnóstico. Queda para C3-3.

#### 4.2.5 Recomendación de fuente de suelos

1. **Principal: POMCA Aburrá, capa `Suelo` (Corantioquia, 1:25.000, 2017)**, con la regla de §4.2.2. Es la fuente más detallada, con entidad y metadato identificados y verificación de campo. **No se usa su campo `CL_HIDROL`.**
2. **Fuente secundaria: IGAC 1:100.000** (decisiones 5 y 14 de §7.1):
   - Dentro del POMCA se usa siempre el POMCA. El IGAC sirve solo como contraste de escala.
   - Fuera del POMCA (el 19,6 % del dominio IDF), el IGAC pasa a ser fuente cuando su descarga oficial esté en disco con su documento. Queda marcado como **"fuente secundaria 1:100.000"**.
   - **Mientras tanto, una cuenca fuera del POMCA → error.**
3. **Contraste: HYSOGs250m**, pendiente de descarga.
4. **Descartadas:**
   - `Suelos_Zonificación_Tierras.gdb`: vacía.
   - SoilGrids 0-5 cm (`HF_HSG_001`): histórica (§2.2).

---

## 5. CN ponderado y % impermeable para La Iguana, V1 y V2

Cuencas delimitadas con `hf_geo.cli delimitar` (DEM Copernicus GLO30, mismo comando que R4-M0) en una carpeta temporal. Áreas: **50,6718 / 5,0202 / 35,1171 km²**, iguales a la línea base. `mod_12_coberturas.ejecutar` se usó **sin modificar** con la capa AMVA.

**No se puede dar un CN admisible:** falta el HSG (§4.2). En su lugar se reporta:
- el método histórico del 79,07;
- una **envolvente** con HSG uniforme (todo B, todo C, todo D) sobre la cobertura AMVA, con la tabla del catálogo (Urbano = fila residencial, Pastos = condición buena).

La envolvente es **ilustrativa y no se puede adoptar**.

> **C3-0b:** el CN con HSG real (cobertura AMVA × POMCA o IGAC, regla NEH-630) está en **§4.2.4**. Esta sección se deja como estaba en C3-0.

### 5.1 Coberturas (capa AMVA → `mod_12`, % de la cuenca)

| Clase HF (mod_12) | La Iguana | V1 | V2 |
|---|---|---|---|
| Urbano | 32,8 | 28,4 | 29,8 |
| Pastos | 34,0 | 6,1 | 22,8 |
| Bosque | 16,4 | 12,3 | 36,4 |
| Matorral | 13,1 | 53,2 | 9,8 |
| Herbazal | 2,5 | — | — |
| Cultivos | 1,0 | — | 1,2 |
| Suelo desnudo | 0,2 | — | — |

Desglose del "Urbano" (CORINE N3, % de la cuenca):

| Clase | La Iguana | V1 | V2 |
|---|---|---|---|
| Tejido urbano continuo | 22,22 | 16,70 | 10,19 |
| Tejido urbano discontinuo | 9,16 | 7,89 | 18,68 |
| Zonas industriales o comerciales | 0,28 | — | 0,06 |
| Red vial | 0,59 | — | — |
| Zonas verdes urbanas (permeable) | 0,21 | **3,74** | 0,77 |
| Extracción minera (permeable) | 0,34 | — | — |

Contraste con el ráster 2024 (Esri/IO, % de píxeles):

| Clase | La Iguana | V1 | V2 |
|---|---|---|---|
| Construido | 43,9 | 30,1 | 41,2 |
| Árboles | 43,1 | 67,1 | 44,3 |
| Pastizal/matorral | 12,9 | 2,4 | 13,9 |

### 5.2 CN

| Método | La Iguana | V1 | V2 |
|---|---|---|---|
| Motor actual (`--cn 88 --impermeable 15`) → CN efectivo | 89,5 | 89,5 | 89,5 |
| Dato gobernado `HF_CN_001` | 79,07 | — | — |
| Método del 79,07 reproducido (coberturas96 + HSG global B 11,4 / C 88,6) | 79,06 | 69,89 | 72,68 |
| AMVA + mod_12 + catálogo, **todo HSG B** | 66,3 | 60,2 | 64,8 |
| AMVA + mod_12 + catálogo, **todo HSG C** | 77,5 | 73,3 | 76,5 |
| AMVA + mod_12 + catálogo, **todo HSG D** | 82,6 | 79,3 | 81,8 |

Lectura:
- Con cualquier HSG plausible (C a D), el CN de coberturas de las tres cuencas queda entre **73 y 83**. Siempre está **por debajo de 88/89,5**.
- El HSG mueve el CN entre 16 y 19 puntos, la cobertura menos. **El suelo es el dato crítico.**

### 5.3 % impermeable derivado de las coberturas

Supuestos explícitos por clase N3, tomados de TR-55 Tabla 2-2a como guía. **Son una decisión de hidrología pendiente**:

| Clase N3 | % imp. supuesto |
|---|---|
| Tejido urbano continuo | 85 |
| Tejido urbano discontinuo | 65 |
| Industriales o comerciales | 72 |
| Red vial | 98 |
| Zonas verdes urbanas, instalaciones recreativas, extracción minera | 0 |
| Resto | 0 |

| | La Iguana | V1 | V2 |
|---|---|---|---|
| % impermeable derivado | **25,6** | **19,4** | **20,9** |
| % "Urbano" de mod_12 | 32,8 | 28,4 | 29,8 |
| Valor por defecto del motor | 15 | 15 | 15 |

---

## 6. Doble conteo

- **Las filas urbanas de TR-55 ya incluyen el impermeable.** La Tabla 2-2a da CN compuestos que suponen el % impermeable indicado (65 % residencial, 85 % comercial) con CN 98, y el resto como espacio abierto en buena condición. El catálogo los copia así (`CATALOGO_CN_OFICIAL_001.md:39-40`).
- **`calcCNdinamico` mezcla otra vez con 98** (`hidroEngine.js:95-99`). Si el CN base sale de coberturas con filas urbanas y además se pasa `--impermeable` > 0, el área urbana cuenta dos veces.
- El propio catálogo prevé el paso "Ajuste por impermeabilidad urbana y AMC" después de la tabla (`CATALOGO_CN_OFICIAL_001.md:59`): ahí está el doble conteo de diseño.

Efecto medido (CN de coberturas con HSG C y, además, mezcla con el % impermeable derivado de §5.3):

| | La Iguana | V1 | V2 |
|---|---|---|---|
| CN coberturas (C) | 77,48 | 73,26 | 76,48 |
| + mezcla `calcCNdinamico` con %imp derivado | 82,74 | 78,05 | 80,98 |
| Sobrestimación | **+5,3** | **+4,8** | **+4,5** |

Con el 15 % por defecto sobre el 79,07: 79,07·0,85 + 98·0,15 = **81,9** (+2,8).

**Regla para C3 (decisión de arquitectura; se implementa en C3-5):**
- **Cuando el CN proviene de C3, el % impermeable ya está en las filas urbanas de TR-55, y `calcCNdinamico` no vuelve a mezclar con CN 98.** La fracción impermeable que entra en la mezcla es 0. El % derivado solo se informa.
- Las filas urbanas se eligen según la densidad CORINE (continuo → comercial/85 %, discontinuo → residencial/65 %), o se usa la fórmula compuesta TR-55 (fig. 2-3) con el % de cada polígono. **Nunca las dos cosas.**

---

## 7. Qué falta (el diagnóstico se detiene aquí)

Los suelos se cerraron en C3-0b (§4.2). La fuente principal (POMCA `Suelo`, 1:25.000) está en el disco, verificada y es admisible con condiciones. Lo que sigue **no bloquea C3-3** para cuencas dentro del POMCA:

| Falta | Fuente oficial que lo cubre | Cómo obtenerlo en este equipo |
|---|---|---|
| **Suelos para el 19,6 % del dominio IDF fuera del POMCA**, y respaldo admisible | **IGAC, Estudio General de Suelos de Antioquia 1:100.000** (descarga oficial, no la copia del curso) con su memoria técnica | Descarga del usuario desde los servicios de datos abiertos del IGAC. Registrar URL, fecha y SHA-256, y comprobar que coincide con `ANTIOQUIA_SUELOS_VF` (geometría y `UCS_F`). Hasta entonces, una cuenca fuera del POMCA → error |
| Memoria técnica del componente suelos del POMCA (texturas, profundidades y drenaje por UCS) | Corantioquia, POMCA Aburrá (contrato CN-1504-168-2015), capítulo de suelos | Pedirla a Corantioquia o buscarla en el anexo del POMCA. Permitiría resolver los casos dudosos que quedan en §4.2.2 (en las cuencas: `AKB`, `MQA`, `MQB`, `MQD`, `MQE`). **No bloquea** |
| HSG de contraste | **HYSOGs250m** (ORNL DAAC, DOI `10.3334/ORNLDAAC/1566`). **No está en el disco** | Descarga del usuario (requiere cuenta Earthdata). Registrar URL, versión, fecha y SHA-256. El contraste de C3-3 queda pendiente de esto |
| Documento de fuente de la cobertura (AMVA 2022-2023 o IDEAM Cobertura de la Tierra 2024) en disco | AMVA o IDEAM (§4.1) | **Bloquea la adopción del CN de C3** (decisión 7 de §7.1). Sin él, el CN de C3 es provisional |
| CN del componente de hidrología del POMCA Aburrá | Corantioquia, POMCA Aburrá, diagnóstico (hidrología) | Buscar el documento (ruta y valores). **No está en las carpetas `SUELOS_*`.** Contraste de C3-3 (decisión 8b) |
| Coordenadas del punto de cierre de V3 | — | Para delimitarla y extender la tabla de §4.2.4 en C3-3 |
| Cobertura de respaldo (si no aparece el documento AMVA) | **IDEAM Cobertura de la Tierra 2024, 1:100.000 (decisión 19)** | Descarga del usuario desde los geoservicios del IDEAM. Registrar URL, fecha y SHA-256 |
| Documento de fuente de la cobertura AMVA 2022-2023 | AMVA (Subdirección / Control y Vigilancia): entidad, insumo (¿Ortofoto 2021?), escala, metodología CORINE Colombia (IDEAM 2010), fecha | Pedirlo al AMVA. Opcional: el producto "Calculo_CN / Coberturas_con_suelos" (2022-11) de su linaje, como contraste independiente |
| Registro de descarga del ráster 2024 | Esri Living Atlas, *Sentinel-2 10m Land Use/Land Cover* (Impact Observatory) | Anotar versión y URL de descarga |
| Cobertura del 13,9 % del dominio IDF fuera de la capa AMVA | IDEAM Cobertura de la Tierra 2024 (la misma descarga de arriba) | — |

### 7.1 Decisiones de Ingeniería BIAR sobre suelos y CN — **DECIDIDAS (1-21: 2026-12-06; 22-31: 2026-12-07)**

| # | Decisión | Dónde se aplica |
|---|---|---|
| 1 | **Grupos duales A/D, B/D y C/D → D** (condición natural no drenada, NEH-630 cap. 7). Aprobado | Regla 3 de §4.2.2; C3-3 |
| 2 | **Zona urbana ZU (sin datos de suelo) → D.** C se reporta como sensibilidad. Aprobado | Regla 1 de §4.2.2; §4.2.4; C3-3 |
| 3 | **Andisoles de ceniza con texturas medias → B**, respaldado por los perfiles de `PuntoMuestreoSuelo`. Aprobado | Regla 5 de §4.2.2 (`MKA`, `TE`); §4.2.3 |
| 4 | **`MQB` → B.** Manda la evidencia de los perfiles (excesivamente drenados, 100-150 cm); C solo como sensibilidad. La prudencia se expresa en la sensibilidad, no en la asignación | Tabla de UCS de §4.2.2; §4.2.4 (al decidirse: V1 67,08 → 61,26; V2 67,81 → 66,26. Con las decisiones 9-14: 61,75 y 66,56). **Revisada por la decisión 22:** `MQB` tiene 1 perfil distinto → C (V1 **67,39**, V2 **68,11**); B queda como sensibilidad |
| 5 | **Cuenca fuera de la cobertura del POMCA → error**, igual que fuera del dominio IDF. **IGAC solo con la descarga oficial del IGAC** | §4.2.1 (veredicto), §4.2.5; C3-3 |
| 6 | **`CL_HIDROL` del POMCA: no utilizable** (relleno constante). No se usa en ningún flujo | §4.2.1; C3-3 |
| 7 | **Admisibilidad combinada:** el CN de C3 hereda la condición de la cobertura. Mientras no haya en disco documento de fuente de AMVA 2022-2023 o de IDEAM Cobertura de la Tierra 2024, el CN de C3 es **provisional** y el motor no lo usa por defecto | §4.2.4; C3-3 y C3-5 |
| 8 | **Criterios de aceptación adicionales de C3-3:** (a) contraste con HYSOGs250m cuando esté en disco; (b) contraste con los CN del componente de hidrología del POMCA Aburrá si el documento existe (registrar ruta y valores, sin inventar); (c) sensibilidad de Qp a ARC I/II/III reportada en C4, con ARC II como valor de diseño | C3-3; C4 |
| 9 | **Textura fina en suelos óxicos o ándicos** (IGAC `YA`, `NQ`) **→ C**; D como sensibilidad. Solo es D si está mal drenado o tiene capa restrictiva somera. La microagregación eleva la Ksat (NEH-630 cap. 7) | Regla 6 de §4.2.2; §4.2.4 |
| 10 | **Andisoles sin textura declarada** (`AKB`, `MQA`) **→ B** si son profundos y bien drenados (igual que `MKA` y `MQB`); C como sensibilidad. **`MQD`, `MQE`, `ZL` y `YA` → C**, salvo evidencia de perfiles (criterio de la decisión 4, regla 7b: ninguna lo cumple). **Todo caso dudoso reporta sensibilidad B y D**. **`MQA` revisada por la decisión 27** (evidencia mixta → C) | Reglas 5b, 7 y 7b de §4.2.2; §4.2.4 |
| 11 | **Asociaciones → los componentes se ponderan por `PORCENTAJE`.** Si falta, se usa el componente dominante con advertencia en la salida | §4.2.2 (asignación por componentes); C3-3 |
| 12 | **Coberturas sin fila** (van al catálogo de C3-1, con fuente citada): industrial 72 % imp. → 81/88/91/93; comercial 85 % imp. → 89/92/94/95 (TR-55 tabla 2-2a); red vial → 98 (calles pavimentadas con bordillo); afloramientos rocosos → 98, como supuesto marcado y con sensibilidad; pastos enmalezados → pastos condición regular 49/69/79/84; mosaicos → 50/50 de los dos componentes que nombra la clase CORINE, con sensibilidad 70/30 en ambos sentidos. **Cualquier clase sin mapear sigue dando error** | §4.2.4; C3-1; C3-2 |
| 13 | **Profundidad efectiva limitada por aluminio → NO es capa restrictiva.** Es una limitación química, no hidráulica. NEH-630 solo cuenta contacto lítico o paralítico, duripán, fragipán o capa de Ksat muy baja | Regla 2 de §4.2.2 |
| 14 | **Alcance de la decisión 5:** dentro del POMCA, siempre POMCA. Fuera del POMCA, el IGAC pasa a ser fuente solo cuando la descarga oficial esté en disco con su documento, marcada como **"fuente secundaria 1:100.000"**. Mientras tanto, error | §4.2.1, §4.2.5; C3-3; C3-5 |
| 15 | **`Typic Placudands` → D.** El horizonte plácico es una capa cementada que retiene agua colgada (NEH-630 cap. 7). Sin profundidad en la fuente → D. Afecta solo al IGAC (5 % de `TE` y `ZL`) | §4.2.2 (asignación por componentes); catálogo C3-1 (`decisiones`); C3-3 |
| 16 | **"Espacios naturales" de los mosaicos CORINE → matorral en condición buena** (TR-55 tabla 2-2c, *brush, good*: 30/48/65/73) | Catálogo C3-1 (`equivalencias`); C3-2 |
| 17 | **Mosaicos de tres componentes → un tercio cada uno.** Sensibilidad: 70 % al primer componente y 70 % al último, con el resto repartido por igual | Catálogo C3-1 (`regla_mosaicos`); C3-2 |
| 18 | **"Zonas industriales o comerciales" (clase CORINE única) → industrial 72 % impermeable** (81/88/91/93). La fila comercial 85 % (89/92/94/95) solo como sensibilidad | Catálogo C3-1 (`equivalencias`); C3-2 |
| 19 | **Respaldo de cobertura: IDEAM "Cobertura de la Tierra 100K Periodo 2024"** (Mapa Nacional de Coberturas, CORINE adaptada para Colombia, 1:100.000, oficializada en el Catálogo de Objetos del IDEAM el 2026-05-15; misma leyenda) **en lugar de IDEAM CLC 2020**. Motivo: para diseño se usa la cobertura oficial más reciente. La lectura toma el código de nivel 3 de `nivel_3` y de los 3 primeros dígitos de `codigo`, y los dos deben coincidir. Si la leyenda 2024 trae clases de nivel 3 nuevas, se agregan a la tabla de C3-2 con su decisión (2026-12-06) | §4.0, §4.1; `HF_FUENTES_CN` (`cobertura_ideam_clc_2024`, v1.1); C3-2 (`HF_CN_MAPEO_CORINE_N3`, lector `ideam_clc_2024`); decisión 7 (admisibilidad combinada) |
| 20 | **Asignaciones de C3-2 aprobadas:** `2.1.1` Otros cultivos transitorios → cultivos en hilera recta, buena (`cultivos_hilera_recta_buena`); `5.1.1` Ríos (50 m), `5.1.2` Lagunas, lagos y ciénagas naturales y `5.1.4` Cuerpos de agua artificiales → agua (98; supuesto ya aprobado en C3-1). Se quita su `confirmar_biar` (2026-12-06) | C3-2 (`HF_CN_MAPEO_CORINE_N3` v1.1); §7.3 |
| 21 | **Asignaciones de C3-2 corregidas:** `2.2.3` Cultivos permanentes arbóreos y `2.2.4` Cultivos agroforestales → fila nueva del catálogo **`bosque_pastos_huerto_buena` = 32/58/72/79** (TR-55 (1986) tabla 2-2c, *Woods—grass combination (orchard or tree farm), good*), sin supuesto. Cultivos agroforestales deja de dar error (2026-12-06) | Catálogo C3-1 v1.1 (`HF_CN_CATALOGO_TR55`); C3-2 (`HF_CN_MAPEO_CORINE_N3` v1.1, SHA del catálogo citado actualizado); §7.3 |
| 22 | **Evidencia de perfiles: solo cuentan perfiles DISTINTOS** (`PuntoMuestreoSuelo` deduplicado; clave `ID_PER_SUE` + geometría, 46 filas → 39 perfiles). **Regla simétrica:** sube a **B** con ≥ 2 perfiles distintos, todos bien drenados (drenaje moderado a excesivo, como la regla 7b) y ≥ 75 cm; baja a **D** con ≥ 2 perfiles distintos, todos < 50 cm o con drenaje pobre. Se reevalúan **todas** las unidades de `HF_HSG_UCS.json` con perfiles deduplicados. **`MQB` → C** (B como sensibilidad); **la decisión 4 queda revisada por la 22** (2026-12-07) | §4.2.2 (reglas 7b y 7c, nota de perfiles distintos), §4.2.3, §4.2.4; `HF_HSG_UCS` v1.1 (`perfiles`, `perfiles_distintos` por unidad, escenario `MQB_B`); `hsg_ucs.evidencia_perfiles` (el validador la recalcula); §7.4 |
| 23 | **Admisibilidad = solo requisitos documentales; el rol (principal / respaldo / contraste) decide el uso.** "Solo contraste" deja de ser bloqueo en Esri y pasa a condición, igual que SIATA; el validador recalcula (2026-12-07). **Aprobado también (2026-12-07, con las decisiones 26-30):** el cambio de SINCHI de bloqueo a condición ("Descartada (rol, decisión 23): fuera del dominio…"), por coherencia con esta decisión; ya estaba aplicado en `HF_FUENTES_CN` v1.3 y no cambia ningún dato | `HF_FUENTES_CN` v1.3 (Esri y SINCHI: límites de uso en `condiciones`; el rol ya no es motivo de no admisibilidad); `catalogo_cn.evaluar_fuente`; §7.6 (observación 4 resuelta) |
| 24 | **Unidades nuevas en `HF_HSG_UCS.json`:** `AKA` → B (sens. C, D; regla 5b, decisión 13); `AKC` → B (sens. C; 2 perfiles distintos confirmados: FG1 y FG9); `AKD` → D si cumple la regla de bajada de la 22 (la cumple: SA-11 y SA-12, ambos < 25 cm), si no C con sens. D; `MKC` → regla 7b literal con perfiles distintos (la cumple: FG3 y FG4, 75-100 cm → **B**), si no D por la regla 2 (sens. B, C); `MLA` → B, la pedregosidad no es capa restrictiva (NEH-630 cap. 7: solo capas que impiden el paso del agua), sens. C; `MQC` → C (sens. B, D); `MQF` → D (2026-12-07). **Revisada por las decisiones 27 y 29:** `AKA` y `MLA` → C (evidencia mixta); `MKC` sigue en B y su componente lítico ya no lo pasa a D | `HF_HSG_UCS` v1.1; §7.5 |
| 25 | **La cobertura AMVA 2022-2023 se mantiene como candidata principal:** SIATA no muestra crecimiento urbano relevante 2022-2026 (el tejido continuo crece poco; las caídas de V1 y V2 son confusión urbano discontinuo / bosque que reporta SIATA). La diferencia de área urbana SIATA frente a AMVA queda como contraste registrado (2026-12-07) | §4.0; `HF_FUENTES_CN` v1.3 (`observaciones` de `cobertura_amva_2022_2023`); §7.6 |
| 26 | **"Bien drenado" = clases de drenaje de moderadamente bien a excesivamente drenado** (Moderado M, Bien drenado B, moderado Excesivo mE, Excesivo E), como se aplicó en C3-3c (2026-12-07) | Reglas 7b y 7d de §4.2.2; `HF_HSG_UCS` v1.2 y v1.3 (`perfiles.drenaje_moderado_a_excesivo`); `hsg_ucs.DRENAJE_MOD_A_EXC` |
| 27 | **Evidencia mixta (regla 7d).** La regla de bajada sigue exigiendo **todos** los perfiles distintos para pasar directamente a D (7c). Además, con **2 o más perfiles distintos**, si la fracción que cumple la bajada (< 50 cm o drenaje pobre) está **entre 1/3 (inclusive) y 2/3 (exclusive) → C** con sensibilidad B y D; si es **≥ 2/3 → D** con sensibilidad C. Se reevalúan todas las unidades. Caso conocido: `MQA` (3 de 6) → C (2026-12-07). **Acotada por la decisión 30** | Regla 7d de §4.2.2; validador de `hsg_ucs.py` (`bajada_mixta`); `HF_HSG_UCS` v1.2 y v1.3: `MQA`, `AKA` y `MLA` → C; `MQD`, `MQE` (C) y `MKD` (D, sens. C) con regla 7d; escenarios `MQA_B`, `AKB_C` y `MKD_C`; §4.2.4 y §7.4 (La Iguana 68,82 → **69,15**) |
| 28 | **`MQB` queda dudosa con sensibilidad B y D** (1 perfil distinto: no aplica la 7d) (2026-12-07) | `HF_HSG_UCS` v1.2 (`MQB.decisiones`) |
| 29 | **`MKC` → B:** la evidencia medida de perfiles (decisiones 4 y 22) prevalece sobre la inferencia taxonómica del componente dominante (`lithic hapludands`); sensibilidad C y D. **Precedencia: evidencia de perfiles > asignación por componente > descripción** (2026-12-07) | §4.2.2 (precedencia); `hsg_ucs.distribucion` y `grupo_por_perfiles`; `HF_HSG_UCS` v1.2 (`componentes.precedencia`, `perfiles.precedencia`); **acotada por la decisión 30:** se aplica cuando la evidencia contradice la descripción |
| 30 | **La regla 7d solo aplica si entre los perfiles distintos hay al menos uno que cumple la subida y al menos uno que cumple la bajada.** Si ningún perfil cumple la subida, la evidencia no contradice la descripción y rige la regla por descripción o componente; la precedencia de la decisión 29 se aplica cuando la evidencia contradice. Consecuencia: **`MKB` vuelve a D** (bajada 1/2, subida 0/2), sensibilidad C, no dudosa. Las demás asignaciones de la 7d se mantienen (`MQA`, `MQD`, `MQE`, `AKA`, `MLA` → C; `MKD` → D). Aprobados también los cambios propios de C3-3d: escenarios `MQA_B`, `AKB_C` y `MKD_C`; `AKA` y `MLA` dudosas; códigos de drenaje `mP` y `Pa`; sustitución del fixture de referencia (2026-12-07) | Regla 7d de §4.2.2; `hsg_ucs.bajada_mixta` y validador (error si una regla 7d no tiene perfiles de subida); `HF_HSG_UCS` v1.3 (`MKB`); §4.2.4 y §7.4 (La Iguana **69,15**) |
| 31 | **Condiciones para que el CN de C3 deje de ser provisional.** Se tienen que cumplir **las cuatro**: (a) **cobertura principal o de respaldo admisible**: documento fuente AMVA/SIATA de la capa de 33 clases (`Coberturas_2022_2023`), o IDEAM Cobertura de la Tierra 2024 (CLC 2024) descargada, registrados en `HF_FUENTES_CN`; (b) **sensibilidad ARC I / II / III** de Qp reportada en **C4**; (c) **validación de Qp contra caudales observados**: SIATA está permitido para **validar eventos** (OT-0022 a OT-0030), **no para justificar caudales** de diseño; (d) **contraste con los CN o caudales del componente de hidrología del POMCA**, si el documento existe (si no aparece, se registra "documento no encontrado", como en el criterio 8b de C3-3). **Hasta entonces, el diseño usa `--cn` manual** (`--cn <valor> --impermeable <%>`, registrado como impuesto) **y el CN de C3 solo entra con aceptación explícita** (`--aceptar-cn-provisional`, decisión 7). La decisión 7 sigue vigente: (a) es su condición; (b)-(d) se añaden (2026-12-07) | `R4_CRITERIOS_HIDROLOGICOS.md` (C3); §7.7 (resultado de La Iguana); §8 (C3-6). **Implementada en R4-C3-6:** tabla gobernada `07_TOOLBOX/datos_gobernados/HF_CN_CONDICIONES_D31.json` v1.0 (con `sha256_contenido`; (a) automática desde `HF_FUENTES_CN`, (b)-(d) `pendiente` con evidencia y fecha; (d) `no_disponible` solo cuenta con `aceptacion_no_disponible` de Ingeniería BIAR), `hf_geo/condiciones_d31.py`; `producir_cn` fija el estado de `cn.json` con las cuatro y lista las faltantes; `cn_origen.cjs` verifica el SHA-256 del archivo y vuelve a evaluar las cuatro; `hidroflow_cli.py --cn-c3` también. El `hsg_cn.json` de C3-3 conserva el estado de la decisión 7 (solo la cobertura). **Desde R4-C3-7 (decisión 32)** los estados ya no se declaran en el archivo: se calculan con evidencia (§7.8) |
| 32 | **Las condiciones de la decisión 31 las calcula el motor con evidencia; nunca se declaran.** Ingeniería fija solo criterios versionados. (a) cobertura admisible desde `HF_FUENTES_CN`. (b) cumplida cuando la corrida produce la sensibilidad ARC I/II/III para los 6 Tr con la D y el Δt de diseño (decisión 41); evidencia: SHA-256 de `tormenta_diseno.json` y Q2,33/Q100 por ARC. (c) sin eventos → "pendiente: sin eventos registrados"; se prepara solo la estructura (archivo gobernado de eventos vacío y validador) y se **proponen** criterios de aceptación, sin adoptarlos. (d) contraste con el POMCA Aburrá: si la cuenca corresponde a una subcuenca del POMCA, "cumplida" = contraste calculado (Q POMCA frente a Q HidroFlow por Tr, diferencia %), con advertencia si la razón sale de [0,5; 2]; si no corresponde, "no_disponible_demostrado" con la evidencia. Se elimina el campo de aceptación humana de (d) (2026-12-07) | §7.8 (resultado). **Implementada en R4-C3-7:** `HF_CN_CONDICIONES_D31.json` v2.0 (solo criterios), `HF_POMCA_CAUDALES_MAX.json` (+ `build_pomca_caudales_max.py`), `HF_EVENTOS_QP_OBSERVADOS.json`, `hf_geo/contraste_pomca.py`, `hf_geo/eventos_observados.py`, `hf_geo/condiciones_d31.py` (cálculo), `producir_cn.py --tormenta`, `proxy/cn_origen.cjs` (recalcula y rechaza estados registrados distintos) |
| 44 | **Criterios de aceptación de la condición (c), versionados (el motor calcula, nadie declara el resultado)** (2026-12-09). Se exigen: ≥ 5 eventos independientes por cuenca (separados 2·Tc o por retorno a flujo base); ≥ 2 con Qp ≥ Q2,33 de diseño; simulación con lluvia observada y ARC antecedente calculada; sesgo medio ≤ 25 % con IC 90 % que contenga 0; ≥ 2/3 de eventos con error ≤ 30 %. La incertidumbre de la curva nivel-caudal entra en el error. Antes de la validación, un diagnóstico de disponibilidad de datos SIATA; la validación solo si los datos la sostienen | `HF_CN_CONDICIONES_D31.json` v2.1 (`criterios_aceptacion`); `hf_geo.condiciones_d31.evaluar_c`; `proxy/cn_origen.cjs` (`evaluarC`); §7.10 |
| 45 | **El contraste (d) usa la nube completa** de estimaciones publicadas para La Iguaná (PIOM 2001, EAFIT 2001, Fluvial 2000, IT AMVA). El motor reporta el **percentil** de cada Tr de HidroFlow en la nube (rango medio) y **avisa** si cae fuera del rango SCS-comparable. **Contraste ≠ validación**: la validación es (c), con eventos observados (2026-12-09) | `HF_CONTRASTE_IGUANA.json` (+ `build_contraste_iguana.py`), `hf_geo/contraste_iguana.py`, `proxy/contraste_iguana.cjs`, `hf_hydro_cli.cjs --contraste-iguana` → `contraste_caudales.json`; §7.9 |
| 46 | **Estimación central ≠ caudal de diseño normativo.** Estimación central = SCS con CN gobernado (la que valida (c)). Diseño normativo = envolvente **solo de los métodos que el motor calcula con entradas gobernadas** × factor del §3.6.2 del PIOM según el nivel, que **el motor calcula** con los años de caudal registrado (0-9 → I; 10-25 → II; > 25 → III; pp. 3-76/3-77), nunca declarado. **La nube de terceros (PIOM, EAFIT, Fluvial, IT, POMCA) es solo contraste (decisión 45) y nunca entra en el normativo** (decisión 32: el motor calcula, no hereda cifras). **Regla literal (p. 3-75):** nivel I ×1 solo si los métodos del motor cubren **≥ 2 naturalezas distintas** (catálogo gobernado: hidrograma sintético, racional, regionalización, análisis de frecuencias; CN frente a φ o SCS frente a Clark son la misma naturaleza) **y** hay sensibilidad de parámetros registrada; si falta cualquiera, ×2. Nivel II ×1,5; nivel III ×1. **Hoy el motor calcula una sola naturaleza (hidrograma sintético SCS) → nivel I ×2: Q normativo = 2 × estimación central** (CN C3: Q100 = 271,20). Corregida el 2026-12-09, antes del commit: la primera versión tomaba la envolvente de la nube (Q100 = 473,56 de la corrida 3 del PIOM, ×1 apoyado en naturalezas de EAFIT y Fluvial), lo que violaba la decisión 32 | Ídem 45; `catalogo_naturalezas` y `regla_piom_362` en el dato gobernado; §7.9 |
| 47 | **Reproducción de la corrida 3 del PIOM en dos pruebas.** **47a** equivalencia de cálculo: con forzante y parámetros idénticos, el motor reproduce una referencia independiente escrita dentro de la prueba (SCS-CN con Ia explícita, HU adimensional NEH-630 con tlag = 0,6·Tc, tránsito Lag, suma); forzante común IDF San Cristóbal gobernada con ARF 1,0. **47a es la verificación del motor.** **47b**, reproducción de Q100 = 473,56 m³/s: **cerrada**, estado `cerrada_fuente_historica_no_disponible`. La IDF San Cristóbal 2701046 (EEPPM 1990), citada en la p. 2-74 del PIOM, no tiene registro verificable disponible; la prueba queda como no ejecutable por diseño, con motivo y cita, y reproducir numéricamente el PIOM no es objetivo. Lo que el PDF no cuantifica se registra como no publicado, sin suponerlo. El ARF de Chow, Maidment y Mays (1994) p. 464, Fig. 14.1.3, sirve solo para la atribución; usarlo en el motor de diseño es una decisión futura. **Topología:** tabla 2.15 anidada (hojas, resto de cada microcuenca y residual 7,43 km² sin dato: CN [80; 98], Ia [5; 8] mm, Tc Kirpich del DEM); CN vacíos de la tabla 2.16 → null y banda 60-80; tránsito Lag = Tc (p. 2-80); sedimentos excluidos (sin cifra). **Atribución** con forzante sustituto (IDF EPM 2024, ARF 0,80-1,00), etiquetada "atribución con forzante sustituto"; nunca "reproducción PIOM". Chicago e Ia explícita solo como opciones de reproducción, nunca por defecto (2026-12-09) | `src/dominio/reproduccionPiom.js`, `proxy/reproduccion_piom.cjs`, `proxy/tests/reproduccion_piom_c3_8.test.cjs`; §7.9 |

**Nota sobre el commit `c833f57`:** su mensaje dice "CN POMCA 67-68"; esa era la cifra antes de las decisiones 4 y 9-14. **Las cifras vigentes son las de §4.2.4:** CN AMVA × POMCA **69,15 / 67,39 / 68,11** (La Iguana / V1 / V2; C3-3d, decisiones 22-30), provisional (decisión 7). Antes de C3-3d eran 68,82 / 67,39 / 68,11, y antes de C3-3c 68,82 / 61,75 / 66,56.

### 7.2 Supuestos surgidos al aplicar las decisiones 9-14 — **RESUELTOS (decisiones 15-18 de §7.1, 2026-12-06)**

Las seis de la versión anterior quedan resueltas por las decisiones 9-14. Al aplicarlas aparecieron estos cuatro supuestos. Ingeniería BIAR los confirmó tal como estaban en el cálculo (decisiones 15-18), así que **las cifras de §4.2.4 no cambian**. Se conservan aquí como registro:

1. **`Typic Placudands` → D** (horizonte plácico como "capa de Ksat muy baja", decisión 13). Ninguna fuente da su profundidad. Pesa el 5 % de `TE` y de `ZL` (IGAC): son 3,5 / 0,8 / 3,5 puntos porcentuales del D del IGAC en La Iguana / V1 / V2.
2. **"Espacios naturales" de los mosaicos CORINE → matorral buena** (30/48/65/73). La decisión 12 no fija la fila para ese componente.
3. **Mosaico de tres componentes** ("Mosaico de cultivos, pastos y espacios naturales"): hoy ⅓ cada uno, con sensibilidad de 70 % al primero o al último y el resto repartido. La decisión 12 está escrita para dos componentes.
4. **"Zonas industriales o comerciales" → industrial 72 %.** La decisión 12 da las dos filas, pero la clase CORINE es una sola. Se eligió industrial, igual que el supuesto de §5.3. Pesa ≤ 0,3 % del área.

Efecto en el CN de las cuencas:
- Puntos 3 y 4: menos de 0,05 puntos.
- Punto 2: del orden de 0,1 punto en La Iguana (~3,9 % de mosaicos con espacios naturales; matorral frente a bosque son 7 puntos en el grupo B) y menos en V1 y V2.
- Punto 1: solo afecta al IGAC, que en las cuencas es de contraste.

Resolución: 1 → decisión 15 · 2 → decisión 16 · 3 → decisión 17 · 4 → decisión 18. **No quedan decisiones de hidrología abiertas para C3-1 y C3-2.**

CN calculados con fuentes no admisibles:
- La envolvente ilustrativa de §5.2.
- El cruce AMVA × IGAC de §4.2.4, que es solo contraste.

El cruce AMVA × POMCA usa una cobertura cuya admisibilidad aún depende del documento AMVA (§4.1). Es **candidato**, no se adopta hasta C3-4.

### 7.3 Resultado de C3-2 (2026-12-06)

**Tabla:** `07_TOOLBOX/datos_gobernados/HF_CN_MAPEO_CORINE_N3.json` v1.0. Cada código nivel 3 lleva nombre, alias, asignación (fila del catálogo o equivalencia de C3-1; los mosaicos en el orden en que la clase nombra sus componentes) y la decisión que la respalda. El cargador comprueba su `sha256_contenido` y que cite el `sha256_contenido` del catálogo C3-1 vigente.

**Lectores:**
- **AMVA 2022-2023:** la clase sale de `N3_COBERT`. `OBSERV` (que trae "código nombre" o solo el nombre) debe coincidir con ella.
- **IDEAM 2024 (decisión 19):** el código de `nivel_3` y los 3 primeros dígitos de `codigo` deben coincidir, y el nombre debe ser el de la clase.
- Los nombres se comparan sin tildes, mayúsculas, espacios ni signos.
- Lo que no coincide → error. Una clase sin mapear → error (sin "Desconocido" ni respaldo a "Cultivos").

**Dominio IDF:**
- La capa AMVA trae 33 nombres N3, que corresponden a 32 códigos: `3.1.4` aparece como "Bosque de galería y ripario" y como "… y/o ripario", y `1.4.2` aparece truncado como "Instalaciones recreativa".
- Las 27 clases de La Iguana, V1 y V2 tienen exactamente el mapeo de §4.2.4.
- "Cultivos agroforestales" (`2.2.4`) está en la capa pero **fuera** del dominio. Desde la decisión 21 tiene fila y ya no da error. La tabla v1.1 tiene 33 códigos.

**Reproducción:** con las áreas exactas por clase de las cuencas de la línea base (mismos SHA-256 de `cuenca.geojson`), la tabla da la envolvente A/B/C/D de §4.2.4 **igual al centésimo** que `resultados_c3_0b.json` en las tres cuencas. También da igual el % por clase de §5.1.

**Asignaciones por extensión de reglas ya decididas.** Ninguna toca La Iguana, V1 ni V2, así que no cambian ninguna cifra. **Resueltas por las decisiones 20 y 21** (2026-12-06): ya no queda ninguna `confirmar_biar: true`. Tabla v1.1, catálogo v1.1. La tabla siguiente es el registro de la propuesta original:

| Código | Clase | Asignación | Regla de la que se extiende | km² en el dominio IDF |
|---|---|---|---|---|
| 2.1.1 | Otros cultivos transitorios | cultivos en hilera recta, buena | §4.2.4: toda clase de cultivos → hilera recta, buena (C&T no aplica en ladera sin terrazas) | 0,30 |
| 2.2.3 | Cultivos permanentes arbóreos | cultivos en hilera recta, buena | §4.2.4: cultivos permanentes herbáceos y arbustivos → hilera recta, buena | 0,69 |
| 5.1.1 | Ríos (50 m) | agua (98) | Catálogo C3-1 (b): agua = 98, supuesto marcado | 1,43 |
| 5.1.2 | Lagunas, lagos y ciénagas naturales | agua (98) | Ídem | 0,04 |
| 5.1.4 | Cuerpos de agua artificiales | agua (98) | Ídem | 0,62 |

**Resolución:**
- **Decisión 20 (aprobadas):** 2.1.1 → hilera recta, buena; 5.1.1, 5.1.2 y 5.1.4 → agua.
- **Decisión 21 (corregidas):** 2.2.3 Cultivos permanentes arbóreos y 2.2.4 Cultivos agroforestales → fila nueva `bosque_pastos_huerto_buena`, 32/58/72/79 (TR-55 tabla 2-2c, *woods—grass combination, orchard or tree farm, good*), sin supuesto.

**Verificación:** con la tabla v1.1, la envolvente A/B/C/D de §4.2.4 y el mapeo de las 27 clases de las cuencas son iguales que antes, y las pruebas lo comprueban contra `resultados_c3_0b.json`. Ninguna cifra de La Iguana, V1 ni V2 cambia.

**CLC 2024:** la leyenda real se verifica cuando la capa esté en disco (decisión 19). Las clases nivel 3 que toquen el dominio y no estén en la tabla se agregan con su decisión; mientras tanto, error.

### 7.4 Resultado de C3-3, C3-3c y C3-3d (2026-12-07)

**Tabla UCS → HSG:** `07_TOOLBOX/datos_gobernados/HF_HSG_UCS.json` v1.0 (`sha256_contenido 9b8a006f…ff19b24a`). Cada unidad del POMCA que toca La Iguana, V1 y V2 (`MKA`, `AKB`, `MQA`, `MQB`, `MQD`, `MQE`, `MKB`, `MKD`) y la zona urbana ZU llevan grupo, regla de §4.2.2, decisiones, atributos citados de `RES_TAX_UC` y `CARACT_SUE`, perfiles, marca `dudoso` y grupos de sensibilidad. Los escenarios de sensibilidad de suelo (ZU = C, `MQB` = C, `AKB`/`MQA` = C, dudosos todo B / C / D) están en la tabla. `CL_HIDROL` se declara no leído.

**Módulos:**
- `hf_geo/hsg_ucs.py`: carga y valida la tabla; regla por componente (decisiones 1, 11, 13 y 15); unidad de cada polígono; distribución de grupos con la advertencia de componente dominante. Unidad sin HSG → error que la nombra. Polígono ZU con atributos de suelo → error. Atributos del polígono distintos de los de la tabla → error.
- `hf_geo/producir_hsg.py`: para una cuenca, verifica por SHA-256 la cobertura (archivos de `HF_FUENTES_CN`) y la tabla `Suelo` de la GDB (manifiesto `MANIFIESTO_SHA256.csv` y archivos `a0000023e.*`), lee solo `SIMB_U_CAR`, `OBSERV`, `RES_TAX_UC` y `CARACT_SUE`, cruza cobertura × suelo (EPSG:32618) y calcula el CN ponderado con el catálogo de C3-1 y el mapeo de C3-2, sin mezcla con 98. Escribe `hsg_cn.json` (estado, fuentes y SHA, tablas usadas, CN, grupos, unidades, coberturas, sensibilidades, advertencias y contrastes 8a-8d) y `hsg_cuenca.geojson` (polígonos de suelo recortados con su HSG).
- Errores: menos del 99 % de la cuenca cubierto por el POMCA (con 0 % dice "fuera de la cobertura del POMCA") o por la cobertura; fuente de suelo no admisible; cobertura que no sea la principal o la de respaldo; SHA-256 distinto.
- **Estado:** `provisional` mientras la cobertura no sea admisible en `HF_FUENTES_CN` (decisión 7; desde la decisión 31, además, las condiciones (b)-(d)). ~~El motor no usa esta salida (C3-5).~~ **Desde C3-4/C3-5 está conectada al motor** a través de `hf_geo.producir_cn` → `cn.json`, solo con aceptación explícita mientras sea provisional (§7.7).

**Cifras de C3-3 con la tabla v1.0 (registro; dos corridas, mismo SHA-256 de `hsg_cn.json`). Las vigentes son las de C3-3d, más abajo:**

| | La Iguana | V1 | V2 |
|---|---|---|---|
| CN AMVA × POMCA (provisional, v1.0) | 68,82 | 61,75 | 66,56 |
| Grupos (% del área cruzada) | B 90,00 · C 0,07 · D 9,93 | B 82,96 · C 5,31 · D 11,73 | B 86,88 · C 1,96 · D 11,16 |
| ZU = C · `MQB` = C · `AKB`/`MQA` = C | 68,67 · 68,82 · 70,82 | 61,62 · 67,39 · 61,75 | 66,44 · 68,11 · 66,56 |
| Dudosos todo B / C / D | 68,82 / 70,82 / 71,77 | 61,28 / 67,39 / 70,26 | 66,31 / 68,11 / 68,95 |
| Mosaicos 70 % primero / último | 68,86 / 68,78 | 61,75 / 61,75 | 66,57 / 66,56 |
| Afloramientos = suelo desnudo | 68,82 | 61,75 | 66,56 |
| Industriales = comercial 85 % (decisión 18) | 68,83 | 61,75 | 66,56 |
| SHA-256 de `hsg_cn.json` (escrito con LF) | `5246f193…78c28079` | `b4a8862f…9b252ec1` | `7c2bf9ce…9af864e1` |

Todas iguales a §4.2.4 al centésimo. La sensibilidad industrial → comercial es nueva (decisión 18) y no tenía cifra previa. *(Cifras de C3-3 con `HF_HSG_UCS` v1.0; las vigentes son las de C3-3d, abajo.)*

**C3-3c (2026-12-07): decisiones 22-25 aplicadas.**
- `HF_HSG_UCS.json` **v1.1** (`sha256_contenido 380754e7…9e3672db`): 15 unidades + ZU, con `unidades_sin_asignar` vacía. Sección `perfiles` con la clave de deduplicación (`ID_PER_SUE` + geometría) y, en cada unidad, `perfiles_distintos` (lista, `n`, `sube_B`, `baja_D`). `hsg_ucs.py` recalcula la evidencia al cargar: si no coincide con la declarada, o si una unidad cumple 7b y no es B (o cumple 7c y no es D), error. Escenario `MQB_C` sustituido por `MQB_B`.
- `HF_FUENTES_CN.json` **v1.3** (`sha256_contenido 1bfa0ab8…7e8f0ac3`): decisión 23 (`catalogo_cn.evaluar_fuente` ya no cuenta el rol; Esri y SINCHI llevan sus límites de uso en `condiciones`) y decisión 25 (observaciones de la cobertura AMVA).
- El motor no cambia (C3-5). `producir_hsg.py` no cambia de lógica.

Recuento de perfiles distintos y HSG por unidad (todas las de `HF_HSG_UCS` v1.1; registro: la tabla vigente es la de C3-3d, más abajo):

| Unidad | Filas → perfiles distintos | Evidencia (decisión 22) | Grupo | Regla | Decisiones | Dudoso | Sensibilidad |
|---|---|---|---|---|---|---|---|
| `MKA` | 4 → 4 | sube a B | B | 5 | 3 | no | — |
| `AKB` | 2 → 2 | sube a B | B | 5b | 10 | sí | C, D |
| `MQA` | 7 → 6 | ninguna (3 de 6 < 50 cm) | B | 5b | 10 | sí | C, D |
| `MQB` | 2 → **1** | ninguna | **C** (antes B) | 7 | 10, 22 | sí | B, D |
| `MQD` | 2 → 2 | ninguna | C | 7 | 10 | sí | B, D |
| `MQE` | 2 → 2 | ninguna | C | 7 | 10 | sí | B, D |
| `MKB` | 2 → 2 | ninguna | D | 2 | 11 | no | — |
| `MKD` | 5 → 5 | ninguna (4 de 5 < 50 cm) | D | 3 | 1 | no | — |
| `AKA` | 4 → 3 | ninguna | B | 5b | 10, 13, 24 | sí | C, D |
| `AKC` | 4 → 2 | sube a B | B | 5 | 3, 22, 24 | no | C |
| `AKD` | 2 → 2 | **baja a D** | D | 7c | 22, 24 | no | C |
| `MKC` | 4 → 2 | sube a B | B | 7b | 22, 24 | sí | C, D |
| `MLA` | 2 → 2 | ninguna | B | 5b | 10, 24 | no | C |
| `MQC` | 3 → 3 | ninguna | C | 7 | 10, 22, 24 | sí | B, D |
| `MQF` | 1 → 1 | ninguna | D | 3 | 1, 24 | no | — |
| ZU | — | — | D | 1 | 2 | — | C |

Cifras de C3-3c (registro; dos corridas, mismo SHA-256 de `hsg_cn.json` y de `hsg_cuenca.geojson`; la referencia `hsg_cn_cuencas_c3_3c.json` se sustituyó en C3-3d por `hsg_cn_cuencas_c3_3d.json`):

| | La Iguana | V1 | V2 |
|---|---|---|---|
| CN AMVA × POMCA (provisional), antes → después | 68,82 → **68,82** | 61,75 → **67,39** | 66,56 → **68,11** |
| Grupos (% del área cruzada) | B 90,00 · C 0,07 · D 9,93 | B 45,43 · C 42,84 · D 11,73 | B 75,54 · C 13,30 · D 11,16 |
| ZU = C · `MQB` = B · `AKB`/`MQA` = C | 68,67 · 68,82 · 70,82 | 67,26 · 61,75 · 67,39 | 67,99 · 66,56 · 68,11 |
| Dudosos todo B / C / D | 68,82 / 70,82 / 71,77 | 61,28 / 67,39 / 70,26 | 66,31 / 68,11 / 68,95 |
| Mosaicos 70 % primero / último | 68,86 / 68,78 | 67,39 / 67,39 | 68,12 / 68,10 |
| Afloramientos = suelo desnudo | 68,82 | 67,39 | 68,11 |
| Industriales = comercial 85 % (decisión 18) | 68,83 | 67,39 | 68,11 |
| SHA-256 de `hsg_cn.json` (escrito con LF) | `8968a0c7…5fde26d0` | `55f7f514…bfb50c78` | `a7240257…96011bf1` |

**Puntos para Ingeniería BIAR que dejó la aplicación literal de C3-3c — RESUELTOS (decisiones 27 y 29, aplicadas en C3-3d):**
1. **`MKC`:** la regla 7b literal le da B, pero su componente dominante es `lithic hapludands` y la asignación por componentes (decisión 11) lo pasaba a D. → **Decisión 29:** la evidencia de perfiles prevalece; `MKC` es B 100 %.
2. **Lectura de "todos" en la regla de bajada:** se aplicó como la de subida (todos los perfiles distintos < 50 cm o con drenaje pobre). → **Decisión 27:** "todos" se mantiene para la 7c y se añade la regla 7d de evidencia mixta (`MQA`, 3 de 6 → C).

**C3-3d (2026-12-07): decisiones 26-30 aplicadas.**
- `HF_HSG_UCS.json` **v1.2** (decisiones 26-29; `sha256_contenido a92500f4…75a5b63d`): regla `7d`; en cada unidad, `perfiles_distintos` trae además `n_subida`, `n_bajada` y `bajada_mixta`; `componentes.precedencia` y `perfiles.precedencia` (decisión 29); escenarios `MQA_B`, `AKB_C` (sustituye a `AKB_MQA_C`) y `MKD_C`; cuatro entradas nuevas en `cambios`.
- `HF_HSG_UCS.json` **v1.3** (decisión 30; `sha256_contenido 832f6b70…3282c1b7`, la vigente): la regla `7d` exige al menos un perfil de subida y uno de bajada; `MKB` vuelve a D (regla 2), sensibilidad C, no dudosa; precedencia acotada a la evidencia que contradice la descripción; una entrada nueva en `cambios`.
- `hsg_ucs.py`: `bajada_mixta` y `evidencia_perfiles` (regla 7d, con aritmética entera: 3·k ≥ n y 3·k < 2·n → C; 3·k ≥ 2·n y k < n → D); el validador exige, para una unidad que cumple la 7d, su grupo, la regla `7d` y la sensibilidad de la decisión 27, y rechaza una regla `7d` sin evidencia; desde la decisión 30, con un error propio cuando ningún perfil cumple la subida. `grupo_por_perfiles` y `distribucion` aplican la precedencia de la decisión 29. El drenaje pobre reconoce el código real del dominio para muy pobre (`mP`) y pantanoso (`Pa`); ningún perfil los tiene, no cambia ninguna unidad.
- `producir_hsg.py` no cambia de lógica (solo su encabezado). El motor no cambia (C3-5).

HSG por unidad (todas las de `HF_HSG_UCS` v1.3). Bajada: perfiles distintos con < 50 cm o drenaje pobre. Subida: drenaje de moderadamente bien a excesivamente drenado y ≥ 75 cm:

| Unidad | Perfiles distintos | Bajada | Subida | Evidencia | Grupo | Regla | Decisiones | Dudoso | Sensibilidad |
|---|---|---|---|---|---|---|---|---|---|
| `MKA` | 4 | 0/4 | 4/4 | sube a B (7b) | B | 5 | 3 | no | — |
| `AKB` | 2 | 0/2 | 2/2 | sube a B (7b) | B | 5b | 10 | sí | C, D |
| `MQA` | 6 | **3/6** | 2/6 | **mixta → C** | **C** (antes B) | 7d | 10, 27 | sí | B, D |
| `MQB` | 1 | 0/1 | 1/1 | ninguna (1 perfil) | C | 7 | 10, 22, 28 | sí | B, D |
| `MQD` | 2 | 1/2 | 1/2 | mixta → C | C | 7d (antes 7) | 10, 27 | sí | B, D |
| `MQE` | 2 | 1/2 | 1/2 | mixta → C | C | 7d (antes 7) | 10, 27 | sí | B, D |
| `MKB` | 2 | 1/2 | **0/2** | ninguna (sin subida, decisión 30) | D | 2 | 11, 30 | no | **C** |
| `MKD` | 5 | 4/5 | 1/5 | mixta → D | D | 7d (antes 3) | 1, 27 | no | **C** |
| `AKA` | 3 | **1/3** | 1/3 | **mixta → C** | **C** (antes B) | 7d (antes 5b) | 10, 13, 24, 27 | sí | B, D |
| `AKC` | 2 | 0/2 | 2/2 | sube a B (7b) | B | 5 | 3, 22, 24 | no | C |
| `AKD` | 2 | 2/2 | 0/2 | baja a D (7c) | D | 7c | 22, 24 | no | C |
| `MKC` | 2 | 0/2 | 2/2 | sube a B (7b) | B (distribución B 100 %, decisión 29) | 7b | 22, 24, 29 | sí | C, D |
| `MLA` | 2 | **1/2** | 1/2 | **mixta → C** | **C** (antes B) | 7d (antes 5b) | 10, 24, 27 | **sí** | B, D |
| `MQC` | 3 | 0/3 | 2/3 | ninguna | C | 7 | 10, 22, 24 | sí | B, D |
| `MQF` | 1 | 1/1 | 0/1 | ninguna (1 perfil) | D | 3 | 1, 24 | no | — |
| ZU | — | — | — | — | D | 1 | 2 | — | C |

La reevaluación de la regla 7d cambia de grupo a tres unidades: `MQA` (el caso conocido), `AKA` y `MLA`, que pasan de B a C y quedan dudosas (sensibilidad B y D, decisión 10). Todas tienen al menos un perfil de subida. **`MKB`** tiene bajada 1/2 pero ningún perfil de subida (SA-14 tiene 50-75 cm, no llega a 75): con la v1.2 había pasado a C, pero por la decisión 30 la evidencia no contradice su descripción (Lithic y orgánicos, superficiales) y sigue en D por la regla 2, con sensibilidad C y sin marca de duda.

Cifras (dos corridas, mismo SHA-256 de `hsg_cn.json` y de `hsg_cuenca.geojson`; referencia en `hf_geo/tests/datos/hsg_cn_cuencas_c3_3d.json`):

| | La Iguana | V1 | V2 |
|---|---|---|---|
| CN AMVA × POMCA (provisional), C3-3c → C3-3d | 68,82 → **69,15** | 67,39 → **67,39** | 68,11 → **68,11** |
| CN con 4 decimales, C3-3c → C3-3d | 68,8203 → 69,1476 | 67,3863 → 67,3863 | 68,1101 → 68,1101 |
| Grupos (% del área cruzada) | B 86,62 · C 3,45 · D 9,93 | B 45,43 · C 42,84 · D 11,73 | B 75,54 · C 13,30 · D 11,16 |
| ZU = C · `MQB` = B · `MQA` = B | 69,00 · 69,15 · 68,82 | 67,26 · 61,75 · 67,39 | 67,99 · 66,56 · 68,11 |
| `AKB` = C · `MKD` = C | 70,82 · 69,15 | 67,39 · 67,39 | 68,11 · 68,05 |
| Dudosos todo B / C / D | 68,82 / 70,82 / 71,77 | 61,28 / 67,39 / 70,26 | 66,31 / 68,11 / 68,95 |
| Mosaicos 70 % primero / último | 69,19 / 69,11 | 67,39 / 67,39 | 68,12 / 68,10 |
| Afloramientos = suelo desnudo | 69,15 | 67,39 | 68,11 |
| Industriales = comercial 85 % (decisión 18) | 69,16 | 67,39 | 68,11 |
| SHA-256 de `hsg_cn.json` (escrito con LF) | `b6a0c852…ccc203be` | `1295946e…a34a26f8` | `c2d05cee…4e2ef3ce` |
| SHA-256 de `hsg_cn.json` desde R4-C3-6 (solo cambia el texto de `uso_motor`) | `62eece66…8e41b080` | `beef0016…84c0b341` | `98b53ca5…4ad71395` |
| SHA-256 de `hsg_cuenca.geojson` | `2cede507…25b96e0d` | `753ae949…bbd7845a` | `0fd68a8a…302ac61e` |

Las cuencas se regeneraron con el comando del README en una carpeta temporal fuera del repo, con los SHA-256 de la línea base. Cifras y SHA-256 con la tabla v1.3 (decisión 30). `hsg_cn.json` cambia también en V1 y V2 porque cita el `sha256_contenido` de la tabla; su CN no cambia. Con la v1.2 La Iguana daba 69,14 (`MKB` en C); la advertencia de componente dominante de `MKB` vuelve a ser la de C3-0b ("'lithic hapludands' → D").

**R4-C3-6 (2026-12-07):** el campo `uso_motor` de `hsg_cn.json` decía "no conectado al motor (C3-5)"; ahora dice que está conectado vía `producir_cn` → `cn.json`. Solo cambia ese texto: CN, grupos, unidades, sensibilidades y `hsg_cuenca.geojson` son iguales, y al restituir el texto anterior se obtienen exactamente los SHA-256 de C3-3d. Los SHA-256 nuevos de `hsg_cn.json` (dos corridas iguales) están en la fila de arriba y en `tests/datos/hsg_cn_cuencas_c3_3d.json`; los de C3-3d se conservan aquí como histórico.

**Criterios 8a-8d:** la salida trae su estructura y los registra como `no_disponible`: (a) HYSOGs250m no está en disco; (b) documento de hidrología del POMCA no encontrado; (c) ARC I/II/III se reporta en C4, con ARC II de diseño; (d) capa SIATA-AMVA con CN no disponible.

**Lo que C3-3 no cubre todavía:**
- **IGAC 1:100.000 fuera del POMCA:** no hay descarga oficial en disco; toda cuenca fuera del POMCA da error. La rama "fuente secundaria 1:100.000" y su prueba con fixture quedan para cuando exista esa descarga.
- **V3:** no está delimitada (falta su punto de cierre).
- ~~**Unidades del POMCA sin decisión**~~ (`AKA`, `AKC`, `AKD`, `MKC`, `MLA`, `MQC`, `MQF`): **resuelto en C3-3c** (decisión 24, `HF_HSG_UCS` v1.1). Ya no queda ninguna unidad de la capa `Suelo` sin HSG; una unidad que no esté en la tabla sigue dando error que la nombra.

**Pruebas:** `hf_geo/tests/test_producir_hsg.py` con el fixture `tests/datos/pomca_amva_piezas_cuencas.json` (piezas del cruce de las tres cuencas sin geometría, 20 KB) y capas sintéticas en carpeta temporal. La GDB no se copia al repo. **C3-3c:** pruebas de la evidencia simétrica de perfiles, del perfil repetido, de la tabla que no cuadra con sus perfiles y de las 15 unidades; en `test_catalogo_cn.py`, decisiones 23 y 25. **C3-3d:** la referencia pasa a `tests/datos/hsg_cn_cuencas_c3_3d.json` (CN, grupos, unidades, sensibilidades y SHA-256 de las dos corridas; sustituye a `hsg_cn_cuencas_c3_3c.json`); pruebas de la regla 7d en los bordes (1/4, 1/3, 1/2, 2/3, 4/5 y un solo perfil), de los códigos `mP` y `Pa`, de la fracción de bajada y subida de las 15 unidades, del validador ante una tabla que no aplica la 7d, de la precedencia de la decisión 29 (`MKC`) y del CN antes/después de la decisión 27. **Decisión 30:** prueba específica del caso `MKB` (bajada 1/2 sin subida → no aplica 7d; la tabla v1.2 con `MKB` en C ya no carga; con un perfil de subida la misma fracción sí daría C) y bordes sin subida (1/2 y 2/3).

### 7.5 C3-3b (A): unidades del POMCA sin decisión — **DECIDIDAS (decisiones 22 y 24, 2026-12-07); aplicadas en C3-3c**

**Resultado (C3-3c):** las siete unidades están en `HF_HSG_UCS.json` v1.1 y `unidades_sin_asignar` quedó vacía. Lo decidido difiere de la propuesta en `MKC` (B por la regla 7b literal con 2 perfiles distintos, no D), `AKD` (D por la regla de bajada, no C), `AKC` y `MLA` (sin marca de duda, sensibilidad C) y `MQB` (C). La tabla del recuento de perfiles distintos y el HSG final por unidad está en §7.4 (C3-3c). Lo que sigue es el registro de la ficha y de la propuesta original.

**Evidencia:**
- Script: `R4_C3/ficha_unidades_pomca.py`.
- Salidas: `salidas/c3_3b/ficha_unidades_pomca.{json,txt}`. Dos corridas dieron el mismo SHA-256: `9c807b75…02c6ac77`.
- Fuente: capas `Suelo` y `PuntoMuestreoSuelo` de la GDB del POMCA, solo lectura. `CL_HIDROL` no se lee (decisión 6).
- Áreas medidas en EPSG:32618.
- Pendiente y erosión: salen de la fase de `SIMB_U_CAR`, con la convención de símbolos del IGAC. La letra a-g es la clase de pendiente: a 0-3 %, b 3-7 %, c 7-12 %, d 12-25 %, e 25-50 %, f 50-75 %, g > 75 %. El dígito 1-3 es el grado de erosión.
- Perfiles: los dominios están decodificados, incluido `Dom_PenSuelo` para la pendiente del punto.

**Observación sobre `PuntoMuestreoSuelo` (nueva):** la capa tiene **46 filas, pero solo 39 perfiles distintos**.
- Siete perfiles están repetidos con la misma geometría y los mismos atributos: FG1, FG2, FG3, FG4, FG7, FG8 y FG9 (fid 41/48, 42/49, 43/78, 44/79, 45/82, 46/83 y 47/84).
- Los recuentos de §4.2.3 se hicieron con las filas, no con los perfiles. Contados como perfiles distintos:

| Unidad | Filas → perfiles | Efecto |
|---|---|---|
| `MQB` | 2 → **1** (FG7: excesivo, 100-150 cm) | **La regla 7b pide 2 o más perfiles.** Con un solo perfil distinto, la letra de la regla daría C (regla 7), no B. La decisión 4 se tomó con "2 de 2". Su sensibilidad ya está calculada (`MQB` = C): V1 **67,39** y V2 **68,11**, frente a 61,75 y 66,56. **Resuelto por la decisión 22 (C3-3c): `MQB` → C**, con esas cifras |
| `MQA` | 7 → 6 (3 de 6 con < 50 cm) | Ninguno: la regla 5b no depende del número de perfiles |
| `AKA`, `AKC`, `MKC` | 4 → 3, 4 → 2, 4 → 2 | Se usan los perfiles distintos en la tabla siguiente |
| `MKA`, `AKB`, `MKB`, `MKD`, `MQD`, `MQE` | Sin repetidos | Ninguno |

**Ficha** (áreas en ha; "dominio" = dominio IDF de 996,4 km²):

| Unidad | Área total / en el dominio (% del dominio) | `RES_TAX_UC` | `CARACT_SUE` | Paisaje · relieve · clima | Pendiente (fase, % del área en el dominio) | Perfiles distintos (drenaje, profundidad efectiva) |
|---|---|---|---|---|---|---|
| `AKA` | 10.067,8 / 2.975,8 (2,99 %) | tipic hapludands, humic dystrudepts | moderadamente profundos, ácidos desaturados, **alto aluminio**, baja fertilidad | altiplanicie · lomas y colinas · frío húmedo | 0-3: 8 · 3-7: 17 · 7-12: 27 · 12-25: 33 · 25-50: 16 (erosión moderada en el 78 % de la unidad) | 3: FG2 excesivo 75-100 (en el dominio) · SA-04 bien drenado 50-75 · SA-05 bien drenado < 25. Sin fragmentos, pedregosidad ni afloramientos registrados |
| `AKC` | 1.585,1 / 1.421,2 (1,43 %) | hidric fulvudands, tipiz fulvudands | moderadamente profundos, ácidos desaturados, **texturas medias**, baja fertilidad | altiplanicie · terrazas y abanicos · frío muy húmedo | 0-3: 100 | 2: FG1 y FG9, moderadamente excesivos, 75-100 (Typic e Hydric Fulvudands medial) |
| `AKD` | 1.162,4 / 319,7 (0,32 %) | aquentic dystrudepts | moderadamente profundos, **imperfectamente drenados**, ácidos desaturados | altiplanicie · vallecitos · frío húmedo | 0-3: 59 · 7-12: 41 | 2, fuera del dominio: SA-11 Fluvaquentic Dystrudepts, **pobre, < 25** · SA-12 Andic Dystrudepts, bien drenado, **< 25** |
| `MKC` | 313,4 / 313,4 (0,31 %) | lithic hapludands, tipic haplfibrist | **superficiales, orgánicos**, muy ácidos | montaña · glacis y coluvios · frío húmedo | 12-25: 100 (erosión moderada) | 2: FG3 Humic Dystrudepts, moderadamente excesivo, **75-100** · FG4 Typic Hapludands, bien drenado, **75-100** |
| `MLA` | 6.237,5 / 5.677,9 (5,70 %) | typic fulvudands, humicdystrudepts | **profundos, pedregosos**, ácidos desaturados | montaña · filas y vigas · frío húmedo | 3-7: 1 · 12-25: 17 · 50-75: 63 · > 75: 19 | 2: LV-07 Typic Fulvudands, bien drenado, 75-100 · LV-03 Humic Dystrudepts (franca), moderado, **25-50**, pedregosidad 15-50 %, fragmentos 3-15 % |
| `MQC` | 5.488,3 / 4.381,3 (4,40 %) | typic dystrudepts, humic dystrudepts (**igual que `MQB`**) | moderadamente profundos, ácidos desaturados (**igual que `MQB`**) | montaña · filas y vigas · templado húmedo | 7-12: 0,4 · 12-25: 2 · 50-75: 78 · > 75: 19 | 3: FG5 bien drenado 75-100 (fragmentos 60-90 %) · FG6 moderadamente excesivo 75-100 · SA-09 **Lithic Hapludands**, bien drenado, **50-75**, afloramientos 2-10 % |
| `MQF` | 3.265,5 / 1.747,1 (1,75 %) | typic udfluvents, typic endoaquepts | superficiales, **mal drenados, nivel freático, inundables** | montaña · valle aluvial · templado húmedo | 0-3: 56 · 3-7: 18 · 7-12: 26 | 1: SA-06 Humic Dystrudepts, bien drenado, < 25. **No es representativo:** el punto está rotulado `Alc-1`, otra unidad, aunque cae en un polígono `VA-a1` |

En total ocupan **16.836 ha del dominio IDF (16,9 %)**. `MLA` y `MQC` suman 10.059 ha, son laderas de 50 a > 75 % y la textura no está declarada. Son las que más pesarían en una cuenca nueva.

**Propuesta: regla de §4.2.2 aplicada al pie de la letra** (primera condición que se cumple; componente dominante con la decisión 11):

| Unidad | Regla | Grupo propuesto | Dudoso | Sensibilidad | Razonamiento |
|---|---|---|---|---|---|
| `AKA` | 5b (D10, D13) | **B** | sí | C; B y D → **C, D** | El taxón dominante es ándico (Hapludands), moderadamente profundo y sin textura declarada. El drenaje no está declarado; los perfiles son bien drenados o excesivos. **El "alto aluminio" no es capa restrictiva (decisión 13).** Mismo caso que `MQA`. No cumple 7b: 1 de 3 perfiles tiene < 25 cm y la limitante no consta |
| `AKC` | 5 (D3) | **B** | no | — | Andisol (Fulvudands) con **texturas medias**, moderadamente profundo, igual que `MKA`. "Hydric" es retención de agua a 1.500 kPa, no un régimen ácuico: el componente hereda B. Además se cumple 7b: 2 de 2 perfiles distintos, moderadamente excesivos y de 75-100 cm |
| `AKD` | 4 | **C** | sí | B y D → **B, D** | La regla 4 da C como mínimo por el drenaje imperfecto. El componente `aquentic` también da C. **Los dos perfiles contradicen la descripción:** ambos tienen < 25 cm y uno es de drenaje pobre (`Fluvaquentic`). Con ellos sería D por las reglas 2 y 3. Están fuera del dominio IDF |
| `MKC` | 2 | **D** | sí (propuesto) | B y D → **B, C** | Misma `RES_TAX_UC` y `CARACT_SUE` que `MKB` (Lithic y orgánico, "superficiales"), que está en D. La regla 2 decide primero. **Los 2 perfiles distintos contradicen la descripción:** son 75-100 cm, Humic Dystrudepts y Typic Hapludands, sin Lithic. Con ellos sería B (7b). Se marca dudoso por esa contradicción. `MKB` no es dudoso porque sus perfiles tienen 25-75 cm |
| `MLA` | 5b (D10) | **B** | sí | C; B y D → **C, D** | El taxón dominante es ándico (Fulvudands), profundo y sin textura ni drenaje declarados; los perfiles son bien drenados o moderados. **Supuesto nuevo, a confirmar:** "pedregosos" no se toma como capa restrictiva. Los fragmentos gruesos no son una capa de Ksat muy baja según NEH-630 cap. 7; es análogo a la decisión 13. Uno de los 2 perfiles tiene 25-50 cm con pedregosidad abundante. No cumple 7b |
| `MQC` | 7 (D10) | **C** | sí | B y D → **B, D** | Mismos taxones y descripción que `MQB`, sin Andisol dominante y sin textura declarada. **No cumple 7b:** SA-09 (Lithic Hapludands) tiene 50-75 cm, aunque FG5 y FG6 tienen 75-100. Si se confirma la observación de `MQB` (1 perfil distinto), `MQB` y `MQC` quedarían ambos en C, como el par `MQD`/`MQE` |
| `MQF` | 3 (D1) | **D** | no | — | Mal drenados, con nivel freático alto e inundables. `Endoaquepts` es un gran grupo ácuico; dual → D (decisión 1). La regla 2 no aplica porque la poca profundidad viene del nivel freático, no de un contacto lítico, pero la regla 3 decide igual. El componente dominante (`Udfluvents`) hereda D. Su único perfil no es representativo (ver la ficha). **Nota:** algunos polígonos tienen `ID_UN_GEOM` = `ZU`, pero `SIMB_U_CAR` = `VA-a1` y atributos de suelo. Con `hsg_ucs` siguen siendo `MQF`, no zona urbana (ZU se decide solo por `SIMB_U_CAR`) |

**Lo que Ingeniería BIAR tenía que decidir** (resuelto el 2026-12-07):
1. Las siete asignaciones → decisión 24.
2. El supuesto "pedregosos ≠ capa restrictiva" (`MLA`) → aprobado en la decisión 24 (NEH-630 cap. 7: solo capas que impiden el paso del agua).
3. Qué pesa más cuando los perfiles contradicen la descripción de la UCS (`AKD` hacia D, `MKC` hacia B) → decisión 22: regla simétrica con perfiles distintos (7b sube a B, 7c baja a D). El cruce con la asignación por componentes en `MKC` quedó resuelto por la decisión 29 (punto 5).
4. La observación de los perfiles repetidos, que afecta a la decisión 4 (`MQB`) → decisión 22: `MQB` → C.
5. El cruce con la asignación por componentes en `MKC` → decisión 29 (C3-3d): la evidencia de perfiles prevalece; `MKC` es B 100 %. La regla 7d (decisión 27) pasa además `AKA` y `MLA` a C (§7.4, C3-3d).

### 7.6 C3-3b (B): fuente SIATA "Coberturas del Suelo" como contraste y crecimiento urbano (2026-12-07)

**Registro:** `HF_FUENTES_CN` v1.2, `cobertura_siata_lclu_2019_2026`, componente cobertura, rol **contraste**.
- **Admisibilidad: el validador la calcula como `admisible`.** Tiene entidad, documento fuente con SHA-256, escala, años, CRS y archivos por manifiesto, y ningún bloqueo. Por eso queda `admisible_con_condiciones`:
  - Solo sirve de contraste: no entra en el CN, y `producir_hsg` la rechaza (prueba).
  - Hay que citar el dataset.
  - Las áreas se miden en EPSG:32618, no con el campo `Area_ha`.
  - El análisis multitemporal se hace con la serie de una sola descarga.
- **Manifiesto:** las 11 filas de `MANIFIESTO_SHA256.csv` coinciden en SHA-256 y tamaño (`salidas/c3_3b/manifiesto_siata.txt`). El MD5 de los 9 archivos de datos coincide con el de la API del Dataverse.
- **No cambia la cobertura principal** (AMVA 2022-2023, pendiente) ni el respaldo (IDEAM 2024).

| Atributo | Valor (documento `Generalidades_Coberturas_ValleAburra.pdf`, P-GAA-SIATA-107 v01, y metadatos del Dataverse) |
|---|---|
| Dataset | "Coberturas del Suelo", SIATA (afiliación AMVA), Repositorio de Datos SIATA, DOI `10.83041/DPUYLE`, versión 1.1 (RELEASED), publicado el 2026-10-05 |
| Método | Mosaico anual por mediana de Sentinel-2 MSI (`COPERNICUS/S2_SR_HARMONIZED`) con máscara SCL. Predictores: B4, B8, B12, NDVI y BSI. Clasificador XGBoost (`multi:softprob`) por píxel de 10 m. Corrección temporal con un modelo oculto de Markov (Viterbi) sobre la serie completa. Vectorización tras el filtro de generalización y la unidad mínima cartografiable |
| Leyenda (`Codigo`, `Corine`) | 0 Tejido urbano continuo (1.1.1) · 1 Tejido urbano discontinuo (1.1.2) · 2 Territorios agrícolas (2) · 3 Bosques y áreas con vegetación herbácea y/o arbustiva (3.1 – 3.2) · 4 Aguas continentales (5.1) · 5 Tierras desnudas y degradadas (3.3.3) |
| Exactitud (2.720 puntos; validados 2019, 2021, 2023 y 2025) | Global 0,863 / 0,897 / 0,876 / 0,835 · Kappa 0,831 / 0,874 / 0,848 / 0,796 · F1 macro 0,872 / 0,889 / 0,868 / 0,808. Por clase solo da exactitud del productor y del usuario (tabla 5), **no F1 por clase**. Tejido urbano discontinuo: ~0,79 en ambas, y su error principal es confundirse con el continuo. Territorios agrícolas y bosques intercambian superficie. En 2025, aguas tiene productor 0,601 y tierras desnudas usuario 0,529 |
| CRS y escala | EPSG:4326 (CRS84). Escala de representación 1:25.000 |
| Campos de los GeoJSON | `Codigo`, `Cobertura`, `Corine`, `Fecha`, `Area_ha`, `Perim_km`, `Municipio`, `Metodo`, `Escala` y 5 campos de estilo (`fill`, `fill-opacity`, `stroke`, `stroke-width`, `stroke-opacity`). Entre 6.224 y 7.269 polígonos por año, 11 municipios. Se verificó que `Fecha` = año del archivo y que el CRS es EPSG:4326 |

**Observaciones registradas** (en `observaciones` de la fuente):
1. **Términos de uso:** `termsOfUse` del Dataverse remite a un documento alojado en **otro dataset en borrador** (`doi:10.83041/1CJGDM`, `version=DRAFT`), que no está publicado. No se pudo leer el texto completo. La única condición verificable es citar el dataset.
2. El encabezado del documento dice "Fecha: 2024/11/25". Es anterior a la serie que describe (hasta 2026) y a su aprobación (2026/10/01).
3. Solo se validaron cuatro años.
4. **Para Ingeniería BIAR:** Esri/IO 2024 lleva su limitación de contraste como **bloqueo** ("solo contraste…"), y por eso el validador la da como no admisible. SIATA la lleva como **condición** y queda admisible. Los dos criterios deberían igualarse. Aquí no se cambió Esri. **Resuelto por la decisión 23 (C3-3c):** la admisibilidad es solo documental y "solo contraste" es una condición en las dos. Recalculado: Esri sigue `pendiente`, ahora solo por la falta del documento fuente (`HF_FUENTES_CN` v1.3).

**Decisión 25 (C3-3c):** la cobertura AMVA 2022-2023 se mantiene como candidata principal. La serie SIATA no muestra crecimiento urbano relevante 2022-2026: el tejido continuo crece poco y las caídas de V1 y V2 vienen del tejido discontinuo, que el documento fuente reporta como confundido con bosque. La diferencia de área urbana de 2022 (SIATA +30 / +31 / +59 % sobre AMVA 1.x) queda como contraste registrado en `observaciones` de `cobertura_amva_2022_2023`. No cambia ningún CN.

**Resultados:** `R4_C3/siata_coberturas.py` → `salidas/c3_3b/siata_coberturas.{json,txt}`. Dos corridas dieron el mismo SHA-256: `c2203932…5952d12b`.
- Las cuencas se regeneraron con el comando del README y tienen los SHA-256 de la línea base.
- Los 8 GeoJSON y las capas `.shp`/`.dbf` de AMVA se verificaron por SHA-256 antes de leerlos.
- Áreas sobre la geometría en EPSG:32618. Las tres cuencas quedan cubiertas al 99,99-100 % todos los años.
- **Clase urbana/artificial = Codigo 0 + 1** (1.1.1 + 1.1.2), agregadas como recomienda el documento para la expansión urbana. SIATA no tiene clases 1.2-1.4.

Área urbana SIATA (0 + 1) por año, en ha y en % de la cuenca:

| Año | La Iguana (5.067,18 ha) | V1 (502,02 ha) | V2 (3.511,71 ha) |
|---|---|---|---|
| 2019 | 2.104,43 (41,53 %) | 179,50 (35,76 %) | 1.600,67 (45,58 %) |
| 2020 | 2.097,53 (41,39 %) | 175,53 (34,96 %) | 1.575,81 (44,87 %) |
| 2021 | 2.156,98 (42,57 %) | 174,74 (34,81 %) | 1.604,61 (45,69 %) |
| 2022 | 2.162,23 (42,67 %) | 187,01 (37,25 %) | 1.658,71 (47,23 %) |
| 2023 | 2.176,97 (42,96 %) | 186,22 (37,09 %) | 1.693,00 (48,21 %) |
| 2024 | 2.196,53 (43,35 %) | 165,13 (32,89 %) | 1.649,11 (46,96 %) |
| 2025 | 2.187,87 (43,18 %) | 146,31 (29,14 %) | 1.574,54 (44,84 %) |
| 2026 | 2.188,12 (43,18 %) | 145,18 (28,92 %) | 1.596,66 (45,47 %) |

Área por clase SIATA en 2022 y en 2026 (ha; la serie completa 2019-2026 está en `siata_coberturas.json` → `<cuenca>.anios`):

| Clase | La Iguana 2022 → 2026 | V1 2022 → 2026 | V2 2022 → 2026 |
|---|---|---|---|
| 0 Tejido urbano continuo | 408,25 → 434,78 | 21,91 → 25,36 | 262,22 → 270,32 |
| 1 Tejido urbano discontinuo | 1.753,97 → 1.753,33 | 165,10 → 119,82 | 1.396,49 → 1.326,34 |
| 2 Territorios agrícolas | 1.154,97 → 1.027,12 | 35,86 → 21,02 | 616,54 → 537,88 |
| 3 Bosques y vegetación herbácea/arbustiva | 1.726,57 → 1.810,21 | 274,99 → 332,77 | 1.192,81 → 1.323,63 |
| 4 Aguas continentales | 4,42 → 0,64 | 0,66 → 0,56 | — |
| 5 Tierras desnudas y degradadas | 18,99 → 41,10 | 3,50 → 2,49 | 43,37 → 53,28 |

**Crecimiento de la clase urbana 2022 → 2026:**

| Cuenca | Urbano (0 + 1) 2022 → 2026 | Δ ha | Δ % (relativo) | Δ puntos de la cuenca | Continuo (0) Δ | Discontinuo (1) Δ |
|---|---|---|---|---|---|---|
| La Iguana | 2.162,23 → 2.188,12 | **+25,89** | **+1,20 %** | +0,51 | +26,53 ha (+6,5 %) | −0,64 ha (−0,04 %) |
| V1 | 187,01 → 145,18 | **−41,83** | **−22,37 %** | −8,33 | +3,45 ha (+15,7 %) | −45,28 ha (−27,4 %) |
| V2 | 1.658,71 → 1.596,66 | **−62,05** | **−3,74 %** | −1,77 | +8,10 ha (+3,1 %) | −70,15 ha (−5,0 %) |

**Contraste 2022: urbano SIATA frente a CORINE 1.x de la capa AMVA 2022-2023** (ha y % de la cuenca):

| | La Iguana | V1 | V2 |
|---|---|---|---|
| SIATA 2022, urbano (0 + 1) | 2.162,23 (42,67 %) | 187,01 (37,25 %) | 1.658,71 (47,23 %) |
| AMVA, suma de clases 1.x | 1.662,62 (32,81 %) | 142,24 (28,33 %) | 1.042,88 (29,70 %) |
| — de ellas 1.1.1 + 1.1.2 | 1.589,76 (31,37 %) | 123,49 (24,60 %) | 1.013,82 (28,87 %) |
| — resto de 1.x | 1.2.1: 13,97 · 1.2.2: 30,08 · 1.3.1: 17,41 · 1.4.1: 10,62 · 1.4.2: 0,78 | 1.4.1: 18,75 | 1.2.1: 1,97 · 1.4.1: 27,09 |
| SIATA − AMVA 1.x | +499,61 (+30 %) | +44,77 (+31 %) | +615,83 (+59 %) |
| Solape (SIATA urbano ∩ AMVA 1.x) | 1.488,99 (90 % de AMVA 1.x) | 123,16 (87 %) | 934,39 (90 %) |
| 1.1.1 SIATA / AMVA | 408,25 / 1.125,69 | 21,91 / 83,86 | 262,22 / 357,87 |
| 1.1.2 SIATA / AMVA | 1.753,97 / 464,07 | 165,10 / 39,63 | 1.396,49 / 655,95 |

La suma AMVA 1.x reproduce el "Urbano" de §5.1 (32,8 / 28,4 / 29,8 %). Esta lectura no propone umbral ni cambio de CN:
- **SIATA 2022 da entre un 30 % y un 59 % más de área urbana que AMVA 1.x.** Contiene casi toda la mancha AMVA (87-90 % de solape) y le añade borde periurbano clasificado como discontinuo.
- **La partición continuo / discontinuo está invertida entre las dos fuentes.** SIATA pone la mayor parte de la superficie urbana en 1.1.2; AMVA la pone en 1.1.1 en La Iguana y V1. En TR-55 esas clases van a filas distintas (comercial 85 % frente a residencial 65 %), así que la diferencia no es solo de área.
- **El cambio 2022 → 2026 en V1 y V2 es negativo, y viene casi entero del tejido discontinuo**, que pasa a bosques o vegetación. El continuo crece en las tres cuencas.
- El documento fuente advierte que los dos tejidos y los pares agrícola–bosque se confunden de forma sistemática. Los cambios del orden del error de clasificación (~0,79 de exactitud para el discontinuo) deben verificarse antes de leerlos como cambios reales.
- En La Iguana el crecimiento neto es +1,2 % en cuatro años.

### 7.7 Resultado de C3-4 y C3-5 en La Iguana y cierre de C3 (R4-C3-6, 2026-12-07)

**Implementación (commit `be03119`, R4-C3-4/5):** `hf_geo/producir_cn.py` escribe `cn.json` (CN AMC II, estado, SHA-256 de `hsg_cn.json` y de las tablas gobernadas, áreas, sensibilidades y, con `--historico`, la descomposición frente a 79,07). El motor ya no tiene CN por defecto: `--cn <valor> --impermeable <%>` (imposición registrada) o el CN de C3 (`hidroflow_cli.py run --cn-c3`, `hf_hydro_cli.cjs --cn-json`, servidor `{ "cnC3": true }`), que, si es provisional, solo entra con `--aceptar-cn-provisional` (`aceptarCnProvisional`). Con el CN de C3, `calcCNdinamico` no mezcla con CN 98 y `--impermeable` da error. La trazabilidad va en `cn_origen.json` y `decision_tree.json`.

**La Iguana con el CN de C3 aceptado** (`hidroflow_cli.py run … --cn-c3 --aceptar-cn-provisional --estacion "SAN CRISTOBAL"`; carpeta temporal fuera del repo). CN 69,1476 (provisional, POMCA 1:25.000), AMC II por defecto, mezcla 0 → **CN efectivo 69,1** (S = 113,58 mm, Ia = 22,72 mm). Con el caso de control (`--cn 88 --impermeable 15 --amc II`) el CN efectivo es 89,5. Tc y lluvia no cambian:

| Tr (años) | P (mm) | Qp CN 88 (m³/s) | Qp CN de C3 (m³/s) | Δ Qp | Tp CN 88 → C3 (min) | Pe CN 88 → C3 (mm) | Volumen CN 88 → C3 (m³) |
|---|---|---|---|---|---|---|---|
| 2,33 | 51,90 | 136,91 | **32,60** | −76,2 % | 125 → 210 | 27,66 → 5,87 | 1.401.334 → 297.661 |
| 5 | 59,48 | 169,88 | **46,35** | −72,7 % | 125 → 200 | 34,13 → 8,87 | 1.729.403 → 449.312 |
| 10 | 65,64 | 197,66 | **59,13** | −70,1 % | 120 → 175 | 39,52 → 11,62 | 2.002.676 → 588.908 |
| 25 | 73,41 | 233,49 | **77,56** | −66,8 % | 120 → 165 | 46,46 → 15,46 | 2.353.974 → 783.143 |
| 50 | 79,16 | 260,76 | **92,35** | −64,6 % | 115 → 160 | 51,67 → 18,52 | 2.618.156 → 938.644 |
| 100 | 84,86 | 288,17 | **107,83** | −62,6 % | 115 → 160 | 56,89 → 21,74 | 2.882.881 → 1.101.554 |

La reducción (−63 % a −76 %) es el efecto combinado de quitar el CN 88 impuesto y la mezcla con CN 98 (89,5 → 69,1). **No es un caudal de diseño:** el CN de C3 es provisional (decisión 31) y estos Q no se han validado contra caudales observados.

**Descomposición frente al CN histórico 79,07** (`producir_cn --historico`, La Iguana; dos corridas iguales). Cada paso sustituye un componente y la suma es exacta:

| Paso | Cambio | CN desde → hasta | Δ |
|---|---|---|---|
| Referencia | `HF_CN_001` 79,07 reproducido con el método de `57633c8` | 79,07 → 79,0659 | −0,0041 (vector de la cuenca, §3) |
| Tabla | Catálogo C3-1 sobre las mismas `coberturas96` y HSG global: Cultivos "hilera recta, buena" pasa de 71/78 (eran C&T) a 78/85 (§2.4) | 79,0659 → 84,6733 | **+5,6075** |
| Cobertura | `coberturas96` (1996) → AMVA 2022-2023 con el mapeo CORINE N3 (C3-2), mismo HSG global | 84,6733 → 77,4936 | **−7,1797** |
| HSG | HSG global SoilGrids (B 11,4 / C 88,6, sin cruce) → HSG espacial del POMCA (C3-3, decisiones 1-30) | 77,4936 → 69,1476 | **−8,3460** |
| **Total** | | 79,0659 → 69,1476 | **−9,9182** |

**Trazabilidad con `--cn` manual (R4-C3-6):** `ContratoCuenca.json → cn.trazabilidad` decía "CN base del catalogo HidroFlow", que es falso (el 88 no está en ningún catálogo, §1). Ahora declara el origen real: "CN manual por --cn (impuesto por el usuario; no proviene de coberturas x HSG de C3). AMC=II (usuario). %imp=15% (--impermeable, mezcla con CN 98). …". Cambio de huella **por diseño y autorizado**: con `caso_real_001` (`--cn 88 --impermeable 15 --amc II`), `parametros.json` (`09a1b921…5707ab`) y Q2.33…Q100 no cambian; el SHA-256 normalizado de `ContratoCuenca.json` pasa de `a27bd998…8754e7` a **`587e2824…432f38`**, y la única diferencia es `cn.trazabilidad` (`VARIABLES_ENTORNO_HIDROFLOW.md` §5).

**Cierre de C3 (decisión 31):** C3-0b a C3-5 están implementadas. El CN de C3 **sigue provisional**: el diseño usa `--cn` manual y el CN de C3 solo entra con aceptación explícita. Falta, para que deje de serlo: (a) documento fuente de la cobertura AMVA/SIATA de 33 clases o IDEAM CLC 2024 descargada; (b) sensibilidad ARC I/II/III en C4; (c) validación de Qp con caudales observados (SIATA solo para validar eventos, OT-0022 a OT-0030); (d) contraste con el componente de hidrología del POMCA, si existe.

**Estado de `cn.json` por la decisión 31 (R4-C3-6):**
- `07_TOOLBOX/datos_gobernados/HF_CN_CONDICIONES_D31.json` v1.0 (`sha256_contenido 0ee19348…21453398`, archivo `7b30e03b…88b1fd6d`) registra las cuatro condiciones con estado (`cumplida` / `pendiente` / `no_disponible`), evidencia (ruta o commit) y fecha. (a) se evalúa en cada corrida desde `HF_FUENTES_CN` (cobertura principal o de respaldo y admisible); (b), (c) y (d) están hoy en `pendiente` (2026-12-07). Para (d), `no_disponible` cuenta como cumplida solo si Ingeniería BIAR lo acepta en `aceptacion_no_disponible` (decisión, fecha, responsable).
- `hf_geo/condiciones_d31.py` carga y valida el archivo (error si `sha256_contenido` no coincide, si una condición `cumplida` no tiene evidencia, si la fecha no es AAAA-MM-DD o si una aceptación está incompleta o no es de (d)) y evalúa. `python -m hf_geo.condiciones_d31` imprime el estado de cada condición.
- `producir_cn`: `estado = "admisible"` solo con las cuatro; si no, `"provisional"`. `cn.json` trae `condiciones_d31` (resultado de cada condición, `faltantes`, `cobertura_id`, versión y SHA-256 del archivo), `motivo_estado` con una línea por condición faltante y `tablas.HF_CN_CONDICIONES_D31` (SHA-256 de archivo y contenido). Hoy La Iguana: provisional, faltan **a, b, c, d**. SHA-256 de `cn.json` con `--historico`: `9c6e4c3e…f1f7f2b7` (dos corridas iguales; antes `eb8ef52f…f46614af`).
- Motor: `cn_origen.cjs` exige `tablas.HF_CN_CONDICIONES_D31`, verifica su SHA-256 como el de las demás tablas y vuelve a evaluar las cuatro condiciones con `HF_CN_CONDICIONES_D31.json` y `HF_FUENTES_CN.json` ya verificados. Un `cn.json` cuyo estado o faltantes no coincidan → error. El error del CN provisional sin aceptación nombra las condiciones que faltan; `hidroflow_cli.py --cn-c3` hace lo mismo antes de HF-GEO. Con aceptación, `ContratoCuenca.json → cn` registra `condiciones_d31_faltantes` y la trazabilidad dice "Decision 31: faltan …".
- Cambiar una condición exige editar el archivo, regenerar `sha256_contenido` (`catalogo_cn.con_hash`) y volver a producir `cn.json`: un `cn.json` anterior deja de entrar ("producido con otra versión de HF_CN_CONDICIONES_D31.json").
- **Sustituido en R4-C3-7 (decisión 32, §7.8):** el archivo pasa a v2.0 y ya no guarda estados, evidencia ni fecha; los estados se calculan.

### 7.8 Resultado de R4-C3-7: las condiciones de la decisión 31 calculadas con evidencia (decisión 32, 2026-12-07)

**Qué cambió.** `HF_CN_CONDICIONES_D31.json` v2.0 (`sha256_contenido d33cc279…a14062`) guarda solo criterios versionados; un archivo con `estado`, `fecha` o `aceptacion_no_disponible` es inválido. Estados calculados: `cumplida`, `pendiente`, `no_disponible_demostrado`.

| Condición | Cómo se calcula | Evidencia en `cn.json` |
|---|---|---|
| (a) cobertura admisible | Desde `HF_FUENTES_CN`: cobertura válida, rol principal o respaldo, `admisible: true` | Versión y SHA de `HF_FUENTES_CN` |
| (b) sensibilidad ARC | `producir_cn --tormenta <tormenta_diseno.json>` de una corrida del motor con este CN: D de origen `tc` y Δt de origen `convergencia` (decisión 41), ARC II de diseño, conversión `HF_ARC_NEH630_T10_1` verificada, `cn_base` = CN de `cn.json` a 4 decimales, ARC I/II/III con los 6 Tr. Se copia como `evidencia_b_tormenta_diseno.json` | SHA-256 de la copia (`evidencias_d31.b`) y Q2,33/Q100 por ARC |
| (c) eventos observados | Eventos de `HF_EVENTOS_QP_OBSERVADOS.json` con el SHA de la cuenca. Hoy no hay ninguno → "pendiente: sin eventos registrados". Aun con eventos sigue pendiente mientras `criterios_aceptacion` sea `null` (propuesta abajo, no adoptada) | Versión y SHA del archivo de eventos |
| (d) contraste POMCA | Correspondencia por solape mutuo ≥ 90 % con la capa `CuencaHidrografica` de la GDB del POMCA (verificada por su manifiesto). Si corresponde y (b) tiene Q de diseño: tabla Q POMCA frente a Q HidroFlow por Tr, con advertencia si la razón sale de [0,5; 2] → `cumplida`. Si no corresponde → `no_disponible_demostrado` (cuenta como cumplida: se demostró que no hay subcuenca comparable, decisión 32). Sin campo de aceptación humana | Candidatos con áreas y fracciones; tabla de contraste; SHA del dato POMCA |

El motor (`cn_origen.cjs`) vuelve a calcular (a), (b) y (c), comprueba (d) (fracciones contra el criterio y recálculo de la tabla de contraste) y rechaza un `cn.json` cuyo estado registrado difiera del calculado ("condición (x) registrada como …; calculada …: … (decisión 32)"), una copia de evidencia alterada o un archivo de condiciones antiguo.

**El POMCA del río Aburrá (Tomo II, VER-15, Corantioquia 2016).** Copia en `01_DEM_HIDRO\HIDROLOGIA_POMCA_ABURRA` (manifiesto 71/71 archivos OK; PDF SHA-256 `bc3f1ef5…69ec40`, hoja `Calculo_Caudales_Max.xlsx` `fe1a2b74…7b2aaa`). Extraído a `07_TOOLBOX/datos_gobernados/HF_POMCA_CAUDALES_MAX.json` (`sha256_contenido 4e43c1d7…370b65`) por `build_pomca_caudales_max.py`, que se reproduce byte a byte (prueba).
- **Método** (numeral 2.3.3.32.5 "Cálculo de Caudales Máximos", PDF p. 262-266, impresas 249-253): escalamiento regional de caudales máximos (Poveda et al., 2007), Q_Tr = μ + K_Tr·σ, con μ y σ ajustados como potencias del caudal medio de largo plazo del sitio; distribución **Lognormal** por pruebas de bondad de ajuste (PDF p. 264, impresa 251). **No usa SCS-CN ni curvas IDF.** Tr: 2,33; 5; 10; 15; 20; 30; 50; 100; 500 años (no hay Tr 25).
- **Tipo de caudal:** la tabla 81 (PDF p. 263-264, impresas 250-251) es de "caudales máximos **instantáneos** registrados en las estaciones hidrológicas". El número de valores por estación es igual a los años de su periodo de registro (tabla 53, PDF p. 207, impresa 194), así que son **máximos instantáneos anuales**, no medios diarios. **El contraste es de pico contra pico; no se aplica la conversión de Fuller** (solo habría sido sensibilidad si fueran medios diarios).
- **Estaciones del escalamiento** (todas limnigráficas, EPM; tablas 53, 81 y 82):

| Estación | Código | Periodo | Máximos anuales | Media Qmax (m³/s) | Desv. (m³/s) | Caudal medio (m³/s) |
|---|---|---|---|---|---|---|
| Ancón Sur | 2701727 | 1988-2000 | 13 | 16,42 | 6,15 | 3,87 |
| Caldas | 2701716 | 1980-1987 | 8 | 17,65 | 6,39 | 5,46 |
| Girardota | 2701803 | 1995-2003 | 9 | 106,61 | 20,58 | 31,29 |
| Hatillo | 2701738 | 1981-2003 | 23 | 132,23 | 39,89 | 41,60 |
| La Salada | 2701733 | 1972-1986 | 15 | 8,53 | 3,76 | 1,64 |
| Yarumito | 2701735 | 1981-2003 | 23 | 171,55 | 39,96 | 52,15 |

- **Codificación:** tabla 35 (PDF p. 133-135): consecutivo → código NSS → nombre; la hoja usa el consecutivo (2701-01-20 = 2701-01-076 Q. LA IGUANÁ). Tabla 83 (PDF p. 266-268): caudales por subcuenca; la hoja redondeada a 2 decimales coincide con ella (±1 centésima).

**Correspondencia** (68 polígonos de `CuencaHidrografica`, campo `NOMENCLAT`, los 68 casan con la tabla 35). Criterio: la subcuenca de mayor solape debe contener ≥ 90 % de la cuenca de HidroFlow **y** la cuenca debe cubrir ≥ 90 % de la subcuenca. Justificación: diferencias de borde entre la cartografía 1:25.000 y el DEM de 30 m (La Iguana da 97 %); 10 % de área ≈ 9 % de Q por μ ∝ Q̂^0,89, muy por dentro de la banda 0,5-2.

| Cuenca | Área HF (km²) | Subcuenca de mayor solape | Área POMCA (km²) | % de la cuenca HF | % de la subcuenca | (d) |
|---|---|---|---|---|---|---|
| La Iguana | 50,6718 | Q. LA IGUANÁ (2701-01-076) | 50,7365 | 97,00 | 96,88 | `cumplida` (contraste) |
| V1 | 5,0202 | Q. LA PRESIDENTA (2701-01-130) | 13,3607 | 98,77 | 37,11 | `no_disponible_demostrado` |
| V2 | 35,1171 | Q. SANTA ELENA (2701-01-136) | 44,5607 | 98,54 | 77,66 | `no_disponible_demostrado` |

**Corridas nuevas con métodos de diseño** (`hidroflow_cli.py run` sin `--duracion/--dt/--hu/--hietograma/--estacion`: D = Tc, Δt por convergencia, HU NEH-630, tabla 4 EPM, IDF por Thiessen, ARC II), y `producir_cn --tormenta` con su `tormenta_diseno.json`. El motor verificó de punta a punta cada `cn.json` resultante (código 0). Estados calculados:

| Cuenca | CN (4 dec.) | D / Δt (min) | (a) | (b) | (c) | (d) | Estado | SHA `cn.json` | SHA evidencia (b) |
|---|---|---|---|---|---|---|---|---|---|
| La Iguana | 69,1476 | 96,30 / 1,50 | pendiente | cumplida | pendiente | cumplida | provisional (faltan a, c) | `7897db84…` | `5997cd36…` |
| V1 | 67,3863 | 40,60 / 1,27 | pendiente | cumplida | pendiente | no_disponible_demostrado | provisional (faltan a, c) | `f7a24c7d…` | `ace4226f…` |
| V2 | 68,1101 | 78,99 / 1,23 | pendiente | cumplida | pendiente | no_disponible_demostrado | provisional (faltan a, c) | `edbff071…` | `58a0d3ba…` |

(a) pendiente: la cobertura AMVA sigue sin entidad, documento con SHA-256 ni escala (decisión 7). (c) pendiente: sin eventos registrados. Q2,33 / Q100 por ARC (evidencia de (b), m³/s): La Iguana I 0 / 22,77 · II 32,69 / 135,60 · III 116,59 / 292,32; V1 I 0 / 0 · II 0,31 / 11,15 · III 9,31 / 36,02; V2 I 0 / 4,41 · II 12,68 / 77,26 · III 70,30 / 196,06.

**Contraste de La Iguana** (`R4_C3/salidas/c3_7/contraste_pomca_c3_7.{json,md}`):

| Tr | Q POMCA | Q CN C3 69,15 | Razón | Dif. % | Q CN 88 | Razón | Dif. % |
|---|---|---|---|---|---|---|---|
| 2,33 | 8,45 | 32,69 | 3,869 | +286,9 | 168,71 | 19,966 | +1896,6 |
| 5 | 11,09 | 51,84 | 4,675 | +367,5 | 213,05 | 19,211 | +1821,1 |
| 10 | 13,28 | 69,59 | 5,240 | +424,0 | 250,30 | 18,848 | +1784,8 |
| 25 | — | 94,46 | — | — | 298,55 | — | — |
| 50 | 18,22 | 114,50 | 6,284 | +528,4 | 335,05 | 18,389 | +1738,9 |
| 100 | 20,37 | 135,60 | 6,657 | +565,7 | 371,72 | 18,249 | +1724,9 |

Todas las razones salen de [0,5; 2] → advertencia en cada Tr, con los dos CN. La advertencia no bloquea: (d) queda `cumplida` porque el contraste está calculado. Lectura (sin adoptar conclusiones): el POMCA escala máximos instantáneos de estaciones con áreas y regímenes muy distintos, y para La Iguana sale del caudal medio del balance (1,892 m³/s; la GDB trae `CAUD_MED` 2,386, discrepancia anotada y no usada); la única estación de escala parecida, La Salada (caudal medio 1,64 m³/s), tiene un máximo registrado de 16,70 m³/s en 15 años. HidroFlow calcula un evento de diseño SCS con tormenta IDF y D = Tc. Una diferencia de 4-7 veces con el CN de C3 (y de 18-20 veces con CN 88) **no se explica solo por el método**: queda como pregunta abierta para la validación con eventos de (c).

**Propuesta de criterios de aceptación para (c) — adoptada después como decisión 44 en R4-C3-9 (§7.10);** en C3-7 no estaba adoptada (el archivo conservaba `criterios_aceptacion: null` y Python y JS rechazaban cualquier otro valor):
1. **Eventos:** al menos **5 eventos independientes** por cuenca (deseable ≥ 10), separados por al menos 2·Tc o por el regreso al caudal base, con lluvia areal registrada y Q pico de una estación con curva de calibración vigente; al menos 2 con Qp ≥ Q2,33 de diseño. Base: ASCE Task Committee (1993), *Criteria for evaluation of watershed models*, J. Irrig. Drain. Eng. 119(3), que pide calibrar y verificar con eventos independientes; Hjelmfelt (1991), J. Irrig. Drain. Eng. 117(5), y Hawkins (1993), J. Irrig. Drain. Eng. 119(2), que infieren el CN de series de pares lluvia-escorrentía y muestran su dispersión con pocas muestras. El número mínimo es una propuesta de ingeniería, no una cifra de esas fuentes.
2. **Métrica:** error relativo del pico por evento, eᵢ = (Qsim − Qobs)/Qobs, simulando con la lluvia observada del evento y el ARC antecedente (no con la tormenta de diseño).
3. **Umbrales:** sesgo medio |ē| ≤ 25 % **y** su intervalo de confianza del 90 % (t de Student o bootstrap) contiene 0, **y** al menos 2/3 de los eventos con |eᵢ| ≤ 30 %. Base: Moriasi et al. (2007), Trans. ASABE 50(3), y Moriasi et al. (2015), Trans. ASABE 58(6), bandas de PBIAS para caudal (±25 % satisfactorio); Bennett et al. (2013), Environ. Model. Softw. 40, sobre reportar varias métricas con su incertidumbre; McCuen et al. (2006), J. Hydrol. Eng. 11(6), sobre la sensibilidad de las métricas con muestras pequeñas.
4. Si no se cumplen → `pendiente` con el motivo calculado. SIATA solo valida eventos (OT-0022 a OT-0030), no justifica caudales de diseño (decisión 31).

**Regresión.** `caso_real_001` con `--cn 88 --impermeable 15 --amc II --estacion "SAN CRISTOBAL" --duracion 180 --dt 5 --hu legado --hietograma polinomio`: `parametros.json` normalizado `09a1b921…5707ab`, `ContratoCuenca.json` normalizado `587e2824…432f38`, Q2,33…Q100 = 136,91 · 169,88 · 197,66 · 233,49 · 260,76 · 288,17. Iguales a la huella de control.

### 7.9 Resultado de R4-C3-8: contraste PIOM La Iguaná y corrida 3 (decisiones 45, 46 y 47, 2026-12-09)

**Fuentes** (solo lectura, verificadas contra su `MANIFIESTO_SHA256.csv`): PIOM La Iguaná, UNAL Convenio 053 de 2001, `PIOM_IGUANA/informe/aplicacion/parte2.pdf` (SHA-256 `570de028…ec771431`; páginas impresas 2-74 a 2-83 = PDF 60-69) y `informe/metodologia/parte3.pdf` (`05b21cf7…61a97172`; §3.6.2, pp. 3-74 a 3-77); IT AMVA 10602 `IT La Iguana.pdf` (`a389940d…7f4b33f0`, página 4). Del IT solo se transcriben cifras técnicas. Dato gobernado `07_TOOLBOX/datos_gobernados/HF_CONTRASTE_IGUANA.json` (`sha256_contenido 8fb7756c…c977c080`), regenerado byte a byte por `build_contraste_iguana.py` (prueba con `HIDROFLOW_DATA_ROOT`).

**Hallazgos de la extracción.**
- **Tabla 2.16, CN vacíos:** La Puerta (2,97 km²), Los Chorros (0,12) y La Merced (1,23), 8,5 % de la cuenca. No son dígitos perdidos: la celda está vacía también en la imagen renderizada de la página 2-79 (el constructor lo comprueba por píxeles y verifica que el detector sí ve los números de las celdas llenas). Quedan `null` con ese motivo.
- **Tabla 2.15 anidada:** cada microcuenca contiene a sus subcuencas (p. ej., La Corcovada 2,06 km² dentro de La García 3,65); sumar las 27 filas cuenta área dos veces. Primer nivel = 43,56 km²; intercuenca residual 7,43 km² (14,6 %).
- **Figura 2.57** (leída solo como grafo): el modelo HEC-HMS tiene elementos `Intermedia1…11` y `Iguana_Hato/Merced/Puerta/Garcia/Gomez/Baja` que **no están en las tablas**: sus parámetros no se publican.
- **IDF y ARF:** el PIOM usa la IDF San Cristóbal 2701046 (EEPPM 1990) y la curva área-profundidad de Chow (1994) p. 464, pero no publica ni los coeficientes ni el factor; la figura 2.56 es de 273×162 px, con ejes ilegibles. Tampoco publica r (posición del pico de Chicago), el volumen por sedimentos de la corrida 3 (p. 2-82), el intervalo de cálculo ni el tránsito del cauce principal.
- **IT AMVA:** el ×1,40 **no está escrito**: es el cociente 619,99 / 442,85 (= 1,39998) y se guarda como derivado. El IT declara CN 98 / C 0,82 para toda la cuenca, A = 47,9 km² y Tc = 75 min.
- **§3.6.2, p. 3-75:** el factor 2 de nivel I se aplica «cuando esta envolvente no provenga de los resultados de un análisis de sensibilidad con varios métodos, de distinta naturaleza» → regla literal de la decisión 46.

**Decisiones 45 y 46 con los Q de diseño de §7.8** (`R4_C3/salidas/c3_8/contraste_iguana_c3_8.json`; nivel I, 0 años de registro, sensibilidad ARC y D registrada):

| Tr | Q CN C3 | Percentil | Rango SCS-comparable | Q CN 88 | Percentil | Envolvente del motor¹ | Factor | Q normativo¹ |
|---|---|---|---|---|---|---|---|---|
| 2,33 | 32,69 | 26,7 | 70,22-141,16 ⚠ | 168,71 | 100,0 ⚠ | 32,69 / 168,71 | 2 | 65,38 / 337,42 |
| 5 | 51,84 | 15,4 | 99,19-203,56 ⚠ | 213,05 | 100,0 ⚠ | 51,84 / 213,05 | 2 | 103,68 / 426,10 |
| 10 | 69,59 | 21,4 | 116,31-237,26 ⚠ | 250,30 | 100,0 ⚠ | 69,59 / 250,30 | 2 | 139,18 / 500,60 |
| 25 | 94,46 | 21,4 | 144,53-315,19 ⚠ | 298,55 | 85,7 | 94,46 / 298,55 | 2 | 188,92 / 597,10 |
| 50 | 114,50 | 23,1 | 176,14-389,94 ⚠ | 335,05 | 84,6 | 114,50 / 335,05 | 2 | 229,00 / 670,10 |
| 100 | 135,60 | 20,0 | 199,75-473,56 ⚠ | 371,72 | 73,3 | 135,60 / 371,72 | 2 | 271,20 / 743,44 |

¹ Con CN C3 / con CN 88.
- ⚠ = fuera del rango SCS-comparable.
- **La envolvente sale solo de los métodos que calcula el motor** (decisiones 32 y 46). La nube de terceros (PIOM, EAFIT, Fluvial, IT, POMCA) se usa solo en las columnas de contraste (percentil y rango, decisión 45) y nunca entra en el normativo.
- Hoy el motor calcula **una sola naturaleza** (hidrograma sintético SCS, `hidroflow_scs_cn`): la envolvente es la estimación central.
- Nivel I con una naturaleza → **×2** por la regla literal de la p. 3-75 («cuando esta envolvente no provenga de los resultados de un análisis de sensibilidad con varios métodos, de distinta naturaleza, se considera prudente la aplicación de un factor de seguridad de 2»). La sensibilidad ARC y D está registrada, pero no basta sin una segunda naturaleza.
- La salida (`diseno_normativo`) muestra `naturalezas_motor`, `nivel`, `factor`, `motivo_factor` y `cita`.
- El ×1 solo se gana con cálculo propio: hacen falta métodos de otra naturaleza en el motor (racional, regionalización) con fuentes gobernadas.

**Decisión 47.**
- **47a pasa** con tolerancia relativa 1e-9 (misma discretización; solo cambia el orden de las sumas). Es la verificación del motor.
- **47b, cerrada:** `cerrada_fuente_historica_no_disponible`.
  - La IDF San Cristóbal 2701046 (EEPPM 1990), citada en el PIOM p. 2-74, no tiene registro verificable disponible.
  - La prueba es no ejecutable por diseño: comprueba el estado, el motivo y la cita en el dato gobernado (`corrida_3.estado_47b`) y en la salida, y no reproduce nada.
  - Reproducir numéricamente el PIOM no es objetivo.
- **Como registro**, el modelo de la corrida 3 con forzante sustituto (no es reproducción) da Q100 = **361,49-418,15 m³/s** en las bandas, sin sedimentos; 473,56 queda por encima.
  - La tolerancia de discretización es **5,98 %**: la mayor diferencia de Q100 al pasar el Δt de cálculo de 0,2 a 1, 2, 5 y 10 min.
  - Esto no dice nada sobre el motor.
- **ARF de Chow, Maidment y Mays (1994):** *Hidrología aplicada*, p. 464, Fig. 14.1.3 (OMM 1983 / USWB TP-29 1958).
  - Copia de solo lectura en `NORMAS_CHOW_HIDROLOGIA_APLICADA` (SHA-256 `90a80b1a…d17389c9`, coincide con su manifiesto).
  - Lectura preliminar a 50,99 km²: 2 h ≈ 0,915-0,923 (1 h 88,6 %, 3 h 94,4 %).
  - Sirve **solo para la atribución**: interpolado linealmente en el barrido (0,90 → 319,74; 0,95 → 351,92), el caso base daría Q100 ≈ 329-335 m³/s.
  - Usarlo en el motor de diseño es una decisión futura, no de R4-C3-8.

**Atribución con forzante sustituto** (`R4_C3/salidas/c3_8/atribucion_piom_c3_8.json`; IDF EPM 2024 San Cristóbal, Chicago r = 0,5, ARF 1,0, Δt 0,2 min):

| Paso acumulado | Q100 (m³/s) | Δ | Δ % |
|---|---|---|---|
| Base: entradas del PIOM (CN vacíos 70, residual CN 89 / Ia 6,5 mm) | 384,96 | — | — |
| Ia fija 5-8 mm → 0,2·S | 259,83 | −125,13 | −32,5 |
| CN del PIOM → CN de C3 69,1476 | 264,52 | +4,69 | +1,8 |
| Semidistribuido con tránsito → cuenca única 50,99 km² (Tc Kirpich 83,68 min) | 199,25 | −65,27 | −24,7 |
| Área 50,99 → 50,6718 km² | 198,00 | −1,24 | −0,6 |
| Tc Kirpich → Tc del motor 96,30 min (provisional, decisión 42) | 178,55 | −19,45 | −9,8 |
| Chicago 2 h / 10 min → GT-AS-004 tabla 4 con D = Tc | 133,45 | −45,10 | −25,3 |

Individuales desde la base: Ia −32,5 %; CN −0,05 %; tormenta (misma D) −41,0 %; agregado (CN e Ia ponderados) −25,6 %; sin tránsito +11,8 %. Sensibilidades: ARF 0,80 → 258,21 y 1,00 → 384,96; r 0,3 → 339,02 y 0,6 → 410,25. El paso final (133,45) queda cerca del Q100 de diseño con el CN de C3 (135,60, §7.8; allí con Thiessen y Δt por convergencia).

**Lectura (sin adoptar conclusiones).** La diferencia entre HidroFlow y el PIOM no la explica el CN: los dos CN medios son parecidos (≈ 69 frente a 60-80 por subcuenca). La explican la pérdida inicial fija de 5-8 mm (frente a 0,2·S ≈ 23 mm), la tormenta de Chicago frente a la distribución GT-AS-004 y el modelo semidistribuido con subcuencas de Tc muy corto.

### 7.10 Resultado de R4-C3-9: condición (c), disponibilidad de datos SIATA y criterios de la decisión 44 (2026-12-09)

**Fuente consultada.** Repositorio de Datos SIATA (Dataverse, `datos.siata.gov.co`), por su API pública, el 2026-12-09: 497 conjuntos. Metadatos de red: `Estaciones_nivel.tab`, `Estaciones_pluviometro.tab`, `Estaciones_velocidad.tab` y los documentos *Generalidades* de nivel (P-GAA-SIATA-110 v01), pluviómetros y velocidad superficial (P-GAA-SIATA-109 v01). Los SHA-256, DOI y meses publicados por estación están en `R4_C3/salidas/c3_9/diagnostico_siata_c3_9.json`. **No se descargaron series de eventos** ni se escribió en `D:\HidroFlow`.

**Qué publica SIATA.**
- **Nivel:** cm, cada 1 min. Es un "dato procesado": la distancia del sensor al fondo menos la distancia del sensor a la lámina. Trae una columna de calidad (1 y 2 confiables; 151, 15xx, 251 y 25xx dudosos).
- **Velocidad superficial:** m/s, cada 1 min. Es un "dato crudo" de un sensor Doppler; 999 = faltante. Solo hay sensor en algunas estaciones de nivel.
- **Lluvia:** mm, cada 1 min desde 2012 (cada 5 min en 2010-2012), con dos pluviómetros por punto.
- **No hay caudal, curva nivel-caudal, aforos ni secciones.** Buscar "caudal", "curva", "aforo", "sección", "batimetría", "topografía", "transversal" y "calibración" en conjuntos y archivos da 0 resultados.
- **Radar:** no se puede descargar del repositorio. "radar" solo devuelve las estaciones instaladas en el cerro del radar.
- **Rezago:** los datos llegan hasta dos meses antes del mes actual; el último mes publicado es 2026-06.

**Área drenada en cada estación** (diagnóstico, no es un dato gobernado):
- **Método:** D8 sobre Copernicus GLO-30 reproyectado a EPSG:32618 a 30 m. Se toma la celda de mayor acumulación a ≤ 60 m de la estación.
- **Control:** en el punto de cierre el método da 50,68 / 5,02 / 35,04 km², frente a 50,67 / 5,02 / 35,12 km² de C3.

**Disponibilidad por cuenca.** Estaciones de nivel con ≥ 60 % del área de la cuenca. Todas registran cada 1 min, y en ninguna hay caudal, curva ni sección documentada.

| Cuenca (A, Tc) | Estación de nivel | Área drenada (km², % de la cuenca) | Registro publicado | Velocidad superficial | Lluvia (≤ 1 min) |
|---|---|---|---|---|---|
| La Iguana (50,67 km², 96,3 min) | **754** Los Colores, dentro | 50,35 (99 %) | 2024-12 → 2026-06 (19 meses) | no | 9 pluviómetros dentro (10, 11, 20 y 21 desde 2014; 456 desde 2020; 612, 765, 767 y 798 desde 2022-2025) y 60 Torre SIATA a 147 m |
| | **238** El Pesebre, dentro | 42,15 (83 %) | 2017-09 → 2026-06 (106 meses) | 2019-10 → 2026-03 (78 meses) | |
| | **479** San Cristóbal, dentro | 30,24 (60 %) | 2020-12 → 2026-06 (67 meses) | 2026-03 → (4 meses) | |
| | **723** Av. Regional, aguas abajo | 51,15 (101 %) | solo 2024-07 (1 mes) | no | |
| V1 (5,02 km², 40,6 min) | **333** Vizcaya, dentro | 4,90 (98 %) | 2018-09 → 2026-06 (94 meses) | no | 189 La Sanín dentro (desde 2018-08); 41 Comisaría El Poblado a 130 m (desde 2011) |
| | **101** Parque Lineal, aguas abajo | 7,18 (143 %) | 2013-12 → 2026-06 (151 meses) | no | |
| V2 (35,12 km², 79,0 min) | **859** La Estrechura, dentro | 32,85 (94 %) | 2026-01 → 2026-06 (6 meses) | no | 13 pluviómetros dentro (5, 26 y 44 desde 2013; 289 desde 2018; 551 desde 2021; el resto desde 2022-2026) |
| | **858** La Paz, dentro | 31,78 (91 %) | 2026-01 → 2026-06 (6 meses) | no | |
| | **804** Las Estancias, dentro | 25,77 (73 %) | 2025-04 → 2026-06 (15 meses) | no | |
| | **402** 8 de Marzo, dentro | 23,39 (67 %) | 2019-10 → 2026-06 (81 meses) | 2020-05 → 2026-06 (74 meses) | |
| | **182** Caicedo, aguas abajo | 37,48 (107 %) | 2016-11 → 2026-06 (116 meses) | 2024-02 → 2026-06 (29 meses) | |

**¿Hay una sección para construir una curva con Manning con fuente gobernada?** No en disco.
- **PIOM La Iguaná (2001), parte 2, tabla 2.23:** se levantaron 62 secciones en La Iguaná y 179 en sus afluentes para HEC-RAS. La geometría quedó en los anexos (memorias y archivos `.gis`), que no están en disco. El informe solo trae figuras de las abscisas k0+000 a k0+400, cerca de la desembocadura.
- **Por qué esas secciones no sirven:** ninguna coincide con una estación SIATA, y son de 2001, 16 años antes de la estación más antigua (238, 2017).
- **V1 y V2:** no hay ninguna sección documentada.

**Veredicto: la validación no es posible hoy en ninguna de las tres cuencas.** Sería posible con una curva construida si se consigue lo que falta:
- **La Iguana:** la mejor estación es la **754** (99 % del área), con 19 meses de registro. Falta la sección levantada en el sitio (o la curva de SIATA) y suficientes eventos.
  - Alternativa: la **238**. Tiene 9 años de registro y velocidad superficial, que permite contrastar la curva por velocidad-área. Drena solo el 83 % del área, así que habría que delimitar la cuenca en la estación (otro `cuenca_sha256`).
- **V1:** es la mejor candidata. La **333** drena el 98 % del área, tiene 7,8 años de registro y un pluviómetro dentro de la cuenca. Falta la sección o la curva.
- **V2:** las estaciones de cierre (859 y 858, 91-94 %) tienen solo 6 meses de registro. La **182** (107 %, aguas abajo) tiene 9,6 años, con velocidad desde 2024. Falta la sección o la curva.
- **Qué pedir a SIATA** (`solicitud.datos@siata.gov.co`): curvas nivel-caudal, aforos y secciones de las estaciones 754, 238, 333, 859 y 182.

Como el veredicto no lo permite, **no se creó la estructura de eventos ni se descargaron series** (punto 2 de la unidad).

**Criterios de aceptación de (c) (decisión 44), versionados en `HF_CN_CONDICIONES_D31.json` v2.1.** El archivo guarda solo criterios; el estado lo calculan `hf_geo.condiciones_d31.evaluar_c` y `proxy/cn_origen.cjs` (`evaluarC`), con el mismo cálculo. Hay una prueba de paridad Python-JS.
- **Eventos independientes:** al menos 5 por cuenca. En orden de inicio, un evento cuenta si empieza al menos **2·Tc** después del fin del último evento contado. Tc es la D de diseño de la evidencia de (b). La alternativa es el **retorno a flujo base**, que se comprueba con los caudales del evento (`q_inicio ≤ q_base_previo`).
- **Al menos 2 eventos con Qp observado ≥ Q2,33 de diseño** (ARC II, de la evidencia de (b)).
- **Simulación de cada evento:** con el motor, con la **lluvia observada** y la **ARC antecedente calculada**. Se registra el archivo de salida y su SHA-256.
- **Métrica:** eᵢ = (Qsim − Qobs)/Qobs.
- **Sesgo:** |ē| ≤ 25 %, **y** el IC del 90 % de ē debe contener 0.
- **Fracción de eventos:** al menos 2/3 de los eventos con |eᵢ| ≤ 30 %.
- **Incertidumbre de la curva nivel-caudal.** Cada evento trae la banda del 90 % del pico (`qp_observado_min/max_milesimas_m3s`):
  - Un evento cumple el umbral del 30 % solo si lo cumple en los dos extremos de la banda.
  - El IC del sesgo es ē ± √[(t·s/√n)² + ū²]: t de Student con n − 1 grados de libertad (tabla gobernada hasta 30 gl; Cornish-Fisher después) y ū el semiancho medio de la banda. Es una incertidumbre sistemática: la curva es la misma en todos los eventos y no se reduce con n.
- **Hoy:** (c) queda "pendiente: sin eventos registrados" en las tres cuencas. Un evento sin banda, sin simulación o con ARC supuesta deja (c) pendiente y el motivo lo nombra. `HF_EVENTOS_QP_OBSERVADOS.json` no cambia (v1.0); los campos que pide la decisión 44 están en `criterios_aceptacion.campos_evento`.

**Fuente IDEAM 2024 (registro menor).** `HF_FUENTES_CN.json` v1.4 (`sha256_contenido f761e520…efd57ca`):
- `cobertura_ideam_clc_2024` (UUID `65d97271-149f-4b75-a5d0-34f86cb7518a`) pasa a **`solicitada`**, con el radicado IDEAM **20269910199724** del 2026-12-09.
- El PIN de consulta no se registra: el validador rechaza campos de credenciales en `solicitud`.
- La admisibilidad no cambia (falta el documento fuente, el CRS y el SHA-256 de los archivos), así que (a) sigue pendiente.

### 7.11 Resultado de R4-TC-1: Tc contrastado con el retardo observado lluvia → nivel (decisión 42, 2026-12-11)

**Qué se hizo.** Sin caudal ni curva nivel-caudal (§7.10), el Tc del motor se contrasta con el **retardo observado** tL entre el centroide del núcleo de la lluvia areal y el pico de nivel en 4 estaciones SIATA, con tL = 0,6·Tc (supuesto S4, NEH-630). Reproducción y archivos: `docs/hidrologia/R4_TC/README.md`.

**Criterios** (`07_TOOLBOX/datos_gobernados/HF_TC_RETARDO_CRITERIOS.json`):
- **v1.0** fijada el 2026-12-10T04:00:51Z, antes de descargar series (`sha256_contenido 3d2fd1cb…6d08`, copia en `R4_TC/salidas/historia_v1_0/`).
- **v1.1 vigente** (`sha256_contenido 0ff2cfae1c75c1d1a86c26f791e3442140ebfd08c5560d56ef656a0d2b27becc`). Aclara tres ambigüedades **sin cambiar umbrales** (lo comprueba `test_v1_1_solo_aclara_respecto_de_v1_0`):
  1. **Núcleo por masa continua:** w(i) = max(0; min(A(i); 0,9·P) − max(A(i−1); 0,1·P)); el centroide es la media de `fecha_hora` ponderada por w.
  2. **Lista cerrada de estados de la regla común:** `regla_comun_encontrada`, `sin_regla_comun_incompatible`, `insuficiente`. Los calcula el motor.
  3. **Serie del pico** (`respuesta.serie_del_pico`, 2026-12-11): pico, tiempo del pico, subida y conteo de máximos se miden sobre la serie **suavizada con mediana móvil centrada (no causal) de 5 min** (t−2..t+2, con ≥ 3 válidos). Subida = pico suavizado − línea base (mediana del nivel crudo en los 30 min previos). Transcribe lo que ya hacía el código: la reconstrucción sale idéntica en tL, n, medianas e IC 90 %. La prueba `test_ventana_de_suavizado_texto_igual_al_codigo` comprueba que el texto y el código usan la misma ventana.
- **Supuestos:** S1 nivel-caudal monótona; S2 sin remanso ni histéresis; S3 `fecha_hora` = fin del minuto; S4 tL = 0,6·Tc; S5 sesgo por usar la lluvia total.

**Datos.** `D:\HidroFlow\01_DEM_HIDRO\SIATA_EVENTOS\` (excepción autorizada, ignorada por git): 1 969 archivos (2,8 GB), 0 errores, cada uno contra el MD5 del Dataverse; un `MANIFIESTO_SHA256.csv` por carpeta. Cuencas de estación con `hf_geo.cli delimitar` (`R4_TC/salidas/cuencas/`).

**Eventos** (`HF_EVENTOS_RETARDO_TC.json` v1.1, `sha256_contenido c764de5a2eace656aed4f9179b21a13293c619186efdd1a79f51687005cf65cf`):

| Estación (cuenca de diseño) | Área (km²) | Pluviómetros | Tc promedio del motor (min) | n · mediana tL · IC 90 % (min) | Compatibles |
|---|---|---|---|---|---|
| 333 (V1) | 4,91 | 1 | 38,65 | 183 · 22,30 · [19,80; 24,70] | Promedio (k = 0,962). **No admisible: 1 pluviómetro** |
| 238 (La Iguana) | 42,15 | 8 | 79,89 | 197 · 82,40 · [75,90; 88,10] | ninguno (promedio k = 1,719 [1,584; 1,837]) |
| 754 (La Iguana) | 50,36 | 9 | 93,92 | 21 · 74,50 · [49,50; 95,80] | Giandotti, Johnstone y Cross, Promedio |
| 182 (V2) | 37,56 | 17 | 84,17 | 160 · 23,95 · [20,70; 27,80] | Bransby-Williams, Pérez-Monteagudo (promedio k = 0,474) |

En 182 hay un evento (2020-10-23 22:15) con tL = +0,037 min, que se guarda como 0 décimas: los criterios solo rechazan tL ≤ 0 sin redondear.

**Compatibilidad calculada por el motor** (`proxy/tc_retardo.cjs evaluar` → `R4_TC/salidas/compatibilidad_tc1.json`, con paridad Python-JS): La Iguana sin candidatos compatibles (238 no tiene ninguno); V2 con Bransby-Williams y Pérez-Monteagudo; V1 no admisible. **Regla común: `sin_regla_comun_incompatible`** (2 cuencas admisibles, intersección de k vacía en los 8 candidatos). Comparada con la v1.0 no cambia ninguna conclusión (`comparacion_v1_0_v1_1.json`). El promedio de la decisión 42 queda por encima del retardo observado en La Iguana-238 (k ≈ 1,7) y por debajo en V2 (k ≈ 0,47): ningún coeficiente único lo corrige. Nadie declara ganador: la adopción es del responsable.

**Supuesto S2 (remanso e histéresis).**
- **Receptor** (`remanso_tc1.json`): hasta el cauce receptor hay 85,6 m en 2 236 m (333), 112,7 m en 4 434 m (238), 26,8 m en 1 731 m (754) y 60,9 m en 3 512 m (182). Un remanso desde el río Medellín es poco plausible.
- **Histéresis, cota de Jones** (`histeresis_tc1.json`; Q = Qn(h)·√(1 + ḣ/(S0·c)), Qn ∝ h^(5/3), c = 1 m/s, conservador): Δ = t_pico_nivel − t_pico_Q tiene **mediana 0 min en las 4 estaciones** (p95: 0 / 1 / 0 / 2 min en 333 / 238 / 754 / 182). La corrección máxima de Q, en mediana, es 0,7 % / 0,8 % / 4,2 % / 3,3 %. Máximo de Δ: 4 / 3 / 1 / **29** min; el de 29 min en 182 es un evento aislado y no mueve la mediana. La histéresis no cambia el resultado.
- **Estructuras locales** (coberturas, vertederos, puentes): **`pendiente_sin_fuente`**. Overpass (OSM) falló en los dos servidores y no se reintentó. Fuente alternativa: ficha de sitio de SIATA (`solicitud.datos@siata.gov.co`) de 333, 238, 754 y 182; en 182 (tramo urbano) es lo más urgente.

**Pruebas.** `hf_geo/tests/test_retardo_tc.py` (25) y `proxy/tests/tc_retardo_tc_1.test.cjs` (9, paridad incluida). Esperados calculados a mano desde la definición sellada.

### 7.12 Resultado de R4-PR-1: el motor recibe el propósito de la obra (2026-12-11)

**Qué se hizo.** El motor tiene un argumento nuevo, `--proposito`, con la lista cerrada del dato gobernado `HF_MARCO_NORMATIVO_PROPOSITO` v1.0 (R4-NM-2): `ocupacion_cauce_natural`, `acotamiento_ronda_hidrica` y `alcantarillado_pluvial_epm`. Con él, `ContratoCuenca.json` lleva un bloque `marco_normativo` (`proxy/marco_normativo.cjs`). **Sin `--proposito` la salida es idéntica byte a byte**: el marco ni se lee. Detalle de archivos y verificación: `R4_C3/TRASPASO_PR_1.md`.

**Decisiones aplicadas (D1-D5):**
- **D1, Tr 15.** La IDF gobernada (`HF_IDF_RED_EPM_2024`) está **tabulada por Tr**: k-n-c para 2,33, 5, 10, 25, 50 y 100 años, y la ecuación `i = k/(c + d)^n` no incluye T. Por eso la intensidad de Tr 15 se interpola linealmente en la variable reducida de Gumbel, y = −ln(−ln(1 − 1/T)), entre Tr 10 y Tr 25, estación por estación, y el caudal se marca `"interpolado_idf"`. La interpolación log-log que ya tenía `idfI` para Tr fuera de tabla no cambia.
- **D2, bloque `marco_normativo`.** Incluye:
  - Tr exigidos, permitidos e informados, cada uno con su cita (regla, documento, numeral, página);
  - los caudales de esos Tr (15 y 100) con ARC II;
  - `tr_diseno_por_caso`, con `"no_establecido_en_fuentes"` donde las fuentes no dan un Tr (captaciones y presas, obras de protección, ocupación que no afecta la ronda, AR-T3). En esos casos se reportan Q15 y Q100 con la nota de que la elección es de la autoridad;
  - `reglas_motor`: `no_cumple_motor` con su razón (AR-C1 calibración, AR-I1 e AR-I3 series de 15 años o más, AR-F1 varias distribuciones con bondad de ajuste, AR-I2, AR-M5, AR-T3 y, por remisión, OC-08, OC-09, OC-11 y OC-12), y `fuera_de_alcance_motor` para la hidráulica (AR-H1, H2, H4, H5 y OC-13).
- **D3, ARC III.** El diseño sigue con ARC II. Para ocupación y ronda se agrega `sensibilidad_arc_iii` (regla AR-M3; en ocupación, por la remisión de OC-08) con `reemplaza_caudal_de_diseno: false` y la nota de que ARC III con la lluvia de Tr años corresponde a un período de retorno del caudal mayor que Tr.
- **D4, norma EPM.** Con `alcantarillado_pluvial_epm`, A ≥ 80 ha da `fuera_de_dominio_norma_epm` (R04: Racional con A < 80 ha) y A < 80 ha da `metodo_racional_no_implementado`. No se calculan caudales.
- **D5, paridad.** No aplica: la IDF y los hidrogramas solo se calculan en JS. `hf_geo` (Python) lee las salidas del motor, pero no evalúa la IDF.

**La Iguaná** (CN 79,07 manual, %imp 0, SAN CRISTOBAL, D = Tc = 96,298 min):

| Tr | IDF | i (mm/h) | P (mm) | Qp ARC II, diseño (m³/s) | Qp ARC III, sensibilidad (m³/s) |
|---|---|---|---|---|---|
| 10 | tabulada | 36,0906 | — | 136,62 | — |
| 15 | `interpolado_idf` (Gumbel 10-25) | 38,0742 | 61,11 | **151,97** | 291,03 (CN 91) |
| 25 | tabulada | 40,5327 | — | 171,61 | — |
| 100 | tabulada | — | 75,57 | **226,92** | 391,33 (CN 91) |

- La cuenca (5 067 ha) queda `fuera_de_dominio_norma_epm`.
- **ARC III casi duplica el caudal** (×1,92 en Tr 15 y ×1,72 en Tr 100). El «escenario promedio más desfavorable» de AR-M3 pesa mucho y su lectura queda para decisión de ingeniería (MARCO_POR_PROPOSITO.md §5, punto 4).

**Pruebas.** `proxy/tests/marco_normativo_pr_1.test.cjs` (13). Cubren:
- Tr 15 calculado a mano para SAN CRISTOBAL;
- las tres variantes y la corrida sin propósito, comparada byte a byte;
- propósito inválido → código 2;
- ARC III sin cambio del Q de diseño;
- borde EPM a 79,99 ha y a 80 ha;
- dato gobernado alterado → error (código 1).

---

## 8. Propuesta de unidades C3

Fuentes según las decisiones de §4.0:
- **Cobertura:** AMVA 2022-2023 (principal, admisibilidad pendiente del documento AMVA). **Respaldo: IDEAM Cobertura de la Tierra 2024 1:100.000 (decisión 19)** (misma leyenda y mapeo). Contraste: Esri 2024. Histórica: `coberturas96`.
- **Suelos (cerrado en C3-0b):**
  - **Principal: POMCA Aburrá, capa `Suelo`, 1:25.000 (Corantioquia, 2017).** Su `CL_HIDROL` no se usa.
  - Respaldo: IGAC 1:100.000, solo con la descarga oficial.
  - Contraste: HYSOGs250m (pendiente).
  - Regla HSG de §4.2.2 (**NRCS NEH-630 cap. 7**).

Regla común de R4: una unidad, un commit. Caso de control: La Iguana con `--cn 88 --amc II --impermeable 15` explícitos; los Q siguen iguales mientras la unidad no declare un cambio.

| Unidad | Alcance | Criterio de aceptación |
|---|---|---|
| **C3-0b** Diagnóstico de suelos con datos en el disco (sin código) — **CERRADA (§4.2)** | Inspeccionar las copias del usuario en `D:\HidroFlow\01_DEM_HIDRO\SUELOS_*` (verificar su manifiesto SHA-256). POMCA `Suelo`: CRS, escala, campos (textura, drenaje, profundidad, ¿HSG?), extensión frente al dominio IDF, metadatos `Suelo.pdf` / `_13_SUELOS.pdf`. Lo mismo para IGAC `ANTIOQUIA_SUELOS_VF`. Prueba de HYSOGs250m si ya está descargada | §4.2 de este documento cerrado, con la fuente elegida (POMCA o IGAC) y su admisibilidad. Atributos disponibles para la regla NEH-630 identificados por campo. Cobertura del dominio IDF en %. Sin commit de código |
| **C3-1** Admisibilidad de fuentes y corrección del catálogo TR-55 (datos + documento, sin motor) — **IMPLEMENTADA (2026-12-06):** `07_TOOLBOX/datos_gobernados/HF_CN_CATALOGO_TR55.json` (catálogo, con las decisiones 12 y 15-18), `HF_FUENTES_CN.json` (manifiesto), `hf_geo/catalogo_cn.py` (carga, validación y búsqueda con error ante lo no mapeado) y `hf_geo/tests/test_catalogo_cn.py`. El motor sigue con `--cn 88` (C3-5) | (a) Manifiesto versionado (`datos_gobernados/HF_FUENTES_CN.json`) con, para cada fuente: entidad responsable, documento fuente (SHA-256), escala o resolución, año, CRS y SHA-256 de cada archivo. Mismo esquema de admisibilidad que la red IDF (C2). (b) **Corrección de la fila de cultivos del catálogo** (§2.4): los valores 62/71/78/81 son los de *contoured & terraced, good* y están etiquetados como "hilera recta, buena". Se re-etiquetan, y la fila de hilera recta toma 67/78/85/89 (TR-55 Tabla 2-2b); hidrología decide cuál se aplica a cada clase. Agua = 98 (no 100, fuera de `CN_MAX`). (c) **Filas añadidas por la decisión 12 (§7.1), con su fuente citada:** industrial 72 % imp. 81/88/91/93 y comercial 85 % imp. 89/92/94/95 (TR-55 tabla 2-2a); calles pavimentadas con bordillo y alcantarillado 98 (tabla 2-2a); pastos condición regular 49/69/79/84 (tabla 2-2c); afloramiento rocoso 98, marcado `supuesto: true` y con sensibilidad = suelo desnudo | Cobertura AMVA o **CLC 2024** (decisión 19) (si el documento AMVA no aparece) y la fuente de suelo de C3-0b con todos los campos llenos y SHA verificables. Una fuente sin entidad o sin documento queda `admisible: false` y el validador la rechaza (prueba). `coberturas96` registrada como `historica` y Esri 2024 como `contraste`. La tabla corregida cita tabla, fila y condición de TR-55 (1986) para cada valor. Las filas de la decisión 12 están en el catálogo con su cita; el afloramiento rocoso lleva `supuesto: true` |
| **C3-2** Tabla CORINE N3 → TR-55 — **IMPLEMENTADA (2026-12-06):** `07_TOOLBOX/datos_gobernados/HF_CN_MAPEO_CORINE_N3.json` (v1.1: 33 códigos nivel 3, que son las 33 clases AMVA del dominio más `2.2.4` Cultivos agroforestales, con la decisión de cada asignación y el SHA del catálogo C3-1 v1.1; decisiones 20-21), `hf_geo/mapeo_corine_n3.py` (lectores AMVA y CLC 2024, error ante lo no mapeado) y `hf_geo/tests/test_mapeo_corine_n3.py`. Reproduce la envolvente de §4.2.4. Decisión 19 en `HF_FUENTES_CN` v1.1. El motor sigue con `--cn 88` (C3-5). Ver §7.3 | Tabla versionada que asigna **cada** clase CORINE N3 a una fila exacta de TR-55 del catálogo corregido en C3-1 (tabla, fila, condición y % impermeable implícito). Vale igual para la capa AMVA y para CLC 2024 (misma leyenda). Zonas verdes, recreativas y minería **no** son "Urbano". Tejido urbano continuo y discontinuo van a filas distintas. Sustituye la reclasificación por subcadena de `mod_12`. **Mapeo de la decisión 12** (§4.2.4): zonas industriales o comerciales → industrial 72 %; red vial → 98; afloramientos rocosos → 98 (supuesto); pastos enmalezados → pastos regular; mosaicos → partes iguales de los componentes nombrados, con sensibilidad 70/30 en ambos sentidos. **Decisiones 16-18:** "espacios naturales" → matorral buena; mosaicos de tres componentes → ⅓ cada uno (sensibilidad 70 % al primero y al último); zonas industriales o comerciales → industrial 72 % (comercial 85 % como sensibilidad). Todo ya está en las `equivalencias` del catálogo de C3-1 | Las 33 clases N3 del dominio (y las de CLC 2024 que toquen el dominio) tienen fila. Una clase no mapeada → **error** (sin `"Desconocido"`, sin respaldo a "Cultivos"). Cada valor se puede verificar contra TR-55 (1986) |
| **C3-3** HSG desde POMCA `Suelo` 1:25.000 (regla NEH-630 cap. 7; respaldo IGAC 1:100.000 oficial) — **IMPLEMENTADA (2026-12-07) para cuencas dentro del POMCA:** `07_TOOLBOX/datos_gobernados/HF_HSG_UCS.json`, `hf_geo/hsg_ucs.py`, `hf_geo/producir_hsg.py` y `hf_geo/tests/test_producir_hsg.py`. Reproducía §4.2.4 (68,82 / 61,75 / 66,56, provisional). **C3-3c (decisiones 22-25):** `HF_HSG_UCS` v1.1 con las 15 unidades del POMCA; CN 68,82 / 67,39 / 68,11. **C3-3d (decisiones 26-30):** `HF_HSG_UCS` v1.3 con la regla 7d de evidencia mixta (con al menos un perfil de subida) y la precedencia de los perfiles; CN vigente **69,15 / 67,39 / 68,11** (provisional). IGAC oficial y V3 pendientes. El motor sigue con `--cn 88` (C3-5). Ver §7.4 | Productor (`hf_geo/producir_hsg`, nuevo en esta rama; sustituye al script SoilGrids de §2.2). (a) **Tabla versionada UCS → HSG** (`datos_gobernados/HF_HSG_UCS.json`). Cada UCS lleva su grupo, la regla aplicada de §4.2.2 (n.º 1-8), los atributos usados (taxonomía, profundidad, drenaje, textura, citados del campo de origen) y la marca `dudoso` con el grupo alternativo. Los duales A/D, B/D y C/D → D (suelo no drenado). ZU → D con la decisión registrada. (b) **El campo `CL_HIDROL` del POMCA no se lee.** (c) Salida espacial: polígonos con HSG recortados a la cuenca y SHA de la capa fuente. No es una distribución global. (d) Solo con una fuente admisible del manifiesto de C3-1: IGAC solo con la descarga oficial. (e) **Decisiones de §7.1 (1-14):** duales → D; ZU → D (C como sensibilidad); Andisoles de ceniza con texturas medias → B; Andisoles sin textura (`AKB`, `MQA`) → B (C como sensibilidad); `MQB` → B (C como sensibilidad); `MQD`, `MQE`, `ZL`, `YA` → C salvo evidencia de perfiles (regla 7b); textura fina óxica o ándica (`YA`, `NQ`) → C (D como sensibilidad); el aluminio no es capa restrictiva; `CL_HIDROL` no se lee. **Todo caso dudoso reporta sensibilidad B y D.** (e2) **Asociaciones:** distribución de grupos de suelo por UCS con los componentes ponderados por `PORCENTAJE`. Sin porcentajes (POMCA) → componente dominante y **advertencia en la salida**. (e3) **Alcance (decisiones 5 y 14):** dentro del POMCA, siempre POMCA. Fuera del POMCA, IGAC solo con la descarga oficial y su documento en disco, con la etiqueta `fuente: "secundaria 1:100.000"`. Mientras tanto, **error**. (f) **Admisibilidad combinada (decisión 7):** el `cn.json` que se derive lleva `estado: provisional` mientras no haya en disco documento de fuente de AMVA 2022-2023 o de IDEAM Cobertura de la Tierra 2024. Pasa a `admisible` solo con ese documento registrado en el manifiesto de C3-1 | Cada UCS que toca La Iguana, V1, V2 y V3 tiene HSG, regla y atributos en la tabla. **La Iguana, V1 y V2 reproducen la distribución de §4.2.4** (POMCA: B 90,0 / 83,0 / 86,9 %; ±0,1 %; desde C3-3c, decisión 22: B 90,0 / 45,4 / 75,5 %; desde C3-3d, decisión 27: B 86,6 / 45,4 / 75,5 %). Con la cobertura AMVA y el mapeo N3 de C3-2 reproducen el CN **68,82 / 61,75 / 66,56** (±0,05; desde C3-3c: 68,82 / 67,39 / 68,11; desde C3-3d: **69,15 / 67,39 / 68,11**), sin mezcla con 98. Se reportan las sensibilidades de §4.2.4: ZU = C, `MQB` = C, `AKB`/`MQA` = C, `YA`/`NQ` = D, dudosos todo B / C / D, mosaicos 70/30 y afloramientos. Una UCS IGAC con `PORCENTAJE` que no cuadra → componente dominante y advertencia (prueba). Cuenca fuera del POMCA sin IGAC oficial → error (prueba). Con IGAC oficial → salida marcada "fuente secundaria 1:100.000" (prueba con fixture). Cuenca fuera del POMCA → **error que lo dice** (prueba). Salida con `estado: provisional` mientras falte el documento de cobertura (prueba). UCS sin HSG en la tabla → **error que nombra la unidad** (prueba con una UCS inventada). Polígono con `SIMB_U_CAR = ZU` y atributos de suelo → error. Cuenca con menos del 99 % cubierto por la fuente de suelo → error que lo dice. **Criterios adicionales (decisión 8):** (a) contraste con HYSOGs250m **cuando esté en disco**: % de área concordante por cuenca y discrepancias de más de un grupo, listadas (mientras no esté, se registra como pendiente); (b) contraste con los CN del componente de hidrología del POMCA Aburrá **si el documento existe**: se registran la ruta y los valores, sin inventar (si no aparece, se registra "documento no encontrado"); (c) la sensibilidad de Qp a ARC I/II/III se reporta en **C4**, con ARC II como valor de diseño; (d) **contraste con el campo `CN` del producto SIATA-AMVA** (`Coberturas_con_suelos` / `Calculo_CN`, linaje de §4.0): se registran sus valores por cuenca (CN ponderado por área, La Iguana, V1, V2 y V3) **sin adoptarlos**. En la capa `Coberturas_2022_2023` actual ese campo fue borrado: el contraste se hace con la capa que lo conserve, cuando SIATA-AMVA la entregue; si no aparece, se registra "capa con CN no disponible" |
| **C3-4** Productor de CN espacial — **IMPLEMENTADA (2026-12-07, `be03119`):** `07_TOOLBOX/hf_geo/producir_cn.py` (`cn.json` con CN AMC II, estado, SHA-256 de `hsg_cn.json` y de las tablas, áreas, `pct_impermeable_derivado` informativo, sensibilidades y descomposición frente a 79,07 con `--historico`) y `hf_geo/tests/test_producir_cn.py`. Cumple: SHA de `cn.json` estable en dos corridas; Σ áreas −0,143 % en La Iguana; cuenca fuera de la cobertura → error que nombra la capa (prueba); delta frente a 79,07 por componente (§7.7). Ver §7.7 | `hf_geo/producir_cn` (nuevo en esta rama): intersección **cobertura × suelo** → CNᵢ por polígono → CN = Σ Aᵢ·CNᵢ / A en AMC II. Salida `cn.json` con unidades, fuentes, SHA, área cubierta y `pct_impermeable_derivado` (**solo informativo**). Si la cobertura o el suelo cubren menos del 99 % de la cuenca → error | La Iguana, V1 y V2 reproducibles (SHA de `cn.json` estable en dos corridas). Σ áreas = área de la cuenca ±0,5 %. Una cuenca fuera de la capa AMVA → error que lo dice. Delta frente a 79,07 explicado por componente (cobertura, HSG, tabla) |
| **C3-5** CN en el motor, sin valor por defecto — **IMPLEMENTADA (2026-12-07, `be03119`; trazabilidad del CN manual corregida en C3-6):** `hidroflow_cli.py` (`--cn-c3`, `--aceptar-cn-provisional`; `hf_geo/tests/test_cli_cn.py`), `proxy/cn_origen.cjs`, `proxy/hf_hydro_cli.cjs` (`--cn-json`), `proxy/express-server.js` (`cnC3`, `aceptarCnProvisional` → 400), `src/services/hidroEngine.js` (`calcCNdinamico` sin mezcla para `ORIGEN_CN_C3`) y `proxy/tests/cn_c3.test.cjs`. Cumple: sin CN → error que nombra las dos opciones (código 2 / HTTP 400); `--impermeable` con CN de C3 → error; CN de C3 provisional sin aceptación → error que dice por qué; con CN de C3 `cnEfectivo` = CN (mezcla 0); `cn_origen.json` registra origen, estado, SHA-256 y fuente de suelo; La Iguana con `--cn 88 --impermeable 15`: Q iguales (huella de `ContratoCuenca` cambia solo en C3-6, por la trazabilidad). Ver §7.7 | `hidroflow_cli.py:503-505`, `hf_hydro_cli.cjs:200-202`, `express-server.js:489-491`: sin valores por defecto 88/15. El CN viene de `cn.json`; `--cn` es una **imposición** registrada (`cn.fuente: usuario` frente a `coberturas_hsg`). **Regla de doble conteo (§6): cuando el CN proviene de C3, el % impermeable ya está en las filas urbanas de TR-55 y `calcCNdinamico` no vuelve a mezclar con CN 98** (fracción impermeable de la mezcla = 0; el % derivado solo se informa en `cn.json`). `--impermeable` solo se acepta junto con `--cn` impuesto; con CN de C3 → **error**. AMC II por defecto declarado en la salida; I y III solo explícitos. Corrige los textos de `hf_hydro_cli.cjs:524`, `:731`. **Admisibilidad combinada (decisión 7 de §7.1):** un `cn.json` con `estado: provisional` (sin documento de fuente de AMVA 2022-2023 o de IDEAM Cobertura de la Tierra 2024 en disco) **no se usa por defecto**. Solo entra si el usuario lo pide de forma explícita, queda registrado como provisional en la salida y la trazabilidad, y sin él la corrida exige `--cn` impuesto. **Fuente de suelo (decisiones 5 y 14):** la salida del motor propaga `suelo.fuente` (POMCA 1:25.000 o "fuente secundaria 1:100.000"), las advertencias de componente dominante de C3-3 y las sensibilidades. Cuenca fuera del POMCA sin IGAC oficial → error, igual que fuera del dominio IDF | Corrida sin `cn.json` y sin `--cn` → error que nombra lo que falta. La Iguana con `--cn 88 --impermeable 15`: Q iguales a la línea base (el hash cambia solo por los campos nuevos declarados). Con `cn.json`: `cnEfectivo = CN` (mezcla 0). `--impermeable` con `cn.json` → error. Un `cn.json` provisional **no se toma por defecto**: corrida sin `--cn` y sin aceptación explícita → error que dice que el CN es provisional y por qué (prueba). La trazabilidad dice la fuente de suelo y, si es la secundaria, la marca "fuente secundaria 1:100.000" (prueba) |
| **C3-6** Validación y deltas — **PARCIAL (2026-12-07):** La Iguana con el CN de C3 aceptado, tabla Q CN 88 → C3 y descomposición frente a 79,07 (§7.7); trazabilidad del CN manual sin el texto falso del catálogo; decisión 31 registrada e implementada (`HF_CN_CONDICIONES_D31.json`, estado de `cn.json` con las cuatro condiciones, verificación en el motor). **Pendiente:** V1-V3 con el motor y las condiciones (b)-(d) de la decisión 31. **C3-7 (2026-12-07):** La Iguana, V1 y V2 corridas con métodos de diseño; (b)-(d) calculadas con evidencia (decisión 32, §7.8); queda V3 | Corridas de La Iguana y V1-V3 con C3-4/C3-5. Tabla Q antes/después atribuida a C3 (y separada de C4) | Delta por cuenca y por Tr, versionado en `docs/hidrologia/`. Sin el texto "88" en la trazabilidad. Pendiente de cotejo con caudales observados o estudios existentes (como en los criterios R4) |

**Orden:** C3-0b → C3-1 → C3-2 → C3-3 → C3-4 → C3-5 → C3-6.
- La parte de cobertura de C3-1 (b) y C3-2 pueden empezar ya.
- C3-0b está cerrada (§4.2), así que C3-3 está **desbloqueada** para cuencas dentro del POMCA.
- Las decisiones 1-21 de §7.1 están **DECIDIDAS** (2026-12-06), las 22-25 el 2026-12-07 (aplicadas en C3-3c) y las 26-30 el 2026-12-07 (aplicadas en C3-3d). La 31 (2026-12-07, C3-6) fija las condiciones para que el CN de C3 deje de ser provisional. Las 5 asignaciones por extensión de C3-2 quedaron resueltas por las decisiones 20 y 21 (§7.3). Los 4 supuestos de §7.2 quedaron resueltos por las decisiones 15-18 y se versionan en el catálogo de C3-1 como decisiones, no como supuestos. Quedan dos filas con `supuesto: true`: el afloramiento rocoso (decisión 12, sensibilidad = suelo desnudo) y el agua (98 asimilado a superficie impermeable, TR-55 tabla 2-2a; sin sensibilidad posible por encima de CN_MAX, con `justificacion_sin_sensibilidad`; revisión de Ingeniería BIAR de C3-1).
- El CN de C3 es **provisional** hasta que se cumplan las cuatro condiciones de la decisión 31 (la (a) es la de la decisión 7). Mientras tanto el diseño usa `--cn` manual.
- **Decisión 32 (C3-7):** los estados de (a)-(d) se calculan con evidencia. Hoy, en las tres cuencas, faltan (a) (documento de la cobertura) y (c) (eventos observados y criterios de aceptación por adoptar, §7.8).
- Si el documento AMVA no aparece antes de C3-4, C3-4 se implementa con CLC 2024.

---

## 9. Estado del repositorio y evidencia

- No se modificó ningún archivo de código ni de datos. Archivos nuevos: este documento y la carpeta `docs/hidrologia/R4_C3/` (scripts y salidas pequeñas; ver su `README.md` para reproducir 79,06 y la tabla de grupos B/C/D).
- No se escribió en `D:\HidroFlow`. Solo se **leyeron**: `01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif`, `07_TOOLBOX\hf_geo\{producir_hsg.py, producir_cn.py, hsg1.txt, cn1.txt}`, `07_TOOLBOX\datos_gobernados\*`, `docs\governance\*CN*|*COVER*|*SOIL*|*HSG*|*SUELOS*`.
- No se descargó ningún archivo de OneDrive: las fuentes que están solo en la nube quedaron sin leer.
- Evidencia copiada a `docs/hidrologia/R4_C3/`: `calcular_c3.py`, `inspeccionar_capas.py`, `salidas/resultados_c3.json`, `salidas/m12/coberturas_{IGUANA,V1,V2}.json`, `salidas/parametros_{IGUANA,V1,V2}.json`. No se copiaron rásters, shapefiles ni GeoJSON: las cuencas se regeneran con `hf_geo.cli delimitar` y se verifican por SHA-256 (README).
- **C3-0b (2026-12-06):**
  - Se leyeron solo las copias verificadas en `D:\HidroFlow\01_DEM_HIDRO\SUELOS_{POMCA_ABURRA,IGAC_ANTIOQUIA,ZONIFICACION_TIERRAS}` y la cobertura AMVA. No se escribió en `D:\HidroFlow`.
  - El IGAC se copió a una carpeta temporal para regenerar ahí su `.shx`. La GDB de Zonificación se copió también, para descartar que el problema fuera la ruta con tilde.
  - Cuencas regeneradas con el mismo comando, con SHA-256 iguales a la línea base.
  - Evidencia en `docs/hidrologia/R4_C3/`: `verificar_manifiestos.py`, `dominios.py`, `unidades_suelo.py`, `perfiles_pomca.py`, `calcular_c3_0b.py` y `salidas/c3_0b/`. Ver el README.
- **C3-3b (2026-12-07):**
  - Se leyeron solo `SUELOS_POMCA_ABURRA` (capas `Suelo`, `PuntoMuestreoSuelo` y `GDB_Items`) y `COBERTURA_SIATA_LCLU` (con su manifiesto verificado), más la capa AMVA. No se escribió en `D:\HidroFlow`.
  - Las cuencas se regeneraron en una carpeta temporal fuera del repo, con los SHA-256 de la línea base.
  - Cambios en datos: `HF_FUENTES_CN` v1.2 (fuente SIATA de contraste y `sha256_contenido` regenerado) y sus pruebas. **`HF_HSG_UCS.json` y el CN del motor no cambian.**
  - Evidencia: `ficha_unidades_pomca.py`, `siata_coberturas.py` y `salidas/c3_3b/`.
- **C3-3c (2026-12-07):**
  - Se leyeron solo el DEM, la GDB del POMCA (`Suelo`, `PuntoMuestreoSuelo`, `GDB_Items`; `producir_hsg` verifica la tabla `Suelo` por su manifiesto) y la capa AMVA (verificada por SHA-256). No se escribió en `D:\HidroFlow`.
  - Cuencas regeneradas en una carpeta temporal fuera del repo, con los SHA-256 de la línea base. La ficha de unidades se volvió a generar con el mismo SHA-256 (`9c807b75…02c6ac77`).
  - Cambios: `HF_HSG_UCS` v1.1, `HF_FUENTES_CN` v1.3, `hsg_ucs.py` (evidencia de perfiles distintos y su validación), `catalogo_cn.py` (admisibilidad solo documental), pruebas y `tests/datos/hsg_cn_cuencas_c3_3c.json`. **El motor no cambia** (C3-5).
- **C3-3d (2026-12-07):**
  - Se leyeron solo el DEM, la GDB del POMCA (`producir_hsg` verifica la tabla `Suelo` por su manifiesto) y la capa AMVA (verificada por SHA-256). No se escribió en `D:\HidroFlow` ni en `01_DEM_HIDRO`.
  - Cuencas regeneradas en una carpeta temporal fuera del repo, con los SHA-256 de la línea base. `producir_hsg` se corrió dos veces con los mismos SHA-256.
  - Cambios: `HF_HSG_UCS` v1.2 y v1.3, `hsg_ucs.py` (regla 7d con la condición de la decisión 30, precedencia de la decisión 29, códigos de drenaje pobre del dominio), encabezado de `producir_hsg.py` (sin cambio de lógica), pruebas y `tests/datos/hsg_cn_cuencas_c3_3d.json` (sustituye a `hsg_cn_cuencas_c3_3c.json`). `HF_FUENTES_CN` no cambia (SINCHI ya estaba como condición). **El motor no cambia** (C3-5).
- **C3-4/C3-5 (2026-12-07, `be03119`) y C3-6 (2026-12-07):**
  - Se leyeron solo el DEM, la GDB del POMCA y la capa AMVA (verificadas por SHA-256). No se escribió en `D:\HidroFlow` ni en `01_DEM_HIDRO`. Corridas en una carpeta temporal fuera del repo; cuencas con los SHA-256 de la línea base.
  - Cambios de C3-6: `hf_hydro_cli.cjs` (texto de `cn.trazabilidad` con `--cn` manual; con el CN de C3, faltantes de la decisión 31) y sus pruebas; decisión 31 en código: `datos_gobernados/HF_CN_CONDICIONES_D31.json`, `hf_geo/condiciones_d31.py`, `producir_cn.py` (estado), `hidroflow_cli.py` (`--cn-c3`), `proxy/cn_origen.cjs` (SHA-256 y reevaluación), pruebas `test_condiciones_d31.py`, `test_producir_cn.py`, `test_cli_cn.py` y `cn_c3.test.cjs`; encabezado y campo `uso_motor` de `producir_hsg.py` (sin cambio de lógica); SHA-256 de `hsg_cn.json` en `tests/datos/hsg_cn_cuencas_c3_3d.json`; este documento (decisión 31, §7.7, §8), `R4_CRITERIOS_HIDROLOGICOS.md`, `R4_C3/README.md`, `VARIABLES_ENTORNO_HIDROFLOW.md` §5, `INSTALACION_DESDE_CLON_LIMPIO.md` y `DEPENDENCIAS_HIDROFLOW.md` (pruebas de Node).
- **C3-7 (2026-12-07, decisión 32):**
  - Se leyeron solo el DEM, la GDB del POMCA (capas `Suelo` y `CuencaHidrografica`, verificadas por su manifiesto), la capa AMVA y `HIDROLOGIA_POMCA_ABURRA` (Tomo II y `Calculo_Caudales_Max.xlsx`, verificados contra su manifiesto). No se escribió en `D:\HidroFlow` ni en `01_DEM_HIDRO`. Corridas en una carpeta temporal fuera del repo; cuencas con los SHA-256 de la línea base (`61e290d6…`, `b4707a1f…`, `26ccc5f5…`).
  - Cambios: `HF_CN_CONDICIONES_D31.json` v2.0 (solo criterios), nuevos `HF_POMCA_CAUDALES_MAX.json` (+ `build_pomca_caudales_max.py`) y `HF_EVENTOS_QP_OBSERVADOS.json`; `hf_geo/condiciones_d31.py` (cálculo), nuevos `hf_geo/contraste_pomca.py` y `hf_geo/eventos_observados.py`; `producir_cn.py` (`--tormenta`, evidencias, tablas nuevas); `hidroflow_cli.py` (solo texto); `proxy/cn_origen.cjs` (recalcula (a)-(c), verifica (d) y la copia de la evidencia (b)). Pruebas: `test_condiciones_d31.py`, `test_producir_cn.py`, nuevas `test_contraste_pomca.py` y `test_eventos_observados.py`, `cn_c3.test.cjs`. Evidencia: `R4_C3/calcular_c3_7.py` y `R4_C3/salidas/c3_7/contraste_pomca_c3_7.{json,md}`.
  - Regresión de `caso_real_001` exacta (§7.8). Desde C3-7, el SHA-256 de `cn.json` cambia por las tablas nuevas y el bloque `condiciones_d31` calculado; con la evidencia (b), dos corridas dan el mismo SHA-256 (§7.8).
