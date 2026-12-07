"""Répond aux sections 3.1, 3.2 et 4.1 : coûts des requêtes Q1 à Q7 sur DB1 à DB5.
Pour chaque requête, on affiche le tableau du sujet :
Database | Sharding keys | Index | Algo | time | carbon footprint | price"""
from bigdata_sim import (load_database, load_cost_params,
                         filter_with_sharding, filter_without_sharding,
                         nested_loop_with_sharding, nested_loop_without_sharding,
                         aggregate_with_sharding, aggregate_without_sharding, limit)

params = load_cost_params("cost_params.json")
db = {i: load_database(f"schema/db{i}.json", "stats.json") for i in range(1, 6)}

# Q2 / Q5 : le sujet donne 50 produits Apple (au lieu de 10^5 / 5 000 = 20 en moyenne)
APPLE = {"brand": 50 / 100000}


def show(query, db_name, sharding, index, algo, r):
    """index = index local nécessaire sur chaque serveur (colonne "Index" du sujet)."""
    print(f"{query:<3} {db_name:<4} {sharding:<26} {index:<26} {algo:<38} {r['nb_res']:>13,.0f}"
          f" {r['vol_network'] / 1e6:>12,.3f} {r['time']:>12,.4f} {r['co2']:>12,.6f} {r['price']:>12,.7f}")


def header(title):
    print(f"\n=== {title} ===")
    print(f"{'Q':<3} {'DB':<4} {'Sharding':<26} {'Index':<26} {'Algo':<38} {'nb résultats':>13}"
          f" {'réseau (MB)':>12} {'temps (s)':>12} {'CO2 (kg)':>12} {'prix (€)':>12}")


