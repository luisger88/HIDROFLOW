# Contraste POMCA de La Iguana (R4-C3-7, decisión 32 (d))

Subcuenca POMCA **Q. LA IGUANÁ (2701-01-076)**: solape 97,00 % de la cuenca HidroFlow y 96,88 % de la subcuenca (criterio ≥ 90 % y ≥ 90 %).
Q POMCA: tabla 83 del Tomo II, **máximos instantáneos anuales** (tabla 81, PDF 263-264; periodos de la tabla 53, PDF 207). Sin conversión a pico.
Q HidroFlow: corrida nueva con métodos de diseño (D = Tc = 96,30 min, Δt por convergencia = 1,50 min, HU NEH-630, tabla 4 EPM, IDF por Thiessen, ARC II).

| Tr (años) | Q POMCA (m³/s) | Q CN C3 69,15 (m³/s) | Razón | Dif. % | Adv. | Q CN 88 (m³/s) | Razón | Dif. % | Adv. |
|---|---|---|---|---|---|---|---|---|---|
| 2,33 | 8,45 | 32,69 | 3,869 | +286,9 | sí | 168,71 | 19,966 | +1896,6 | sí |
| 5 | 11,09 | 51,84 | 4,675 | +367,5 | sí | 213,05 | 19,211 | +1821,1 | sí |
| 10 | 13,28 | 69,59 | 5,240 | +424,0 | sí | 250,30 | 18,848 | +1784,8 | sí |
| 25 | — (el POMCA no publica Tr 25) | 94,46 | — | — | — | 298,55 | — | — | — |
| 50 | 18,22 | 114,50 | 6,284 | +528,4 | sí | 335,05 | 18,389 | +1738,9 | sí |
| 100 | 20,37 | 135,60 | 6,657 | +565,7 | sí | 371,72 | 18,249 | +1724,9 | sí |

Advertencia: razón fuera de [0,5; 2] (`HF_CN_CONDICIONES_D31` (d)). Todas las filas comparables quedan fuera, con los dos CN.

V1 y V2: `no_disponible_demostrado` (V1: 98,77 % de la cuenca en Q. LA PRESIDENTA, que es 37,11 % de esa subcuenca; V2: 98,54 % en Q. SANTA ELENA, 77,66 % de la subcuenca). Sin tabla de contraste.

Fuente: `contraste_pomca_c3_7.json` (mismo directorio); dato `HF_POMCA_CAUDALES_MAX` sha256_contenido `4e43c1d7…`.
