"""La tabla con y sin IA, medida en 2026 (días que el modelo nunca vio). Escribe resultados.md.

Verdad: la estación real del aeropuerto Viru Viru (METAR SLVR).

Enfoques:
1. Regla fija      : pronóstico de la víspera + umbrales (lo que hace Agrofy). SIN IA.
2. Regla prudente  : la misma regla con márgenes más duros (9 h sin lluvia, viento 4-11 km/h). SIN IA.
                     Contesta "¿y si solo endurezco los umbrales?".
3. Modelo          : tres LightGBM que corrigen el pronóstico con la estación. CON IA.
                     Se mide (a) con los umbrales elegidos en 2025 y (b) dando exactamente los mismos
                     verdes que cada regla, para que la comparación sea pareja.

Uso:  python evaluar.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from modelo import CORTE_PRUEBA, PIEZAS, cargar_modelo, predecir, tabla, umbral_para
from regla import cargar, condiciones, contar, delta_t, viento_2m

AQUI = Path(__file__).parent

CASOS_FIJOS = {1: "2026-08-15", 3: "2026-06-14", 4: "2026-03-19", 5: "2026-03-13",
               6: "2026-02-10", 7: "2026-11-25"}
NOMBRE = {"ok_lluvia": "6 h sin lluvia", "ok_viento": "Viento entre 3 y 12 km/h", "ok_delta_t": "Delta T entre 2 y 10"}


def top(prob, cuantos):
    """Las 'cuantos' horas con mayor probabilidad: EXACTAMENTE la misma cantidad de avisos que la regla.
    Desempate fijo: a igual probabilidad, la hora más temprana (orden del índice)."""
    return prob.rank(method="first", ascending=False) <= cuantos


def fila(nombre, pred, real):
    c = contar(pred, real)
    fp = round(100 * c["verdes_falsos"] / max(c["verdes_dados"], 1), 1)
    pp = round(100 * c["verdes_perdidos"] / max(c["aptas_reales"], 1), 1)
    return f"| {nombre} | {c['verdes_dados']} | {c['verdes_falsos']} | {fp} % | {c['verdes_perdidos']} | {pp} % |", c


def ajustar_regla(cf, cv, entreno):
    """C1: la regla SIN IA con umbrales buscados SOLO en 2024-2025 (nunca mirando 2026).

    Grilla de umbrales sobre el pronóstico de la víspera. Tres criterios, porque el resultado depende del criterio:
    - "igual volumen": la misma cantidad de avisos que la regla de manual en 2024-2025 (±5 %), con la menor
      cantidad de falsos. Es la principal: compara peras con peras.
    - "menos errores": la que suma menos falsos + perdidos en 2024-2025.
    - "F1": la de mejor F1 en 2024-2025 (sale muy permisiva).
    Devuelve {criterio: (umbrales, serie apta)}.
    """
    import itertools
    L, V, D, R = cf["lluvia_6h"].values, cf["viento_2m"].values, cf["delta_t"].values, cv["apta"].values
    tr = np.asarray(entreno)
    base = (L < 0.2) & (V >= 3) & (V <= 12) & (D >= 2) & (D <= 10)
    n0 = base[tr].sum()
    mejor = {}
    for mm, vmin, vmax, dmin, dmax in itertools.product([0.2, 0.5, 1, 2, 3, 5], [0, 1, 2, 3, 4],
                                                         [9, 10, 11, 12, 13, 14], [1, 2, 3, 4], [8, 9, 10, 11, 12]):
        a = (L < mm) & (V >= vmin) & (V <= vmax) & (D >= dmin) & (D <= dmax)
        tp, fp, fn = (a & R)[tr].sum(), (a & ~R)[tr].sum(), (~a & R)[tr].sum()
        u = (mm, vmin, vmax, dmin, dmax)
        notas = {"menos errores": fp + fn, "F1": -2 * tp / max(2 * tp + fp + fn, 1)}
        if abs(a[tr].sum() - n0) <= 0.05 * n0:
            notas["igual volumen"] = fp
        for k, v in notas.items():
            if k not in mejor or v < mejor[k][0]:
                mejor[k] = (v, u, a)
    return {k: (u, pd.Series(a, index=cf.index)) for k, (_, u, a) in mejor.items()}


def texto_umbrales(u):
    mm, vmin, vmax, dmin, dmax = u
    return f"lluvia < {mm} mm en 6 h, viento {vmin}-{vmax} km/h, Delta T {dmin}-{dmax}"


def main():
    X, cv, cf = tabla()
    ajustadas = ajustar_regla(cf, cv, X.index < CORTE_PRUEBA)
    verdad, vispera = cargar()
    prudente = condiciones(vispera, horas_lluvia=9, v_min=4, v_max=11)["apta"].reindex(X.index)
    modelos, info = cargar_modelo()
    t = X.index >= CORTE_PRUEBA
    X, cv, cf, prudente = X[t], cv[t], cf[t], prudente[t]
    ajustadas = {k: (u, a[t]) for k, (u, a) in ajustadas.items()}
    pr = predecir(modelos, X)
    p, real = pr["p_apta"], cv["apta"]
    dias = X.index.normalize().nunique()

    cab = ["| Enfoque | Verdes dados | Verdes falsos | % de sus verdes que eran falsos | Verdes perdidos | % de las aptas que perdió |",
           "|---|---|---|---|---|---|"]
    f_regla, c_regla = fila("Regla fija (sin IA)", cf["apta"], real)
    f_prud, c_prud = fila("Regla prudente (sin IA)", prudente, real)
    f_m1, c_m1 = fila("Modelo, a igual cantidad de avisos que la regla fija", top(p, c_regla["verdes_dados"]), real)
    f_m2, c_m2 = fila("Modelo, a igual cantidad de avisos que la regla prudente", top(p, c_prud["verdes_dados"]), real)
    f_u1, _ = fila(f"Modelo, umbral {info['umbral']} (elegido en 2025)", p >= info["umbral"], real)
    f_u2, _ = fila(f"Modelo, umbral cauto {info['umbral_cauto']} (elegido en 2025)", p >= info["umbral_cauto"], real)
    # I2: persistencia, la referencia más simple: "mañana a esta hora, igual que hoy" (con la estación)
    c_ayer = condiciones(verdad).shift(24, freq="h").reindex(X.index)
    con_ayer = c_ayer[["lluvia_6h", "viento_2m", "delta_t"]].notna().all(axis=1)
    pers = c_ayer["apta"].fillna(False).astype(bool)
    f_pers, _ = fila("Persistencia: mañana igual que hoy a la misma hora (estación, sin IA)", pers, real)

    sub = con_ayer.values
    cp, cr, cm = (contar(np.asarray(x)[sub], np.asarray(real)[sub]) for x in (pers, cf["apta"], top(p, int(cf["apta"].sum()))))
    nota_pers = (f"- Persistencia: en {int((~sub).sum())} horas no hay dato del día anterior y cuentan como «no apta». "
                 f"Solo en las {int(sub.sum())} horas con dato: persistencia {cp['verdes_falsos']} falsos de {cp['verdes_dados']} avisos, "
                 f"regla fija {cr['verdes_falsos']} de {cr['verdes_dados']}, modelo {cm['verdes_falsos']} de {cm['verdes_dados']}.")

    def baja(a, b):
        return round(100 * (a - b) / max(a, 1), 1)

    # C1: regla ajustada en 2024-2025 contra el modelo a igual cantidad de avisos
    filas_aj, notas_aj, c_aj = [], [], {}
    for k in ("igual volumen", "menos errores", "F1"):
        u, a = ajustadas[k]
        f_r, c_r = fila(f"Regla ajustada en 2024-2025, criterio «{k}» (sin IA)", a, real)
        f_m, c_m = fila(f"Modelo, a igual cantidad de avisos que esa regla", top(p, c_r["verdes_dados"]), real)
        filas_aj += [f_r, f_m]
        c_aj[k] = (c_r, c_m)
        notas_aj.append(f"- Criterio «{k}» ({texto_umbrales(u)}): el modelo baja los verdes falsos "
                        f"{baja(c_r['verdes_falsos'], c_m['verdes_falsos'])} % ({c_r['verdes_falsos']} → {c_m['verdes_falsos']}) "
                        f"y los perdidos {baja(c_r['verdes_perdidos'], c_m['verdes_perdidos'])} % "
                        f"({c_r['verdes_perdidos']} → {c_m['verdes_perdidos']}).")

    L = ["# Resultados", "",
         f"Medido en 2026: **{dias} días, {len(X)} horas de trabajo** (06:00 a 18:00) que el modelo nunca vio.",
         f"Entrenado con {info['horas_entrenamiento']} horas anteriores al {CORTE_PRUEBA}. Umbrales del modelo (0,375 y cauto) y de las reglas ajustadas elegidos con datos anteriores a 2026.",
         "Las filas «a igual cantidad de avisos» son una comparación retrospectiva: toman del modelo tantas horas como avisos dio la regla en 2026 (usan la cantidad, no si acertaron). En la operación real manda el umbral fijo 0,375.",
         "Verdad: estación real del aeropuerto Viru Viru (METAR SLVR, Warnes). Pronóstico: Open-Meteo, emitido la víspera.",
         "Matiz: `_previous_day1` es el pronóstico hecho 24 h antes de **cada hora**, no una sola emisión por día; afecta igual a la regla y al modelo.", "",
         f"Horas aptas de verdad en 2026: {int(real.sum())} de {len(X)} ({round(100 * real.mean(), 1)} %).", "",
         "## 1. La decisión completa: ¿esta hora es apta?", "", *cab, f_pers, f_regla, f_m1, f_prud, f_m2, f_u1, f_u2, "",
         "- **Verde falso:** dijo «apta» y no lo era (el producto se lava o hay deriva). Es el error caro.",
         "- **Verde perdido:** dijo «no apta» y sí lo era (se perdió una ventana buena).",
         nota_pers,
         f"- A igual cantidad de avisos que la regla fija, el modelo baja los verdes falsos {baja(c_regla['verdes_falsos'], c_m1['verdes_falsos'])} % "
         f"({c_regla['verdes_falsos']} → {c_m1['verdes_falsos']}) y los perdidos {baja(c_regla['verdes_perdidos'], c_m1['verdes_perdidos'])} %.",
         f"- A igual cantidad que la regla prudente: verdes falsos {baja(c_prud['verdes_falsos'], c_m2['verdes_falsos'])} % menos "
         f"({c_prud['verdes_falsos']} → {c_m2['verdes_falsos']}).", "",
         "## 1 bis. La línea base que más duele: la regla con umbrales ajustados (sin IA)", "",
         "Los umbrales se buscaron en una grilla **solo con 2024-2025**; 2026 no se miró para elegirlos. "
         "El resultado depende del criterio, así que van los tres.", "",
         *cab, *filas_aj, "", *notas_aj, "",
         f"- **Lo que decimos:** {baja(c_regla['verdes_falsos'], c_m1['verdes_falsos'])} % menos verdes falsos contra la regla de manual; "
         f"~{baja(c_aj['igual volumen'][0]['verdes_falsos'], c_aj['igual volumen'][1]['verdes_falsos']):.0f} % contra una regla ajustada "
         "con la misma cantidad de avisos.",
         "- Con la regla más permisiva (criterio F1, avisa en ~31 % de las horas) el modelo casi no mejora. "
         "No sabemos por qué: no está medido.", "",
         "## 2. Condición por condición: ¿quién acierta más?", "",
         "| Condición | Regla fija acierta | Modelo acierta | Diferencia |", "|---|---|---|---|"]
    for k in PIEZAS:
        a = 100 * (cf[k] == cv[k]).mean()
        b = 100 * ((pr[k] >= 0.5) == cv[k]).mean()
        L.append(f"| {NOMBRE[k]} | {a:.1f} % | {b:.1f} % | {b - a:+.1f} puntos |")
    siempre = {k: 100 * max(cv[k].mean(), 1 - cv[k].mean()) for k in PIEZAS}
    L += ["", "Referencia tonta (decir siempre lo más común): " + " · ".join(f"{NOMBRE[k]} {siempre[k]:.1f} %" for k in PIEZAS) + ".", "",
          "- En «6 h sin lluvia» la regla fija queda **por debajo** de decir siempre «no llueve». No es un error de cuenta: "
          "compara los milímetros de un modelo global con el «llovió sí / no» de una estación. Explicación probable "
          "(sin medir): el modelo global pronostica lloviznas que la estación no reporta. El modelo local aprende esa diferencia.", ""]
    v_real = viento_2m(verdad["wind_speed_10m"]).reindex(X.index)
    v_pron = viento_2m(vispera["wind_speed_10m"]).reindex(X.index)
    L += [f"Error medio del viento del pronóstico crudo contra la estación: {(v_pron - v_real).abs().mean():.1f} km/h "
          f"(sesgo {(v_pron - v_real).mean():+.1f} km/h, a 2 m).", ""]

    d = pd.DataFrame({"real": real, "regla": cf["apta"], "modelo": top(p, c_regla["verdes_dados"])})
    for n in ("regla", "modelo"):
        d[f"falso_{n}"] = d[n] & ~d["real"]
        d[f"perdido_{n}"] = ~d[n] & d["real"]
    cols = ["falso_regla", "falso_modelo", "perdido_regla", "perdido_modelo"]
    por_mes, por_dia = d.groupby(d.index.to_period("M"))[cols].sum(), d.groupby(d.index.normalize())[cols].sum()
    # I4: ¿es suerte? Remuestreo por día (5.000 veces, semilla fija: da lo mismo en cada corrida)
    dif_dia = (por_dia["falso_regla"] - por_dia["falso_modelo"]).values
    rng = np.random.default_rng(29112026)
    bs = np.array([dif_dia[rng.integers(0, len(dif_dia), len(dif_dia))].sum() for _ in range(5000)])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    L += ["## 2 bis. ¿Es suerte? (a igual cantidad de avisos que la regla fija)", "",
          f"- El modelo da {int(dif_dia.sum())} verdes falsos menos en 2026. Remuestreando los días 5.000 veces, "
          f"el intervalo del 95 % va de {lo:.0f} a {hi:.0f}" + (": no cruza el cero." if lo > 0 or hi < 0 else ": CRUZA el cero (no se puede descartar la suerte).")
          + " Ojo: el intervalo está condicionado a estas predicciones y trata los días como independientes.",
          f"- Día por día: mejor en {(dif_dia > 0).sum()} días, igual en {(dif_dia == 0).sum()}, peor en {(dif_dia < 0).sum()}.", ""]
    L += ["## 3. Mes por mes (a igual cantidad de avisos que la regla fija): dónde gana y dónde pierde", "",
          "| Mes | Falsos regla | Falsos modelo | Perdidos regla | Perdidos modelo | |", "|---|---|---|---|---|---|"]
    for mes, r in por_mes.iterrows():
        marca = "el modelo pierde" if r.falso_modelo > r.falso_regla else ""
        L.append(f"| {mes} | {int(r.falso_regla)} | {int(r.falso_modelo)} | {int(r.perdido_regla)} | {int(r.perdido_modelo)} | {marca} |")

    # casos 8, 9 y 10: se eligen mirando SOLO la regla y la verdad, nunca el modelo
    seco_ventoso = cv["ok_lluvia"] & (cv["viento_2m"] > 12)
    casos = dict(CASOS_FIJOS)
    casos[8] = str(por_dia["falso_regla"].idxmax().date())
    casos[9] = str(seco_ventoso.groupby(X.index.normalize()).sum().idxmax().date())
    casos[10] = str(por_dia["perdido_regla"].idxmax().date())
    L += ["", "## 4. Los 10 casos", "",
          "| # | Fecha | Horas aptas reales | Falsos regla | Falsos modelo | Perdidos regla | Perdidos modelo |",
          "|---|---|---|---|---|---|---|"]
    for n in sorted(casos):
        dia = pd.Timestamp(casos[n])
        if dia in por_dia.index:
            r = por_dia.loc[dia]
            aptas = int(d.loc[d.index.normalize() == dia, "real"].sum())
            L.append(f"| {n} | {dia.strftime('%d/%m/%Y')} | {aptas} | {int(r.falso_regla)} | {int(r.falso_modelo)} | {int(r.perdido_regla)} | {int(r.perdido_modelo)} |")
        else:
            L.append(f"| {n} | {dia.strftime('%d/%m/%Y')} | sin datos | | | | |")
    L += ["", "El caso 2 (26/11/2025) cae en el período de entrenamiento: no se mide.", ""]
    # días para mostrar en la demo: donde más gana el modelo y donde más pierde (se muestran los dos)
    # En un empate va primero el día con más verdes falsos de la regla y, si siguen iguales (12/06 y 15/06, los dos
    # 9 contra 2), la fecha más nueva. Así sale igual en Windows y en Linux:
    # sort_values() sin desempate daba un orden distinto en cada sistema y la prueba fallaba en GitHub Actions.
    dif = (por_dia["falso_regla"] - por_dia["falso_modelo"]).rename("dif").to_frame()
    dif["regla"], dif["fecha"] = por_dia["falso_regla"], dif.index
    gana = [str(x.date()) for x in dif.sort_values(["dif", "regla", "fecha"], ascending=[False, False, False]).index[:3]]
    pierde = [str(x.date()) for x in dif.sort_values(["dif", "regla", "fecha"], ascending=[True, False, False]).index[:2]]
    import json
    json.dump({"gana": gana, "pierde": pierde}, open(AQUI / "datos" / "demo.json", "w"))
    L += ["## 5. Días para la demo", "",
          "- Donde más gana el modelo (menos verdes falsos que la regla): " + ", ".join(
              f"{pd.Timestamp(x).strftime('%d/%m/%Y')} ({int(por_dia.loc[x, 'falso_regla'])} contra {int(por_dia.loc[x, 'falso_modelo'])})" for x in gana) + ".",
          "- Donde más pierde: " + ", ".join(
              f"{pd.Timestamp(x).strftime('%d/%m/%Y')} ({int(por_dia.loc[x, 'falso_regla'])} contra {int(por_dia.loc[x, 'falso_modelo'])})" for x in pierde) + ".", "",
          "## Límites", "",
          "- Una sola estación (aeropuerto, a unos 35 km de Montero). En otro lote el viento y la lluvia cambian.",
          "- El METAR da el viento en nudos enteros y la lluvia como «llovió / no llovió», sin milímetros.",
          "- Son menos de tres años de datos, con un solo verano completo de entrenamiento.",
          "- Los umbrales (3-12 km/h, Delta T 2-10, 6 h sin lluvia) son de guías argentinas (INTA) y de la etiqueta; no hallamos una guía boliviana."]
    texto = "\n".join(L) + "\n"
    open(AQUI / "resultados.md", "w", encoding="utf-8").write(texto)
    print(texto.encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
