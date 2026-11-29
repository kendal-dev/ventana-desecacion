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
    """Desde acá, cualquier conexión de red falla: si Whisper quisiera bajar algo, la prueba se cae."""
    import socket

    def sin_red(*a, **k):
        raise OSError("red bloqueada por test_voz.py")
    socket.socket.connect = sin_red
    socket.create_connection = sin_red
    socket.getaddrinfo = sin_red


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
    bloquear_red()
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
    return todo_ok


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    bien = probar_interpretar()
    if "--humo" in sys.argv:
        bien &= prueba_de_humo()
    sys.exit(0 if bien else 1)
