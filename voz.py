"""Voz sin internet: Whisper «small» local para transcribir, y reglas para interpretar.

- transcribir(wav_bytes, idioma) -> (texto, segundos). faster-whisper en la CPU, int8, solo archivos locales.
  El audio se lee de memoria: no se guarda en disco ni sale de la laptop.
- interpretar(texto, idioma) -> dict. SOLO reglas y expresiones regulares: no hay modelo de lenguaje,
  así que no inventa. Si la frase no es una pregunta que la pantalla sabe responder ni una anotación
  del cuaderno, devuelve tipo «no_entendi».

Casos de prueba: casos_voz.md (python test_voz.py). Sin Streamlit: se prueba solo.
"""
import os
import re
import time
import unicodedata

# Antes de importar faster_whisper (y con él huggingface_hub): nunca salir a internet a buscar el modelo.
os.environ["HF_HUB_OFFLINE"] = "1"

MODELO = "small"   # Systran/faster-whisper-small, ya bajado en la caché local de Hugging Face
PISTA = {   # initial_prompt: palabras del dominio, para que Whisper las escriba bien
    "es": "Lote, hectáreas, glifosato, desecante, aplicar, esperar, mañana, pasado mañana, viento, lluvia, Delta T.",
    "en": "Field, hectares, glyphosate, burndown, spray, wait, tomorrow, day after tomorrow, wind, rain, Delta T.",
}
TIPOS = ("pregunta_manana", "pregunta_pasado", "por_que", "riesgo", "anotacion", "no_entendi")

_modelo = None


def cargar_modelo():
    """Carga Whisper una sola vez (CPU, int8, local_files_only: si no está en la laptop, falla, no lo baja)."""
    global _modelo
    if _modelo is None:
        from faster_whisper import WhisperModel
        _modelo = WhisperModel(MODELO, device="cpu", compute_type="int8", local_files_only=True)
    return _modelo


