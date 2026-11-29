# Ficha del modelo — Ventana de desecación

29/11/2026 · National Tech Hackathon Bolivia 2026, Reto 2, sede Santa Cruz.
Modelo: `datos/modelo_ok_lluvia.txt`, `datos/modelo_ok_viento.txt`, `datos/modelo_ok_delta_t.txt` y
`datos/umbral.json`. Código: `modelo.py`. Las cifras de esta ficha están **copiadas** de `resultados.md`
(lo escribe `evaluar.py`) o del `README.md`, con la sección de donde salen. `resultados.md` usa punto decimal.

## 1. Qué es

Tres clasificadores LightGBM chicos, uno por condición de «hora apta»:

| Condición | Umbral (regla.py) |
|---|---|
| 6 h sin lluvia | la hora y las 5 siguientes suman menos de 0,2 mm |
| Viento | entre 3 y 12 km/h a 2 m (el de 10 m × 0,748, FAO-56) |
| Delta T | entre 2 y 10 (fórmula de Stull, 2011) |

Cada uno aprende de la estación real de Viru Viru cuándo el pronóstico global de la víspera acierta en
este lugar. La probabilidad de «apta» es el **producto** de las tres. La pantalla marca una hora como apta si
esa probabilidad llega al **umbral fijo 0,375** (`datos/umbral.json`, elegido con datos de 2025).
No hay modelo de lenguaje: no genera texto.

## 2. Uso previsto

- **Para qué:** apoyo a la decisión de a qué hora de mañana (06:00 a 18:00) aplicar el desecante de
  presiembra (glifosato), o esperar.
- **Dónde:** Norte Integrado de Santa Cruz, alrededor del aeropuerto Viru Viru (METAR SLVR, Warnes).
- **Quién lo usa:** el productor mediano de soya y el técnico de cooperativa (README, «La frase»).
- **Quién decide:** la persona. La etiqueta del producto manda.

## 3. Uso no previsto

- Como orden de aplicar, o para saltarse la etiqueta del producto o al agrónomo.
- Para otros productos o tipos de aplicación: los umbrales son los del glifosato y de las guías del INTA.
- Lejos de Viru Viru sin volver a medir: es una sola estación, a unos 35 km de Montero (resultados.md, «Límites»).
- Para detectar inversión térmica: no la detecta, solo avisa (README, «Datos e IA responsables»).
- Para más allá de mañana: lo medido es el pronóstico emitido la víspera (`_previous_day1`). La franja de
  pasado mañana que muestra la pantalla no tiene medición propia.

## 4. Datos

| Qué | Fuente | Período |
|---|---|---|
| **Verdad** (lo que pasó) | METAR horario de Viru Viru (SLVR), archivo del Iowa Environmental Mesonet | 19/01/2024 a 28/11/2026 |
| **Entrada** (lo que se sabía la víspera) | Open-Meteo Previous Runs, sufijo `_previous_day1`, 11 variables + la hora del día | 19/01/2024 a 28/11/2026 |
| Pronóstico de mañana (pantalla) | Open-Meteo Forecast, guardado en `datos/pronostico.json` | descargado el 29/11/2026 10:46 |

- Limpieza de la verdad: una hora tiene lluvia si cualquier reporte de esa hora la trae; la lluvia «en la
  vecindad» (VCSH, VCTS) cuenta como lluvia (criterio prudente del equipo); se borran 2 vientos imposibles
  (132 y 136 nudos) (README, «Datos e IA responsables»).
- Sin datos personales. Fuentes, licencias y qué script genera cada archivo: [`datos/LEEME.md`](datos/LEEME.md).

## 5. Entrenamiento y prueba

| Paso | Datos | Dónde está |
|---|---|---|
| Elegir los umbrales (0,375 y cauto 0,466) | un modelo entrenado antes del 01/07/2025 predice 2025-07 a 2025-12 | `modelo.py` (`CORTE_AJUSTE`) |
| Entrenar el modelo final | 9161 horas de trabajo anteriores al 2026-01-01 | resultados.md, encabezado |
| Medir | 2026: 332 días, 4278 horas de trabajo que el modelo nunca vio | resultados.md, encabezado |

- Parámetros fijos (`modelo.py`): 150 árboles, 7 hojas, tasa de aprendizaje 0,03, semilla 7.
- Sin fuga de datos: al modelo solo le entra el pronóstico de la víspera y la hora. Lo comprueban las
  pruebas de `pruebas/test_sin_fuga.py`.

## 6. Métricas (2026, días que el modelo nunca vio)

Un **verde falso** es una hora marcada apta que la estación midió que no lo era (el error caro).
Un **verde perdido** es una hora apta que se marcó no apta.

