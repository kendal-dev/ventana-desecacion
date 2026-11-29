"""Pantalla: la ventana de desecación de mañana, hora por hora.

Arrancar:  streamlit run app.py
Anda sin internet: lee el último pronóstico guardado en datos/pronostico.json.
"""
import csv
import hashlib
import json
import re
import time
from datetime import datetime, timedelta
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import diseno
from regla import DATOS, HORA_DESDE, HORA_HASTA, cargar, condiciones, motivo

VOZ = True   # Voz sin internet (Whisper small, voz.py). Con False la sección no aparece y no se carga nada.
CELULAR_EN_VIVO = True   # Lo que pasa en el celular (celular.py), en vivo arriba. Sin celular.py abierto no aparece nada.

AQUI = Path(__file__).parent
VERDE, AMARILLO, ROJO, GRIS = "#2e9e5b", "#e3b23c", "#d1495b", "#9aa0a6"

T = {
    "es": dict(titulo="Ventana de desecación", sub="¿A qué hora de mañana aplico el desecante, o espero?",
               ha="Hectáreas a aplicar", costo="⚠ Costo de la pasada por hectárea (Bs) · supuesto, editalo", lote="Lote",
               manana="Mañana", repetir="Repetir un día real", medicion="Medición", contexto="Contexto de 25 años (NASA POWER)",
               mes_aptas="Horas aptas típicas en {mes} (2001-2025)", mes_txt="del día (06-18), con la misma regla",
               nino="Años de El Niño, nov-dic", nina="Años de La Niña, nov-dic", horas_dia="horas aptas por día",
               limite="Indicio, no prueba: 25 años, pocos por fase. POWER es reanálisis (celda de ~55 × 65 km), no el lote: sirve para comparar años y meses, no para decidir la hora.",
               sin_nasa="Todavía no se corrió `clima_nasa.py`.",
               c_concl="2026 es año de El Niño (ONI ASO 2026: {oni}, NOAA CPC · «El Niño Advisory», 12/11/2026). "
               "En los años de El Niño, noviembre y diciembre tuvieron en promedio menos horas aptas por día que en La Niña: "
               "{nino} contra {nina}. La diferencia no llega a ser significativa (Mann-Whitney p = {p}).",
               apta="Apta", noapta="No apta", duda="Dudosa", regla="Regla fija (sin IA)", modelo="Modelo local (IA)",
               paso="Lo que midió la estación", mejor="Mejor ventana", sin_ventana="Mañana no hay ninguna ventana apta: conviene esperar.",
               riesgo="Si aplica en una hora roja arriesga", anotar="Anotar en el cuaderno de campo",
               anotado="Anotado en cuaderno.csv", actualizar="Actualizar pronóstico", sin_red="Sin internet: uso el pronóstico guardado.",
               bajado="Pronóstico descargado", aviso="Apoyo a la decisión, no una orden. La etiqueta del producto manda. "
               "Al amanecer y al atardecer, con viento menor a 3 km/h, puede haber inversión térmica: no aplicar.",
               fecha="Elegí un día de 2026 (el modelo nunca lo vio)", falsos="Horas marcadas aptas que NO lo eran",
               horas="horas", idioma="Idioma", hora="Hora", porque="Por qué",
               viejo="El pronóstico guardado es de hace {dias}, no de hoy. Tocá «Actualizar pronóstico».",
               sin_horas="El pronóstico guardado no trae horas de mañana. Tocá «Actualizar pronóstico».",
               sin_dato="sin dato de la estación", n_sin_dato="{n} sin dato de la estación (en gris): no cuentan como falsos.",
               costo_help="Supuesto de ejemplo: no hay una cifra pública para Santa Cruz. Escribí tu costo real.",
               chip_zona="Norte Integrado, Santa Cruz", chip_offline="Funciona sin internet: modelo y datos locales",
               aplica_de="Aplicá de {a} a {b}", espera="Esperá: no hay ninguna hora apta", n_horas="{n}",
               decide_modelo="Lo decide el modelo local (IA) · la regla fija marca {n}",
               decide_regla="Lo decide la regla fija (no hay modelo guardado)",
               en_pron="Lo que muestra el pronóstico: {lista}", de_h="{k} de {n} h",
               m_lluvia="lluvia en las 6 h siguientes", m_viento="viento fuera de 3-12 km/h",
               m_dt="aire muy seco o muy húmedo (Delta T fuera de 2-10)",
               tm="sin lluvia {a} % · viento en rango {b} % · Delta T en rango {c} % · apta {d} %",
               choque="La regla fija ve {n} ({lista}). El modelo {las} descarta: la probabilidad de que "
               "la hora sea apta llega como mucho a {pmax} % (hace falta {umbral} %). En 2026, a igual cantidad de avisos, "
               "el modelo dio {menos} % menos verdes falsos que la regla fija (resultados.md §1).",
               choque_inv="El modelo ve {n} ({lista}) que la regla fija descarta.",
               franja_de="{dia} · hora por hora", pasado="Pasado mañana · {dia}", pasado_si="mejor ventana de {a} a {b} ({n} h)",
               pasado_no="tampoco hay ventana. {lista}",
               duda_l="Apta justa (cuenta como apta; el modelo duda)", donde_r="Dónde se equivocó · regla: {r} · modelo: {m}", ninguna="ninguna", gris_l="Sin dato de la estación",
               tooltip="Tocá o pasá el mouse por una hora para ver el porqué.",
               riesgo_txt="Si aplica en una hora roja arriesga la pasada: Bs {total} ({ha} ha × Bs {costo}). "
               "Bs {costo}/ha es un supuesto de ejemplo, sin fuente pública: cambialo en la barra lateral.",
               confianza="<b>¿Cuánto confiar en el verde?</b> En 2026, de cada 100 horas que la regla fija marcó aptas, {r} no lo eran; "
               "con el modelo, {m} (con su umbral fijo de {u}, el que usa esta pantalla · resultados.md §1).",
               hxh="Hora por hora: por qué", c_lluvia="Lluvia próximas 6 h (mm)", c_viento="Viento a 2 m (km/h)",
               c_dt_help="Diferencia entre la temperatura del aire y la del bulbo húmedo. Rango apto: de 2 a 10 (INTA Oliveros). "
               "Por qué importa: con muy poco, la gota tarda en secarse; con mucho, se evapora antes de llegar a la maleza.",
               c_p="Modelo: probabilidad de apta (%)",
               tu_decision="Tu decisión (la IA sugiere, vos decidís)", aplico="Aplico", espero="Espero",
               responsable="Quién decide (responsable)", sin_nombre="sin nombre", s_aplico="aplicar", s_espero="esperar",
               contra="Decidiste distinto de lo que sugiere el modelo ({sug}). Queda registrado: la decisión es tuya.",
               ya_anotado="Esa misma decisión ya estaba anotada: no la dupliqué.", ultimas="Últimas anotaciones del cuaderno",
               pl=dict(d=("día", "días"), h=("hora", "horas"), ha=("hora apta", "horas aptas"), las=("la", "las"),
                       has=("hora apta seguida", "horas aptas seguidas"), hm=("hora que no servía", "horas que no servían")),
               w_dias=["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
               elegir="Elegí un día real de 2026", gana="gana el modelo", pierde="pierde el modelo", otro="Otro día",
               franjas="Franjas 1 y 2: lo que se veía la víspera · franja 3: lo que pasó de verdad en la estación de Viru Viru",
               frase_r="Si hubiera seguido la regla, aplicaba en {r}; con el modelo, en {m}.",
               sub_r="horas que dijo «apta» y la estación midió que no",
               e_regla="Regla fija (sin IA)", e_regla_s="verdes falsos de {d} avisos ({pct} %)",
               e_mod="Modelo local (IA), mismos avisos", e_mod_s="de {d} avisos ({pct} %) · {menos} % menos que la regla",
               e_aj="Contra una regla ajustada en 2024-2025 (sin IA)", e_aj_s="verdes falsos: de {a} a {b}, con la misma cantidad de avisos",
               e_ic="¿Es suerte? Lo medimos", e_ic_s="verdes falsos menos en 2026 · intervalo del 95 %: de {a} a {b} ({n} remuestreos), no cruza el cero · mejor en {m} días, igual en {i}, peor en {pe} · intervalo condicionado a estas predicciones; trata los días como independientes",
               menos_n="menos",
               e_base="Probado en {d} días y {h} horas de trabajo de 2026 que el modelo nunca vio. Verdad: estación METAR de Viru Viru (a unos 35 km de Montero).",
               e_pierde="Dónde pierde: {meses} (más verdes falsos que la regla).",
               e_decimos="Lo que decimos: {a} % menos verdes falsos contra la regla de manual; ~{b} % contra una regla ajustada con la misma cantidad de avisos.",
               e_todo="Ver la medición completa (resultados.md)", e_nota="", sin_eval="Todavía no se corrió `evaluar.py`.",
               fuentes="Fuentes y uso responsable", f_t="De dónde sale cada dato", f_r="Uso responsable de la IA",
               c_detalle="Ver clima_nasa.md completo", c_nota="",
               meses=["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
               riesgo_r="Cada una de esas horas arriesga la pasada entera: Bs {total} ({ha} ha × Bs {costo}, supuesto de ejemplo sin fuente pública).",
               v_titulo="🎙️ Preguntale o dictale (sin internet)", v_grabar="Grabá una pregunta o una anotación",
               v_texto="Lo que entendí (si me equivoqué, corregilo acá; también podés escribir)",
               v_ej="Por ejemplo: «¿A qué hora aplico mañana?», «¿Y pasado mañana?», «¿Por qué no puedo?», «¿Cuánto arriesgo?» "
               "o «Apliqué en el lote 3 de 9 a 11, 80 hectáreas».",
               v_tiempo="Entendido en {s} s, en esta laptop, sin internet (Whisper small)",
               v_falla="La voz no anda en esta laptop (no cargó Whisper o no se pudo leer el audio). El resto de la pantalla "
               "sigue igual, y la pregunta se puede escribir.",
               v_no_entendi="No entendí una pregunta ni una anotación, y no invento respuestas. Probá con uno de los ejemplos.",
               v_entendi="Entendí: {tipo}. La respuesta es la misma que calcula esta pantalla.",
               v_tipo=dict(pregunta_manana="pregunta por mañana", pregunta_pasado="pregunta por pasado mañana",
                           por_que="pregunta por qué", riesgo="pregunta cuánto arriesga", anotacion="anotación para el cuaderno",
                           no_entendi="no entendí"),
               v_sin_pasado="El pronóstico guardado no trae pasado mañana completo.",
               v_revisa="Revisá y corregí: se guarda en el cuaderno solo cuando tocás «Confirmar».",
               v_fecha="Fecha", v_desde="Desde (hora)", v_hasta="Hasta (hora)", v_nota="Nota",
               v_confirmar="Confirmar y anotar en el cuaderno", v_ok="Anotado en cuaderno.csv · entrada: {e}.",
               v_e={"voz": "voz", "voz corregida": "voz corregida", "texto": "texto"}),
    "en": dict(titulo="Burndown spray window", sub="At what time tomorrow should I spray the burndown herbicide, or wait?",
               ha="Hectares to spray", costo="⚠ Cost of one pass per hectare (Bs) · assumption, edit it", lote="Field",
               manana="Tomorrow", repetir="Replay a real day", medicion="Evaluation", contexto="25-year context (NASA POWER)",
               mes_aptas="Typical suitable hours in {mes} (2001-2025)", mes_txt="of the day (06-18), same rule",
               nino="El Niño years, Nov-Dec", nina="La Niña years, Nov-Dec", horas_dia="suitable hours per day",
               limite="A hint, not proof: 25 years, few per phase. POWER is a reanalysis (~55 × 65 km cell), not the field: good to compare years and months, not to pick the hour.",
               sin_nasa="`clima_nasa.py` has not been run yet.",
               c_concl="2026 is an El Niño year (ONI ASO 2026: {oni}, NOAA CPC · «El Niño Advisory», 12/11/2026). "
               "In El Niño years, November and December had fewer suitable hours per day on average than in La Niña years: "
               "{nino} vs {nina}. The difference is not statistically significant (Mann-Whitney p = {p}).",
               apta="Suitable", noapta="Not suitable", duda="Uncertain", regla="Fixed rule (no AI)", modelo="Local model (AI)",
               paso="What the station measured", mejor="Best window", sin_ventana="No suitable window tomorrow: better to wait.",
               riesgo="Spraying in a red hour puts at risk", anotar="Save to field notebook",
               anotado="Saved to cuaderno.csv", actualizar="Refresh forecast", sin_red="Offline: using the saved forecast.",
               bajado="Forecast downloaded", aviso="Decision support, not an order. The product label rules. "
               "At dawn and dusk, with wind under 3 km/h, a thermal inversion is possible: do not spray.",
               fecha="Pick a day of 2026 (never seen by the model)", falsos="Hours marked suitable that were NOT",
               horas="hours", idioma="Language", hora="Hour", porque="Why",
               viejo="The saved forecast is {dias} old, not from today. Press «Refresh forecast».",
               sin_horas="The saved forecast has no hours for tomorrow. Press «Refresh forecast».",
               sin_dato="no station data", n_sin_dato="{n} without station data (grey): not counted as false.",
               costo_help="Example assumption: there is no public figure for Santa Cruz. Type your real cost.",
               chip_zona="Norte Integrado, Santa Cruz", chip_offline="Works offline: local model and data",
               aplica_de="Spray from {a} to {b}", espera="Wait: no suitable hour", n_horas="{n}",
               decide_modelo="Decided by the local model (AI) · the fixed rule marks {n}",
               decide_regla="Decided by the fixed rule (no saved model)",
               en_pron="What the forecast shows: {lista}", de_h="{k} of {n} h",
               m_lluvia="rain within the next 6 h", m_viento="wind outside 3-12 km/h",
               m_dt="air too dry or too humid (Delta T outside 2-10)",
               tm="no rain {a} % · wind in range {b} % · Delta T in range {c} % · suitable {d} %",
               choque="The fixed rule sees {n} ({lista}). The model rejects {las}: the probability that "
               "the hour is suitable reaches at most {pmax} % (it needs {umbral} %). In 2026, with the same number of alerts, "
               "the model gave {menos} % fewer false greens than the fixed rule (resultados.md §1).",
               choque_inv="The model sees {n} ({lista}) that the fixed rule rejects.",
               franja_de="{dia} · hour by hour", pasado="Day after tomorrow · {dia}", pasado_si="best window from {a} to {b} ({n} h)",
               pasado_no="no window either. {lista}",
               duda_l="Barely suitable (counts as suitable; the model hesitates)", donde_r="Where it went wrong · rule: {r} · model: {m}", ninguna="none", gris_l="No station data",
               tooltip="Tap or hover an hour to see why.",
               riesgo_txt="Spraying in a red hour puts the pass at risk: Bs {total} ({ha} ha × Bs {costo}). "
               "Bs {costo}/ha is an example assumption with no public source: set your own cost in the sidebar.",
               confianza="<b>How much to trust a green?</b> In 2026, out of every 100 hours the fixed rule marked suitable, {r} were not; "
               "with the model, {m} (with its fixed threshold of {u}, the one this screen uses · resultados.md §1).",
               hxh="Hour by hour: why", c_lluvia="Rain next 6 h (mm)", c_viento="Wind at 2 m (km/h)",
               c_dt_help="Difference between air temperature and wet-bulb temperature. Suitable range: 2 to 10 (INTA Oliveros). "
               "Why it matters: too low, the droplet is slow to dry; too high, it evaporates before reaching the weed.",
               c_p="Model: probability of suitable (%)",
               tu_decision="Your decision (the AI suggests, you decide)", aplico="I spray", espero="I wait",
               responsable="Who decides (responsible)", sin_nombre="no name", s_aplico="spray", s_espero="wait",
               contra="You decided differently from what the model suggests ({sug}). It is recorded: the decision is yours.",
               ya_anotado="That same decision was already saved: not duplicated.", ultimas="Latest field notebook entries",
               pl=dict(d=("day", "days"), h=("hour", "hours"), ha=("suitable hour", "suitable hours"), las=("it", "them"),
                       has=("suitable hour in a row", "suitable hours in a row"), hm=("hour that was no good", "hours that were no good")),
               w_dias=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
               elegir="Pick a real day of 2026", gana="model wins", pierde="model loses", otro="Other day",
               franjas="Rows 1 and 2: what the forecast said the day before · row 3: what actually happened at the Viru Viru station",
               frase_r="Following the rule, you would have sprayed in {r}; with the model, in {m}.",
               sub_r="hours it called «suitable» and the station measured they were not",
               e_regla="Fixed rule (no AI)", e_regla_s="false greens out of {d} alerts ({pct} %)",
               e_mod="Local model (AI), same alerts", e_mod_s="out of {d} alerts ({pct} %) · {menos} % fewer than the rule",
               e_aj="Against a rule tuned on 2024-2025 (no AI)", e_aj_s="false greens: from {a} to {b}, with the same number of alerts",
               e_ic="Could it be luck? We measured it", e_ic_s="fewer false greens in 2026 · 95 % interval: {a} to {b} ({n} resamples), does not cross zero · better on {m} days, equal on {i}, worse on {pe} · interval conditional on these predictions; treats days as independent",
               menos_n="fewer",
               e_base="Tested on {d} days and {h} working hours of 2026 the model never saw. Truth: Viru Viru METAR station (about 35 km from Montero).",
               e_pierde="Where it loses: {meses} (more false greens than the rule).",
               e_decimos="What we claim: {a} % fewer false greens than the manual rule; ~{b} % against a tuned rule with the same number of alerts.",
               e_todo="See the full evaluation (resultados.md)", e_nota="Full tables in Spanish.", sin_eval="`evaluar.py` has not been run yet.",
               fuentes="Sources & responsible use", f_t="Where each piece of data comes from", f_r="Responsible use of AI",
               c_detalle="See the full clima_nasa.md", c_nota="In Spanish.",
               meses=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
               riesgo_r="Each of those hours puts the whole pass at risk: Bs {total} ({ha} ha × Bs {costo}, example assumption with no public source).",
               v_titulo="🎙️ Ask or dictate (offline)", v_grabar="Record a question or a note",
               v_texto="What I understood (if I got it wrong, fix it here; you can also type)",
               v_ej="For example: «What time should I spray tomorrow?», «And the day after tomorrow?», «Why can't I spray?», "
               "«How much do I risk?» or «I sprayed field 3 from 9 to 11, 80 hectares».",
               v_tiempo="Understood in {s} s, on this laptop, offline (Whisper small)",
               v_falla="Voice does not work on this laptop (Whisper did not load or the audio could not be read). The rest of "
               "the screen works the same, and the question can be typed.",
               v_no_entendi="I did not understand a question or a note, and I do not make up answers. Try one of the examples.",
               v_entendi="Understood as: {tipo}. The answer is the same one this screen computes.",
               v_tipo=dict(pregunta_manana="question about tomorrow", pregunta_pasado="question about the day after tomorrow",
                           por_que="why question", riesgo="how much is at risk", anotacion="field notebook entry",
                           no_entendi="not understood"),
               v_sin_pasado="The saved forecast does not have the full day after tomorrow.",
               v_revisa="Check and fix: it is saved to the notebook only when you press «Confirm».",
               v_fecha="Date", v_desde="From (hour)", v_hasta="To (hour)", v_nota="Note",
               v_confirmar="Confirm and save to the notebook", v_ok="Saved to cuaderno.csv · input: {e}.",
               v_e={"voz": "voice", "voz corregida": "corrected voice", "texto": "typed"}),
}

FUENTES = {
    "es": """
| Fuente | Qué sacamos de ahí | Para qué se usa |
|---|---|---|
| **Open-Meteo, Previous Runs API** (`previous-runs-api.open-meteo.com`) | El pronóstico emitido la víspera de cada hora (`_previous_day1`), desde el 19/01/2024 | Entrada de la regla y del modelo; con eso se entrena y se mide |
| **Open-Meteo, Forecast API** (`api.open-meteo.com`) | El pronóstico de mañana y pasado mañana | La pestaña Mañana. Se guarda en `datos/pronostico.json` para andar sin internet |
| **Iowa Environmental Mesonet, archivo ASOS/METAR** (`mesonet.agron.iastate.edu`) | Lo que midió cada hora la estación del aeropuerto Viru Viru (METAR SLVR, Warnes) | **La verdad**: con qué se entrena el modelo y se cuentan los verdes falsos |
| **NASA POWER, API Hourly v2.10.5** (`power.larc.nasa.gov`) | 25 años (2001-2025) de reanálisis MERRA-2 en el punto de la estación | Solo contexto (pestaña de 25 años). No decide la hora |
| **NOAA CPC, índice ONI** (`cpc.ncep.noaa.gov/data/indices/oni.ascii.txt`) | La fase de El Niño / La Niña de cada año | Comparar años El Niño y La Niña |
| **Etiqueta del glifosato** (UBA; etiqueta SAG Chile, 03/03/2021) | 4 a 6 h sin lluvia después de aplicar | Usamos 6 h |
| **INTA Pergamino** e **INTA Oliveros** | Viento mínimo 3 km/h (Pergamino); viento máximo 12 km/h y Delta T 2 a 10 (Oliveros) | Los umbrales de «hora apta» |
| **FAO-56, ecuación 47** | El perfil del viento con la altura | Pasar el viento de 10 m a 2 m (× 0,748), más cerca del botalón |
| **Stull (2011)** | La fórmula del bulbo húmedo | Calcular el Delta T |
| **Agrofy News, «Ventana de aplicación»** (consultado el 29/11/2026) | Lo que ya existe: pronóstico + umbrales fijos | Nuestra línea base: la regla fija (sin IA) |
| **LightGBM**, pandas, numpy, Streamlit, Altair, requests | Librerías de código abierto | El modelo son tres clasificadores LightGBM chicos, uno por condición |
| **Whisper «small»** (OpenAI, licencia MIT) con **faster-whisper** (SYSTRAN, licencia MIT) | Pasar la voz a texto en la laptop, sin internet (CPU, int8) | La sección de voz de la pestaña Mañana. Solo transcribe: no responde |

*The data was obtained from NASA Langley Research Center's POWER project funded through the NASA Earth Science Division.*
""",
    "en": """
| Source | What we took from it | What it is used for |
|---|---|---|
| **Open-Meteo, Previous Runs API** (`previous-runs-api.open-meteo.com`) | The forecast issued the day before each hour (`_previous_day1`), since 19/01/2024 | Input of the rule and the model; used to train and to evaluate |
| **Open-Meteo, Forecast API** (`api.open-meteo.com`) | The forecast for tomorrow and the day after | The Tomorrow tab. Saved in `datos/pronostico.json` to work offline |
| **Iowa Environmental Mesonet, ASOS/METAR archive** (`mesonet.agron.iastate.edu`) | What the Viru Viru airport station measured every hour (METAR SLVR, Warnes) | **The truth**: what the model learns from and what false greens are counted against |
| **NASA POWER, Hourly API v2.10.5** (`power.larc.nasa.gov`) | 25 years (2001-2025) of MERRA-2 reanalysis at the station point | Context only (25-year tab). It does not pick the hour |
| **NOAA CPC, ONI index** (`cpc.ncep.noaa.gov/data/indices/oni.ascii.txt`) | The El Niño / La Niña phase of each year | Comparing El Niño and La Niña years |
| **Glyphosate label** (UBA; SAG Chile label, 03/03/2021) | 4 to 6 h without rain after spraying | We use 6 h |
| **INTA Pergamino** and **INTA Oliveros** | Minimum wind 3 km/h (Pergamino); maximum wind 12 km/h and Delta T 2 to 10 (Oliveros) | The «suitable hour» thresholds |
| **FAO-56, equation 47** | The wind profile with height | Converting wind from 10 m to 2 m (× 0.748), closer to the boom |
| **Stull (2011)** | The wet-bulb formula | Computing Delta T |
| **Agrofy News, «Ventana de aplicación»** (accessed 29/11/2026) | What already exists: forecast + fixed thresholds | Our baseline: the fixed rule (no AI) |
| **LightGBM**, pandas, numpy, Streamlit, Altair, requests | Open-source libraries | The model is three small LightGBM classifiers, one per condition |
| **Whisper «small»** (OpenAI, MIT license) with **faster-whisper** (SYSTRAN, MIT license) | Speech to text on the laptop, offline (CPU, int8) | The voice section of the Tomorrow tab. It only transcribes: it does not answer |

*The data was obtained from NASA Langley Research Center's POWER project funded through the NASA Earth Science Division.*
""",
}

RESPONSABLE = {
    "es": """
- **Datos:** todas las fuentes son públicas (tabla de arriba). La verdad es una estación real, no otro modelo.
- **Privacidad:** corre en la máquina del usuario. El cuaderno de campo (`cuaderno.csv`) queda local. Lo único que sale a internet es el pedido del pronóstico, con las coordenadas de la estación, y solo al tocar «Actualizar pronóstico».
- **Sesgo y límites:** una sola estación (aeropuerto, a unos 35 km de Montero); menos de tres años de datos; en enero, marzo y septiembre de 2026 el modelo dio más verdes falsos que la regla. Los umbrales son de guías argentinas (INTA) y de la etiqueta: no hallamos una guía boliviana.
- **Alucinaciones:** no hay modelo de lenguaje en el producto (es LightGBM). El riesgo es un semáforo equivocado; por eso la pantalla muestra la tasa de error medida.
- **Voz, sin internet:** Whisper «small» (OpenAI, MIT) con faster-whisper (SYSTRAN, MIT) corre en la laptop. El audio se procesa en memoria: no se guarda ni sale de la laptop. Whisper solo pasa la voz a texto y puede equivocarse: por eso el texto aparece en un campo que la persona corrige antes de usarlo, y el cuaderno se guarda solo al confirmar, con la columna `entrada` (voz, voz corregida o texto). No hay modelo de lenguaje: la respuesta sale del modelo de la app, con los mismos textos de la pantalla; si no entiende, lo dice y no inventa.
- **Supervisión humana:** es apoyo a la decisión, no una orden. La etiqueta del producto manda. La persona elige «Aplico» o «Espero» y el cuaderno guarda qué sugirió el modelo, qué decidió y quién.
- **Código hecho con ayuda de IA:** declarado en `AI_USAGE.md`.
""",
    "en": """
- **Data:** every source is public (table above). The truth is a real station, not another model.
- **Privacy:** it runs on the user's machine. The field notebook (`cuaderno.csv`) stays local. The only thing sent to the internet is the forecast request, with the station coordinates, and only when «Refresh forecast» is pressed.
- **Bias and limits:** a single station (airport, about 35 km from Montero); less than three years of data; in January, March and September 2026 the model gave more false greens than the rule. Thresholds come from Argentine guides (INTA) and the label: we found no Bolivian guide.
- **Hallucinations:** there is no language model in the product (it is LightGBM). The risk is a wrong traffic light; that is why the screen shows the measured error rate.
- **Voice, offline:** Whisper «small» (OpenAI, MIT) with faster-whisper (SYSTRAN, MIT) runs on the laptop. The audio is processed in memory: it is not saved and never leaves the laptop. Whisper only turns speech into text and can get it wrong: that is why the text appears in a field the person fixes before using it, and the notebook is saved only on confirm, with the `entrada` column (voice, corrected voice or typed). There is no language model: the answer comes from the app's model, with the same texts as the screen; if it does not understand, it says so and makes nothing up.
- **Human oversight:** decision support, not an order. The product label rules. The person picks «I spray» or «I wait» and the notebook stores what the model suggested, what was decided and by whom.
- **Code written with AI help:** declared in `AI_USAGE.md`.
""",
}


@st.cache_data
def historia():
    return cargar()


@st.cache_resource
def modelo_guardado():
    try:
        from modelo import cargar_modelo
        return cargar_modelo()
    except Exception:
        return None


def leer_pronostico():
    j = json.loads((DATOS / "pronostico.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(j["hourly"]).rename(columns={"time": "hora"})
    df["hora"] = pd.to_datetime(df["hora"])
    return df.set_index("hora"), j["descargado"]


def prob_modelo(pron):
    """Probabilidades del modelo (por condición y 'p_apta'), o None si no hay modelo guardado."""
    m = modelo_guardado()
    if m is None:
        return None, None
    from modelo import predecir, rasgos
    modelos, info = m
    X = rasgos(pron).reindex(columns=info["rasgos"])
    return predecir(modelos, X), info


def cuantas(n, que, t):
    """'1 hora apta' / '2 horas aptas' (y en inglés), sin 'hora(s)'."""
    uno, varios = t["pl"][que]
    return f"{n} {uno if n == 1 else varios}"


def color_regla(apta):
    return apta.map({True: VERDE, False: ROJO})


def color_modelo(pr, info):
    """Verde: el modelo la da por apta con margen. Amarillo: apta justa. Rojo: no apta."""
    col = pd.Series(ROJO, index=pr.index)
    col[pr["p_apta"] >= info["umbral"]] = AMARILLO
    col[pr["p_apta"] >= info["umbral_cauto"]] = VERDE
    return col


def texto_modelo(pr, t):
    pc = (100 * pr[["ok_lluvia", "ok_viento", "ok_delta_t", "p_apta"]]).round().astype(int)
    return pc.apply(lambda f: t["tm"].format(a=f["ok_lluvia"], b=f["ok_viento"], c=f["ok_delta_t"], d=f["p_apta"]), axis=1)


CONDS = (("m_lluvia", "ok_lluvia"), ("m_viento", "ok_viento"), ("m_dt", "ok_delta_t"))


def motivo_txt(fila, t):
    """Por qué una hora no es apta, en el idioma elegido (el mismo criterio que regla.motivo)."""
    m = [t[k] for k, ok in CONDS if not fila[ok]]
    return ", ".join(m) if m else t["apta"].lower()


def lo_que_falla(c, t, top=2):
    """Las condiciones que fallan en el pronóstico, de la más frecuente a la menos: 'viento ... (11 de 13 h)'."""
    cuenta = sorted(((int((~c[ok]).sum()), t[k]) for k, ok in CONDS), reverse=True)
    return " · ".join(f"{txt} ({t['de_h'].format(k=k, n=len(c))})" for k, txt in cuenta[:top] if k > 0)


def horas_txt(serie):
    return ", ".join(f"{h.hour:02d}:00" for h in serie[serie].index)


def leyenda(t, gris=False):
    items = [(VERDE, t["apta"]), (AMARILLO, t["duda_l"]), (ROJO, t["noapta"])] + ([(GRIS, t["gris_l"])] if gris else [])
    pills = "".join(f'<span><i style="background:{c}"></i>{txt}</span>' for c, txt in items)
    st.markdown(f'<div class="leyenda">{pills}<span style="color:#6b766f">{t["tooltip"]}</span></div>', unsafe_allow_html=True)


def leer_resultados():
    r = AQUI / "resultados.md"
    return r.read_text(encoding="utf-8") if r.exists() else ""


def dato(texto, patron):
    """Una cifra copiada de resultados.md (o None si no está). Nunca se inventa: si no la encuentra, no se muestra."""
    m = re.search(patron, texto, re.M)
    return m.groups() if m else None


def coma(x, idioma):
    return str(x).replace(".", ",") if idioma == "es" else str(x)


CAMPOS = ["anotado", "fecha_aplicacion", "lote", "producto", "hectareas", "costo_ha_bs", "ventana", "horas_aptas",
          "pronostico_de", "decision_humana", "responsable", "nota", "entrada"]   # entrada: voz / voz corregida / texto; vacía = botón


def anotar(fila):
    """Agrega una fila al cuaderno. Si el archivo viene de una versión sin las columnas nuevas, las completa vacías."""
    f, filas, campos = AQUI / "cuaderno.csv", [], list(CAMPOS)
    if f.exists():
        with open(f, newline="", encoding="utf-8") as fh:
            lector = csv.DictReader(fh)
            filas = list(lector)
            campos += [c for c in (lector.fieldnames or []) if c not in campos]
    filas.append(fila)
    with open(f, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, restval="")
        w.writeheader()
        w.writerows(filas)


def franja(filas, t):
    """filas: lista de (nombre, serie de colores, serie de textos). Dibuja una franja por fila."""
    partes = []
    for nombre, colores, textos in filas:
        d = pd.DataFrame({"h": colores.index.hour, "color": colores.values, "txt": textos.values})
        d["fila"] = nombre
        partes.append(d)
    d = pd.concat(partes)
    # Eje por celdas: cada número queda en el CENTRO de su hora (06 a 18), no en el borde.
    d["hh"] = d["h"].map(lambda h: f"{h:02d}")
    d["hora_txt"] = d["hh"] + ":00"
    horas = [f"{h:02d}" for h in range(HORA_DESDE, HORA_HASTA + 1)]
    orden = [f[0] for f in filas]
    base = alt.Chart(d).encode(
        x=alt.X("hh:O", title=t["hora"], sort=horas, scale=alt.Scale(domain=horas), axis=alt.Axis(labelAngle=0)),
        y=alt.Y("fila:N", title=None, sort=orden, axis=alt.Axis(labelLimit=260)))
    barras = base.mark_rect(stroke="#0b1f17", strokeWidth=3, cornerRadius=4).encode(
        color=alt.Color("color:N", scale=None),
        tooltip=[alt.Tooltip("hora_txt:N", title=t["hora"]), alt.Tooltip("txt:N", title=t["porque"])])
    return (barras.properties(height=70 * len(filas) + 40)
            .configure_axis(labelFontSize=14, labelColor="#cfe3d6", titleFontSize=14, titleColor="#cfe3d6",
                            domain=False, ticks=False)
            .configure_view(stroke=None))


@st.cache_resource(show_spinner=False)
def modelo_voz():
    """Whisper se carga una sola vez, y solo cuando alguien usa la voz: la app no tarda más en abrir."""
    import voz
    return voz.cargar_modelo()


def tarjeta_voz(clase, dia, que, dets=(), pie=""):
    """La respuesta por voz, grande, con las mismas clases que la tarjeta de mañana."""
    cuerpo = "".join(f'<div class="det">{d}</div>' for d in dets if d)
    pie = f'<div class="det" style="opacity:.8;font-size:14px;margin-top:6px">{pie}</div>' if pie else ""
    st.markdown(f'<div class="tarjeta {clase}"><div class="dia">{dia}</div><div class="que">{que}</div>{cuerpo}{pie}</div>',
                unsafe_allow_html=True)


def seccion_voz(r):
    """🎙️ Pregunta o dictado, sin internet. r: lo que la pestaña Mañana YA calculó (no se calcula nada nuevo).

    Grabar -> Whisper local -> texto editable (supervisión humana) -> voz.interpretar (reglas, sin modelo de
    lenguaje) -> la misma respuesta de la pantalla, o el cuaderno precargado que se guarda solo al confirmar.
    """
    import voz
    st.markdown(diseno.rotulo("mic", t["v_titulo"].replace("🎙️", "").strip(), ' data-seccion="🎙️"'), unsafe_allow_html=True)
    audio = st.audio_input(t["v_grabar"], key="v_audio")
    if audio is not None:
        datos = audio.getvalue()
        firma = hashlib.md5(datos).hexdigest()
        if st.session_state.get("v_firma") != firma:   # cada grabación se transcribe una sola vez
            st.session_state["v_firma"] = firma
            try:
                with st.spinner("Whisper…"):
                    texto, seg = voz.transcribir(datos, idioma, modelo=modelo_voz())
                st.session_state.update(v_texto=texto, v_trans=texto, v_seg=seg, v_error=False)
            except Exception:
                st.session_state.update(v_trans=None, v_seg=None, v_error=True)
    if st.session_state.get("v_error"):
        st.caption(t["v_falla"])
    texto = st.text_area(t["v_texto"], key="v_texto", height=68, placeholder=t["v_ej"])
    trans, seg = st.session_state.get("v_trans"), st.session_state.get("v_seg")
    if seg is not None and trans:
        st.caption(t["v_tiempo"].format(s=coma(f"{seg:.1f}", idioma)))
    if not texto.strip():
        st.caption(t["v_ej"])
        return
    q = voz.interpretar(texto, idioma)
    st.caption(t["v_entendi"].format(tipo=t["v_tipo"][q["tipo"]]))
    if q["tipo"] == "pregunta_manana":
        st.markdown(r["tarjeta"], unsafe_allow_html=True)
    elif q["tipo"] == "pregunta_pasado":
        if r["pasado"] is None:
            st.info(t["v_sin_pasado"])
        else:
            titulo2, v2, c2, quien2 = r["pasado"]
            if v2:
                tarjeta_voz("t-ok", titulo2, t["aplica_de"].format(a=f"{v2[0].hour:02d}:00", b=f"{v2[0].hour + v2[1]:02d}:00"),
                            [t["n_horas"].format(n=cuantas(v2[1], "has", t))], quien2)
            else:
                tarjeta_voz("t-no", titulo2, t["espera"], [t["en_pron"].format(lista=lo_que_falla(c2, t))], quien2)
    elif q["tipo"] == "por_que":
        tarjeta_voz(r["clase"], r["dia_txt"], r["que"],
                    [t["en_pron"].format(lista=r["falla"]) if r["falla"] else "", r["choque"]], r["quien"])
    elif q["tipo"] == "riesgo":
        tarjeta_voz("t-gris", t["riesgo"], f"Bs {r['total']}", [r["riesgo_txt"]])
        if r["confianza"]:
            st.markdown(r["confianza"], unsafe_allow_html=True)
    elif q["tipo"] == "no_entendi":
        st.info(t["v_no_entendi"])
    else:
        # Anotación: el cuaderno precargado. Nada se guarda hasta que la persona confirma.
        entrada = "texto" if not trans else ("voz" if texto.strip() == trans.strip() else "voz corregida")
        h = hashlib.md5(texto.encode("utf-8")).hexdigest()[:10]   # si corrige el texto, los campos se recalculan
        hoy = datetime.now().date()
        with st.form(f"v_form_{h}"):
            st.caption(t["v_revisa"])
            c1, c2, c3 = st.columns(3)
            dec = c1.radio(t["tu_decision"], ["aplico", "espero"], index=0 if q["decision"] == "aplico" else 1,
                           horizontal=True, format_func=lambda x: t[x], key=f"v_dec_{h}")
            lote_v = c2.text_input(t["lote"], value=f"{t['lote']} {q['lote']}" if q["lote"] else lote, key=f"v_lote_{h}")
            ha_v = c3.number_input(t["ha"], 1, 5000, int(min(max(round(q["hectareas"] or ha), 1), 5000)), key=f"v_ha_{h}")
            c4, c5, c6 = st.columns(3)
            fecha_v = c4.date_input(t["v_fecha"], value={"hoy": hoy, "ayer": hoy - timedelta(days=1)}.get(q["dia"], r["manana"]),
                                    format="DD/MM/YYYY", key=f"v_fecha_{h}")
            desde_v = c5.number_input(t["v_desde"], 0, 23, q["desde"], key=f"v_desde_{h}")
            hasta_v = c6.number_input(t["v_hasta"], 0, 23, q["hasta"], key=f"v_hasta_{h}")
            nota_v = st.text_input(t["v_nota"], value=q["nota"] or "", key=f"v_nota_{h}")
            confirmado = st.form_submit_button(t["v_confirmar"], type="primary")
        if confirmado:
            if dec == "espero":
                ventana = "esperar"
            elif desde_v is not None and hasta_v is not None:
                ventana = f"{int(desde_v):02d}:00-{int(hasta_v):02d}:00"
            else:
                ventana = f"{int(desde_v):02d}:00" if desde_v is not None else ""
            fila = dict(anotado=datetime.now().strftime("%Y-%m-%d %H:%M"), fecha_aplicacion=str(fecha_v), lote=lote_v,
                        producto="glifosato (desecante de presiembra)", hectareas=ha_v, costo_ha_bs=costo, ventana=ventana,
                        horas_aptas=r["horas_aptas"] if fecha_v == r["manana"] else "", pronostico_de=r["bajado"],
                        decision_humana=dec, responsable=responsable.strip() or t["sin_nombre"], nota=nota_v.strip(),
                        entrada=entrada)
            firma_fila = tuple(str(fila[k]) for k in fila if k != "anotado")
            if st.session_state.get("v_guardada") == firma_fila:   # un segundo toque no duplica la fila
                st.info(t["ya_anotado"])
            else:
                anotar(fila)
                st.session_state["v_guardada"] = firma_fila
                st.success(t["v_ok"].format(e=t["v_e"][entrada]))


def mejor_ventana(apta):
    """La racha más larga de horas aptas seguidas."""
    mejor, ini, largo = None, None, 0
    for h, ok in apta.items():
        if ok:
            ini = h if largo == 0 else ini
            largo += 1
            if mejor is None or largo > mejor[1]:
                mejor = (ini, largo)
        else:
            largo = 0
    return mejor


def del_dia(df, dia):
    d = df[df.index.normalize() == pd.Timestamp(dia)]
    return d[(d.index.hour >= HORA_DESDE) & (d.index.hour <= HORA_HASTA)]


CSS = """<style>
.block-container {max-width: 1150px; padding-top: 2.2rem;}
footer {visibility: hidden;}
.stTabs [data-baseweb="tab-list"] {gap: 4px; overflow-x: auto;}
.stTabs [data-baseweb="tab"] {font-size: 16px; padding: 10px 14px; white-space: nowrap;}
.cab {display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 10px;
      border-bottom: 1px solid #d9e3dc; padding-bottom: 12px; margin-bottom: 6px;}
.cab h1 {font-size: 1.9rem; margin: 0; padding: 0; line-height: 1.15; color: #1f2a24;}
.cab .pre {font-size: 1.05rem; color: #55615a; margin-top: 4px;}
.chips {display: flex; flex-wrap: wrap; gap: 6px;}
.chip {font-size: 14px; padding: 4px 10px; border-radius: 999px; background: #eaf2ec; color: #24543a;
       border: 1px solid #cfe1d5; white-space: nowrap;}
.chip.off {background: #fff6e0; color: #6b4e00; border-color: #f0dca4;}
.tarjeta {border-radius: 14px; padding: 20px 24px; color: #fff; margin: 6px 0 12px 0;}
.tarjeta .dia {font-size: 15px; opacity: .92; text-transform: uppercase; letter-spacing: .04em;}
.tarjeta .que {font-size: 38px; font-weight: 700; line-height: 1.15; margin: 4px 0;}
.tarjeta .det {font-size: 16px; opacity: .95;}
.t-ok {background: #2e9e5b;} .t-no {background: #b8394a;} .t-gris {background: #5f6b64;}
.chica {border-radius: 12px; padding: 12px 16px; background: #fff; border: 1px solid #d9e3dc; margin: 4px 0 10px 0;}
.chica b {font-size: 17px;}
.rotulo {font-size: 17px; font-weight: 700; color: #1f2a24; margin: 14px 0 -4px 0;}
.leyenda {display: flex; flex-wrap: wrap; gap: 14px; font-size: 15px; color: #3a463f; margin: -6px 0 6px 0;}
.leyenda span {display: inline-flex; align-items: center; gap: 6px;}
.leyenda i {width: 14px; height: 14px; border-radius: 3px; display: inline-block;}
.versus {display: flex; gap: 12px; flex-wrap: wrap; margin: 8px 0;}
.versus > div {flex: 1 1 240px; border-radius: 14px; padding: 16px 20px; border: 1px solid #d9e3dc; background: #fff;}
.versus .n {font-size: 48px; font-weight: 700; line-height: 1.05;}
.versus .gana {border: 2px solid #2e9e5b; background: #f0f8f2;} .versus .gana .n {color: #2e9e5b;}
.versus .pierde {border: 2px solid #d1495b; background: #fdf1f2;} .versus .pierde .n {color: #b8394a;}
.versus.medida > div {flex: 1 1 200px;} .versus.medida .n {font-size: 34px; white-space: nowrap;}
.versus .lbl {font-size: 15px; font-weight: 600;} .versus .sub {font-size: 14.5px; color: #45514a;}
/* Celular: el título no queda debajo del botón de la barra lateral. */
@media (max-width: 640px) {.block-container {padding-top: 3.6rem;} .tarjeta .que {font-size: 30px;} .cab h1 {font-size: 1.6rem;}}
</style>"""

st.set_page_config(page_title="Ventana de desecación · Burndown window", page_icon="🌱", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(diseno.CSS, unsafe_allow_html=True)
idioma = st.sidebar.radio("Idioma / Language", ["es", "en"], horizontal=True, key="idioma",
                          format_func={"es": "Español", "en": "English"}.get)
t = T[idioma]
# Claves fijas: la etiqueta cambia con el idioma, y sin clave Streamlit volvía todo a los valores de fábrica.
ha = st.sidebar.number_input(t["ha"], 1, 5000, 80, key="ha")
costo = st.sidebar.number_input(t["costo"], 0, 5000, 150, help=t["costo_help"], key="costo")
if st.session_state.get("lote") in (None, "Lote 1", "Field 1"):
    st.session_state["lote"] = "Lote 1" if idioma == "es" else "Field 1"
lote = st.sidebar.text_input(t["lote"], key="lote")
responsable = st.sidebar.text_input(t["responsable"], key="responsable")
if st.sidebar.button(t["actualizar"]):
    try:
        from bajar_datos import bajar_pronostico
        bajar_pronostico()
    except Exception:
        st.sidebar.warning(t["sin_red"])
# Modo productor (por defecto): una sola pantalla con la respuesta, para el que aplica. Cómo se midió (repetir un
# día, medición, contexto de 25 años, fuentes) queda en las diapositivas y en el repo; acá, solo tras este interruptor.
jurado = st.sidebar.toggle({"es": "Ver cómo lo medimos (jurado)", "en": "See how we measured it (jury)"}[idioma],
                           key="jurado")
_, bajado_cab = leer_pronostico()
st.markdown(diseno.cabecera(
    t["titulo"], t["sub"],
    diseno.chip("pin", t["chip_zona"]) + diseno.chip("satelite", f'{t["bajado"]}: {bajado_cab}')
    + diseno.chip("sinred", t["chip_offline"], "off")), unsafe_allow_html=True)


VIVO_CSS = """<style>
.vivo {border-radius: 18px; padding: 14px 18px; margin: 4px 0 10px; border: 1px solid rgba(120,200,150,.35);
       background: rgba(30,90,60,.22); display: flex; flex-direction: column; gap: 8px; animation: vivoEntra .35s ease-out;}
.vivo .fila {display: flex; align-items: center; gap: 12px; flex-wrap: wrap;}
.vivo .pt {width: 14px; height: 14px; border-radius: 50%; background: #47c47a; flex: none; animation: vivoLatido 1.4s infinite;}
.vivo .est {font-size: 20px; font-weight: 700;}
.vivo .sub {font-size: 14.5px; opacity: .8;}
.vivo .frase {font-size: 19px; font-style: italic;}
.vivo.grabando {border-color: rgba(230,90,110,.6); background: rgba(160,40,60,.22);}
.vivo.grabando .pt {background: #e0566e; animation-duration: .7s;}
.vivo.procesando .pt {background: #e8c060; animation: none; border: 3px solid rgba(232,192,96,.3); border-top-color: #e8c060;
                      background: transparent; animation: vivoGira .8s linear infinite;}
.vivo.listo, .vivo.anotado {border-color: rgba(71,196,122,.7); animation: vivoEntra .35s ease-out, vivoBrillo 1.6s ease-out;}
.vivo .ondas {display: inline-flex; gap: 3px; align-items: center; height: 22px;}
.vivo .ondas i {width: 4px; border-radius: 2px; background: currentColor; animation: vivoOnda 1s ease-in-out infinite;}
.vivo .ondas i:nth-child(2) {animation-delay: .15s} .vivo .ondas i:nth-child(3) {animation-delay: .3s}
.vivo .ondas i:nth-child(4) {animation-delay: .45s} .vivo .ondas i:nth-child(5) {animation-delay: .6s}
@keyframes vivoLatido {0% {box-shadow: 0 0 0 0 rgba(71,196,122,.6)} 100% {box-shadow: 0 0 0 14px rgba(71,196,122,0)}}
@keyframes vivoGira {to {transform: rotate(360deg)}}
@keyframes vivoEntra {from {opacity: 0; transform: translateY(-6px)} to {opacity: 1; transform: none}}
@keyframes vivoBrillo {0% {box-shadow: 0 0 0 0 rgba(71,196,122,.55)} 100% {box-shadow: 0 0 0 22px rgba(71,196,122,0)}}
@keyframes vivoOnda {0%, 100% {height: 5px} 50% {height: 22px}}
@media (prefers-reduced-motion: reduce) {.vivo, .vivo * {animation: none !important}}
</style>"""


def _esc(x):
    return str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@st.fragment(run_every=1)
def celular_en_vivo():
    """Lee .celular/estado.json (lo escribe celular.py) y muestra en qué está el celular. Solo lee: no decide nada.
    Si celular.py no está abierto (el archivo no existe o su pulso tiene más de 6 s), no muestra nada."""
    try:
        e = json.loads((AQUI / ".celular" / "estado.json").read_text(encoding="utf-8"))
    except Exception:
        return
    if time.time() - float(e.get("vivo", 0)) > 6:
        return
    es = idioma == "es"
    fase = e.get("fase", "esperando")
    conectado = time.time() - float(e.get("visto", 0)) < 12
    if fase in ("listo", "anotado") and time.time() - float(e.get("desde", 0)) > 45:
        fase = "conectado" if conectado else "esperando"   # el resultado queda 45 s y vuelve a escuchar
    if fase == "conectado" and not conectado:
        fase = "esperando"
    ondas = '<span class="ondas">' + "<i></i>" * 5 + "</span>"
    ip = (e.get("ips") or ["192.168.137.1"])[0]
    textos = {
        "esperando": ("Esperando al celular" if es else "Waiting for the phone",
                      (f"Abrí https://{ip}:8601 · código {e.get('codigo', '')}" if es
                       else f"Open https://{ip}:8601 · code {e.get('codigo', '')}")),
        "conectado": ("📱 Celular conectado · escuchando…" if es else "📱 Phone connected · listening…",
                      "Preguntale o dictale desde el celular. Sin internet." if es else "Ask or dictate from the phone. Offline."),
        "grabando": (("🎙️ El celular está grabando " if es else "🎙️ The phone is recording ") + ondas,
                     "Cuando toque otra vez, el audio llega acá por wifi." if es else "When tapped again, the audio comes here over wifi."),
        "procesando": ("📥 Recibido desde el celular · Whisper lo está pasando a texto…" if es
                       else "📥 Received from the phone · Whisper is transcribing…",
                       (f"{e.get('kb', '')} KB de audio, procesados en esta laptop" if es else f"{e.get('kb', '')} KB of audio, processed on this laptop")),
        "listo": ("✅ Recibido desde el celular" if es else "✅ Received from the phone",
                  (f"{e.get('hora', '')} · entendido en {str(e.get('seg')).replace('.', ',')} s, sin internet" if es and e.get("seg")
                   else f"{e.get('hora', '')}")),
        "anotado": ("📒 Anotado en el cuaderno desde el celular" if es else "📒 Logged in the notebook from the phone", e.get("hora", "")),
        "error": ("⚠️ No se pudo leer el audio del celular" if es else "⚠️ Could not read the phone's audio",
                  "Pedile que lo escriba." if es else "Ask to type it."),
    }
    est, sub = textos.get(fase, textos["esperando"])
    cuerpo = ""
    if fase == "listo" and e.get("texto"):
        cuerpo += f'<div class="frase">«{_esc(e["texto"])}»</div>'
        tj = e.get("tarjeta")
        if tj:
            dets = "".join(f'<div class="det">{_esc(d)}</div>' for d in (tj.get("dets") or [])[:2])
            cuerpo += (f'<div class="tarjeta {_esc(tj.get("clase", "t-gris"))}" style="margin:2px 0 0"><div class="dia">{_esc(tj.get("dia", ""))}</div>'
                       f'<div class="que">{_esc(tj.get("que", ""))}</div>{dets}</div>')
        elif e.get("anotacion"):
            cuerpo += f'<div class="sub">{"Dictado: el celular muestra la anotación para revisar y confirmar." if es else "Dictation: the phone shows the note to review and confirm."}</div>'
    if fase == "anotado" and e.get("anotacion"):
        a = e["anotacion"]
        cuerpo += f'<div class="frase">{_esc(a.get("decision_humana", ""))} · {_esc(a.get("lote", ""))} · {_esc(a.get("hectareas", ""))} ha · {_esc(a.get("ventana", ""))}</div>'
    st.markdown(VIVO_CSS + f'<div class="vivo {fase}"><div class="fila"><span class="pt"></span><span class="est">{est}</span></div>'
                f'<div class="sub">{_esc(sub) if "<" not in str(sub) else sub}</div>{cuerpo}</div>', unsafe_allow_html=True)


if CELULAR_EN_VIVO:
    celular_en_vivo()
if jurado:
    tab_m, tab_r, tab_e, tab_c, tab_f = st.tabs([t["manana"], t["repetir"], t["medicion"], t["contexto"], t["fuentes"]])
else:
    tab_m = st.container()

def pestana_manana():
    """Pestaña Mañana. Si el pronóstico no trae mañana, avisa y vuelve: las otras pestañas se siguen dibujando."""
    pron, bajado = leer_pronostico()
    # "Mañana" es la fecha de HOY + 1, no la del archivo guardado (C3).
    hoy = datetime.now().date()
    manana = hoy + timedelta(days=1)
    dia_bajado = datetime.strptime(bajado, "%Y-%m-%d %H:%M").date()
    c_all = condiciones(pron)
    c = del_dia(c_all, manana)
    if dia_bajado != hoy:
        st.warning(t["viejo"].format(dias=cuantas((hoy - dia_bajado).days, "d", t)))
    if c.empty:
        st.error(t["sin_horas"])
        return
    prob, info = prob_modelo(pron)
    decision = c["apta"]
    filas = [(t["regla"], color_regla(c["apta"]), c.apply(motivo_txt, axis=1, t=t))]
    p = None
    if prob is not None:
        p = del_dia(prob, manana)
        filas.append((t["modelo"], color_modelo(p, info), texto_modelo(p, t)))
        decision = p["p_apta"] >= info["umbral"]
    v = mejor_ventana(decision)
    if not jurado and len(filas) > 1:
        filas = filas[1:]   # una sola franja: la respuesta. La regla fija al lado es para el jurado

    # 1. La respuesta, arriba y grande.
    dia_txt = f"{t['manana']} · {t['w_dias'][manana.weekday()]} {manana.strftime('%d/%m')}"
    quien = t["decide_modelo"].format(n=cuantas(int(c["apta"].sum()), "ha", t)) if p is not None else t["decide_regla"]
    if v:
        que, clase = t["aplica_de"].format(a=f"{v[0].hour:02d}:00", b=f"{v[0].hour + v[1]:02d}:00"), "t-ok"
        det = t["n_horas"].format(n=cuantas(v[1], "has", t))
    else:
        que, clase, det = t["espera"], "t-no", t["en_pron"].format(lista=lo_que_falla(c, t))
    quien_html = f'<div class="det" style="opacity:.8;font-size:14px;margin-top:6px">{quien}</div>' if jurado else ""
    tarjeta = (f'<div class="tarjeta {clase}"><div class="dia">{dia_txt}</div><div class="que">{que}</div>'
               f'<div class="det">{det}</div>{quien_html}</div>')
    st.markdown(tarjeta, unsafe_allow_html=True)

    # 1 bis. Lo mismo, para verlo de un golpe: el reloj del día, los números y el clima hora por hora.
    # Solo dibuja (diseno.py): los colores salen de la misma decisión de arriba.
    colores = color_modelo(p, info) if p is not None else color_regla(c["apta"])
    clases = colores.map({VERDE: "ok", AMARILLO: "duda", ROJO: "no"}).fillna("no")
    textos_h = texto_modelo(p, t) if p is not None else c.apply(motivo_txt, axis=1, t=t)
    pron_dia = del_dia(pron, manana)
    total = f"{ha * costo:,.0f}".replace(",", "." if idioma == "es" else ",")
    st.markdown(diseno.panel_doble(diseno.reloj(colores, v, idioma, textos_h),
                                   diseno.kpis(c, int(decision.sum()), pron_dia, total, ha, costo, idioma)),
                unsafe_allow_html=True)
    st.markdown(diseno.tira_clima(c, pron_dia, clases, idioma, p, info["umbral"] if p is not None else None),
                unsafe_allow_html=True)

    # 2. Cuando la regla y el modelo no coinciden, se explica con el número.
    res = leer_resultados()
    menos = dato(res, r"el modelo baja los verdes falsos ([\d.]+) % \(485")
    choque = None
    if jurado and p is not None and decision.sum() == 0 and c["apta"].sum() > 0:
        n_r = int(c["apta"].sum())
        choque = t["choque"].format(n=cuantas(n_r, "ha", t), las=t["pl"]["las"][n_r != 1], lista=horas_txt(c["apta"]),
                                    pmax=round(100 * p["p_apta"].max()), umbral=coma(round(100 * info["umbral"], 1), idioma),
                                    menos=coma(menos[0], idioma) if menos else "?")
        st.warning(choque)
    elif jurado and p is not None and c["apta"].sum() == 0 and decision.sum() > 0:
        choque = t["choque_inv"].format(n=cuantas(int(decision.sum()), "ha", t), lista=horas_txt(decision))
        st.info(choque)

    # 3. El porqué: la franja, su leyenda y la tabla hora por hora.
    if jurado:   # el productor ya tiene el reloj; la franja con la regla al lado es para el jurado
        st.markdown(diseno.rotulo("calendario", t["franja_de"].format(dia=dia_txt)), unsafe_allow_html=True)
        st.altair_chart(franja(filas, t), width="stretch")
    leyenda(t)
    with st.expander(t["hxh"]):
        # Un decimal siempre, con coma en español (como el resto de la pantalla).
        un_dec = lambda serie: [coma(f"{x:.1f}", idioma) for x in serie]
        tabla = pd.DataFrame({t["hora"]: [f"{h.hour:02d}:00" for h in c.index],
                              t["c_lluvia"]: un_dec(c["lluvia_6h"]),
                              t["c_viento"]: un_dec(c["viento_2m"]),
                              "Delta T": un_dec(c["delta_t"])})
        if p is not None:
            tabla[t["c_p"]] = (100 * p["p_apta"]).round().astype(int).values
        tabla[t["regla"]] = [("✔ " if a_ else "✖ ") + m for a_, m in zip(c["apta"], c.apply(motivo_txt, axis=1, t=t))]
        st.dataframe(tabla, hide_index=True, width="stretch", height=36 * (len(tabla) + 1) + 4,
                     column_config={"Delta T": st.column_config.TextColumn("Delta T", help=t["c_dt_help"]),
                                    t["regla"]: st.column_config.TextColumn(t["regla"], width="large")})

    # 4. Pasado mañana, si el pronóstico guardado lo trae completo (sirve sin internet).
    pm = manana + timedelta(days=1)
    c2 = del_dia(c_all, pm)
    pasado = None
    if len(c2) == HORA_HASTA - HORA_DESDE + 1:
        d2 = c2["apta"]
        if prob is not None:
            d2 = del_dia(prob, pm)["p_apta"] >= info["umbral"]
        v2 = mejor_ventana(d2)
        txt2 = (t["pasado_si"].format(a=f"{v2[0].hour:02d}:00", b=f"{v2[0].hour + v2[1]:02d}:00", n=v2[1]) if v2
                else t["pasado_no"].format(lista=t["en_pron"].format(lista=lo_que_falla(c2, t))))
        titulo2 = t["pasado"].format(dia=t["w_dias"][pm.weekday()] + " " + pm.strftime("%d/%m"))
        st.markdown(f'<div class="chica"><b>{titulo2}</b>'
                    f' · {txt2}</div>', unsafe_allow_html=True)
        quien2 = t["decide_modelo"].format(n=cuantas(int(c2["apta"].sum()), "ha", t)) if prob is not None else t["decide_regla"]
        pasado = (titulo2, v2, c2, quien2 if jurado else "")

    # 5. Cuánto confiar y cuánto está en juego (con el supuesto a la vista).
    r_pct = dato(res, r"^\| Regla fija \(sin IA\) \| \d+ \| \d+ \| ([\d.]+) %")
    m_pct = dato(res, r"^\| Modelo, umbral (0\.375)[^|]*\| \d+ \| \d+ \| ([\d.]+) %")
    confianza = None
    if r_pct and m_pct:
        # 46 = el modelo con su umbral fijo (el de la operación real). En Medición, 45,5 % es a igual cantidad de avisos.
        confianza = f'<div class="chica">{t["confianza"].format(r=round(float(r_pct[0])), m=round(float(m_pct[1])), u=coma(m_pct[0], idioma))}</div>'
        st.markdown(confianza, unsafe_allow_html=True)
    # 4 bis. El contexto de 25 años de NASA POWER, dibujado (lo escribe clima_nasa.py; acá solo se lee).
    cm = AQUI / "clima_nasa.md"
    if cm.exists():
        st.markdown(diseno.nasa(cm.read_text(encoding="utf-8"), manana.month - 1, idioma, t["limite"]), unsafe_allow_html=True)
    riesgo_txt = t["riesgo_txt"].format(total=total, ha=ha, costo=costo)
    st.caption(riesgo_txt)
    st.warning(t["aviso"], icon=":material/warning:")

    # 5 bis. La voz, sin internet: pregunta lo que esta pantalla ya respondió, o dicta el cuaderno.
    # Si algo falla (Whisper, el micrófono, el audio), un aviso chico y la pestaña sigue: nunca st.stop().
    if VOZ:
        try:
            with st.container(border=True):
                seccion_voz(dict(tarjeta=tarjeta, clase=clase, dia_txt=dia_txt, que=que, quien=quien if jurado else "",
                                 falla=lo_que_falla(c, t), choque=choque, pasado=pasado, total=total,
                                 riesgo_txt=riesgo_txt, confianza=confianza, manana=manana, bajado=bajado,
                                 horas_aptas=int(decision.sum())))
        except Exception:
            st.caption(t["v_falla"])

    # 6. La persona decide y queda registrado.
    d_hum = st.radio(t["tu_decision"], ["aplico", "espero"], index=0 if v else 1, horizontal=True, key="d_hum",
                     format_func=lambda x: t[x])
    sugerencia = "aplico" if v else "espero"
    if d_hum != sugerencia:
        st.info(t["contra"].format(sug=t["s_" + sugerencia]))
    if st.button(t["anotar"], type="primary"):
        fila = dict(anotado=datetime.now().strftime("%Y-%m-%d %H:%M"), fecha_aplicacion=str(manana), lote=lote,
                    producto="glifosato (desecante de presiembra)", hectareas=ha, costo_ha_bs=costo,
                    ventana=f"{v[0].hour:02d}:00-{v[0].hour + v[1]:02d}:00" if v else "esperar",
                    horas_aptas=int(decision.sum()), pronostico_de=bajado, decision_humana=d_hum,
                    responsable=responsable.strip() or t["sin_nombre"])
        # Un segundo toque con la misma decisión no duplica la fila.
        ultima = {}
        if (AQUI / "cuaderno.csv").exists():
            with open(AQUI / "cuaderno.csv", newline="", encoding="utf-8") as fh:
                for ultima in csv.DictReader(fh):
                    pass
        claves = ("fecha_aplicacion", "lote", "ventana", "decision_humana", "responsable", "pronostico_de")
        if ultima and all(str(ultima.get(k, "")) == str(fila[k]) for k in claves):
            st.info(t["ya_anotado"])
        else:
            anotar(fila)
            st.success(t["anotado"])
    if (AQUI / "cuaderno.csv").exists():
        with st.expander(t["ultimas"]):
            cu = pd.read_csv(AQUI / "cuaderno.csv", dtype=str).fillna("").tail(5)
            if idioma == "en":
                cu = cu.rename(columns=dict(anotado="saved", fecha_aplicacion="spray_date", lote="field", producto="product",
                                            hectareas="hectares", costo_ha_bs="cost_ha_bs", ventana="window",
                                            horas_aptas="suitable_hours", pronostico_de="forecast_from",
                                            decision_humana="human_decision", responsable="responsible",
                                            nota="note", entrada="input"))
                cu = cu.replace({"esperar": "wait", "aplico": "spray", "espero": "wait",
                                 "glifosato (desecante de presiembra)": "glyphosate (pre-sowing burndown)",
                                 "voz": "voice", "voz corregida": "corrected voice", "texto": "typed"})
            st.dataframe(cu, hide_index=True, width="stretch")

with tab_m:
    pestana_manana()

# Cómo lo medimos: solo con el interruptor del jurado (el productor no lo ve).
if jurado:
    with tab_r:
        verdad, vispera = historia()
        demo = json.loads((DATOS / "demo.json").read_text()) if (DATOS / "demo.json").exists() else {"gana": ["2026-06-01"], "pierde": []}
        # Un toque para el día donde gana y para el día donde pierde: en el escenario no se tipean fechas.
        opciones = [("gana", x) for x in demo["gana"]] + [("pierde", x) for x in demo["pierde"]] + [("otro", None)]
        elegido = st.radio(t["elegir"], opciones, horizontal=True, key="dia_demo",
                           format_func=lambda o: t["otro"] if o[0] == "otro" else f"{pd.Timestamp(o[1]).strftime('%d/%m')} · {t[o[0]]}")
        if elegido[0] == "otro":
            dia = st.date_input(t["fecha"], value=pd.Timestamp(demo["gana"][0]), min_value=pd.Timestamp("2026-01-01"),
                                max_value=verdad.index.max().normalize() - pd.Timedelta(days=1), format="DD/MM/YYYY",
                                key="dia_otro")
        else:
            dia = pd.Timestamp(elegido[1]).date()
        cf, cvd = del_dia(condiciones(vispera), dia), del_dia(condiciones(verdad), dia)
        filas = [(t["regla"], color_regla(cf["apta"]), cf.apply(motivo_txt, axis=1, t=t))]
        prob, info = prob_modelo(vispera)
        decision = None
        if prob is not None:
            p = del_dia(prob, dia)
            col = color_modelo(p, info)
            filas.append((t["modelo"], col, texto_modelo(p, t)))
            decision = p["p_apta"] >= info["umbral"]
        # I6: una hora sin dato de la estación NO es "lluvia": va en gris y no cuenta como falso.
        cvd = cvd.reindex(cf.index)
        sin_dato = cvd[["lluvia_6h", "viento_2m", "delta_t"]].isna().any(axis=1)
        col_paso = color_regla(cvd["apta"].fillna(False).astype(bool))
        col_paso[sin_dato] = GRIS
        txt_paso = cvd.apply(lambda f: t["sin_dato"] if f[["lluvia_6h", "viento_2m", "delta_t"]].isna().any() else motivo_txt(f, t), axis=1)
        filas.append((t["paso"], col_paso, txt_paso))
        real_no_apta = ~cvd["apta"].fillna(False).astype(bool) & ~sin_dato
        falsos_regla = int((cf["apta"] & real_no_apta).sum())
        falsos_modelo = int((decision & real_no_apta).sum()) if decision is not None else None
        if decision is not None:   # el reloj de ese día real, con lo que el modelo veía la víspera
            st.markdown(diseno.reloj(col, mejor_ventana(decision), idioma, texto_modelo(p, t),
                                     ejemplo=pd.Timestamp(dia).strftime("%d/%m/%Y")), unsafe_allow_html=True)

        # La comparación con / sin IA, como contraste: dos tarjetas del mismo tamaño.
        tarjetas = (f'<div><div class="lbl">{t["regla"]}</div><div class="n" data-falsos="regla">{falsos_regla}</div>'
                    f'<div class="sub">{t["sub_r"]}</div></div>')
        if falsos_modelo is not None:
            clase = "gana" if falsos_modelo < falsos_regla else ("pierde" if falsos_modelo > falsos_regla else "")
            tarjetas += (f'<div class="{clase}"><div class="lbl">{t["modelo"]}</div><div class="n" data-falsos="modelo">{falsos_modelo}</div>'
                         f'<div class="sub">{t["sub_r"]}</div></div>')
        st.markdown(f'<div class="versus">{tarjetas}</div>', unsafe_allow_html=True)
        if falsos_modelo is not None:
            st.markdown(f"**{t['frase_r'].format(r=cuantas(falsos_regla, 'hm', t), m=falsos_modelo)}**")
            # Las horas con nombre: las del modelo suelen ser las amarillas («apta justa»), que también cuentan.
            st.markdown(t["donde_r"].format(r=horas_txt(cf["apta"] & real_no_apta) or t["ninguna"],
                                            m=horas_txt(decision & real_no_apta) or t["ninguna"]))
        st.caption(t["franjas"])
        st.altair_chart(franja(filas, t), width="stretch")
        leyenda(t, gris=True)
        if sin_dato.any():
            st.caption(t["n_sin_dato"].format(n=cuantas(int(sin_dato.sum()), "h", t)))
        st.caption(t["riesgo_r"].format(total=f"{ha * costo:,.0f}".replace(",", "." if idioma == "es" else ","), ha=ha, costo=costo))

    with tab_e:
        res = leer_resultados()
        if not res:
            st.info(t["sin_eval"])
        else:
            # Las cifras se COPIAN de resultados.md (lo escribe evaluar.py). Si una no está, su tarjeta no se muestra.
            rg = dato(res, r"^\| Regla fija \(sin IA\) \| (\d+) \| (\d+) \| ([\d.]+) %")
            md = dato(res, r"^\| Modelo, a igual cantidad de avisos que la regla fija \| (\d+) \| (\d+) \| ([\d.]+) %")
            mn = dato(res, r"el modelo baja los verdes falsos ([\d.]+) % \((\d+) → (\d+)\) y los perdidos")
            aj = dato(res, r"Criterio «igual volumen»[^:]*: el modelo baja los verdes falsos ([\d.]+) % \((\d+) → (\d+)\)")
            ic = dato(res, r"Remuestreando los días ([\d.]+) veces, el intervalo del 95 % va de (\d+) a (\d+)")
            ic_n = dato(res, r"El modelo da (\d+) verdes falsos menos en 2026")
            dd = dato(res, r"mejor en (\d+) días, igual en (\d+), peor en (\d+)")
            base = dato(res, r"\*\*(\d+) días, (\d+) horas de trabajo\*\*")
            pierde = re.findall(r"^\| (2026-\d\d) \|.*el modelo pierde", res, re.M)
            c_ = lambda x: coma(x, idioma)
            cards = ""
            if rg:
                cards += (f'<div><div class="lbl">{t["e_regla"]}</div><div class="n">{rg[1]}</div>'
                          f'<div class="sub">{t["e_regla_s"].format(d=rg[0], pct=c_(rg[2]))}</div></div>')
            if md and mn:
                cards += (f'<div class="gana"><div class="lbl">{t["e_mod"]}</div><div class="n">{md[1]}</div>'
                          f'<div class="sub">{t["e_mod_s"].format(d=md[0], pct=c_(md[2]), menos=c_(mn[0]))}</div></div>')
            if aj:
                cards += (f'<div class="gana"><div class="lbl">{t["e_aj"]}</div><div class="n">{c_(aj[0])} % {t["menos_n"]}</div>'
                          f'<div class="sub">{t["e_aj_s"].format(a=aj[1], b=aj[2])}</div></div>')
            if ic and dd and ic_n:
                cards += (f'<div class="gana"><div class="lbl">{t["e_ic"]}</div><div class="n">{ic_n[0]} {t["menos_n"]}</div>'
                          f'<div class="sub">{t["e_ic_s"].format(a=ic[1], b=ic[2], n=ic[0] if idioma == "es" else ic[0].replace(".", ","), m=dd[0], i=dd[1], pe=dd[2])}</div></div>')
            st.markdown(f'<div class="versus medida">{cards}</div>', unsafe_allow_html=True)
            if mn and aj:
                st.markdown(f"**{t['e_decimos'].format(a=c_(mn[0]), b=round(float(aj[0])))}**")
            if base:
                st.caption(t["e_base"].format(d=base[0], h=base[1]))
            if pierde:
                st.caption(t["e_pierde"].format(meses=", ".join(pierde)))
            with st.expander(t["e_todo"]):
                if t["e_nota"]:
                    st.caption(t["e_nota"])
                st.markdown(res)

    with tab_c:
        # Contexto de 25 años (NASA POWER + ONI de NOAA). Lo escribe clima_nasa.py; acá solo se lee.
        import re
        cm = AQUI / "clima_nasa.md"
        if not cm.exists():
            st.info(t["sin_nasa"])
        else:
            texto = cm.read_text(encoding="utf-8")
            meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
            n_mes = (datetime.now().date() + timedelta(days=1)).month - 1   # el mes de mañana
            mes = meses[n_mes]
            pct = re.search(rf"^\| {mes} \| ([\d,]+) %", texto, re.M)
            fase = {f: re.search(rf"^\| {f} \| [^|]+ \| ([\d,]+) \|", texto, re.M) for f in ("La Niña", re.escape("El Niño + fuerte (ONI ≥ +0,5)"))}
            oni = re.search(r"ASO 2026: ([+\-][\d,]+)", texto)
            pv = re.search(r"Mann-Whitney p = ([\d,]+)", texto)
            n_ = lambda m: coma(m.group(1).replace(",", "."), idioma)   # "2,8" en el archivo → 2,8 / 2.8
            vals = list(fase.values())
            # Las mismas tarjetas que Medición (st.metric ponía una flecha ↑ que parecía decir «subió»).
            cards = ""
            if pct:
                cards += (f'<div><div class="lbl">{t["mes_aptas"].format(mes=t["meses"][n_mes])}</div>'
                          f'<div class="n">{n_(pct)} %</div><div class="sub">{t["mes_txt"]}</div></div>')
            if vals[0]:
                cards += (f'<div class="gana"><div class="lbl">{t["nina"]}</div><div class="n">{n_(vals[0])}</div>'
                          f'<div class="sub">{t["horas_dia"]}</div></div>')
            if vals[1]:
                cards += (f'<div class="pierde"><div class="lbl">{t["nino"]}</div><div class="n">{n_(vals[1])}</div>'
                          f'<div class="sub">{t["horas_dia"]}</div></div>')
            st.markdown(f'<div class="versus medida">{cards}</div>', unsafe_allow_html=True)
            if oni and all(vals) and pv:
                st.markdown(f"**{t['c_concl'].format(oni=n_(oni), nino=n_(vals[1]), nina=n_(vals[0]), p=n_(pv))}**")
            st.caption(t["limite"])
            with st.expander(t["c_detalle"]):
                if t["c_nota"]:
                    st.caption(t["c_nota"])
                st.markdown(texto)

    with tab_f:
        st.subheader(t["f_t"])
        st.markdown(FUENTES[idioma])
        st.subheader(t["f_r"])
        st.markdown(RESPONSABLE[idioma])
