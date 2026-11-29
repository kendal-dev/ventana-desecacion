# Resultados

Medido en 2026: **332 días, 4278 horas de trabajo** (06:00 a 18:00) que el modelo nunca vio.
Entrenado con 9161 horas anteriores al 2026-01-01. Umbrales del modelo (0,375 y cauto) y de las reglas ajustadas elegidos con datos anteriores a 2026.
Las filas «a igual cantidad de avisos» son una comparación retrospectiva: toman del modelo tantas horas como avisos dio la regla en 2026 (usan la cantidad, no si acertaron). En la operación real manda el umbral fijo 0,375.
Verdad: estación real del aeropuerto Viru Viru (METAR SLVR, Warnes). Pronóstico: Open-Meteo, emitido la víspera.
Matiz: `_previous_day1` es el pronóstico hecho 24 h antes de **cada hora**, no una sola emisión por día; afecta igual a la regla y al modelo.

Horas aptas de verdad en 2026: 670 de 4278 (15.7 %).

## 1. La decisión completa: ¿esta hora es apta?

| Enfoque | Verdes dados | Verdes falsos | % de sus verdes que eran falsos | Verdes perdidos | % de las aptas que perdió |
|---|---|---|---|---|---|
| Persistencia: mañana igual que hoy a la misma hora (estación, sin IA) | 658 | 475 | 72.2 % | 487 | 72.7 % |
| Regla fija (sin IA) | 892 | 485 | 54.4 % | 263 | 39.3 % |
| Modelo, a igual cantidad de avisos que la regla fija | 892 | 406 | 45.5 % | 184 | 27.5 % |
| Regla prudente (sin IA) | 646 | 322 | 49.8 % | 346 | 51.6 % |
| Modelo, a igual cantidad de avisos que la regla prudente | 646 | 259 | 40.1 % | 283 | 42.2 % |
| Modelo, umbral 0.375 (elegido en 2025) | 906 | 414 | 45.7 % | 178 | 26.6 % |
| Modelo, umbral cauto 0.466 (elegido en 2025) | 643 | 258 | 40.1 % | 285 | 42.5 % |

- **Verde falso:** dijo «apta» y no lo era (el producto se lava o hay deriva). Es el error caro.
- **Verde perdido:** dijo «no apta» y sí lo era (se perdió una ventana buena).
- Persistencia: en 37 horas no hay dato del día anterior y cuentan como «no apta». Solo en las 4241 horas con dato: persistencia 475 falsos de 658 avisos, regla fija 483 de 888, modelo 406 de 891.
- A igual cantidad de avisos que la regla fija, el modelo baja los verdes falsos 16.3 % (485 → 406) y los perdidos 30.0 %.
- A igual cantidad que la regla prudente: verdes falsos 19.6 % menos (322 → 259).

## 1 bis. La línea base que más duele: la regla con umbrales ajustados (sin IA)

Los umbrales se buscaron en una grilla **solo con 2024-2025**; 2026 no se miró para elegirlos. El resultado depende del criterio, así que van los tres.

| Enfoque | Verdes dados | Verdes falsos | % de sus verdes que eran falsos | Verdes perdidos | % de las aptas que perdió |
|---|---|---|---|---|---|
| Regla ajustada en 2024-2025, criterio «igual volumen» (sin IA) | 918 | 452 | 49.2 % | 204 | 30.4 % |
| Modelo, a igual cantidad de avisos que esa regla | 918 | 420 | 45.8 % | 172 | 25.7 % |
| Regla ajustada en 2024-2025, criterio «menos errores» (sin IA) | 649 | 283 | 43.6 % | 304 | 45.4 % |
| Modelo, a igual cantidad de avisos que esa regla | 649 | 261 | 40.2 % | 282 | 42.1 % |
| Regla ajustada en 2024-2025, criterio «F1» (sin IA) | 1339 | 754 | 56.3 % | 85 | 12.7 % |
| Modelo, a igual cantidad de avisos que esa regla | 1339 | 747 | 55.8 % | 78 | 11.6 % |

- Criterio «igual volumen» (lluvia < 2 mm en 6 h, viento 1-11 km/h, Delta T 3-10): el modelo baja los verdes falsos 7.1 % (452 → 420) y los perdidos 15.7 % (204 → 172).
- Criterio «menos errores» (lluvia < 0.5 mm en 6 h, viento 0-10 km/h, Delta T 3-8): el modelo baja los verdes falsos 7.8 % (283 → 261) y los perdidos 7.2 % (304 → 282).
- Criterio «F1» (lluvia < 2 mm en 6 h, viento 0-12 km/h, Delta T 2-10): el modelo baja los verdes falsos 0.9 % (754 → 747) y los perdidos 8.2 % (85 → 78).

