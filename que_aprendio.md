# ¿Qué aprendió la IA?

**No cambia el modelo ni resultados.md: abre los tres modelos guardados en `datos/` y mira qué aprendieron.**

Todo se mide en el período de **entrenamiento**: 9161 horas de trabajo (06 a 18 h) del 19/01/2024 al 31/12/2025, las mismas con las que se entrenó. Cada número sale de `que_aprendio.py`.

**Cómo se mide el peso:** SHAP de LightGBM (`predict(..., pred_contrib=True)`). Para cada hora dice cuánto empujó cada rasgo la respuesta del modelo hacia «sí» o hacia «no». El peso de un rasgo es el promedio de ese empujón sin signo, como % del total de su modelo.
Comprobación: las contribuciones de cada hora suman el puntaje del modelo (diferencia máxima 8e-15).

## 1. Los 5 rasgos que más pesan en cada modelo

### ¿6 h sin lluvia? (`ok_lluvia`)

| # | Rasgo | Qué es | Peso | Para qué lado empuja |
|---|---|---|---|---|
| 1 | `nubes` | nubosidad pronosticada | 18,7 % | más nubes → **baja** la probabilidad de «6 h sin lluvia» (r = -0,92) |
| 2 | `lluvia_sig_12h` | lluvia pronosticada en las 12 h siguientes | 17,3 % | más lluvia → **baja** la probabilidad de «6 h sin lluvia» (r = -0,85) |
| 3 | `hr_min_sig_6h` | humedad mínima pronosticada en las 6 h siguientes | 15,9 % | más humedad → **baja** la probabilidad de «6 h sin lluvia» (r = -0,95) |
| 4 | `lluvia_ant_24h` | lluvia pronosticada en las 24 h anteriores | 11,2 % | más lluvia → **baja** la probabilidad de «6 h sin lluvia» (r = -0,89) |
| 5 | `lluvia_ant_6h` | lluvia pronosticada en las 6 h anteriores | 6,5 % | más lluvia → **baja** la probabilidad de «6 h sin lluvia» (r = -0,79) |

- Los 5 primeros suman 69,8 % del peso. Lo que dice la regla fija (`regla_apta`, `regla_ok_lluvia`, `regla_ok_viento`) suma 0,0 %: el modelo no usa el veredicto de la regla, arma el suyo con los datos crudos del pronóstico.

### ¿Viento entre 3 y 12 km/h? (`ok_viento`)

| # | Rasgo | Qué es | Peso | Para qué lado empuja |
|---|---|---|---|---|
| 1 | `rafaga` | ráfaga pronosticada | 27,3 % | ráfagas más fuertes → **baja** la probabilidad de «viento entre 3 y 12 km/h» (r = -0,94) |
| 2 | `viento_2m` | viento pronosticado (a 2 m) | 26,2 % | más viento → **baja** la probabilidad de «viento entre 3 y 12 km/h» (r = -0,95) |
| 3 | `viento_max_sig_3h` | viento máximo pronosticado en las 3 h siguientes | 15,6 % | más viento → **baja** la probabilidad de «viento entre 3 y 12 km/h» (r = -0,94) |
| 4 | `viento_min_sig_3h` | viento mínimo pronosticado en las 3 h siguientes | 4,8 % | más viento → **baja** la probabilidad de «viento entre 3 y 12 km/h» (r = -0,89) |
| 5 | `dir_sen` | dirección del viento: del este o del oeste | 3,6 % | viento más del este → **sube** la probabilidad de «viento entre 3 y 12 km/h» (r = 0,67) |

- Los 5 primeros suman 77,5 % del peso. Lo que dice la regla fija (`regla_apta`, `regla_ok_lluvia`, `regla_ok_viento`) suma 0,4 %: el modelo no usa el veredicto de la regla, arma el suyo con los datos crudos del pronóstico.

### ¿Delta T entre 2 y 10? (`ok_delta_t`)

