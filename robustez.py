"""¿Y con otra semilla? Mide cuánto se moverían los números de resultados.md si los tres LightGBM se
hubieran entrenado con otra random_state.

No cambia el modelo ni resultados.md: reentrena EN MEMORIA, con entrenar() de modelo.py tal cual, los
mismos datos (anteriores al 2026-01-01) y los mismos parámetros; solo cambia random_state (decide qué
filas, subsample 0,8, y qué rasgos, colsample_bytree 0,8, ve cada árbol). No guarda nada en datos/.
Cada semilla se mide en 2026 exactamente como evaluar.py: a igual cantidad de avisos que la regla fija y
que la regla ajustada «igual volumen» (ajustar_regla de evaluar.py, con los mismos datos de 2024-2025).

Uso:  python robustez.py   (escribe robustez.md)
"""
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

import modelo
from evaluar import ajustar_regla, top
from modelo import CORTE_AJUSTE, CORTE_PRUEBA, PIEZAS, entrenar, predecir, tabla, umbral_para
from regla import DATOS, contar

AQUI = Path(__file__).parent
SEMILLAS = range(1, 11)          # la 7 es la oficial (modelo.PARAMS)
OFICIAL = modelo.PARAMS["random_state"]


def cargar_guardado():
    """Lo mismo que cargar_modelo() de modelo.py, pero leyendo el texto con read_text(), que pasa los fines de
    línea CRLF a LF. Hace falta en Windows con core.autocrlf=true: git deja datos/modelo_*.txt en CRLF y
    lgb.Booster(model_file=...) no los puede leer («Model format error»). No escribe nada."""
    modelos = {p: lgb.Booster(model_str=(DATOS / f"modelo_{p}.txt").read_text(encoding="utf-8")) for p in PIEZAS}
    return modelos, json.loads((DATOS / "umbral.json").read_text(encoding="utf-8"))


def entrenar_con_semilla(X, cv, semilla):
    """entrenar() de modelo.py sin tocarlo: cambia random_state solo en memoria y lo restaura."""
    antes = modelo.PARAMS["random_state"]
    modelo.PARAMS["random_state"] = semilla
    try:
        return entrenar(X, cv)
    finally:
        modelo.PARAMS["random_state"] = antes


def baja(a, b):
    """Igual que evaluar.py: cuánto baja b respecto de a, en %."""
    return round(100 * (a - b) / max(a, 1), 1)


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def intervalo(d):
    """El remuestreo por día de evaluar.py (5.000 veces, misma semilla 29112026), para esta semilla del modelo."""
    dia = d.groupby(d.index.normalize())[["falso_regla", "falso_modelo"]].sum()
    dif = (dia["falso_regla"] - dia["falso_modelo"]).values
    rng = np.random.default_rng(29112026)
    bs = np.array([dif[rng.integers(0, len(dif), len(dif))].sum() for _ in range(5000)])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return int(dif.sum()), lo, hi, int((dif > 0).sum()), int((dif < 0).sum())


