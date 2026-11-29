"""Prueba de la voz.

    python test_voz.py          # las 12 frases de casos_voz.md contra voz.interpretar()
    python test_voz.py --humo   # además: un WAV con la voz de Windows, transcripto por Whisper con la red bloqueada

Los casos se leen de casos_voz.md (un dato, un hogar): si se cambia un caso, se cambia ahí.
"""
import re
import sys
from pathlib import Path

import voz

AQUI = Path(__file__).parent


def leer_casos():
    """Filas «| n | idioma | frase | qué esperamos |» de casos_voz.md -> (n, idioma, frase, esperado)."""
    casos = []
    for linea in (AQUI / "casos_voz.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (\d+) \| (es|en) \| (.+?) \| (.+) \|$", linea)
        if not m:
            continue
        n, idioma, frase, txt = m.groups()
        esp = {"tipo": re.search(r"`(\w+)`", txt).group(1)}
        if d := re.search(r"\b(aplico|espero)\b", txt):
            esp["decision"] = d.group(1)
        if d := re.search(r"\blote (\w+)", txt):
            esp["lote"] = d.group(1).upper()
        if d := re.search(r"\b(\d+(?:,\d+)?) ha\b", txt):
            esp["hectareas"] = float(d.group(1).replace(",", "."))
        if d := re.search(r"\bde (\d+) a (\d+)\b", txt):
            esp["desde"], esp["hasta"] = int(d.group(1)), int(d.group(2))
        if d := re.search(r"\bnota «([^»]+)»", txt):
            esp["nota"] = d.group(1)
        if d := re.search(r"\bdía (hoy|mañana|ayer)\b", txt):
            esp["dia"] = d.group(1).replace("ñ", "n")
        casos.append((int(n), idioma, frase, esp))
    return casos


def probar_interpretar():
    casos, ok = leer_casos(), 0
    for n, idioma, frase, esp in casos:
        r = voz.interpretar(frase, idioma)
        malos = {k: (v, r.get(k)) for k, v in esp.items() if r.get(k) != v}
        ok += not malos
        print(f"{'OK ' if not malos else 'MAL'} {n:2d} [{idioma}] {frase}")
        for k, (v, obtenido) in malos.items():
            print(f"       {k}: esperaba {v!r}, salió {obtenido!r}")
    print(f"\n{ok} de {len(casos)} frases pasan (casos_voz.md)")
    return ok == len(casos) and len(casos) == 12


def bloquear_red():
    """Mientras dura, cualquier conexión de red falla: si Whisper quisiera bajar algo, la prueba se cae.

    Devuelve con qué devolver la red (AppTest la necesita después: asyncio usa un socket local en Windows).
    """
    import socket
    antes = (socket.socket.connect, socket.create_connection, socket.getaddrinfo)

    def sin_red(*a, **k):
        raise OSError("red bloqueada por test_voz.py")
    socket.socket.connect = sin_red
    socket.create_connection = sin_red
    socket.getaddrinfo = sin_red

    def devolver():
        socket.socket.connect, socket.create_connection, socket.getaddrinfo = antes
    return devolver


def wav_de_windows(frase, destino):
    """WAV con la voz de Windows (System.Speech, Microsoft Zira Desktop), sin abrir ventanas."""
    import subprocess
    ps = (f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          f"$s.SelectVoice('Microsoft Zira Desktop'); $s.SetOutputToWaveFile('{destino}'); "
          f"$s.Speak('{frase}'); $s.Dispose()")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60)
    return Path(destino).read_bytes()


