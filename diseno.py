"""Capa visual de la pantalla del productor: reloj del día, clima hora por hora, tarjetas y el contexto NASA.

Solo dibuja. No calcula nada que decida: recibe lo que app.py ya calculó (regla.py / modelo.py) y lo pinta.
Todo es HTML y SVG en línea, sin internet (ni fuentes, ni CDN, ni imágenes de afuera).
"""
import math
import re

import pandas as pd

HOJA, BROTE, LIMA, TIERRA, SOL, LLUVIA, ALERTA = "#0f3d2e", "#2e9e5b", "#9ccc65", "#8d6e4f", "#f2b632", "#3f8fd2", "#d1495b"

TXT = {
    "es": dict(reloj="El reloj de mañana", reloj_sub="Cada gajo es una hora, de 06:00 a 18:00. Verde: se puede aplicar.",
               aplica="aplicá", espera="esperá", sin_ventana="sin hora apta",
               clima="El clima de mañana, hora por hora", clima_sub="Pronóstico guardado (Open-Meteo). Viento a 2 m, como lo usa la regla.",
               prob="prob. de lluvia", kmh="km/h", k_aptas="Horas aptas", k_de="de {n}", k_lluvia="Lluvia del día",
               k_viento="Viento máximo", k_viento_sub="a 2 m · apto de 3 a 12", k_dt="Delta T", k_dt_sub="apto de 2 a 10",
               k_riesgo="En juego si sale mal", k_riesgo_sub="{ha} ha × Bs {costo} (supuesto)",
               nasa="Tu zona en 25 años · NASA POWER", nasa_sub="Porcentaje de horas del día (06-18) que cumplen la regla, mes por mes, 2001-2025.",
               nasa_enso="Horas aptas por día en nov-dic, según el año", nasa_hoy="este mes", nasa_2026="2026 es año de El Niño (ONI {oni})",
               fases={"La Niña": "La Niña", "Neutro": "Neutro", "El Niño": "El Niño", "Niño fuerte": "Niño fuerte"},
               meses=["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"], h_dia="h/día",
               pct_sub="Los % de cada hora los calcula el modelo local: 💧 que no llueva en 6 h · 🌬️ viento de 3 a 12 km/h · 🌡️ Delta T de 2 a 10. La hora sale verde si «apta» llega a {u} %.",
               p_lluvia="Probabilidad de que no llueva en las 6 h siguientes", p_viento="Probabilidad de viento en rango (3-12 km/h)",
               p_dt="Probabilidad de Delta T en rango (2-10)", p_apta="Probabilidad de que la hora sea apta (las tres a la vez)", p_apta_c="apta",
               lluvia_l="Lluvia", nube_l="Nublado", sol_l="Despejado", parcial_l="Parcial"),
    "en": dict(reloj="Tomorrow's clock", reloj_sub="Each slice is one hour, 06:00 to 18:00. Green: OK to spray.",
               aplica="spray", espera="wait", sin_ventana="no suitable hour",
               clima="Tomorrow's weather, hour by hour", clima_sub="Saved forecast (Open-Meteo). Wind at 2 m, as the rule uses it.",
               prob="rain chance", kmh="km/h", k_aptas="Suitable hours", k_de="of {n}", k_lluvia="Rain today",
               k_viento="Max wind", k_viento_sub="at 2 m · OK from 3 to 12", k_dt="Delta T", k_dt_sub="OK from 2 to 10",
               k_riesgo="At stake if it goes wrong", k_riesgo_sub="{ha} ha × Bs {costo} (assumption)",
               nasa="Your area over 25 years · NASA POWER", nasa_sub="Share of daytime hours (06-18) that meet the rule, month by month, 2001-2025.",
               nasa_enso="Suitable hours per day in Nov-Dec, by year type", nasa_hoy="this month", nasa_2026="2026 is an El Niño year (ONI {oni})",
               fases={"La Niña": "La Niña", "Neutro": "Neutral", "El Niño": "El Niño", "Niño fuerte": "Strong El Niño"},
               meses=["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"], h_dia="h/day",
               pct_sub="Each hour's % comes from the local model: 💧 no rain in 6 h · 🌬️ wind 3-12 km/h · 🌡️ Delta T 2-10. The hour turns green when «suitable» reaches {u} %.",
               p_lluvia="Chance of no rain in the next 6 h", p_viento="Chance of wind in range (3-12 km/h)",
               p_dt="Chance of Delta T in range (2-10)", p_apta="Chance the hour is suitable (all three at once)", p_apta_c="suitable",
               lluvia_l="Rain", nube_l="Cloudy", sol_l="Clear", parcial_l="Partly cloudy"),
}

