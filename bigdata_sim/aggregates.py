"""
Homework 4.2 : opérateurs d'agrégation (GROUP BY), avec ou sans sharding (slides 98 à 100).
Un agrégat se fait en 3 phases :
  1. Map     : chaque serveur filtre ses documents (même calcul que filter_op) ;
  2. Shuffle : chaque serveur envoie ses paires (clé de groupe, valeur partielle) au serveur
               chargé de cette clé (sauf si la collection est shardée sur la clé de groupe) ;
  3. Reduce  : chaque groupe est agrégé, puis les résultats reviennent à l'application.
"""
from .model import KEY_SIZE, TYPE_SIZES
from .costs import (time_cost, carbon_cost, price_cost, shuffle_volume, reduce_volume,
                    vol_network_aggregate)
from .operators import filter_op, keys_size


def aggregate_op(db, coll_name, group_keys, agg_keys, output_keys, S, shuffle_needed, params,
                 filter_keys=None, selectivity=None, nb_groups=None):
    """Agrégat sur une collection.
    - group_keys  : clés du GROUP BY
    - agg_keys    : clés agrégées (ex. ["quantity"] pour SUM(quantity))
    - output_keys : clés renvoyées pour chaque groupe (les clés de groupe + éventuellement d'autres)
    - S           : nombre de serveurs qui travaillent
    - shuffle_needed : False si la collection est shardée sur la clé de groupe (slide 99)
    - filter_keys / selectivity : filtre optionnel (WHERE), comme pour filter_op
    - nb_groups   : nombre de groupes, sinon nb de valeurs distinctes de la clé de groupe"""
    filter_keys = filter_keys or []

    # 1. Map : on réutilise le filtre pour savoir combien de lignes et de documents sont lus
    f = filter_op(db, coll_name, filter_keys, group_keys + agg_keys, S, params, selectivity)
    nb_lines = f["nb_res"]            # lignes qui passent le filtre (ex. 4.10^9 OrderLine pour Q6)
    nb_docs_read = f["nb_docs_read"]  # documents lus pour les obtenir

    # Nombre de groupes = résultats de l'agrégat
    if nb_groups is None:
        nb_groups = 1
        for k in group_keys:
            nb_groups *= db.stats["distinct_values"][k]
        nb_groups = min(nb_groups, nb_lines)

    size_query = keys_size(db, coll_name, filter_keys + group_keys)
    # Une ligne de résultat = les clés de sortie + une valeur numérique par agrégat (ex. NB = SUM(quantity))
    size_msg = keys_size(db, coll_name, output_keys) + len(agg_keys) * (KEY_SIZE + TYPE_SIZES["number"])
    size_doc = db.document_size(coll_name)

    # 2. Shuffle (slide 98) : chaque serveur envoie une paire par clé de groupe qu'il possède.
    #    Moyenne = nb clés par serveur x nb serveurs ; 0 si sharding sur la clé de groupe (slide 99).
    keys_per_server = min(nb_groups, nb_lines / S)
    shuffle = shuffle_volume(keys_per_server, S, shuffle_needed)

    # 3. Reduce (slide 100) : reduce = nb docs x taille x 2 (lecture + écriture)
    #    - local  : les documents lus par le serveur
    #    - global : les paires reçues par le shuffle
    index = params["index_size"] if filter_keys else 0   # sans filtre, on lit tout : pas d'index
    reduce_local = reduce_volume(nb_docs_read / S, size_doc)
    reduce_global = reduce_volume(shuffle / S, size_msg)
    ram_max = index + reduce_local + reduce_global       # un serveur
    ram_total = S * ram_max                              # tous les serveurs

    net = vol_network_aggregate(S, size_query, shuffle, nb_groups, size_msg)
    return {
        "S": S,
        "nb_res": nb_groups,
        "size_msg": size_msg,
        "size_res": nb_groups * size_msg,
        "nb_docs_read": nb_docs_read,
        "nb_lines": nb_lines,
        "shuffle": shuffle,
        "reduce_local": reduce_local,
        "reduce_global": reduce_global,
        "vol_network": net,
        "vol_ram_max": ram_max,
        "vol_ram_total": ram_total,
        "time": time_cost(net, ram_max, params),
        "co2": carbon_cost(net, ram_total, params),
        "price": price_cost(net, params),
    }


def aggregate_with_sharding(db, coll_name, group_keys, agg_keys, output_keys, params,
                            filter_keys=None, selectivity=None, nb_groups=None):
    """La collection est shardée sur la clé de groupe : chaque groupe est entier sur un serveur,
    donc pas de shuffle (slide 99). Tous les serveurs travaillent (le filtre éventuel ne porte
    pas sur la clé de sharding)."""
    S = db.stats["servers"]
    return aggregate_op(db, coll_name, group_keys, agg_keys, output_keys, S, False, params,
                        filter_keys, selectivity, nb_groups)


def aggregate_without_sharding(db, coll_name, group_keys, agg_keys, output_keys, params,
                               filter_keys=None, selectivity=None, nb_groups=None,
                               filter_on_sharding_key=False):
    """La collection n'est pas shardée sur la clé de groupe : il faut un shuffle (slide 98).
    Si le filtre porte sur la clé de sharding (ex. Q7 avec OrderLine shardée sur IDC),
    un seul serveur travaille (S = 1)."""
    S = 1 if filter_on_sharding_key else db.stats["servers"]
    return aggregate_op(db, coll_name, group_keys, agg_keys, output_keys, S, True, params,
                        filter_keys, selectivity, nb_groups)


def limit(result, k):
    """ORDER BY ... LIMIT k, fait par l'application sur les résultats reçus (tri en RAM, négligeable).
    Sert à ne faire la jointure (nested loop) que sur les k premiers résultats."""
    r = dict(result)
    r["nb_res"] = min(k, result["nb_res"])
    r["size_res"] = r["nb_res"] * r["size_msg"]
    return r
