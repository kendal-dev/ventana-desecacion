"""Baja los datos de Open-Meteo para Montero y los guarda en datos/.

- verdad.csv     : lo que pasó hora por hora (archivo histórico, reanálisis ERA5; NO es una estación).
- vispera.csv    : lo que decía el pronóstico emitido el día anterior (Previous Runs, _previous_day1).
- pronostico.json: el pronóstico de hoy y mañana, con la hora de descarga (para andar sin internet).

Uso:  python bajar_datos.py            (todo)
      python bajar_datos.py pronostico (solo el pronóstico de mañana)
"""
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

LAT, LON = -17.34, -63.25  # Montero, Santa Cruz
ZONA = "America/La_Paz"
INICIO = "2024-01-19"  # desde acá hay pronóstico de la víspera para las 5 variables
VARS = ["precipitation", "wind_speed_10m", "wind_gusts_10m", "temperature_2m", "relative_humidity_2m"]
DATOS = Path(__file__).parent / "datos"


def _get(url, params):
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def bajar_verdad(fin):
    j = _get("https://archive-api.open-meteo.com/v1/archive", {
        "latitude": LAT, "longitude": LON, "start_date": INICIO, "end_date": fin,
        "hourly": ",".join(VARS), "timezone": ZONA})
    df = pd.DataFrame(j["hourly"]).rename(columns={"time": "hora"})
    df.to_csv(DATOS / "verdad.csv", index=False)
    return df


def bajar_vispera(fin):
    j = _get("https://previous-runs-api.open-meteo.com/v1/forecast", {
        "latitude": LAT, "longitude": LON, "start_date": INICIO, "end_date": fin,
        "hourly": ",".join(v + "_previous_day1" for v in VARS), "timezone": ZONA})
    df = pd.DataFrame(j["hourly"]).rename(columns={"time": "hora"})
    df.columns = [c.replace("_previous_day1", "") for c in df.columns]
    df.to_csv(DATOS / "vispera.csv", index=False)
    return df


def bajar_pronostico():
    j = _get("https://api.open-meteo.com/v1/forecast", {
        "latitude": LAT, "longitude": LON, "forecast_days": 3, "past_days": 1,
        "hourly": ",".join(VARS + ["precipitation_probability"]), "timezone": ZONA})
    j["descargado"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    (DATOS / "pronostico.json").write_text(json.dumps(j), encoding="utf-8")
    return j


if __name__ == "__main__":
    DATOS.mkdir(exist_ok=True)
    solo = sys.argv[1] if len(sys.argv) > 1 else "todo"
    ayer = (date.today() - timedelta(days=1)).isoformat()
    if solo == "todo":
        v = bajar_verdad(ayer)
        print("verdad.csv ", len(v), "horas,", v["hora"].iloc[0], "a", v["hora"].iloc[-1])
        p = bajar_vispera(ayer)
        print("vispera.csv", len(p), "horas, vacías por columna:", p.isna().sum().to_dict())
    j = bajar_pronostico()
    print("pronostico.json descargado", j["descargado"], "·", len(j["hourly"]["time"]), "horas")
