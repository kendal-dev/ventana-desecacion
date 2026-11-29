"""Capa visual de la pantalla: reloj del día, clima hora por hora, tarjetas, el contexto NASA y los íconos.

Solo dibuja. No calcula nada que decida: recibe lo que app.py ya calculó (regla.py / modelo.py) y lo pinta.
Todo es HTML y SVG en línea, sin internet (ni fuentes, ni CDN, ni imágenes de afuera). Íconos de línea propios
(trazo de 2 px, estilo Lucide), sin emojis.
"""
import math
import re

import pandas as pd

# Paleta «campo de noche»: fondo verde bosque, tarjetas en verde petróleo, acentos lima, sol y lluvia.
FONDO, PANEL, PANEL2, BORDE = "#0b1f17", "#112c22", "#163a2c", "#24503e"
TEXTO, SUAVE, TENUE = "#eaf5ee", "#a9c4b4", "#6f8f7e"
LIMA, BROTE, SOL, LLUVIA, ALERTA = "#a7e06f", "#47c47a", "#f5c04a", "#5aa9f0", "#ef6b7b"
# Los colores de decisión de app.py (VERDE/AMARILLO/ROJO/GRIS) en su versión para fondo oscuro.
VIVO = {"#2e9e5b": "#47c47a", "#e3b23c": "#f5c04a", "#d1495b": "#ef6b7b", "#9aa0a6": "#5d7268"}


def vivo(col):
    return VIVO.get(col, col)


TXT = {
    "es": dict(reloj="El reloj del día", reloj_sub="Una porción por hora, de 06:00 a 18:00. La aguja marca la mejor ventana.",
               aplica="aplicá", espera="esperá", horas_aptas="horas aptas",
               clima="Clima hora por hora", clima_sub="Pronóstico guardado (Open-Meteo). Viento a 2 m, como lo usa la regla.",
               prob="Probabilidad de lluvia del pronóstico", kmh="km/h", k_aptas="Horas aptas", k_de="de {n}", k_lluvia="Lluvia del día",
               k_viento="Viento máximo", k_viento_sub="a 2 m · apto de 3 a 12", k_dt="Delta T", k_dt_sub="apto de 2 a 10",
               k_riesgo="En juego si sale mal", k_riesgo_sub="{ha} ha × Bs {costo} (supuesto)",
               nasa="Tu zona en 25 años", nasa_fuente="NASA POWER · 2001-2025",
               nasa_sub="Porcentaje de horas del día (06-18) que cumplen la regla, mes por mes.",
               nasa_enso="Horas aptas por día en nov-dic, según el año", nasa_hoy="este mes", nasa_2026="2026 es año de El Niño · ONI {oni}",
               fases={"La Niña": "La Niña", "Neutro": "Neutro", "El Niño": "El Niño", "Niño fuerte": "Niño fuerte"},
               meses=["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"], h_dia="h/día",
               pct_sub="Los porcentajes los calcula el modelo local: que no llueva en 6 h · viento de 3 a 12 km/h · Delta T de 2 a 10. "
                       "La hora sale verde si «apta» llega a {u} %.",
               p_lluvia="Probabilidad de que no llueva en las 6 h siguientes", p_viento="Probabilidad de viento en rango (3-12 km/h)",
               p_dt="Probabilidad de Delta T en rango (2-10)", p_apta="Probabilidad de que la hora sea apta (las tres a la vez)",
               p_apta_c="apta", lluvia6="mm en 6 h",
               lluvia_l="Lluvia", nube_l="Nublado", sol_l="Despejado", parcial_l="Parcial",
               ley_ok="Apta", ley_duda="Apta justa", ley_no="No apta", ejemplo="Día real de 2026 · {dia}"),
    "en": dict(reloj="The day's clock", reloj_sub="One slice per hour, 06:00 to 18:00. The hand points at the best window.",
               aplica="spray", espera="wait", horas_aptas="suitable hours",
               clima="Weather hour by hour", clima_sub="Saved forecast (Open-Meteo). Wind at 2 m, as the rule uses it.",
               prob="Forecast rain chance", kmh="km/h", k_aptas="Suitable hours", k_de="of {n}", k_lluvia="Rain today",
               k_viento="Max wind", k_viento_sub="at 2 m · OK from 3 to 12", k_dt="Delta T", k_dt_sub="OK from 2 to 10",
               k_riesgo="At stake if it goes wrong", k_riesgo_sub="{ha} ha × Bs {costo} (assumption)",
               nasa="Your area over 25 years", nasa_fuente="NASA POWER · 2001-2025",
               nasa_sub="Share of daytime hours (06-18) that meet the rule, month by month.",
               nasa_enso="Suitable hours per day in Nov-Dec, by year type", nasa_hoy="this month", nasa_2026="2026 is an El Niño year · ONI {oni}",
               fases={"La Niña": "La Niña", "Neutro": "Neutral", "El Niño": "El Niño", "Niño fuerte": "Strong El Niño"},
               meses=["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"], h_dia="h/day",
               pct_sub="The percentages come from the local model: no rain in 6 h · wind 3-12 km/h · Delta T 2-10. "
                       "The hour turns green when «suitable» reaches {u} %.",
               p_lluvia="Chance of no rain in the next 6 h", p_viento="Chance of wind in range (3-12 km/h)",
               p_dt="Chance of Delta T in range (2-10)", p_apta="Chance the hour is suitable (all three at once)",
               p_apta_c="suitable", lluvia6="mm in 6 h",
               lluvia_l="Rain", nube_l="Cloudy", sol_l="Clear", parcial_l="Partly cloudy",
               ley_ok="Suitable", ley_duda="Borderline", ley_no="Not suitable", ejemplo="Real 2026 day · {dia}"),
}

