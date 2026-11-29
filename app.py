"""Pantalla: la ventana de desecación de mañana, hora por hora.

Arrancar:  streamlit run app.py
Anda sin internet: lee el último pronóstico guardado en datos/pronostico.json.
"""
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from regla import DATOS, HORA_DESDE, HORA_HASTA, cargar, condiciones, motivo

AQUI = Path(__file__).parent
VERDE, AMARILLO, ROJO, GRIS = "#2e9e5b", "#e3b23c", "#d1495b", "#9aa0a6"

T = {
    "es": dict(titulo="Ventana de desecación · Norte Integrado", sub="¿A qué hora de mañana aplico el desecante, o espero?",
               ha="Hectáreas a aplicar", costo="Costo de la pasada por hectárea (Bs)", lote="Lote",
               manana="Mañana", repetir="Repetir un día real", medicion="Medición", contexto="Contexto de 25 años (NASA POWER)",
               mes_aptas="Horas aptas típicas en {mes} (2001-2025)", mes_txt="del día (06-18), con la misma regla",
               nino="Años de El Niño, nov-dic", nina="Años de La Niña, nov-dic", horas_dia="horas aptas por día",
               limite="Indicio, no prueba: 25 años, pocos por fase. POWER es reanálisis (celda de ~55 × 65 km), no el lote: sirve para comparar años y meses, no para decidir la hora.",
               sin_nasa="Todavía no se corrió `clima_nasa.py`.",
               apta="Apta", noapta="No apta", duda="Dudosa", regla="Regla fija (sin IA)", modelo="Modelo local (IA)",
               paso="Lo que midió la estación", mejor="Mejor ventana", sin_ventana="Mañana no hay ninguna ventana apta: conviene esperar.",
               riesgo="Si aplica en una hora roja arriesga", anotar="Anotar en el cuaderno de campo",
               anotado="Anotado en cuaderno.csv", actualizar="Actualizar pronóstico", sin_red="Sin internet: uso el pronóstico guardado.",
               bajado="Pronóstico descargado", aviso="Apoyo a la decisión, no una orden. La etiqueta del producto manda. "
               "Al amanecer y al atardecer, con viento menor a 3 km/h, puede haber inversión térmica: no aplicar.",
               fecha="Elegí un día de 2026 (el modelo nunca lo vio)", falsos="Horas marcadas aptas que NO lo eran",
               horas="horas", idioma="Idioma", hora="Hora", porque="Por qué",
               viejo="El pronóstico guardado es de hace {dias} día(s), no de hoy. Tocá «Actualizar pronóstico».",
               sin_horas="El pronóstico guardado no trae horas de mañana. Tocá «Actualizar pronóstico».",
               sin_dato="sin dato de la estación", n_sin_dato="{n} hora(s) sin dato de la estación (en gris): no cuentan como falsos."),
    "en": dict(titulo="Burndown spray window · Norte Integrado", sub="At what time tomorrow should I spray the burndown herbicide, or wait?",
               ha="Hectares to spray", costo="Cost of one pass per hectare (Bs)", lote="Field",
               manana="Tomorrow", repetir="Replay a real day", medicion="Evaluation", contexto="25-year context (NASA POWER)",
               mes_aptas="Typical suitable hours in {mes} (2001-2025)", mes_txt="of the day (06-18), same rule",
               nino="El Niño years, Nov-Dec", nina="La Niña years, Nov-Dec", horas_dia="suitable hours per day",
               limite="A hint, not proof: 25 years, few per phase. POWER is a reanalysis (~55 × 65 km cell), not the field: good to compare years and months, not to pick the hour.",
               sin_nasa="`clima_nasa.py` has not been run yet.",
               apta="Suitable", noapta="Not suitable", duda="Uncertain", regla="Fixed rule (no AI)", modelo="Local model (AI)",
               paso="What the station measured", mejor="Best window", sin_ventana="No suitable window tomorrow: better to wait.",
               riesgo="Spraying in a red hour puts at risk", anotar="Save to field notebook",
               anotado="Saved to cuaderno.csv", actualizar="Refresh forecast", sin_red="Offline: using the saved forecast.",
               bajado="Forecast downloaded", aviso="Decision support, not an order. The product label rules. "
               "At dawn and dusk, with wind under 3 km/h, a thermal inversion is possible: do not spray.",
               fecha="Pick a day of 2026 (never seen by the model)", falsos="Hours marked suitable that were NOT",
               horas="hours", idioma="Language", hora="Hour", porque="Why",
               viejo="The saved forecast is {dias} day(s) old, not from today. Press «Refresh forecast».",
               sin_horas="The saved forecast has no hours for tomorrow. Press «Refresh forecast».",
               sin_dato="no station data", n_sin_dato="{n} hour(s) without station data (grey): not counted as false."),
}


