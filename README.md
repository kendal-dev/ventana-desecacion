# Ventana de desecación — Norte Integrado

National Tech Hackathon Bolivia 2026 · sede Santa Cruz · domingo 29/11/2026 · Reto 2 (Producir con más certeza)

## La frase

Ayudamos al productor de soya del Norte Integrado y a su técnico a decidir **a qué hora de mañana aplicar
el desecante de presiembra, o esperar**, y lo comprobamos con 332 días de 2026 que el modelo nunca vio:
contamos cuántas horas marcadas "aptas" no lo fueron según la estación real de Viru Viru, con la regla
fija y con el modelo local.

- Usuario: productor mediano de soya y técnico de cooperativa.
- Caso: desecación de presiembra con glifosato, campaña de verano 2026-2027 (hoy se está sembrando).
- Decisión: a qué hora de mañana aplico, o espero.

## Qué medimos (ver `resultados.md`)

Una hora es **apta** si la estación no reporta lluvia en las 6 h siguientes, el viento está entre 3 y
12 km/h y el Delta T entre 2 y 10.

| Enfoque | Verdes dados | Verdes falsos | Verdes perdidos |
|---|---|---|---|
| Regla fija, sin IA (pronóstico + umbrales, lo que ya existe) | 892 | 485 (54 %) | 263 |
| Modelo local, con IA, a igual cantidad de avisos | 892 | 406 (46 %) | 184 |
| Regla con umbrales ajustados en 2024-2025, sin IA (lluvia < 2 mm, viento 1-11, Delta T 3-10) | 918 | 452 (49 %) | 204 |
| Modelo local, con IA, a igual cantidad de avisos que esa regla | 918 | 420 (46 %) | 172 |

Medido en 332 días y 4.278 horas de trabajo de 2026 que el modelo nunca vio.

- Con la regla fija, **más de la mitad de las horas "aptas" no lo eran** en la estación real.
- **Dos números, los dos ciertos:** contra la regla de manual el modelo baja los verdes falsos **16,3 %**
  (y los perdidos 30,0 %). Contra una regla sin IA con umbrales ajustados en 2024-2025 la ventaja es
  **~7 %** (7,1 % en falsos, 15,7 % en perdidos). Los umbrales de esa regla se eligieron sin mirar 2026.
- Si la regla se ajusta con otro criterio la ventaja cambia: 7,8 % («menos errores») y 0,9 % (F1, una regla
  más permisiva). Las tres están en `resultados.md`, sección 1 bis.
- «A igual cantidad de avisos» es una comparación retrospectiva: el modelo da exactamente tantos avisos como
  la regla. En la operación real manda su umbral fijo (0,375, elegido en 2025): 906 avisos, 414 falsos.
- Contra una regla más dura (9 h sin lluvia, viento 4-11): 19,6 % menos verdes falsos.
- **¿Es suerte?** Remuestreando los días 5.000 veces, la baja de 79 verdes falsos tiene un intervalo del 95 %
  de 16 a 139: no cruza el cero (condicionado a estas predicciones). Día por día: mejor en 97, igual en 188,
  peor en 47.
- **Persistencia** («mañana igual que hoy a esta hora», con la estación): 658 avisos, 475 falsos (72 %),
  487 perdidos. La regla y el modelo le ganan lejos.
- En «6 h sin lluvia» la regla fija (68,4 %) queda **por debajo** de decir siempre «no llueve» (82,7 %): compara
  milímetros de un modelo global con el «llovió sí / no» de la estación.
- Por condición: "6 h sin lluvia" acierta 85,5 % contra 68,4 % de la regla; viento 82,2 % contra 76,5 %.
- **Dónde pierde:** en enero, marzo y septiembre de 2026 dio más verdes falsos que la regla. Está en la tabla.
- **¿Y con otra semilla? ¿Qué aprendió la IA?** Con las semillas 1 a 10 la baja de verdes falsos va de 15,3 % a 16,7 % contra la regla fija y de 6,0 % a 7,5 % contra la ajustada ([`robustez.md`](robustez.md)); en qué se fija cada modelo y qué corrige del pronóstico, en [`que_aprendio.md`](que_aprendio.md).

