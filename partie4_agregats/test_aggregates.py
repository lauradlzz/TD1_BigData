"""Tests des opérateurs d'agrégation (TD 4.2) avec des valeurs calculées à la main. Lancer : python -m unittest"""
import unittest

from bigdata_sim import (load_database, load_cost_params, aggregate_with_sharding,
                         aggregate_without_sharding, limit, nested_loop_with_sharding)
from bigdata_sim.costs import shuffle_volume, reduce_volume, vol_network_aggregate

params = load_cost_params("data/cost_params.json")


def db(i):
    return load_database(f"data/schema/db{i}.json", "data/stats.json")


class TestCostFunctions(unittest.TestCase):
    def test_shuffle_volume(self):
        self.assertEqual(shuffle_volume(100_000, 1000, True), 100_000_000)   # Q6 sans sharding
        self.assertEqual(shuffle_volume(100_000, 1000, False), 0)            # sharding sur la clé de groupe

    def test_reduce_volume(self):
        self.assertEqual(reduce_volume(400, 356), 400 * 356 * 2)             # lecture + écriture

    def test_vol_network_aggregate(self):
        self.assertEqual(vol_network_aggregate(1, 40, 20, 20, 40), 40 + 20 * 40 + 20 * 40)


class TestAggregate(unittest.TestCase):
    def test_q6_with_sharding(self):
        # OrderLine shardée sur IDP (= clé de groupe) : pas de shuffle
        r = aggregate_with_sharding(db(1), "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
        self.assertEqual(r["S"], 1000)
        self.assertEqual(r["shuffle"], 0)
        self.assertAlmostEqual(r["nb_res"], 100_000)                  # 10^5 produits
        self.assertAlmostEqual(r["size_msg"], 40)                     # IDP 20 + NB 20
        self.assertAlmostEqual(r["vol_network"], 1000 * 20 + 100_000 * 40)
        # reduce local : 4.10^6 commandes par serveur x 356 B x 2 (lecture + écriture)
        self.assertAlmostEqual(r["vol_ram_max"], 4_000_000 * 356 * 2)
        self.assertAlmostEqual(r["vol_ram_total"], 1000 * 4_000_000 * 356 * 2)

    def test_q6_without_sharding(self):
        # OrderLine shardée sur IDC : chaque serveur voit les 10^5 produits -> shuffle = 10^5 x 1000
        r = aggregate_without_sharding(db(1), "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
        self.assertAlmostEqual(r["shuffle"], 100_000 * 1000)
        self.assertAlmostEqual(r["vol_network"], 1000 * 20 + 100_000_000 * 40 + 100_000 * 40)
        # + reduce global : 10^5 paires reçues par serveur x 40 B x 2
        self.assertAlmostEqual(r["vol_ram_max"], 4_000_000 * 356 * 2 + 100_000 * 40 * 2)

    def test_q7_filter_on_sharding_key(self):
        # OrderLine shardée sur IDC : le client 125 est sur 1 serveur, 400 commandes, 20 produits
        r = aggregate_without_sharding(db(1), "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                       filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)
        self.assertEqual(r["S"], 1)
        self.assertAlmostEqual(r["nb_lines"], 400)                    # 4.10^9 / 10^7
        self.assertAlmostEqual(r["shuffle"], 20)                      # 20 clés x 1 serveur
        self.assertAlmostEqual(r["vol_network"], 40 + 20 * 40 + 20 * 40)      # IDC + IDP = 40 B
        self.assertAlmostEqual(r["vol_ram_max"], 1_000_000 + 400 * 356 * 2 + 20 * 40 * 2)

    def test_q7_with_join(self):
        d = db(1)
        agg = aggregate_without_sharding(d, "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                         filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)
        r = nested_loop_with_sharding(d, limit(agg, 1), "Product", "IDP", ["name", "price"], params)
        self.assertAlmostEqual(r["nb_res"], 1)
        # agrégat 1 640 B + 1 recherche dans Product : IDP 20 + (name 92 + price 144)
        self.assertAlmostEqual(r["vol_network"], 1_640 + 20 + 236)

    def test_denormalized_output(self):
        # DB4 : name et price sont dans OrderLine.Product, on les renvoie avec chaque groupe
        r = aggregate_with_sharding(db(4), "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"], params)
        self.assertAlmostEqual(r["size_msg"], 20 + 92 + 144 + 20)

    def test_aggregate_in_array_db5(self):
        # DB5 : on lit les 10^5 produits, qui contiennent les 4.10^9 commandes
        r = aggregate_with_sharding(db(5), "Product", ["IDP"], ["quantity"], ["IDP", "name", "price"], params)
        self.assertAlmostEqual(r["nb_docs_read"], 100_000)
        self.assertAlmostEqual(r["nb_lines"], 4e9)

    def test_limit(self):
        r = aggregate_with_sharding(db(1), "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
        top = limit(r, 100)
        self.assertEqual(top["nb_res"], 100)
        self.assertAlmostEqual(top["size_res"], 100 * 40)
        self.assertEqual(top["vol_network"], r["vol_network"])        # le transfert a déjà eu lieu


if __name__ == "__main__":
    unittest.main()
