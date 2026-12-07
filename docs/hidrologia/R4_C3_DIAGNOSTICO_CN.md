# R4-C3-0 · Diagnóstico del CN (criterio C3)

2026-12-06 · Rama `ot-hf-r4-valores-fijos` · HEAD = origin = `dd93a5e` (verificado) · **Solo diagnóstico: ningún archivo de código modificado.**
Base: `R4_CRITERIOS_HIDROLOGICOS.md` (C3, y la admisibilidad de C2 aplicada por analogía: fuente identificada y verificable), `R4_DIAGNOSTICO_VALORES_FIJOS.md` (§2.4, §4.2).

## Respuesta corta

- **Hoy el motor no calcula el CN:** usa `--cn 88` y `--impermeable 15` por defecto y mezcla con CN 98. El CN efectivo es 89,5 en cualquier cuenca (§1).
- **`mod_12_coberturas` existe pero ningún flujo lo llama**, y aunque se llamara, solo produce porcentajes de 8 clases: no cruza con suelo ni produce CN (§2.1).
- **`producir_hsg.py` y `producir_cn.py` no están en esta rama.** Viven en `D:\HidroFlow`: el primero sin versionar y el segundo versionado en otra rama (`57633c8`) (§2.2-2.3).
- **El CN 79,07 de La Iguana no es admisible bajo C3.** Sale de `coberturas96_wgs84.shp` (cobertura de 1996, sin entidad ni escala identificadas, material de un curso de SIG) y de una **distribución global** de HSG (SoilGrids 0-5 cm, textura, recuadro de La Iguana) aplicada a todas las coberturas sin cruce espacial. **Es reproducible** (79,06 con la cuenca actual), pero no es correcto como dato (§3).
- **Cobertura (decisión §4.0):** la candidata principal es la capa AMVA `Coberturas_2022_2023.shp` (CORINE nivel 3, 33 clases en el dominio). Está en el disco, cubre el **86,1 % del dominio IDF** y más del 99,6 % de La Iguana, V1 y V2. Su admisibilidad está **PENDIENTE** del documento de fuente del AMVA. El respaldo admisible es **IDEAM CLC 2020 1:100.000**: misma leyenda y mismo mapeo. `coberturas96` queda como histórica y Esri 2024 como contraste (§4.1).
- **Suelos (cerrado en C3-0b, §4.2):**
  - **Principal: POMCA Aburrá, capa `Suelo`, 1:25.000 (Corantioquia, 2017).** Admisible con condiciones; cubre el 80,4 % del dominio IDF.
  - El HSG se asigna con la regla NEH-630 cap. 7. El campo `CL_HIDROL` de la capa es un relleno constante "Tipo C".
  - **Respaldo: IGAC `ANTIOQUIA_SUELOS_VF`.** No es admisible hasta tener la descarga oficial.
  - `Suelos_Zonificación_Tierras.gdb` está vacía.
  - HYSOGs250m: pendiente.
  - **CN AMVA × POMCA: La Iguana 68,5 · V1 61,3 · V2 66,3** (decisiones BIAR de §7.1). Con IGAC: 72,5 · 71,4 · 68,6.
  - **Es CN provisional:** hereda la condición de la cobertura (decisión 7). El motor no lo usa por defecto hasta que esté en disco el documento de fuente AMVA 2022-2023 o IDEAM CLC 2020.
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
| Cobertura | **AMVA Coberturas 2022-2023** (CORINE N3) | **IDEAM CLC 2020, 1:100.000**: misma leyenda CORINE nivel 3, mismo mapeo a TR-55 (C3-2) | Esri/IO LULC 2024 (10 m) | `coberturas96` (origen del 79,07) | AMVA: admisibilidad **PENDIENTE** del documento de fuente del AMVA (entidad, escala, fecha, método). **Si el documento no aparece, C3 se implementa con CLC 2020** |
| Suelo | **POMCA Aburrá** (`GDB_POMCA_2701_01.gdb`, capa `Suelo`, **1:25.000**, Corantioquia 2017) | **IGAC `ANTIOQUIA_SUELOS_VF`**, 1:100.000 | HYSOGs250m | SoilGrids 0-5 cm (`HF_HSG_001`) | **Cerrado en C3-0b (§4.2):** POMCA admisible con condiciones (HSG por la regla NEH-630, no por `CL_HIDROL`). IGAC **no admisible** hasta la descarga oficial. HYSOGs250m **pendiente**. `Suelos_Zonificación_Tierras.gdb` vacía (descartada) |

### 4.1 Cobertura