## Contexto de 25 años: NASA POWER y El Niño (ver `clima_nasa.md`)

- En noviembre-diciembre de 2001-2025, con la misma regla: **2,8 horas aptas por día en años de La Niña,
  2,5 en neutros, 2,1 en años de El Niño** (2,3 moderado, 1,4 en los dos Niño fuertes, 2015 y 2023).
  La diferencia viene del **viento**: correlación ONI-viento r = 0,69.
- Es un **indicio, no una prueba**: pocos años por fase, Mann-Whitney p = 0,079.
- Noviembre es el peor mes del año (18,8 % de horas aptas) y julio el mejor (34,9 %).
- Hoy: ONI ASO 2026 = +2,46 (NOAA CPC). Si el patrón se repite, esta campaña tiene menos horas buenas.
- **POWER no sirve para decidir la hora:** contra la estación sopla 4,0 km/h menos, y de cada 10 horas que
  marca aptas solo 3,8 lo son. Sirve para comparar años y meses: es reanálisis MERRA-2, una celda de ~55 × 65 km.
- *The data was obtained from NASA Langley Research Center's POWER project funded through the NASA Earth
  Science Division.* API Hourly v2.10.5, consultada el 2026/11/29.

## Cómo funciona

```mermaid
flowchart LR
    subgraph D["datos/ (todo local, anda sin internet)"]
        E["Estación Viru Viru<br/>METAR SLVR · IEM<br/>la verdad"]
        V["Pronóstico de la víspera<br/>Open-Meteo _previous_day1"]
        P["Pronóstico de mañana<br/>Open-Meteo, guardado"]
    end
    V --> R["regla.py<br/>SIN IA: umbrales fijos"]
    V --> M["modelo.py<br/>CON IA: 3 LightGBM<br/>p apta = producto"]
    E -- "entrena antes de 2026" --> M
    R --> EV["evaluar.py<br/>mide en 2026<br/>escribe resultados.md"]
    M --> EV
    E -- "cuenta los verdes falsos" --> EV
    P --> APP["app.py<br/>la pantalla"]
    R --> APP
    M --> APP
    EV -- "cifras" --> APP
    APP --> H(["Decide la persona<br/>Aplico o Espero<br/>cuaderno de campo"])
```

1. `bajar_datos.py` baja tres cosas:
   - la **verdad**: observaciones horarias reales del aeropuerto Viru Viru (METAR SLVR), del archivo
     público del Iowa Environmental Mesonet;
   - el **pronóstico de la víspera** de Open-Meteo para ese punto (Previous Runs, `_previous_day1`);
   - el pronóstico de mañana, que queda guardado para andar **sin internet**.
2. `regla.py` — SIN IA: pronóstico crudo + umbrales fijos. Es lo que ya hacen servicios como Agrofy
   (Agrofy News, «Ventana de aplicación», consultado el 29/11/2026).
3. `modelo.py` — CON IA: tres LightGBM chicos (lluvia, viento, Delta T) que aprenden de la estación cuándo
   el pronóstico global se equivoca en este lugar. La probabilidad de "apta" es el producto de las tres.
4. `evaluar.py` — usa el modelo que `modelo.py` entrenó con 2024-2025 y lo mide en 2026, sin mezclar.
   Escribe `resultados.md`.
5. `app.py` — la pantalla: la franja de mañana, repetir un día real de 2026, el costo en riesgo
   (lo escribe el usuario) y el cuaderno de campo (`cuaderno.csv`). Español e inglés.
   Por defecto muestra solo lo que necesita el productor: la respuesta de mañana, la voz y el cuaderno. Cómo lo
   medimos (repetir un día, medición, contexto de 25 años y fuentes) se abre con el interruptor «Ver cómo lo medimos (jurado)».

