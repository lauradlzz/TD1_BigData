"""Tests du chapitre 5 : le traducteur doit retrouver les plans écrits à la main dans queries.py.
Lancer : python -m unittest"""
import json
import unittest

from bigdata_sim import (load_database, load_cost_params, filter_with_sharding, filter_without_sharding,
                         nested_loop_with_sharding, aggregate_with_sharding, aggregate_without_sharding, limit)
from bigdata_sim.planner import entity_collection, translate
from bigdata_sim.strategy import sharding_candidates, all_shardings, search

params = load_cost_params("data/cost_params.json")
with open("partie5_challenge/usecase/sujet.json", encoding="utf-8") as f:
    QUERIES = {q["name"]: q for q in json.load(f)["queries"]}
APPLE = {"brand": 0.0005}


def db(i):
    return load_database(f"data/schema/db{i}.json", "data/stats.json")


class TestEntityCollection(unittest.TestCase):
    def test_where_is_each_entity(self):
        self.assertEqual(entity_collection(db(1), "Product"), "Product")    # collection à son nom
        self.assertEqual(entity_collection(db(2), "Stock"), "Product")      # tableau Product.Stock[]
        self.assertEqual(entity_collection(db(3), "Product"), "Stock")      # objet Stock.Product
        self.assertEqual(entity_collection(db(4), "Product"), "OrderLine")  # objet OrderLine.Product
        self.assertEqual(entity_collection(db(5), "OrderLine"), "Product")  # tableau Product.OrderLine[]

    def test_unknown_entity(self):
        with self.assertRaises(KeyError):
            entity_collection(db(1), "Truc")


class TestTranslateDB1(unittest.TestCase):
    """DB1 avec Stock #IDP, Product #IDP, OrderLine #IDC : mêmes plans que global_costs.py."""
    def setUp(self):
        self.d = db(1)
        self.sharding = {"Stock": "IDP", "Product": "IDP", "OrderLine": "IDC"}

    def check(self, name, expected):
        r, _ = translate(self.d, QUERIES[name], self.sharding, params)
        self.assertAlmostEqual(r["vol_network"], expected["vol_network"])
        self.assertAlmostEqual(r["co2"], expected["co2"])
        self.assertAlmostEqual(r["nb_res"], expected["nb_res"])

    def test_q1_filter_with_sharding(self):
        self.check("Q1", filter_with_sharding(self.d, "Stock", ["IDP", "IDW"], ["quantity", "location"], params))

    def test_q2_filter_without_sharding(self):
        self.check("Q2", filter_without_sharding(self.d, "Product", ["brand"], ["name", "price"], params, APPLE))

    def test_q4_nested_loop(self):
        outer = filter_without_sharding(self.d, "Stock", ["IDW"], ["quantity", "IDP"], params)
        self.check("Q4", nested_loop_with_sharding(self.d, outer, "Product", "IDP", ["name"], params))

    def test_q6_aggregate_then_join(self):
        agg = aggregate_without_sharding(self.d, "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
        self.check("Q6", nested_loop_with_sharding(self.d, limit(agg, 100), "Product", "IDP",
                                                   ["name", "price"], params))

    def test_q7_filter_on_sharding_key(self):
        agg = aggregate_without_sharding(self.d, "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                         filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)
        self.check("Q7", nested_loop_with_sharding(self.d, limit(agg, 1), "Product", "IDP",
                                                   ["name", "price"], params))


class TestTranslateDenormalized(unittest.TestCase):
    def test_db3_q4_join_already_done(self):
        # DB3 : le produit est dans le stock, la jointure devient un simple filtre
        d = db(3)
        r, steps = translate(d, QUERIES["Q4"], {"Stock": "IDW", "OrderLine": "IDC"}, params)
        expected = filter_with_sharding(d, "Stock", ["IDW"], ["name", "quantity"], params)
        self.assertAlmostEqual(r["vol_network"], expected["vol_network"])
        self.assertEqual(len(steps), 1)

    def test_db2_q1_stock_in_array(self):
        d = db(2)
        r, _ = translate(d, QUERIES["Q1"], {"Product": "IDP", "OrderLine": "IDC"}, params)
        expected = filter_with_sharding(d, "Product", ["IDP", "IDW"], ["quantity", "location"], params)
        self.assertAlmostEqual(r["vol_ram_total"], expected["vol_ram_total"])

    def test_db4_q7_no_join(self):
        # DB4 : name et price sont dans OrderLine.Product, pas de jointure
        d = db(4)
        r, steps = translate(d, QUERIES["Q7"], {"Stock": "IDP", "OrderLine": "IDC"}, params)
        agg = aggregate_without_sharding(d, "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"],
                                         params, filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)
        self.assertAlmostEqual(r["vol_network"], agg["vol_network"])
        self.assertEqual(len(steps), 2)   # agrégat + limit

    def test_db5_q6_aggregate_in_documents(self):
        d = db(5)
        r, _ = translate(d, QUERIES["Q6"], {"Stock": "IDP", "Product": "IDP"}, params)
        expected = aggregate_with_sharding(d, "Product", ["IDP"], ["quantity"], ["IDP", "name", "price"], params)
        self.assertAlmostEqual(r["co2"], expected["co2"])


class TestStrategy(unittest.TestCase):
    def test_candidates_not_in_array(self):
        # DB2 : IDW est dans le tableau Product.Stock[], on ne peut pas sharder dessus
        c = sharding_candidates(db(2), list(QUERIES.values()))
        self.assertEqual(sorted(c["Product"]), ["IDP", "brand"])
        self.assertEqual(sorted(c["OrderLine"]), ["IDC", "IDP", "date"])

    def test_all_shardings(self):
        combos = all_shardings({"Stock": ["IDP", "IDW"], "Product": ["IDP", "brand"]})
        self.assertEqual(len(combos), 4)
        self.assertIn({"Stock": "IDW", "Product": "brand"}, combos)

    def test_search_sorted_by_co2(self):
        solutions = search([db(1)], list(QUERIES.values()), params, "L8as")
        self.assertEqual(len(solutions), 2 * 2 * 3)   # Stock x Product x OrderLine
        co2 = [s["cost"]["co2_queries"] for s in solutions]
        self.assertEqual(co2, sorted(co2))

    def test_constraint_removes_solutions(self):
        solutions = search([db(1)], list(QUERIES.values()), params, "L8as", {"max_time": 1000})
        self.assertTrue(all(s["cost"]["time"] <= 1000 for s in solutions))


class TestOtherSchema(unittest.TestCase):
    """Le package doit marcher sur un schéma inconnu (le jour du challenge) sans changer le code."""
    def test_films_example(self):
        with open("partie5_challenge/exemple_challenge/usecase.json", encoding="utf-8") as f:
            usecase = json.load(f)
        dbs = [load_database(s, usecase["stats"]) for s in usecase["schemas"]]
        self.assertEqual(entity_collection(dbs[1], "View"), "Film")   # DBB : Film{[View]}
        self.assertEqual(entity_collection(dbs[2], "Film"), "View")   # DBC : View{Film}
        solutions = search(dbs, usecase["queries"], params, usecase["server"])
        # DBA : Film {genre, IDF} x View {IDV, IDF} = 4
        # DBB : Film {genre, IDF} = 2 (IDV est dans le tableau Film.View[] : pas de sharding dessus)
        # DBC : View {IDV, IDF, genre} = 3 (IDF et genre sont dans l'objet View.Film)
        self.assertEqual(len(solutions), 4 + 2 + 3)
        self.assertEqual(solutions[0]["db"], "DBA")


if __name__ == "__main__":
    unittest.main()
