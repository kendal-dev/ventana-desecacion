"""Los números oficiales se rehacen: evaluar.py, corrido de nuevo, escribe el mismo resultados.md.

evaluar.py ESCRIBE resultados.md y datos/demo.json: se corre en una copia temporal del repo, nunca acá.
"""
import json
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from comun import RAIZ, copiar_repo

# Los números que el README y la pantalla citan (resultados.md §1, §1 bis, §2 bis y §5).
CLAVE = {
    "332 días y 4278 horas": r"\*\*332 días, 4278 horas de trabajo\*\*",
    "regla fija 892 / 485": r"^\| Regla fija \(sin IA\) \| 892 \| 485 \|",
    "modelo 892 / 406": r"^\| Modelo, a igual cantidad de avisos que la regla fija \| 892 \| 406 \|",
    "regla ajustada 918 / 452 y modelo 918 / 420":
        r"^\| Regla ajustada en 2024-2025, criterio «igual volumen» \(sin IA\) \| 918 \| 452 \|.*\n"
        r"\| Modelo, a igual cantidad de avisos que esa regla \| 918 \| 420 \|",
    "16,3 % contra la regla de manual": r"16\.3 % menos verdes falsos contra la regla de manual; ~7 %",
    "79 falsos menos, IC 95 % de 16 a 139": r"El modelo da 79 verdes falsos menos en 2026\. .*va de 16 a 139: no cruza el cero",
    "15/06 = 9 contra 2": r"15/06/2026 \(9 contra 2\)",
}


class Resultados(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="ventana-eval-", ignore_cleanup_errors=True)
        copia = copiar_repo(Path(cls.tmp.name) / "repo")
        cls.antes = (RAIZ / "resultados.md").read_bytes()
        inicio = time.perf_counter()
        r = subprocess.run([sys.executable, "evaluar.py"], cwd=copia, capture_output=True, text=True,
                           errors="replace", timeout=600)
        cls.segundos = time.perf_counter() - inicio
        if r.returncode != 0:
            raise AssertionError("evaluar.py falló en la copia:\n" + r.stderr[-3000:])
        # read_text() normaliza los saltos de línea (LF o CRLF según cómo se bajó el repo)
        cls.nuevo = (copia / "resultados.md").read_text(encoding="utf-8")
        cls.guardado = (RAIZ / "resultados.md").read_text(encoding="utf-8")
        cls.demo_nuevo = json.loads((copia / "datos" / "demo.json").read_text(encoding="utf-8"))
        cls.demo_guardado = json.loads((RAIZ / "datos" / "demo.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_numeros_clave(self):
        for nombre, patron in CLAVE.items():
            with self.subTest(nombre):
                self.assertRegex(self.nuevo, re.compile(patron, re.M))

    def test_resultados_md_igual_al_guardado(self):
        self.assertEqual(self.nuevo, self.guardado,
                         "resultados.md cambió: si el cambio es a propósito, corré evaluar.py y commiteá el archivo")

    def test_dias_de_la_demo(self):
        self.assertEqual(self.demo_nuevo, self.demo_guardado)
        self.assertEqual(self.demo_nuevo["gana"][0], "2026-06-15")

    def test_no_toco_el_repo(self):
        self.assertEqual((RAIZ / "resultados.md").read_bytes(), self.antes)

    def test_el_readme_cita_los_mismos_numeros(self):
        readme = (RAIZ / "README.md").read_text(encoding="utf-8")
        for fila in ("| 892 | 485 (54 %) | 263 |", "| 892 | 406 (46 %) | 184 |",
                     "| 918 | 452 (49 %) | 204 |", "| 918 | 420 (46 %) | 172 |",
                     "**16,3 %**", "de 16 a 139", "332 días y 4.278 horas"):
            with self.subTest(fila):
                self.assertIn(fila, readme)


if __name__ == "__main__":
    unittest.main()