@st.cache_data
def historia():
    return cargar()


@st.cache_resource
def modelo_guardado():
    try:
        from modelo import cargar_modelo
        return cargar_modelo()
    except Exception:
        return None


def leer_pronostico():
    j = json.loads((DATOS / "pronostico.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(j["hourly"]).rename(columns={"time": "hora"})
    df["hora"] = pd.to_datetime(df["hora"])
    return df.set_index("hora"), j["descargado"]


def prob_modelo(pron):
    """Probabilidades del modelo (por condición y 'p_apta'), o None si no hay modelo guardado."""
    m = modelo_guardado()
    if m is None:
        return None, None
    from modelo import predecir, rasgos
    modelos, info = m
    X = rasgos(pron).reindex(columns=info["rasgos"])
    return predecir(modelos, X), info


def color_regla(apta):
    return apta.map({True: VERDE, False: ROJO})


def color_modelo(pr, info):
    """Verde: el modelo la da por apta con margen. Amarillo: apta justa. Rojo: no apta."""
    col = pd.Series(ROJO, index=pr.index)
    col[pr["p_apta"] >= info["umbral"]] = AMARILLO
    col[pr["p_apta"] >= info["umbral_cauto"]] = VERDE
    return col


def texto_modelo(pr):
    return ("sin lluvia " + (100 * pr["ok_lluvia"]).round().astype(int).astype(str) + " % · viento en rango "
            + (100 * pr["ok_viento"]).round().astype(int).astype(str) + " % · Delta T en rango "
            + (100 * pr["ok_delta_t"]).round().astype(int).astype(str) + " %")


def franja(filas, t):
    """filas: lista de (nombre, serie de colores, serie de textos). Dibuja una franja por fila."""
    partes = []
    for nombre, colores, textos in filas:
        d = pd.DataFrame({"h": colores.index.hour, "color": colores.values, "txt": textos.values})
        d["fila"] = nombre
        partes.append(d)
    d = pd.concat(partes)
    d["h2"] = d["h"] + 1
    orden = [f[0] for f in filas]
    base = alt.Chart(d).encode(
        x=alt.X("h:Q", title=t["hora"], scale=alt.Scale(domain=[HORA_DESDE, HORA_HASTA + 1]),
                axis=alt.Axis(values=list(range(HORA_DESDE, HORA_HASTA + 2)), format="d")),
        x2="h2:Q", y=alt.Y("fila:N", title=None, sort=orden, axis=alt.Axis(labelLimit=260, labelFontSize=14)))
    barras = base.mark_rect(stroke="white", strokeWidth=2).encode(
        color=alt.Color("color:N", scale=None), tooltip=[alt.Tooltip("h:Q", title=t["hora"]), alt.Tooltip("txt:N", title=t["porque"])])
    return barras.properties(height=70 * len(filas) + 40)


def mejor_ventana(apta):
    """La racha más larga de horas aptas seguidas."""
    mejor, ini, largo = None, None, 0
    for h, ok in apta.items():
        if ok:
            ini = h if largo == 0 else ini
            largo += 1
            if mejor is None or largo > mejor[1]:
                mejor = (ini, largo)
        else:
            largo = 0
    return mejor


def del_dia(df, dia):
    d = df[df.index.normalize() == pd.Timestamp(dia)]
    return d[(d.index.hour >= HORA_DESDE) & (d.index.hour <= HORA_HASTA)]


st.set_page_config(page_title="Ventana de desecación", page_icon="🌱", layout="wide")
idioma = st.sidebar.radio("Idioma / Language", ["es", "en"], horizontal=True)
t = T[idioma]
ha = st.sidebar.number_input(t["ha"], 1, 5000, 80)
costo = st.sidebar.number_input(t["costo"], 0, 5000, 150, help="Lo escribe el usuario: no hay una cifra pública para Santa Cruz.")
lote = st.sidebar.text_input(t["lote"], "Lote 1")
st.title(t["titulo"])
st.caption(t["sub"])
tab_m, tab_r, tab_e, tab_c = st.tabs([t["manana"], t["repetir"], t["medicion"], t["contexto"]])

with tab_m:
    if st.button(t["actualizar"]):
        try:
            from bajar_datos import bajar_pronostico
            bajar_pronostico()
        except Exception:
            st.warning(t["sin_red"])
    pron, bajado = leer_pronostico()
    # "Mañana" es la fecha de HOY + 1, no la del archivo guardado (C3).
    hoy = datetime.now().date()
    manana = hoy + timedelta(days=1)
    dia_bajado = datetime.strptime(bajado, "%Y-%m-%d %H:%M").date()
    c_all = condiciones(pron)
    c = del_dia(c_all, manana)
    st.subheader(f"{t['manana']}: {manana.strftime('%d/%m/%Y')}")
    st.caption(f"{t['bajado']}: {bajado}")
    if dia_bajado != hoy:
        st.warning(t["viejo"].format(dias=(hoy - dia_bajado).days))
    if c.empty:
        st.error(t["sin_horas"])
        st.stop()
    textos = c.apply(motivo, axis=1)
    filas = [(t["regla"], color_regla(c["apta"]), textos)]
    prob, info = prob_modelo(pron)
    decision = c["apta"]
    if prob is not None:
        p = del_dia(prob, manana)
        col = color_modelo(p, info)
        filas.append((t["modelo"], col, texto_modelo(p)))
        decision = p["p_apta"] >= info["umbral"]
    st.altair_chart(franja(filas, t), width="stretch")
    v = mejor_ventana(decision)
    a, b = st.columns(2)
    if v:
        a.metric(t["mejor"], f"{v[0].hour:02d}:00 – {v[0].hour + v[1]:02d}:00", f"{v[1]} {t['horas']}")
    else:
        a.error(t["sin_ventana"])
    b.metric(t["riesgo"], f"Bs {ha * costo:,.0f}".replace(",", "."), f"{ha} ha × Bs {costo}", delta_color="off")
    st.info(t["aviso"])
    if st.button(t["anotar"]):
        nuevo = not (AQUI / "cuaderno.csv").exists()
        with open(AQUI / "cuaderno.csv", "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if nuevo:
                w.writerow(["anotado", "fecha_aplicacion", "lote", "producto", "hectareas", "costo_ha_bs",
                            "ventana", "horas_aptas", "pronostico_de"])
            w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), manana, lote, "glifosato (desecante de presiembra)", ha, costo,
                        f"{v[0].hour:02d}:00-{v[0].hour + v[1]:02d}:00" if v else "esperar", int(decision.sum()), bajado])
        st.success(t["anotado"])

