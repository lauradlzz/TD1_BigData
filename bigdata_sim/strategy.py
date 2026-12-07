"""
Chapitre 5 : chercher la meilleure stratégie (dénormalisation + clés de sharding).
Pour une base, on essaie toutes les combinaisons de clés de sharding possibles, on calcule le
coût global du cas d'usage pour chacune, et on garde la moins polluante (slide 15 :
"Find the best strategy for the lowest carbon footprint").
"""
import itertools

from .model import find_field
from .planner import split, entity_collection, translate
from .global_cost import global_cost


def sharding_candidates(db, queries):
    """Clés de sharding possibles pour chaque collection : les clés utilisées dans un WHERE,
    une jointure ou un GROUP BY (les seules qui peuvent éviter de contacter tous les serveurs),
    à condition de ne pas être dans un tableau (on ne peut pas sharder sur un tableau)."""
    candidates = {}
    for q in queries:
        for attr in q.get("where", []) + q.get("join", []) + q.get("group_by", []):
            entity, key = split(attr)
            coll = entity_collection(db, entity)
            if find_field(db.collections[coll].fields, key) is None:
                continue  # clé dans un tableau
            candidates.setdefault(coll, [])
            if key not in candidates[coll]:
                candidates[coll].append(key)
    return candidates


def all_shardings(candidates):
    """Toutes les combinaisons : une clé par collection.
    Ex. {"Stock": ["IDP", "IDW"], "Product": ["IDP", "brand"]} -> 4 dictionnaires."""
    colls = list(candidates)
    return [dict(zip(colls, keys)) for keys in itertools.product(*(candidates[c] for c in colls))]


def evaluate(db, queries, sharding, params, server):
    """Coût global d'une base avec un choix de sharding.
    Renvoie (coût global, détail de chaque requête : nom, fréquence, résultat, étapes du plan)."""
    details = []
    for q in queries:
        result, steps = translate(db, q, sharding, params)
        details.append({"name": q["name"], "freq": q["freq"], "result": result, "steps": steps})
    return global_cost(db, details, params, server), details


def search(dbs, queries, params, server, constraints=None):
    """Évalue toutes les bases et tous les choix de sharding.
    constraints (optionnel) : {"max_time": s/mois, "max_price": €/mois} -> les solutions qui
    dépassent sont écartées (slide 110 : optimiser le CO2 sous contraintes de temps et de budget).
    Renvoie la liste des solutions triée par CO2 des requêtes (le moins polluant en premier)."""
    constraints = constraints or {}
    solutions = []
    for db in dbs:
        for sharding in all_shardings(sharding_candidates(db, queries)):
            g, details = evaluate(db, queries, sharding, params, server)
            if g["time"] > constraints.get("max_time", float("inf")):
                continue
            if g["price"] > constraints.get("max_price", float("inf")):
                continue
            solutions.append({"db": db.name, "sharding": sharding, "cost": g, "details": details})
    solutions.sort(key=lambda s: s["cost"]["co2_queries"])
    return solutions
