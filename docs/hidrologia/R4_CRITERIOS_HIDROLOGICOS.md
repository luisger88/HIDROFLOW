# R4 · Criterios hidrológicos del motor HidroFlow

2026-12-06 · Rama `ot-hf-r0-preservacion-motor` (HEAD `64f6ad0`) · Base: `R4_DIAGNOSTICO_VALORES_FIJOS.md`.

## Principio

Ningún parámetro hidrológico de una cuenca puede provenir de otra cuenca ni de un valor por defecto silencioso. Todo valor sale de: (1) la geometría de la propia cuenca, (2) datos regionales con cobertura declarada, o (3) una entrada explícita del usuario, registrada en la salida. Si el dato no existe, el motor se detiene con un error que dice qué falta.

## C1 · Geometría

- Las distancias D8 (`producir_lcp_div.py`) se calculan con la resolución del ráster: `res` en direcciones cardinales y `res·√2` en diagonales.
- Si la celda no es cuadrada o el CRS no está en metros → error explícito.
- Evidencia: la tabla de l.34-35 fija 30,0 m; `longitud_camino` (l.95-104) ya usa `res`. Con ALOS 12,5 m, La Iguana da Lcp_div 37,7 km en lugar de ~15,7 km.

## C2 · Lluvia de diseño (IDF)

- La intensidad de la cuenca se pondera por polígonos de Thiessen de las estaciones IDF: i(D,T) = Σ wₖ·iₖ(D,T), con wₖ = área de la cuenca en el polígono k / área de la cuenca.
- La estación más cercana es el caso particular de un solo polígono (w = 1).
- Si la cuenca queda fuera del dominio de la red de estaciones → error.
- La salida informa las estaciones usadas y sus pesos. El usuario puede imponer una estación; la imposición queda registrada.
- Admisibilidad (Ingeniería BIAR, 2026-12-06): solo se admiten curvas IDF con registro comprobable: entidad responsable de la curva (emisora del documento oficial), estación con código, período de registro, método de ajuste y documento fuente identificado por SHA-256. Una estación sin esos datos no es admisible: no participa en Thiessen ni puede imponerse con --estacion; el motor responde con error indicando qué falta. Los valores ESTIMADA no son admisibles.

## C3 · Escorrentía (SCS-CN)

- CN de la cuenca = Σ Aᵢ·CNᵢ / A, con CNᵢ de las tablas NRCS (TR-55) según cobertura × grupo hidrológico de suelo (HSG).
- Condición de humedad AMC II para diseño; cualquier otra condición es una entrada explícita.
- El % impermeable se deriva de las coberturas y no se suma aparte (evita el doble conteo).
- Fuentes del motor: `mod_12_coberturas`, `producir_hsg`.
- Sin datos de cobertura o suelo para la cuenca → error. El usuario puede imponer un CN; la imposición queda registrada.

- Evidencia: los datos gobernados de La Iguana dan CN 79,07; el motor usaba 88 por defecto.

## C4 · Tormenta de diseño

- Duración D = Tc, redondeada al múltiplo superior de Δt.
- Δt ≤ 0,133·Tc (NRCS, NEH-630 cap. 16) y ≤ el dt de entrada.
- Distribución temporal: la curva EPM vigente del motor (sin cambio en R4).
- Diagnóstico obligatorio en la salida: Qp para D = 0,5·Tc, 1·Tc y 2·Tc. Si el máximo difiere más de 5 % del de D = Tc, se emite una advertencia (la regla no cambia).
- Evidencia: los datos gobernados usan D = Tc; el motor usaba 3 h fijas (Q −7 % a −30 %).

## C5 · Identidad del caso

- Nombre e id vienen de la entrada o se derivan de la coordenada. Prohibido `La_Iguana_PC80` / `iguana_pc80` como valor por defecto.

## C6 · Sin respaldos de otra cuenca

- Se eliminan los respaldos de `hf_hydro_cli.cjs` (50,67 km², 15,67 km, 3142 m, …). Un dato faltante produce un error.

## Regresión y validación

- Las huellas de R2/R3 (`caso_real_001`) pasan a ser **línea base histórica**: prueban reproducibilidad, no corrección hidrológica.
- Cambios esperados en La Iguana: C3 (CN 88 → calculado) y C4 (3 h → Tc). Cada M de R4 informa el delta de cada huella y lo atribuye a su criterio.
- Al cierre de R4 se fija una **línea base R4** para La Iguana (PC80) y las cuencas V1, V2 y V3 del diagnóstico.
- Pendiente: contrastar los resultados con caudales observados o estudios existentes de esas cuencas, si los hay.