| # | Rasgo | Qué es | Peso | Para qué lado empuja |
|---|---|---|---|---|
| 1 | `delta_t` | Delta T pronosticado | 41,1 % | Delta T más alto → **sube** la probabilidad de «Delta T entre 2 y 10» (r = 0,52) |
| 2 | `hr` | humedad relativa pronosticada | 11,0 % | más humedad → **baja** la probabilidad de «Delta T entre 2 y 10» (r = -0,34) |
| 3 | `temp` | temperatura pronosticada | 7,5 % | más calor → **sube** la probabilidad de «Delta T entre 2 y 10» (r = 0,85) |
| 4 | `hr_min_sig_6h` | humedad mínima pronosticada en las 6 h siguientes | 7,3 % | más humedad → **baja** la probabilidad de «Delta T entre 2 y 10» (r = -0,58) |
| 5 | `radiacion` | radiación solar pronosticada | 4,1 % | más sol → **sube** la probabilidad de «Delta T entre 2 y 10» (r = 0,38) |

- Los 5 primeros suman 71,0 % del peso. Lo que dice la regla fija (`regla_apta`, `regla_ok_lluvia`, `regla_ok_viento`) suma 0,0 %: el modelo no usa el veredicto de la regla, arma el suyo con los datos crudos del pronóstico.

## 2. Qué corrige: lo que se ve en los datos de entrenamiento

### 2.1 La lluvia: los milímetros del pronóstico contra el «llovió sí / no» de la estación

La regla mira la lluvia que Open-Meteo pronostica en las 6 h siguientes y dice «llueve» desde 0,2 mm: es sí o no. En la estación, en el entrenamiento, hubo lluvia dentro de las 6 h siguientes en el 15,2 % de las horas.

| Open-Meteo pronostica en las 6 h siguientes | Horas | La regla dice «llueve» en | La estación reportó lluvia | El modelo dice, en promedio | En 2026 la estación reportó (solo se mide) |
|---|---|---|---|---|---|
| 0 mm | 6391 | 0,0 % | **6,1 %** | 6,2 % | 5,2 % (2169 horas) |
| 0,1 mm (menos de 0,2) | 474 | 0,0 % | **19,6 %** | 18,7 % | 13,9 % (337 horas) |
| 0,2 a 0,5 mm | 752 | 100,0 % | **22,7 %** | 22,3 % | 16,4 % (477 horas) |
| 0,5 a 2 mm | 913 | 100,0 % | **36,8 %** | 38,0 % | 26,7 % (881 horas) |
| 2 mm o más | 631 | 100,0 % | **63,1 %** | 60,8 % | 64,5 % (414 horas) |

- **Con 0,2 a 0,5 mm pronosticados la regla dice «llueve», y la estación reportó lluvia en el 22,7 % de esas 752 horas.** Con 0,5 a 2 mm, en el 36,8 %. Hay que llegar a 2 mm o más para que llueva más de la mitad de las veces (63,1 %).
- Con 0 mm pronosticados también llueve: 6,1 % de 6391 horas. La regla lo da por seguro.
- El modelo no usa un corte: da una probabilidad que sigue a la estación (6,2 %, 22,3 %, 38,0 %, 60,8 % en esos tramos).
- Esto mide lo que resultados.md §2 dejaba como «explicación probable (sin medir)»: de las 1665 horas con 0,2 a 2 mm pronosticados, en el 69,5 % la estación no reportó lluvia, y la regla las dio todas por «llueve».
- La columna de 2026 no se usó para nada, solo se mide: el orden se mantiene (más milímetros, más lluvia); los tramos de 0,1 a 2 mm llovieron menos que en el entrenamiento (13,9 % a 26,7 %, contra 19,6 % a 36,8 %).

### 2.2 El viento según la hora: el pronóstico sopla de menos al mediodía