CSS = """<style>
:root {--hoja:#0f3d2e; --brote:#2e9e5b; --lima:#9ccc65; --tierra:#8d6e4f; --sol:#f2b632; --lluvia:#3f8fd2; --alerta:#d1495b;}
[data-testid="stAppViewContainer"] {background:
  radial-gradient(1200px 500px at 10% -10%, #e3f1e6 0%, transparent 60%),
  radial-gradient(900px 400px at 100% 0%, #f4f1e4 0%, transparent 55%), #f6f8f4;}
[data-testid="stSidebar"] {background: linear-gradient(180deg, #0f3d2e 0%, #17553f 100%);}
[data-testid="stSidebar"] * {color: #eef6ef !important;}
[data-testid="stSidebar"] input {color: #1f2a24 !important; background: #f6faf6 !important;}
[data-testid="stSidebar"] [data-baseweb="input"], [data-testid="stSidebar"] [data-baseweb="base-input"] {background: #f6faf6 !important;}
[data-testid="stSidebar"] button {background: #2e9e5b !important; border: 0 !important;}
.cab {position: relative; overflow: hidden; border: 0 !important; border-radius: 22px; padding: 26px 28px 22px 28px !important;
      background: linear-gradient(120deg, #0f3d2e 0%, #1e6b4a 55%, #2e9e5b 100%); color: #fff; margin-bottom: 14px !important;
      box-shadow: 0 14px 40px -18px rgba(15,61,46,.55); animation: entra .6s ease both;}
.cab h1 {color: #fff !important; font-size: 2.15rem !important; letter-spacing: -.01em;}
.cab .pre {color: #d7eedd !important; font-size: 1.1rem !important;}
.cab .chip {background: rgba(255,255,255,.14) !important; color: #fff !important; border: 1px solid rgba(255,255,255,.28) !important;
            backdrop-filter: blur(4px);}
.cab .chip.off {background: rgba(242,182,50,.22) !important; border-color: rgba(242,182,50,.55) !important;}
.cab .surcos {position: absolute; right: -10px; bottom: -6px; width: 380px; height: 120px; opacity: .22; pointer-events: none;}
.cab .solcab {position: absolute; right: 36px; top: -26px; width: 92px; height: 92px; opacity: .9; animation: gira 40s linear infinite;}
.cab > div {position: relative; z-index: 1;}
.tarjeta {position: relative; overflow: hidden; border-radius: 22px !important; padding: 24px 28px !important;
          box-shadow: 0 16px 38px -20px rgba(15,61,46,.6); animation: entra .7s .1s ease both;}
.tarjeta::after {content: ""; position: absolute; inset: 0; background: linear-gradient(110deg, transparent 30%, rgba(255,255,255,.16) 50%, transparent 70%);
                 transform: translateX(-100%); animation: brillo 3.5s 1s ease-in-out infinite;}
.t-ok {background: linear-gradient(120deg, #1f7a46, #2e9e5b 60%, #5cb85c) !important;}
.t-no {background: linear-gradient(120deg, #8f2433, #b8394a 60%, #d1495b) !important;}
.t-gris {background: linear-gradient(120deg, #3f4a44, #5f6b64) !important;}
.tarjeta .que {font-size: 42px !important; letter-spacing: -.01em;}
.panel {background: rgba(255,255,255,.86); border: 1px solid #dce8df; border-radius: 20px; padding: 18px 20px; margin: 8px 0 14px 0;
        box-shadow: 0 10px 30px -22px rgba(15,61,46,.45); animation: entra .7s ease both;}
.panel h3 {font-size: 18px !important; margin: 0 0 2px 0 !important; padding: 0 !important; color: #0f3d2e;}
.panel .s {font-size: 14px; color: #5b6a61; margin-bottom: 8px;}
.dos {display: grid; grid-template-columns: minmax(300px, 1.15fr) 1fr; gap: 14px; align-items: stretch;}
@media (max-width: 860px) {.dos {grid-template-columns: 1fr;}}
.reloj svg {width: 100%; height: auto; display: block;}
.gajo {transform-box: view-box; transform-origin: 200px 210px; animation: gajo .55s cubic-bezier(.2,.8,.2,1.2) both;}
.gajo:hover {filter: brightness(1.12); cursor: help;}
.mano {transform-box: view-box; transform-origin: 200px 210px; animation: mano 1.6s .5s cubic-bezier(.3,.9,.3,1) both;}
.kpis {display: grid; grid-template-columns: 1fr 1fr; gap: 10px; height: 100%;}
.kpi {border-radius: 16px; padding: 14px 16px; background: #fff; border: 1px solid #e1ebe4; position: relative; overflow: hidden;
      animation: entra .6s ease both;}
.kpi .i {position: absolute; right: 10px; top: 10px; width: 34px; height: 34px; opacity: .9;}
.kpi .l {font-size: 13.5px; color: #5b6a61; font-weight: 600; text-transform: uppercase; letter-spacing: .03em;}
.kpi .v {font-size: 32px; font-weight: 800; color: #0f3d2e; line-height: 1.1; margin-top: 4px;}
.kpi .v small {font-size: 15px; font-weight: 600; color: #5b6a61;}
.kpi .u {font-size: 13px; color: #6b766f;}
.kpi.verde {background: linear-gradient(140deg, #eef8f0, #fff);} .kpi.rojo {background: linear-gradient(140deg, #fdf0f1, #fff);}
.kpi.sol {background: linear-gradient(140deg, #fff7e2, #fff);}
.barra {height: 6px; border-radius: 9px; background: #e6eee8; margin-top: 8px; overflow: hidden;}
.barra i {display: block; height: 100%; border-radius: 9px; background: linear-gradient(90deg, #2e9e5b, #9ccc65); animation: llena 1.2s .3s ease both;}
.horas {display: flex; gap: 8px; overflow-x: auto; padding: 4px 2px 10px 2px; scroll-snap-type: x mandatory;}
.hc {flex: 0 0 108px; scroll-snap-align: start; border-radius: 16px; padding: 10px 6px 9px 6px; text-align: center; background: #fff;
     border: 1px solid #e1ebe4; border-top: 6px solid #9aa0a6; animation: sube .5s ease both; transition: transform .2s;}
.hc:hover {transform: translateY(-4px); box-shadow: 0 10px 20px -12px rgba(15,61,46,.5);}
.hc.ok {border-top-color: #2e9e5b; background: linear-gradient(180deg, #effaf2, #fff 60%);}
.hc.duda {border-top-color: #e3b23c; background: linear-gradient(180deg, #fff8e6, #fff 60%);}
.hc.no {border-top-color: #d1495b;}
.hc .h {font-weight: 800; font-size: 16px; color: #0f3d2e;}
.hc .ic {width: 46px; height: 46px; margin: 2px auto;}
.hc .r {font-size: 12.5px; color: #2f6fa8; font-weight: 700;}
.hc .w {font-size: 12.5px; color: #3a463f; display: flex; align-items: center; justify-content: center; gap: 3px; margin-top: 3px;}
.hc .w svg {width: 16px; height: 16px;}
.hc .d {font-size: 12px; color: #6b766f; margin-top: 2px;}
.hc .w.malo, .hc .d.malo {color: #b8394a; font-weight: 700;}
.chica {border-radius: 18px !important; padding: 14px 18px !important; background: linear-gradient(120deg, #fff, #f3f8f4) !important;
         border: 1px solid #dce8df !important; border-left: 6px solid #9ccc65 !important; animation: entra .6s ease both;}
.pcts {margin-top: 6px; border-top: 1px dashed #dce8df; padding-top: 6px;}
.pb {display: flex; align-items: center; gap: 3px; font-size: 11.5px; margin: 2px 0;}
.pb span {width: 16px;} .pb b {flex: 1; height: 7px; border-radius: 6px; background: #edf1ee; overflow: hidden;}
.pb b i {display: block; height: 100%; border-radius: 6px; animation: llena 1s .4s ease both;}
.pb em {font-style: normal; font-weight: 700; color: #3a463f; width: 22px; text-align: right;}
.pa {margin-top: 5px; font-size: 12.5px; font-weight: 800; color: #0f3d2e; background: #eef5f0; border-radius: 8px; padding: 2px 0;}
.hc.ok .pa {background: #2e9e5b; color: #fff;} .hc.duda .pa {background: #e3b23c; color: #3a2a00;}
.nasa svg {width: 100%; height: auto; display: block;}
.barm {transform-box: fill-box; transform-origin: bottom; animation: crece .8s cubic-bezier(.2,.8,.2,1) both;}
.bare {transform-box: fill-box; transform-origin: left; animation: crecex .9s cubic-bezier(.2,.8,.2,1) both;}
.tag {display: inline-block; font-size: 13px; font-weight: 700; padding: 3px 10px; border-radius: 999px; background: #fff3d6; color: #7a5600;
      border: 1px solid #f2d48a; margin: 2px 0 6px 0;}
.gota {animation: gota 1.4s linear infinite;} .gota.b {animation-delay: .45s;} .gota.c {animation-delay: .9s;}
.sopla {animation: sopla 2.4s ease-in-out infinite; transform-box: fill-box; transform-origin: center;}
.rayos {transform-box: fill-box; transform-origin: center; animation: gira 18s linear infinite;}
.nube {animation: flota 5s ease-in-out infinite;}
@keyframes entra {from {opacity: 0; transform: translateY(10px);} to {opacity: 1; transform: none;}}
@keyframes sube {from {opacity: 0; transform: translateY(14px) scale(.96);} to {opacity: 1; transform: none;}}
@keyframes gajo {from {opacity: 0; transform: scale(.82);} to {opacity: 1; transform: scale(1);}}
@keyframes mano {from {transform: rotate(0deg);} to {transform: rotate(var(--r));}}
@keyframes brillo {0% {transform: translateX(-100%);} 45%, 100% {transform: translateX(100%);}}
@keyframes llena {from {width: 0;}}
@keyframes crece {from {transform: scaleY(0);} to {transform: scaleY(1);}}
@keyframes crecex {from {transform: scaleX(0);} to {transform: scaleX(1);}}
@keyframes gota {0% {transform: translateY(-3px); opacity: 0;} 30% {opacity: 1;} 100% {transform: translateY(9px); opacity: 0;}}
@keyframes sopla {0%, 100% {transform: translateX(-1.5px);} 50% {transform: translateX(2px);}}
@keyframes gira {to {transform: rotate(360deg);}}
@keyframes flota {0%, 100% {transform: translateX(0);} 50% {transform: translateX(2px);}}
@media (prefers-reduced-motion: reduce) {*, *::after {animation: none !important;}}
</style>"""


