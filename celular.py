"""El celular como micrófono del campo, sin internet: graba, manda el audio por wifi y la laptop responde.

    python celular.py            (desde la raíz del repo, con la pantalla abierta o no)

- La laptop abre DOS direcciones en la red local (wifi del lugar o el punto de acceso de la propia laptop):
  http://IP:8600 y https://IP:8601 (certificado propio: el celular avisa «no es seguro» una vez; se acepta).
  Por https el celular graba desde la página; por http usa la grabadora del teléfono y sube el archivo.
- Cada vez que arranca sale un código de 4 cifras: sin él no responde (en el wifi de un evento hay más gente).
- Lo que hace la laptop es lo MISMO que la pantalla: Whisper local (voz.py) -> texto que se puede corregir ->
  voz.interpretar (reglas, sin modelo de lenguaje) -> la respuesta del modelo para mañana (modelo.py) o la
  anotación del cuaderno, que se guarda SOLO cuando la persona confirma en el celular.
- No sale nada a internet: el pronóstico es el ya guardado en datos/pronostico.json. El audio se procesa en
  memoria y no se guarda.
"""
import csv
import io
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import wave
from datetime import datetime, timedelta
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"

import pandas as pd

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI))
import voz  # noqa: E402
from regla import DATOS, HORA_DESDE, HORA_HASTA, condiciones  # noqa: E402

PUERTO_HTTP = int(os.environ.get("CELULAR_PUERTO", "8600"))   # https va en el siguiente (8601)
PUERTO_HTTPS = PUERTO_HTTP + 1
CODIGO = os.environ.get("CELULAR_CODIGO") or f"{secrets.randbelow(10000):04d}"
CAMPOS = ["anotado", "fecha_aplicacion", "lote", "producto", "hectareas", "costo_ha_bs", "ventana", "horas_aptas",
          "pronostico_de", "decision_humana", "responsable", "nota", "entrada"]   # las mismas columnas que app.py

