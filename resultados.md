# Resultados

Medido en 2026: **332 días, 4280 horas de trabajo** (06:00 a 18:00) que el modelo nunca vio.
Entrenado con 9161 horas anteriores al 2026-01-01. Umbrales elegidos en 2025, no en 2026.
Verdad: estación real del aeropuerto Viru Viru (METAR SLVR, Warnes). Pronóstico: Open-Meteo, emitido la víspera.

Horas aptas de verdad en 2026: 670 de 4280 (15.7 %).

## 1. La decisión completa: ¿esta hora es apta?

| Enfoque | Verdes dados | Verdes falsos | % de sus verdes que eran falsos | Verdes perdidos | % de las aptas que perdió |
|---|---|---|---|---|---|
| Regla fija (sin IA) | 892 | 485 | 54.4 % | 263 | 39.3 % |
| Modelo, mismos verdes que la regla fija | 892 | 405 | 45.4 % | 183 | 27.3 % |
| Regla prudente (sin IA) | 646 | 323 | 50.0 % | 347 | 51.8 % |
| Modelo, mismos verdes que la regla prudente | 646 | 261 | 40.4 % | 285 | 42.5 % |
| Modelo, umbral 0.375 (elegido en 2025) | 907 | 414 | 45.6 % | 177 | 26.4 % |
| Modelo, umbral cauto 0.467 (elegido en 2025) | 644 | 259 | 40.2 % | 285 | 42.5 % |

- **Verde falso:** dijo «apta» y no lo era (el producto se lava o hay deriva). Es el error caro.
- **Verde perdido:** dijo «no apta» y sí lo era (se perdió una ventana buena).
- A igual cantidad de verdes que la regla fija, el modelo baja los verdes falsos 16.5 % (485 → 405) y los perdidos 30.4 %.
- A igual cantidad que la regla prudente: verdes falsos 19.2 % menos (323 → 261).

## 2. Condición por condición: ¿quién acierta más?

| Condición | Regla fija acierta | Modelo acierta | Diferencia |
|---|---|---|---|
| 6 h sin lluvia | 68.5 % | 86.0 % | +17.5 puntos |
| Viento entre 3 y 12 km/h | 76.3 % | 82.0 % | +5.7 puntos |
| Delta T entre 2 y 10 | 83.9 % | 85.6 % | +1.7 puntos |

Referencia tonta (decir siempre lo más común): 6 h sin lluvia 82.9 % · Viento entre 3 y 12 km/h 69.0 % · Delta T entre 2 y 10 68.0 %.

Error medio del viento del pronóstico crudo contra la estación: 3.6 km/h (sesgo -2.1 km/h, a 2 m).

## 3. Mes por mes (mismos verdes que la regla fija): dónde gana y dónde pierde

| Mes | Falsos regla | Falsos modelo | Perdidos regla | Perdidos modelo | |
|---|---|---|---|---|---|
| 2026-01 | 42 | 46 | 35 | 15 | el modelo pierde |
| 2026-02 | 36 | 25 | 25 | 15 |  |
| 2026-03 | 28 | 50 | 45 | 27 | el modelo pierde |
| 2026-04 | 68 | 55 | 28 | 19 |  |
| 2026-05 | 55 | 40 | 23 | 9 |  |
| 2026-06 | 66 | 38 | 28 | 26 |  |
| 2026-07 | 32 | 17 | 6 | 13 |  |
| 2026-08 | 48 | 44 | 23 | 18 |  |
| 2026-09 | 33 | 35 | 14 | 7 | el modelo pierde |
| 2026-10 | 39 | 30 | 28 | 29 |  |
| 2026-11 | 38 | 25 | 8 | 5 |  |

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

- Donde más gana el modelo (menos verdes falsos que la regla): 15/06/2026 (9 contra 2), 12/06/2026 (9 contra 2), 11/10/2026 (5 contra 0).
- Donde más pierde: 29/03/2026 (2 contra 9), 05/04/2026 (3 contra 10).

## Límites

- Una sola estación (aeropuerto, a unos 35 km de Montero). En otro lote el viento y la lluvia cambian.
- El METAR da el viento en nudos enteros y la lluvia como «llovió / no llovió», sin milímetros.
- Son menos de tres años de datos, con un solo verano completo de entrenamiento.
- Los umbrales (3-12 km/h, Delta T 2-10, 6 h sin lluvia) son de guías argentinas (INTA) y de la etiqueta; no hallamos una guía boliviana.
