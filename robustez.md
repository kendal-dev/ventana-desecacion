# ¿Y con otra semilla?

**No cambia el modelo ni resultados.md: mide cuánto se moverían los números con otra semilla.**

Los tres LightGBM se reentrenaron en memoria con `random_state` = 1 a 10 (la 7 es la oficial), con `entrenar()` de `modelo.py` tal cual: las mismas 9161 horas anteriores al 2026-01-01 y los mismos parámetros. La semilla decide qué filas (80 %) y qué rasgos (80 %) ve cada árbol; nada más cambia.
Cada semilla se mide en 2026 (4278 horas, 332 días) igual que `evaluar.py`: a igual cantidad de avisos que la regla fija (892: 485 falsos, 263 perdidos) y que la regla ajustada «igual volumen» (918: 452 falsos, 204 perdidos; `ajustar_regla()` de `evaluar.py`, con los mismos datos de 2024-2025). Las reglas no dependen de la semilla.
Nada se eligió mirando 2026: las diez semillas están todas y no se descarta ninguna.

- Control: la semilla 7 reentrenada en memoria da **exactamente** los números del modelo guardado en `datos/` (406 y 420 falsos): el reentrenamiento reproduce el modelo oficial.

## Resumen

**Para el jurado:** con diez semillas distintas, contra la regla fija el modelo baja los verdes falsos entre 15,3 % y 16,7 % (mediana 16,3 %); contra la regla ajustada, entre 6,0 % y 7,5 % (mediana 6,9 %). Los dos números del README no salen de una semilla con suerte.

| Comparación (2026, a igual cantidad de avisos) | Mínimo | Mediana | Máximo | Semilla oficial (7) |
|---|---|---|---|---|
| Baja de verdes falsos contra la regla fija (892) | 15,3 % | 16,3 % | 16,7 % | 16,3 % |
| Baja de verdes falsos contra la regla ajustada «igual volumen» (918) | 6,0 % | 6,9 % | 7,5 % | 7,1 % |
| Baja de verdes perdidos contra la regla fija | 28,1 % | 30,0 % | 30,8 % | 30,0 % |
| Baja de verdes perdidos contra la regla ajustada | 13,2 % | 15,2 % | 16,7 % | 15,7 % |

- Contra la regla fija: el modelo da menos verdes falsos en **10 de 10** semillas (de 411 a 404 falsos, contra 485 de la regla).
- Contra la regla ajustada: el modelo da menos verdes falsos en **10 de 10** semillas (de 425 a 418 falsos, contra 452 de la regla).
- La semilla oficial queda en el puesto **4 de 10** contra la regla fija (empatada con 4 más) y **3 de 10** contra la regla ajustada (empatada con 1 más); 1 = la que más baja los falsos. No es la semilla que más favorece al modelo.
- ¿Es suerte? El remuestreo por día de `evaluar.py` (5.000 veces) no cruza el cero en **10 de 10** semillas (contra la regla fija). Sigue condicionado a las predicciones de cada semilla y trata los días como independientes.

## Por semilla, contra la regla fija (892 avisos: 485 falsos, 263 perdidos)

| Semilla | Verdes falsos | Baja | Verdes perdidos | Baja | Falsos menos | IC 95 % (remuestreo por día) | Días mejor / peor |
|---|---|---|---|---|---|---|---|
| 1 | 404 | 16,7 % | 182 | 30,8 % | 81 | 19 a 140 | 99 / 44 |
| 2 | 411 | 15,3 % | 189 | 28,1 % | 74 | 12 a 134 | 91 / 46 |
| 3 | 407 | 16,1 % | 185 | 29,7 % | 78 | 15 a 138 | 96 / 47 |
| 4 | 406 | 16,3 % | 184 | 30,0 % | 79 | 18 a 138 | 91 / 46 |
| 5 | 405 | 16,5 % | 183 | 30,4 % | 80 | 17 a 141 | 95 / 46 |
| 6 | 406 | 16,3 % | 184 | 30,0 % | 79 | 16 a 138 | 91 / 45 |
| **7 (oficial)** | 406 | 16,3 % | 184 | 30,0 % | 79 | 16 a 139 | 97 / 47 |
| 8 | 406 | 16,3 % | 184 | 30,0 % | 79 | 16 a 139 | 98 / 46 |
| 9 | 406 | 16,3 % | 184 | 30,0 % | 79 | 18 a 139 | 99 / 46 |
| 10 | 405 | 16,5 % | 183 | 30,4 % | 80 | 19 a 139 | 95 / 45 |

## Por semilla, contra la regla ajustada «igual volumen» (918 avisos: 452 falsos, 204 perdidos)

| Semilla | Verdes falsos | Baja | Verdes perdidos | Baja |
|---|---|---|---|---|
| 1 | 419 | 7,3 % | 171 | 16,2 % |
| 2 | 422 | 6,6 % | 174 | 14,7 % |
| 3 | 420 | 7,1 % | 172 | 15,7 % |
| 4 | 425 | 6,0 % | 177 | 13,2 % |
| 5 | 421 | 6,9 % | 173 | 15,2 % |
| 6 | 421 | 6,9 % | 173 | 15,2 % |
| **7 (oficial)** | 420 | 7,1 % | 172 | 15,7 % |
| 8 | 422 | 6,6 % | 174 | 14,7 % |
| 9 | 422 | 6,6 % | 174 | 14,7 % |
| 10 | 418 | 7,5 % | 170 | 16,7 % |

## Y con el umbral de operación (no es «a igual cantidad de avisos»)

En la operación real manda un umbral fijo. Para cada semilla se eligió como en `modelo.py`: en 2025-H2, con un modelo de esa semilla que no vio 2025-H2 (el oficial es 0,375). Regla fija: 892 avisos, 485 falsos.

| Semilla | Umbral | Avisos en 2026 | Verdes falsos | % de sus verdes que eran falsos | Verdes perdidos |
|---|---|---|---|---|---|
| 1 | 0,371 | 914 | 416 | 45,5 % | 172 |
| 2 | 0,370 | 909 | 417 | 45,9 % | 178 |
| 3 | 0,370 | 907 | 413 | 45,5 % | 176 |
| 4 | 0,373 | 905 | 416 | 46,0 % | 181 |
| 5 | 0,377 | 892 | 405 | 45,4 % | 183 |
| 6 | 0,377 | 896 | 409 | 45,6 % | 183 |
| **7 (oficial)** | 0,375 | 906 | 414 | 45,7 % | 178 |
| 8 | 0,370 | 925 | 427 | 46,2 % | 172 |
| 9 | 0,379 | 895 | 407 | 45,5 % | 182 |
| 10 | 0,371 | 902 | 408 | 45,2 % | 176 |

- Con el umbral de operación: de 892 a 925 avisos y de 45,2 % a 46,2 % de sus verdes falsos, contra 54,4 % de la regla fija.

## Qué no mide

- Solo cambia la semilla. Los datos, los rasgos, los parámetros y el corte de fechas son los mismos: no dice qué pasaría con otro año ni con otra estación.
- Diez semillas son una muestra chica: el mínimo y el máximo podrían ser un poco más anchos con más.
