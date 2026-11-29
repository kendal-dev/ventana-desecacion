"""La regla SIN IA (regla.py), con casos chicos hechos a mano.

Hora apta = 6 h sin lluvia (la hora y las 5 siguientes suman < 0,2 mm), viento a 2 m entre 3 y 12 km/h
y Delta T entre 2 y 10.
"""
import math
import unittest

import numpy as np
import pandas as pd

import comun  # noqa: F401  (pone la raíz del repo en sys.path)
import regla
from regla import condiciones, contar, delta_t, en_horario, lluvia_siguiente, motivo, viento_2m


def caso(viento2=7.0, temp=25.0, hr=60.0, lluvia=None, horas=8):
    """`horas` horas seguidas iguales. `lluvia` = {posición: mm}. Devuelve la primera fila de condiciones()."""
    indice = pd.date_range("2026-11-30 06:00", periods=horas, freq="h")
    precip = np.zeros(horas)
    for i, mm in (lluvia or {}).items():
        precip[i] = mm
    df = pd.DataFrame({"precipitation": precip, "wind_speed_10m": viento2 / regla.A_2M, "wind_gusts_10m": 0.0,
                       "temperature_2m": temp, "relative_humidity_2m": hr}, index=indice)
    return condiciones(df).iloc[0]


class Umbrales(unittest.TestCase):
    def test_los_umbrales_son_los_del_readme(self):
        self.assertEqual(regla.HORAS_SIN_LLUVIA, 6)
        self.assertEqual(regla.LLUVIA_MM, 0.2)
        self.assertEqual((regla.VIENTO_MIN, regla.VIENTO_MAX), (3.0, 12.0))
        self.assertEqual((regla.DELTA_T_MIN, regla.DELTA_T_MAX), (2.0, 10.0))
        self.assertEqual((regla.HORA_DESDE, regla.HORA_HASTA), (6, 18))


class Viento2m(unittest.TestCase):
    def test_factor_fao56(self):
        # FAO-56, ec. 47: u2 = u10 * 4,87 / ln(67,8 * 10 - 5,42) = u10 * 0,748
        self.assertAlmostEqual(regla.A_2M, 4.87 / math.log(672.58), places=12)
        self.assertEqual(round(regla.A_2M, 3), 0.748)

    def test_conversion(self):
        self.assertAlmostEqual(viento_2m(10.0), 7.48, places=2)
        self.assertEqual(viento_2m(0.0), 0.0)
        np.testing.assert_allclose(viento_2m(np.array([4.0, 16.0])), [2.99, 11.97], atol=0.01)


class DeltaT(unittest.TestCase):
    def test_ejemplo_de_stull(self):
        # Stull (2011): 20 °C y 50 % de humedad dan un bulbo húmedo de 13,7 °C, o sea Delta T de 6,3
        self.assertAlmostEqual(float(delta_t(20.0, 50.0)), 6.3, delta=0.1)

    def test_aire_saturado_casi_cero(self):
        self.assertLess(abs(float(delta_t(25.0, 99.0))), 0.5)

    def test_aire_seco_sube(self):
        self.assertGreater(float(delta_t(35.0, 20.0)), 10.0)
        self.assertGreater(float(delta_t(30.0, 40.0)), float(delta_t(30.0, 70.0)))

    def test_humedad_fuera_de_rango_se_recorta(self):
        self.assertEqual(float(delta_t(20.0, 0.0)), float(delta_t(20.0, 1.0)))
        self.assertEqual(float(delta_t(20.0, 150.0)), float(delta_t(20.0, 100.0)))


