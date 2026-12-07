"""
Chapitre 5 : traduire une requête en suite d'opérateurs.

Une requête est décrite au niveau du modèle entité-relation (comme en SQL), sans savoir comment
la base est dénormalisée. Les attributs sont écrits "Entité.clé" :
  {"select": ["Product.name", "Stock.quantity"], "where": ["Stock.IDW"],
   "join": ["Stock.IDP", "Product.IDP"],                       (optionnel)
   "group_by": ["OrderLine.IDP"], "aggregate": ["OrderLine.quantity"],   (optionnel)
   "selectivity": {"brand": 0.0005}, "nb_groups": 20, "limit": 100}       (optionnels)

Pour une base donnée, on cherche dans quelle collection se trouve chaque entité, puis on choisit :
  - un filtre si tout est dans la même collection ;
  - un nested loop si la requête touche deux collections ;
  - un agrégat (+ limit, + nested loop si besoin) s'il y a un GROUP BY.
"Avec" ou "sans sharding" dépend des clés de sharding choisies : sharding = {collection: clé}.
"""
from .operators import (filter_with_sharding, filter_without_sharding,
                        nested_loop_with_sharding, nested_loop_without_sharding)
from .aggregates import aggregate_with_sharding, aggregate_without_sharding, limit


def split(attr):
    """"Stock.IDW" -> ("Stock", "IDW")."""
    entity, key = attr.split(".")
    return entity, key


# ==========================================
# OÙ EST UNE ENTITÉ DANS UNE BASE ?
# ==========================================

def contains_entity(fields, entity):
    """True si l'entité est imbriquée quelque part dans ces champs (objet ou tableau)."""
    for f in fields:
        if f.name == entity and f.kind in ("object", "array"):
            return True
        if f.kind == "object" and contains_entity(f.children, entity):
            return True
        if f.kind == "array" and f.item.kind == "object" and contains_entity(f.item.children, entity):
            return True
    return False


def entity_collection(db, entity):
    """Collection qui contient une entité : la collection qui porte son nom,
    sinon celle qui l'imbrique (ex. Product en DB3 -> Stock, Stock en DB2 -> Product)."""
    if entity in db.collections:
        return entity
    for name, coll in db.collections.items():
        if contains_entity(coll.fields, entity):
            return name
    raise KeyError(f"L'entité '{entity}' n'existe pas dans {db.name}")


def keys_in(db, attrs, coll_name):
    """Clés des attributs dont l'entité se trouve dans coll_name."""
    return [split(a)[1] for a in attrs if entity_collection(db, split(a)[0]) == coll_name]


# ==========================================
# TRADUCTION
# ==========================================

def run_filter(db, coll_name, where_keys, output_keys, sharding, params, selectivity):
    """Filtre avec sharding si la clé de sharding de la collection est dans le WHERE."""
    shard = sharding.get(coll_name)
    if shard in where_keys:
        r = filter_with_sharding(db, coll_name, where_keys, output_keys, params, selectivity)
        return r, f"filtre avec sharding sur {coll_name} (#{shard})"
    r = filter_without_sharding(db, coll_name, where_keys, output_keys, params, selectivity)
    return r, f"filtre sans sharding sur {coll_name} (#{shard})"


def run_join(db, outer, coll2, join_key, output_keys2, sharding, params):
    """Nested loop avec sharding si coll2 est shardée sur la clé de jointure."""
    if sharding.get(coll2) == join_key:
        r = nested_loop_with_sharding(db, outer, coll2, join_key, output_keys2, params)
        return r, f"nested loop avec sharding sur {coll2} (#{join_key})"
    r = nested_loop_without_sharding(db, outer, coll2, join_key, output_keys2, params)
    return r, f"nested loop sans sharding sur {coll2} (#{sharding.get(coll2)})"


def translate(db, query, sharding, params):
    """Calcule le coût d'une requête sur une base. Renvoie (résultat, liste des étapes du plan)."""
    if "group_by" in query:
        return translate_aggregate(db, query, sharding, params)

    where = query.get("where", [])
    select = query.get("select", [])
    selectivity = query.get("selectivity")
    where_keys = [split(a)[1] for a in where]

    # Collections touchées, celle du WHERE en premier
    colls = []
    for attr in where + select:
        c = entity_collection(db, split(attr)[0])
        if c not in colls:
            colls.append(c)

    if len(colls) == 1:
        # Tout est dans la même collection : la jointure éventuelle est déjà faite (dénormalisation)
        r, step = run_filter(db, colls[0], where_keys, [split(a)[1] for a in select], sharding, params,
                             selectivity)
        return r, [step]

    if len(colls) == 2:
        c1, c2 = colls
        join_key = split(query["join"][0])[1]
        # C1 doit aussi renvoyer la clé de jointure pour faire les recherches dans C2
        out1 = keys_in(db, select, c1)
        if join_key not in out1:
            out1.append(join_key)
        outer, step1 = run_filter(db, c1, where_keys, out1, sharding, params, selectivity)
        r, step2 = run_join(db, outer, c2, join_key, keys_in(db, select, c2), sharding, params)
        return r, [step1, step2]

    raise ValueError(f"{query.get('name')} : plus de 2 collections, non géré")


def translate_aggregate(db, query, sharding, params):
    """GROUP BY : agrégat sur la collection des lignes, puis LIMIT, puis jointure si
    des clés du SELECT sont dans une autre collection."""
    group_keys = [split(a)[1] for a in query["group_by"]]
    agg_keys = [split(a)[1] for a in query["aggregate"]]
    where_keys = [split(a)[1] for a in query.get("where", [])]
    select = query.get("select", [])
    coll = entity_collection(db, split(query["group_by"][0])[0])

    # Clés renvoyées avec chaque groupe : clés de groupe + clés du SELECT dans la même collection
    output = group_keys + [k for k in keys_in(db, select, coll) if k not in group_keys]
    rest = [a for a in select if entity_collection(db, split(a)[0]) != coll]

    shard = sharding.get(coll)
    if shard in group_keys:
        r = aggregate_with_sharding(db, coll, group_keys, agg_keys, output, params,
                                    filter_keys=where_keys or None, selectivity=query.get("selectivity"),
                                    nb_groups=query.get("nb_groups"))
        steps = [f"agrégat sans shuffle sur {coll} (#{shard})"]
    else:
        on_shard = shard in where_keys
        r = aggregate_without_sharding(db, coll, group_keys, agg_keys, output, params,
                                       filter_keys=where_keys or None, selectivity=query.get("selectivity"),
                                       nb_groups=query.get("nb_groups"), filter_on_sharding_key=on_shard)
        steps = [f"agrégat avec shuffle sur {coll} (#{shard}" + (", 1 serveur)" if on_shard else ")")]

    if "limit" in query:
        r = limit(r, query["limit"])
        steps.append(f"limit {query['limit']}")

    if rest:
        coll2 = entity_collection(db, split(rest[0])[0])
        r, step = run_join(db, r, coll2, group_keys[0], [split(a)[1] for a in rest], sharding, params)
        steps.append(step)
    return r, steps