with tab_r:
    verdad, vispera = historia()
    demo = json.loads((DATOS / "demo.json").read_text()) if (DATOS / "demo.json").exists() else {"gana": ["2026-06-01"], "pierde": []}
    st.caption("Donde más gana el modelo: " + ", ".join(pd.Timestamp(x).strftime("%d/%m") for x in demo["gana"])
               + " · donde más pierde: " + ", ".join(pd.Timestamp(x).strftime("%d/%m") for x in demo["pierde"]))
    dia = st.date_input(t["fecha"], value=pd.Timestamp(demo["gana"][0]), min_value=pd.Timestamp("2026-01-01"),
                        max_value=verdad.index.max().normalize() - pd.Timedelta(days=1), format="DD/MM/YYYY")
    cf, cvd = del_dia(condiciones(vispera), dia), del_dia(condiciones(verdad), dia)
    filas = [(t["regla"], color_regla(cf["apta"]), cf.apply(motivo, axis=1))]
    prob, info = prob_modelo(vispera)
    decision = None
    if prob is not None:
        p = del_dia(prob, dia)
        col = color_modelo(p, info)
        filas.append((t["modelo"], col, texto_modelo(p)))
        decision = p["p_apta"] >= info["umbral"]
    # I6: una hora sin dato de la estación NO es "lluvia": va en gris y no cuenta como falso.
    cvd = cvd.reindex(cf.index)
    sin_dato = cvd[["lluvia_6h", "viento_2m", "delta_t"]].isna().any(axis=1)
    col_paso = color_regla(cvd["apta"].fillna(False).astype(bool))
    col_paso[sin_dato] = GRIS
    txt_paso = cvd.apply(lambda f: t["sin_dato"] if f[["lluvia_6h", "viento_2m", "delta_t"]].isna().any() else motivo(f), axis=1)
    filas.append((t["paso"], col_paso, txt_paso))
    st.altair_chart(franja(filas, t), width="stretch")
    real_no_apta = ~cvd["apta"].fillna(False).astype(bool) & ~sin_dato
    falsos_regla = int((cf["apta"] & real_no_apta).sum())
    a, b = st.columns(2)
    a.metric(f"{t['falsos']} · {t['regla']}", falsos_regla)
    if sin_dato.any():
        st.caption(t["n_sin_dato"].format(n=int(sin_dato.sum())))
    if decision is not None:
        falsos_modelo = int((decision & real_no_apta).sum())
        b.metric(f"{t['falsos']} · {t['modelo']}", falsos_modelo)
    st.caption(f"Aplicar en una de esas horas arriesga la pasada entera: Bs {ha * costo:,.0f}".replace(",", ".") + f" ({ha} ha × Bs {costo}).")

