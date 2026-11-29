"""¿Qué aprendió la IA? Abre los tres modelos guardados (datos/modelo_*.txt) y mira, en el período de
ENTRENAMIENTO (antes del 2026-01-01), en qué se fija cada uno y qué corrige del pronóstico.

- Peso de cada rasgo: SHAP de LightGBM, predict(..., pred_contrib=True). No entrena nada.
- Correcciones: lo que muestran los datos de entrenamiento (pronóstico de la víspera contra la estación).
No escribe en datos/ ni cambia resultados.md. Escribe que_aprendio.md.

Uso:  python que_aprendio.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import CORTE_PRUEBA, PIEZAS, predecir, tabla
from robustez import cargar_guardado, coma

AQUI = Path(__file__).parent
CONDICION = {"ok_lluvia": "6 h sin lluvia", "ok_viento": "viento entre 3 y 12 km/h", "ok_delta_t": "Delta T entre 2 y 10"}
# rasgo: (qué es, en palabras; qué quiere decir que suba)
PALABRAS = {
    "lluvia": ("lluvia pronosticada en esa hora", "más lluvia"),
    "lluvia_sig_3h": ("lluvia pronosticada en las 3 h siguientes", "más lluvia"),
    "lluvia_sig_6h": ("lluvia pronosticada en las 6 h siguientes", "más lluvia"),
    "lluvia_sig_12h": ("lluvia pronosticada en las 12 h siguientes", "más lluvia"),
    "lluvia_ant_6h": ("lluvia pronosticada en las 6 h anteriores", "más lluvia"),
    "lluvia_ant_24h": ("lluvia pronosticada en las 24 h anteriores", "más lluvia"),
    "lluvia_max_sig_6h": ("la hora más lluviosa pronosticada en las 6 h siguientes", "más lluvia"),
    "cape": ("energía para tormentas (CAPE) pronosticada", "más energía"),
    "cape_max_sig_6h": ("energía para tormentas (CAPE) máxima en las 6 h siguientes", "más energía"),
    "nubes": ("nubosidad pronosticada", "más nubes"),
    "radiacion": ("radiación solar pronosticada", "más sol"),
    "pres_cambio_6h": ("cuánto cambió la presión en 6 h", "presión subiendo"),
    "viento_2m": ("viento pronosticado (a 2 m)", "más viento"),
    "rafaga": ("ráfaga pronosticada", "ráfagas más fuertes"),
    "viento_max_sig_3h": ("viento máximo pronosticado en las 3 h siguientes", "más viento"),
    "viento_min_sig_3h": ("viento mínimo pronosticado en las 3 h siguientes", "más viento"),
    "viento_cambio_3h": ("cuánto cambió el viento pronosticado en 3 h", "viento subiendo"),
    "dir_sen": ("dirección del viento: del este o del oeste", "viento más del este"),
    "dir_cos": ("dirección del viento: del norte o del sur", "viento más del norte"),
    "temp": ("temperatura pronosticada", "más calor"),
    "hr": ("humedad relativa pronosticada", "más humedad"),
    "delta_t": ("Delta T pronosticado", "Delta T más alto"),
    "temp_cambio_3h": ("cuánto cambió la temperatura pronosticada en 3 h", "temperatura subiendo"),
    "hr_min_sig_6h": ("humedad mínima pronosticada en las 6 h siguientes", "más humedad"),
    "regla_apta": ("lo que dice la regla fija: apta sí o no", "la regla dice «apta»"),
    "regla_ok_lluvia": ("lo que dice la regla sobre la lluvia", "la regla dice «sin lluvia»"),
    "regla_ok_viento": ("lo que dice la regla sobre el viento", "la regla dice «viento bien»"),
    "hora": ("hora del día", "más tarde"),
    "hora_sen": ("hora del día (mañana o tarde)", "más temprano"),
    "hora_cos": ("hora del día (cerca o lejos del mediodía)", "más lejos del mediodía"),
}
REGLA = ["regla_apta", "regla_ok_lluvia", "regla_ok_viento"]


def pesos(modelo, X):
    """SHAP de LightGBM: cuánto empuja cada rasgo, hora por hora, el puntaje del modelo (log-odds)."""
    c = modelo.predict(X, pred_contrib=True)
    error = float(np.abs(c.sum(axis=1) - modelo.predict(X, raw_score=True)).max())
    return pd.DataFrame(c[:, :-1], columns=X.columns, index=X.index), error


def sentido(valor, shap, condicion, sube):
    """Correlación de rangos entre el valor del rasgo y su empujón: dice para qué lado empuja cuando sube."""
    r = valor.rank().corr(shap.rank())
    if r > 0.3:
        return f"{sube} → **sube** la probabilidad de «{condicion}» (r = {coma(r, 2)})"
    if r < -0.3:
        return f"{sube} → **baja** la probabilidad de «{condicion}» (r = {coma(r, 2)})"
    return f"depende del resto: no empuja siempre para el mismo lado (r = {coma(r, 2)})"


def pct(x):
    return f"{coma(100 * x)} %"


def por_hora(pron, est, ok_regla, ok_real, p_modelo, unidad):
    d = pd.DataFrame({"pron": pron, "est": est, "regla": ok_regla, "real": ok_real, "modelo": p_modelo})
    g = d.groupby(d.index.hour).mean()
    g["sesgo"] = g["pron"] - g["est"]
    filas = [f"| {h:02d} | {coma(x.pron)} | {coma(x.est)} | {'+' if x.sesgo >= 0 else '−'}{coma(abs(x.sesgo))} {unidad} | "
             f"{pct(x.regla)} | {pct(x.real)} | {pct(x.modelo)} |".replace("  |", " |") for h, x in g.iterrows()]
    return g, filas


def main():
    X, cv, cf = tabla()
    modelos, info = cargar_guardado()
    e = X.index < CORTE_PRUEBA
    Xe, cve, cfe = X[e], cv[e], cf[e]
    pr = predecir(modelos, Xe)
    desde, hasta = Xe.index.min().strftime("%d/%m/%Y"), Xe.index.max().strftime("%d/%m/%Y")

    L = ["# ¿Qué aprendió la IA?", "",
         "**No cambia el modelo ni resultados.md: abre los tres modelos guardados en `datos/` y mira qué aprendieron.**", "",
         f"Todo se mide en el período de **entrenamiento**: {len(Xe)} horas de trabajo (06 a 18 h) del {desde} al {hasta}, "
         "las mismas con las que se entrenó. Cada número sale de `que_aprendio.py`.", "",
         "**Cómo se mide el peso:** SHAP de LightGBM (`predict(..., pred_contrib=True)`). Para cada hora dice cuánto empujó cada "
         "rasgo la respuesta del modelo hacia «sí» o hacia «no». El peso de un rasgo es el promedio de ese empujón sin signo, "
         "como % del total de su modelo."]
    errores = {}
    bloques = []
    for p in PIEZAS:
        sh, errores[p] = pesos(modelos[p], Xe)
        w = sh.abs().mean()
        w = 100 * w / w.sum()
        orden = w.sort_values(ascending=False)
        bloques += ["", f"### ¿{CONDICION[p][0].upper() + CONDICION[p][1:]}? (`{p}`)", "",
                    "| # | Rasgo | Qué es | Peso | Para qué lado empuja |", "|---|---|---|---|---|"]
        for i, f in enumerate(orden.index[:5], 1):
            que, sube = PALABRAS[f]
            bloques.append(f"| {i} | `{f}` | {que} | {coma(orden[f])} % | {sentido(Xe[f], sh[f], CONDICION[p], sube)} |")
        bloques += ["", f"- Los 5 primeros suman {coma(orden.iloc[:5].sum())} % del peso. Lo que dice la regla fija "
                        f"({', '.join(f'`{r}`' for r in REGLA)}) suma {coma(w[REGLA].sum())} %: el modelo no usa el veredicto de la regla, arma el suyo con los datos crudos del pronóstico."]
    L += [f"Comprobación: las contribuciones de cada hora suman el puntaje del modelo (diferencia máxima "
          f"{max(errores.values()):.0e}).", "", "## 1. Los 5 rasgos que más pesan en cada modelo", *bloques]

    # 2.1 lluvia: el milímetro del pronóstico contra el sí/no de la estación
    t = ~e
    tramos = [("0 mm", 0, 0.05), ("0,1 mm (menos de 0,2)", 0.05, 0.2), ("0,2 a 0,5 mm", 0.2, 0.5),
              ("0,5 a 2 mm", 0.5, 2), ("2 mm o más", 2, np.inf)]
    llovio_e, llovio_t = ~cve["ok_lluvia"], ~cv["ok_lluvia"][t]
    L += ["", "## 2. Qué corrige: lo que se ve en los datos de entrenamiento", "",
          "### 2.1 La lluvia: los milímetros del pronóstico contra el «llovió sí / no» de la estación", "",
          f"La regla mira la lluvia que Open-Meteo pronostica en las 6 h siguientes y dice «llueve» desde 0,2 mm: es sí o no. "
          f"En la estación, en el entrenamiento, hubo lluvia dentro de las 6 h siguientes en el {pct(llovio_e.mean())} de las horas.", "",
          "| Open-Meteo pronostica en las 6 h siguientes | Horas | La regla dice «llueve» en | La estación reportó lluvia | "
          "El modelo dice, en promedio | En 2026 la estación reportó (solo se mide) |", "|---|---|---|---|---|---|"]
    res = {}
    for nombre, a, b in tramos:
        me = (cfe["lluvia_6h"] >= a) & (cfe["lluvia_6h"] < b)
        mt = (cf["lluvia_6h"][t] >= a) & (cf["lluvia_6h"][t] < b)
        res[nombre] = (int(me.sum()), (~cfe["ok_lluvia"])[me].mean(), llovio_e[me].mean(),
                       (1 - pr["ok_lluvia"])[me].mean(), llovio_t[mt].mean(), int(mt.sum()))
        n, regla, llovio, mod, l26, n26 = res[nombre]
        L.append(f"| {nombre} | {n} | {pct(regla)} | **{pct(llovio)}** | {pct(mod)} | {pct(l26)} ({n26} horas) |")
    n, _, llovio, mod, _, _ = res["0,2 a 0,5 mm"]
    n2, _, llovio2, mod2, _, _ = res["0,5 a 2 mm"]
    n3, _, llovio3, mod3, _, _ = res["2 mm o más"]
    n0, _, llovio0, mod0, _, _ = res["0 mm"]
    medio_n = n + n2
    medio_seco = (n * (1 - llovio) + n2 * (1 - llovio2)) / medio_n
    orden_26 = all(np.diff([res[k][4] for k, _, _ in tramos]) > 0)
    r26 = [res[k][4] for k in ("0,1 mm (menos de 0,2)", "0,2 a 0,5 mm", "0,5 a 2 mm")]
    re = [res[k][2] for k in ("0,1 mm (menos de 0,2)", "0,2 a 0,5 mm", "0,5 a 2 mm")]
    L += ["", f"- **Con 0,2 a 0,5 mm pronosticados la regla dice «llueve», y la estación reportó lluvia en el {pct(llovio)} "
              f"de esas {n} horas.** Con 0,5 a 2 mm, en el {pct(llovio2)}. Hay que llegar a 2 mm o más para que llueva más de "
              f"la mitad de las veces ({pct(llovio3)}).",
          f"- Con 0 mm pronosticados también llueve: {pct(llovio0)} de {n0} horas. La regla lo da por seguro.",
          f"- El modelo no usa un corte: da una probabilidad que sigue a la estación ({pct(mod0)}, {pct(mod)}, {pct(mod2)}, "
          f"{pct(mod3)} en esos tramos).",
          f"- Esto mide lo que resultados.md §2 dejaba como «explicación probable (sin medir)»: de las {medio_n} horas con 0,2 a 2 mm "
          f"pronosticados, en el {pct(medio_seco)} la estación no reportó lluvia, y la regla las dio todas por «llueve».",
          "- La columna de 2026 no se usó para nada, solo se mide: "
          + ("el orden se mantiene (más milímetros, más lluvia)" if orden_26 else "🔴 el orden NO se mantiene")
          + f"; los tramos de 0,1 a 2 mm llovieron menos que en el entrenamiento ({pct(min(r26))} a {pct(max(r26))}, "
          f"contra {pct(min(re))} a {pct(max(re))})."]

    # 2.2 viento por hora
    gv, filas_v = por_hora(cfe["viento_2m"], cve["viento_2m"], cfe["ok_viento"], cve["ok_viento"], pr["ok_viento"], "km/h")
    corto = gv[gv["sesgo"] < -1]
    hmax = (gv["regla"] - gv["real"]).idxmax()
    L += ["", "### 2.2 El viento según la hora: el pronóstico sopla de menos al mediodía", "",
          "| Hora | Pronóstico (km/h a 2 m) | Estación (km/h a 2 m) | Sesgo | La regla dice «viento bien» | "
          "La estación: viento bien | El modelo, en promedio |", "|---|---|---|---|---|---|---|", *filas_v, ""]
    if len(corto):
        tramo = gv.loc[corto.index.min():corto.index.max(), "sesgo"]
        L.append(f"- **De las {corto.index.min():02d} a las {corto.index.max():02d} h el pronóstico sopla entre "
                 f"{coma(abs(tramo).min())} y {coma(abs(tramo).max())} km/h menos que la estación** "
                 f"(más de 1 km/h menos en {len(corto)} de esas {len(tramo)} horas). "
                 "Con menos viento del real, la regla ve más horas dentro de 3-12 km/h de las que hubo.")
    L.append(f"- Donde más se pasa la regla es a las {hmax:02d} h: dice «viento bien» en el {pct(gv.loc[hmax, 'regla'])} "
             f"de las horas, la estación lo tuvo en el {pct(gv.loc[hmax, 'real'])} y el modelo da {pct(gv.loc[hmax, 'modelo'])}.")

    # 2.3 Delta T por hora
    gd, filas_d = por_hora(cfe["delta_t"], cve["delta_t"], cfe["ok_delta_t"], cve["ok_delta_t"], pr["ok_delta_t"], "")
    hd = (gd["regla"] - gd["real"]).idxmax()
    L += ["", "### 2.3 El Delta T temprano: el pronóstico lo ve más seco de lo que está", "",
          "| Hora | Delta T pronosticado | Delta T en la estación | Sesgo | La regla dice «Delta T bien» | "
          "La estación: Delta T bien | El modelo, en promedio |", "|---|---|---|---|---|---|---|", *filas_d, "",
          ("- El pronóstico da el Delta T más alto que la estación a todas las horas" if gd["sesgo"].min() > 0
           else "- El sesgo del Delta T cambia de signo según la hora")
          + f" (de {coma(gd['sesgo'].min())} a {coma(gd['sesgo'].max())}). Donde más pesa es a las {hd:02d} h: la regla dice «Delta T bien» en el "
          f"{pct(gd.loc[hd, 'regla'])}, la estación lo tuvo en el {pct(gd.loc[hd, 'real'])} y el modelo da {pct(gd.loc[hd, 'modelo'])}. "
          f"A esa hora la estación marca en promedio {coma(gd.loc[hd, 'est'])} y el pronóstico {coma(gd.loc[hd, 'pron'])}: "
          "el aire real está más húmedo de lo que dice el pronóstico, y más seguido por debajo del mínimo de 2.",
          "", "## Qué no dice", "",
          "- SHAP explica al modelo, no al clima: dice en qué se fija el modelo, no por qué llueve.",
          "- Los rasgos parecidos (lluvia en 3, 6 y 12 h; viento, ráfaga y máximo) se reparten el peso entre ellos: "
          "que uno pese poco no quiere decir que no importe.",
          "- «El modelo, en promedio» está medido en las mismas horas con las que se entrenó. Cómo le va en horas que nunca vio "
          "está en resultados.md (2026)."]
    texto = "\n".join(L) + "\n"
    (AQUI / "que_aprendio.md").write_text(texto, encoding="utf-8")
    print(texto.encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
