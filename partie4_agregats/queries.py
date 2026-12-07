"""Répond à la section 4.1 : coûts des requêtes d'agrégation Q6 et Q7 sur DB1 à DB5.
Même tableau que pour la partie 3 : Database | Sharding keys | Index | Algo | time | carbon footprint | price
Lancer depuis la racine du projet : python -m partie4_agregats.queries"""
from bigdata_sim import nested_loop_with_sharding, aggregate_with_sharding, aggregate_without_sharding, limit

# Mêmes bases, mêmes paramètres et même affichage que la partie 3
from partie3_filtres_jointures.queries import db, params, show, header


if __name__ == "__main__":
    # ---------- Q6 : les 100 produits les plus commandés (agrégat + jointure) ----------
    # Le texte du sujet dit "les 100 produits les plus commandés" mais le SQL dit LIMIT 1 : on garde 100.
    # L'agrégat lit toute la collection OrderLine : pas d'index utile pour lui.
    header("Q6 : SELECT P.name, P.price, SUM(O.quantity) ... GROUP BY O.IDP ORDER BY NB DESC LIMIT 100")
    for i in (1, 2):
        agg = aggregate_with_sharding(db[i], "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
        show("Q6", f"DB{i}", "OL #IDP, Prod #IDP", "OL : aucun / Prod : IDP", "Map/Reduce sans shuffle + NL",
             nested_loop_with_sharding(db[i], limit(agg, 100), "Product", "IDP", ["name", "price"], params))
        agg = aggregate_without_sharding(db[i], "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
        show("Q6", f"DB{i}", "OL #IDC, Prod #IDP", "OL : aucun / Prod : IDP", "Map/Reduce avec shuffle + NL",
             nested_loop_with_sharding(db[i], limit(agg, 100), "Product", "IDP", ["name", "price"], params))
    # DB3 : pas de collection Product, le nom est dans Stock.Product (200 doublons par produit)
    agg = aggregate_with_sharding(db[3], "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
    show("Q6", "DB3", "OL #IDP, St #Product.IDP", "OL : aucun / St : Product.IDP",
         "Map/Reduce sans shuffle + NL (doublons)",
         nested_loop_with_sharding(db[3], limit(agg, 100), "Stock", "IDP", ["name", "price"], params))
    # DB4 : le produit est dans chaque commande, pas besoin de jointure
    show("Q6", "DB4", "OL #Product.IDP", "aucun", "Map/Reduce sans shuffle",
         limit(aggregate_with_sharding(db[4], "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"],
                                       params), 100))
    show("Q6", "DB4", "OL #IDC", "aucun", "Map/Reduce avec shuffle",
         limit(aggregate_without_sharding(db[4], "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"],
                                          params), 100))
    # DB5 : les commandes sont dans le produit, chaque groupe = un document Product
    show("Q6", "DB5", "Prod #IDP", "aucun", "Map/Reduce sans shuffle",
         limit(aggregate_with_sharding(db[5], "Product", ["IDP"], ["quantity"], ["IDP", "name", "price"],
                                       params), 100))

    # ---------- Q7 : produit le plus commandé par le client 125 ----------
    # Sujet : un client commande 20 produits différents -> 20 groupes (au lieu de 400 lignes / 400 groupes)
    header("Q7 : SELECT P.name, P.price, SUM(O.quantity) ... WHERE O.IDC = 125 GROUP BY O.IDP LIMIT 1")
    for i in (1, 2):
        agg = aggregate_without_sharding(db[i], "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                         filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)
        show("Q7", f"DB{i}", "OL #IDC, Prod #IDP", "OL : IDC / Prod : IDP", "Shard + Map/Reduce + NL",
             nested_loop_with_sharding(db[i], limit(agg, 1), "Product", "IDP", ["name", "price"], params))
        agg = aggregate_with_sharding(db[i], "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                      filter_keys=["IDC"], nb_groups=20)
        show("Q7", f"DB{i}", "OL #IDP, Prod #IDP", "OL : IDC / Prod : IDP", "Map/Reduce sans shuffle + NL",
             nested_loop_with_sharding(db[i], limit(agg, 1), "Product", "IDP", ["name", "price"], params))
    # DB3 : pas de collection Product, le nom est dans Stock.Product
    agg = aggregate_without_sharding(db[3], "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                     filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)
    show("Q7", "DB3", "OL #IDC, St #Product.IDP", "OL : IDC / St : Product.IDP", "Shard + Map/Reduce + NL",
         nested_loop_with_sharding(db[3], limit(agg, 1), "Stock", "IDP", ["name", "price"], params))
    # DB4 : le produit est dans chaque commande, pas besoin de jointure
    show("Q7", "DB4", "OL #IDC", "IDC", "Shard + Map/Reduce",
         limit(aggregate_without_sharding(db[4], "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"],
                                          params, filter_keys=["IDC"], nb_groups=20,
                                          filter_on_sharding_key=True), 1))
    show("Q7", "DB4", "OL #Product.IDP", "IDC", "Map/Reduce sans shuffle",
         limit(aggregate_with_sharding(db[4], "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"],
                                       params, filter_keys=["IDC"], nb_groups=20), 1))
    # DB5 : IDC est dans le tableau Product.OrderLine[] : on ne peut pas sharder dessus
    show("Q7", "DB5", "Prod #IDP", "OrderLine.IDC (multiclé)", "Map/Reduce sans shuffle (tableau)",
         limit(aggregate_with_sharding(db[5], "Product", ["IDP"], ["quantity"], ["IDP", "name", "price"],
                                       params, filter_keys=["IDC"], nb_groups=20), 1))
