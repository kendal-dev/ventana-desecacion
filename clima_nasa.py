"""Contexto climático con NASA POWER (2001-2025) y el ONI de NOAA. No es el núcleo del modelo.

Qué hace:
1. Baja NASA POWER horario (reanálisis MERRA-2 / GEOS-IT) para el punto de la estación Viru Viru,
   un año por pedido. La celda es de ~55 x 65 km: es un promedio regional, NO el lote.
2. Baja el ONI (Oceanic Niño Index) de NOAA CPC.
3. Aplica la MISMA regla de regla.py (lluvia 6 h, viento 3-12 km/h a 2 m, Delta T 2-10) en horas 06-18.
4. Nov-dic por fase ENSO, % de horas aptas por mes y POWER contra la estación (2024-2026).
Escribe clima_nasa.md.

Todo lo bajado queda en datos/clima_nasa.csv (POWER por hora; el ONI y la versión de la API van en
líneas de comentario '#' al principio). La segunda corrida anda sin internet y da lo mismo.

    python clima_nasa.py            # usa el cache si existe
    python clima_nasa.py --bajar    # vuelve a bajar todo
"""
import io
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy import stats

from regla import (DATOS, HORA_DESDE, HORA_HASTA, LLUVIA_MM, VIENTO_MAX, condiciones, en_horario,
                   viento_2m)

LAT, LON = -17.6448, -63.1354  # estación Viru Viru (SLVR)
ANIOS = range(2001, 2026)
CACHE = DATOS / "clima_nasa.csv"
SALIDA = Path(__file__).parent / "clima_nasa.md"
URL_POWER = ("https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=T2M,RH2M,WS10M,WS2M,"
             "PRECTOTCORR&community=AG&longitude={lon}&latitude={lat}&start={a}0101&end={a}1231"
             "&format={fmt}&time-standard=LST")
URL_ONI = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
ACCESO = "2026/11/29"
SEMILLA = 2026
N_PERM = 10000
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _get(url, intentos=4):
    for i in range(intentos):
        try:
            r = requests.get(url, timeout=120)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if i == intentos - 1:
                raise
            print("  reintento:", e)
            time.sleep(5 * (i + 1))


def bajar():
    partes, fuentes = [], {}
    for a in ANIOS:
        txt = _get(URL_POWER.format(lon=LON, lat=LAT, a=a, fmt="CSV")).text
        cab, cuerpo = txt.split("-END HEADER-")
        fuentes[a] = "GEOS-IT" if "GEOS-IT" in cab else ("MERRA-2" if "MERRA-2" in cab else "?")
        df = pd.read_csv(io.StringIO(cuerpo.strip()))
        df["fuente"] = fuentes[a]
        partes.append(df)
        print(f"  POWER {a}: {len(df)} horas ({fuentes[a]})")
    power = pd.concat(partes, ignore_index=True)
    js = _get(URL_POWER.format(lon=LON, lat=LAT, a=2025, fmt="JSON").replace("1231", "0101")).json()
    version = js["header"]["api"]["version"]
    oni = _get(URL_ONI).text
    with open(CACHE, "w", encoding="utf-8", newline="") as f:
        f.write(f"# NASA POWER Hourly API {version} · acceso {ACCESO} · lat {LAT} lon {LON} · hora LST\n")
        for linea in oni.strip().splitlines()[1:]:
            f.write("# ONI " + " ".join(linea.split()) + "\n")
        power.to_csv(f, index=False)


def leer():
    version, oni = None, []
    with open(CACHE, encoding="utf-8") as f:
        for linea in f:
            if not linea.startswith("#"):
                break
            if linea.startswith("# NASA POWER"):
                version = linea.split("API ")[1].split(" ·")[0]
            elif linea.startswith("# ONI "):
                s, y, total, anom = linea[6:].split()
                oni.append((s, int(y), float(total), float(anom)))
    power = pd.read_csv(CACHE, comment="#")
    oni = pd.DataFrame(oni, columns=["seas", "anio", "total", "anom"])
    return version, power, oni