| Hora | Pronóstico (km/h a 2 m) | Estación (km/h a 2 m) | Sesgo | La regla dice «viento bien» | La estación: viento bien | El modelo, en promedio |
|---|---|---|---|---|---|---|
| 06 | 10,5 | 10,7 | −0,2 km/h | 56,9 % | 50,1 % | 50,2 % |
| 07 | 11,1 | 11,3 | −0,2 km/h | 52,8 % | 47,3 % | 46,3 % |
| 08 | 12,3 | 13,1 | −0,7 km/h | 43,1 % | 38,1 % | 37,6 % |
| 09 | 13,8 | 15,0 | −1,3 km/h | 36,7 % | 26,1 % | 29,1 % |
| 10 | 14,8 | 16,3 | −1,4 km/h | 29,8 % | 24,0 % | 24,7 % |
| 11 | 15,5 | 17,0 | −1,5 km/h | 28,1 % | 24,4 % | 23,4 % |
| 12 | 16,0 | 17,5 | −1,5 km/h | 29,3 % | 23,0 % | 23,4 % |
| 13 | 16,1 | 17,4 | −1,3 km/h | 28,9 % | 23,6 % | 23,3 % |
| 14 | 16,0 | 17,3 | −1,3 km/h | 29,7 % | 24,3 % | 24,3 % |
| 15 | 15,6 | 16,9 | −1,3 km/h | 30,3 % | 24,1 % | 25,3 % |
| 16 | 14,9 | 15,8 | −0,9 km/h | 33,4 % | 26,5 % | 27,5 % |
| 17 | 13,4 | 14,4 | −1,1 km/h | 37,9 % | 32,3 % | 32,5 % |
| 18 | 10,8 | 11,7 | −0,9 km/h | 52,8 % | 48,1 % | 44,5 % |

- **De las 09 a las 17 h el pronóstico sopla entre 0,9 y 1,5 km/h menos que la estación** (más de 1 km/h menos en 8 de esas 9 horas). Con menos viento del real, la regla ve más horas dentro de 3-12 km/h de las que hubo.
- Donde más se pasa la regla es a las 09 h: dice «viento bien» en el 36,7 % de las horas, la estación lo tuvo en el 26,1 % y el modelo da 29,1 %.

### 2.3 El Delta T temprano: el pronóstico lo ve más seco de lo que está

| Hora | Delta T pronosticado | Delta T en la estación | Sesgo | La regla dice «Delta T bien» | La estación: Delta T bien | El modelo, en promedio |
|---|---|---|---|---|---|---|
| 06 | 2,0 | 1,6 | +0,4 | 38,8 % | 27,0 % | 28,8 % |
| 07 | 2,1 | 1,8 | +0,4 | 41,0 % | 30,4 % | 32,8 % |
| 08 | 2,7 | 2,5 | +0,2 | 54,9 % | 50,6 % | 51,2 % |
| 09 | 3,6 | 3,4 | +0,2 | 80,2 % | 71,3 % | 70,1 % |
| 10 | 4,5 | 4,3 | +0,2 | 90,0 % | 79,1 % | 77,7 % |
| 11 | 5,3 | 5,1 | +0,3 | 89,8 % | 80,5 % | 79,8 % |
| 12 | 6,1 | 5,7 | +0,4 | 87,7 % | 79,2 % | 79,6 % |
| 13 | 6,6 | 6,2 | +0,4 | 83,2 % | 78,4 % | 78,8 % |
| 14 | 6,8 | 6,5 | +0,3 | 82,3 % | 77,1 % | 77,6 % |
| 15 | 6,8 | 6,6 | +0,2 | 82,7 % | 76,1 % | 77,4 % |
| 16 | 6,6 | 6,3 | +0,3 | 82,3 % | 77,3 % | 77,7 % |
| 17 | 6,1 | 5,8 | +0,3 | 83,5 % | 79,9 % | 78,8 % |
| 18 | 5,1 | 4,7 | +0,4 | 83,3 % | 81,4 % | 78,3 % |

- El pronóstico da el Delta T más alto que la estación a todas las horas (de 0,2 a 0,4). Donde más pesa es a las 06 h: la regla dice «Delta T bien» en el 38,8 %, la estación lo tuvo en el 27,0 % y el modelo da 28,8 %. A esa hora la estación marca en promedio 1,6 y el pronóstico 2,0: el aire real está más húmedo de lo que dice el pronóstico, y más seguido por debajo del mínimo de 2.

## Qué no dice

- SHAP explica al modelo, no al clima: dice en qué se fija el modelo, no por qué llueve.
- Los rasgos parecidos (lluvia en 3, 6 y 12 h; viento, ráfaga y máximo) se reparten el peso entre ellos: que uno pese poco no quiere decir que no importe.
- «El modelo, en promedio» está medido en las mismas horas con las que se entrenó. Cómo le va en horas que nunca vio está en resultados.md (2026).
