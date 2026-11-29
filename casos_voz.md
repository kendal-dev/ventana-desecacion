# Los 12 casos de prueba de la voz

Escritos **antes** de programar la voz (ver la hora del commit), como `casos.md` antes del modelo.
Un jurado nos sugirió el 29/11 (~11:40) agregar voz con modelos locales, sin internet.

La voz tiene dos partes y se prueban por separado:

1. **Transcribir** (Whisper «small», local): el audio pasa a texto. El texto se muestra en un campo
   editable: si entendió mal, la persona lo corrige antes de usarlo.
2. **Interpretar** (`voz.interpretar`, solo reglas y expresiones regulares, **sin modelo de lenguaje**):
   el texto pasa a una pregunta que la pantalla ya sabe responder, o a una anotación del cuaderno.
   Si no es ninguna de las dos, dice «no entendí» y **no inventa** una respuesta.

Estos 12 casos prueban la parte 2 (`python test_voz.py`). Un caso pasa si el tipo y **cada campo listado**
coinciden; los campos que no se listan no se miran.

Qué responde cada pregunta: **lo mismo que la pantalla ya calculó para ese día**, con sus textos. La voz no
escribe cifras nuevas.

| Tipo | Qué muestra la pantalla |
|---|---|
| `pregunta_manana` | La tarjeta de mañana: «Aplicá de… a…» o «Esperá…», y quién lo decide |
| `pregunta_pasado` | La ventana de pasado mañana, con el mismo criterio |
| `por_que` | Lo que muestra el pronóstico (las condiciones que fallan) y, si la regla y el modelo chocan, el porqué |
| `riesgo` | Lo que arriesga la pasada: hectáreas × costo por hectárea (los de la barra lateral) |
| `anotacion` | El cuaderno precargado (decisión, lote, hectáreas, horas, nota). Se guarda **solo** al tocar «Confirmar» |
| `no_entendi` | «No entendí» y ejemplos de lo que sí sabe responder |

## Preguntas

| # | Idioma | Frase | Qué esperamos |
|---|---|---|---|
| 1 | es | ¿A qué hora aplico mañana? | `pregunta_manana` |
| 2 | es | ¿Y pasado mañana? | `pregunta_pasado` |
| 3 | es | ¿Por qué no puedo? | `por_que` |
| 4 | es | ¿Cuánto arriesgo? | `riesgo` |
| 5 | en | What time should I spray tomorrow? | `pregunta_manana` |
| 6 | es | ¿Cuánto está la soya en Montero? | `no_entendi` · **trampa:** la app no sabe precios y no los inventa |

## Anotaciones para el cuaderno

| # | Idioma | Frase | Qué esperamos |
|---|---|---|---|
| 7 | es | Apliqué en el lote 3 de 9 a 11, 80 hectáreas | `anotacion` · decisión aplico · lote 3 · 80 ha · de 9 a 11 · día hoy |
| 8 | es | Esperé por el viento en el lote 2 | `anotacion` · decisión espero · lote 2 · nota «por el viento» · día hoy |
| 9 | es | Mañana aplico en el lote cinco, ciento veinte hectáreas, de ocho a once de la mañana | `anotacion` · aplico · lote 5 · 120 ha · de 8 a 11 · día mañana · **números en palabras**, y «de la mañana» es la hora, no el día |
| 10 | es | No apliqué porque llovió, lote 4 | `anotacion` · decisión espero · lote 4 · nota «porque llovió» · día hoy · **trampa:** dice «apliqué», pero con «no» |
| 11 | es | Lote 7, 45 hectáreas, aplicamos de 2 a 5 de la tarde | `anotacion` · aplico · lote 7 · 45 ha · de 14 a 17 · **trampa:** «de la tarde» |
| 12 | en | I sprayed field 6 from 7 to 10, 60 hectares | `anotacion` · aplico · lote 6 · 60 ha · de 7 a 10 · día hoy |

Notas:

- «día» es para la fecha del cuaderno: «hoy» si habla en pasado («apliqué», «esperé»), «mañana» si lo dice.
  Si no lo dice, la pantalla propone mañana y la persona la cambia.
- Lo que no dice (lote, hectáreas) se completa con lo de la barra lateral, y todo se puede corregir antes de confirmar.
- La transcripción se prueba aparte con una prueba de humo (`python test_voz.py --humo`): un WAV hecho con la
  voz de Windows (Microsoft Zira, en inglés: no hay voces en español instaladas) y la red bloqueada.