def main():
    X, cv, cf = tabla()
    ajustada = ajustar_regla(cf, cv, X.index < CORTE_PRUEBA)["igual volumen"][1]
    entreno = X.index < CORTE_PRUEBA
    antes = X.index < CORTE_AJUSTE
    ajuste = (X.index >= CORTE_AJUSTE) & (X.index < CORTE_PRUEBA)
    t = ~entreno
    real = cv["apta"][t]
    c_fija = contar(cf["apta"][t], real)
    c_aj = contar(ajustada[t], real)
    n_fija, n_aj = c_fija["verdes_dados"], c_aj["verdes_dados"]

    # control: el modelo guardado en datos/ (el de resultados.md), medido igual
    guardado, info = cargar_guardado()
    p_guardado = predecir(guardado, X[t])["p_apta"]
    g_fija, g_aj = contar(top(p_guardado, n_fija), real), contar(top(p_guardado, n_aj), real)

    filas = []
    for s in SEMILLAS:
        p = predecir(entrenar_con_semilla(X[entreno], cv[entreno], s), X[t])["p_apta"]
        m_fija, m_aj = contar(top(p, n_fija), real), contar(top(p, n_aj), real)
        d = pd.DataFrame({"falso_regla": cf["apta"][t] & ~real, "falso_modelo": top(p, n_fija) & ~real})
        menos, lo, hi, mejor, peor = intervalo(d)
        # el umbral de operación, elegido como en modelo.py: en 2025-H2, con un modelo que no vio 2025-H2
        prob = predecir(entrenar_con_semilla(X[antes], cv[antes], s), X[ajuste])["p_apta"]
        u = umbral_para(prob, cf["apta"][ajuste].sum())
        m_u = contar(p >= u, real)
        filas.append(dict(semilla=s, f_fija=m_fija["verdes_falsos"], p_fija=m_fija["verdes_perdidos"],
                          b_fija=baja(c_fija["verdes_falsos"], m_fija["verdes_falsos"]),
                          bp_fija=baja(c_fija["verdes_perdidos"], m_fija["verdes_perdidos"]),
                          f_aj=m_aj["verdes_falsos"], p_aj=m_aj["verdes_perdidos"],
                          b_aj=baja(c_aj["verdes_falsos"], m_aj["verdes_falsos"]),
                          bp_aj=baja(c_aj["verdes_perdidos"], m_aj["verdes_perdidos"]),
                          menos=menos, lo=lo, hi=hi, mejor=mejor, peor=peor,
                          u=u, u_avisos=m_u["verdes_dados"], u_falsos=m_u["verdes_falsos"],
                          u_perdidos=m_u["verdes_perdidos"]))
        print("semilla", s, "| falsos a", n_fija, ":", m_fija["verdes_falsos"], "| a", n_aj, ":", m_aj["verdes_falsos"],
              "| umbral", u)
    r = pd.DataFrame(filas).set_index("semilla")
    o = r.loc[OFICIAL]
    reproduce = (o.f_fija == g_fija["verdes_falsos"] and o.f_aj == g_aj["verdes_falsos"]
                 and o.p_fija == g_fija["verdes_perdidos"] and o.p_aj == g_aj["verdes_perdidos"])
    n = len(r)

    def resumen(col):
        return coma(r[col].min()), coma(r[col].median()), coma(r[col].max())

    puesto_fija = int((r["b_fija"] > o.b_fija).sum()) + 1
    puesto_aj = int((r["b_aj"] > o.b_aj).sum()) + 1
    empate_fija = int((r["b_fija"] == o.b_fija).sum()) - 1
    empate_aj = int((r["b_aj"] == o.b_aj).sum()) - 1
    gana_fija, gana_aj = int((r["f_fija"] < c_fija["verdes_falsos"]).sum()), int((r["f_aj"] < c_aj["verdes_falsos"]).sum())
    sin_cero = int((r["lo"] > 0).sum())

    L = ["# ¿Y con otra semilla?", "",
         "**No cambia el modelo ni resultados.md: mide cuánto se moverían los números con otra semilla.**", "",
         f"Los tres LightGBM se reentrenaron en memoria con `random_state` = 1 a 10 (la {OFICIAL} es la oficial), "
         f"con `entrenar()` de `modelo.py` tal cual: las mismas {int(entreno.sum())} horas anteriores al {CORTE_PRUEBA} "
         "y los mismos parámetros. La semilla decide qué filas (80 %) y qué rasgos (80 %) ve cada árbol; nada más cambia.",
         f"Cada semilla se mide en 2026 ({len(real)} horas, {X[t].index.normalize().nunique()} días) igual que `evaluar.py`: "
         f"a igual cantidad de avisos que la regla fija ({n_fija}: {c_fija['verdes_falsos']} falsos, {c_fija['verdes_perdidos']} perdidos) "
         f"y que la regla ajustada «igual volumen» ({n_aj}: {c_aj['verdes_falsos']} falsos, {c_aj['verdes_perdidos']} perdidos; "
         "`ajustar_regla()` de `evaluar.py`, con los mismos datos de 2024-2025). Las reglas no dependen de la semilla.",
         "Nada se eligió mirando 2026: las diez semillas están todas y no se descarta ninguna.", "",
         ("- Control: la semilla 7 reentrenada en memoria da **exactamente** los números del modelo guardado en `datos/` "
          f"({g_fija['verdes_falsos']} y {g_aj['verdes_falsos']} falsos): el reentrenamiento reproduce el modelo oficial."
          if reproduce else
          f"- ⚠️ Control: la semilla 7 reentrenada en memoria NO da lo mismo que el modelo guardado en `datos/` "
          f"({o.f_fija} contra {g_fija['verdes_falsos']} falsos a {n_fija} avisos; {o.f_aj} contra {g_aj['verdes_falsos']} a {n_aj})."), "",
         "## Resumen", "",
         "**Para el jurado:** con diez semillas distintas, contra la regla fija el modelo baja los verdes falsos entre "
         "{0} % y {2} % (mediana {1} %); contra la regla ajustada, entre {3} % y {5} % (mediana {4} %).".format(
             *resumen("b_fija"), *resumen("b_aj"))
         + (" Los dos números del README no salen de una semilla con suerte." if gana_fija == n and gana_aj == n
            and puesto_fija > 1 and puesto_aj > 1 else ""), "",
         "| Comparación (2026, a igual cantidad de avisos) | Mínimo | Mediana | Máximo | Semilla oficial (7) |",
         "|---|---|---|---|---|",
         "| Baja de verdes falsos contra la regla fija ({}) | {} % | {} % | {} % | {} % |".format(n_fija, *resumen("b_fija"), coma(o.b_fija)),
         "| Baja de verdes falsos contra la regla ajustada «igual volumen» ({}) | {} % | {} % | {} % | {} % |".format(n_aj, *resumen("b_aj"), coma(o.b_aj)),
         "| Baja de verdes perdidos contra la regla fija | {} % | {} % | {} % | {} % |".format(*resumen("bp_fija"), coma(o.bp_fija)),
         "| Baja de verdes perdidos contra la regla ajustada | {} % | {} % | {} % | {} % |".format(*resumen("bp_aj"), coma(o.bp_aj)),
         "",
         f"- Contra la regla fija: el modelo da menos verdes falsos en **{gana_fija} de {n}** semillas "
         f"(de {r['f_fija'].max()} a {r['f_fija'].min()} falsos, contra {c_fija['verdes_falsos']} de la regla).",
         f"- Contra la regla ajustada: el modelo da menos verdes falsos en **{gana_aj} de {n}** semillas "
         f"(de {r['f_aj'].max()} a {r['f_aj'].min()} falsos, contra {c_aj['verdes_falsos']} de la regla)."]
    if gana_aj < n:
        malas = ", ".join(str(s) for s in r.index[r["f_aj"] >= c_aj["verdes_falsos"]])
        L.append(f"- 🔴 **Con la semilla {malas} el modelo NO le gana a la regla ajustada en verdes falsos.** "
                 "Contra esa regla la ventaja depende de la semilla.")
    L += [f"- La semilla oficial queda en el puesto **{puesto_fija} de {n}** contra la regla fija (empatada con {empate_fija} más) "
          f"y **{puesto_aj} de {n}** contra la regla ajustada (empatada con {empate_aj} más); 1 = la que más baja los falsos."
          + (" Es la mejor de las diez: el número que decimos está en el borde de arriba." if puesto_fija == 1 or puesto_aj == 1
             else " No es la semilla que más favorece al modelo."),
          f"- ¿Es suerte? El remuestreo por día de `evaluar.py` (5.000 veces) no cruza el cero en **{sin_cero} de {n}** semillas "
          "(contra la regla fija). Sigue condicionado a las predicciones de cada semilla y trata los días como independientes.", "",
          f"## Por semilla, contra la regla fija ({n_fija} avisos: {c_fija['verdes_falsos']} falsos, {c_fija['verdes_perdidos']} perdidos)", "",
          "| Semilla | Verdes falsos | Baja | Verdes perdidos | Baja | Falsos menos | IC 95 % (remuestreo por día) | Días mejor / peor |",
          "|---|---|---|---|---|---|---|---|"]
    for x in r.itertuples():
        s = x.Index
        nombre = f"**{s} (oficial)**" if s == OFICIAL else str(s)
        L.append(f"| {nombre} | {x.f_fija} | {coma(x.b_fija)} % | {x.p_fija} | {coma(x.bp_fija)} % | {x.menos} | "
                 f"{x.lo:.0f} a {x.hi:.0f} | {x.mejor} / {x.peor} |")
    L += ["", f"## Por semilla, contra la regla ajustada «igual volumen» ({n_aj} avisos: {c_aj['verdes_falsos']} falsos, "
              f"{c_aj['verdes_perdidos']} perdidos)", "",
          "| Semilla | Verdes falsos | Baja | Verdes perdidos | Baja |", "|---|---|---|---|---|"]
    for x in r.itertuples():
        s = x.Index
        nombre = f"**{s} (oficial)**" if s == OFICIAL else str(s)
        L.append(f"| {nombre} | {x.f_aj} | {coma(x.b_aj)} % | {x.p_aj} | {coma(x.bp_aj)} % |")
    L += ["", "## Y con el umbral de operación (no es «a igual cantidad de avisos»)", "",
          f"En la operación real manda un umbral fijo. Para cada semilla se eligió como en `modelo.py`: en 2025-H2, con un modelo "
          f"de esa semilla que no vio 2025-H2 (el oficial es {coma(info['umbral'], 3)}). Regla fija: {n_fija} avisos, "
          f"{c_fija['verdes_falsos']} falsos.", "",
          "| Semilla | Umbral | Avisos en 2026 | Verdes falsos | % de sus verdes que eran falsos | Verdes perdidos |",
          "|---|---|---|---|---|---|"]
    for x in r.itertuples():
        s = x.Index
        nombre = f"**{s} (oficial)**" if s == OFICIAL else str(s)
        L.append(f"| {nombre} | {coma(x.u, 3)} | {x.u_avisos} | {x.u_falsos} | {coma(100 * x.u_falsos / max(x.u_avisos, 1))} % | {x.u_perdidos} |")
    L += ["", f"- Con el umbral de operación: de {r['u_avisos'].min()} a {r['u_avisos'].max()} avisos y de "
              f"{coma(100 * (r['u_falsos'] / r['u_avisos']).min())} % a {coma(100 * (r['u_falsos'] / r['u_avisos']).max())} % "
              f"de sus verdes falsos, contra {coma(100 * c_fija['verdes_falsos'] / n_fija)} % de la regla fija.", "",
          "## Qué no mide", "",
          "- Solo cambia la semilla. Los datos, los rasgos, los parámetros y el corte de fechas son los mismos: "
          "no dice qué pasaría con otro año ni con otra estación.",
          "- Diez semillas son una muestra chica: el mínimo y el máximo podrían ser un poco más anchos con más."]
    texto = "\n".join(L) + "\n"
    (AQUI / "robustez.md").write_text(texto, encoding="utf-8")
    print(texto.encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
