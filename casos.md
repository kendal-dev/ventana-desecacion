# Los 10 casos de prueba

Escritos **antes** de entrenar el modelo (ver la hora del commit). Cada caso es un día real en el Norte Integrado.
Para cada uno se anota qué esperamos, y después qué dijo la regla sin IA y qué dijo el modelo
(`evaluar.py` llena `resultados.md`).

> **Cambio de las ~10:00, antes de medir el modelo final:** la verdad pasó del archivo de Open-Meteo
> (un reanálisis, o sea otro modelo) a la **estación real del aeropuerto Viru Viru** (METAR SLVR, Warnes).
> Los casos y los criterios no cambiaron. El viento se pasa de 10 m a 2 m (FAO-56) antes de comparar.

Qué es una **hora apta de verdad** (se mide con lo que registró la estación):

- la estación no reporta lluvia en esa hora ni en las 5 siguientes (6 h sin lluvia: etiqueta del glifosato, 4 a 6 h),
- viento entre 3 y 12 km/h (INTA Pergamino, INTA Oliveros),
- Delta T entre 2 y 10 (INTA Oliveros).

Solo se cuentan las horas de trabajo: de 06:00 a 18:00.

| # | Tipo | Fecha | Qué esperamos | De dónde sale la fecha |
|---|---|---|---|---|
| 1 | Fácil | 15/08/2026 | Época seca: casi todo el día apto, nadie debe dar alarma de lluvia | Ventana seca de agosto |
| 2 | Fácil | 26/11/2025 | Lluvia larga: casi nada apto | Publiagro 26/11/2025 (Guabirá sin piso) — sin confirmar |
| 3 | Fácil | 14/06/2026 | Lluvia de varios días: casi nada apto | Montero Noticias 18/06/2026 — sin confirmar |
| 4 | Normal | 19/03/2026 | Desborde del Piraí: lluvia en la zona | ANF 20/03/2026 — sin confirmar |
| 5 | Normal | 13/03/2026 | La lluvia volvió en plena cosecha | Correo del Sur 13/03/2026 |
| 6 | Normal | 10/02/2026 | Mes seco: ¿alguien da falsa alarma? | Correo del Sur 13/03/2026 |
| 7 | Normal | 25/11/2026 | Alerta roja en la cuenca del Piraí | Urgente.bo 27/11/2026 — sin confirmar |
| 8 | Trampa | Se elige con los datos, antes del modelo | Lluvia de tarde que el pronóstico de la víspera NO traía: la regla da verde falso | El día de 2026 con más verdes falsos de la regla |
| 9 | Trampa | Se elige con los datos, antes del modelo | Sin lluvia pero con viento sobre 12 km/h: seco y no apto | El día seco de 2026 con más horas de viento alto |
| 10 | Trampa | Se elige con los datos, antes del modelo | Se pronosticó lluvia y no llovió: se perdió una ventana buena | El día de 2026 con más verdes perdidos de la regla |

Notas:

- Los casos 2 y los de 2025 caen en el período de entrenamiento: sirven de relato, **no** entran en la métrica.
- La métrica sale solo de 2026 (días que el modelo nunca vio) y se cuenta por separado:
  **verdes falsos** (dijo apta y no lo era) y **verdes perdidos** (dijo no apta y sí lo era). Nunca "precisión" sola.
- Las fechas de los casos 8, 9 y 10 las elige `evaluar.py` mirando solo la regla y la verdad, no el modelo.