def _una_linea(s):
    """st.markdown toma 4 espacios al inicio de línea como bloque de código: todo va en una sola línea."""
    return re.sub(r"\s*\n\s*", " ", s).strip()


def _coma(x, idioma, dec=1):
    s = f"{x:.{dec}f}"
    return s.replace(".", ",") if idioma == "es" else s


# ---------- íconos (SVG, viewBox 0 0 48 48) ----------

def icono(tipo):
    sol = ('<g class="rayos" stroke="#f2b632" stroke-width="3" stroke-linecap="round">'
           + "".join(f'<line x1="{24 + 15 * math.cos(math.radians(a)):.1f}" y1="{24 + 15 * math.sin(math.radians(a)):.1f}" '
                     f'x2="{24 + 20 * math.cos(math.radians(a)):.1f}" y2="{24 + 20 * math.sin(math.radians(a)):.1f}"/>'
                     for a in range(0, 360, 45)) + '</g><circle cx="24" cy="24" r="9.5" fill="#f2b632"/>')
    nube = '<path class="nube" d="M14 34h21a8 8 0 0 0 0-16 11 11 0 0 0-21 3 6.5 6.5 0 0 0 0 13z" fill="{f}"/>'
    if tipo == "sol":
        cuerpo = sol
    elif tipo == "parcial":
        cuerpo = ('<g transform="translate(-6 -7) scale(.85)">' + sol + '</g>' + nube.format(f="#e9eef2"))
    elif tipo == "nube":
        cuerpo = nube.format(f="#c9d3da")
    else:   # lluvia
        cuerpo = (nube.replace("M14 34", "M14 28").format(f="#9fb2c1")
                  + "".join(f'<line class="gota {k}" x1="{x}" y1="33" x2="{x - 2}" y2="39" stroke="#3f8fd2" stroke-width="3" stroke-linecap="round"/>'
                            for x, k in ((17, ""), (25, "b"), (33, "c"))))
    return f'<svg viewBox="0 0 48 48" aria-hidden="true">{cuerpo}</svg>'


