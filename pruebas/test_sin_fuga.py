"""Sin fuga de datos (modelo.py).

1. Al modelo solo le entra el pronóstico de la víspera (Open-Meteo Previous Runs, `_previous_day1`) y la hora.
2. Entrena solo con fechas anteriores a CORTE_PRUEBA (01/01/2026).
3. Los umbrales (0,375 y el cauto) se eligen con datos anteriores a 2026: si 2026 fuera otro, no cambian.

modelo.py escribe datos/modelo_*.txt y datos/umbral.json: se corre en copias temporales, nunca en el repo.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from comun import RAIZ, copiar_repo
import bajar_datos
import modelo
import regla

# Corre modelo.py tal cual (como `python modelo.py`) y anota con qué fechas se llamó a cada .fit() (entrenar)
# y a cada .predict_proba() (las probabilidades con que se eligen los umbrales) de LightGBM.
ESPIA = """
import json, runpy, sys
from pathlib import Path
copia, salida = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(copia))
import lightgbm as lgb
vistos, fit, proba = [], lgb.LGBMClassifier.fit, lgb.LGBMClassifier.predict_proba
def anotar(que, X):
    vistos.append({"que": que, "desde": str(X.index.min()), "hasta": str(X.index.max()), "filas": len(X)})
def espia_fit(self, X, y, *a, **k):
    anotar("fit", X)
    return fit(self, X, y, *a, **k)
def espia_proba(self, X, *a, **k):
    anotar("proba", X)
    return proba(self, X, *a, **k)