# ---------- íconos de línea (viewBox 24, trazo currentColor) ----------
_I = {
    "brote": '<path d="M7 20h10"/><path d="M10 20c5.5-2.5.8-6.4 3-10"/><path d="M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 2.8-.5 4.4 0 5.5.8z"/><path d="M14.1 6a7 7 0 0 0-1.1 4c1.9-.1 3.3-.6 4.3-1.4 1-1 1.6-2.3 1.7-4.6-2.7.1-4 1-4.9 2z"/>',
    "reloj": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "gota": '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5C6 11.1 5 13 5 15a7 7 0 0 0 7 7z"/>',
    "viento": '<path d="M17.7 7.7a2.5 2.5 0 1 1 1.8 4.3H2"/><path d="M9.6 4.6A2 2 0 1 1 11 8H2"/><path d="M12.6 19.4A2 2 0 1 0 14 16H2"/>',
    "termo": '<path d="M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
    "nubesol": '<path d="M12 2v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="M20 12h2"/><path d="m19.07 4.93-1.41 1.41"/><path d="M15.947 12.65a4 4 0 0 0-5.925-4.128"/><path d="M13 22H7a5 5 0 1 1 4.9-6H13a3 3 0 0 1 0 6Z"/>',
    "satelite": '<path d="M13 7 9 3 5 7l4 4"/><path d="m17 11 4 4-4 4-4-4"/><path d="m8 12 4 4 6-6-4-4Z"/><path d="m16 8 3-3"/><path d="M9 21a6 6 0 0 0-6-6"/>',
    "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "sinred": '<path d="M12 20h.01"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/><path d="M5 12.859a10 10 0 0 1 5.17-2.69"/><path d="M19 12.859a10 10 0 0 0-2.007-1.523"/><path d="M2 8.82a15 15 0 0 1 4.177-2.643"/><path d="M22 8.82a15 15 0 0 0-11.288-3.764"/><path d="m2 2 20 20"/>',
    "monedas": '<circle cx="8" cy="8" r="6"/><path d="M18.09 10.37A6 6 0 1 1 10.34 18"/><path d="M7 6h1v4"/><path d="m16.71 13.88.7.71-2.82 2.82"/>',
    "lluvia": '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M16 14v6"/><path d="M8 14v6"/><path d="M12 16v6"/>',
    "calendario": '<rect width="18" height="18" x="3" y="4" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>',
    "ok": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="M22 4 12 14.01l-3-3"/>',
    "mic": '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
    "barras": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
}


def ic(nombre, tam=18, clase="", color="currentColor"):
    return (f'<svg class="ico {clase}" width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_I[nombre]}</svg>')


def insignia(nombre, color=LIMA):
    """Ícono dentro de un cuadrado redondeado con brillo, como los de un tablero."""
    return f'<span class="ins" style="--c:{color}">{ic(nombre, 18)}</span>'