```
python bajar_datos.py      # datos (ya están en datos/)
python modelo.py           # entrena
python evaluar.py          # mide
python clima_nasa.py       # contexto de 25 años (NASA POWER + El Niño)
streamlit run app.py       # pantalla
python test_voz.py --humo --app   # voz: 12 frases, prueba sin internet y la pantalla con AppTest
python -m unittest discover -s pruebas -v   # pruebas (ver abajo)
```

## Voz, sin internet

Un jurado nos sugirió el 29/11 (~11:40) agregar voz con modelos locales. En la pestaña Mañana,
«🎙️ Preguntale o dictale (sin internet)»:

- **Entiende:** Whisper «small» (OpenAI, licencia MIT) con faster-whisper (SYSTRAN, MIT), en la CPU de la laptop
  y sin internet. En esta laptop tarda 1,4 a 4,0 s por frase de 2,5 a 4,5 s, según lo ocupada que esté
  (`python test_voz.py --humo`, con la red bloqueada); el modelo carga en 2-4 s la primera vez que se usa la voz.
- **Se corrige:** lo que entendió aparece en un campo editable, y también se puede escribir.
- **No inventa:** `voz.py` interpreta con reglas y expresiones regulares, sin modelo de lenguaje. «¿A qué hora aplico
  mañana?», «¿y pasado mañana?», «¿por qué no puedo?» y «¿cuánto arriesgo?» muestran la misma respuesta que la
  pantalla. Si no entiende, lo dice.
- **Cuaderno:** «Apliqué en el lote 3 de 9 a 11, 80 hectáreas» precarga la anotación; se guarda solo al tocar
  «Confirmar», con la columna `entrada` (voz, voz corregida o texto).
- **Privacidad:** el audio se procesa en memoria: no se guarda ni sale de la laptop.
- Los 12 casos se escribieron antes del código (`casos_voz.md`): pasan 12 de 12. Se apaga con `VOZ = False`
  arriba de `app.py`.

### Desde el celular, por wifi y sin internet (`celular.py`)

Idea del equipo (Daniel, 29/11 ~14:00): el productor pregunta o dicta desde el lote con su celular y la laptop
hace el trabajo. `python celular.py` abre una página para el celular en la red local (mejor: el punto de acceso de
la propia laptop) y muestra un código de 4 cifras.

- **El celular graba y manda el audio:** por `https://IP:8601` graba desde la página (certificado propio: el
  celular avisa una vez que no es seguro); por `http://IP:8600` usa la grabadora del teléfono y sube el archivo.
- **La laptop procesa:** el mismo Whisper, el mismo `voz.interpretar` y el mismo modelo que la pantalla, con el
  pronóstico guardado. Devuelve al celular la tarjeta («Esperá» o «Aplicá de… a…»), lo que entendió para
  corregirlo y, si fue un dictado, la anotación precargada.
- **El cuaderno:** se guarda en el mismo `cuaderno.csv` solo cuando la persona toca «Confirmar» en el celular
  (`entrada` = «voz (celular)»). Escribe en un archivo temporal y reemplaza al final.
- **Sin internet y sin guardar audio:** el audio se procesa en memoria. Sin el código no responde. El
  certificado y su llave se crean en `.celular/`, fuera de Git.
- 10 pruebas en `pruebas/test_celular.py` (la respuesta igual a la pantalla, audio m4a y webm, el cuaderno) y 5
  de punta a punta en `pruebas/test_celular_servidor.py`, que levantan `celular.py` de verdad en una copia del repo.
  No probamos todavía un wifi de evento con aislamiento entre equipos: por eso el punto de acceso de la laptop.

## Pruebas

```
python -m unittest discover -s pruebas -v
```