def leer_wav(wav_bytes):
    """WAV en memoria -> float32 mono a 16 kHz, con numpy y nada más.

    No usamos el lector de faster-whisper (PyAV): con av 19 su decode_audio falla («metadata_errors»).
    Acepta PCM de 8, 16, 24 o 32 bits, float y WAVE_FORMAT_EXTENSIBLE (lo que graban el navegador y Windows).
    """
    import struct

    import numpy as np
    b = bytes(wav_bytes)
    if b[:4] != b"RIFF" or b[8:12] != b"WAVE":
        raise ValueError("el audio no es un WAV")
    i, fmt, datos = 12, None, None
    while i + 8 <= len(b):
        cid, tam = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        if cid == b"fmt ":
            fmt = b[i + 8:i + 8 + tam]
        elif cid == b"data":
            datos = b[i + 8:i + 8 + tam]   # si el tamaño viene mal (grabación cortada), toma hasta el final
        i += 8 + tam + (tam & 1)
    if fmt is None or datos is None:
        raise ValueError("WAV sin formato o sin datos")
    etiqueta, canales, tasa = struct.unpack("<HHI", fmt[:8])
    bits = struct.unpack("<H", fmt[14:16])[0]
    if etiqueta == 0xFFFE and len(fmt) >= 26:
        etiqueta = struct.unpack("<H", fmt[24:26])[0]
    paso = bits // 8 * canales
    datos = datos[:len(datos) // paso * paso]
    if etiqueta == 3:
        x = np.frombuffer(datos, "<f4" if bits == 32 else "<f8").astype(np.float32)
    elif bits == 8:
        x = (np.frombuffer(datos, np.uint8).astype(np.float32) - 128) / 128
    elif bits == 16:
        x = np.frombuffer(datos, "<i2").astype(np.float32) / 32768
    elif bits == 24:
        t = np.frombuffer(datos, np.uint8).reshape(-1, 3).astype(np.int32)
        x = ((t[:, 0] | t[:, 1] << 8 | t[:, 2] << 16) << 8 >> 8).astype(np.float32) / 8388608
    elif bits == 32:
        x = np.frombuffer(datos, "<i4").astype(np.float32) / 2147483648
    else:
        raise ValueError(f"WAV de {bits} bits")
    if canales > 1:
        x = x.reshape(-1, canales).mean(axis=1)
    if tasa != 16000 and len(x):
        n = int(len(x) * 16000 / tasa)
        x = np.interp(np.arange(n) * (tasa / 16000), np.arange(len(x)), x)
    return np.asarray(x, dtype=np.float32)


def transcribir(wav_bytes, idioma="es", modelo=None):
    """(texto, segundos que tardó en entender). El modelo se carga una sola vez y no cuenta en el tiempo."""
    m = modelo if modelo is not None else cargar_modelo()
    idioma = "en" if idioma == "en" else "es"
    t0 = time.perf_counter()
    segmentos, _ = m.transcribe(leer_wav(wav_bytes), language=idioma, beam_size=1, vad_filter=True,
                                initial_prompt=PISTA[idioma])
    texto = " ".join(s.text.strip() for s in segmentos).strip()   # los segmentos se leen acá: el tiempo es real
    return texto, time.perf_counter() - t0


# ---------- Interpretar: reglas, sin modelo de lenguaje ----------

def _plano(s):
    """Minúsculas y sin tildes, letra por letra: mismo largo que el original (para recortar la nota de ahí)."""
    return "".join(unicodedata.normalize("NFD", ch.lower())[0] for ch in s)


# Números en palabras comunes -> dígitos («ciento veinte» -> 120, «ochenta y cinco» -> 85).
_V_ES = dict(cero=0, uno=1, dos=2, tres=3, cuatro=4, cinco=5, seis=6, siete=7, ocho=8, nueve=9, diez=10, once=11,
             doce=12, trece=13, catorce=14, quince=15, dieciseis=16, diecisiete=17, dieciocho=18, diecinueve=19,
             veinte=20, veintiun=21, veintiuno=21, veintidos=22, veintitres=23, veinticuatro=24, veinticinco=25,
             veintiseis=26, veintisiete=27, veintiocho=28, veintinueve=29, treinta=30, cuarenta=40, cincuenta=50,
             sesenta=60, setenta=70, ochenta=80, noventa=90, cien=100, ciento=100, mil=1000)
for _i, _c in enumerate(("doscient", "trescient", "cuatrocient", "quinient", "seiscient", "setecient", "ochocient",
                         "novecient"), start=2):
    _V_ES[_c + "os"] = _V_ES[_c + "as"] = 100 * _i
_V_EN = dict(zero=0, one=1, two=2, three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10, eleven=11,
             twelve=12, thirteen=13, fourteen=14, fifteen=15, sixteen=16, seventeen=17, eighteen=18, nineteen=19,
             twenty=20, thirty=30, forty=40, fifty=50, sixty=60, seventy=70, eighty=80, ninety=90, hundred=100,
             thousand=1000)

_U_ES = "uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve"
_B100_ES = (rf"(?:(?:veinte|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa)(?:\s+y\s+(?:{_U_ES}))?"
            rf"|diez|once|doce|trece|catorce|quince|dieci(?:seis|siete|ocho|nueve)|veinti(?:uno|un|dos|tres|cuatro|cinco|seis|siete|ocho|nueve)"
            rf"|{_U_ES}|cero)")
_B1000_ES = (rf"(?:(?:cien|ciento|(?:dos|tres|cuatro|seis|sete|ocho|nove)cient[oa]s|quinient[oa]s)(?:\s+{_B100_ES})?"
             rf"|{_B100_ES})")
_NUM_ES = re.compile(rf"\b(?:(?:{_B1000_ES}\s+)?mil(?:\s+{_B1000_ES})?|{_B1000_ES})\b")
_U_EN = "one|two|three|four|five|six|seven|eight|nine"
_B100_EN = (rf"(?:(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[\s-]+(?:{_U_EN}))?"
            rf"|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|{_U_EN}|zero)")
_B1000_EN = rf"(?:(?:(?:{_U_EN})\s+)?hundred(?:\s+(?:and\s+)?{_B100_EN})?|{_B100_EN})"
_NUM_EN = re.compile(rf"\b(?:(?:{_B1000_EN}\s+)?thousand(?:\s+{_B1000_EN})?|{_B1000_EN})\b")


def _valor(frase, tabla):
    total, actual = 0, 0
    for p in re.split(r"[\s-]+", frase):
        if p in ("y", "and") or p not in tabla:
            continue
        v = tabla[p]
        if v == 1000:
            total, actual = total + max(actual, 1) * 1000, 0
        elif p == "hundred":
            actual = max(actual, 1) * 100
        else:
            actual += v
    return total + actual


def _numeros(s, idioma):
    """Las palabras de número pasan a dígitos («lote cinco» -> «lote 5»). En inglés «once» no es 11."""
    tabla, patron = (_V_EN, _NUM_EN) if idioma == "en" else (_V_ES, _NUM_ES)
    return patron.sub(lambda m: str(_valor(m.group(0), tabla)), s)


_ESPERA = re.compile(r"\bno\s+(?:\w+\s+){0,2}(?:apliqu|aplic|fumig|pulveri)|\besper|\bsuspend|\bposterg|\bwait"
                     r"|\bdid ?n[o']?t (?:spray|apply)|\bnot (?:spray|apply)|\bpostpon|\bhold off|\bheld off")
_APLICA = re.compile(r"\bapliqu|\baplic|\bfumig|\bpulveri|\bspray|\bappl(?:y|ied)")
_PREG_FUERTE = re.compile(r"\b(?:a )?que hora\b|\bpor que\b|\bcuant[oa]s?\b|\bpuedo\b|\bpodre\b|\bpodemos\b"
                          r"|\bconviene\b|\bdeberia\b|\bdebo\b|\bse puede\b|\bhay ventana\b|\bwhat time\b|\bwhy\b"
                          r"|\bhow much\b|\bshould (?:i|we)\b|\bcan (?:i|we)\b|\bis it\b|\bis there\b|\bwill it\b")
_PREG_INICIO = re.compile(r"^\W*(?:y\s+|and\s+)?(?:cuando|como|when|how|what)\b")
_RIESGO = re.compile(r"\barriesg|\briesgo|\bcuant[oa] (?:pierdo|perderia|me juego|plata|dinero|cuesta|me cuesta|sale"
                     r"|me sale|esta en juego)|\ben juego\b|\brisk|\bat stake\b|\blose\b"
                     r"|\bhow much (?:money|do i|would i|could i|is at|am i)")
_POR_QUE = re.compile(r"\bpor que\b|\bwhy\b|\bhow come\b|\bmotivo\b|\brazon\b|\breason\b")
_PASADO = re.compile(r"\bpasado\b|\bday after tomorrow\b|\ben 2 dias\b|\bin 2 days\b")
_MANANA = re.compile(r"\bmanana\b|\btomorrow\b|\bque hora\b|\bwhat time\b|\bcuando\b|\bwhen\b|\bpuedo\b|\bpodre\b"
                     r"|\bconviene\b|\bdeberia\b|\bshould\b|\bcan (?:i|we)\b|\bventana\b|\bwindow\b|\baplic|\bfumig"
                     r"|\bspray|\bllov|\bviento\b|\brain\b|\bwind\b")
_LOTE = re.compile(r"\b(?:lote|field|lot|parcela|potrero|cuadro)s?\s*(?:(?:numero|nro|number|n|#)\.?\s*)?(\d+[a-z]?)\b")
_HA = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:hect[a-z]*|has?\b(?!\s+[a-z]+(?:ado|ido)\b))")
_H = r"(\d{1,2})(?:[:.](\d{2}))?\s*(?:h|hs|hrs?|horas?|hours?|o'?clock)?\b\s*(am|pm)?"
_RANGO = re.compile(rf"\b(?:de|desde|entre|from|between)\s+(?:las?\s+)?{_H}\s*(?:a|hasta|y|to|and|till|until|-)\s+(?:las?\s+)?{_H}")
_A_LAS = re.compile(rf"\b(?:a las|at)\s+{_H}")
_TARDE = re.compile(r"\b(?:de|por|en) la tarde\b|\bafternoon\b|\bevening\b")
_NOTA = re.compile(r"\b(?:por (?!la (?:tarde|manana|noche)\b)(?:el|la|los|las|mucho|mucha|exceso|falta|culpa|riesgo|viento|lluvia)\b"
                   r"|porque\b|ya que\b|because\b|due to\b)[^,.;:!?]*?"
                   r"(?=\s*(?:[,.;:!?]|\ben (?:el )?lote\b|\blote\b|\bin field\b|\bfield\b|\bde \d|\bfrom \d|$))")