lgb.LGBMClassifier.fit, lgb.LGBMClassifier.predict_proba = espia_fit, espia_proba
runpy.run_path(str(copia / "modelo.py"), run_name="__main__")
salida.write_text(json.dumps(vistos), encoding="utf-8")
"""


def alterar_2026(copia):
    """Desde el 02/01/2026 la verdad y el pronóstico pasan a ser OTROS (todo llueve, otro viento, otra temperatura).
    El 01/01 queda igual: las últimas horas de 2025 miran hasta 12 h adelante en el pronóstico de la víspera,
    que ya se conocía. Las filas que no se tocan se reescriben con el mismo valor exacto."""
    for nombre in ("verdad.csv", "vispera.csv"):
        ruta = copia / "datos" / nombre
        df = pd.read_csv(ruta, dtype={"hora": str})
        m = df["hora"].str[:10] >= "2026-01-02"
        num = [c for c in df.columns if c != "hora"]
        df.loc[m, num] = df.loc[m, num] * 0.5 + 7
        df.to_csv(ruta, index=False)


class PronosticoDeLaVispera(unittest.TestCase):
    def test_bajar_datos_pide_solo_previous_day1(self):
        pedidos = []

        class Respuesta:
            def __init__(self, params):
                self.params = params

            def json(self):
                horas = ["2024-01-19T00:00", "2024-01-19T01:00"]
                return {"hourly": {"time": horas, **{v: [0.0, 1.0] for v in self.params["hourly"].split(",")}}}

        def get_falso(url, params, **_):
            pedidos.append((url, params))
            return Respuesta(params)

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(bajar_datos, "_get", get_falso), \
                mock.patch.object(bajar_datos, "DATOS", Path(tmp)):
            df = bajar_datos.bajar_vispera(bajar_datos.INICIO)   # sin red: _get es falso
        url, params = pedidos[0]
        self.assertIn("previous-runs-api.open-meteo.com", url)
        pedidas = params["hourly"].split(",")
        self.assertTrue(all(v.endswith("_previous_day1") for v in pedidas), pedidas)
        self.assertEqual(sorted(c for c in df.columns if c != "hora"), sorted(bajar_datos.VARS + bajar_datos.EXTRA))

    def test_vispera_csv_tiene_solo_esas_columnas(self):
        with (RAIZ / "datos" / "vispera.csv").open(encoding="utf-8") as f:
            cabecera = f.readline().strip().split(",")
        self.assertEqual(cabecera[0], "hora")
        self.assertEqual(sorted(cabecera[1:]), sorted(bajar_datos.VARS + bajar_datos.EXTRA))


class Rasgos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verdad, cls.vispera = regla.cargar()

    def test_rasgos_no_leen_nada_mas(self):
        """rasgos() usa solo la tabla que recibe: si intentara leer la verdad u otro archivo, esto falla."""
        def prohibido(*a, **k):
            raise AssertionError("rasgos() intentó leer datos por su cuenta")
        with mock.patch.object(modelo, "cargar", prohibido), mock.patch.object(regla, "cargar", prohibido), \
                mock.patch.object(pd, "read_csv", prohibido):
            f = modelo.rasgos(self.vispera)
        guardado = json.loads((RAIZ / "datos" / "umbral.json").read_text(encoding="utf-8"))
        self.assertEqual(list(f.columns), guardado["rasgos"])   # los mismos 30 con que se entrenó el modelo guardado

    def test_la_hora_sale_del_indice(self):
        f = modelo.rasgos(self.vispera.iloc[:48])
        np.testing.assert_array_equal(f["hora"].to_numpy(), self.vispera.index[:48].hour)

    def test_cambiar_la_verdad_no_cambia_lo_que_entra_al_modelo(self):
        X, cv, _ = modelo.tabla()
        otra = self.verdad.copy()                       # mismos huecos (NaN), otros valores
        otra["precipitation"] = 1 - otra["precipitation"]
        otra["wind_speed_10m"] = otra["wind_speed_10m"] * 3 + 5
        otra["temperature_2m"] = otra["temperature_2m"] - 10
        with mock.patch.object(modelo, "cargar", lambda: (otra, self.vispera)):
            X2, cv2, _ = modelo.tabla()
        pd.testing.assert_frame_equal(X, X2)
        self.assertFalse(cv["apta"].equals(cv2["apta"]))   # la verdad sí cambió


class Entrenamiento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="ventana-fuga-", ignore_cleanup_errors=True)
        base = Path(cls.tmp.name)
        (base / "espia.py").write_text(ESPIA, encoding="utf-8")
        cls.res = {}
        for nombre in ("igual", "alterada"):
            copia = copiar_repo(base / nombre)
            if nombre == "alterada":
                alterar_2026(copia)
            r = subprocess.run([sys.executable, str(base / "espia.py"), str(copia), str(base / f"{nombre}.json")],
                               cwd=copia, capture_output=True, text=True, errors="replace", timeout=600)
            if r.returncode != 0:
                raise AssertionError(f"python modelo.py falló en la copia «{nombre}»:\n{r.stderr[-3000:]}")
            cls.res[nombre] = {
                "vistos": json.loads((base / f"{nombre}.json").read_text(encoding="utf-8")),
                "info": json.loads((copia / "datos" / "umbral.json").read_text(encoding="utf-8")),
            }

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_los_cortes(self):
        self.assertEqual(modelo.CORTE_PRUEBA, "2026-01-01")
        self.assertLess(modelo.CORTE_AJUSTE, modelo.CORTE_PRUEBA)

    def test_entrena_solo_antes_del_corte(self):
        fits = [v for v in self.res["igual"]["vistos"] if v["que"] == "fit"]
        self.assertEqual(len(fits), 6)   # 3 para elegir los umbrales + los 3 finales
        for f in fits[:3]:               # los de los umbrales no ven 2025-H2, donde se eligen
            self.assertLess(pd.Timestamp(f["hasta"]), pd.Timestamp(modelo.CORTE_AJUSTE), f)
        for f in fits[3:]:
            self.assertLess(pd.Timestamp(f["hasta"]), pd.Timestamp(modelo.CORTE_PRUEBA), f)
            self.assertEqual(f["filas"], self.res["igual"]["info"]["horas_entrenamiento"])

    def test_umbrales_se_eligen_en_2025(self):
        probas = [v for v in self.res["igual"]["vistos"] if v["que"] == "proba"]
        self.assertEqual(len(probas), 3)   # una por condición, sobre 2025-07 a 2025-12
        for v in probas:
            self.assertGreaterEqual(pd.Timestamp(v["desde"]), pd.Timestamp(modelo.CORTE_AJUSTE), v)
            self.assertLess(pd.Timestamp(v["hasta"]), pd.Timestamp(modelo.CORTE_PRUEBA), v)

    def test_si_2026_fuera_otro_los_umbrales_no_cambian(self):
        a, b = self.res["igual"], self.res["alterada"]
        for k in ("horas_entrenamiento", "entrenado_hasta", "rasgos"):
            self.assertEqual(a["info"][k], b["info"][k], k)
        self.assertEqual([v["filas"] for v in a["vistos"]], [v["filas"] for v in b["vistos"]])
        # Medido el 29/11 en Windows: los dos umbrales quedan IGUALES (0,375 y 0,466). Se deja 0,002 de margen
        # porque los árboles no quedan idénticos byte a byte: pandas suma las ventanas móviles arrastrando el
        # redondeo de toda la serie (decimal 15), y eso puede mover un corte de LightGBM. Es ruido de cuenta,
        # no información de 2026: las filas, las fechas y los rasgos de entrenamiento son los mismos.
        self.assertAlmostEqual(a["info"]["umbral"], b["info"]["umbral"], delta=0.002)
        self.assertAlmostEqual(a["info"]["umbral_cauto"], b["info"]["umbral_cauto"], delta=0.002)

    def test_reentrenar_da_lo_guardado(self):
        guardado = json.loads((RAIZ / "datos" / "umbral.json").read_text(encoding="utf-8"))
        nuevo = self.res["igual"]["info"]
        for k in ("horas_entrenamiento", "entrenado_hasta", "rasgos"):
            self.assertEqual(nuevo[k], guardado[k], k)
        # 0,005 de margen: otra máquina puede redondear distinto el tercer decimal
        self.assertAlmostEqual(nuevo["umbral"], guardado["umbral"], delta=0.005)
        self.assertAlmostEqual(nuevo["umbral_cauto"], guardado["umbral_cauto"], delta=0.005)


if __name__ == "__main__":
    unittest.main()
