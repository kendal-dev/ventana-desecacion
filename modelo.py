"""El modelo CON IA: corrige el pronóstico de la víspera con lo que midió la estación real.

Son tres clasificadores LightGBM chicos, uno por condición:
  - ¿habrá 6 h sin lluvia?     - ¿el viento estará entre 3 y 12 km/h?     - ¿el Delta T estará entre 2 y 10?
Cada uno aprende de la estación de Viru Viru cuándo el pronóstico global acierta y cuándo no.
La probabilidad de "hora apta" es el producto de las tres. Así la pantalla puede decir POR QUÉ.

Entra SOLO lo que se sabía la víspera (pronóstico _previous_day1) y la hora del día.
Sin fuga de datos: se entrena con lo anterior al 01/01/2026 y se prueba con 2026, sin mezclar.

Uso:  python modelo.py   (entrena y guarda datos/modelo_*.txt y datos/umbral.json)
"""
import json

import lightgbm as lgb
import numpy as np
import pandas as pd

from regla import DATOS, cargar, condiciones, delta_t, en_horario

CORTE_PRUEBA = "2026-01-01"   # desde acá, el modelo nunca vio nada
CORTE_AJUSTE = "2025-07-01"   # 2025-07 a 2025-12: para elegir los umbrales, no para medir
PIEZAS = ["ok_lluvia", "ok_viento", "ok_delta_t"]
PARAMS = dict(objective="binary", learning_rate=0.03, num_leaves=7, min_child_samples=80,
              subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0,
              n_estimators=150, verbose=-1, random_state=7, n_jobs=2)


def _sig(s, h, f):
    """Agregado sobre esta hora y las (h-1) siguientes."""
    return getattr(s[::-1].rolling(h, min_periods=1), f)()[::-1]


def rasgos(p):
    """Rasgos calculados solo con el pronóstico (el de la víspera, o el de hoy para mañana)."""
    f = pd.DataFrame(index=p.index)
    lluvia, viento = p["precipitation"], p["wind_speed_10m"]
    c = condiciones(p)
    f["lluvia"] = lluvia
    for h in (3, 6, 12):
        f[f"lluvia_sig_{h}h"] = _sig(lluvia, h, "sum")
    f["lluvia_ant_6h"] = lluvia.rolling(6, min_periods=1).sum()
    f["lluvia_ant_24h"] = lluvia.rolling(24, min_periods=1).sum()
    f["lluvia_max_sig_6h"] = _sig(lluvia, 6, "max")
    f["cape"] = p["cape"]
    f["cape_max_sig_6h"] = _sig(p["cape"], 6, "max")
    f["nubes"] = p["cloud_cover"]
    f["radiacion"] = p["shortwave_radiation"]
    f["pres_cambio_6h"] = p["surface_pressure"].diff(6)
    f["viento_2m"] = c["viento_2m"]
    f["rafaga"] = p["wind_gusts_10m"]
    f["viento_max_sig_3h"] = _sig(viento, 3, "max")
    f["viento_min_sig_3h"] = _sig(viento, 3, "min")
    f["viento_cambio_3h"] = viento.diff(3)
    rad = np.deg2rad(p["wind_direction_10m"])
    f["dir_sen"], f["dir_cos"] = np.sin(rad), np.cos(rad)
    f["temp"] = p["temperature_2m"]
    f["hr"] = p["relative_humidity_2m"]
    f["delta_t"] = c["delta_t"]
    f["temp_cambio_3h"] = p["temperature_2m"].diff(3)
    f["hr_min_sig_6h"] = _sig(p["relative_humidity_2m"], 6, "min")
    f["regla_apta"] = c["apta"].astype(int)
    f["regla_ok_lluvia"] = c["ok_lluvia"].astype(int)
    f["regla_ok_viento"] = c["ok_viento"].astype(int)
    f["hora"] = p.index.hour
    f["hora_sen"] = np.sin(2 * np.pi * f["hora"] / 24)
    f["hora_cos"] = np.cos(2 * np.pi * f["hora"] / 24)
    return f


def tabla():
    """X (rasgos), cv (condiciones reales), cf (condiciones según la regla), solo horas de trabajo con dato."""
    verdad, vispera = cargar()
    X, cv, cf = rasgos(vispera), condiciones(verdad), condiciones(vispera)
    ok = (en_horario(X.index) & X.notna().all(axis=1) & cv["lluvia_6h"].notna()
          & verdad["wind_speed_10m"].notna() & verdad["relative_humidity_2m"].notna())
    return X[ok], cv[ok], cf[ok]


def entrenar(X, cv):
    return {p: lgb.LGBMClassifier(**PARAMS).fit(X, cv[p].astype(int)) for p in PIEZAS}


def predecir(modelos, X):
    """Tabla con la probabilidad de cada condición y 'p_apta' (el producto)."""
    out = pd.DataFrame(index=X.index)
    for p in PIEZAS:
        m = modelos[p]
        out[p] = m.predict_proba(X)[:, 1] if hasattr(m, "predict_proba") else m.predict(X)
    out["p_apta"] = out[PIEZAS].prod(axis=1)
    return out


def umbral_para(prob, cuantos):
    """Umbral con el que el modelo da 'cuantos' verdes (para comparar parejo con una regla)."""
    cuantos = int(min(max(cuantos, 1), len(prob)))
    return round(float(np.sort(np.asarray(prob))[-cuantos]), 3)


def cargar_modelo():
    modelos = {p: lgb.Booster(model_file=str(DATOS / f"modelo_{p}.txt")) for p in PIEZAS}
    info = json.loads((DATOS / "umbral.json").read_text(encoding="utf-8"))
    return modelos, info


if __name__ == "__main__":
    X, cv, cf = tabla()
    antes = X.index < CORTE_AJUSTE
    ajuste = (X.index >= CORTE_AJUSTE) & (X.index < CORTE_PRUEBA)
    entreno = X.index < CORTE_PRUEBA

    # los umbrales se eligen en 2025-H2 con un modelo que no vio 2025-H2
    prob = predecir(entrenar(X[antes], cv[antes]), X[ajuste])["p_apta"]
    vispera = cargar()[1]
    prudente = condiciones(vispera, horas_lluvia=9, v_min=4, v_max=11)["apta"].reindex(X.index)
    u_parejo = umbral_para(prob, cf["apta"][ajuste].sum())
    u_cauto = umbral_para(prob, prudente[ajuste].sum())

    final = entrenar(X[entreno], cv[entreno])
    for p, m in final.items():
        m.booster_.save_model(str(DATOS / f"modelo_{p}.txt"))
    info = {"umbral": u_parejo, "umbral_cauto": u_cauto, "entrenado_hasta": CORTE_PRUEBA,
            "horas_entrenamiento": int(entreno.sum()), "rasgos": list(X.columns)}
    (DATOS / "umbral.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print("horas de entrenamiento:", info["horas_entrenamiento"], "| umbral parejo:", u_parejo, "| cauto:", u_cauto)
    for p, m in final.items():
        imp = pd.Series(m.feature_importances_, index=X.columns).sort_values(ascending=False)
        print(p, "<-", ", ".join(imp.index[:5]))
