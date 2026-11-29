# Contexto climático: NASA POWER 2001-2025 y El Niño

Generado por `clima_nasa.py`. Es **contexto**, no el núcleo del modelo. Los datos bajados quedan en `datos/clima_nasa.csv`; la segunda corrida no necesita internet y da exactamente lo mismo.

## De dónde salen los datos

- **NASA POWER**, API Hourly **v2.10.5**, parámetros T2M, RH2M, WS10M, WS2M, PRECTOTCORR, comunidad AG, hora local estándar (LST), punto de la estación Viru Viru (-17.6448, -63.1354). Fecha de acceso: 2026/11/29.
- POWER no mide en el lugar: es un **reanálisis** (un modelo del clima ajustado con observaciones; POWER usa MERRA-2 / GEOS-IT, de la NASA GMAO). Según la cabecera de cada respuesta, acá los 25 años vienen de MERRA-2 (25 años).
- La celda mide unos **55 × 65 km**: es un **promedio regional**, NO el lote del productor.
- El viento de POWER viene en m/s a 10 m: se pasa a km/h (× 3,6) y a 2 m con `viento_2m` de `regla.py` (× 0,748), igual que el resto del proyecto. La lluvia es PRECTOTCORR (mm/h) con el umbral de `regla.py` (< 0,2 mm en las 6 h siguientes).
- **ONI** (índice de El Niño del océano Pacífico): NOAA Climate Prediction Center, `oni.ascii.txt`, fecha de acceso 2026/11/29.

> The data was obtained from NASA Langley Research Center's POWER project funded through the NASA Earth Science Division.

## La regla

La misma de `regla.py`, en horas 06 a 18: hora **apta** si no llueve en las 6 h siguientes, el viento a 2 m está entre 3 y 12 km/h y el Delta T entre 2 y 10.

## 1. Noviembre y diciembre según El Niño

Cada año se clasifica por el promedio del ONI de los trimestres OND y NDJ de ese año: El Niño ≥ +0,5; La Niña ≤ −0,5; Niño fuerte ≥ +1,5; el resto, neutro.

| Fase | Años | Horas aptas por día (06-18) | % de horas con viento > 12 km/h (a 2 m) |
|---|---|---|---|
| La Niña | 2005, 2007, 2008, 2010, 2011, 2017, 2020, 2021, 2022, 2025 | 2,8 | 45 % |
| Neutro | 2001, 2003, 2012, 2013, 2016, 2024 | 2,5 | 56 % |
| El Niño | 2002, 2004, 2006, 2009, 2014, 2018, 2019 | 2,3 | 59 % |
| Niño fuerte | 2015, 2023 | 1,4 | 73 % |
| El Niño + fuerte (ONI ≥ +0,5) | 2002, 2004, 2006, 2009, 2014, 2015, 2018, 2019, 2023 | 2,1 | 62 % |

La última fila junta El Niño y Niño fuerte (los 9 años con ONI ≥ +0,5).

- Correlación entre el ONI y el % de horas con viento > 12 km/h (25 años): **r = 0,69** (prueba de permutación, 10000 mezclas: p = 0,0002).
- Correlación entre el ONI y las horas aptas por día: r = -0,45 (p = 0,0237).
- Años El Niño (9) contra años La Niña (10), horas aptas por día: Mann-Whitney p = 0,0790 (no llega a 0,05).
- **Es un INDICIO, no una prueba:** son 25 años, pocos por fase, de una celda de reanálisis, y el viento de POWER no es el de la estación (ver sección 3).

Detalle por año (nov-dic):

| Año | ONI (OND/NDJ) | Fase | Horas aptas por día | % viento > 12 km/h |
|---|---|---|---|---|
| 2001 | -0,33 | Neutro | 3,3 | 44 % |
| 2002 | 1,14 | El Niño | 1,7 | 70 % |
| 2003 | 0,29 | Neutro | 1,7 | 61 % |
| 2004 | 0,68 | El Niño | 3,5 | 48 % |
| 2005 | -0,69 | La Niña | 4,0 | 31 % |
| 2006 | 0,88 | El Niño | 1,9 | 62 % |
| 2007 | -1,65 | La Niña | 3,5 | 42 % |
| 2008 | -0,68 | La Niña | 3,1 | 38 % |
| 2009 | 1,41 | El Niño | 1,4 | 79 % |
| 2010 | -1,52 | La Niña | 1,6 | 56 % |
| 2011 | -0,97 | La Niña | 2,1 | 49 % |
| 2012 | 0,05 | Neutro | 2,8 | 59 % |
| 2013 | -0,11 | Neutro | 2,6 | 63 % |
| 2014 | 0,75 | El Niño | 2,6 | 55 % |
| 2015 | 2,52 | Niño fuerte | 1,5 | 74 % |
| 2016 | -0,43 | Neutro | 1,5 | 65 % |
| 2017 | -0,69 | La Niña | 2,6 | 49 % |
| 2018 | 1,04 | El Niño | 2,4 | 55 % |
| 2019 | 0,73 | El Niño | 2,9 | 46 % |
| 2020 | -1,08 | La Niña | 1,9 | 52 % |
| 2021 | -0,87 | La Niña | 3,5 | 35 % |
| 2022 | -0,76 | La Niña | 2,6 | 48 % |
| 2023 | 1,94 | Niño fuerte | 1,4 | 72 % |
| 2024 | -0,36 | Neutro | 3,4 | 43 % |
| 2025 | -0,60 | La Niña | 2,8 | 51 % |

## 2. Qué mes tiene más horas aptas (2001-2025)

| Mes | % de horas aptas (06-18) |
|---|---|
| ene | 20,8 % |
| feb | 21,8 % |
| mar | 26,0 % |
| abr | 31,2 % |
| may | 32,7 % |
| jun | 30,9 % |
| jul | 34,9 % |
| ago | 28,0 % |
| sep | 22,3 % |
| oct | 20,0 % |
| nov | 18,8 % |
| dic | 19,3 % |

- El peor mes es **nov** (18,8 %) y el mejor, **jul** (34,9 %). Noviembre es justo cuando se deseca y se siembra.

## 3. Segunda fuente: POWER contra la estación Viru Viru

Horas que están en las dos fuentes (06-18, 19/01/2024 a 31/12/2025): 9169.

- Sesgo del viento a 10 m (POWER menos estación): **-4,0 km/h**. POWER sopla menos que la estación.
- De cada 10 horas que POWER marca aptas, **3,8** lo son en la estación (914 de 2415).
- Por eso POWER sirve para comparar años y meses entre sí, **no** para decidir una hora concreta.

## 4. El Niño hoy

- Último ONI disponible: **ASO 2026: +2,46** (NOAA CPC, `oni.ascii.txt`).
- NOAA CPC, 12/11/2026: "El Niño Advisory" (hay condiciones de El Niño en curso).
- Si el patrón de la sección 1 se repite, esta campaña tendría menos horas aptas y más viento que un año neutro. Es una tendencia de 25 años, no un pronóstico.