def flecha(direccion):
    """El viento VA hacia donde apunta la flecha (la dirección meteorológica es de dónde viene)."""
    g = (direccion + 180) % 360
    return (f'<svg viewBox="0 0 16 16" aria-hidden="true"><g transform="rotate({g:.0f} 8 8)">'
            f'<path class="sopla" d="M8 1.5 L12 8 H9.3 V14.5 H6.7 V8 H4 Z" fill="#2e9e5b"/></g></svg>')


ICONO_KPI = {
    "hoja": '<svg viewBox="0 0 48 48" class="i"><path d="M8 40C8 20 22 8 42 8c0 20-12 34-32 32" fill="#9ccc65"/>'
            '<path d="M10 38C18 28 26 21 36 14" stroke="#2e9e5b" stroke-width="3" fill="none" stroke-linecap="round"/></svg>',
    "gota": '<svg viewBox="0 0 48 48" class="i"><path d="M24 6C18 16 12 23 12 30a12 12 0 0 0 24 0c0-7-6-14-12-24z" fill="#3f8fd2"/></svg>',
    "viento": '<svg viewBox="0 0 48 48" class="i" fill="none" stroke="#2e9e5b" stroke-width="3.5" stroke-linecap="round">'
              '<path class="sopla" d="M6 18h24a6 6 0 1 0-6-6"/><path class="sopla" d="M6 28h32a6 6 0 1 1-6 6"/><path d="M6 23h16"/></svg>',
    "termo": '<svg viewBox="0 0 48 48" class="i"><rect x="19" y="6" width="10" height="26" rx="5" fill="#f4e6d6"/>'
             '<circle cx="24" cy="36" r="8" fill="#e07a3c"/><rect x="22" y="16" width="4" height="20" fill="#e07a3c"/></svg>',
    "bs": '<svg viewBox="0 0 48 48" class="i"><circle cx="24" cy="24" r="17" fill="#f2b632"/>'
          '<text x="24" y="30" text-anchor="middle" font-size="15" font-weight="800" fill="#6b4e00">Bs</text></svg>',
}