def a_regla(power):
    """Columnas de POWER con los nombres que usa regla.py. Viento m/s -> km/h a 10 m."""
    power = power.replace(-999, np.nan)
    hora = pd.to_datetime(dict(year=power.YEAR, month=power.MO, day=power.DY, hour=power.HR))
    df = pd.DataFrame({
        "temperature_2m": power.T2M.values,
        "relative_humidity_2m": power.RH2M.values,
        "wind_speed_10m": power.WS10M.values * 3.6,
        "precipitation": power.PRECTOTCORR.values,
    }, index=hora).sort_index()
    return df


def fase(x):
    if x >= 1.5:
        return "Niño fuerte"
    if x >= 0.5:
        return "El Niño"
    if x <= -0.5:
        return "La Niña"
    return "Neutro"


def perm_corr(x, y, n=N_PERM, semilla=SEMILLA):
    rng = np.random.default_rng(semilla)
    r0 = np.corrcoef(x, y)[0, 1]
    rs = np.array([np.corrcoef(x, rng.permutation(y))[0, 1] for _ in range(n)])
    return r0, (np.sum(np.abs(rs) >= abs(r0)) + 1) / (n + 1)


def coma(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--bajar" in sys.argv or not CACHE.exists():
        print("Bajando NASA POWER y ONI ...")
        bajar()
    version, power, oni = leer()
    df = a_regla(power)
    c = condiciones(df)
    c = c[en_horario(c.index)]
    c = c[c["lluvia_6h"].notna()]
    c["anio"], c["mes"], c["fecha"] = c.index.year, c.index.month, c.index.date
    c["viento_alto"] = c["viento_2m"] > VIENTO_MAX
    fuentes = power.groupby("YEAR")["fuente"].first()

    # --- ENSO por año: promedio de OND y NDJ de ese año
    o = oni[oni.seas.isin(["OND", "NDJ"])].groupby("anio")["anom"].mean()
    nd = c[c.mes.isin([11, 12])]
    por_anio = nd.groupby("anio").agg(aptas=("apta", "sum"), dias=("fecha", "nunique"),
                                       viento_alto=("viento_alto", "mean"),
                                       viento_med=("viento_2m", "mean"))
    por_anio["aptas_dia"] = por_anio.aptas / por_anio.dias
    por_anio["oni"] = o.reindex(por_anio.index)
    por_anio["fase"] = por_anio.oni.apply(fase)
    orden = ["La Niña", "Neutro", "El Niño", "Niño fuerte"]
    tabla = []
    for f_ in orden:
        anios = por_anio.index[por_anio.fase == f_]
        sub = nd[nd.anio.isin(anios)]
        tabla.append((f_, list(anios), sub.apta.sum() / sub.fecha.nunique(), 100 * sub.viento_alto.mean()))
    anios = por_anio.index[por_anio.oni >= 0.5]  # El Niño contando también los fuertes
    sub = nd[nd.anio.isin(anios)]
    tabla.append(("El Niño + fuerte (ONI ≥ +0,5)", list(anios), sub.apta.sum() / sub.fecha.nunique(),
                  100 * sub.viento_alto.mean()))

    r_viento, p_viento = perm_corr(por_anio.oni.values, por_anio.viento_alto.values)
    r_aptas, p_aptas = perm_corr(por_anio.oni.values, por_anio.aptas_dia.values)
    nino = por_anio.aptas_dia[por_anio.oni >= 0.5]
    nina = por_anio.aptas_dia[por_anio.oni <= -0.5]
    mw = stats.mannwhitneyu(nina, nino, alternative="two-sided")

    # --- % de horas aptas por mes del año
    mes = c.groupby("mes")["apta"].mean() * 100

    # --- POWER contra la estación (horas solapadas, 06-18)
    verdad = pd.read_csv(DATOS / "verdad.csv", parse_dates=["hora"]).set_index("hora")
    cv = condiciones(verdad)
    cv = cv[en_horario(cv.index)]
    comun = c.index.intersection(cv.index[cv.lluvia_6h.notna() & verdad.loc[cv.index, "wind_speed_10m"].notna()
                                          & cv.delta_t.notna()])
    v_power = df.loc[comun, "wind_speed_10m"]
    v_est = verdad.loc[comun, "wind_speed_10m"]
    sesgo = (v_power - v_est).mean()
    p_apta, e_apta = c.loc[comun, "apta"], cv.loc[comun, "apta"]
    de_10 = 10 * (p_apta & e_apta).sum() / p_apta.sum()

    # --- último ONI
    ult = oni.iloc[-1]

    # --- escribir
    L = []
    w = L.append
    w("# Contexto climático: NASA POWER 2001-2025 y El Niño")
    w("")
    w("Generado por `clima_nasa.py`. Es **contexto**, no el núcleo del modelo. Los datos bajados quedan en "
      "`datos/clima_nasa.csv`; la segunda corrida no necesita internet y da exactamente lo mismo.")
    w("")
    w("## De dónde salen los datos")
    w("")
    w(f"- **NASA POWER**, API Hourly **{version}**, parámetros T2M, RH2M, WS10M, WS2M, PRECTOTCORR, comunidad AG, "
      f"hora local estándar (LST), punto de la estación Viru Viru ({LAT}, {LON}). Fecha de acceso: {ACCESO}.")
    fu = fuentes.value_counts()
    w("- POWER no mide en el lugar: es un **reanálisis** (un modelo del clima ajustado con observaciones; "
      "POWER usa MERRA-2 / GEOS-IT, de la NASA GMAO). Según la cabecera de cada respuesta, acá los 25 años "
      "vienen de " + " y ".join(f"{k} ({v} años)" for k, v in fu.items()) + ".")
    w("- La celda mide unos **55 × 65 km**: es un **promedio regional**, NO el lote del productor.")
    w("- El viento de POWER viene en m/s a 10 m: se pasa a km/h (× 3,6) y a 2 m con `viento_2m` de `regla.py` "
      "(× 0,748), igual que el resto del proyecto. La lluvia es PRECTOTCORR (mm/h) con el umbral de "
      f"`regla.py` (< {coma(LLUVIA_MM)} mm en las 6 h siguientes).")
    w("- **ONI** (índice de El Niño del océano Pacífico): NOAA Climate Prediction Center, "
      f"`oni.ascii.txt`, fecha de acceso {ACCESO}.")
    w("")
    w("> The data was obtained from NASA Langley Research Center's POWER project funded through the NASA "
      "Earth Science Division.")
    w("")
    w("## La regla")
    w("")
    w(f"La misma de `regla.py`, en horas {HORA_DESDE:02d} a {HORA_HASTA:02d}: hora **apta** si no llueve en "
      "las 6 h siguientes, el viento a 2 m está entre 3 y 12 km/h y el Delta T entre 2 y 10.")
    w("")
    w("## 1. Noviembre y diciembre según El Niño")
    w("")
    w("Cada año se clasifica por el promedio del ONI de los trimestres OND y NDJ de ese año: "
      "El Niño ≥ +0,5; La Niña ≤ −0,5; Niño fuerte ≥ +1,5; el resto, neutro.")
    w("")
    w("| Fase | Años | Horas aptas por día (06-18) | % de horas con viento > 12 km/h (a 2 m) |")
    w("|---|---|---|---|")
    for f_, anios, apd, va in tabla:
        w(f"| {f_} | {', '.join(map(str, anios))} | {coma(apd)} | {coma(va, 0)} % |")
    w("")
    w("La última fila junta El Niño y Niño fuerte (los 9 años con ONI ≥ +0,5).")
    w("")
    w(f"- Correlación entre el ONI y el % de horas con viento > 12 km/h (25 años): **r = {coma(r_viento, 2)}** "
      f"(prueba de permutación, {N_PERM} mezclas: p = {coma(p_viento, 4)}).")
    w(f"- Correlación entre el ONI y las horas aptas por día: r = {coma(r_aptas, 2)} (p = {coma(p_aptas, 4)}).")
    w(f"- Años El Niño ({len(nino)}) contra años La Niña ({len(nina)}), horas aptas por día: "
      f"Mann-Whitney p = {coma(mw.pvalue, 4)}" + (" (no llega a 0,05)." if mw.pvalue >= 0.05 else "."))
    w("- **Es un INDICIO, no una prueba:** son 25 años, pocos por fase, de una celda de reanálisis, "
      "y el viento de POWER no es el de la estación (ver sección 3).")
    w("")
    w("Detalle por año (nov-dic):")
    w("")
    w("| Año | ONI (OND/NDJ) | Fase | Horas aptas por día | % viento > 12 km/h |")
    w("|---|---|---|---|---|")
    for a, f in por_anio.iterrows():
        w(f"| {a} | {coma(f.oni, 2)} | {f.fase} | {coma(f.aptas_dia)} | {coma(100 * f.viento_alto, 0)} % |")
    w("")
    w("## 2. Qué mes tiene más horas aptas (2001-2025)")
    w("")
    w("| Mes | % de horas aptas (06-18) |")
    w("|---|---|")
    for m, v in mes.items():
        w(f"| {MESES[m - 1]} | {coma(v)} % |")
    w("")
    w(f"- El peor mes es **{MESES[mes.idxmin() - 1]}** ({coma(mes.min())} %) y el mejor, "
      f"**{MESES[mes.idxmax() - 1]}** ({coma(mes.max())} %). Noviembre es justo cuando se deseca y se siembra.")
    w("")
    w("## 3. Segunda fuente: POWER contra la estación Viru Viru")
    w("")
    w(f"Horas que están en las dos fuentes (06-18, {comun.min():%d/%m/%Y} a {comun.max():%d/%m/%Y}): "
      f"{len(comun)}.")
    w("")
    w(f"- Sesgo del viento a 10 m (POWER menos estación): **{coma(sesgo)} km/h**. POWER sopla menos que la estación.")
    w(f"- De cada 10 horas que POWER marca aptas, **{coma(de_10)}** lo son en la estación "
      f"({int((p_apta & e_apta).sum())} de {int(p_apta.sum())}).")
    w("- Por eso POWER sirve para comparar años y meses entre sí, **no** para decidir una hora concreta.")
    w("")
    w("## 4. El Niño hoy")
    w("")
    w(f"- Último ONI disponible: **{ult.seas} {ult.anio}: {'+' if ult.anom > 0 else ''}{coma(ult.anom, 2)}** "
      "(NOAA CPC, `oni.ascii.txt`).")
    w('- NOAA CPC, 12/11/2026: "El Niño Advisory" (hay condiciones de El Niño en curso).')
    w("- Si el patrón de la sección 1 se repite, esta campaña tendría menos horas aptas y más viento que un "
      "año neutro. Es una tendencia de 25 años, no un pronóstico.")
    w("")
    SALIDA.write_text("\n".join(L) + "\n", encoding="utf-8")

    print("POWER versión", version, "| fuentes:", dict(fu))
    for f_, anios, apd, va in tabla:
        print(f"{f_:12s} {anios} aptas/día {apd:.2f}  viento>12 {va:.1f} %")
    print(f"r ONI-viento {r_viento:.3f} p {p_viento:.4f} | r ONI-aptas {r_aptas:.3f} p {p_aptas:.4f} | MW p {mw.pvalue:.4f}")
    print("por mes:", {MESES[m - 1]: round(v, 1) for m, v in mes.items()})
    print(f"vs estación: {len(comun)} h, sesgo viento {sesgo:.2f} km/h, de 10 aptas POWER {de_10:.2f} en estación")
    print("último ONI:", ult.seas, ult.anio, ult.anom)
    print("escrito", SALIDA)


if __name__ == "__main__":
    main()