with tab_e:
    r = AQUI / "resultados.md"
    st.markdown(r.read_text(encoding="utf-8") if r.exists() else "Todavía no se corrió `evaluar.py`.")

with tab_c:
    # Contexto de 25 años (NASA POWER + ONI de NOAA). Lo escribe clima_nasa.py; acá solo se lee.
    import re
    cm = AQUI / "clima_nasa.md"
    if not cm.exists():
        st.info(t["sin_nasa"])
    else:
        texto = cm.read_text(encoding="utf-8")
        meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
        mes = meses[(manana.month if "manana" in dir() else datetime.now().month) - 1]
        pct = re.search(rf"^\| {mes} \| ([\d,]+) %", texto, re.M)
        fase = {f: re.search(rf"^\| {f} \| [^|]+ \| ([\d,]+) \|", texto, re.M) for f in ("La Niña", re.escape("El Niño + fuerte (ONI ≥ +0,5)"))}
        oni = re.search(r"ASO 2026: ([+\-][\d,]+)", texto)
        a, b, c = st.columns(3)
        if pct:
            a.metric(t["mes_aptas"].format(mes=mes), f"{pct.group(1)} %", t["mes_txt"], delta_color="off")
        vals = list(fase.values())
        if vals[0]:
            b.metric(t["nina"], vals[0].group(1), t["horas_dia"], delta_color="off")
        if vals[1]:
            c.metric(t["nino"], vals[1].group(1), t["horas_dia"], delta_color="off")
        if oni:
            st.warning(f"ONI ASO 2026 = {oni.group(1)} (NOAA CPC) · El Niño Advisory, 12/11/2026")
        st.caption(t["limite"])
        with st.expander("clima_nasa.md"):
            st.markdown(texto)