def tipo_cielo(lluvia_mm, nubes):
    if lluvia_mm >= 0.2:
        return "lluvia"
    if nubes >= 70:
        return "nube"
    if nubes >= 30:
        return "parcial"
    return "sol"


# ---------- cabecera ----------

def cabecera(titulo, sub, chips_html):
    surcos = ('<svg class="surcos" viewBox="0 0 380 120" aria-hidden="true">'
              + "".join(f'<path d="M{-40 + i * 46} 120 Q{150 + i * 10} {40 - i * 2} {380} {30 + i * 12}" stroke="#ffffff" '
                        f'stroke-width="3" fill="none"/>' for i in range(8)) + '</svg>')
    sol = ('<svg class="solcab" viewBox="0 0 48 48" aria-hidden="true"><g stroke="#f2b632" stroke-width="2.4" stroke-linecap="round">'
           + "".join(f'<line x1="{24 + 14 * math.cos(math.radians(a)):.1f}" y1="{24 + 14 * math.sin(math.radians(a)):.1f}" '
                     f'x2="{24 + 21 * math.cos(math.radians(a)):.1f}" y2="{24 + 21 * math.sin(math.radians(a)):.1f}"/>'
                     for a in range(0, 360, 30)) + '</g><circle cx="24" cy="24" r="10" fill="#f2b632"/></svg>')
    return _una_linea(f'<div class="cab">{surcos}{sol}<div><h1>🌱 {titulo}</h1><div class="pre">{sub}</div></div>'
                      f'<div class="chips">{chips_html}</div></div>')


# ---------- el reloj del día ----------

