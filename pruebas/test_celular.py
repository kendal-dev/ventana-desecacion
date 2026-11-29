"""El módulo del celular (celular.py) sin levantar el servidor ni cargar Whisper.

- responder(): con el pronóstico guardado y el día fijado en el 29/11/2026 (no depende del reloj real),
  da la misma respuesta que la pantalla del productor: lunes 30/11, «Esperá».
- a_wav(): el audio comprimido que manda un celular (m4a/AAC del teléfono, webm/Opus del navegador) se
  convierte a WAV de 16 kHz mono, que es lo que lee voz.transcribir.
- anotar(): escribe en un cuaderno temporal (nunca en el cuaderno.csv de la demo) y agrega filas sin borrar.
"""
import csv
import io
import tempfile
import unittest
import wave
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np

import comun  # noqa: F401  (pone la raíz del repo en el camino de importación)
import celular

HOY = date(2026, 11, 29)


class Responder(unittest.TestCase):
    def test_manana_igual_que_la_pantalla(self):
        r = celular.responder("¿A qué hora aplico mañana?", hoy=HOY)
        self.assertEqual(r["tipo"], "pregunta_manana")
        self.assertEqual(r["tarjeta"]["clase"], "t-no")
        self.assertIn("lunes 30/11", r["tarjeta"]["dia"])
        self.assertIn("10 de 13 h", r["tarjeta"]["dets"][0])

    def test_pasado_lleva_su_limite(self):
        r = celular.responder("¿Y pasado mañana?", hoy=HOY)
        self.assertEqual(r["tipo"], "pregunta_pasado")
        self.assertIn("no tiene validación propia"," ".join(r["tarjeta"]["dets"]))

    def test_riesgo_con_la_tasa_de_error(self):
        r = celular.responder("¿Cuánto arriesgo?", hoy=HOY)
        self.assertEqual(r["tarjeta"]["que"], "Bs 12.000")
        self.assertIn("45,7 %", " ".join(r["tarjeta"]["dets"]))

    def test_anotacion_precargada_no_guarda(self):
        with mock.patch.object(celular, "anotar") as escribir:
            r = celular.responder("Apliqué en el lote 4 de 7 a 10, 60 hectáreas", hoy=HOY)
        escribir.assert_not_called()   # se guarda solo cuando la persona confirma en el celular
        self.assertEqual(r["anotacion"]["lote"], "Lote 4")
        self.assertEqual(r["anotacion"]["ventana"], "07:00-10:00")
        self.assertEqual(r["anotacion"]["hectareas"], 60)

    def test_pronostico_danado_avisa_sin_inventar(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "pronostico.json").write_text("{roto", encoding="utf-8")
            with mock.patch.object(celular, "DATOS", Path(d)):
                r = celular.responder("¿A qué hora aplico mañana?", hoy=HOY)
        self.assertEqual(r["tarjeta"]["clase"], "t-gris")
        self.assertIn("no hay recomendación", r["tarjeta"]["que"])

    def test_ingles_y_no_entendi(self):
        self.assertIn("Wait", celular.responder("What time do I spray tomorrow?", "en", hoy=HOY)["tarjeta"]["que"])
        self.assertEqual(celular.responder("hola qué tal", hoy=HOY)["tipo"], "no_entendi")


class Audio(unittest.TestCase):
    def comprimido(self, formato, codec):
        import av
        sr = 48000
        x = (0.3 * np.sin(2 * np.pi * 440 * np.arange(sr) / sr) * 32767).astype(np.int16)
        b = io.BytesIO()
        o = av.open(b, "w", format=formato)
        s = o.add_stream(codec, rate=sr)
        s.layout = "mono"
        marco = av.AudioFrame.from_ndarray(x.reshape(1, -1), format="s16", layout="mono")
        marco.sample_rate = sr
        for p in list(s.encode(marco)) + list(s.encode(None)):
            o.mux(p)
        o.close()
        return b.getvalue()

    def revisar(self, datos):
        w = wave.open(io.BytesIO(celular.a_wav(datos)))
        self.assertEqual((w.getframerate(), w.getnchannels(), w.getsampwidth()), (16000, 1, 2))
        self.assertAlmostEqual(w.getnframes() / 16000, 1.0, delta=0.1)

    def test_m4a_del_telefono(self):
        self.revisar(self.comprimido("mp4", "aac"))

    def test_webm_del_navegador(self):
        self.revisar(self.comprimido("webm", "libopus"))


class Cuaderno(unittest.TestCase):
    def test_agrega_sin_borrar(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(celular, "AQUI", Path(d)):
            celular.anotar(dict(decision_humana="aplico", lote="Lote 4", ventana="07:00-10:00"))
            celular.anotar(dict(decision_humana="espero", lote="Lote 2", ventana="esperar"))
            with open(Path(d) / "cuaderno.csv", newline="", encoding="utf-8") as fh:
                filas = list(csv.DictReader(fh))
            self.assertEqual([f["lote"] for f in filas], ["Lote 4", "Lote 2"])
            self.assertEqual(list(filas[0]), celular.CAMPOS)
            self.assertFalse(list(Path(d).glob("*.tmp")))



class EnVivo(unittest.TestCase):
    def test_estado_para_la_pantalla(self):
        """celular.py escribe la fase en .celular/estado.json; app.py la lee cada segundo."""
        import json
        import time
        with tempfile.TemporaryDirectory() as d, mock.patch.object(celular, "ESTADO", Path(d) / "estado.json"):
            celular.estado(fase="procesando", kb=22)
            e = json.loads((Path(d) / "estado.json").read_text(encoding="utf-8"))
            self.assertEqual((e["fase"], e["kb"]), ("procesando", 22))
            self.assertLess(time.time() - e["vivo"], 5)
            celular.estado()   # el pulso no cambia la fase
            self.assertEqual(json.loads((Path(d) / "estado.json").read_text(encoding="utf-8"))["fase"], "procesando")
            self.assertFalse(list(Path(d).glob("*.tmp")))

if __name__ == "__main__":
    unittest.main()
