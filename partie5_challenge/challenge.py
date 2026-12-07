"""Chapitre 5 : le challenge. Cherche la dénormalisation et les clés de sharding les moins polluantes.
Lancer depuis la racine du projet :
  python -m partie5_challenge.challenge partie5_challenge/usecase/sujet.json
Le fichier de cas d'usage donne les schémas à comparer, les stats, les paramètres de coût,
le type de serveur, les requêtes (avec leur fréquence) et d'éventuelles contraintes."""
import json
import sys

from bigdata_sim import load_database, load_cost_params
from bigdata_sim.strategy import search


def short(sharding):
    return ", ".join(f"{c} #{k}" for c, k in sharding.items())


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "partie5_challenge/usecase/sujet.json"
    with open(path, encoding="utf-8") as f:
        usecase = json.load(f)

    params = load_cost_params(usecase["cost_params"])
    dbs = [load_database(s, usecase["stats"]) for s in usecase["schemas"]]
    solutions = search(dbs, usecase["queries"], params, usecase["server"], usecase.get("constraints"))
    print(usecase.get("description", ""))
    print(f"{len(solutions)} solutions évaluées (serveur {usecase['server']})\n")

    print("=== Top 10 (CO2 des requêtes par mois, slide 110) ===")
    print(f"{'#':<3} {'Base':<5} {'CO2 (kg/mois)':>14} {'temps (s/mois)':>15} {'prix (€/mois)':>14} "
          f"{'serveurs':>9}  Sharding")
    for rank, s in enumerate(solutions[:10], 1):
        g = s["cost"]
        print(f"{rank:<3} {s['db']:<5} {g['co2_queries']:>14,.2f} {g['time']:>15,.1f} {g['price']:>14,.2f} "
              f"{g['nb_servers']:>9}  {short(s['sharding'])}")

    print("\n=== Meilleure solution pour chaque base ===")
    seen = set()
    for s in solutions:
        if s["db"] not in seen:
            seen.add(s["db"])
            print(f"{s['db']:<5} {s['cost']['co2_queries']:>12,.2f} kg/mois  {short(s['sharding'])}")

    best = solutions[0]
    print(f"\n=== Détail de la meilleure solution : {best['db']} ({short(best['sharding'])}) ===")
    for q in best["details"]:
        r = q["result"]
        print(f"{q['name']:<4} x{q['freq']:>9,}  CO2 {r['co2'] * q['freq']:>10,.2f} kg  "
              f"temps {r['time'] * q['freq']:>10,.1f} s   {' -> '.join(q['steps'])}")
    g = best["cost"]
    print(f"Total : {g['co2_queries']:,.2f} kg CO2/mois, {g['time']:,.1f} s/mois, {g['price']:,.2f} €/mois "
          f"({g['nb_servers']} serveurs) ; CO2 fixe : stockage {g['co2_storage']:,.1f} kg, "
          f"serveurs {g['co2_servers']:,.0f} kg")
