# R4-C3-0 · Diagnóstico del CN (criterio C3)

2026-12-06 · Rama `ot-hf-r4-valores-fijos` · HEAD = origin = `dd93a5e` (verificado) · **Solo diagnóstico: ningún archivo de código modificado.**
Base: `R4_CRITERIOS_HIDROLOGICOS.md` (C3, y la admisibilidad de C2 aplicada por analogía: fuente identificada y verificable), `R4_DIAGNOSTICO_VALORES_FIJOS.md` (§2.4, §4.2).

## Respuesta corta

- **Hoy el motor no calcula el CN:** usa `--cn 88` y `--impermeable 15` por defecto y mezcla con CN 98. El CN efectivo es 89,5 en cualquier cuenca (§1).
- **`mod_12_coberturas` existe pero ningún flujo lo llama**, y aunque se llamara, solo produce porcentajes de 8 clases: no cruza con suelo ni produce CN (§2.1).
- **`producir_hsg.py` y `producir_cn.py` no están en esta rama.** Viven en `D:\HidroFlow`: el primero sin versionar y el segundo versionado en otra rama (`57633c8`) (§2.2-2.3).
- **El CN 79,07 de La Iguana no es admisible bajo C3.** Sale de `coberturas96_wgs84.shp` (cobertura de 1996, sin entidad ni escala identificadas, material de un curso de SIG) y de una **distribución global** de HSG (SoilGrids 0-5 cm, textura, recuadro de La Iguana) aplicada a todas las coberturas sin cruce espacial. **Es reproducible** (79,06 con la cuenca actual), pero no es correcto como dato (§3).
- **Cobertura (decisión §4.0):** la candidata principal es la capa AMVA `Coberturas_2022_2023.shp` (CORINE nivel 3, 33 clases en el dominio). Está en el disco, cubre el **86,1 % del dominio IDF** y más del 99,6 % de La Iguana, V1 y V2. Su admisibilidad está **PENDIENTE** del documento de fuente del AMVA. El respaldo admisible es **IDEAM CLC 2020 1:100.000**: misma leyenda y mismo mapeo. `coberturas96` queda como histórica y Esri 2024 como contraste (§4.1).
- **Suelos (decisión §4.0): PENDIENTE de C3-0b.** Candidata principal: POMCA Aburrá (capa `Suelo`). Respaldo: IGAC `ANTIOQUIA_SUELOS_VF`. Contraste: HYSOGs250m. Las tres fuentes locales están **solo en la nube de OneDrive** y no se leyeron. HYSOGs250m no está en el disco (§4.2). **Por eso aún no se puede calcular un CN admisible (§7).**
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
| Suelo | **POMCA Aburrá** (`GDB_POMCA_2701_01.gdb`, capa `Suelo`) | **IGAC `ANTIOQUIA_SUELOS_VF`**, 1:100.000 | HYSOGs250m | SoilGrids 0-5 cm (`HF_HSG_001`) | **PENDIENTE de C3-0b**: la elección final se toma con los datos en el disco (§4.2) |

### 4.1 Cobertura