- 51 pruebas con `unittest` (de la librería estándar), unos 10 segundos en la laptop y sin internet, más las
  12 frases de `test_voz.py`. GitHub Actions corre las dos cosas en cada push y pull request
  (`.github/workflows/pruebas.yml`, Ubuntu, Python 3.14).
  *Actualizado el 30/11, después del evento: decía «34 pruebas». El código no cambió desde el commit presentado
  (`fefd6c0`, 29/11 14:54).*
- `pruebas/test_regla.py`: los umbrales de la regla con casos hechos a mano (viento de 3 a 12 km/h a 2 m,
  Delta T de 2 a 10, 6 h sin lluvia).
- `pruebas/test_sin_fuga.py`: al modelo solo le entra el pronóstico de la víspera (`_previous_day1`) y la hora;
  entrena solo con horas anteriores al 01/01/2026; los umbrales se eligen en 2025-07 a 2025-12, y si 2026
  fuera otro no cambian.
- `pruebas/test_resultados.py`: corre `evaluar.py` en una copia temporal del repo y comprueba que escribe el
  mismo `resultados.md` (892/485/406, 918/452/420, 79 con intervalo de 16 a 139, 15/06 = 9 contra 2) y que
  este README cita los mismos números.
- `pruebas/test_app.py`: la pantalla arranca en español y en inglés, sin errores, con sus cinco pestañas y
  con el modelo cargado.

## Datos e IA responsables

- **Fuentes:** METAR SLVR (Iowa Environmental Mesonet) y Open-Meteo. Abiertas, sin datos personales.
- **Sin fuga de datos:** al modelo solo le entra el pronóstico emitido el día anterior y la hora del día.
- **Umbrales:** viento 3-12 km/h y Delta T 2-10 (INTA Pergamino, INTA Oliveros); 6 h sin lluvia (etiqueta
  del glifosato). Son guías argentinas: no hallamos una boliviana. Se pueden cambiar en `regla.py`.
- **Viento:** la estación y el pronóstico lo dan a 10 m; se pasa a 2 m con FAO-56 (× 0,748).
- **Limpieza de la estación:** una hora tiene lluvia si cualquier reporte de esa hora (de rutina o especial)
  la trae. La lluvia «en la vecindad» (VCSH, VCTS) cuenta como lluvia: es un **criterio prudente** del equipo.
  Se borran 2 vientos imposibles (132 y 136 nudos). Se rehace sin internet con `python bajar_datos.py verdad`.
- **El costo no lo inventamos:** lo escribe el usuario. No hay cifra pública de una pasada en Santa Cruz.
- **Decide la persona:** la pantalla da una recomendación y el porqué; la etiqueta del producto manda.
- **Límites:** una sola estación (aeropuerto, a unos 35 km de Montero); el METAR da lluvia "sí/no", sin
  milímetros; menos de tres años de datos; no detecta inversión térmica (solo avisa).
- **Fichas:** [FICHA_MODELO.md](FICHA_MODELO.md) (el modelo: uso previsto, métricas, límites, riesgos y
  supervisión humana) y [datos/LEEME.md](datos/LEEME.md) (cada archivo de datos, su fuente y sus condiciones de uso).

## Lo que probamos y no funcionó

Primero usamos como verdad el archivo histórico de Open-Meteo para Montero (reanálisis ERA5). Ahí el
modelo **no** le ganó a la regla: el pronóstico y el reanálisis se parecen demasiado, son dos modelos.
Por eso cambiamos a una estación real. El historial de commits lo muestra.

## Viabilidad

- Corre en una laptop, sin GPU y sin internet. Datos y librerías gratis. Entrenar tarda segundos.
- Siguiente paso (final nacional): la estación de una cooperativa en el lote, más puntos del Norte
  Integrado y del Este, y validar los umbrales con un agrónomo local.

## Licencia

El código es **MIT** ([LICENSE](LICENSE)). Los datos no: cada fuente tiene sus propias condiciones de uso
(ver [datos/LEEME.md](datos/LEEME.md)).