_PASADO_1A = re.compile(r"\b(?:apliqué|aplicó|fumigué|fumigó|pulvericé|pulverizó|esperé|esperó|suspendí|postergué)\b"
                        r"|\b(?:sprayed|waited|applied|didn't|did not)\b")


def _hora(h, minutos, marca, tarde):
    """A 24 h. En el campo se aplica de 06 a 18: «de 2 a 5» sin más es de tarde."""
    if h is None:
        return None
    h = int(h)
    if marca == "pm" and h < 12 or marca is None and (tarde and h < 12 or h < 6):
        h += 12
    return h if h <= 23 else None


def interpretar(texto, idioma="es"):
    """Texto -> {tipo, decision, lote, hectareas, desde, hasta, nota, dia}. Solo reglas: si no encaja, «no_entendi»."""
    texto = (texto or "").strip()
    r = dict(tipo="no_entendi", texto=texto, decision=None, lote=None, hectareas=None, desde=None, hasta=None,
             nota=None, dia=None)
    if not re.search(r"\w", texto):
        return r
    plano = _plano(texto)
    s = plano.replace("-", " ") if idioma == "en" else plano
    # «de la mañana» es la hora, no el día; «esta mañana» es hoy.
    s = re.sub(r"\besta manana\b", "hoy am", s)
    s = re.sub(r"\b(?:de|por|en) la manana\b", "am", s)
    s = re.sub(r"(\d)\s*([ap])\.?\s?m\b\.?", r"\1 \2m", s)   # 9 a. m. -> 9 am
    s = _numeros(s, idioma)

    decision = "espero" if _ESPERA.search(s) else ("aplico" if _APLICA.search(s) else None)
    pregunta = "?" in texto or "¿" in texto or _PREG_FUERTE.search(s) or _PREG_INICIO.search(s)

    if decision and not pregunta:
        r.update(tipo="anotacion", decision=decision)
        if m := _LOTE.search(s):
            r["lote"] = m.group(1).upper()
        if m := _HA.search(s):
            x = m.group(1)
            x = x.replace(".", "") if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x) else x.replace(",", ".")
            r["hectareas"] = int(float(x)) if float(x).is_integer() else float(x)
        tarde = bool(_TARDE.search(s))
        if m := _RANGO.search(s):
            r["desde"] = _hora(m.group(1), m.group(2), m.group(3), tarde)
            r["hasta"] = _hora(m.group(4), m.group(5), m.group(6), tarde)
            if r["desde"] is not None and r["hasta"] is not None and r["hasta"] <= r["desde"] and r["hasta"] + 12 <= 23:
                r["hasta"] += 12   # «de 10 a 1» -> de 10 a 13
        elif m := _A_LAS.search(s):
            r["desde"] = _hora(m.group(1), m.group(2), m.group(3), tarde)
        if m := _NOTA.search(plano):
            r["nota"] = texto[m.start():m.end()].strip()
        bajo = texto.lower()
        if re.search(r"\bayer\b|\byesterday\b", s):
            r["dia"] = "ayer"
        elif re.search(r"\bhoy\b|\btoday\b", s) or _PASADO_1A.search(bajo):
            r["dia"] = "hoy"
        elif re.search(r"\bmanana\b|\btomorrow\b", s):
            r["dia"] = "manana"
        return r

    if _RIESGO.search(s):
        r["tipo"] = "riesgo"
    elif _POR_QUE.search(s) or ("?" in texto and re.search(r"\bporque\b", s)):
        r["tipo"] = "por_que"
    elif _PASADO.search(s):
        r["tipo"] = "pregunta_pasado"
    elif _MANANA.search(s):
        r["tipo"] = "pregunta_manana"
    return r