- **Lo que decimos:** 16.3 % menos verdes falsos contra la regla de manual; ~7 % contra una regla ajustada con la misma cantidad de avisos.
- Con la regla más permisiva (criterio F1, avisa en ~31 % de las horas) el modelo casi no mejora. No sabemos por qué: no está medido.

## 2. Condición por condición: ¿quién acierta más?

| Condición | Regla fija acierta | Modelo acierta | Diferencia |
|---|---|---|---|
| 6 h sin lluvia | 68.4 % | 85.5 % | +17.1 puntos |
| Viento entre 3 y 12 km/h | 76.5 % | 82.2 % | +5.7 puntos |
| Delta T entre 2 y 10 | 84.0 % | 85.9 % | +1.9 puntos |

Referencia tonta (decir siempre lo más común): 6 h sin lluvia 82.7 % · Viento entre 3 y 12 km/h 68.7 % · Delta T entre 2 y 10 68.1 %.

- En «6 h sin lluvia» la regla fija queda **por debajo** de decir siempre «no llueve». No es un error de cuenta: compara los milímetros de un modelo global con el «llovió sí / no» de una estación. Explicación probable (sin medir): el modelo global pronostica lloviznas que la estación no reporta. El modelo local aprende esa diferencia.

Error medio del viento del pronóstico crudo contra la estación: 3.5 km/h (sesgo -2.0 km/h, a 2 m).

## 2 bis. ¿Es suerte? (a igual cantidad de avisos que la regla fija)

- El modelo da 79 verdes falsos menos en 2026. Remuestreando los días 5.000 veces, el intervalo del 95 % va de 16 a 139: no cruza el cero. Ojo: el intervalo está condicionado a estas predicciones y trata los días como independientes.
- Día por día: mejor en 97 días, igual en 188, peor en 47.

## 3. Mes por mes (a igual cantidad de avisos que la regla fija): dónde gana y dónde pierde

| Mes | Falsos regla | Falsos modelo | Perdidos regla | Perdidos modelo | |
|---|---|---|---|---|---|
| 2026-01 | 42 | 45 | 35 | 15 | el modelo pierde |
| 2026-02 | 36 | 28 | 25 | 15 |  |
| 2026-03 | 27 | 48 | 45 | 26 | el modelo pierde |
| 2026-04 | 69 | 54 | 28 | 18 |  |
| 2026-05 | 55 | 41 | 23 | 11 |  |
| 2026-06 | 66 | 39 | 28 | 27 |  |
| 2026-07 | 32 | 17 | 6 | 13 |  |
| 2026-08 | 48 | 43 | 23 | 18 |  |
| 2026-09 | 33 | 35 | 14 | 7 | el modelo pierde |
| 2026-10 | 39 | 30 | 28 | 29 |  |
| 2026-11 | 38 | 26 | 8 | 5 |  |

## 4. Los 10 casos

| # | Fecha | Horas aptas reales | Falsos regla | Falsos modelo | Perdidos regla | Perdidos modelo |
|---|---|---|---|---|---|---|
| 1 | 15/08/2026 | 1 | 0 | 0 | 1 | 1 |
| 3 | 14/06/2026 | 0 | 0 | 0 | 0 | 0 |
| 4 | 19/03/2026 | 8 | 2 | 1 | 5 | 5 |
| 5 | 13/03/2026 | 1 | 1 | 3 | 0 | 0 |
| 6 | 10/02/2026 | 1 | 5 | 0 | 0 | 1 |
| 7 | 25/11/2026 | 0 | 0 | 2 | 0 | 0 |
| 8 | 30/10/2026 | 0 | 11 | 9 | 0 | 0 |
| 9 | 15/01/2026 | 0 | 0 | 0 | 0 | 0 |
| 10 | 25/02/2026 | 8 | 0 | 0 | 8 | 5 |

El caso 2 (26/11/2025) cae en el período de entrenamiento: no se mide.

## 5. Días para la demo

- Donde más gana el modelo (menos verdes falsos que la regla): 15/06/2026 (9 contra 2), 12/06/2026 (9 contra 2), 18/02/2026 (6 contra 1).
- Donde más pierde: 05/04/2026 (3 contra 10), 29/03/2026 (2 contra 9).

## Límites

- Una sola estación (aeropuerto, a unos 35 km de Montero). En otro lote el viento y la lluvia cambian.
- El METAR da el viento en nudos enteros y la lluvia como «llovió / no llovió», sin milímetros.
- Son menos de tres años de datos, con un solo verano completo de entrenamiento.
- Los umbrales (3-12 km/h, Delta T 2-10, 6 h sin lluvia) son de guías argentinas (INTA) y de la etiqueta; no hallamos una guía boliviana.