T = {
    "es": dict(manana="Mañana", pasado="Pasado mañana", aplica="Aplicá de {a} a {b}", espera="Esperá: no hay ninguna hora apta",
               horas="{n} h aptas seguidas", falla="Lo que muestra el pronóstico: {lista}", de_h="{k} de {n} h",
               m_lluvia="lluvia en las 6 h siguientes", m_viento="viento fuera de 3-12 km/h", m_dt="Delta T fuera de 2-10",
               modelo="Lo decide el modelo local (IA), con el pronóstico guardado el {b}",
               regla="Lo decide la regla fija: no se pudo cargar el modelo",
               sin_val="Orientación: este horizonte no tiene validación propia",
               riesgo="Lo que está en juego", riesgo_d="{ha} ha × Bs {costo}/ha (el costo es un supuesto de ejemplo)",
               confianza="Con el umbral de esta pantalla, el 45,7 % de los avisos del modelo en 2026 fueron falsos: el verde orienta, decide la persona.",
               no_entendi="No entendí. Probá: «¿A qué hora aplico mañana?» o «Apliqué en el lote 4 de 7 a 10».",
               sin_horas="El pronóstico guardado no trae horas de ese día.",
               sin_pron="No se pudo leer el pronóstico guardado: no hay recomendación. Usá la pantalla de la laptop.",
               w=["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]),
    "en": dict(manana="Tomorrow", pasado="Day after tomorrow", aplica="Spray from {a} to {b}", espera="Wait: no suitable hour",
               horas="{n} suitable hours in a row", falla="What the forecast shows: {lista}", de_h="{k} of {n} h",
               m_lluvia="rain in the next 6 h", m_viento="wind outside 3-12 km/h", m_dt="Delta T outside 2-10",
               modelo="Decided by the local model (AI), with the forecast saved on {b}",
               regla="Decided by the fixed rule: the model could not be loaded",
               sin_val="Guidance only: this horizon has no validation of its own",
               riesgo="What is at stake", riesgo_d="{ha} ha × Bs {costo}/ha (the cost is an example assumption)",
               confianza="With this screen's threshold, 45.7 % of the model's 2026 alerts were false: green guides, the person decides.",
               no_entendi="I did not understand. Try: «What time do I spray tomorrow?» or «I sprayed field 4 from 7 to 10».",
               sin_horas="The saved forecast has no hours for that day.",
               sin_pron="The saved forecast could not be read: no recommendation. Use the laptop screen.",
               w=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]),
}
CONDS = (("m_lluvia", "ok_lluvia"), ("m_viento", "ok_viento"), ("m_dt", "ok_delta_t"))

_cerrojo = threading.Lock()   # Whisper y el cuaderno, de a uno

# ---------- En vivo: lo que pasa con el celular, para que la pantalla de la laptop lo muestre ----------
# .celular/estado.json: {fase, vivo, visto, texto, seg, tarjeta, ...}. Lo lee app.py cada segundo; si «vivo» tiene
# más de 6 s (celular.py cerrado), la pantalla no muestra nada. Fases: esperando · conectado · grabando ·
# procesando · listo · anotado · error.
ESTADO = AQUI / ".celular" / "estado.json"
_estado = {"fase": "esperando", "codigo": CODIGO}
_cerrojo_estado = threading.Lock()


def estado(**cambios):
    """Actualiza el estado en vivo y lo escribe entero (temporal + reemplazo: la pantalla nunca lee medio archivo)."""
    with _cerrojo_estado:
        _estado.update(cambios, vivo=time.time())
        if "fase" in cambios:
            _estado["desde"] = time.time()
        ESTADO.parent.mkdir(exist_ok=True)
        tmp = ESTADO.with_suffix(".tmp")
        tmp.write_text(json.dumps(_estado, ensure_ascii=False), encoding="utf-8")
        for _ in range(5):   # en Windows el reemplazo falla si la pantalla justo lo está leyendo: se reintenta
            try:
                os.replace(tmp, ESTADO)
                break
            except PermissionError:
                time.sleep(0.05)


def _pulso():
    while True:
        estado()
        time.sleep(2)


# ---------- El audio: cualquier formato del celular -> WAV 16 kHz mono ----------

def a_wav(datos):
    """WAV tal cual; webm/ogg/m4a/3gp/amr (navegador o grabadora del teléfono) se decodifica con PyAV acá mismo."""
    b = bytes(datos)
    if b[:4] == b"RIFF":
        return b
    import av
    import numpy as np
    partes = []
    with av.open(io.BytesIO(b)) as cont:
        rs = av.AudioResampler(format="s16", layout="mono", rate=16000)
        for marco in cont.decode(audio=0):
            for m in rs.resample(marco):
                partes.append(m.to_ndarray().reshape(-1))
        for m in rs.resample(None):
            partes.append(m.to_ndarray().reshape(-1))
    pcm = np.concatenate(partes).astype("<i2") if partes else np.zeros(0, "<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm.tobytes())
    return out.getvalue()


# ---------- La respuesta: la misma cuenta que la pantalla ----------

_modelo_cache = {}


def _modelo():
    if "m" not in _modelo_cache:
        try:
            from modelo import cargar_modelo
            _modelo_cache["m"] = cargar_modelo()
        except Exception:
            _modelo_cache["m"] = None
    return _modelo_cache["m"]


def _pronostico():
    j = json.loads((DATOS / "pronostico.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(j["hourly"]).rename(columns={"time": "hora"})
    df["hora"] = pd.to_datetime(df["hora"])
    return df.set_index("hora"), j["descargado"]


def _del_dia(df, dia):
    d = df[df.index.normalize() == pd.Timestamp(dia)]
    return d[(d.index.hour >= HORA_DESDE) & (d.index.hour <= HORA_HASTA)]


def _mejor_ventana(apta):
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


def veredicto(dia, idioma="es", hoy=None):
    """La tarjeta de un día: {clase, dia, que, dets, horas_aptas, bajado}. Igual que pestana_manana."""
    t = T[idioma]
    pron, bajado = _pronostico()
    c = _del_dia(condiciones(pron), dia)
    titulo = f"{t['manana'] if dia == (hoy or datetime.now().date()) + timedelta(days=1) else t['pasado']} · {t['w'][dia.weekday()]} {dia.strftime('%d/%m')}"
    if c.empty:
        return dict(clase="t-gris", dia=titulo, que=t["sin_horas"], dets=[], horas_aptas="", bajado=bajado)
    decision, quien = c["apta"], t["regla"]
    m = _modelo()
    if m is not None:
        from modelo import predecir, rasgos
        modelos, info = m
        p = _del_dia(predecir(modelos, rasgos(pron).reindex(columns=info["rasgos"])), dia)
        decision, quien = p["p_apta"] >= info["umbral"], t["modelo"].format(b=bajado)
    v = _mejor_ventana(decision)
    if v:
        que, clase = t["aplica"].format(a=f"{v[0].hour:02d}:00", b=f"{v[0].hour + v[1]:02d}:00"), "t-ok"
        dets = [t["horas"].format(n=v[1])]
    else:
        cuenta = sorted(((int((~c[ok]).sum()), t[k]) for k, ok in CONDS), reverse=True)
        lista = " · ".join(f"{txt} ({t['de_h'].format(k=k, n=len(c))})" for k, txt in cuenta[:2] if k > 0)
        que, clase, dets = t["espera"], "t-no", [t["falla"].format(lista=lista)]
    return dict(clase=clase, dia=titulo, que=que, dets=dets + [quien], horas_aptas=int(decision.sum()), bajado=bajado)


def responder(texto, idioma="es", ha=80, costo=150, hoy=None):
    """Texto (ya corregido por la persona) -> lo que muestra el celular."""
    idioma = "en" if idioma == "en" else "es"
    t, q = T[idioma], voz.interpretar(texto, idioma)
    if hoy is None and os.environ.get("CELULAR_HOY"):   # solo las pruebas fijan el día
        hoy = datetime.strptime(os.environ["CELULAR_HOY"], "%Y-%m-%d").date()
    hoy = hoy or datetime.now().date()
    manana = hoy + timedelta(days=1)
    out = dict(tipo=q["tipo"], texto=texto)
    if q["tipo"] in ("pregunta_manana", "por_que", "pregunta_pasado"):
        try:
            _pronostico()
        except Exception:   # archivo ausente, JSON roto o columnas que faltan: avisar, nunca inventar
            out["tarjeta"] = dict(clase="t-gris", dia="⚠️", que=t["sin_pron"], dets=[])
            return out
    if q["tipo"] in ("pregunta_manana", "por_que"):
        out["tarjeta"] = veredicto(manana, idioma, hoy)
        if q["tipo"] == "por_que" or out["tarjeta"]["clase"] == "t-ok":
            out["tarjeta"]["dets"].append(t["confianza"])
    elif q["tipo"] == "pregunta_pasado":
        out["tarjeta"] = veredicto(manana + timedelta(days=1), idioma, hoy)
        out["tarjeta"]["dets"].append(t["sin_val"])
    elif q["tipo"] == "riesgo":
        total = f"{ha * costo:,.0f}".replace(",", "." if idioma == "es" else ",")
        out["tarjeta"] = dict(clase="t-gris", dia=t["riesgo"], que=f"Bs {total}",
                              dets=[t["riesgo_d"].format(ha=ha, costo=costo), t["confianza"]])
    elif q["tipo"] == "anotacion":
        fecha = {"hoy": hoy, "ayer": hoy - timedelta(days=1)}.get(q["dia"], manana)
        if q["decision"] == "espero":
            ventana = "esperar"
        elif q["desde"] is not None and q["hasta"] is not None:
            ventana = f"{q['desde']:02d}:00-{q['hasta']:02d}:00"
        else:
            ventana = f"{q['desde']:02d}:00" if q["desde"] is not None else ""
        out["anotacion"] = dict(decision_humana=q["decision"], lote=f"Lote {q['lote']}" if q["lote"] else "",
                                hectareas=q["hectareas"] or ha, fecha_aplicacion=str(fecha), ventana=ventana,
                                nota=q["nota"] or "", costo_ha_bs=costo)
    else:
        out["tarjeta"] = dict(clase="t-gris", dia="🤔", que=t["no_entendi"], dets=[])
    return out


def anotar(fila):
    """Una fila más en cuaderno.csv (el mismo de la pantalla). Escribe en un temporal y reemplaza al final:
    si algo falla, el cuaderno original queda como estaba."""
    f, filas, campos = AQUI / "cuaderno.csv", [], list(CAMPOS)
    if f.exists():
        with open(f, newline="", encoding="utf-8") as fh:
            lector = csv.DictReader(fh)
            filas = list(lector)
            campos += [c for c in (lector.fieldnames or []) if c not in campos]
    filas.append({k: fila.get(k, "") for k in CAMPOS})
    fd, tmp = tempfile.mkstemp(dir=AQUI, suffix=".csv.tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=campos, restval="")
            w.writeheader()
            w.writerows(filas)
        os.replace(tmp, f)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


# ---------- El servidor ----------

def crear_app():
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.responses import HTMLResponse, JSONResponse

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    def _codigo(k):
        if str(k) != CODIGO:
            raise HTTPException(403, "código incorrecto")

    @app.get("/", response_class=HTMLResponse)
    def pagina():
        return (AQUI / "celular.html").read_text(encoding="utf-8")

    @app.post("/api/entrar")
    async def entrar(req: Request):
        _codigo((await req.json()).get("k"))
        estado(fase="conectado", visto=time.time())
        return {"ok": True}

    @app.post("/api/latido")
    async def latido(req: Request):
        """El celular avisa cada 4 s que sigue con la página abierta; «grabando» cuando empieza a grabar."""
        j = await req.json()
        _codigo(j.get("k"))
        cambios = {"visto": time.time()}
        if j.get("fase") == "grabando":
            cambios["fase"] = "grabando"
        elif _estado.get("fase") == "esperando":
            cambios["fase"] = "conectado"
        estado(**cambios)
        return {"ok": True}

    @app.post("/api/voz")
    async def api_voz(req: Request, k: str = "", idioma: str = "es", ha: int = 80, costo: int = 150):
        _codigo(k)
        datos = await req.body()
        if not datos:
            raise HTTPException(400, "sin audio")
        estado(fase="procesando", visto=time.time(), kb=round(len(datos) / 1024))
        try:
            with _cerrojo:
                texto, seg = voz.transcribir(a_wav(datos), idioma)
        except Exception as e:
            estado(fase="error")
            return JSONResponse({"error": f"No se pudo leer el audio ({type(e).__name__}). Escribí la pregunta."}, 200)
        print(f"[{datetime.now():%H:%M:%S}] celular · {seg:.1f} s · «{texto}»", flush=True)
        r = {**responder(texto, idioma, ha, costo), "seg": round(seg, 1)}
        estado(fase="listo", texto=texto, seg=r["seg"], tipo=r["tipo"], tarjeta=r.get("tarjeta"),
               anotacion=r.get("anotacion"), hora=datetime.now().strftime("%H:%M:%S"))
        return r

    @app.post("/api/texto")
    async def api_texto(req: Request):
        j = await req.json()
        _codigo(j.get("k"))
        r = responder(j.get("texto", ""), j.get("idioma", "es"), int(j.get("ha", 80)), int(j.get("costo", 150)))
        estado(fase="listo", texto=r["texto"], seg=None, tipo=r["tipo"], tarjeta=r.get("tarjeta"),
               anotacion=r.get("anotacion"), hora=datetime.now().strftime("%H:%M:%S"), visto=time.time())
        return r

    @app.post("/api/anotar")
    async def api_anotar(req: Request):
        j = await req.json()
        _codigo(j.get("k"))
        a = j.get("anotacion") or {}
        if a.get("decision_humana") not in ("aplico", "espero"):
            raise HTTPException(400, "falta la decisión")
        try:
            _, bajado = _pronostico()
        except Exception:
            bajado = ""
        fila = dict(anotado=datetime.now().strftime("%Y-%m-%d %H:%M"), producto="glifosato (desecante de presiembra)",
                    pronostico_de=bajado, responsable=(j.get("responsable") or "").strip() or "sin nombre",
                    entrada=j.get("entrada") or "voz (celular)",
                    **{c: a.get(c, "") for c in ("fecha_aplicacion", "lote", "hectareas", "costo_ha_bs", "ventana",
                                                 "decision_humana", "nota")})
        with _cerrojo:
            anotar(fila)
        estado(fase="anotado", anotacion=a, hora=datetime.now().strftime("%H:%M:%S"), visto=time.time())
        print(f"[{datetime.now():%H:%M:%S}] celular · anotado en el cuaderno: {fila['decision_humana']} · {fila['lote']}", flush=True)
        return {"ok": True}

    return app


def ips_locales():
    ips = set()
    try:
        for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(i[4][0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith("127."))


def certificado():
    """Certificado propio para https (lo crea openssl de Git para Windows la primera vez). None si no hay openssl."""
    d = AQUI / ".celular"
    d.mkdir(exist_ok=True)
    crt, key = d / "cert.pem", d / "key.pem"
    if crt.exists() and key.exists():
        return str(crt), str(key)
    for exe in ("openssl", r"C:\Program Files\Git\usr\bin\openssl.exe"):
        try:
            subprocess.run([exe, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "30", "-subj", "/CN=ventana-local",
                            "-keyout", str(key), "-out", str(crt)], check=True, capture_output=True, timeout=60)
            return str(crt), str(key)
        except Exception:
            continue
    return None


def main():
    import uvicorn
    app = crear_app()
    if not os.environ.get("CELULAR_SIN_WHISPER"):   # las pruebas lo cargan recién al primer audio
        print("Cargando Whisper…", flush=True)
        voz.cargar_modelo()
    _modelo()
    ips = ips_locales()
    print("\n" + "=" * 60)
    print(f"  CÓDIGO PARA EL CELULAR:  {CODIGO}")
    for ip in ips:
        print(f"  Grabar desde la página:  https://{ip}:{PUERTO_HTTPS}   (aceptar el aviso una vez)")
        print(f"  Sin certificado:         http://{ip}:{PUERTO_HTTP}")
    print("  El celular tiene que estar en la misma red (mejor: el punto de acceso de la laptop).")
    print("  Sin internet. Ctrl+C para cerrar.")
    print("=" * 60 + "\n", flush=True)
    estado(fase="esperando", ips=[ip for ip in ips if not ip.startswith("172.")] or ips)
    threading.Thread(target=_pulso, daemon=True).start()
    cert = None if os.environ.get("CELULAR_SIN_HTTPS") else certificado()
    if cert:
        s = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=PUERTO_HTTPS, ssl_certfile=cert[0], ssl_keyfile=cert[1],
                                          log_level="warning"))
        threading.Thread(target=s.run, daemon=True).start()
    uvicorn.run(app, host="0.0.0.0", port=PUERTO_HTTP, log_level="warning")


if __name__ == "__main__":
    main()
