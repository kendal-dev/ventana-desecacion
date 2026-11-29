# Uso de IA para programar

Declaración pedida por las reglas del evento.

- **Herramienta:** Claude Code en la laptop de Daniel: modelo Fable 5.2 hasta las ~10:00 del 29/11 y Opus 5.5
  desde las 10:10. Codex (OpenAI) como segundo revisor del código.
- **Qué hizo la IA:** escribió el código de este repositorio (`bajar_datos.py`, `regla.py`, `modelo.py`,
  `evaluar.py`, `app.py`), corrió los experimentos y redactó el README, siguiendo el reto, la decisión
  y la rúbrica que le dio el equipo. También propuso cambiar la verdad a una estación real cuando el
  primer experimento salió mal.
- **Qué hizo el equipo:** eligió el reto y el problema, revisó los resultados, decidió qué se arreglaba
  (por ejemplo: decir siempre los dos números, hoy 16,3 % y ~7 % según `resultados.md`, y contar la lluvia
  «en la vecindad» como criterio prudente), habló con los mentores y preparó la defensa. Las preguntas a mentores, con nombre y hora, se
  agregan acá a medida que pasan.
- **Sobre los horarios de los commits:** los primeros 17 commits (09:45-09:59 y 10:19-10:25 del 29/11) los
  hizo Claude Code en tandas: los de 09:45-09:59 mientras Daniel almorzaba, y los de 10:19-10:25 mientras
  el equipo revisaba otras partes. Por eso están tan juntos. Desde las
  10:25 se hace un commit por cambio, repartidos en el día.
- **Antes del evento:** practicamos con otros datos y otra pregunta (lluvia diaria). No se copió código:
  todo se escribió hoy, y los commits muestran el avance.
- **IA dentro del producto:** LightGBM (aprendizaje automático clásico). No hay modelo de lenguaje en el
  producto, así que no hay alucinaciones de texto; el riesgo es un semáforo equivocado, y por eso se
  muestra la tasa de error medida.
- **Librerías de código abierto:** pandas, numpy, LightGBM, Streamlit, Altair, requests.