| Dataset | Ruta | CRS | Año | Escala / resol. | Clases | Extensión | Metadato de fuente | ¿Admisible? |
|---|---|---|---|---|---|---|---|---|
| **AMVA Coberturas 2022-2023** (primaria candidata) | `D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\Ortofoto2021_Cobertura2022_23\Coberturas_22_23\Coberturas_2022_2023.shp` (local) | EPSG:3116 (MAGNA Colombia Bogotá) | 2022-2023 (exportada el 2023-09-19) | No declarada. La carpeta la asocia a la Ortofoto 2021 | **CORINE Land Cover Colombia, nivel 3** (`N1/N2/N3_COBERT`, código en `OBSERV`, p. ej. "1.1.1 Tejido urbano continuo"). 33 clases en el dominio | 10 municipios del Valle de Aburrá (campo `Ciudad`). **86,1 % del dominio IDF** (858 de 996 km²). La Iguana 99,99 %, V1 99,81 %, V2 99,65 % | `.shp.xml` **solo con linaje** (127 procesos de ArcGIS): 2022-11 "Coberturas_con_suelos" / "Calculo_CN" (campos A/B/C/D y CN, después borrados), 2023-08 en `D:\AFORO\…`, 2023-09 en `E:\ControlyVigilancia\…`. **Sin entidad, autor, escala ni método.** Documento acompañante en la carpeta: solo `ortofoto en formato GeoTIFF con datos multiespectrales.docx` | **Pendiente.** Fuente probable: AMVA (control y vigilancia). Falta el documento que fije entidad, escala, fecha, insumo y método |
| SHA-256 | `.shp 1b9f4262…62065a` · `.dbf cb4637f9…9a09f5` · `.shx 19445f90…a4608` · `.prj a214f5f3…cefd4` · `.cpg 3ad3031f…9824` · `.shp.xml cba8c4e6…08746` | | | | | | | |
| Cobertura_18N 2024 (contraste) | `D:\Google earth\Cobertura_18N_20240101-20241231.tif` (local, 214 MB). Copia idéntica `…-DESKTOP-P9LJHOT.tif` y otra en OneDrive | EPSG:32618 | 2024 (anual) | **10 m** | 8 valores en el dominio: 1, 2, 4, 5, 7, 8, 10, 11. Coincide con la leyenda **Esri / Impact Observatory Sentinel-2 LULC** (agua, árboles, vegetación inundada, cultivos, construido, suelo desnudo, nubes, pastizal). **No es CORINE** | Tesela completa de la zona 18N (0-8° N): **100 % del dominio IDF** | Sin metadato (solo `AREA_OR_POINT`). Identificación por nombre de archivo y leyenda. SHA-256 `421a99e4…a28ad17f` | **Pendiente.** Fuente pública verificable (Esri Living Atlas, CC BY 4.0), pero hace falta registrar la descarga (URL, versión, fecha). Las clases no sirven para TR-55: no distingue densidad urbana ni condición |
| Coberturas de la Tierra 2023 SI 1:25.000 | `…\Ortofoto2021_Cobertura2022_23\Coberturas_de_la_Tierra_2023_SI_Escala_1_25000\*.shp` | — | 2023 | 1:25.000 | — | **No verificada** | El linaje del `.shp.xml` apunta a **SINCHI** (`C:\sinchi\…`, `MonAmbTemas202325K`): monitoreo amazónico. Probablemente **no cubre el Aburrá** | `.shp` y `.dbf` **solo en la nube**: no se leyeron. No se usa |
| **IDEAM CLC 2020** (respaldo) | **No está en el disco** (no apareció en las búsquedas por nombre `corine/clc/cobert`) | — | 2020 | 1:100.000 | CORINE Land Cover Colombia, nivel 3 (misma leyenda que la capa AMVA) | Nacional: cubre todo el dominio IDF | Documento oficial IDEAM | **Sí** (entidad oficial y metodología publicada). Hay que descargarla y registrar URL, fecha y SHA-256 |
| `coberturas96_wgs84.shp` (histórica) | `D:\SIG Colombia\Coberturas\` | EPSG:4326 | 1996 | No declarada | ~40 clases propias | Colombia | Ver §3 | **No.** Solo como origen histórico del 79,07 |

### 4.2 Suelos — **PENDIENTE de C3-0b**

> **PENDIENTE de C3-0b.** Las tres fuentes de suelos están solo en la nube de OneDrive y no se abrieron. El usuario las copiará, con manifiesto SHA-256, a `D:\HidroFlow\01_DEM_HIDRO\SUELOS_*`. En **C3-0b**, con los datos en el disco, se inspecciona la capa `Suelo` del POMCA (CRS, escala, campos de textura, drenaje y profundidad, extensión frente al dominio IDF, metadatos `Suelo.pdf` y `_13_SUELOS.pdf`) y la de respaldo IGAC. Se decide la fuente final y se fija la regla HSG (NEH-630 cap. 7). Esta sección, la parte de suelo de §5.2, §7 y C3-3 se cierran en C3-0b. Lo de abajo es solo lo que se pudo ver sin abrir los archivos.

| Fuente | Archivos | Tamaño | Solo en la nube |
|---|---|---|---|
| `GDB_POMCA_2701_01.gdb` | 1.386 | 1.602,7 MB | 1.363 |
| POMCA `7 METADATOS\GBD_POMCA\PDF` (incluye `Suelo.pdf`, `_13_SUELOS.pdf`) | 113 | 33,9 MB | 112 |
| `ANTIOQUIA_SUELOS_VF\ANTIOQUIA_SUELOS_VF` | 6 | 52,4 MB | 6 |
| `Suelos_Zonificación_Tierras.gdb` | 54 | 0,2 MB | 54 |

| Fuente | Ruta | Estado en disco | Leída | Qué se sabe |
|---|---|---|---|---|
| **POMCA Aburrá** (prioridad 1) | `D:\OneDrive - AREA METROPOLITANA DEL VALLE DE ABURRA\POMCA Aburra-Plan de Ordenacion y Manejo de la Cuenca Hidrográfica\ANEXO_CARTOGRAFICO\ABURRÁ\1GDB\GDB_POMCA_2701_01.gdb` | **1.363 de 1.386 archivos solo en la nube** (1,6 GB, atributo "disponible bajo demanda"). Las otras GDB (`Cuenca_2701_01_MSB*.gdb`, `GDB_ADICIONALES.gdb`, `PROSPECTIVA_ZONIFICACION_ABURRA.gdb`, …) tampoco están locales | **No** | `pyogrio.list_layers` ve el catálogo: capas `Suelo`, `PuntoMuestreoSuelo`, `MuestreoSueloFisicasTB`, `MuestreoSueloQuimicasTB`, `CapacidadUsoTierra`, `CoberturaTierra_UsoActual`, `ConflictoUsoSuelo`, … CRS: MAGNA-SIRGAS Colombia Bogotá (compuesto). **Todas dan 0 registros**: las tablas no se pueden leer sin descargarlas. Los campos y la extensión **no se pudieron leer**. Los metadatos `7 METADATOS\GBD_POMCA\PDF\Suelo.pdf` y `_13_SUELOS.pdf` también están solo en la nube |
| IGAC Antioquia (contraste) | `…\CURSO ArcGIS\ArcGis Basico\ANTIOQUIA_SUELOS_VF\ANTIOQUIA_SUELOS_VF\ANTIOQUIA_SUELOS_VF.shp` (+ `.dbf` 11,5 MB, `.shp.xml`) | **Todo solo en la nube** | **No** | Nada (fuente, escala, año y campos sin leer). Está en una carpeta de curso: habrá que verificar su procedencia IGAC |
| `Suelos_Zonificación_Tierras.gdb` | `…\Documentos\ArcGIS\Projects\Suelos_Zonificación_Tierras\` | 54 archivos (0,2 MB), **todos en la nube** | **No** | Nada |
| HYSOGs250m | — | **No existe** en `D:\`, ni en `C:\Users\User\{Documents,Downloads,Desktop}` (búsqueda por nombre con `hysog` sobre `.tif/.zip/.shp/.gpkg/.vrt`). La búsqueda en `E:\`/`F:\` se interrumpió | — | Hay que descargarla: ORNL DAAC, DOI `10.3334/ORNLDAAC/1566` |
| SoilGrids | — | No hay copia local. `producir_hsg.py` la lee por red | — | Fuente identificable (ISRIC, CC BY 4.0). No admisible tal como se usó (§2.2) |

**Ninguna fuente de suelos trae, en lo leído, un campo de grupo hidrológico.** Si la capa `Suelo` del POMCA sigue la estructura IGAC de unidades cartográficas (UCS, perfil modal, textura, drenaje natural, profundidad efectiva), el HSG **hay que asignarlo** con la regla NEH-630 cap. 7. Eso se comprueba solo al tener los datos locales.

---

## 5. CN ponderado y % impermeable para La Iguana, V1 y V2

Cuencas delimitadas con `hf_geo.cli delimitar` (DEM Copernicus GLO30, mismo comando que R4-M0) en una carpeta temporal. Áreas: **50,6718 / 5,0202 / 35,1171 km²**, iguales a la línea base. `mod_12_coberturas.ejecutar` se usó **sin modificar** con la capa AMVA.

**No se puede dar un CN admisible:** falta el HSG (§4.2). En su lugar se reporta:
- el método histórico del 79,07;
- una **envolvente** con HSG uniforme (todo B, todo C, todo D) sobre la cobertura AMVA, con la tabla del catálogo (Urbano = fila residencial, Pastos = condición buena).

La envolvente es **ilustrativa y no se puede adoptar**.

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

## 7. Qué falta (el diagnóstico se detiene aquí) — suelos **PENDIENTE de C3-0b**

| Falta | Fuente oficial que lo cubre | Cómo obtenerlo en este equipo |
|---|---|---|
| **Suelos 1:100.000 con atributos para asignar HSG** (textura del perfil modal, drenaje natural, profundidad efectiva o capa restrictiva) | **POMCA río Aburrá (capa `Suelo`, GDB `GDB_POMCA_2701_01.gdb`)**, construida sobre el Estudio General de Suelos IGAC. Contraste: IGAC Antioquia (`ANTIOQUIA_SUELOS_VF`) | En el Explorador: clic derecho en `…\POMCA Aburra-…\ANEXO_CARTOGRAFICO\ABURRÁ\1GDB\GDB_POMCA_2701_01.gdb` y en `…\7 METADATOS\GBD_POMCA\PDF\` → **"Mantener siempre en este dispositivo"** (unos 1,6 GB). Lo mismo con `ANTIOQUIA_SUELOS_VF\` y `Suelos_Zonificación_Tierras.gdb`. Luego se repite §4.2 |
| HSG de contraste | **HYSOGs250m** (ORNL DAAC, DOI `10.3334/ORNLDAAC/1566`) | Descarga del usuario. Registrar URL, versión, fecha y SHA-256 |
| Cobertura de respaldo (si no aparece el documento AMVA) | **IDEAM CLC 2020, 1:100.000** | Descarga del usuario desde los geoservicios del IDEAM. Registrar URL, fecha y SHA-256 |
| Documento de fuente de la cobertura AMVA 2022-2023 | AMVA (Subdirección / Control y Vigilancia): entidad, insumo (¿Ortofoto 2021?), escala, metodología CORINE Colombia (IDEAM 2010), fecha | Pedirlo al AMVA. Opcional: el producto "Calculo_CN / Coberturas_con_suelos" (2022-11) de su linaje, como contraste independiente |
| Registro de descarga del ráster 2024 | Esri Living Atlas, *Sentinel-2 10m Land Use/Land Cover* (Impact Observatory) | Anotar versión y URL de descarga |
| Cobertura del 13,9 % del dominio IDF fuera de la capa AMVA | IDEAM CLC 2020 (la misma descarga de arriba) | — |

No se calculó ningún CN "candidato" con fuentes no admisibles más allá de la envolvente ilustrativa de §5.2.

---

## 8. Propuesta de unidades C3

Fuentes según las decisiones de §4.0:
- **Cobertura:** AMVA 2022-2023 (principal, admisibilidad pendiente del documento AMVA). **Respaldo: IDEAM CLC 2020 1:100.000** (misma leyenda y mapeo). Contraste: Esri 2024. Histórica: `coberturas96`.
- **Suelos:** POMCA Aburrá, capa `Suelo` (principal). Respaldo: IGAC `ANTIOQUIA_SUELOS_VF` 1:100.000. Contraste: HYSOGs250m. Regla HSG documentada según **NRCS NEH-630 cap. 7**. La elección final se hace en **C3-0b**.

Regla común de R4: una unidad, un commit. Caso de control: La Iguana con `--cn 88 --amc II --impermeable 15` explícitos; los Q siguen iguales mientras la unidad no declare un cambio.

| Unidad | Alcance | Criterio de aceptación |
|---|---|---|
| **C3-0b** Diagnóstico de suelos con datos en el disco (sin código) | Inspeccionar las copias del usuario en `D:\HidroFlow\01_DEM_HIDRO\SUELOS_*` (verificar su manifiesto SHA-256). POMCA `Suelo`: CRS, escala, campos (textura, drenaje, profundidad, ¿HSG?), extensión frente al dominio IDF, metadatos `Suelo.pdf` / `_13_SUELOS.pdf`. Lo mismo para IGAC `ANTIOQUIA_SUELOS_VF`. Prueba de HYSOGs250m si ya está descargada | §4.2 de este documento cerrado, con la fuente elegida (POMCA o IGAC) y su admisibilidad. Atributos disponibles para la regla NEH-630 identificados por campo. Cobertura del dominio IDF en %. Sin commit de código |
| **C3-1** Admisibilidad de fuentes y corrección del catálogo TR-55 (datos + documento, sin motor) | (a) Manifiesto versionado (`datos_gobernados/HF_FUENTES_CN.json`) con, para cada fuente: entidad responsable, documento fuente (SHA-256), escala o resolución, año, CRS y SHA-256 de cada archivo. Mismo esquema de admisibilidad que la red IDF (C2). (b) **Corrección de la fila de cultivos del catálogo** (§2.4): los valores 62/71/78/81 son los de *contoured & terraced, good* y están etiquetados como "hilera recta, buena". Se re-etiquetan, y la fila de hilera recta toma 67/78/85/89 (TR-55 Tabla 2-2b); hidrología decide cuál se aplica a cada clase. Agua = 98 (no 100, fuera de `CN_MAX`) | Cobertura AMVA o **CLC 2020** (si el documento AMVA no aparece) y la fuente de suelo de C3-0b con todos los campos llenos y SHA verificables. Una fuente sin entidad o sin documento queda `admisible: false` y el validador la rechaza (prueba). `coberturas96` registrada como `historica` y Esri 2024 como `contraste`. La tabla corregida cita tabla, fila y condición de TR-55 (1986) para cada valor |
| **C3-2** Tabla CORINE N3 → TR-55 | Tabla versionada que asigna **cada** clase CORINE N3 a una fila exacta de TR-55 del catálogo corregido en C3-1 (tabla, fila, condición y % impermeable implícito). Vale igual para la capa AMVA y para CLC 2020 (misma leyenda). Zonas verdes, recreativas y minería **no** son "Urbano". Tejido urbano continuo y discontinuo van a filas distintas. Sustituye la reclasificación por subcadena de `mod_12` | Las 33 clases N3 del dominio (y las de CLC 2020 que toquen el dominio) tienen fila. Una clase no mapeada → **error** (sin `"Desconocido"`, sin respaldo a "Cultivos"). Cada valor se puede verificar contra TR-55 (1986) |
| **C3-3** HSG desde IGAC 1:100.000 (regla NEH-630 cap. 7) — **PENDIENTE de C3-0b** | Productor que, por unidad cartográfica de suelo, asigna A/B/C/D con la tabla 7-1 de NEH-630 (Ksat de la capa menos permeable, profundidad a capa impermeable y a nivel freático; los grupos duales A/D, B/D y C/D se resuelven como D, por suelo no drenado). Ksat a partir de textura y drenaje del perfil modal con tabla documentada. Salida espacial (polígonos con HSG), no una distribución | Cada UCS que toca La Iguana, V1, V2 y V3 tiene HSG con la regla y los atributos usados. Contraste con HYSOGs250m: % del área concordante por cuenca, y las discrepancias de más de un grupo, listadas. UCS sin atributos suficientes → error que nombra la unidad |
| **C3-4** Productor de CN espacial | `hf_geo/producir_cn` (nuevo en esta rama): intersección **cobertura × suelo** → CNᵢ por polígono → CN = Σ Aᵢ·CNᵢ / A en AMC II. Salida `cn.json` con unidades, fuentes, SHA, área cubierta y `pct_impermeable_derivado` (**solo informativo**). Si la cobertura o el suelo cubren menos del 99 % de la cuenca → error | La Iguana, V1 y V2 reproducibles (SHA de `cn.json` estable en dos corridas). Σ áreas = área de la cuenca ±0,5 %. Una cuenca fuera de la capa AMVA → error que lo dice. Delta frente a 79,07 explicado por componente (cobertura, HSG, tabla) |
| **C3-5** CN en el motor, sin valor por defecto | `hidroflow_cli.py:503-505`, `hf_hydro_cli.cjs:200-202`, `express-server.js:489-491`: sin valores por defecto 88/15. El CN viene de `cn.json`; `--cn` es una **imposición** registrada (`cn.fuente: usuario` frente a `coberturas_hsg`). **Regla de doble conteo (§6): cuando el CN proviene de C3, el % impermeable ya está en las filas urbanas de TR-55 y `calcCNdinamico` no vuelve a mezclar con CN 98** (fracción impermeable de la mezcla = 0; el % derivado solo se informa en `cn.json`). `--impermeable` solo se acepta junto con `--cn` impuesto; con CN de C3 → **error**. AMC II por defecto declarado en la salida; I y III solo explícitos. Corrige los textos de `hf_hydro_cli.cjs:524`, `:731` | Corrida sin `cn.json` y sin `--cn` → error que nombra lo que falta. La Iguana con `--cn 88 --impermeable 15`: Q iguales a la línea base (el hash cambia solo por los campos nuevos declarados). Con `cn.json`: `cnEfectivo = CN` (mezcla 0). `--impermeable` con `cn.json` → error |
| **C3-6** Validación y deltas | Corridas de La Iguana y V1-V3 con C3-4/C3-5. Tabla Q antes/después atribuida a C3 (y separada de C4) | Delta por cuenca y por Tr, versionado en `docs/hidrologia/`. Sin el texto "88" en la trazabilidad. Pendiente de cotejo con caudales observados o estudios existentes (como en los criterios R4) |

**Orden:** C3-0b → C3-1 → C3-2 → C3-3 → C3-4 → C3-5 → C3-6.
- La parte de cobertura de C3-1 (b) y C3-2 pueden empezar ya, sin esperar a C3-0b.
- C3-3 está **bloqueada** hasta cerrar C3-0b.
- Si el documento AMVA no aparece antes de C3-4, C3-4 se implementa con CLC 2020.

---

## 9. Estado del repositorio y evidencia

- No se modificó ningún archivo de código ni de datos. Archivos nuevos: este documento y la carpeta `docs/hidrologia/R4_C3/` (scripts y salidas pequeñas; ver su `README.md` para reproducir 79,06 y la tabla de grupos B/C/D).
- No se escribió en `D:\HidroFlow`. Solo se **leyeron**: `01_DEM_HIDRO\00_BASE\DEM_Copernicus_GLO30_Aburra.tif`, `07_TOOLBOX\hf_geo\{producir_hsg.py, producir_cn.py, hsg1.txt, cn1.txt}`, `07_TOOLBOX\datos_gobernados\*`, `docs\governance\*CN*|*COVER*|*SOIL*|*HSG*|*SUELOS*`.
- No se descargó ningún archivo de OneDrive: las fuentes que están solo en la nube quedaron sin leer.
- Evidencia copiada a `docs/hidrologia/R4_C3/`: `calcular_c3.py`, `inspeccionar_capas.py`, `salidas/resultados_c3.json`, `salidas/m12/coberturas_{IGUANA,V1,V2}.json`, `salidas/parametros_{IGUANA,V1,V2}.json`. No se copiaron rásters, shapefiles ni GeoJSON: las cuencas se regeneran con `hf_geo.cli delimitar` y se verifican por SHA-256 (README).
- La parte de suelos/HSG queda **PENDIENTE de C3-0b** (§4.2).
