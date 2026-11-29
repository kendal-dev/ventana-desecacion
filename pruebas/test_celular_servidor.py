"""El servidor del celular de punta a punta: se levanta celular.py de verdad, en una COPIA del repo (el cuaderno de
la demo no se toca), y se le habla por la red como lo hace el celular.

- Sin el código no responde (403); con el código, la pantalla pasa por «conectado» y «grabando» (.celular/estado.json).
- Una pregunta escrita devuelve la misma tarjeta que la pantalla (día fijado en el 29/11/2026: no depende del reloj).
- Un dictado confirmado queda en el cuaderno de la copia, con entrada «voz (celular)», y la pantalla muestra «anotado».
- Con voz: un WAV de verdad pasa por Whisper. Solo si Whisper «small» ya está en la caché de esta máquina (en
  GitHub Actions no está, y la prueba se salta: nunca se baja nada).
"""
import csv
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from comun import RAIZ, copiar_repo

CODIGO = "7319"


def _puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _whisper_en_cache():
    os.environ["HF_HUB_OFFLINE"] = "1"
    try:
        from faster_whisper.utils import download_model
        download_model("small", local_files_only=True)   # lo mismo que hace voz.cargar_modelo: si no está, falla
        return True
    except Exception:
        return False


class Servidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.copia = Path(cls.tmp.name) / "repo"
        copiar_repo(cls.copia)
        cls.puerto = _puerto_libre()
        env = dict(os.environ, CELULAR_CODIGO=CODIGO, CELULAR_PUERTO=str(cls.puerto), CELULAR_SIN_HTTPS="1",
                   CELULAR_SIN_WHISPER="1", CELULAR_HOY="2026-11-29", PYTHONIOENCODING="utf-8")
        cls.proc = subprocess.Popen([sys.executable, str(cls.copia / "celular.py")], cwd=cls.copia, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        cls.base = f"http://127.0.0.1:{cls.puerto}"
        for _ in range(120):
            try:
                urllib.request.urlopen(cls.base + "/", timeout=1)
                break
            except Exception:
                if cls.proc.poll() is not None:
                    raise RuntimeError(cls.proc.stdout.read().decode("utf-8", "replace"))
                time.sleep(0.5)
        else:
            raise RuntimeError("celular.py no arrancó")

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        try:
            cls.proc.wait(10)
        except subprocess.TimeoutExpired:
            cls.proc.kill()
        cls.proc.stdout.close()
        cls.tmp.cleanup()

    def post(self, ruta, cuerpo, tipo="application/json"):
        datos = json.dumps(cuerpo).encode() if tipo == "application/json" else cuerpo
        req = urllib.request.Request(self.base + ruta, data=datos, headers={"Content-Type": tipo}, method="POST")
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8"))

    def estado(self):
        return json.loads((self.copia / ".celular" / "estado.json").read_text(encoding="utf-8"))

    def test_1_pagina_y_codigo(self):
        html = urllib.request.urlopen(self.base + "/", timeout=5).read().decode("utf-8")
        self.assertIn("Ventana de desecación", html)
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.post("/api/entrar", {"k": "0000"})
        self.assertEqual(e.exception.code, 403)
        e.exception.close()
        self.assertEqual(self.estado()["fase"], "esperando")

    def test_2_conectado_y_grabando(self):
        self.post("/api/entrar", {"k": CODIGO})
        self.assertEqual(self.estado()["fase"], "conectado")
        self.post("/api/latido", {"k": CODIGO, "fase": "grabando"})
        self.assertEqual(self.estado()["fase"], "grabando")
        self.assertLess(time.time() - self.estado()["vivo"], 5)   # el pulso: la pantalla sabe que sigue abierto

    def test_3_pregunta_escrita(self):
        r = self.post("/api/texto", {"k": CODIGO, "texto": "¿A qué hora aplico mañana?"})
        self.assertEqual(r["tarjeta"]["clase"], "t-no")
        self.assertIn("lunes 30/11", r["tarjeta"]["dia"])
        e = self.estado()
        self.assertEqual((e["fase"], e["texto"]), ("listo", "¿A qué hora aplico mañana?"))
        self.assertEqual(e["tarjeta"]["que"], r["tarjeta"]["que"])

    def test_4_dictado_al_cuaderno(self):
        r = self.post("/api/texto", {"k": CODIGO, "texto": "Apliqué en el lote 4 de 7 a 10, 60 hectáreas"})
        self.assertFalse((self.copia / "cuaderno.csv").exists())   # precargar no guarda
        self.post("/api/anotar", {"k": CODIGO, "anotacion": r["anotacion"], "responsable": "Prueba"})
        with open(self.copia / "cuaderno.csv", newline="", encoding="utf-8") as fh:
            filas = list(csv.DictReader(fh))
        self.assertEqual(len(filas), 1)
        self.assertEqual((filas[0]["lote"], filas[0]["ventana"], filas[0]["entrada"], filas[0]["responsable"]),
                         ("Lote 4", "07:00-10:00", "voz (celular)", "Prueba"))
        self.assertEqual(self.estado()["fase"], "anotado")
        self.assertFalse((RAIZ / "cuaderno.csv").exists() and "Prueba" in (RAIZ / "cuaderno.csv").read_text(encoding="utf-8"))

    @unittest.skipUnless(_whisper_en_cache(), "Whisper small no está en la caché de esta máquina (no se baja nada)")
    def test_5_voz_de_verdad(self):
        import io
        import wave

        import numpy as np
        # Sin voces en español instaladas: un tono no es una frase, pero recorre audio -> Whisper -> respuesta.
        x = (0.2 * np.sin(2 * np.pi * 220 * np.arange(16000) / 16000) * 32767).astype("<i2")
        b = io.BytesIO()
        with wave.open(b, "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000), w.writeframes(x.tobytes())
        r = self.post(f"/api/voz?k={CODIGO}&idioma=es", b.getvalue(), "audio/wav")
        self.assertNotIn("error", r)
        self.assertIn("tipo", r)
        self.assertIn(self.estado()["fase"], ("listo",))


if __name__ == "__main__":
    unittest.main()