def reloj(colores, ventana, idioma, textos=None):
    """colores: serie de colores por hora (06..18) ya decidida por app.py. ventana: (inicio, largo) o None."""
    tx = TXT[idioma]
    cx, cy, r, ancho = 200, 210, 150, 40
    horas = list(colores.index)
    n = len(horas)
    paso = 180 / n

    def punto(ang, rad):
        a = math.radians(ang)
        return cx + rad * math.cos(a), cy - rad * math.sin(a)

    gajos, etiquetas = [], []
    for i, (h, col) in enumerate(colores.items()):
        a0, a1 = 180 - i * paso - 0.8, 180 - (i + 1) * paso + 0.8
        x0, y0 = punto(a0, r)
        x1, y1 = punto(a1, r)
        tip = (textos.iloc[i] if textos is not None else "")
        gajos.append(f'<path class="gajo" style="animation-delay:{0.04 * i:.2f}s" d="M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {x1:.1f} {y1:.1f}" '
                     f'stroke="{col}" stroke-width="{ancho}" fill="none"><title>{h.hour:02d}:00 · {tip}</title></path>')
        if i % 2 == 0 or i == n - 1:
            lx, ly = punto(180 - (i + 0.5) * paso, r + ancho / 2 + 16)
            etiquetas.append(f'<text x="{lx:.1f}" y="{ly + 5:.1f}" text-anchor="middle" font-size="14" font-weight="700" fill="#3a463f">{h.hour:02d}</text>')
    # marcas finas del reloj (cada hora)
    marcas = "".join(
        f'<line x1="{punto(180 - k * paso, r - ancho / 2 - 4)[0]:.1f}" y1="{punto(180 - k * paso, r - ancho / 2 - 4)[1]:.1f}" '
        f'x2="{punto(180 - k * paso, r - ancho / 2 - 12)[0]:.1f}" y2="{punto(180 - k * paso, r - ancho / 2 - 12)[1]:.1f}" '
        f'stroke="#b9c8be" stroke-width="2"/>' for k in range(n + 1))
    if ventana:
        ini, largo = ventana
        k = horas.index(ini) + largo / 2
        giro = k * paso
        centro = f"{ini.hour:02d}–{ini.hour + largo:02d}"
        sub = tx["aplica"]
        col_c = "#1f7a46"
        mano = (f'<g class="mano" style="--r:{giro:.1f}deg"><line x1="{cx}" y1="{cy}" x2="{cx - (r - ancho / 2 - 18)}" y2="{cy}" '
                f'stroke="#0f3d2e" stroke-width="5" stroke-linecap="round"/>'
                f'<circle cx="{cx - (r - ancho / 2 - 18)}" cy="{cy}" r="11" fill="#f2b632" stroke="#fff" stroke-width="3"/></g>')
    else:
        centro, sub, col_c, mano = "—", tx["espera"], "#b8394a", ""
    arco_fondo = (f'<path d="M{cx - r} {cy} A{r} {r} 0 0 1 {cx + r} {cy}" stroke="#eef3ef" stroke-width="{ancho + 10}" fill="none" '
                  f'stroke-linecap="round"/>')
    svg = (f'<svg viewBox="0 0 400 250" role="img" aria-label="{tx["reloj"]}">{arco_fondo}{"".join(gajos)}{marcas}{"".join(etiquetas)}'
           f'{mano}<circle cx="{cx}" cy="{cy}" r="9" fill="#0f3d2e"/>'
           f'<text x="{cx}" y="{cy - 58}" text-anchor="middle" font-size="40" font-weight="800" fill="{col_c}">{centro}</text>'
           f'<text x="{cx}" y="{cy - 30}" text-anchor="middle" font-size="16" font-weight="700" fill="#5b6a61" letter-spacing="2">{sub.upper()}</text>'
           f'</svg>')
    return _una_linea(f'<div class="panel reloj"><h3>🕒 {tx["reloj"]}</h3><div class="s">{tx["reloj_sub"]}</div>{svg}</div>')


# ---------- tarjetas de números ----------

def kpis(c, aptas, pron_dia, total_bs, ha, costo, idioma):
    tx = TXT[idioma]
    n = len(c)
    lluvia = float(pron_dia["precipitation"].sum()) if "precipitation" in pron_dia else 0.0
    vmax = float(c["viento_2m"].max())
    dt_min, dt_max = float(c["delta_t"].min()), float(c["delta_t"].max())
    pct = 100 * aptas / n if n else 0
    tarjetas = [
        ("verde" if aptas else "rojo", "hoja", tx["k_aptas"], f'{aptas} <small>{tx["k_de"].format(n=n)}</small>',
         f'<div class="barra"><i style="width:{pct:.0f}%"></i></div>'),
        ("", "gota", tx["k_lluvia"], f'{_coma(lluvia, idioma)} <small>mm</small>', ""),
        ("rojo" if vmax > 12 else "", "viento", tx["k_viento"], f'{_coma(vmax, idioma, 0)} <small>{tx["kmh"]}</small>',
         f'<div class="u">{tx["k_viento_sub"]}</div>'),
        ("", "termo", tx["k_dt"], f'{_coma(dt_min, idioma)}–{_coma(dt_max, idioma)}', f'<div class="u">{tx["k_dt_sub"]}</div>'),
    ]
    html = "".join(f'<div class="kpi {cl}" style="animation-delay:{0.08 * i:.2f}s">{ICONO_KPI[ic]}<div class="l">{l}</div>'
                   f'<div class="v">{v}</div>{extra}</div>' for i, (cl, ic, l, v, extra) in enumerate(tarjetas))
    html += (f'<div class="kpi sol" style="grid-column:1/-1;animation-delay:.35s">{ICONO_KPI["bs"]}<div class="l">{tx["k_riesgo"]}</div>'
             f'<div class="v">Bs {total_bs}</div><div class="u">{tx["k_riesgo_sub"].format(ha=ha, costo=costo)}</div></div>')
    return _una_linea(f'<div class="kpis">{html}</div>')


