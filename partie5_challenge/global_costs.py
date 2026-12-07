"""Exemple de coût global (slides 29, 106 à 110) : DB1, un choix de sharding, Q1 à Q7 avec des fréquences.
ATTENTION : le sujet ne donne pas de fréquences, celles-ci sont INVENTÉES pour l'exemple.
Lancer depuis la racine du projet : python -m partie5_challenge.global_costs"""
from bigdata_sim import (load_database, load_cost_params,
                         filter_with_sharding, filter_without_sharding, nested_loop_with_sharding,
                         aggregate_without_sharding, limit)
from bigdata_sim.global_cost import global_cost

params = load_cost_params("data/cost_params.json")
db = load_database("data/schema/db1.json", "data/stats.json")
APPLE = {"brand": 50 / 100000}

# Sharding choisi pour DB1 : Stock #IDP, Product #IDP, OrderLine #IDC
# (une seule clé par collection : chaque requête doit utiliser l'opérateur qui correspond)
q4_outer = filter_without_sharding(db, "Stock", ["IDW"], ["IDP", "quantity"], params)
q5_outer = filter_without_sharding(db, "Product", ["brand"], ["IDP", "name", "price"], params, APPLE)
q6_agg = aggregate_without_sharding(db, "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
q7_agg = aggregate_without_sharding(db, "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                    filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)

# Fréquences = nombre d'exécutions par mois (HYPOTHÈSES)
use_case = [
    {"name": "Q1", "freq": 1_000_000,
     "result": filter_with_sharding(db, "Stock", ["IDP", "IDW"], ["quantity", "location"], params)},
    {"name": "Q2", "freq": 10_000,
     "result": filter_without_sharding(db, "Product", ["brand"], ["name", "price"], params, APPLE)},
    {"name": "Q3", "freq": 100,
     "result": filter_without_sharding(db, "OrderLine", ["date"], ["IDP", "quantity"], params)},
    {"name": "Q4", "freq": 1_000,
     "result": nested_loop_with_sharding(db, q4_outer, "Product", "IDP", ["name"], params)},
    {"name": "Q5", "freq": 1_000,
     "result": nested_loop_with_sharding(db, q5_outer, "Stock", "IDP", ["IDW", "quantity"], params)},
    {"name": "Q6", "freq": 30,
     "result": nested_loop_with_sharding(db, limit(q6_agg, 100), "Product", "IDP", ["name", "price"], params)},
    {"name": "Q7", "freq": 100_000,
     "result": nested_loop_with_sharding(db, limit(q7_agg, 1), "Product", "IDP", ["name", "price"], params)},
]

if __name__ == "__main__":
    print("=== DB1 (St #IDP, Prod #IDP, OL #IDC) : coût de chaque requête x fréquence, par mois ===")
    print(f"{'Q':<3} {'freq':>10} {'temps (s)':>14} {'CO2 (kg)':>12} {'prix (€)':>10}")
    for q in use_case:
        r, f = q["result"], q["freq"]
        print(f"{q['name']:<3} {f:>10,} {r['time'] * f:>14,.1f} {r['co2'] * f:>12,.2f} {r['price'] * f:>10,.2f}")

    print("\n=== Coût global selon le type de serveur (slide 107) ===")
    for server in params["server_types"]:
        g = global_cost(db, use_case, params, server)
        print(f"{server:<5} {g['nb_servers']:>6,} serveurs | prix {g['price']:>12,.2f} €/mois "
              f"(serveurs {g['price_servers']:,.2f} + requêtes {g['price_queries']:,.2f})"
              f" | CO2 requêtes {g['co2_queries']:,.1f} kg/mois"
              f" | CO2 fixe : stockage {g['co2_storage']:,.1f} kg, serveurs {g['co2_servers']:,.0f} kg")