def prueba_de_humo():
    import tempfile
    import time
    import wave
    frases = [("What time should I spray tomorrow?", "pregunta_manana"),
              ("I sprayed field 6 from 7 to 10, 60 hectares.", "anotacion")]
    with tempfile.TemporaryDirectory() as tmp:
        audios = []
        for i, (frase, _) in enumerate(frases):
            wav = wav_de_windows(frase, str(Path(tmp) / f"humo_{i}.wav"))
            with wave.open(str(Path(tmp) / f"humo_{i}.wav")) as w:
                audios.append((wav, w.getnframes() / w.getframerate()))
    # El mismo audio como lo manda st.audio_input: WAV PCM de 16 bits, mono, 16 kHz, cabecera de 44 bytes.
    import struct

    import numpy as np
    x = (np.clip(voz.leer_wav(audios[0][0]), -1, 1) * 32767).astype("<i2").tobytes()
    navegador = (b"RIFF" + struct.pack("<I", 36 + len(x)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 16000, 32000, 2, 16)
                 + b"data" + struct.pack("<I", len(x)) + x)
    frases.append((frases[0][0] + " (formato de st.audio_input)", frases[0][1]))
    audios.append((navegador, len(x) / 32000))
    devolver_red = bloquear_red()
    try:
        t0 = time.perf_counter()
        voz.cargar_modelo()
        print(f"\nWhisper «{voz.MODELO}» cargado en {time.perf_counter() - t0:.1f} s (CPU, int8, red bloqueada)")
        todo_ok = True
        for (frase, tipo), (wav, dura) in zip(frases, audios):
            texto, seg = voz.transcribir(wav, "en")
            r = voz.interpretar(texto, "en")
            ok = r["tipo"] == tipo
            todo_ok &= ok
            print(f"{'OK ' if ok else 'MAL'} dijo: «{frase}» ({dura:.1f} s de audio)\n"
                  f"    entendió: «{texto}» en {seg:.1f} s · tipo {r['tipo']}"
                  + (f" · lote {r['lote']} · {r['hectareas']} ha · de {r['desde']} a {r['hasta']}" if r["tipo"] == "anotacion" else ""))
    finally:
        devolver_red()
    return todo_ok