if __name__ == "__main__":
    # ---------- Q1 : stock d'un produit dans un entrepôt ----------
    header("Q1 : SELECT quantity, location FROM Stock WHERE IDP = $IDP AND IDW = $IDW")
    out = ["quantity", "location"]
    for i in (1, 4, 5):
        show("Q1", f"DB{i}", "St #IDP", "(IDP, IDW)", "Shard + Index",
             filter_with_sharding(db[i], "Stock", ["IDP", "IDW"], out, params))
        show("Q1", f"DB{i}", "St #_id (autre clé)", "(IDP, IDW)", "Broadcast + Index",
             filter_without_sharding(db[i], "Stock", ["IDP", "IDW"], out, params))
    # DB2 : le stock est dans un tableau du produit
    show("Q1", "DB2", "Prod #IDP", "IDP", "Shard + Index",
         filter_with_sharding(db[2], "Product", ["IDP", "IDW"], out, params))
    show("Q1", "DB2", "Prod #brand", "IDP", "Broadcast + Index",
         filter_without_sharding(db[2], "Product", ["IDP", "IDW"], out, params))
    # DB3 : IDP est dans le Product imbriqué
    show("Q1", "DB3", "St #Product.IDP", "(Product.IDP, IDW)", "Shard + Index",
         filter_with_sharding(db[3], "Stock", ["IDP", "IDW"], out, params))
    show("Q1", "DB3", "St #_id (autre clé)", "(Product.IDP, IDW)", "Broadcast + Index",
         filter_without_sharding(db[3], "Stock", ["IDP", "IDW"], out, params))

    # ---------- Q2 : produits d'une marque ----------
    header("Q2 : SELECT name, price FROM Product WHERE brand = 'Apple'")
    out = ["name", "price"]
    for i in (1, 2, 5):
        show("Q2", f"DB{i}", "Prod #brand", "brand", "Shard + Index",
             filter_with_sharding(db[i], "Product", ["brand"], out, params, APPLE))
        show("Q2", f"DB{i}", "Prod #IDP", "brand", "Broadcast + Index",
             filter_without_sharding(db[i], "Product", ["brand"], out, params, APPLE))
    # DB3 / DB4 : pas de collection Product, on filtre le produit imbriqué (avec doublons)
    show("Q2", "DB3", "St #Product.brand", "Product.brand", "Shard + Index (doublons)",
         filter_with_sharding(db[3], "Stock", ["brand"], out, params, APPLE))
    show("Q2", "DB3", "St #Product.IDP", "Product.brand", "Broadcast + Index (doublons)",
         filter_without_sharding(db[3], "Stock", ["brand"], out, params, APPLE))
    show("Q2", "DB4", "OL #Product.brand", "Product.brand", "Shard + Index (doublons)",
         filter_with_sharding(db[4], "OrderLine", ["brand"], out, params, APPLE))
    show("Q2", "DB4", "OL #IDC", "Product.brand", "Broadcast + Index (doublons)",
         filter_without_sharding(db[4], "OrderLine", ["brand"], out, params, APPLE))

    # ---------- Q3 : lignes de commande d'une date ----------
    header("Q3 : SELECT IDP, quantity FROM OrderLine WHERE date = $date")
    out = ["IDP", "quantity"]
    for i in (1, 2, 3, 4):
        show("Q3", f"DB{i}", "OL #date", "date", "Shard + Index",
             filter_with_sharding(db[i], "OrderLine", ["date"], out, params))
        show("Q3", f"DB{i}", "OL #IDC", "date", "Broadcast + Index",
             filter_without_sharding(db[i], "OrderLine", ["date"], out, params))
    # DB5 : les commandes sont dans un tableau du produit, on ne peut pas sharder sur date
    show("Q3", "DB5", "Prod #IDP", "OrderLine.date (multiclé)", "Broadcast + Index (tableau)",
         filter_without_sharding(db[5], "Product", ["date"], out, params))

    # ---------- Q4 : stock d'un entrepôt (jointure Stock -> Product) ----------
    header("Q4 : SELECT P.name, S.quantity FROM Stock S JOIN Product P ON S.IDP = P.IDP WHERE S.IDW = $IDW")
    for i in (1, 5):
        outer = filter_with_sharding(db[i], "Stock", ["IDW"], ["IDP", "quantity"], params)
        show("Q4", f"DB{i}", "St #IDW, Prod #IDP", "St : IDW / Prod : IDP", "Nested loop avec sharding",
             nested_loop_with_sharding(db[i], outer, "Product", "IDP", ["name"], params))
        outer = filter_without_sharding(db[i], "Stock", ["IDW"], ["IDP", "quantity"], params)
        show("Q4", f"DB{i}", "St #IDP, Prod #brand", "St : IDW / Prod : IDP", "Nested loop sans sharding",
             nested_loop_without_sharding(db[i], outer, "Product", "IDP", ["name"], params))
    # DB2 : le stock est dans le produit, la jointure est déjà faite (filtre sur le tableau)
    show("Q4", "DB2", "Prod #IDP", "Stock.IDW (multiclé)", "Broadcast + Index (tableau)",
         filter_without_sharding(db[2], "Product", ["IDW"], ["name", "quantity"], params))
    # DB3 : le produit est dans le stock, la jointure est déjà faite
    show("Q4", "DB3", "St #IDW", "IDW", "Shard + Index",
         filter_with_sharding(db[3], "Stock", ["IDW"], ["name", "quantity"], params))
    show("Q4", "DB3", "St #Product.IDP", "IDW", "Broadcast + Index",
         filter_without_sharding(db[3], "Stock", ["IDW"], ["name", "quantity"], params))
    # DB4 : pas de collection Product, il faut aller chercher le nom dans OrderLine (doublons)
    outer = filter_with_sharding(db[4], "Stock", ["IDW"], ["IDP", "quantity"], params)
    show("Q4", "DB4", "St #IDW, OL #Product.IDP", "St : IDW / OL : Product.IDP",
         "Nested loop avec sharding (doublons)",
         nested_loop_with_sharding(db[4], outer, "OrderLine", "IDP", ["name"], params))

    # ---------- Q5 : répartition des produits Apple dans les entrepôts ----------
    header("Q5 : SELECT P.name, P.price, S.IDW, S.quantity FROM Product P JOIN Stock S ... WHERE brand = 'Apple'")
    for i in (1, 5):
        outer = filter_with_sharding(db[i], "Product", ["brand"], ["IDP", "name", "price"], params, APPLE)
        show("Q5", f"DB{i}", "Prod #brand, St #IDP", "Prod : brand / St : IDP", "Nested loop avec sharding",
             nested_loop_with_sharding(db[i], outer, "Stock", "IDP", ["IDW", "quantity"], params))
        outer = filter_without_sharding(db[i], "Product", ["brand"], ["IDP", "name", "price"], params, APPLE)
        show("Q5", f"DB{i}", "Prod #IDP, St #IDW", "Prod : brand / St : IDP", "Nested loop sans sharding",
             nested_loop_without_sharding(db[i], outer, "Stock", "IDP", ["IDW", "quantity"], params))
    # DB2 : les stocks sont dans le produit
    out = ["name", "price", "IDW", "quantity"]
    show("Q5", "DB2", "Prod #brand", "brand", "Shard + Index",
         filter_with_sharding(db[2], "Product", ["brand"], out, params, APPLE))
    show("Q5", "DB2", "Prod #IDP", "brand", "Broadcast + Index",
         filter_without_sharding(db[2], "Product", ["brand"], out, params, APPLE))
    # DB3 : le produit est dans chaque stock
    show("Q5", "DB3", "St #Product.brand", "Product.brand", "Shard + Index",
         filter_with_sharding(db[3], "Stock", ["brand"], out, params, APPLE))
    show("Q5", "DB3", "St #IDW", "Product.brand", "Broadcast + Index",
         filter_without_sharding(db[3], "Stock", ["brand"], out, params, APPLE))
    # DB4 : pas de collection Product, on part des OrderLine Apple (doublons)
    outer = filter_with_sharding(db[4], "OrderLine", ["brand"], ["IDP", "name", "price"], params, APPLE)
    show("Q5", "DB4", "OL #Product.brand, St #IDP", "OL : Product.brand / St : IDP",
         "Nested loop avec sharding (doublons)",
         nested_loop_with_sharding(db[4], outer, "Stock", "IDP", ["IDW", "quantity"], params))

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
