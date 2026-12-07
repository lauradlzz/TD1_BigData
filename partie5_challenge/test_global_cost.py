"""Tests du modèle de coût global avec des valeurs calculées à la main. Lancer : python -m unittest"""
import unittest

from bigdata_sim import load_database, load_cost_params
from bigdata_sim.global_cost import (cluster_size, time_db, queries_co2, queries_price,
                                     infrastructure_co2, global_cost)

params = load_cost_params("data/cost_params.json")
db1 = load_database("data/schema/db1.json", "data/stats.json")
VOL_DB1 = 1432.2776264   # GB (TD1)

# Deux requêtes fictives pour vérifier les sommes pondérées
USE_CASE = [
    {"name": "A", "freq": 10, "result": {"time": 2.0, "co2": 0.5, "price": 0.01}},
    {"name": "B", "freq": 1000, "result": {"time": 0.001, "co2": 0.002, "price": 0.0001}},
]


class TestCluster(unittest.TestCase):
    def test_l8as(self):
        # stockage : ceil(1432,28 x 3 / 1900) = 3 ; RAM : ceil(1432,28 / 64) = 23 ; max x 2 = 46
        self.assertEqual(cluster_size(db1, params["server_types"]["L8as"], params), 46)

    def test_b1s(self):
        # stockage : ceil(1432,28 x 3 / 4) = 1075 ; RAM : ceil(1432,28 / 2) = 717 ; max x 2 = 2150
        self.assertEqual(cluster_size(db1, params["server_types"]["B1s"], params), 2150)


class TestUseCase(unittest.TestCase):
    def test_weighted_sums(self):
        self.assertAlmostEqual(time_db(USE_CASE), 10 * 2.0 + 1000 * 0.001)        # 21 s
        self.assertAlmostEqual(queries_co2(USE_CASE), 10 * 0.5 + 1000 * 0.002)    # 7 kg
        self.assertAlmostEqual(queries_price(USE_CASE), 10 * 0.01 + 1000 * 0.0001)  # 0,2 €

    def test_infrastructure(self):
        infra = infrastructure_co2(db1, 46, params)
        self.assertAlmostEqual(infra["co2_storage"], VOL_DB1 * 3 * 0.0031)
        self.assertAlmostEqual(infra["co2_servers"], 46 * 1283)

    def test_global_cost(self):
        g = global_cost(db1, USE_CASE, params, "L8as")
        self.assertEqual(g["nb_servers"], 46)
        self.assertAlmostEqual(g["price_servers"], 46 * 313.25)
        self.assertAlmostEqual(g["price"], 46 * 313.25 + 0.2)


if __name__ == "__main__":
    unittest.main()