| Enfoque | Verdes dados | Verdes falsos | Verdes perdidos | Sección de resultados.md |
|---|---|---|---|---|
| Regla fija, sin IA | 892 | 485 (54.4 %) | 263 | §1 |
| Modelo, a igual cantidad de avisos que la regla fija | 892 | 406 (45.5 %) | 184 | §1 |
| Modelo con su umbral fijo 0.375 (el que usa la pantalla) | 906 | 414 (45.7 %) | 178 | §1 |
| Regla ajustada en 2024-2025, criterio «igual volumen», sin IA | 918 | 452 (49.2 %) | 204 | §1 bis |
| Modelo, a igual cantidad de avisos que esa regla | 918 | 420 (45.8 %) | 172 | §1 bis |
| Persistencia (mañana igual que hoy, con la estación) | 658 | 475 (72.2 %) | 487 | §1 |

- Horas aptas de verdad en 2026: 670 de 4278 (15.7 %) (resultados.md, encabezado).
- **Los dos números:** 16.3 % menos verdes falsos contra la regla de manual; ~7 % (7.1 %) contra la regla
  ajustada con la misma cantidad de avisos (resultados.md §1 bis, «Lo que decimos»).
- Con otros criterios de ajuste la ventaja es 7.8 % («menos errores») y 0.9 % («F1») (resultados.md §1 bis).
- **¿Es suerte?** 79 verdes falsos menos; intervalo del 95 % de 16 a 139, no cruza el cero. Día por día:
  mejor en 97 días, igual en 188, peor en 47 (resultados.md §2 bis).
- Por condición, acierta el modelo contra la regla fija: 6 h sin lluvia 85.5 % contra 68.4 %; viento
  82.2 % contra 76.5 %; Delta T 85.9 % contra 84.0 % (resultados.md §2).
- **Dónde pierde:** en 2026-01, 2026-03 y 2026-09 dio más verdes falsos que la regla (resultados.md §3).

## 7. Límites

- Una sola estación (aeropuerto, a unos 35 km de Montero). En otro lote el viento y la lluvia cambian.
- El METAR da el viento en nudos enteros y la lluvia como «llovió / no llovió», sin milímetros.
- Menos de tres años de datos, con un solo verano completo de entrenamiento.
- Umbrales de guías argentinas (INTA Pergamino, INTA Oliveros) y de la etiqueta: no hallamos una guía boliviana.
- El intervalo de §2 bis está condicionado a estas predicciones y trata los días como independientes.
- Con la regla más permisiva (criterio F1) el modelo casi no mejora, y no sabemos por qué: no está medido.
- `_previous_day1` es el pronóstico hecho 24 h antes de cada hora, no una sola emisión por día; afecta igual
  a la regla y al modelo (resultados.md, encabezado).

(Todos copiados de resultados.md, «Límites», §1 bis, §2 bis y encabezado.)

## 8. Riesgos y cómo se mitigan

| Riesgo | Mitigación en el repo |
|---|---|
| Un verde falso: se aplica y llueve o hay deriva | La pantalla muestra la tasa de error medida y el porqué de cada hora; la persona decide |
| Inversión térmica al amanecer o al atardecer | La pantalla avisa: con viento menor a 3 km/h, no aplicar. El modelo no la detecta |
| Pronóstico guardado viejo | La pantalla avisa cuántos días tiene y ofrece «Actualizar pronóstico» |
| El modelo guardado no carga y la pantalla cae a la regla fija | La pantalla lo dice («Lo decide la regla fija»); `pruebas/test_app.py` falla si el modelo no cargó; `.gitattributes` evita que Git para Windows rompa los modelos con CRLF |
| Fuga de datos (medir con lo que se usó para entrenar) | Corte fijo en el 01/01/2026 y `pruebas/test_sin_fuga.py` |
| Números del README que se desvían de la medición | `pruebas/test_resultados.py` rehace `resultados.md` y compara las cifras con el README |
| Privacidad | Corre en la máquina del usuario; el cuaderno (`cuaderno.csv`) queda local y no entra a Git |

## 9. Supervisión humana

- La pantalla da una recomendación y el porqué; no aplica nada sola.
- La persona elige «Aplico» o «Espero». El cuaderno de campo guarda qué sugirió el modelo, qué decidió la
  persona y quién; avisa cuando la persona decide distinto del modelo.
- La etiqueta del producto manda sobre la pantalla.

## 10. Mantenimiento

- **Hoy (a mano):** `python bajar_datos.py` baja los datos nuevos, `python modelo.py` reentrena,
  `python evaluar.py` vuelve a medir y reescribe `resultados.md`. Las pruebas (`python -m unittest discover
  -s pruebas -v`, también en GitHub Actions) comprueban que la medición se rehace igual y que no hay fuga.
- **Propuesta, no está automatizado:** reentrenar al cerrar cada campaña con los datos nuevos de la estación
  y medir siempre en un período que el modelo no vio. Nada de esto corre solo hoy.
- **Siguiente paso** (README, «Viabilidad»): la estación de una cooperativa en el lote, más puntos del Norte
  Integrado y del Este, y validar los umbrales con un agrónomo local.
