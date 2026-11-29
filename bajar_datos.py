"""Baja los datos y los guarda en datos/.

- estacion.csv   : observaciones horarias REALES del aeropuerto Viru Viru (METAR SLVR, Warnes, Norte
                   Integrado), del archivo público del Iowa Environmental Mesonet. Es la VERDAD.
- verdad.csv     : estacion.csv ordenado por hora, con las mismas columnas que el pronóstico.
- vispera.csv    : lo que decía el pronóstico emitido el día anterior (Open-Meteo Previous Runs,
                   sufijo _previous_day1) para ese mismo punto.
- pronostico.json: el pronóstico de hoy y mañana, con la hora de descarga (para andar sin internet).

Uso:  python bajar_datos.py            (todo)
      python bajar_datos.py pronostico (solo el pronóstico de mañana)
"""
import io
import json
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

LAT, LON = -17.6448, -63.1354  # estación del aeropuerto Viru Viru (SLVR), Warnes
ESTACION = "SLVR"
ZONA = "America/La_Paz"
INICIO = "2024-01-19"  # desde acá hay pronóstico de la víspera para todas las variables
VARS = ["precipitation", "wind_speed_10m", "wind_gusts_10m", "temperature_2m", "relative_humidity_2m"]
# variables extra que solo usa el modelo (vienen en el pronóstico; no hacen falta en la verdad)
EXTRA = ["wind_direction_10m", "cloud_cover", "surface_pressure", "cape", "dew_point_2m", "shortwave_radiation"]
DATOS = Path(__file__).parent / "datos"
LLUVIA = "RA|DZ|SH|TS"  # códigos METAR de lluvia, llovizna, chubasco o tormenta (incluye VCSH/VCTS: criterio prudente)
VIENTO_IMPOSIBLE_NUDOS = 60


def _get(url, params, intentos=3, espera=45):
    for i in range(intentos):
        try:
            r = requests.get(url, params=params, timeout=espera)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i == intentos - 1:
                raise
            time.sleep(3)


def bajar_estacion(fin):
    """METAR horario de Viru Viru. El viento viene en nudos enteros; la lluvia, como código de tiempo presente."""
    a, f = date.fromisoformat(INICIO), date.fromisoformat(fin) + timedelta(days=1)
    r = _get("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py", [
        ("station", ESTACION), ("data", "tmpc"), ("data", "relh"), ("data", "drct"), ("data", "sknt"),
        ("data", "gust"), ("data", "wxcodes"), ("year1", a.year), ("month1", a.month), ("day1", a.day),
        ("year2", f.year), ("month2", f.month), ("day2", f.day), ("tz", ZONA), ("format", "onlycomma"),
        ("latlon", "no"), ("elev", "no"), ("missing", "M"), ("trace", "T"), ("direct", "no"),
        ("report_type", "3"), ("report_type", "4")], espera=120)
    (DATOS / "estacion.csv").write_text(r.text, encoding="utf-8", newline="")
    return armar_verdad(r.text, fin)