| Dataset | Ruta | CRS | Año | Escala / resol. | Clases | Extensión | Metadato de fuente | ¿Admisible? |
|---|---|---|---|---|---|---|---|---|
| **AMVA Coberturas 2022-2023** (primaria candidata) | `D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp` (local) | EPSG:3116 (MAGNA Colombia Bogotá) | 2022-2023 (exportada el 2023-09-19) | No declarada. La carpeta la asocia a la Ortofoto 2021 | **CORINE Land Cover Colombia, nivel 3** (`N1/N2/N3_COBERT`, código en `OBSERV`, p. ej. "1.1.1 Tejido urbano continuo"). 33 clases en el dominio | 10 municipios del Valle de Aburrá (campo `Ciudad`). **86,1 % del dominio IDF** (858 de 996 km²). La Iguana 99,99 %, V1 99,81 %, V2 99,65 % | `.shp.xml` **solo con linaje** (127 procesos de ArcGIS): 2022-11 "Coberturas_con_suelos" / "Calculo_CN" (campos A/B/C/D y CN, después borrados), 2023-08 en `D:\AFORO\…`, 2023-09 en `E:\ControlyVigilancia\…`. **Sin entidad, autor, escala ni método.** Documento acompañante en la carpeta: solo `ortofoto en formato GeoTIFF con datos multiespectrales.docx` | **Pendiente.** Fuente probable: AMVA (control y vigilancia). Falta el documento que fije entidad, escala, fecha, insumo y método |
| SHA-256 | `.shp 1b9f4262…62065a` · `.dbf cb4637f9…9a09f5` · `.shx 19445f90…a4608` · `.prj a214f5f3…cefd4` · `.cpg 3ad3031f…9824` · `.shp.xml cba8c4e6…08746` | | | | | | | |
| Cobertura_18N 2024 (contraste) | `D:\Google earth\Cobertura_18N_20240101-20241231.tif` (local, 214 MB). Copia idéntica `…-DESKTOP-P9LJHOT.tif` y otra en OneDrive | EPSG:32618 | 2024 (anual) | **10 m** | 8 valores en el dominio: 1, 2, 4, 5, 7, 8, 10, 11. Coincide con la leyenda **Esri / Impact Observatory Sentinel-2 LULC** (agua, árboles, vegetación inundada, cultivos, construido, suelo desnudo, nubes, pastizal). **No es CORINE** | Tesela completa de la zona 18N (0-8° N): **100 % del dominio IDF** | Sin metadato (solo `AREA_OR_POINT`). Identificación por nombre de archivo y leyenda. SHA-256 `421a99e4…a28ad17f` | **Pendiente.** Fuente pública verificable (Esri Living Atlas, CC BY 4.0), pero hace falta registrar la descarga (URL, versión, fecha). Las clases no sirven para TR-55: no distingue densidad urbana ni condición |
| Coberturas de la Tierra 2023 SI 1:25.000 | `…\Ortofoto2021_Cobertura2022_23\Coberturas_de_la_Tierra_2023_SI_Escala_1_25000\*.shp` | — | 2023 | 1:25.000 | — | **No verificada** | El linaje del `.shp.xml` apunta a **SINCHI** (`C:\sinchi\…`, `MonAmbTemas202325K`): monitoreo amazónico. Probablemente **no cubre el Aburrá** | `.shp` y `.dbf` **solo en la nube**: no se leyeron. No se usa |
| **IDEAM CLC 2020** (respaldo) | **No está en el disco** (no apareció en las búsquedas por nombre `corine/clc/cobert`) | — | 2020 | 1:100.000 | CORINE Land Cover Colombia, nivel 3 (misma leyenda que la capa AMVA) | Nacional: cubre todo el dominio IDF | Documento oficial IDEAM | **Sí** (entidad oficial y metodología publicada). Hay que descargarla y registrar URL, fecha y SHA-256 |
| `coberturas96_wgs84.shp` (histórica) | `D:\SIG Colombia\Coberturas\` | EPSG:4326 | 1996 | No declarada | ~40 clases propias | Colombia | Ver §3 | **No.** Solo como origen histórico del 79,07 |

### 4.2 Suelos (cerrado en C3-0b, 2026-12-06)

**Respuesta corta de C3-0b**
- **Fuente principal: POMCA Aburrá, capa `Suelo`, 1:25.000 (Corantioquia, 2017).** Es admisible con condiciones. Cubre el 80,4 % del dominio IDF y más del 99,6 % de La Iguana, V1 y V2. La escala es **1:25.000**, no 1:100.000 como se supuso en C3-0.
- **El campo `CL_HIDROL` del POMCA no sirve:** vale "Suelos Tipo C" en los 742 polígonos, incluidos los aluviales mal drenados. Es un valor de relleno. El HSG se asigna con la regla NEH-630 (§4.2.2).
- **Respaldo: IGAC `ANTIOQUIA_SUELOS_VF`.** Hoy **no es admisible**. Es una copia de curso sin documento fuente, aunque su linaje apunta a IGAC Agrología `SUELOS_100K`. Pasa a admisible con la descarga oficial del IGAC.
- **`Suelos_Zonificación_Tierras.gdb` está vacía:** solo tiene tablas de sistema. Queda descartada.
- **HYSOGs250m no está en el disco.** El contraste queda **pendiente**.
- **CN con cobertura AMVA × suelo, sin doble conteo (§4.2.4):**
  - **POMCA:** La Iguana **68,5**, V1 **61,3**, V2 **66,3** (con `MQB` = B, decisión BIAR 4).
  - **IGAC:** **72,5**, **71,4** y **68,6**.
  - Comparación: queda entre 17 y 28 puntos por debajo de 89,5, y por debajo de la envolvente C del diagnóstico (entre 1,9 y 12,0 puntos).
  - **Provisional:** hereda la condición de la cobertura (decisión 7 de §7.1).
  - Cota superior, si todas las unidades B fueran C: 78,5 / 73,3 / 76,9.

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
| **Veredicto** | **Admisible con condiciones (principal).** Tiene entidad responsable, contrato, escala, fecha, SRS y metadato identificado por SHA-256. Condiciones: (1) HSG asignado con la regla de §4.2.2, **nunca `CL_HIDROL`**; (2) ZU con la decisión explícita de §4.2.2; (3) solo vale dentro del POMCA: una cuenca que salga del 80,4 % del dominio cubierto → **error** (decisión 5 de §7.1). Recomendable, no bloqueante: obtener la memoria técnica del componente suelos del POMCA (texturas y profundidades por UCS) | **No admisible tal como está** (procedencia indirecta, sin documento fuente ni año). **Pasa a admisible** si se reemplaza por la descarga oficial del IGAC (URL, fecha, SHA-256 y memoria del estudio) y se comprueba que coincide con esta copia | **Descartada** (vacía) | **Pendiente** (descarga del usuario con registro de URL, versión, fecha y SHA-256) |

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
- **Profundidad efectiva:** sustituye la profundidad a la capa restrictiva solo cuando la limitante es física (contacto lítico, horizonte plácico, nivel freático). En la metodología IGAC, la profundidad efectiva también puede estar limitada por aluminio, que no es una restricción hidráulica.
- **Drenaje natural:** sustituye el nivel freático.
- **Textura:** sustituye el Ksat (guía de textura de NEH-630 cap. 7 y TR-55 apéndice A).

Tabla atributo → HSG (se aplica en orden; la primera condición que se cumple decide):

| # | Condición en la UCS | HSG | Caso NEH-630 |
|---|---|---|---|
| 1 | Zona urbana sin datos de suelo (POMCA `SIMB_U_CAR = ZU`; IGAC `UCS = ZU`) | **D** (base). Sensibilidad: **C** | Perfil alterado (TR-55 apéndice A): relleno urbano compactado de saprolito franco-arcilloso → D. **Decisión de hidrología** |
| 2 | Profundidad < 50 cm por contacto lítico, horizonte plácico o capa orgánica sobre roca ("superficiales", taxón `Lithic`) | **D** | Criterio 1 |
| 3 | Drenaje pobre o muy pobre, pantanoso, "nivel freático alto" o "mal drenados" (taxones `Aqu-`) | **D** (dual → D) | Criterio 2 |
| 4 | Drenaje imperfecto (`Aquentic`, "imperfectamente drenados") | **C** como mínimo | Criterio 3 por el nivel freático (no puede ser A ni B) |
| 5 | Profundidad ≥ 50 cm, drenaje moderado a excesivo, **texturas medias** y taxón dominante ándico (`-udands`, `Andic`; material medial de cenizas) | **B** | Criterios 3 y 4: Ksat de 10 a 40 µm/s en material medial |
| 6 | Profundidad ≥ 50 cm, bien drenado, texturas **finas**, "medias y finas" o "finas a medias" | **C** | Criterio 4: la capa menos permeable es fina |
| 7 | Profundidad ≥ 50 cm, bien drenado, textura **no declarada o "variadas"** | **C** (conservador; dudoso B/C) | — |
| 8 | Profundidad ≥ 50 cm, texturas gruesas (arenosas) | A | No aparece en las cuencas |

**UCS que tocan La Iguana, V1 y V2** (% del área de cada cuenca):

| Fuente | UCS | Taxonomía / descripción | La Iguana | V1 | V2 | Regla | HSG |
|---|---|---|---|---|---|---|---|
| POMCA | `MKA` | Typic Hapludands, Typic Fulvudands; moderadamente profundos; texturas medias | 72,58 | 45,42 | 75,28 | 5 | **B** |
| POMCA | `AKB` | Andic Dystrudepts, Typic Hapludands; moderadamente profundos | 13,93 | — | — | 5 (sin textura) | **B** (dudoso B/C) |
| POMCA | `MQA` | Typic Hapludands, Typic Dystrudepts; moderadamente profundos | 3,37 | — | — | 5 (sin textura) | **B** (dudoso B/C) |
| POMCA | `MQB` | Typic y Humic Dystrudepts; moderadamente profundos. Perfiles: 2 de 2 excesivamente drenados, de 100 a 150 cm | — | 37,37 | 11,28 | Perfiles (decisión BIAR 4) | **B** (sensibilidad C) |
| POMCA | `MQD` / `MQE` | Humic y Oxic Dystrudepts; moderadamente profundos | 0,07 | 5,29 | 1,95 | 7 | **C** (dudoso B/C) |
| POMCA | `MKB` | Lithic Hapludands, Haplofibrists; superficiales, orgánicos | 0,07 | — | — | 2 | **D** |
| POMCA | `MKD` | Typic Endoaquepts, Typic Dystrudepts; superficiales, nivel freático alto, mal drenados | — | — | 0,92 | 2 y 3 (C/D → D) | **D** |
| POMCA | ZU | Zona urbana | 9,85 | 11,68 | 10,19 | 1 | **D** (sensibilidad C) |
| IGAC | `TE` (fases b-f) | As. Tequendamita: Hapludands y Fulvudands dominantes; profundos a moderadamente profundos, bien drenados, texturas medias | 58,62 | 16,91 | 70,36 | 5 | **B** |
| IGAC | `YA` | As. Yarumal: profundos, bien drenados, texturas medias y finas | 17,17 | — | — | 6 | **C** (dudoso B/C) |
| IGAC | `ZL` | As. Zulaibar: profundos, drenaje moderado a bueno, texturas variadas | 12,05 | — | — | 7 | **C** (dudoso B/C) |
| IGAC | `NQ` | As. Niquía: Typic Dystrudepts, Udorthents, Fulvudands; profundos, bien drenados, texturas finas a medias | — | 70,59 | 18,38 | 6 | **C** |
| IGAC | `LL` | As. Llano Largo: Lithic Hapludands, afloramientos; superficiales | 0,36 | — | — | 2 | **D** |
| IGAC | ZU | Zona urbana | 11,80 | 12,50 | 11,26 | 1 | **D** (sensibilidad C) |

**Casos dudosos y criterio aplicado:**
- **Andisoles sin textura declarada** (`AKB`, `MQA`): B. El material ándico medial tiene Ksat alto. Sensibilidad: C.
- **Inceptisoles sin textura** (`MQD`, `MQE`, `ZL`): C, por prudencia. Sensibilidad: B.
- **`MQB`: B (DECIDIDO, decisión 4 de §7.1).** Manda la evidencia de los perfiles: 2 de 2 excesivamente drenados, de 100 a 150 cm. C solo como sensibilidad.
- **Texturas "finas" en suelos óxicos o ándicos** (`YA`, `NQ`): C, no D. La estructura granular de las arcillas oxídicas da un Ksat mayor que el de su clase textural. **Es decisión de hidrología.** No se calculó la sensibilidad a D.
- **Componentes menores** de las asociaciones IGAC con otro grupo (p. ej. Typic Placudands → D en `TE`): no se ponderan. Se asigna el grupo de la condición dominante de la UCS. La ponderación por `PORCENTAJE` queda como opción para C3-3.
- **Profundidad efectiva limitada por aluminio:** no se trata como capa restrictiva (regla 2 solo para limitantes físicas).

#### 4.2.3 Contraste con los perfiles del POMCA (`PuntoMuestreoSuelo`)

46 perfiles con drenaje natural y profundidad efectiva codificados (`R4_C3/salidas/c3_0b/perfiles_pomca.txt`):
- **`MKA`** (B; 72 % de La Iguana y 75 % de V2): 4 de 4 perfiles **bien drenados, de 75 a 150 cm**. Coherente con B. Es el único perfil dentro de las cuencas: LV-08 en V2 (Typic Hapludands medial, bien drenado, 75-100 cm).
- **`AKB`** (B): 2 de 2 perfiles con drenaje moderado y 75 a 150 cm. Coherente con B.
- **`MQA`** (B): 3 de 7 perfiles con menos de 50 cm. Es dudoso (ver la sensibilidad).
- **`MQB`** (B por decisión BIAR 4): 2 de 2 perfiles excesivamente drenados, de 100 a 150 cm. C queda como sensibilidad.
- **`MKD`** (D): 4 de 5 perfiles con menos de 50 cm. Coherente con D, por profundidad aunque no por drenaje.

#### 4.2.4 CN ponderado por cuenca (cobertura AMVA 2022-2023 × suelo)

`R4_C3/calcular_c3_0b.py`.

**Cálculo:**
- Intersección de polígonos cobertura × suelo dentro de la cuenca (EPSG:32618).
- CN = Σ Aᵢ·CN(fila, HSG) / Σ Aᵢ sobre el área cruzada. El área cruzada es el 99,55-99,99 % de la cuenca; el borde sin capa queda fuera del denominador.
- Condición AMC II.

**Tabla de CN:** el catálogo `CATALOGO_CN_OFICIAL_001` **con la corrección de C3-1**: cultivos en hilera recta, buena = 67/78/85/89, y agua = 98.

**Mapeo CORINE N3 → fila** (anticipo de C3-2, en el script; una clase sin fila da error):
- Continuo → comercial 85 %.
- Discontinuo → residencial 65 %.
- Industriales y red vial → comercial 85 %. Dudoso: el catálogo no tiene filas industrial ni vial.
- Zonas verdes, recreativas, pastos, herbazal y mosaicos con pastos → pastos buena (= *open space good*).
- Mosaico de cultivos y cultivos permanentes → cultivos hilera recta, buena.
- Bosques y plantación → bosque buena.
- Vegetación secundaria y arbustal → matorral buena.
- Extracción minera, tierras desnudas y afloramientos → suelo desnudo.

**Sin doble conteo:** el % impermeable está dentro de las filas urbanas de TR-55. No se mezcla con CN 98 (regla de §6), y el % derivado de §5.3 solo se informa.

**Reproducibilidad:** dos corridas dieron el mismo SHA-256 de `resultados_c3_0b.json`.

| CN (AMC II) | La Iguana | V1 | V2 |
|---|---|---|---|
| Motor actual (`--cn 88 --impermeable 15`) | 89,5 | 89,5 | 89,5 |
| Dato gobernado `HF_CN_001` | 79,07 | — | — |
| Envolvente de §5.2 (mod_12, Urbano = residencial), C / D | 77,5 / 82,6 | 73,3 / 79,3 | 76,5 / 81,8 |
| Envolvente con el mapeo N3 de esta unidad, B / C / D | 68,0 / 78,4 / 83,3 | 60,4 / 73,3 / 79,4 | 65,4 / 76,9 / 82,1 |
| **AMVA × POMCA, regla §4.2.2 con las decisiones de §7.1 (ZU = D, `MQB` = B)** | **68,45** | **61,26** | **66,26** |
| — sensibilidad ZU = C | 68,30 | 61,14 | 66,13 |
| — sensibilidad `MQB` = C | 68,45 | 67,08 | 67,81 |
| — dudosos hacia el grupo menos / más restrictivo (`AKB`, `MQA`, `MQB`, `MQD`, `MQE`) | 68,45 – 70,53 | 60,80 – 67,08 | 65,99 – 67,81 |
| — con el campo `CL_HIDROL` del POMCA (todo C; **no admisible**) | 78,45 | 73,33 | 76,86 |
| **AMVA × IGAC, regla §4.2.2 (ZU = D)** | **72,45** | **71,43** | **68,55** |
| — sensibilidad ZU = C | 72,24 | 71,26 | 68,37 |
| — dudosos hacia el grupo menos / más restrictivo | 68,66 – 72,45 | 71,43 | 68,55 |

HSG resultante (% de la cuenca):

| Fuente | La Iguana | V1 | V2 |
|---|---|---|---|
| POMCA | B 89,9 · C 0,1 · D 0,1 · ZU 9,9 | B 82,8 · C 5,3 · ZU 11,7 | B 86,6 · C 1,9 · D 0,9 · ZU 10,2 |
| IGAC | B 58,6 · C 29,2 · D 0,4 · ZU 11,8 | B 16,9 · C 70,6 · ZU 12,5 | B 70,4 · C 18,4 · ZU 11,3 |

Lectura:
- **Frente al motor:** con suelo real, el CN de las tres cuencas queda entre **61 y 72**, entre 17 y 28 puntos por debajo del 89,5 actual.
- **Frente a la envolvente:** queda por debajo de la envolvente C del diagnóstico: entre −9,1 y −12,0 puntos con POMCA y entre −1,9 y −8,0 con IGAC. Con POMCA queda cerca de la envolvente B (V1 61,3 frente a 60,4). Los Andisoles de cenizas (`MKA`, `TE`) dominan las laderas de las tres cuencas.
- **El dato crítico sigue siendo el grupo de los Andisoles.** Si `MKA` y `TE` fueran C, el CN subiría a la fila `CL_HIDROL` (78,5 / 73,3 / 76,9). Ese es el techo plausible con estas fuentes. La asignación B está respaldada por los perfiles de §4.2.3.
- **POMCA frente a IGAC:**
  - La Iguana: 4,0 puntos (IGAC pone 29 % en C con `YA` y `ZL`).
  - V1: 10,2 puntos (IGAC `NQ`, 71 % C, frente a POMCA `MKA` + `MQB`, 83 % B).
  - V2: 2,3 puntos.
  La diferencia viene de la escala (1:25.000 frente a 1:100.000) y de la textura declarada.
- **ZU pesa poco** (≤ 0,2 puntos entre C y D). Entre el 88 y el 99,5 % del área ZU de suelo es urbana en la capa AMVA, así que la mayor parte cae en filas urbanas, que varían poco entre C y D. La mayoría del área urbana AMVA (33 % de La Iguana) está sobre UCS con suelo descrito (p. ej. `MKA`): la mancha urbana de 2022-2023 es más grande que la ZU de 2017.
- **V3 no se calculó** porque no está delimitada en este diagnóstico. Queda para C3-3.

#### 4.2.5 Recomendación de fuente de suelos

1. **Principal: POMCA Aburrá, capa `Suelo` (Corantioquia, 1:25.000, 2017)**, con la regla de §4.2.2. Es la fuente más detallada, con entidad y metadato identificados y verificación de campo. **No se usa su campo `CL_HIDROL`.**
2. **Respaldo: IGAC 1:100.000**, solo **después** de reemplazar la copia del curso por la descarga oficial con su memoria. Cubre el 19,6 % del dominio IDF que queda fuera del POMCA y sirve como contraste de escala. **Una cuenca fuera del POMCA → error** (decisión 5 de §7.1). El IGAC solo entra con la descarga oficial.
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
| Memoria técnica del componente suelos del POMCA (texturas, profundidades y drenaje por UCS) | Corantioquia, POMCA Aburrá (contrato CN-1504-168-2015), capítulo de suelos | Pedirla a Corantioquia o buscarla en el anexo del POMCA. Permitiría resolver los casos dudosos que quedan en §4.2.2 (`AKB`, `MQA`, `MQD`, `MQE`). **No bloquea** |
| HSG de contraste | **HYSOGs250m** (ORNL DAAC, DOI `10.3334/ORNLDAAC/1566`). **No está en el disco** | Descarga del usuario (requiere cuenta Earthdata). Registrar URL, versión, fecha y SHA-256. El contraste de C3-3 queda pendiente de esto |
| Documento de fuente de la cobertura (AMVA 2022-2023 o IDEAM CLC 2020) en disco | AMVA o IDEAM (§4.1) | **Bloquea la adopción del CN de C3** (decisión 7 de §7.1). Sin él, el CN de C3 es provisional |
| CN del componente de hidrología del POMCA Aburrá | Corantioquia, POMCA Aburrá, diagnóstico (hidrología) | Buscar el documento (ruta y valores). **No está en las carpetas `SUELOS_*`.** Contraste de C3-3 (decisión 8b) |
| Decisiones de hidrología **aún abiertas** | Ingeniería BIAR | Las de §7.2 |
| Coordenadas del punto de cierre de V3 | — | Para delimitarla y extender la tabla de §4.2.4 en C3-3 |

### 7.1 Decisiones de Ingeniería BIAR sobre suelos y CN — **DECIDIDAS (2026-12-06)**

| # | Decisión | Dónde se aplica |
|---|---|---|
| 1 | **Grupos duales A/D, B/D y C/D → D** (condición natural no drenada, NEH-630 cap. 7). Aprobado | Regla 3 de §4.2.2; C3-3 |
| 2 | **Zona urbana ZU (sin datos de suelo) → D.** C se reporta como sensibilidad. Aprobado | Regla 1 de §4.2.2; §4.2.4; C3-3 |
| 3 | **Andisoles de ceniza con texturas medias → B**, respaldado por los perfiles de `PuntoMuestreoSuelo`. Aprobado | Regla 5 de §4.2.2 (`MKA`, `TE`); §4.2.3 |
| 4 | **`MQB` → B.** Manda la evidencia de los perfiles (excesivamente drenados, 100-150 cm); C solo como sensibilidad. La prudencia se expresa en la sensibilidad, no en la asignación | Tabla de UCS de §4.2.2; §4.2.4 (V1 67,08 → **61,26**; V2 67,81 → **66,26**) |
| 5 | **Cuenca fuera de la cobertura del POMCA → error**, igual que fuera del dominio IDF. **IGAC solo con la descarga oficial del IGAC** | §4.2.1 (veredicto), §4.2.5; C3-3 |
| 6 | **`CL_HIDROL` del POMCA: no utilizable** (relleno constante). No se usa en ningún flujo | §4.2.1; C3-3 |
| 7 | **Admisibilidad combinada:** el CN de C3 hereda la condición de la cobertura. Mientras no haya en disco documento de fuente de AMVA 2022-2023 o de IDEAM CLC 2020, el CN de C3 es **provisional** y el motor no lo usa por defecto | §4.2.4; C3-3 y C3-5 |
| 8 | **Criterios de aceptación adicionales de C3-3:** (a) contraste con HYSOGs250m cuando esté en disco; (b) contraste con los CN del componente de hidrología del POMCA Aburrá si el documento existe (registrar ruta y valores, sin inventar); (c) sensibilidad de Qp a ARC I/II/III reportada en C4, con ARC II como valor de diseño | C3-3; C4 |

### 7.2 Decisiones aún abiertas (no cubiertas por §7.1)

1. **Textura "fina" en suelos óxicos o ándicos** (`YA`, `NQ` del IGAC): ¿C o D? Hoy es C. No hay sensibilidad a D calculada. `NQ` es el 71 % de V1 con IGAC.
2. **Dudosos B/C distintos de `MQB`:**
   - `AKB` y `MQA`: Andisoles **sin** textura declarada. La decisión 3 cubre solo "texturas medias". Hoy son B.
   - `MQD`, `MQE` (POMCA) y `ZL`, `YA` (IGAC): hoy son C.
   - En `MQA`, 3 de 7 perfiles tienen menos de 50 cm.
3. **Asignación en asociaciones IGAC:** condición dominante de la UCS (actual) o ponderación de los componentes por `PORCENTAJE`.
4. **Mapeo CORINE N3 → TR-55 sin fila en el catálogo** (C3-2): zonas industriales y red vial (hoy comercial 85 %), afloramientos rocosos (hoy suelo desnudo), pastos enmalezados y mosaicos (hoy pastos buena).
5. **Profundidad efectiva limitada por aluminio:** no se trata como capa restrictiva (criterio aplicado en §4.2.2, no aprobado expresamente).
6. **Alcance de la decisión 5 con el IGAC oficial:** ¿una cuenca fuera del POMCA sigue siendo error aunque el IGAC oficial esté en disco, o el IGAC oficial pasa a ser su fuente? Hoy se aplica error en todos los casos.
| Cobertura de respaldo (si no aparece el documento AMVA) | **IDEAM CLC 2020, 1:100.000** | Descarga del usuario desde los geoservicios del IDEAM. Registrar URL, fecha y SHA-256 |
| Documento de fuente de la cobertura AMVA 2022-2023 | AMVA (Subdirección / Control y Vigilancia): entidad, insumo (¿Ortofoto 2021?), escala, metodología CORINE Colombia (IDEAM 2010), fecha | Pedirlo al AMVA. Opcional: el producto "Calculo_CN / Coberturas_con_suelos" (2022-11) de su linaje, como contraste independiente |
| Registro de descarga del ráster 2024 | Esri Living Atlas, *Sentinel-2 10m Land Use/Land Cover* (Impact Observatory) | Anotar versión y URL de descarga |
| Cobertura del 13,9 % del dominio IDF fuera de la capa AMVA | IDEAM CLC 2020 (la misma descarga de arriba) | — |

CN calculados con fuentes no admisibles:
- La envolvente ilustrativa de §5.2.
- El cruce AMVA × IGAC de §4.2.4, que es solo contraste.

El cruce AMVA × POMCA usa una cobertura cuya admisibilidad aún depende del documento AMVA (§4.1). Es **candidato**, no se adopta hasta C3-4.

---

## 8. Propuesta de unidades C3

Fuentes según las decisiones de §4.0:
- **Cobertura:** AMVA 2022-2023 (principal, admisibilidad pendiente del documento AMVA). **Respaldo: IDEAM CLC 2020 1:100.000** (misma leyenda y mapeo). Contraste: Esri 2024. Histórica: `coberturas96`.
- **Suelos (cerrado en C3-0b):**
  - **Principal: POMCA Aburrá, capa `Suelo`, 1:25.000 (Corantioquia, 2017).** Su `CL_HIDROL` no se usa.
  - Respaldo: IGAC 1:100.000, solo con la descarga oficial.
  - Contraste: HYSOGs250m (pendiente).
  - Regla HSG de §4.2.2 (**NRCS NEH-630 cap. 7**).

Regla común de R4: una unidad, un commit. Caso de control: La Iguana con `--cn 88 --amc II --impermeable 15` explícitos; los Q siguen iguales mientras la unidad no declare un cambio.

| Unidad | Alcance | Criterio de aceptación |
|---|---|---|
| **C3-0b** Diagnóstico de suelos con datos en el disco (sin código) — **CERRADA (§4.2)** | Inspeccionar las copias del usuario en `D:\HidroFlow\01_DEM_HIDRO\SUELOS_*` (verificar su manifiesto SHA-256). POMCA `Suelo`: CRS, escala, campos (textura, drenaje, profundidad, ¿HSG?), extensión frente al dominio IDF, metadatos `Suelo.pdf` / `_13_SUELOS.pdf`. Lo mismo para IGAC `ANTIOQUIA_SUELOS_VF`. Prueba de HYSOGs250m si ya está descargada | §4.2 de este documento cerrado, con la fuente elegida (POMCA o IGAC) y su admisibilidad. Atributos disponibles para la regla NEH-630 identificados por campo. Cobertura del dominio IDF en %. Sin commit de código |
| **C3-1** Admisibilidad de fuentes y corrección del catálogo TR-55 (datos + documento, sin motor) | (a) Manifiesto versionado (`datos_gobernados/HF_FUENTES_CN.json`) con, para cada fuente: entidad responsable, documento fuente (SHA-256), escala o resolución, año, CRS y SHA-256 de cada archivo. Mismo esquema de admisibilidad que la red IDF (C2). (b) **Corrección de la fila de cultivos del catálogo** (§2.4): los valores 62/71/78/81 son los de *contoured & terraced, good* y están etiquetados como "hilera recta, buena". Se re-etiquetan, y la fila de hilera recta toma 67/78/85/89 (TR-55 Tabla 2-2b); hidrología decide cuál se aplica a cada clase. Agua = 98 (no 100, fuera de `CN_MAX`) | Cobertura AMVA o **CLC 2020** (si el documento AMVA no aparece) y la fuente de suelo de C3-0b con todos los campos llenos y SHA verificables. Una fuente sin entidad o sin documento queda `admisible: false` y el validador la rechaza (prueba). `coberturas96` registrada como `historica` y Esri 2024 como `contraste`. La tabla corregida cita tabla, fila y condición de TR-55 (1986) para cada valor |
| **C3-2** Tabla CORINE N3 → TR-55 | Tabla versionada que asigna **cada** clase CORINE N3 a una fila exacta de TR-55 del catálogo corregido en C3-1 (tabla, fila, condición y % impermeable implícito). Vale igual para la capa AMVA y para CLC 2020 (misma leyenda). Zonas verdes, recreativas y minería **no** son "Urbano". Tejido urbano continuo y discontinuo van a filas distintas. Sustituye la reclasificación por subcadena de `mod_12` | Las 33 clases N3 del dominio (y las de CLC 2020 que toquen el dominio) tienen fila. Una clase no mapeada → **error** (sin `"Desconocido"`, sin respaldo a "Cultivos"). Cada valor se puede verificar contra TR-55 (1986) |
| **C3-3** HSG desde POMCA `Suelo` 1:25.000 (regla NEH-630 cap. 7; respaldo IGAC 1:100.000 oficial) | Productor (`hf_geo/producir_hsg`, nuevo en esta rama; sustituye al script SoilGrids de §2.2). (a) **Tabla versionada UCS → HSG** (`datos_gobernados/HF_HSG_UCS.json`). Cada UCS lleva su grupo, la regla aplicada de §4.2.2 (n.º 1-8), los atributos usados (taxonomía, profundidad, drenaje, textura, citados del campo de origen) y la marca `dudoso` con el grupo alternativo. Los duales A/D, B/D y C/D → D (suelo no drenado). ZU → D con la decisión registrada. (b) **El campo `CL_HIDROL` del POMCA no se lee.** (c) Salida espacial: polígonos con HSG recortados a la cuenca y SHA de la capa fuente. No es una distribución global. (d) Solo con una fuente admisible del manifiesto de C3-1: IGAC solo con la descarga oficial. (e) **Decisiones de §7.1:** duales → D; ZU → D (C como sensibilidad); Andisoles de ceniza con texturas medias → B; `MQB` → B (C como sensibilidad); cuenca fuera del POMCA → error; `CL_HIDROL` no se lee. (f) **Admisibilidad combinada (decisión 7):** el `cn.json` que se derive lleva `estado: provisional` mientras no haya en disco documento de fuente de AMVA 2022-2023 o de IDEAM CLC 2020. Pasa a `admisible` solo con ese documento registrado en el manifiesto de C3-1 | Cada UCS que toca La Iguana, V1, V2 y V3 tiene HSG, regla y atributos en la tabla. **La Iguana, V1 y V2 reproducen la distribución de §4.2.4** (POMCA: B 89,9 / 82,8 / 86,6 %; ±0,1 %). Con la cobertura AMVA y el mapeo N3 de C3-2 reproducen el CN 68,45 / 61,26 / 66,26 (±0,05), sin mezcla con 98. Se reportan las sensibilidades ZU = C y `MQB` = C. Cuenca fuera del POMCA → **error que lo dice** (prueba). Salida con `estado: provisional` mientras falte el documento de cobertura (prueba). UCS sin HSG en la tabla → **error que nombra la unidad** (prueba con una UCS inventada). Polígono con `SIMB_U_CAR = ZU` y atributos de suelo → error. Cuenca con menos del 99 % cubierto por la fuente de suelo → error que lo dice. **Criterios adicionales (decisión 8):** (a) contraste con HYSOGs250m **cuando esté en disco**: % de área concordante por cuenca y discrepancias de más de un grupo, listadas (mientras no esté, se registra como pendiente); (b) contraste con los CN del componente de hidrología del POMCA Aburrá **si el documento existe**: se registran la ruta y los valores, sin inventar (si no aparece, se registra "documento no encontrado"); (c) la sensibilidad de Qp a ARC I/II/III se reporta en **C4**, con ARC II como valor de diseño |
| **C3-4** Productor de CN espacial | `hf_geo/producir_cn` (nuevo en esta rama): intersección **cobertura × suelo** → CNᵢ por polígono → CN = Σ Aᵢ·CNᵢ / A en AMC II. Salida `cn.json` con unidades, fuentes, SHA, área cubierta y `pct_impermeable_derivado` (**solo informativo**). Si la cobertura o el suelo cubren menos del 99 % de la cuenca → error | La Iguana, V1 y V2 reproducibles (SHA de `cn.json` estable en dos corridas). Σ áreas = área de la cuenca ±0,5 %. Una cuenca fuera de la capa AMVA → error que lo dice. Delta frente a 79,07 explicado por componente (cobertura, HSG, tabla) |
| **C3-5** CN en el motor, sin valor por defecto | `hidroflow_cli.py:503-505`, `hf_hydro_cli.cjs:200-202`, `express-server.js:489-491`: sin valores por defecto 88/15. El CN viene de `cn.json`; `--cn` es una **imposición** registrada (`cn.fuente: usuario` frente a `coberturas_hsg`). **Regla de doble conteo (§6): cuando el CN proviene de C3, el % impermeable ya está en las filas urbanas de TR-55 y `calcCNdinamico` no vuelve a mezclar con CN 98** (fracción impermeable de la mezcla = 0; el % derivado solo se informa en `cn.json`). `--impermeable` solo se acepta junto con `--cn` impuesto; con CN de C3 → **error**. AMC II por defecto declarado en la salida; I y III solo explícitos. Corrige los textos de `hf_hydro_cli.cjs:524`, `:731`. **Admisibilidad combinada (decisión 7 de §7.1):** un `cn.json` con `estado: provisional` (sin documento de fuente de AMVA 2022-2023 o de IDEAM CLC 2020 en disco) **no se usa por defecto**. Solo entra si el usuario lo pide de forma explícita, queda registrado como provisional en la salida y la trazabilidad, y sin él la corrida exige `--cn` impuesto | Corrida sin `cn.json` y sin `--cn` → error que nombra lo que falta. La Iguana con `--cn 88 --impermeable 15`: Q iguales a la línea base (el hash cambia solo por los campos nuevos declarados). Con `cn.json`: `cnEfectivo = CN` (mezcla 0). `--impermeable` con `cn.json` → error. Un `cn.json` provisional **no se toma por defecto**: corrida sin `--cn` y sin aceptación explícita → error que dice que el CN es provisional y por qué (prueba) |
| **C3-6** Validación y deltas | Corridas de La Iguana y V1-V3 con C3-4/C3-5. Tabla Q antes/después atribuida a C3 (y separada de C4) | Delta por cuenca y por Tr, versionado en `docs/hidrologia/`. Sin el texto "88" en la trazabilidad. Pendiente de cotejo con caudales observados o estudios existentes (como en los criterios R4) |

**Orden:** C3-0b → C3-1 → C3-2 → C3-3 → C3-4 → C3-5 → C3-6.
- La parte de cobertura de C3-1 (b) y C3-2 pueden empezar ya.
- C3-0b está cerrada (§4.2), así que C3-3 está **desbloqueada** para cuencas dentro del POMCA.
- Las decisiones de §7.1 están **DECIDIDAS** (2026-12-06). Las de §7.2 siguen abiertas: hay que resolverlas antes de versionar la tabla UCS → HSG, o dejar los valores actuales marcados como `dudoso`.
- El CN de C3 es **provisional** hasta que esté el documento de fuente de la cobertura (decisión 7).
- Si el documento AMVA no aparece antes de C3-4, C3-4 se implementa con CLC 2020.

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