def panel_doble(izq, der):
    return _una_linea(f'<div class="dos">{izq}<div>{der}</div></div>')


# ---------- el clima hora por hora ----------

def tira_clima(c, pron_dia, clases, idioma, prob=None, umbral=None):
    """clases: serie 'ok' / 'duda' / 'no' por hora (lo que ya decidió app.py)."""
    tx = TXT[idioma]
    nombres = {"lluvia": tx["lluvia_l"], "nube": tx["nube_l"], "sol": tx["sol_l"], "parcial": tx["parcial_l"]}
    tarjetas = []
    for i, h in enumerate(c.index):
        f = c.loc[h]
        p = pron_dia.loc[h] if h in pron_dia.index else None
        lluvia = float(p["precipitation"]) if p is not None else 0.0
        nubes = float(p["cloud_cover"]) if p is not None and "cloud_cover" in p else 0.0
        pp = p["precipitation_probability"] if p is not None and "precipitation_probability" in p else None
        dire = float(p["wind_direction_10m"]) if p is not None and "wind_direction_10m" in p else 0.0
        cielo = tipo_cielo(lluvia, nubes)
        prob_txt = f'🌧️ {int(pp)} %' if pp is not None and not pd.isna(pp) else "&nbsp;"
        tarjetas.append(
            f'<div class="hc {clases.loc[h]}" style="animation-delay:{0.035 * i:.2f}s" title="{nombres[cielo]}">'
            f'<div class="h">{h.hour:02d}</div><div class="ic">{icono(cielo)}</div>'
            f'<div class="r" title="{tx["prob"]}">{prob_txt}</div>'
            f'<div class="w{"" if f["ok_viento"] else " malo"}">{flecha(dire)}{_coma(float(f["viento_2m"]), idioma, 0)} {tx["kmh"]}</div>'
            f'<div class="d{"" if f["ok_delta_t"] else " malo"}">ΔT {_coma(float(f["delta_t"]), idioma)}</div>'
            f'<div class="d">☔ {_coma(float(f["lluvia_6h"]), idioma)} mm/6 h</div>'
            + (_porcentajes(prob.loc[h], tx) if prob is not None and h in prob.index else "") + '</div>')
    explica = tx["pct_sub"].format(u=_coma(100 * umbral, idioma)) if prob is not None and umbral is not None else ""
    return _una_linea(f'<div class="panel"><h3>🌦️ {tx["clima"]}</h3><div class="s">{tx["clima_sub"]} {explica}</div>'
                      f'<div class="horas">{"".join(tarjetas)}</div></div>')


def _porcentajes(fila, tx):
    """Lo que calculó el modelo para esa hora: la probabilidad de cada condición y la de que la hora sea apta."""
    def barra(ic, nombre, v):
        pc = round(100 * float(v))
        col = "#2e9e5b" if pc >= 70 else ("#e3b23c" if pc >= 40 else "#d1495b")
        return (f'<div class="pb" title="{nombre}: {pc} %"><span>{ic}</span><b><i style="width:{pc}%;background:{col}"></i></b>'
                f'<em>{pc}</em></div>')
    pa = round(100 * float(fila["p_apta"]))
    return ('<div class="pcts">' + barra("💧", tx["p_lluvia"], fila["ok_lluvia"]) + barra("🌬️", tx["p_viento"], fila["ok_viento"])
            + barra("🌡️", tx["p_dt"], fila["ok_delta_t"]) + f'<div class="pa" title="{tx["p_apta"]}">{tx["p_apta_c"]} {pa} %</div></div>')


# ---------- el contexto NASA POWER (lo escribe clima_nasa.py; acá solo se lee y se dibuja) ----------

def leer_nasa(texto):
    abrev = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    meses = []
    for m in abrev:
        x = re.search(rf"^\| {m} \| ([\d,]+) %", texto, re.M)
        meses.append(float(x.group(1).replace(",", ".")) if x else None)
    fases = []
    for f in ("La Niña", "Neutro", "El Niño", "Niño fuerte"):
        x = re.search(rf"^\| {re.escape(f)} \| [^|]+ \| ([\d,]+) \|", texto, re.M)
        if x:
            fases.append((f, float(x.group(1).replace(",", "."))))
    oni = re.search(r"ASO 2026: ([+\-][\d,]+)", texto)
    return meses, fases, (oni.group(1) if oni else None)