class LluviaSiguiente(unittest.TestCase):
    def test_suma_esta_hora_y_las_5_siguientes(self):
        s = pd.Series([0, 0, 1.0, 0, 0, 0, 0, 0, 0])
        r = lluvia_siguiente(s)
        self.assertEqual(r.iloc[:4].tolist(), [1.0, 1.0, 1.0, 0.0])
        self.assertTrue(r.iloc[4:].isna().all())  # al final no hay 6 h por delante: no se inventa

    def test_otra_ventana(self):
        r = lluvia_siguiente(pd.Series([0.5, 0, 0, 0.5]), horas=2)
        self.assertEqual(r.iloc[:3].tolist(), [0.5, 0.0, 0.5])
        self.assertTrue(math.isnan(r.iloc[3]))


class Condiciones(unittest.TestCase):
    def test_hora_buena(self):
        c = caso()
        self.assertTrue(c["ok_lluvia"] and c["ok_viento"] and c["ok_delta_t"] and c["apta"])
        self.assertEqual(motivo(c), "apta")

    def test_lluvia_dentro_de_6_h(self):
        self.assertFalse(caso(lluvia={5: 1.0})["ok_lluvia"])  # 6.ª hora: cuenta
        self.assertFalse(caso(lluvia={0: 0.2})["apta"])       # 0,2 mm ya no es «sin lluvia»
        self.assertTrue(caso(lluvia={0: 0.1})["ok_lluvia"])    # menos de 0,2 mm: sin lluvia
        self.assertTrue(caso(lluvia={6: 5.0})["ok_lluvia"])    # 7.ª hora: ya pasaron las 6 h

    def test_viento(self):
        self.assertFalse(caso(viento2=2.9)["ok_viento"])
        self.assertTrue(caso(viento2=3.1)["ok_viento"])
        self.assertTrue(caso(viento2=11.9)["ok_viento"])
        self.assertFalse(caso(viento2=12.1)["ok_viento"])
        self.assertAlmostEqual(caso(viento2=7.0)["viento_2m"], 7.0, places=9)

    def test_delta_t(self):
        self.assertFalse(caso(hr=97.0)["ok_delta_t"])           # muy húmedo: Delta T < 2
        self.assertFalse(caso(temp=35.0, hr=20.0)["ok_delta_t"])  # muy seco: Delta T > 10
        self.assertTrue(caso(temp=25.0, hr=60.0)["ok_delta_t"])

    def test_apta_es_las_tres_a_la_vez(self):
        malo = caso(viento2=15.0, hr=97.0, lluvia={1: 2.0})
        self.assertFalse(malo["apta"])
        self.assertEqual(motivo(malo), "lluvia antes de 6 h, viento fuera de 3-12 km/h, Delta T fuera de 2-10")
        self.assertFalse(caso(viento2=1.0)["apta"])

    def test_umbrales_editables(self):
        indice = pd.date_range("2026-11-30 06:00", periods=10, freq="h")
        df = pd.DataFrame({"precipitation": [0.0] * 7 + [1.0] * 3, "wind_speed_10m": 3.5 / regla.A_2M,
                           "wind_gusts_10m": 0.0, "temperature_2m": 25.0, "relative_humidity_2m": 60.0}, index=indice)
        self.assertTrue(condiciones(df).iloc[0]["apta"])
        prudente = condiciones(df, horas_lluvia=9, v_min=4, v_max=11).iloc[0]
        self.assertFalse(prudente["ok_lluvia"])
        self.assertFalse(prudente["ok_viento"])


class Piezas(unittest.TestCase):
    def test_en_horario(self):
        indice = pd.DatetimeIndex(["2026-11-30 05:00", "2026-11-30 06:00", "2026-11-30 18:00", "2026-11-30 19:00"])
        self.assertEqual(list(en_horario(indice)), [False, True, True, False])

    def test_contar_separa_los_dos_errores(self):
        c = contar([1, 1, 0, 0, 1], [1, 0, 1, 0, 1])
        self.assertEqual(c, {"horas": 5, "aptas_reales": 3, "verdes_dados": 3, "verdes_falsos": 1, "verdes_perdidos": 1})


if __name__ == "__main__":
    unittest.main()
