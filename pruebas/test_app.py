"""La pantalla (app.py) arranca sin excepciones en español y en inglés, y dibuja sus cinco pestañas.

Usa streamlit.testing.v1.AppTest: corre la app sin abrir el navegador ni levantar un servidor.
No toca el botón «Anotar»: la prueba no escribe cuaderno.csv.
"""
import unittest

from streamlit.testing.v1 import AppTest

from comun import RAIZ

PESTANAS = {
    "es": ["Mañana", "Repetir un día real", "Medición", "Contexto de 25 años (NASA POWER)", "Fuentes y uso responsable"],
    "en": ["Tomorrow", "Replay a real day", "Evaluation", "25-year context (NASA POWER)", "Sources & responsible use"],
}


class Pantalla(unittest.TestCase):
    def correr(self, idioma):
        at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
        at.run()
        if idioma != "es":
            at.radio(key="idioma").set_value(idioma).run()
        return at

    def revisar(self, at, idioma):
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        self.assertEqual([p.label for p in at.tabs], PESTANAS[idioma])
        for p in at.tabs:
            self.assertGreater(len(list(p)), 0, f"la pestaña «{p.label}» quedó vacía")
        # «Repetir» abre en el 15/06/2026: la regla fija da 9 verdes falsos (resultados.md §5).
        # La tarjeta del modelo solo se dibuja si el modelo guardado cargó (si no, la app cae a la regla sin avisar).
        html = "\n".join(str(m.value) for m in at.markdown)
        self.assertIn('data-falsos="regla">9<', html)
        self.assertIn('data-falsos="modelo">', html, "el modelo guardado no cargó (¿datos/modelo_*.txt con CRLF?)")

    def test_arranca_en_espanol(self):
        self.revisar(self.correr("es"), "es")

    def test_arranca_en_ingles(self):
        self.revisar(self.correr("en"), "en")


if __name__ == "__main__":
    unittest.main()