def armar_verdad(texto, fin):
    """De los METAR crudos (estacion.csv) a verdad.csv, una fila por hora. Se puede rehacer sin internet.

    Limpieza (I5, 29/11/2026):
    - Lluvia: una hora es «con lluvia» si CUALQUIER reporte de esa hora (el de rutina o uno especial) la trae.
      Antes se quedaba solo el primer reporte y se perdían los especiales, que justo salen cuando cambia el tiempo.
    - Lluvia «en la vecindad» (VCSH, VCTS): CUENTA como lluvia. Criterio prudente, decidido por el equipo:
      si llueve a pocos km del aeropuerto, el lote vecino puede mojarse. Son 412 de 26.239 reportes.
    - Temperatura, humedad y viento: el reporte más cercano a la hora en punto.
    - Viento imposible: más de 60 nudos (111 km/h) se borra. Hay 2 en el archivo (132 y 136 nudos).
    """
    m = pd.read_csv(io.StringIO(texto), na_values="M", parse_dates=["valid"])
    m["hora"] = m["valid"].dt.round("h")
    m.loc[m["sknt"] > VIENTO_IMPOSIBLE_NUDOS, ["sknt", "gust"]] = np.nan
    m["llueve"] = m["wxcodes"].fillna("").str.contains(LLUVIA, regex=True)
    llueve = m.groupby("hora")["llueve"].any()
    m["lejos"] = (m["valid"] - m["hora"]).abs()
    m = m.sort_values(["hora", "lejos"]).drop_duplicates("hora").set_index("hora")
    m["llueve"] = llueve
    horas = pd.date_range(INICIO, f"{fin} 23:00", freq="h", name="hora")
    v = pd.DataFrame(index=horas)
    v["temperature_2m"] = m["tmpc"]
    v["relative_humidity_2m"] = m["relh"].round(1)
    v["wind_speed_10m"] = (m["sknt"] * 1.852).round(1)  # nudos a km/h
    v["wind_gusts_10m"] = (m["gust"] * 1.852).round(1)
    llueve = m["llueve"].reindex(horas)
    # precipitation = 1 si la estación reportó lluvia esa hora, 0 si no (no hay milímetros en el METAR)
    v["precipitation"] = np.where(v["temperature_2m"].isna(), np.nan, llueve.fillna(False).astype(float))
    v.to_csv(DATOS / "verdad.csv")
    return v


def bajar_vispera(fin):
    """Por año, porque el pedido entero a veces se corta."""
    tramos, a = [], date.fromisoformat(INICIO)
    while a <= date.fromisoformat(fin):
        b = min(date(a.year, 12, 31), date.fromisoformat(fin))
        j = _get("https://previous-runs-api.open-meteo.com/v1/forecast", {
            "latitude": LAT, "longitude": LON, "start_date": a.isoformat(), "end_date": b.isoformat(),
            "hourly": ",".join(v + "_previous_day1" for v in VARS + EXTRA), "timezone": ZONA}).json()
        tramos.append(pd.DataFrame(j["hourly"]))
        a = date(a.year + 1, 1, 1)
    df = pd.concat(tramos).rename(columns={"time": "hora"})
    df.columns = [c.replace("_previous_day1", "") for c in df.columns]
    df.to_csv(DATOS / "vispera.csv", index=False)
    return df


def bajar_pronostico():
    j = _get("https://api.open-meteo.com/v1/forecast", {
        "latitude": LAT, "longitude": LON, "forecast_days": 3, "past_days": 1,
        "hourly": ",".join(VARS + EXTRA + ["precipitation_probability"]), "timezone": ZONA}, intentos=1, espera=15).json()
    j["descargado"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    (DATOS / "pronostico.json").write_text(json.dumps(j), encoding="utf-8")
    return j


if __name__ == "__main__":
    DATOS.mkdir(exist_ok=True)
    solo = sys.argv[1] if len(sys.argv) > 1 else "todo"
    ayer = (date.today() - timedelta(days=1)).isoformat()
    if solo == "verdad":  # rehace verdad.csv desde estacion.csv, sin internet
        fin = pd.read_csv(DATOS / "verdad.csv", parse_dates=["hora"])["hora"].max().date().isoformat()
        v = armar_verdad((DATOS / "estacion.csv").read_text(encoding="utf-8"), fin)
        print("verdad.csv ", len(v), "horas | horas con lluvia:", int(v["precipitation"].sum()))
        sys.exit()
    if solo == "todo":
        v = bajar_estacion(ayer)
        print("verdad.csv ", len(v), "horas | con dato:", round(float(v["temperature_2m"].notna().mean()), 3),
              "| horas con lluvia:", int(v["precipitation"].sum()))
        p = bajar_vispera(ayer)
        print("vispera.csv", len(p), "horas | sin dato:", int(p["wind_speed_10m"].isna().sum()))
    j = bajar_pronostico()
    print("pronostico.json descargado", j["descargado"], "|", len(j["hourly"]["time"]), "horas")
