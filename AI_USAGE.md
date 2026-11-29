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
  hizo Claude Code en tandas: los de 09:45-09:59 se hicieron en una tanda, y los de 10:19-10:25 mientras
  el equipo revisaba otras partes. Por eso están tan juntos. Desde las
  10:25 se hace un commit por cambio, repartidos en el día.
- **Antes del evento:** practicamos con otros datos y otra pregunta (lluvia diaria). No se copió código:
  todo se escribió hoy, y los commits muestran el avance.
- **IA dentro del producto:** LightGBM (aprendizaje automático clásico). No hay modelo de lenguaje en el
  producto, así que no hay alucinaciones de texto; el riesgo es un semáforo equivocado, y por eso se
  muestra la tasa de error medida. Desde el 29/11 también Whisper «small» para la voz: **solo pasa la voz a
  texto**, puede equivocarse, y por eso ese texto se muestra y se corrige antes de usarlo.
- **Voz (29/11):** un jurado sugirió a las ~11:40 agregar voz con modelos locales, sin internet. **El equipo
  decidió:** voz solo para entrar (preguntar o dictar el cuaderno), sin modelo de lenguaje, con el texto
  corregible y el cuaderno guardado solo al confirmar. **La IA** (Claude Code, Opus 5.5) escribió los 12 casos
  de `casos_voz.md` antes del código, `voz.py`, `test_voz.py` y la sección de voz de `app.py`.
- **Voz desde el celular (29/11, ~14:00):** idea de Daniel: que el celular grabe en el lote, mande el audio por
  wifi y la laptop lo procese sin internet. **La IA** (Claude Code, Opus 5.5) escribió `celular.py`,
  `celular.html` y `pruebas/test_celular.py`; reutiliza `voz.py`, la regla y el modelo, sin cambiar sus decisiones.
- **Librerías de código abierto:** pandas, numpy, LightGBM, Streamlit, Altair, requests, faster-whisper
  (con el modelo Whisper «small»).