def nasa(texto, mes_idx, idioma, limite):
    tx = TXT[idioma]
    meses, fases, oni = leer_nasa(texto)
    if not any(v is not None for v in meses):
        return ""
    # Barras por mes
    W, H, base, top = 520, 200, 168, 22
    vmax = max(v for v in meses if v is not None)
    ancho = (W - 40) / 12
    barras = []
    for i, v in enumerate(meses):
        if v is None:
            continue
        alto = (base - top) * v / vmax
        x = 20 + i * ancho + 6
        hoy = i == mes_idx
        col = "url(#gv)" if not hoy else "url(#gs)"
        barras.append(f'<rect class="barm" style="animation-delay:{0.05 * i:.2f}s" x="{x:.1f}" y="{base - alto:.1f}" width="{ancho - 12:.1f}" '
                      f'height="{alto:.1f}" rx="6" fill="{col}"><title>{_coma(v, idioma)} %</title></rect>')
        barras.append(f'<text x="{x + (ancho - 12) / 2:.1f}" y="{base - alto - 6:.1f}" text-anchor="middle" font-size="12" '
                      f'font-weight="{800 if hoy else 600}" fill="{"#7a5600" if hoy else "#3a463f"}">{_coma(v, idioma, 0)}</text>')
        barras.append(f'<text x="{x + (ancho - 12) / 2:.1f}" y="{base + 18}" text-anchor="middle" font-size="13" '
                      f'font-weight="{800 if hoy else 500}" fill="{"#7a5600" if hoy else "#5b6a61"}">{tx["meses"][i]}</text>')
        if hoy:
            barras.append(f'<text x="{x + (ancho - 12) / 2:.1f}" y="{base + 34}" text-anchor="middle" font-size="11" font-weight="700" '
                          f'fill="#7a5600">{tx["nasa_hoy"]}</text>')
    defs = ('<defs><linearGradient id="gv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9ccc65"/><stop offset="1" stop-color="#2e9e5b"/></linearGradient>'
            '<linearGradient id="gs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd36b"/><stop offset="1" stop-color="#e3a21a"/></linearGradient></defs>')
    svg_m = f'<svg viewBox="0 0 {W} {H + 10}" role="img" aria-label="{tx["nasa"]}">{defs}<line x1="16" y1="{base}" x2="{W - 16}" y2="{base}" stroke="#d6e2d9"/>{"".join(barras)}</svg>'
    # Barras por tipo de año
    svg_e = ""
    if fases:
        fmax = max(v for _, v in fases)
        filas = []
        for i, (f, v) in enumerate(fases):
            y = 14 + i * 38
            w = 300 * v / fmax
            col = "#2e9e5b" if f == "La Niña" else ("#8fb59b" if f == "Neutro" else ("#e3a21a" if f == "El Niño" else "#d1495b"))
            filas.append(f'<text x="0" y="{y + 17}" font-size="14" font-weight="600" fill="#3a463f">{tx["fases"][f]}</text>'
                         f'<rect class="bare" style="animation-delay:{0.1 * i:.2f}s" x="120" y="{y}" width="{w:.1f}" height="24" rx="8" fill="{col}"/>'
                         f'<text x="{120 + w + 8:.1f}" y="{y + 17}" font-size="14" font-weight="800" fill="#0f3d2e">{_coma(v, idioma)} {tx["h_dia"]}</text>')
        svg_e = f'<svg viewBox="0 0 520 {14 + 38 * len(fases)}" role="img" aria-label="{tx["nasa_enso"]}">{"".join(filas)}</svg>'
    tag = f'<span class="tag">☀️ {tx["nasa_2026"].format(oni=oni)}</span>' if oni else ""
    return _una_linea(
        f'<div class="panel nasa"><h3>🛰️ {tx["nasa"]}</h3><div class="s">{tx["nasa_sub"]}</div>'
        f'<div class="dos" style="grid-template-columns:1.2fr 1fr"><div>{svg_m}</div>'
        f'<div><div class="s" style="font-weight:700;color:#0f3d2e;margin-top:4px">{tx["nasa_enso"]}</div>{tag}{svg_e}</div></div>'
        f'<div class="s" style="margin-top:6px">{limite}</div></div>')
