# datos/ — qué es cada archivo

Todo lo que el modelo y la pantalla necesitan ya está acá: el repo anda **sin internet**.
Ningún archivo tiene datos personales. El cuaderno de campo (`cuaderno.csv`) no vive en esta carpeta:
lo escribe la pantalla en la raíz y no entra a Git (`.gitignore`).

Horas en hora local de Bolivia (`America/La_Paz`, UTC−4), salvo NASA POWER (hora solar local, LST).
Punto: estación del aeropuerto Viru Viru (METAR SLVR, Warnes), latitud −17,6448, longitud −63,1354.

## Archivos

| Archivo | Qué es | De dónde viene | Lo genera | Período |
|---|---|---|---|---|
| `estacion.csv` | Los METAR crudos de Viru Viru: temperatura, humedad, dirección y fuerza del viento (nudos), ráfaga y códigos de tiempo presente. Reportes de rutina y especiales | Iowa Environmental Mesonet, archivo ASOS/METAR (`mesonet.agron.iastate.edu`) | `bajar_datos.py` | 19/01/2024 00:00 a 28/11/2026 23:00 (26.239 reportes) |
| `verdad.csv` | **La verdad**, una fila por hora: temperatura, humedad, viento y ráfaga en km/h, y `precipitation` = 1 si la estación reportó lluvia esa hora y 0 si no (el METAR no da milímetros) | `estacion.csv`, limpiado (ver abajo) | `bajar_datos.py`; sin internet: `python bajar_datos.py verdad` | 19/01/2024 a 28/11/2026 (25.080 horas) |
| `vispera.csv` | **Lo que se sabía la víspera**: el pronóstico emitido el día anterior para cada hora, 11 variables (lluvia, viento, ráfaga, temperatura, humedad, dirección del viento, nubes, presión, CAPE, punto de rocío, radiación). El sufijo `_previous_day1` se quita del nombre de la columna | Open-Meteo, Previous Runs API (`previous-runs-api.open-meteo.com`) | `bajar_datos.py` | 19/01/2024 a 28/11/2026 (25.080 horas; las primeras horas del 19/01/2024 vienen vacías) |
| `pronostico.json` | El pronóstico de ayer, hoy, mañana y pasado mañana, con la hora de descarga (`descargado`) | Open-Meteo, Forecast API (`api.open-meteo.com`) | `python bajar_datos.py pronostico`, o el botón «Actualizar pronóstico» de la pantalla | descargado el 29/11/2026 10:46; horas del 28/11 al 01/12/2026 |
| `modelo_ok_lluvia.txt`, `modelo_ok_viento.txt`, `modelo_ok_delta_t.txt` | Los tres modelos LightGBM (uno por condición), en el formato de texto de LightGBM | `verdad.csv` + `vispera.csv`, solo horas anteriores al 01/01/2026 | `python modelo.py` | entrenados con 2024-2025 |
| `umbral.json` | El umbral fijo del modelo (0,375), el cauto (0,466), hasta cuándo se entrenó, cuántas horas y la lista de los 30 rasgos | idem | `python modelo.py` | — |
| `demo.json` | Los días de 2026 que muestra la pestaña «Repetir»: donde más gana el modelo y donde más pierde | la medición de 2026 | `python evaluar.py` | — |
| `clima_nasa.csv` | 25 años de NASA POWER por hora (temperatura, humedad, viento a 10 m y a 2 m, lluvia corregida) y, en las líneas `#` del principio, la versión de la API y el ONI de NOAA | NASA POWER Hourly API v2.10.5 (`power.larc.nasa.gov`, comunidad AG, reanálisis MERRA-2) y NOAA CPC (`cpc.ncep.noaa.gov/data/indices/oni.ascii.txt`) | `python clima_nasa.py --bajar` | 2001 a 2025; consultado el 2026/11/29 |

## Limpieza de la verdad (`bajar_datos.py`, función `armar_verdad`)

- Una hora tiene lluvia si **cualquier** reporte de esa hora (de rutina o especial) trae lluvia, llovizna,
  chubasco o tormenta (`RA`, `DZ`, `SH`, `TS`).
- La lluvia «en la vecindad» (`VCSH`, `VCTS`) **cuenta como lluvia**: criterio prudente del equipo.
- Temperatura, humedad y viento: el reporte más cercano a la hora en punto.
- Viento de más de 60 nudos se borra: hay 2 en el archivo (132 y 136 nudos).
- Una hora sin temperatura queda sin dato (vacía), no como «sin lluvia».

## Condiciones de uso de las fuentes

| Fuente | Condiciones |
|---|---|
| **Iowa Environmental Mesonet** (Iowa State University), archivo ASOS/METAR | Archivo público y gratuito. Licencia: **verificar** |
| **Open-Meteo** (Previous Runs y Forecast) | Datos bajo licencia CC BY 4.0, que pide citar la fuente («Weather data by Open-Meteo.com»). La API gratuita es para uso no comercial: **verificar** las condiciones antes de un uso comercial |
| **NASA POWER** | Uso libre. Cita obligatoria: *The data was obtained from NASA Langley Research Center's POWER project funded through the NASA Earth Science Division.* |
| **NOAA CPC**, índice ONI | Obra del gobierno de EE. UU.; en general de dominio público: **verificar** |

## Lo que no hay que hacer con estos archivos

- No editarlos a mano: se rehacen con los scripts de la tabla, y `pruebas/test_resultados.py` compara la
  medición rehecha con `resultados.md`.
- No guardar los modelos con saltos de línea CRLF: LightGBM guarda el tamaño en bytes de cada árbol y deja de
  cargarlos. `.gitattributes` hace que Git los baje tal cual (LF), también en Windows.
- `clima_nasa.csv` es solo contexto (pestaña de 25 años): no entra al modelo ni decide la hora.