def prueba_app():
    """La pantalla con AppTest, en es y en, con VOZ = True y con VOZ = False.

    Arranca sin errores, no carga Whisper al abrir, Repetir sigue dando 15/06 = 9 contra 2 (resultados.md)
    y la voz (escribiendo el texto, sin micrófono) responde lo mismo que la pantalla y anota solo al confirmar.
    """
    from streamlit.testing.v1 import AppTest
    cuaderno = AQUI / "cuaderno.csv"
    antes = cuaderno.read_bytes() if cuaderno.exists() else None
    sin_voz = AQUI / "_app_sin_voz_prueba.py"
    sin_voz.write_text((AQUI / "app.py").read_text(encoding="utf-8").replace("\nVOZ = True", "\nVOZ = False", 1),
                       encoding="utf-8")
    res = (AQUI / "resultados.md").read_text(encoding="utf-8")
    fallas = []

    def chequear(cond, que):
        print(f"{'OK ' if cond else 'MAL'} {que}")
        if not cond:
            fallas.append(que)

    try:
        chequear("15/06/2026 (9 contra 2)" in res, "resultados.md dice 15/06/2026 (9 contra 2)")
        for archivo, con_voz in (("app.py", True), (sin_voz.name, False)):
            for idioma in ("es", "en"):
                at = AppTest.from_file(str(AQUI / archivo), default_timeout=180)
                at.run()
                if idioma == "en":
                    at.radio(key="idioma").set_value("en").run()
                md = " ".join(m.value for m in at.markdown)
                n = f"{archivo} · {idioma}"
                chequear(not at.exception, f"{n}: arranca sin errores")
                chequear(len(at.tabs) == 0 and "data-falsos" not in md, f"{n}: pantalla del productor, sin pestañas ni evidencia")
                at.toggle(key="jurado").set_value(True).run()
                md_j = " ".join(m.value for m in at.markdown)
                chequear('data-falsos="regla">9<' in md_j and 'data-falsos="modelo">2<' in md_j and not at.exception,
                         f"{n}: con el interruptor del jurado, Repetir 15/06 = 9 contra 2")
                at.toggle(key="jurado").set_value(False).run()
                md = " ".join(m.value for m in at.markdown)
                chequear(("🎙️" in md) == con_voz, f"{n}: sección de voz {'visible' if con_voz else 'apagada'}")
                chequear("faster_whisper" not in sys.modules, f"{n}: no carga Whisper al abrir")
                if not con_voz:
                    continue
                textos = {"es": ("¿A qué hora aplico mañana?", "¿Cuánto arriesgo?", "¿Cuánto está la soya en Montero?",
                                 "Apliqué en el lote 3 de 9 a 11, 80 hectáreas"),
                          "en": ("What time should I spray tomorrow?", "How much do I risk?", "What is the soy price?",
                                 "I sprayed field 3 from 9 to 11, 80 hectares")}[idioma]
                tarjeta = next(m.value for m in at.markdown if m.value.startswith('<div class="tarjeta'))
                at.text_area(key="v_texto").set_value(textos[0]).run()
                chequear(sum(m.value == tarjeta for m in at.markdown) == 2 and not at.exception,
                         f"{n}: «{textos[0]}» repite la tarjeta de mañana")
                at.text_area(key="v_texto").set_value(textos[1]).run()
                total = "Bs 12.000" if idioma == "es" else "Bs 12,000"
                chequear(any(total in m.value for m in at.markdown), f"{n}: «{textos[1]}» -> {total} (80 ha × Bs 150)")
                at.text_area(key="v_texto").set_value(textos[2]).run()
                chequear(any("🎙️" not in i.value and ("invento" in i.value or "make up" in i.value) for i in at.info),
                         f"{n}: «{textos[2]}» -> no entendí, no inventa")
                at.text_area(key="v_texto").set_value(textos[3]).run()
                filas_antes = cuaderno.read_text(encoding="utf-8").count("\n") if cuaderno.exists() else 0
                chequear((cuaderno.read_text(encoding="utf-8").count("\n") if cuaderno.exists() else 0) == filas_antes
                         and any(x.value in ("Lote 3", "Field 3") for x in at.text_input)
                         and any(x.value == 80 for x in at.number_input), f"{n}: anotación precargada, sin guardar")
                boton = next(b for b in at.button if b.label.startswith(("Confirmar", "Confirm")))
                boton.click().run()
                import csv
                with open(cuaderno, newline="", encoding="utf-8") as fh:
                    ultima = list(csv.DictReader(fh))[-1]
                chequear(ultima["entrada"] == "texto" and ultima["lote"] in ("Lote 3", "Field 3")
                         and ultima["ventana"] == "09:00-11:00" and ultima["hectareas"] == "80" and not at.exception,
                         f"{n}: confirmar anota 1 fila (entrada {ultima['entrada']}, {ultima['ventana']}, {ultima['hectareas']} ha)")
                # El botón de siempre sigue andando con las columnas nuevas (quedan vacías).
                next(b for b in at.button if b.label.startswith(("Anotar", "Save to"))).click().run()
                with open(cuaderno, newline="", encoding="utf-8") as fh:
                    ultima = list(csv.DictReader(fh))[-1]
                chequear(ultima["entrada"] == "" and ultima["nota"] == "" and ultima["decision_humana"] in ("aplico", "espero")
                         and not at.exception, f"{n}: el botón «Anotar» de siempre sigue anotando (entrada vacía)")
    finally:
        sin_voz.unlink(missing_ok=True)
        if antes is None:
            cuaderno.unlink(missing_ok=True)
        else:
            cuaderno.write_bytes(antes)
    print(f"\nAppTest: {'todo bien' if not fallas else f'{len(fallas)} fallas'}")
    return not fallas


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    bien = probar_interpretar()
    if "--app" in sys.argv:   # antes que --humo: así «no carga Whisper al abrir» se mide con el proceso limpio
        bien &= prueba_app()
    if "--humo" in sys.argv:
        bien &= prueba_de_humo()
    sys.exit(0 if bien else 1)