CSS = """<style>
:root {--fondo:#0b1f17; --panel:#112c22; --panel2:#163a2c; --borde:#24503e; --texto:#eaf5ee; --suave:#a9c4b4; --tenue:#6f8f7e;
       --lima:#a7e06f; --brote:#47c47a; --sol:#f5c04a; --lluvia:#5aa9f0; --alerta:#ef6b7b;}
[data-testid="stAppViewContainer"] {background:
  radial-gradient(900px 480px at 85% -10%, rgba(167,224,111,.10) 0%, transparent 60%),
  radial-gradient(800px 500px at -10% 30%, rgba(71,196,122,.08) 0%, transparent 60%),
  linear-gradient(180deg, #0b1f17 0%, #0a1b14 100%) !important;}
[data-testid="stHeader"] {background: transparent !important;}
[data-testid="stSidebar"] {background: linear-gradient(180deg, #08170f 0%, #0d2419 100%) !important; border-right: 1px solid #1c3d30;}
.block-container {max-width: 1240px !important;}
.ico {display: inline-block; vertical-align: -3px; flex: none;}
.ins {display: inline-grid; place-items: center; width: 34px; height: 34px; border-radius: 11px; color: var(--c);
      background: color-mix(in srgb, var(--c) 16%, transparent); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--c) 35%, transparent);}
/* cabecera */
.cab {position: relative; overflow: hidden; border: 1px solid #2b5c47 !important; border-radius: 24px; padding: 26px 30px 22px !important;
      background: linear-gradient(125deg, #0f3326 0%, #145038 55%, #1d6a48 100%) !important; margin-bottom: 16px !important;
      box-shadow: 0 24px 60px -30px rgba(0,0,0,.8), inset 0 1px 0 rgba(255,255,255,.06); animation: entra .6s ease both;}
.cab h1 {color: #fff !important; font-size: 2.1rem !important; letter-spacing: -.02em; display: flex; align-items: center; gap: 12px;}
.cab h1 .ins {width: 44px; height: 44px; border-radius: 14px;}
.cab .pre {color: #cfe8d8 !important; font-size: 1.08rem !important; margin-top: 6px !important;}
.cab .chip {display: inline-flex; align-items: center; gap: 6px; background: rgba(8,23,15,.35) !important; color: #e6f4ea !important;
            border: 1px solid rgba(167,224,111,.25) !important; padding: 5px 12px !important; font-size: 13.5px !important;}
.cab .chip .ico {color: var(--lima);}
.cab .chip.off .ico {color: var(--sol);}
.cab .surcos {position: absolute; right: -20px; bottom: -10px; width: 420px; height: 130px; opacity: .18; pointer-events: none;}
.cab .solcab {position: absolute; right: 40px; top: -30px; width: 100px; height: 100px; opacity: .85; animation: gira 50s linear infinite;
              filter: drop-shadow(0 0 18px rgba(245,192,74,.5));}
.cab > div {position: relative; z-index: 1;}
/* veredicto */
.tarjeta {position: relative; overflow: hidden; border-radius: 24px !important; padding: 26px 30px !important;
          border: 1px solid rgba(255,255,255,.12); box-shadow: 0 24px 50px -28px rgba(0,0,0,.9); animation: entra .7s .1s ease both;}
.tarjeta::after {content: ""; position: absolute; inset: 0; background: linear-gradient(110deg, transparent 30%, rgba(255,255,255,.12) 50%, transparent 70%);
                 transform: translateX(-100%); animation: brillo 4s 1s ease-in-out infinite; pointer-events: none;}
.t-ok {background: linear-gradient(120deg, #17613a, #24924f 55%, #5bbf5b) !important;}
.t-no {background: linear-gradient(120deg, #6e1d2b, #a3304a 55%, #d0506a) !important;}
.t-gris {background: linear-gradient(120deg, #233a30, #35544a) !important;}
.tarjeta .que {font-size: 44px !important; letter-spacing: -.02em;}
.ejemplo {display: inline-flex; align-items: center; gap: 8px; font-size: 13.5px; font-weight: 700; color: var(--sol); margin: 6px 0 2px;
          padding: 5px 12px; border-radius: 999px; background: rgba(245,192,74,.12); border: 1px solid rgba(245,192,74,.35);}
/* paneles */
.panel {background: linear-gradient(180deg, #12301f00, #12301f00), linear-gradient(160deg, #133426 0%, #0f281d 100%);
        border: 1px solid var(--borde); border-radius: 22px; padding: 18px 20px; margin: 8px 0 16px 0;
        box-shadow: 0 20px 44px -30px rgba(0,0,0,.9), inset 0 1px 0 rgba(255,255,255,.04); animation: entra .7s ease both;}
.ph {display: flex; align-items: center; gap: 12px; margin-bottom: 10px;}
.ph h3 {font-size: 17px !important; margin: 0 !important; padding: 0 !important; color: var(--texto) !important; font-weight: 700;}
.ph .s {font-size: 13.5px; color: var(--suave); margin-top: 1px;}
.ph .der {margin-left: auto; font-size: 12px; color: var(--tenue); text-transform: uppercase; letter-spacing: .08em; white-space: nowrap;}
.dos {display: grid; grid-template-columns: minmax(320px, 1.1fr) 1fr; gap: 16px; align-items: stretch;}
@media (max-width: 900px) {.dos {grid-template-columns: 1fr;}}
.reloj svg:not(.ico) {width: 100%; height: auto; display: block;}
.ley {display: flex; gap: 14px; justify-content: center; font-size: 13px; color: var(--suave); margin-top: 4px;}
.ley i {display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: 0;}
.gajo {transform-box: view-box; transform-origin: 200px 210px; animation: gajo .55s cubic-bezier(.2,.8,.2,1.2) both;}
.gajo:hover {filter: brightness(1.2) drop-shadow(0 0 8px rgba(255,255,255,.25)); cursor: help;}
.mano {transform-box: view-box; transform-origin: 200px 210px; animation: mano 1.6s .5s cubic-bezier(.3,.9,.3,1) both;}
/* números */
.kpis {display: grid; grid-template-columns: 1fr 1fr; gap: 12px; height: 100%;}
.kpi {border-radius: 18px; padding: 14px 16px; background: linear-gradient(160deg, #163a2c, #112c22); border: 1px solid var(--borde);
      position: relative; overflow: hidden; animation: entra .6s ease both;}
.kpi .top {display: flex; align-items: center; justify-content: space-between;}
.kpi .l {font-size: 12px; color: var(--suave); font-weight: 700; text-transform: uppercase; letter-spacing: .07em;}
.kpi .v {font-size: 32px; font-weight: 800; color: #fff; line-height: 1.1; margin-top: 8px; font-variant-numeric: tabular-nums;}
.kpi .v small {font-size: 14px; font-weight: 600; color: var(--suave);}
.kpi .u {font-size: 12.5px; color: var(--tenue); margin-top: 2px;}
.kpi.malo {box-shadow: inset 0 0 0 1px rgba(239,107,123,.45);} .kpi.malo .v {color: #ffb3bd;}
.kpi.ancha {grid-column: 1/-1; background: linear-gradient(120deg, rgba(245,192,74,.16), #112c22 70%); border-color: rgba(245,192,74,.35);}
.barra {height: 6px; border-radius: 9px; background: rgba(255,255,255,.08); margin-top: 10px; overflow: hidden;}
.barra i {display: block; height: 100%; border-radius: 9px; background: linear-gradient(90deg, #47c47a, #a7e06f); animation: llena 1.2s .3s ease both;}
/* horas */
.horas {display: flex; gap: 10px; overflow-x: auto; padding: 4px 2px 12px 2px; scroll-snap-type: x mandatory;}
.horas::-webkit-scrollbar {height: 8px;} .horas::-webkit-scrollbar-thumb {background: #24503e; border-radius: 9px;}
.hc {flex: 0 0 112px; scroll-snap-align: start; border-radius: 18px; padding: 12px 9px 10px; text-align: center;
     background: linear-gradient(180deg, #163a2c, #10291e); border: 1px solid var(--borde); position: relative; animation: sube .5s ease both;
     transition: transform .2s, box-shadow .2s;}
.hc::before {content: ""; position: absolute; left: 14px; right: 14px; top: 0; height: 3px; border-radius: 0 0 4px 4px; background: #ef6b7b;}
.hc.ok::before {background: #47c47a; box-shadow: 0 0 14px #47c47a;} .hc.duda::before {background: #f5c04a;}
.hc.ok {border-color: rgba(71,196,122,.55); background: linear-gradient(180deg, rgba(71,196,122,.20), #10291e 70%);}
.hc.duda {border-color: rgba(245,192,74,.45);}
.hc:hover {transform: translateY(-4px); box-shadow: 0 16px 28px -16px rgba(0,0,0,.9);}
.hc .h {font-weight: 800; font-size: 15px; color: #fff; letter-spacing: .02em;}
.hc .h small {font-weight: 600; color: var(--tenue); font-size: 11px;}
.hc .cielo {width: 46px; height: 46px; margin: 4px auto 2px;}
.hc .fila {display: flex; align-items: center; justify-content: center; gap: 4px; font-size: 12.5px; color: var(--suave); margin-top: 3px;
           font-variant-numeric: tabular-nums;}
.hc .fila .ico {color: var(--tenue);}
.hc .fila.lluvia {color: #9fd0ff;} .hc .fila.lluvia .ico {color: var(--lluvia);}
.hc .fila.malo {color: #ffb3bd; font-weight: 700;} .hc .fila.malo .ico {color: var(--alerta);}
.pcts {margin-top: 8px; border-top: 1px dashed #2b5a46; padding-top: 7px;}
.pb {display: flex; align-items: center; gap: 4px; font-size: 11.5px; margin: 3px 0; color: var(--suave);}
.pb .ico {color: var(--tenue);}
.pb b {flex: 1; height: 6px; border-radius: 6px; background: rgba(255,255,255,.08); overflow: hidden;}
.pb b i {display: block; height: 100%; border-radius: 6px; animation: llena 1s .4s ease both;}
.pb em {font-style: normal; font-weight: 700; color: var(--texto); width: 22px; text-align: right; font-variant-numeric: tabular-nums;}
.pa {margin-top: 7px; font-size: 12.5px; font-weight: 800; color: var(--suave); background: rgba(255,255,255,.06); border-radius: 9px; padding: 3px 0;}
.hc.ok .pa {background: #47c47a; color: #062012;} .hc.duda .pa {background: #f5c04a; color: #2a1e00;}
/* NASA */
.nasa svg:not(.ico) {width: 100%; height: auto; display: block;}
.barm {transform-box: fill-box; transform-origin: bottom; animation: crece .8s cubic-bezier(.2,.8,.2,1) both;}
.bare {transform-box: fill-box; transform-origin: left; animation: crecex .9s cubic-bezier(.2,.8,.2,1) both;}
.tag {display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; font-weight: 700; padding: 4px 11px; border-radius: 999px;
      background: rgba(245,192,74,.12); color: var(--sol); border: 1px solid rgba(245,192,74,.35); margin: 2px 0 8px 0;}
.nota {font-size: 12.5px; color: var(--tenue); margin-top: 8px;}
/* íconos del clima */
.gota {animation: gota 1.4s linear infinite;} .gota.b {animation-delay: .45s;} .gota.c {animation-delay: .9s;}
.rayos {transform-box: fill-box; transform-origin: center; animation: gira 18s linear infinite;}
.nube {animation: flota 5s ease-in-out infinite;}
/* lo que ya dibujaba app.py, en la paleta oscura */
.rotulo {color: var(--texto) !important; display: flex; align-items: center; gap: 10px;}
.rotulo .ico {color: var(--lima);}
.chica {border-radius: 18px !important; padding: 14px 18px !important; background: linear-gradient(120deg, #163a2c, #112c22) !important;
        border: 1px solid var(--borde) !important; border-left: 4px solid var(--lima) !important; color: var(--texto) !important;
        animation: entra .6s ease both;}
.leyenda {color: var(--suave) !important;} .leyenda span[style] {color: var(--tenue) !important;}
.versus > div {background: linear-gradient(160deg, #163a2c, #112c22) !important; border-color: var(--borde) !important; color: var(--texto);}
.versus .gana {border-color: #47c47a !important; background: linear-gradient(160deg, rgba(71,196,122,.18), #112c22) !important;}
.versus .gana .n {color: #7fe0a2 !important;}
.versus .pierde {border-color: #ef6b7b !important; background: linear-gradient(160deg, rgba(239,107,123,.16), #112c22) !important;}
.versus .pierde .n {color: #ffb3bd !important;} .versus .sub {color: var(--suave) !important;}
[data-testid="stExpander"] details {background: rgba(17,44,34,.7); border-color: var(--borde) !important; border-radius: 16px !important;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color: var(--borde) !important; border-radius: 20px !important;}
@keyframes entra {from {opacity: 0; transform: translateY(10px);} to {opacity: 1; transform: none;}}
@keyframes sube {from {opacity: 0; transform: translateY(14px) scale(.96);} to {opacity: 1; transform: none;}}
@keyframes gajo {from {opacity: 0; transform: scale(.82);} to {opacity: 1; transform: scale(1);}}
@keyframes mano {from {transform: rotate(0deg);} to {transform: rotate(var(--r));}}
@keyframes brillo {0% {transform: translateX(-100%);} 45%, 100% {transform: translateX(100%);}}
@keyframes llena {from {width: 0;}}
@keyframes crece {from {transform: scaleY(0);} to {transform: scaleY(1);}}
@keyframes crecex {from {transform: scaleX(0);} to {transform: scaleX(1);}}
@keyframes gota {0% {transform: translateY(-3px); opacity: 0;} 30% {opacity: 1;} 100% {transform: translateY(9px); opacity: 0;}}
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


def encabezado(icono, titulo, sub="", der="", color=LIMA):
    s = f'<div class="s">{sub}</div>' if sub else ""
    d = f'<div class="der">{der}</div>' if der else ""
    return f'<div class="ph">{insignia(icono, color)}<div><h3>{titulo}</h3>{s}</div>{d}</div>'


def rotulo(icono, texto, extra=""):
    """El título de una sección de app.py, con ícono de línea en vez de emoji."""
    return f'<div class="rotulo"{extra}>{ic(icono, 18)}{texto}</div>'


# ---------- íconos del cielo (SVG relleno y animado, viewBox 48) ----------

def icono(tipo):
    sol = ('<g class="rayos" stroke="#f5c04a" stroke-width="3" stroke-linecap="round">'
           + "".join(f'<line x1="{24 + 15 * math.cos(math.radians(a)):.1f}" y1="{24 + 15 * math.sin(math.radians(a)):.1f}" '
                     f'x2="{24 + 20 * math.cos(math.radians(a)):.1f}" y2="{24 + 20 * math.sin(math.radians(a)):.1f}"/>'
                     for a in range(0, 360, 45)) + '</g><circle cx="24" cy="24" r="9.5" fill="#f5c04a"/>')
    nube = '<path class="nube" d="M14 34h21a8 8 0 0 0 0-16 11 11 0 0 0-21 3 6.5 6.5 0 0 0 0 13z" fill="{f}"/>'
    if tipo == "sol":
        cuerpo = sol
    elif tipo == "parcial":
        cuerpo = '<g transform="translate(-6 -7) scale(.85)">' + sol + '</g>' + nube.format(f="#dfe9ef")
    elif tipo == "nube":
        cuerpo = nube.format(f="#b8c7d1")
    else:   # lluvia
        cuerpo = (nube.replace("M14 34", "M14 28").format(f="#9db3c4")
                  + "".join(f'<line class="gota {k}" x1="{x}" y1="33" x2="{x - 2}" y2="39" stroke="#5aa9f0" stroke-width="3" stroke-linecap="round"/>'
                            for x, k in ((17, ""), (25, "b"), (33, "c"))))
    return f'<svg viewBox="0 0 48 48" aria-hidden="true">{cuerpo}</svg>'


def flecha(direccion):
    """El viento VA hacia donde apunta la flecha (la dirección meteorológica es de dónde viene)."""
    g = (direccion + 180) % 360
    return (f'<svg class="ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><g transform="rotate({g:.0f} 12 12)">'
            f'<path d="M12 20V4"/><path d="m6 10 6-6 6 6"/></g></svg>')


def tipo_cielo(lluvia_mm, nubes):
    if lluvia_mm >= 0.2:
        return "lluvia"
    if nubes >= 70:
        return "nube"
    if nubes >= 30:
        return "parcial"
    return "sol"


# ---------- cabecera ----------

def chip(icono, texto, clase=""):
    return f'<span class="chip {clase}">{ic(icono, 14)}{texto}</span>'


def cabecera(titulo, sub, chips_html):
    surcos = ('<svg class="surcos" viewBox="0 0 420 130" aria-hidden="true">'
              + "".join(f'<path d="M{-40 + i * 50} 130 Q{170 + i * 10} {44 - i * 2} 420 {30 + i * 13}" stroke="#a7e06f" '
                        f'stroke-width="2.5" fill="none"/>' for i in range(8)) + '</svg>')
    sol = ('<svg class="solcab" viewBox="0 0 48 48" aria-hidden="true"><g stroke="#f5c04a" stroke-width="2.2" stroke-linecap="round">'
           + "".join(f'<line x1="{24 + 14 * math.cos(math.radians(a)):.1f}" y1="{24 + 14 * math.sin(math.radians(a)):.1f}" '
                     f'x2="{24 + 21 * math.cos(math.radians(a)):.1f}" y2="{24 + 21 * math.sin(math.radians(a)):.1f}"/>'
                     for a in range(0, 360, 30)) + '</g><circle cx="24" cy="24" r="10" fill="#f5c04a"/></svg>')
    return _una_linea(f'<div class="cab">{surcos}{sol}<div><h1>{insignia("brote", LIMA)}{titulo}</h1><div class="pre">{sub}</div></div>'
                      f'<div class="chips">{chips_html}</div></div>')


# ---------- el reloj del día ----------

def reloj(colores, ventana, idioma, textos=None, ejemplo=None):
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
        a0, a1 = 180 - i * paso - 0.9, 180 - (i + 1) * paso + 0.9
        x0, y0 = punto(a0, r)
        x1, y1 = punto(a1, r)
        tip = (textos.iloc[i] if textos is not None else "")
        en_v = ventana and horas.index(ventana[0]) <= i < horas.index(ventana[0]) + ventana[1]
        brillo = ' filter="url(#brillo)"' if en_v else ""
        gajos.append(f'<path class="gajo" style="animation-delay:{0.04 * i:.2f}s" d="M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {x1:.1f} {y1:.1f}" '
                     f'stroke="{vivo(col)}" stroke-width="{ancho}" fill="none"{brillo}><title>{h.hour:02d}:00 · {tip}</title></path>')
        if i % 2 == 0 or i == n - 1:
            lx, ly = punto(180 - (i + 0.5) * paso, r + ancho / 2 + 16)
            etiquetas.append(f'<text x="{lx:.1f}" y="{ly + 5:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#a9c4b4">{h.hour:02d}</text>')
    marcas = "".join(
        f'<line x1="{punto(180 - k * paso, r - ancho / 2 - 6)[0]:.1f}" y1="{punto(180 - k * paso, r - ancho / 2 - 6)[1]:.1f}" '
        f'x2="{punto(180 - k * paso, r - ancho / 2 - 13)[0]:.1f}" y2="{punto(180 - k * paso, r - ancho / 2 - 13)[1]:.1f}" '
        f'stroke="#2f5e4a" stroke-width="2" stroke-linecap="round"/>' for k in range(n + 1))
    if ventana:
        ini, largo = ventana
        giro = (horas.index(ini) + largo / 2) * paso
        centro, sub, col_c = f"{ini.hour:02d}–{ini.hour + largo:02d}", f'{tx["aplica"]} · {largo} {tx["horas_aptas"]}', "#7fe0a2"
        largo_m = r - ancho / 2 - 22
        mano = (f'<g class="mano" style="--r:{giro:.1f}deg"><line x1="{cx}" y1="{cy}" x2="{cx - largo_m}" y2="{cy}" '
                f'stroke="#eaf5ee" stroke-width="4" stroke-linecap="round"/>'
                f'<circle cx="{cx - largo_m}" cy="{cy}" r="12" fill="#f5c04a" stroke="#0f281d" stroke-width="4" filter="url(#brillo)"/></g>')
    else:
        centro, sub, col_c, mano = "0 h", tx["espera"], "#ffb3bd", ""
    defs = ('<defs><filter id="brillo" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<radialGradient id="fondoreloj" cx="50%" cy="100%" r="80%"><stop offset="0" stop-color="#1b4635"/><stop offset="1" stop-color="#0f281d" stop-opacity="0"/></radialGradient></defs>')
    arco_fondo = (f'<circle cx="{cx}" cy="{cy}" r="{r - ancho / 2 - 2}" fill="url(#fondoreloj)"/>'
                  f'<path d="M{cx - r} {cy} A{r} {r} 0 0 1 {cx + r} {cy}" stroke="#0a1d15" stroke-width="{ancho + 10}" fill="none" stroke-linecap="round"/>')
    svg = (f'<svg viewBox="0 0 400 250" role="img" aria-label="{tx["reloj"]}">{defs}{arco_fondo}{"".join(gajos)}{marcas}{"".join(etiquetas)}'
           f'{mano}<circle cx="{cx}" cy="{cy}" r="8" fill="#eaf5ee"/><circle cx="{cx}" cy="{cy}" r="3" fill="#0f281d"/>'
           f'<text x="{cx}" y="{cy - 62}" text-anchor="middle" font-size="40" font-weight="800" fill="{col_c}" letter-spacing="-1">{centro}</text>'
           f'<text x="{cx}" y="{cy - 36}" text-anchor="middle" font-size="13" font-weight="700" fill="#a9c4b4" letter-spacing="2">{sub.upper()}</text>'
           f'</svg>')
    ley = (f'<div class="ley"><span><i style="background:#47c47a"></i>{tx["ley_ok"]}</span><span><i style="background:#f5c04a"></i>{tx["ley_duda"]}</span>'
           f'<span><i style="background:#ef6b7b"></i>{tx["ley_no"]}</span></div>')
    marca = f'<div class="ejemplo">{ic("calendario", 14)}{tx["ejemplo"].format(dia=ejemplo)}</div>' if ejemplo else ""
    ancho_max = ' style="max-width:640px"' if ejemplo else ""
    return _una_linea(f'<div class="panel reloj"{ancho_max}>{encabezado("reloj", tx["reloj"], tx["reloj_sub"])}{marca}{svg}{ley}</div>')


# ---------- tarjetas de números ----------

def kpis(c, aptas, pron_dia, total_bs, ha, costo, idioma):
    tx = TXT[idioma]
    n = len(c)
    lluvia = float(pron_dia["precipitation"].sum()) if "precipitation" in pron_dia else 0.0
    vmax = float(c["viento_2m"].max())
    dt_min, dt_max = float(c["delta_t"].min()), float(c["delta_t"].max())
    pct = 100 * aptas / n if n else 0
    tarjetas = [
        ("" if aptas else "malo", "brote", BROTE, tx["k_aptas"], f'{aptas} <small>{tx["k_de"].format(n=n)}</small>',
         f'<div class="barra"><i style="width:{pct:.0f}%"></i></div>'),
        ("", "gota", LLUVIA, tx["k_lluvia"], f'{_coma(lluvia, idioma)} <small>mm</small>', ""),
        ("malo" if vmax > 12 else "", "viento", LIMA, tx["k_viento"], f'{_coma(vmax, idioma, 0)} <small>{tx["kmh"]}</small>',
         f'<div class="u">{tx["k_viento_sub"]}</div>'),
        ("malo" if dt_min < 2 or dt_max > 10 else "", "termo", "#ff9f5a", tx["k_dt"], f'{_coma(dt_min, idioma)}–{_coma(dt_max, idioma)}',
         f'<div class="u">{tx["k_dt_sub"]}</div>'),
    ]
    html = "".join(f'<div class="kpi {cl}" style="animation-delay:{0.08 * i:.2f}s"><div class="top"><div class="l">{l}</div>'
                   f'{insignia(icn, col)}</div><div class="v">{v}</div>{extra}</div>'
                   for i, (cl, icn, col, l, v, extra) in enumerate(tarjetas))
    html += (f'<div class="kpi ancha" style="animation-delay:.35s"><div class="top"><div class="l">{tx["k_riesgo"]}</div>{insignia("monedas", SOL)}</div>'
             f'<div class="v">Bs {total_bs}</div><div class="u">{tx["k_riesgo_sub"].format(ha=ha, costo=costo)}</div></div>')
    return _una_linea(f'<div class="kpis">{html}</div>')


def panel_doble(izq, der):
    return _una_linea(f'<div class="dos">{izq}<div>{der}</div></div>')


# ---------- el clima hora por hora ----------

def _porcentajes(fila, tx):
    """Lo que calculó el modelo para esa hora: la probabilidad de cada condición y la de que la hora sea apta."""
    def barra(icn, nombre, v):
        pc = round(100 * float(v))
        col = "#47c47a" if pc >= 70 else ("#f5c04a" if pc >= 40 else "#ef6b7b")
        return (f'<div class="pb" title="{nombre}: {pc} %">{ic(icn, 12)}<b><i style="width:{pc}%;background:{col}"></i></b>'
                f'<em>{pc}</em></div>')
    pa = round(100 * float(fila["p_apta"]))
    return ('<div class="pcts">' + barra("gota", tx["p_lluvia"], fila["ok_lluvia"]) + barra("viento", tx["p_viento"], fila["ok_viento"])
            + barra("termo", tx["p_dt"], fila["ok_delta_t"]) + f'<div class="pa" title="{tx["p_apta"]}">{tx["p_apta_c"]} {pa} %</div></div>')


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
        fila_pp = (f'<div class="fila lluvia" title="{tx["prob"]}">{ic("lluvia", 13)}{int(pp)} %</div>'
                   if pp is not None and not pd.isna(pp) else "")
        tarjetas.append(
            f'<div class="hc {clases.loc[h]}" style="animation-delay:{0.035 * i:.2f}s" title="{nombres[cielo]}">'
            f'<div class="h">{h.hour:02d}<small>:00</small></div><div class="cielo">{icono(cielo)}</div>{fila_pp}'
            f'<div class="fila{"" if f["ok_viento"] else " malo"}">{flecha(dire)}{_coma(float(f["viento_2m"]), idioma, 0)} {tx["kmh"]}</div>'
            f'<div class="fila{"" if f["ok_delta_t"] else " malo"}">{ic("termo", 13)}ΔT {_coma(float(f["delta_t"]), idioma)}</div>'
            f'<div class="fila{"" if f["ok_lluvia"] else " malo"}">{ic("gota", 13)}{_coma(float(f["lluvia_6h"]), idioma)} {tx["lluvia6"]}</div>'
            + (_porcentajes(prob.loc[h], tx) if prob is not None and h in prob.index else "") + '</div>')
    explica = tx["pct_sub"].format(u=_coma(100 * umbral, idioma)) if prob is not None and umbral is not None else ""
    return _una_linea(f'<div class="panel">{encabezado("nubesol", tx["clima"], tx["clima_sub"] + " " + explica, color=LLUVIA)}'
                      f'<div class="horas">{"".join(tarjetas)}</div></div>')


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
        cxm = x + (ancho - 12) / 2
        barras.append(f'<rect class="barm" style="animation-delay:{0.05 * i:.2f}s" x="{x:.1f}" y="{base - alto:.1f}" width="{ancho - 12:.1f}" '
                      f'height="{alto:.1f}" rx="7" fill="url(#{"gs" if hoy else "gv"})"><title>{_coma(v, idioma)} %</title></rect>')
        barras.append(f'<text x="{cxm:.1f}" y="{base - alto - 7:.1f}" text-anchor="middle" font-size="12" '
                      f'font-weight="{800 if hoy else 600}" fill="{"#f5c04a" if hoy else "#a9c4b4"}">{_coma(v, idioma, 0)}</text>')
        barras.append(f'<text x="{cxm:.1f}" y="{base + 18}" text-anchor="middle" font-size="12.5" '
                      f'font-weight="{800 if hoy else 500}" fill="{"#f5c04a" if hoy else "#6f8f7e"}">{tx["meses"][i]}</text>')
        if hoy:
            barras.append(f'<text x="{cxm:.1f}" y="{base + 34}" text-anchor="middle" font-size="11" font-weight="700" fill="#f5c04a">{tx["nasa_hoy"]}</text>')
    grilla = "".join(f'<line x1="16" y1="{base - (base - top) * k / 4:.1f}" x2="{W - 16}" y2="{base - (base - top) * k / 4:.1f}" '
                     f'stroke="#1f4535" stroke-dasharray="3 5"/>' for k in range(1, 5))
    defs = ('<defs><linearGradient id="gv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a7e06f"/><stop offset="1" stop-color="#2f9e5f" stop-opacity=".75"/></linearGradient>'
            '<linearGradient id="gs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd879"/><stop offset="1" stop-color="#d99a16" stop-opacity=".8"/></linearGradient></defs>')
    svg_m = (f'<svg viewBox="0 0 {W} {H + 10}" role="img" aria-label="{tx["nasa"]}">{defs}{grilla}'
             f'<line x1="16" y1="{base}" x2="{W - 16}" y2="{base}" stroke="#2f5e4a"/>{"".join(barras)}</svg>')
    svg_e = ""
    if fases:
        fmax = max(v for _, v in fases)
        filas = []
        colores = {"La Niña": "#47c47a", "Neutro": "#7fa894", "El Niño": "#f5c04a", "Niño fuerte": "#ef6b7b"}
        for i, (f, v) in enumerate(fases):
            y = 14 + i * 40
            w = 290 * v / fmax
            filas.append(f'<text x="0" y="{y + 17}" font-size="13.5" font-weight="600" fill="#a9c4b4">{tx["fases"][f]}</text>'
                         f'<rect x="120" y="{y}" width="290" height="24" rx="9" fill="#0d2419"/>'
                         f'<rect class="bare" style="animation-delay:{0.1 * i:.2f}s" x="120" y="{y}" width="{w:.1f}" height="24" rx="9" fill="{colores[f]}"/>'
                         f'<text x="{120 + w + 8:.1f}" y="{y + 17}" font-size="13.5" font-weight="800" fill="#eaf5ee">{_coma(v, idioma)} {tx["h_dia"]}</text>')
        svg_e = f'<svg viewBox="0 0 520 {14 + 40 * len(fases)}" role="img" aria-label="{tx["nasa_enso"]}">{"".join(filas)}</svg>'
    tag = f'<span class="tag">{ic("nubesol", 13)}{tx["nasa_2026"].format(oni=oni)}</span>' if oni else ""
    return _una_linea(
        f'<div class="panel nasa">{encabezado("satelite", tx["nasa"], tx["nasa_sub"], tx["nasa_fuente"], color=SOL)}'
        f'<div class="dos" style="grid-template-columns:1.2fr 1fr"><div>{svg_m}</div>'
        f'<div><div class="ph" style="margin:2px 0 6px">{insignia("barras", LIMA)}<div><h3>{tx["nasa_enso"]}</h3></div></div>{tag}{svg_e}</div></div>'
        f'<div class="nota">{limite}</div></div>')
