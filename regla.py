"""La regla SIN IA y las piezas comunes.

La regla es lo que ya hacen servicios como Agrofy "Ventana de aplicación"
(Agrofy News, "Ventana de aplicación", consultado el 29/11/2026):
pronóstico crudo + umbrales fijos. Es nuestra línea base.

Umbrales (editables; la etiqueta del producto manda):
- 6 h sin lluvia después de aplicar: etiqueta de glifosato (4 a 6 h; UBA, etiqueta SAG Chile 03/03/2021).
- viento 3 a 12 km/h: INTA Pergamino (mínimo) e INTA Oliveros (máximo).
  Open-Meteo da el viento a 10 m de altura. Se pasa a 2 m (más cerca del botalón) con el perfil
  logarítmico de FAO-56 (ec. 47): u2 = u10 x 0,748. En la estación Viru Viru la mediana a 10 m, de 06 a 18 h
  en 2024-2025, es 20,4 km/h (medido 29/11/2026).
- Delta T 2 a 10: INTA Oliveros.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATOS = Path(__file__).parent / "datos"
VARS = ["precipitation", "wind_speed_10m", "wind_gusts_10m", "temperature_2m", "relative_humidity_2m"]

HORAS_SIN_LLUVIA = 6
LLUVIA_MM = 0.2
VIENTO_MIN, VIENTO_MAX = 3.0, 12.0
DELTA_T_MIN, DELTA_T_MAX = 2.0, 10.0
HORA_DESDE, HORA_HASTA = 6, 18  # horas de trabajo que se evalúan
A_2M = 4.87 / np.log(67.8 * 10 - 5.42)  # 0,748: viento de 10 m a 2 m (FAO-56, ec. 47)


def viento_2m(viento_10m):
    return viento_10m * A_2M


def delta_t(temp, hr):
    """Delta T = temperatura menos bulbo húmedo (fórmula de Stull, 2011)."""
    hr = np.clip(hr, 1, 100)
    tw = (temp * np.arctan(0.151977 * np.sqrt(hr + 8.313659)) + np.arctan(temp + hr)
          - np.arctan(hr - 1.676331) + 0.00391838 * hr ** 1.5 * np.arctan(0.023101 * hr) - 4.686035)
    return temp - tw


def lluvia_siguiente(precip, horas=HORAS_SIN_LLUVIA):
    """Suma de lluvia en esta hora y las (horas-1) siguientes."""
    return precip[::-1].rolling(horas, min_periods=horas).sum()[::-1]


def condiciones(df, horas_lluvia=HORAS_SIN_LLUVIA, v_min=VIENTO_MIN, v_max=VIENTO_MAX,
                dt_min=DELTA_T_MIN, dt_max=DELTA_T_MAX):
    """Devuelve una tabla con cada condición y 'apta' (todas a la vez). df tiene las 5 variables."""
    out = pd.DataFrame(index=df.index)
    out["lluvia_6h"] = lluvia_siguiente(df["precipitation"], horas_lluvia)
    out["delta_t"] = delta_t(df["temperature_2m"], df["relative_humidity_2m"])
    out["ok_lluvia"] = out["lluvia_6h"] < LLUVIA_MM
    out["viento_2m"] = viento_2m(df["wind_speed_10m"])
    out["ok_viento"] = out["viento_2m"].between(v_min, v_max)
    out["ok_delta_t"] = out["delta_t"].between(dt_min, dt_max)
    out["apta"] = out["ok_lluvia"] & out["ok_viento"] & out["ok_delta_t"]
    return out


def motivo(fila):
    """Por qué una hora no es apta, en palabras."""
    m = []
    if not fila["ok_lluvia"]:
        m.append("lluvia antes de 6 h")
    if not fila["ok_viento"]:
        m.append("viento fuera de 3-12 km/h")
    if not fila["ok_delta_t"]:
        m.append("Delta T fuera de 2-10")
    return ", ".join(m) if m else "apta"


def cargar():
    """Lee verdad y pronóstico de la víspera, alineados por hora."""
    verdad = pd.read_csv(DATOS / "verdad.csv", parse_dates=["hora"]).set_index("hora")
    vispera = pd.read_csv(DATOS / "vispera.csv", parse_dates=["hora"]).set_index("hora")
    return verdad, vispera


def en_horario(indice):
    return (indice.hour >= HORA_DESDE) & (indice.hour <= HORA_HASTA)


def contar(pred_apta, real_apta):
    """Los dos errores por separado. Nunca 'precisión' sola."""
    pred_apta, real_apta = np.asarray(pred_apta, bool), np.asarray(real_apta, bool)
    return {
        "horas": int(len(real_apta)),
        "aptas_reales": int(real_apta.sum()),
        "verdes_dados": int(pred_apta.sum()),
        "verdes_falsos": int((pred_apta & ~real_apta).sum()),
        "verdes_perdidos": int((~pred_apta & real_apta).sum()),
    }
