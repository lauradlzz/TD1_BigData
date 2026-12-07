"""PDF de la partie 3 : requêtes de filtre et de jointure (sections 3.1, 3.2, homework 3.3).
Chaque ligne du tableau est recalculée étape par étape et comparée au résultat des opérateurs."""
import math

from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, Spacer, CondPageBreak

from pdf_lib import (S, story, h1, h2, h3, p, bullets, c, code, code_flowable, src, table, table_flowable,
                     note, quote, qa_list, fmt, num, num_html, flow_diagram, CALC_BG, INP, OBJ, OUT)

TITLE = "Partie 3 — Requêtes de filtre et de jointure"
SUBTITLE = ("Sections 3.1, 3.2 et 3.3 du sujet : modèle de coût du cours, opérateurs de filtre et de nested "
            "loop avec ou sans sharding, coût de Q1 à Q5 sur DB1 à DB5")
OUTPUT = "partie3_filtres_jointures/explication.pdf"

APPLE = {"brand": 50 / 100000}
Q1_F, Q1_O = ["IDP", "IDW"], ["quantity", "location"]
Q2_F, Q2_O = ["brand"], ["name", "price"]
Q3_F, Q3_O = ["date"], ["IDP", "quantity"]
Q5_O = ["name", "price", "IDW", "quantity"]


def F(db, mode, coll, fk, ok, shard, index, algo, why, sel=None, same_as=None):
    return dict(type="filter", db=db, mode=mode, coll=coll, fk=fk, ok=ok, sel=sel, shard=shard,
                index=index, algo=algo, why=why, same_as=same_as)


def NL(db, mode, outer, inner, shard, index, algo, why):
    return dict(type="nl", db=db, mode=mode, outer=outer, inner=inner, shard=shard, index=index,
                algo=algo, why=why, same_as=None)


# Mêmes cas que partie3_filtres_jointures/queries.py
CASES = {
    "Q1": [
        F(1, "with", "Stock", Q1_F, Q1_O, "St #IDP", "(IDP, IDW)", "Shard + Index",
          "Stock est shardée sur IDP, qui fait partie du WHERE : le routeur sait directement sur quel serveur "
          "se trouve le produit."),
        F(1, "without", "Stock", Q1_F, Q1_O, "St #_id (autre clé)", "(IDP, IDW)", "Broadcast + Index",
          "Même requête, mais Stock est shardée sur une clé absente du WHERE (par ex. _id) : le routeur ne sait "
          "pas où est le document et interroge tous les serveurs."),
        F(2, "with", "Product", Q1_F, Q1_O, "Prod #IDP", "IDP", "Shard + Index",
          "En DB2 il n'y a plus de collection Stock : les stocks sont dans un tableau de Product. Product est "
          "shardée sur IDP, donc 1 serveur ; mais ce serveur lit le document Product entier (avec ses 200 stocks) "
          "pour en extraire un seul élément."),
        F(2, "without", "Product", Q1_F, Q1_O, "Prod #brand", "IDP", "Broadcast + Index",
          "Product est shardée sur brand (choix favorable à Q2) : IDP n'est plus la clé de sharding, la requête "
          "est diffusée."),
        F(3, "with", "Stock", Q1_F, Q1_O, "St #Product.IDP", "(Product.IDP, IDW)", "Shard + Index",
          "En DB3 le produit est imbriqué dans le stock : IDP est dans Stock.Product. On peut sharder sur "
          "Product.IDP car c'est un objet imbriqué (pas un tableau)."),
        F(3, "without", "Stock", Q1_F, Q1_O, "St #_id (autre clé)", "(Product.IDP, IDW)", "Broadcast + Index",
          "Stock shardée sur une autre clé : diffusion à tous les serveurs."),
        F(4, "with", "Stock", Q1_F, Q1_O, "St #IDP", "(IDP, IDW)", "Shard + Index", "", same_as="DB1"),
        F(4, "without", "Stock", Q1_F, Q1_O, "St #_id (autre clé)", "(IDP, IDW)", "Broadcast + Index", "",
          same_as="DB1"),
        F(5, "with", "Stock", Q1_F, Q1_O, "St #IDP", "(IDP, IDW)", "Shard + Index", "", same_as="DB1"),
        F(5, "without", "Stock", Q1_F, Q1_O, "St #_id (autre clé)", "(IDP, IDW)", "Broadcast + Index", "",
          same_as="DB1"),
    ],
    "Q2": [
        F(1, "with", "Product", Q2_F, Q2_O, "Prod #brand", "brand", "Shard + Index",
          "Product est shardée sur brand : les 50 produits Apple sont tous sur le même serveur.", APPLE),
        F(1, "without", "Product", Q2_F, Q2_O, "Prod #IDP", "brand", "Broadcast + Index",
          "Product est shardée sur IDP (choix favorable à Q1 et Q4) : la requête est diffusée.", APPLE),
        F(2, "with", "Product", Q2_F, Q2_O, "Prod #brand", "brand", "Shard + Index",
          "Même requête qu'en DB1, mais chaque Product contient ses 200 stocks : on lit des documents 23 fois "
          "plus gros pour la même réponse.", APPLE),
        F(2, "without", "Product", Q2_F, Q2_O, "Prod #IDP", "brand", "Broadcast + Index",
          "Diffusion, avec les gros documents de DB2.", APPLE),
        F(3, "with", "Stock", Q2_F, Q2_O, "St #Product.brand", "Product.brand", "Shard + Index (doublons)",
          "Pas de collection Product en DB3 : on filtre les stocks sur Product.brand. Chaque produit Apple apparaît "
          "dans ses 200 stocks : 10 000 résultats (doublons) pour 50 produits.", APPLE),
        F(3, "without", "Stock", Q2_F, Q2_O, "St #Product.IDP", "Product.brand", "Broadcast + Index (doublons)",
          "Stock shardée sur Product.IDP : diffusion.", APPLE),
        F(4, "with", "OrderLine", Q2_F, Q2_O, "OL #Product.brand", "Product.brand", "Shard + Index (doublons)",
          "Pas de collection Product en DB4 : on filtre les commandes sur Product.brand. Chaque produit Apple "
          "apparaît dans ses 40 000 commandes : 2 000 000 résultats. Un produit jamais commandé n'apparaît pas.",
          APPLE),
        F(4, "without", "OrderLine", Q2_F, Q2_O, "OL #IDC", "Product.brand", "Broadcast + Index (doublons)",
          "OrderLine shardée sur IDC : diffusion.", APPLE),
        F(5, "with", "Product", Q2_F, Q2_O, "Prod #brand", "brand", "Shard + Index",
          "Chaque Product contient ses 40 000 commandes (13,4 MB) : lire 50 produits revient à lire 673 MB pour 50 "
          "noms et prix.", APPLE),
        F(5, "without", "Product", Q2_F, Q2_O, "Prod #IDP", "brand", "Broadcast + Index",
          "Diffusion : la lecture est répartie entre les serveurs (temps plus faible), mais le volume total lu "
          "reste énorme, plus les 1 000 index.", APPLE),
    ],
    "Q3": [
        F(1, "with", "OrderLine", Q3_F, Q3_O, "OL #date", "date", "Shard + Index",
          "OrderLine shardée sur date : un seul serveur contient toutes les commandes du jour (365 valeurs pour "
          "1 000 serveurs : 635 serveurs vides). Ce serveur lit 3,9 GB à lui seul : point chaud."),
        F(1, "without", "OrderLine", Q3_F, Q3_O, "OL #IDC", "date", "Broadcast + Index",
          "OrderLine shardée sur IDC : diffusion, chaque serveur lit ~11 000 commandes en parallèle."),
        F(2, "with", "OrderLine", Q3_F, Q3_O, "OL #date", "date", "Shard + Index", "", same_as="DB1"),
        F(2, "without", "OrderLine", Q3_F, Q3_O, "OL #IDC", "date", "Broadcast + Index", "", same_as="DB1"),
        F(3, "with", "OrderLine", Q3_F, Q3_O, "OL #date", "date", "Shard + Index", "", same_as="DB1"),
        F(3, "without", "OrderLine", Q3_F, Q3_O, "OL #IDC", "date", "Broadcast + Index", "", same_as="DB1"),
        F(4, "with", "OrderLine", Q3_F, Q3_O, "OL #date", "date", "Shard + Index",
          "OrderLine contient le Product imbriqué (1 524 B au lieu de 356 B) : même réseau, mais plus de 4 fois "
          "plus de RAM lue. IDP est lu dans OrderLine.Product.IDP."),
        F(4, "without", "OrderLine", Q3_F, Q3_O, "OL #IDC", "date", "Broadcast + Index",
          "Diffusion, avec les gros documents OrderLine de DB4."),
        F(5, "without", "Product", Q3_F, Q3_O, "Prod #IDP", "OrderLine.date (multiclé)", "Broadcast + Index (tableau)",
          "Les commandes sont dans Product.OrderLine[] : impossible de sharder sur date. Chaque produit a ~110 "
          "commandes par jour (40 000 / 365) : les 10<super>5</super> produits (13,4 MB chacun) sont lus."),
    ],
    "Q4": [
        NL(1, "with", dict(coll="Stock", fk=["IDW"], ok=["IDP", "quantity"], sel=None),
           dict(coll="Product", join="IDP", ok=["name"]), "St #IDW, Prod #IDP", "St : IDW / Prod : IDP",
           "Nested loop avec sharding",
           "Stock shardée sur IDW (le filtre touche 1 serveur, qui a les 100 000 stocks de l'entrepôt) et Product "
           "sur IDP (chacune des 100 000 recherches touche 1 serveur)."),
        NL(1, "without", dict(coll="Stock", fk=["IDW"], ok=["IDP", "quantity"], sel=None),
           dict(coll="Product", join="IDP", ok=["name"]), "St #IDP, Prod #brand", "St : IDW / Prod : IDP",
           "Nested loop sans sharding",
           "Stock shardée sur IDP et Product sur brand : le filtre et les 100 000 recherches sont diffusés."),
        F(2, "without", "Product", ["IDW"], ["name", "quantity"], "Prod #IDP", "Stock.IDW (multiclé)",
          "Broadcast + Index (tableau)",
          "Les stocks sont dans Product : la jointure est déjà faite. On filtre sur Stock.IDW (dans un tableau, "
          "pas de sharding possible) ; chaque produit a un stock dans chaque entrepôt, les 10<super>5</super> "
          "produits sont lus."),
        F(3, "with", "Stock", ["IDW"], ["name", "quantity"], "St #IDW", "IDW", "Shard + Index",
          "Le produit est dans chaque stock : un simple filtre sur IDW suffit (slide 95 : S + C3')."),
        F(3, "without", "Stock", ["IDW"], ["name", "quantity"], "St #Product.IDP", "IDW", "Broadcast + Index",
          "Stock shardée sur Product.IDP : diffusion."),
        NL(4, "with", dict(coll="Stock", fk=["IDW"], ok=["IDP", "quantity"], sel=None),
           dict(coll="OrderLine", join="IDP", ok=["name"]), "St #IDW, OL #Product.IDP",
           "St : IDW / OL : Product.IDP", "Nested loop avec sharding (doublons)",
           "Pas de collection Product en DB4 : pour chaque stock, on cherche le nom dans OrderLine. Chaque "
           "recherche renvoie les 40 000 commandes du produit : doublons massifs (en pratique, on ajouterait un "
           "limit 1)."),
        NL(5, "with", dict(coll="Stock", fk=["IDW"], ok=["IDP", "quantity"], sel=None),
           dict(coll="Product", join="IDP", ok=["name"]), "St #IDW, Prod #IDP", "St : IDW / Prod : IDP",
           "Nested loop avec sharding",
           "Même plan que DB1, mais chaque recherche dans Product lit un document de 13,4 MB."),
        NL(5, "without", dict(coll="Stock", fk=["IDW"], ok=["IDP", "quantity"], sel=None),
           dict(coll="Product", join="IDP", ok=["name"]), "St #IDP, Prod #brand", "St : IDW / Prod : IDP",
           "Nested loop sans sharding", "Même plan que DB1 sans sharding, avec les gros Product de DB5."),
    ],
    "Q5": [
        NL(1, "with", dict(coll="Product", fk=["brand"], ok=["IDP", "name", "price"], sel=APPLE),
           dict(coll="Stock", join="IDP", ok=["IDW", "quantity"]), "Prod #brand, St #IDP",
           "Prod : brand / St : IDP", "Nested loop avec sharding",
           "Product shardée sur brand (1 serveur pour les 50 produits Apple) et Stock sur IDP (1 serveur par "
           "recherche, qui renvoie les 200 stocks du produit)."),
        NL(1, "without", dict(coll="Product", fk=["brand"], ok=["IDP", "name", "price"], sel=APPLE),
           dict(coll="Stock", join="IDP", ok=["IDW", "quantity"]), "Prod #IDP, St #IDW",
           "Prod : brand / St : IDP", "Nested loop sans sharding",
           "Product shardée sur IDP et Stock sur IDW : le filtre et les 50 recherches sont diffusés."),
        F(2, "with", "Product", ["brand"], Q5_O, "Prod #brand", "brand", "Shard + Index",
          "Les stocks sont dans Product : un filtre sur brand suffit. Chaque produit renvoie les 200 éléments de "
          "son tableau Stock : 10 000 lignes.", APPLE),
        F(2, "without", "Product", ["brand"], Q5_O, "Prod #IDP", "brand", "Broadcast + Index",
          "Product shardée sur IDP : diffusion.", APPLE),
        F(3, "with", "Stock", ["brand"], Q5_O, "St #Product.brand", "Product.brand", "Shard + Index",
          "Le produit est dans chaque stock : filtre sur Product.brand, 10 000 stocks Apple (50 × 200). Chaque "
          "ligne est bien un stock différent : pas de doublon.", APPLE),
        F(3, "without", "Stock", ["brand"], Q5_O, "St #IDW", "Product.brand", "Broadcast + Index",
          "Stock shardée sur IDW : diffusion.", APPLE),
        NL(4, "with", dict(coll="OrderLine", fk=["brand"], ok=["IDP", "name", "price"], sel=APPLE),
           dict(coll="Stock", join="IDP", ok=["IDW", "quantity"]), "OL #Product.brand, St #IDP",
           "OL : Product.brand / St : IDP", "Nested loop avec sharding (doublons)",
           "Pas de collection Product en DB4 : on part des 2 000 000 commandes Apple (doublons), puis pour chacune "
           "on cherche les 200 stocks : 4·10<super>8</super> lignes."),
        NL(5, "with", dict(coll="Product", fk=["brand"], ok=["IDP", "name", "price"], sel=APPLE),
           dict(coll="Stock", join="IDP", ok=["IDW", "quantity"]), "Prod #brand, St #IDP",
           "Prod : brand / St : IDP", "Nested loop avec sharding",
           "Même plan que DB1, mais les 50 produits Apple lus font 13,4 MB chacun."),
        NL(5, "without", dict(coll="Product", fk=["brand"], ok=["IDP", "name", "price"], sel=APPLE),
           dict(coll="Stock", join="IDP", ok=["IDW", "quantity"]), "Prod #IDP, St #IDW",
           "Prod : brand / St : IDP", "Nested loop sans sharding", "Même plan que DB1 sans sharding."),
    ],
}

SQL = {
    "Q1": "SELECT S.quantity, S.location\nFROM Stock S\nWHERE S.IDP = $IDP AND S.IDW = $IDW;",
    "Q2": "SELECT P.name, P.price\nFROM Product P\nWHERE P.brand = $brand;      -- exemple : \"Apple\"",
    "Q3": "SELECT O.IDP, O.quantity\nFROM OrderLine O\nWHERE O.date = $date;",
    "Q4": "SELECT P.name, S.quantity\nFROM Stock S JOIN Product P ON S.IDP = P.IDP\nWHERE S.IDW = $IDW;",
    "Q5": "SELECT P.name, P.price, S.IDW, S.quantity\nFROM Product P JOIN Stock S ON P.IDP = S.IDP\n"
          "WHERE P.brand = \"Apple\";",
}

MQL = {
    "Q1": """DB1, DB4, DB5 :
  db.Stock.find({IDP: p, IDW: w}, {quantity: 1, location: 1, _id: 0})
DB2 (stocks dans un tableau de Product, "$" = élément trouvé) :
  db.Product.find({IDP: p, "Stock.IDW": w}, {"Stock.$": 1, _id: 0})
DB3 (produit imbriqué dans le stock) :
  db.Stock.find({"Product.IDP": p, IDW: w}, {quantity: 1, location: 1, _id: 0})""",
    "Q2": """DB1, DB2, DB5 :
  db.Product.find({brand: "Apple"}, {name: 1, price: 1, _id: 0})
DB3 :
  db.Stock.find({"Product.brand": "Apple"}, {"Product.name": 1, "Product.price": 1, _id: 0})
DB4 :
  db.OrderLine.find({"Product.brand": "Apple"}, {"Product.name": 1, "Product.price": 1, _id: 0})""",
    "Q3": """DB1, DB2, DB3 :
  db.OrderLine.find({date: d}, {IDP: 1, quantity: 1, _id: 0})
DB4 :
  db.OrderLine.find({date: d}, {"Product.IDP": 1, quantity: 1, _id: 0})
DB5 (commandes dans un tableau de Product) :
  db.Product.aggregate([
    {$match: {"OrderLine.date": d}}, {$unwind: "$OrderLine"},
    {$match: {"OrderLine.date": d}}, {$project: {IDP: 1, "OrderLine.quantity": 1}} ])""",
    "Q4": """DB1, DB5 (jointure côté application = nested loop) :
  stocks = db.Stock.find({IDW: w}, {IDP: 1, quantity: 1})
  pour chaque s de stocks :  db.Product.findOne({IDP: s.IDP}, {name: 1})
DB2 :
  db.Product.aggregate([
    {$match: {"Stock.IDW": w}}, {$unwind: "$Stock"}, {$match: {"Stock.IDW": w}},
    {$project: {name: 1, "Stock.quantity": 1}} ])
DB3 :
  db.Stock.find({IDW: w}, {"Product.name": 1, quantity: 1, _id: 0})
DB4 (pas de collection Product) :
  pour chaque s de db.Stock.find({IDW: w}) :
      db.OrderLine.find({"Product.IDP": s.IDP}, {"Product.name": 1})""",
    "Q5": """DB1, DB5 (nested loop) :
  produits = db.Product.find({brand: "Apple"}, {IDP: 1, name: 1, price: 1})
  pour chaque p de produits :  db.Stock.find({IDP: p.IDP}, {IDW: 1, quantity: 1})
DB2 :
  db.Product.aggregate([
    {$match: {brand: "Apple"}}, {$unwind: "$Stock"},
    {$project: {name: 1, price: 1, "Stock.IDW": 1, "Stock.quantity": 1}} ])
DB3 :
  db.Stock.find({"Product.brand": "Apple"},
                {"Product.name": 1, "Product.price": 1, IDW: 1, quantity: 1, _id: 0})
DB4 (pas de collection Product) :
  pour chaque o de db.OrderLine.find({"Product.brand": "Apple"}) :
      db.Stock.find({IDP: o.Product.IDP}, {IDW: 1, quantity: 1})""",
}


# ======================================================================
# Recalcul détaillé (mêmes étapes que filter_op) et vérification
# ======================================================================

def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


def detail_filter(ctx, d, dbname, coll_name, fk, ok, mode, sel, shard_label, role=""):
    """Recalcule toutes les variables d'un filtre, vérifie le résultat de l'opérateur et écrit le tableau
    des variables (avec l'origine de chaque valeur) puis le bloc de calcul."""
    ops, params = ctx["ops"], ctx["params"]
    sel = sel or {}
    coll = d.collections[coll_name]
    servers = d.stats["servers"]
    nb_docs = d.stats["nb_docs"]

    # 1. Sélectivité
    sel_total, sel_root, sel_txt, has_array_filter = 1, 1, [], False
    for k in fk:
        _, array = ops.get_key(d, coll_name, k)
        if k in sel:
            s = sel[k]
            origin = f"{k} : 50 / 100 000 (sujet : 50 produits Apple sur 10<super>5</super>)"
        else:
            dist = d.stats["distinct_values"][k]
            s = 1 / dist
            origin = f"{k} : 1 / {fmt(dist)} ({fmt(dist)} valeurs distinctes, data/stats.json)"
        if array is not None:
            origin += f" — <i>clé dans le tableau {array.name}</i>"
            has_array_filter = True
        else:
            sel_root *= s
        sel_total *= s
        sel_txt.append(origin)

    # 2. Lignes candidates
    nb_lines, lines_txt = coll.nb_docs, f"nb_docs({coll_name}) = {fmt(coll.nb_docs)} (data/stats.json)"
    for k in ok:
        _, array = ops.get_key(d, coll_name, k)
        if array is not None:
            L = d.avg_array_length(array.name, coll_name)
            nb_lines = coll.nb_docs * L
            lines_txt = (f"on renvoie des clés du tableau {array.name} : {fmt(coll.nb_docs)} {coll_name} × "
                         f"{fmt(L)} éléments (longueur = nb_docs({array.name}) / nb_docs({coll_name}) = "
                         f"{fmt(nb_docs[array.name])} / {fmt(nb_docs[coll_name])})")
            break
    nb_res = sel_total * nb_lines
    docs_read = min(coll.nb_docs * sel_root, nb_res)

    # 3. Tailles
    def parts(keys):
        return [(k, d.field_size(ops.get_key(d, coll_name, k)[0], coll_name)) for k in keys]
    q_parts, m_parts = parts(fk), parts(ok)
    size_query = sum(v for _, v in q_parts)
    size_msg = sum(v for _, v in m_parts)
    size_doc = d.document_size(coll_name)

    # 4. Volumes et coûts
    Sv = 1 if mode == "with" else servers
    idx = params["index_size"]
    ram_max = idx + docs_read / Sv * size_doc
    ram_tot = Sv * idx + docs_read * size_doc
    net = Sv * size_query + nb_res * size_msg
    t_net, t_ram = net / params["bandwidth_network"], ram_max / params["bandwidth_ram"]
    co2_net, co2_ram = net / 1e9 * params["co2_network"], ram_tot / 1e9 * params["co2_ram"]
    price = net / 1e9 * params["external_fees"]

    op = ops.filter_with_sharding if mode == "with" else ops.filter_without_sharding
    r = op(d, coll_name, fk, ok, params, sel or None)
    for key, mine in [("nb_res", nb_res), ("vol_network", net), ("vol_ram_max", ram_max),
                      ("vol_ram_total", ram_tot), ("time", t_net + t_ram), ("co2", co2_net + co2_ram),
                      ("price", price)]:
        assert close(r[key], mine), (dbname, coll_name, key, r[key], mine)

    if mode == "with":
        s_txt = (f"le WHERE porte sur la clé de sharding ({shard_label}) : requête routée vers "
                 f"<b>1 seul serveur</b> (slide 93)")
    else:
        s_txt = (f"la clé de sharding ({shard_label}) n'est pas dans le WHERE : requête envoyée aux "
                 f"<b>{fmt(servers)} serveurs</b> (data/stats.json : servers)")
    if has_array_filter:
        dr_txt = (f"min(nb_docs × sélectivité hors tableau, nb_res) = min({fmt(coll.nb_docs)} × "
                  f"{num_html(sel_root)}, {num_html(nb_res)}) : un filtre sur un tableau ne réduit pas le "
                  f"nombre de documents à lire")
    else:
        dr_txt = "= nb_res (aucun filtre sur un tableau : chaque résultat est un document lu)"
    rows = [
        ["Variable", "Valeur", "D'où vient la valeur"],
        ["Collection", f"{coll_name} ({dbname})", "collection qui contient les clés du WHERE dans cette base"],
        ["S", fmt(Sv), s_txt],
        [c("size_query"), f"{fmt(size_query)} B",
         "clés du WHERE : " + " + ".join(f"{k} {v:g}" for k, v in q_parts) + " (taille d'un champ : section 4.3)"],
        [c("size_msg"), f"{fmt(size_msg)} B", "clés du SELECT : " + " + ".join(f"{k} {v:g}" for k, v in m_parts)],
        [c("size_doc"), f"{fmt(size_doc)} B", f"document {coll_name} complet en {dbname} : " + c("document_size")
         + " (partie 2)"],
        ["sélectivité", num_html(sel_total), " × ".join(sel_txt)],
        ["nb lignes", fmt(nb_lines), lines_txt],
        [c("nb_res"), num_html(nb_res), f"sélectivité × nb lignes = {num_html(sel_total)} × {fmt(nb_lines)}"],
        ["docs lus", num_html(docs_read), dr_txt],
    ]
    if role:
        story.append(Paragraph(role, S["p"]))
    story.append(table_flowable(rows, [2.3, 2.7, 11.4], small=True))
    story.append(Spacer(1, 5))
    calc = f"""vol_network = S × size_query + nb_res × size_msg
            = {num(Sv)} × {num(size_query)} + {num(nb_res)} × {num(size_msg)}
            = {num(net)} B

vol_RAM max = index + (docs lus / S) × size_doc          (serveur le plus chargé)
            = {num(idx)} + ({num(docs_read)} / {num(Sv)}) × {num(size_doc)}
            = {num(ram_max)} B

vol_RAM tot = S × index + docs lus × size_doc            (somme sur les S serveurs)
            = {num(Sv)} × {num(idx)} + {num(docs_read)} × {num(size_doc)}
            = {num(ram_tot)} B

temps = vol_network / 100 MB/s + vol_RAM max / 25 GB/s
      = {num(net)} / 100 000 000 + {num(ram_max)} / 25 000 000 000
      = {num(t_net)} + {num(t_ram)} = {num(t_net + t_ram)} s

CO2   = vol_network (GB) × 0,011 + vol_RAM tot (GB) × 0,028
      = {num(net / 1e9)} × 0,011 + {num(ram_tot / 1e9)} × 0,028
      = {num(co2_net)} + {num(co2_ram)} = {num(co2_net + co2_ram)} kg CO2-eq

prix  = vol_network (GB) × 0,011 €
      = {num(net / 1e9)} × 0,011 = {num(price)} €"""
    story.append(code_flowable(calc, CALC_BG))
    story.append(Spacer(1, 8))
    return r


def run_outer(ctx, d, o, mode):
    ops, params = ctx["ops"], ctx["params"]
    op = ops.filter_with_sharding if mode == "with" else ops.filter_without_sharding
    return op(d, o["coll"], o["fk"], o["ok"], params, o["sel"])


def detail_nl(ctx, d, dbname, case):
    ops, params = ctx["ops"], ctx["params"]
    o, i, mode = case["outer"], case["inner"], case["mode"]
    shard1, shard2 = [s.strip() for s in case["shard"].split(",")]
    r1 = detail_filter(ctx, d, dbname, o["coll"], o["fk"], o["ok"], mode, o["sel"], shard1,
                       f"<b>Étape 1 — filtre sur C1 = {o['coll']}</b> (on renvoie aussi la clé de jointure "
                       f"{i['join']}, nécessaire à l'étape 2) :")
    r2 = detail_filter(ctx, d, dbname, i["coll"], [i["join"]], i["ok"], mode, None, shard2,
                       f"<b>Étape 2 — UNE recherche dans C2 = {i['coll']}</b> sur {i['join']} = valeur reçue de "
                       f"C1 (répétée pour chaque résultat de C1) :")
    n = r1["nb_res"]
    op = ops.nested_loop_with_sharding if mode == "with" else ops.nested_loop_without_sharding
    r = op(d, run_outer(ctx, d, o, mode), i["coll"], i["join"], i["ok"], params)
    net = r1["vol_network"] + n * r2["vol_network"]
    rmax = r1["vol_ram_max"] + n * r2["vol_ram_max"]
    rtot = r1["vol_ram_total"] + n * r2["vol_ram_total"]
    for key, mine in [("vol_network", net), ("vol_ram_max", rmax), ("vol_ram_total", rtot),
                      ("nb_res", n * r2["nb_res"])]:
        assert close(r[key], mine), (dbname, key, r[key], mine)
    t_net, t_ram = net / params["bandwidth_network"], rmax / params["bandwidth_ram"]
    co2_net, co2_ram = net / 1e9 * params["co2_network"], rtot / 1e9 * params["co2_ram"]
    story.append(Paragraph(f"<b>Étape 3 — combinaison</b> (slide 94 : coût = C1' + |C1'| × C2', avec |C1'| = "
                           f"{num_html(n)}). Les recherches sont faites l'une après l'autre : les volumes "
                           f"s'additionnent.", S["p"]))
    calc = f"""n = |C1'|  = {num(n)}
nb_res      = n × nb_res(C2') = {num(n)} × {num(r2['nb_res'])} = {num(n * r2['nb_res'])}

vol_network = vol(C1') + n × vol(C2')
            = {num(r1['vol_network'])} + {num(n)} × {num(r2['vol_network'])} = {num(net)} B
vol_RAM max = {num(r1['vol_ram_max'])} + {num(n)} × {num(r2['vol_ram_max'])} = {num(rmax)} B
vol_RAM tot = {num(r1['vol_ram_total'])} + {num(n)} × {num(r2['vol_ram_total'])} = {num(rtot)} B

temps = {num(net)} / 100 000 000 + {num(rmax)} / 25 000 000 000
      = {num(t_net)} + {num(t_ram)} = {num(r['time'])} s
CO2   = {num(net / 1e9)} × 0,011 + {num(rtot / 1e9)} × 0,028
      = {num(co2_net)} + {num(co2_ram)} = {num(r['co2'])} kg CO2-eq
prix  = {num(net / 1e9)} × 0,011 = {num(r['price'])} €"""
    story.append(code_flowable(calc, CALC_BG))
    story.append(Spacer(1, 8))


def compute(ctx, case):
    ops, params = ctx["ops"], ctx["params"]
    d = ctx["dbs"][case["db"]]
    if case["type"] == "filter":
        op = ops.filter_with_sharding if case["mode"] == "with" else ops.filter_without_sharding
        return op(d, case["coll"], case["fk"], case["ok"], params, case["sel"])
    i = case["inner"]
    op = ops.nested_loop_with_sharding if case["mode"] == "with" else ops.nested_loop_without_sharding
    return op(d, run_outer(ctx, d, case["outer"], case["mode"]), i["coll"], i["join"], i["ok"], params)


def summary_table(ctx, q):
    rows = [["Base", "Sharding", "Index local", "Algo", "nb résultats", "Temps (s)", "CO₂ (kg)", "Prix (€)"]]
    for case in CASES[q]:
        r = compute(ctx, case)
        rows.append([f"DB{case['db']}", case["shard"], case["index"], case["algo"], num_html(r["nb_res"]),
                     num_html(r["time"]), num_html(r["co2"]), num_html(r["price"])])
    table(rows, [1.0, 3.0, 2.6, 3.2, 1.8, 1.6, 1.6, 1.6], align_right=(4, 5, 6, 7), small=True)


def query_section(ctx, q, title, intro, analysis):
    h2(title)
    p(intro)
    code(SQL[q])
    p("<b>Traduction MQL (MongoDB)</b> selon la base :")
    code(MQL[q])
    p("<b>Tableau demandé par le sujet</b> (une ligne avec sharding sur la clé du filtre, une ligne sans) :")
    summary_table(ctx, q)
    p("<b>Analyse</b>")
    bullets(analysis)
    p("<b>Calcul détaillé de chaque ligne.</b> Pour chaque ligne : la valeur de chaque variable et son origine, "
      "puis le calcul complet. Le générateur recalcule ces valeurs et vérifie qu'il retrouve exactement le résultat "
      "des opérateurs du package.")
    for case in CASES[q]:
        dbname = f"DB{case['db']}"
        story.append(CondPageBreak(6 * cm))
        h3(f"{q} — {dbname} — {case['algo']} ({case['shard']})")
        if case["same_as"]:
            label = "avec sharding" if case["mode"] == "with" else "sans sharding"
            p(f"Identique à la ligne {case['same_as']} {label} : la collection {case['coll']} a le même schéma et "
              f"les mêmes statistiques dans {dbname} et dans {case['same_as']}, donc toutes les variables et tous "
              f"les coûts sont les mêmes.")
            continue
        p("<i>Pourquoi :</i> " + case["why"])
        if case["type"] == "filter":
            detail_filter(ctx, ctx["dbs"][case["db"]], dbname, case["coll"], case["fk"], case["ok"], case["mode"],
                          case["sel"], case["shard"])
        else:
            detail_nl(ctx, ctx["dbs"][case["db"]], dbname, case)


def build(ctx):
    dbs, params, costs, ops = ctx["dbs"], ctx["params"], ctx["costs"], ctx["ops"]
    d1 = dbs[1]

    # ------------------------------------------------------------------
    h1("1. Le but de la partie")
    p("La base est maintenant distribuée sur 1 000 serveurs. On veut estimer, pour chaque requête et chaque "
      "dénormalisation, ce qu'elle coûte en <b>temps</b>, en <b>empreinte carbone</b> et en <b>prix</b>.")
    table([
        ["Section", "Consigne du sujet"],
        ["3.1", "Trois requêtes de filtre (Q1, Q2, Q3) à adapter au langage NoSQL (MQL)."],
        ["3.2", "Deux requêtes de jointure avec filtre (Q4, Q5)."],
        ["3.1 / 3.2", "Pour chaque requête et chaque base : Database | Sharding keys | Index | Algo (nested loop, "
                      "shard, index, full scan) | time | carbon footprint | price."],
        ["3.3 (homework)", "Un package avec 4 opérateurs : filtre avec / sans sharding, nested loop avec / sans "
                           "sharding. Entrées : la collection (objet de la partie 2), le format de sortie, la clé "
                           "filtrée, une sélectivité optionnelle. Sorties : nombre et taille des documents, coûts. "
                           "Recommandé : des fonctions séparées par type de coût. Tester avec Q1 à Q5."],
    ], [2.8, 13.6])
    quote("« Since we have stored data in a distributed NoSQL database, we can now query it to find data. For "
          "this, we wish to estimate the cost of queries in terms of: Time, Carbon footprint, & Price. » — sujet, "
          "chapitre 3")

    h1("2. La démarche")
    bullets([
        "<b>Reprendre le modèle de coût du cours</b> (slides 91 à 110) : une requête coûte ce qu'elle envoie sur le "
        "réseau et ce qu'elle lit en RAM. Les constantes vont dans " + c("data/cost_params.json") + ".",
        "<b>Une fonction par formule</b> dans " + c("costs.py") + " : volume réseau, volume RAM, temps, CO2, prix.",
        "<b>Calculer les volumes d'un filtre</b> à partir de la partie 2 : taille des clés du WHERE et du SELECT, "
        "taille des documents, sélectivité tirée des statistiques.",
        "<b>Distinguer « avec » et « sans sharding »</b> : seule la valeur de S change (1 serveur ou 1 000).",
        "<b>Construire la jointure à partir du filtre</b> : un nested loop = un filtre sur C1, puis un filtre sur C2 "
        "pour chaque résultat de C1.",
        "<b>Appliquer aux 5 bases</b> : selon la dénormalisation, une jointure peut devenir un simple filtre (DB2, "
        "DB3) ou ramener des doublons (DB3, DB4).",
    ])

    h1("3. Les fichiers et comment lancer")
    table([
        ["Fichier", "Rôle"],
        [c("bigdata_sim/costs.py"), "Les formules du cours : une fonction par formule."],
        [c("bigdata_sim/operators.py"), "Les 4 opérateurs, et 3 petites fonctions pour retrouver une clé et sa taille."],
        [c("data/cost_params.json"), "Les constantes du cours (débits, CO2, frais, taille d'index)."],
        [c("partie3_filtres_jointures/queries.py"), "Le tableau du sujet pour Q1 à Q5 sur DB1 à DB5."],
        [c("partie3_filtres_jointures/test_operators.py"), "11 tests avec des valeurs calculées à la main."],
    ], [6.6, 9.8])
    code("python -m partie3_filtres_jointures.queries      # depuis la racine du projet")
    bullets([
        "<b>Formules et opérateurs séparés</b> : " + c("costs.py") + " transforme des volumes en coûts sans rien "
        "savoir des requêtes ; la partie 4 le réutilise tel quel.",
        "<b>Une seule logique de filtre</b> : les deux opérateurs de filtre appellent " + c("filter_op") +
        ", seule la valeur de S change.",
        "<b>Le nested loop réutilise le filtre</b> : il ne fait que combiner deux résultats de filtre.",
        "<b>Un dictionnaire en sortie</b> : facile à afficher, à mettre dans un tableau et à combiner.",
    ])
    flow_diagram(
        [(0, 4.3, 3.3, 1.6, "Database", ["(partie 2 : schéma", "+ stats)"], OBJ),
         (0, 2.2, 3.3, 1.6, "cost_params.json", ["constantes", "du cours"], INP),
         (0, 0.1, 3.3, 1.6, "Requête", ["collection, WHERE,", "SELECT, sélectivité"], INP),
         (4.4, 2.0, 3.6, 2.6, "filter_op()", ["1. sélectivité", "2. nb résultats", "3. tailles", "4. volumes"], None),
         (9.0, 2.45, 3.0, 1.7, "costs.py", ["temps, CO2,", "prix"], None),
         (13.1, 2.45, 3.3, 1.7, "dictionnaire", ["nb_res, volumes,", "time, co2, price"], OUT),
         (9.0, 0.1, 3.0, 1.6, "nested_loop()", ["C1' + |C1'| × C2'"], None)],
        [(3.3, 5.1, 4.4, 4.0), (3.3, 3.0, 4.4, 3.3), (3.3, 0.9, 4.4, 2.5), (8.0, 3.3, 9.0, 3.3),
         (12.0, 3.3, 13.1, 3.3), (14.75, 2.45, 12.0, 0.9), (10.5, 1.7, 10.5, 2.45)],
        6.6, "Figure 1 — Une requête passe par filter_op (ou deux filtres combinés par nested_loop), puis par les "
             "fonctions de coût")

    # ------------------------------------------------------------------
    h1("4. Le modèle de coût du cours")
    h2("4.1 Les constantes (data/cost_params.json)")
    table([
        ["Clé", "Valeur", "Signification", "Source"],
        [c("bandwidth_network"), "100 MB/s = 10<super>8</super> B/s", "débit réseau",
         "slide 91 (100 MB/s à 1 GB/s) ; slide 110 : RAM = 250 × réseau"],
        [c("bandwidth_ram"), "25 GB/s", "débit de lecture en RAM", "slide 91"],
        [c("index_size"), "1 MB = 10<super>6</super> B", "index local lu par chaque serveur", "slide 96"],
        [c("co2_network"), "0,011 kg/GB", "CO2 par GB transféré", "slide 108"],
        [c("co2_ram"), "0,028 kg/GB", "CO2 par GB lu en RAM", "slide 108"],
        [c("external_fees"), "0,011 €/GB", "frais de sortie du cloud", "slide 107"],
    ], [3.3, 3.4, 4.0, 5.7])
    p("Le disque est ignoré : la slide 90 indique qu'après le démarrage (cold start), les données sont en RAM.")
    h2("4.2 Les variables d'une requête")
    table([
        ["Variable", "Définition", "Comment on l'obtient"],
        ["S", "serveurs contactés", "1 si le WHERE porte sur la clé de sharding, sinon tous (1 000) — slide 93"],
        [c("size_query"), "taille de la requête envoyée à un serveur", "somme des tailles des clés du WHERE"],
        [c("size_msg"), "taille d'un résultat renvoyé", "somme des tailles des clés du SELECT"],
        [c("size_doc"), "taille d'un document complet", c("db.document_size(coll)") + " (partie 2)"],
        ["sélectivité", "fraction des lignes gardées", "1 / nb valeurs distinctes (stats), ou valeur donnée ; "
         "plusieurs clés (AND) : on multiplie"],
        ["nb lignes", "lignes candidates", "nb de documents, ou nb d'éléments du tableau si on renvoie des clés "
         "d'un tableau imbriqué"],
        [c("nb_res"), "nombre de résultats", "sélectivité × nb lignes"],
        ["docs lus", "documents lus par les serveurs", "documents qui passent les filtres hors tableau "
         "(sans dépasser nb_res)"],
    ], [2.4, 4.6, 9.4])
    note("<b>Attention :</b> la slide 96 donne " + c("S × size_query + |res| × size_msg") + " sans préciser le "
         "contenu de " + c("size_query") + " et " + c("size_msg") + ". « Clés du WHERE » et « clés du SELECT » sont "
         "notre interprétation, cohérente avec le barème de la partie 2.")
    h2("4.3 Taille des champs utilisés dans les requêtes")
    p("Même barème qu'en partie 2 : 12 B pour la clé + la taille de la valeur (integer 8, string 80, date 20). "
      "Calculées par " + c("keys_size") + " à partir du schéma :")
    rows = [["Champ", "Type", "Calcul", "Taille"]]
    for coll, k, typ, calc in [("Stock", "IDP", "integer", "12 + 8"), ("Stock", "IDW", "integer", "12 + 8"),
                               ("OrderLine", "IDC", "integer", "12 + 8"), ("Stock", "quantity", "integer", "12 + 8"),
                               ("Stock", "location", "string", "12 + 80"), ("Product", "name", "string", "12 + 80"),
                               ("Product", "brand", "string", "12 + 80"), ("OrderLine", "date", "date", "12 + 20"),
                               ("Product", "price", "objet", "12 + (amount 12+8 + currency 12+80 + vat 12+8)")]:
        rows.append([c(k), typ, calc, f"{ops.keys_size(d1, coll, [k]):g} B"])
    table(rows, [2.6, 2.0, 9.4, 2.4], align_right=(3,))
    h2("4.4 Les formules")
    code("""Filtre (slides 92, 96)
  vol_network       = S × size_query + nb_res × size_msg          ce qu'on ENVOIE et RENVOIE
  vol_RAM(serveur)  = index + docs lus par le serveur × size_doc  ce qu'on LIT

Nested loop (slide 94)
  coût = C1' + |C1'| × C2'           (une recherche dans C2 pour chaque résultat de C1)

Coûts (slides 106 à 109)
  temps = vol_network / bandwidth_network + MAX(vol_RAM) / bandwidth_RAM
  CO2   = vol_network × co2_network       + SOMME(vol_RAM) × co2_RAM       (en GB)
  prix  = vol_network × external_fees                                       (en GB)""")
    bullets([
        "<b>MAX pour le temps</b> : les serveurs travaillent en parallèle, la requête attend le plus lent.",
        "<b>SOMME pour le CO2</b> : chaque serveur consomme, même en parallèle. Une requête diffusée à 1 000 serveurs "
        "peut être rapide mais polluante.",
        "<b>Prix</b> : seuls les frais réseau sont un coût par requête ; le prix des serveurs est un coût fixe "
        "mensuel (partie 5).",
    ])

    # ------------------------------------------------------------------
    h1("5. costs.py : les fonctions de coût")
    p("Chaque fonction applique une seule formule. Exemple numérique : Q1 sur DB1 shardée sur IDP (section 7.1).")
    for fn, txt in [
        (costs.load_cost_params, "Lit " + c("data/cost_params.json") + " et renvoie un dictionnaire, comme "
         + c("stats.json") + " en partie 2. On le passe ensuite en paramètre " + c("params") + " aux opérateurs."),
        (costs.vol_network, "La requête part vers S serveurs (" + c("S × size_query") + "), puis chaque résultat "
         "revient (" + c("nb_res × size_msg") + "). Exemple : " + c("vol_network(1, 40, 1, 112)") +
         f" = {costs.vol_network(1, 40, 1, 112):g} B."),
        (costs.vol_ram, "Volume lu par <b>un</b> serveur : son index local (1 MB) puis les documents trouvés en "
         "<b>entier</b> (la projection réduit ce qui est envoyé, pas ce qui est lu). Exemple : " +
         c("vol_ram(1 000 000, 1, 152)") + f" = {fmt(costs.vol_ram(1e6, 1, 152))} B."),
        (costs.time_cost, "Temps réseau + temps RAM du serveur le plus chargé. Exemple : 152 / 10<super>8</super> + "
         "1 000 152 / 25·10<super>9</super> = " + num_html(costs.time_cost(152, 1_000_152, params)) + " s."),
        (costs.carbon_cost, "Volumes convertis en GB (" + c("GB = 10**9") + ", partie 2) puis multipliés par les "
         "facteurs d'émission. Exemple : " + num_html(costs.carbon_cost(152, 1_000_152, params)) + " kg CO2-eq."),
        (costs.price_cost, "Exemple : 152·10<super>-9</super> GB × 0,011 € = " +
         num_html(costs.price_cost(152, params)) + " €."),
    ]:
        h3(fn.__name__)
        code(src(fn))
        p(txt)

    # ------------------------------------------------------------------
    h1("6. operators.py : les opérateurs")
    h2("6.1 Retrouver une clé et sa taille")
    h3("find_key(fields, name, array=None)")
    code(src(ops.find_key))
    p("Version étendue de " + c("find_field") + " (partie 2) : elle descend aussi dans les <b>tableaux</b> (on peut "
      "filtrer ou projeter une clé d'un tableau, même si on ne peut pas sharder dessus). Elle renvoie le champ "
      "<b>et</b> le tableau qui le contient (ou None). Elle cherche d'abord au niveau courant, puis dans les "
      "sous-objets : si une clé existe à plusieurs endroits, c'est celle du niveau le plus haut qui est renvoyée.")
    rows = [["Appel", "Champ trouvé", "Dans un tableau ?", "Explication"]]
    for dbn, coll, k, why in [(1, "Product", "name", "name de Product, pas celui de Supplier (niveau plus haut)"),
                              (3, "Stock", "IDP", "Stock n'a plus d'IDP : on le trouve dans Stock.Product"),
                              (2, "Product", "quantity", "quantity est dans Product.Stock[]"),
                              (5, "Product", "date", "date est dans Product.OrderLine[]")]:
        f, arr = ops.find_key(dbs[dbn].collections[coll].fields, k)
        rows.append([f"DB{dbn} : " + c(f"find_key({coll}, '{k}')"), f"{f.name} ({f.kind})",
                     arr.name if arr else "non", why])
    table(rows, [5.2, 2.9, 2.4, 5.9], small=True)
    h3("get_key(db, coll_name, name)")
    code(src(ops.get_key))
    p("Appelle " + c("find_key") + " et lève une " + c("KeyError") + " claire si la clé n'existe pas : une faute de "
      "frappe dans une requête est détectée tout de suite.")
    h3("keys_size(db, coll_name, keys)")
    code(src(ops.keys_size))
    p("Somme des " + c("field_size") + " (partie 2) d'une liste de clés : c'est elle qui donne " + c("size_query") +
      " et " + c("size_msg") + ". Exemples : " + c("keys_size(DB1, 'Stock', ['IDP', 'IDW'])") +
      f" = {ops.keys_size(d1, 'Stock', ['IDP', 'IDW']):g} B ; " + c("keys_size(DB1, 'Product', ['name', 'price'])") +
      f" = {ops.keys_size(d1, 'Product', ['name', 'price']):g} B.")
    h2("6.2 filter_op : le cœur du calcul")
    code(src(ops.filter_op))
    bullets([
        "<b>Sélectivité</b> : pour chaque clé du WHERE, " + c("1 / distinct_values[clé]") + " ou la valeur donnée. "
        "Plusieurs clés (AND) : on multiplie. " + c("sel_root") + " ne garde que les clés <b>hors tableau</b>.",
        "<b>Nombre de lignes</b> : le nombre de documents ; mais si une clé du SELECT est dans un tableau, chaque "
        "élément du tableau devient une ligne (DB5 Q3 : 10<super>5</super> × 40 000 = 4·10<super>9</super>).",
        "<b>Résultats</b> : " + c("nb_res = sélectivité × nb_lignes") + ".",
        "<b>Documents lus</b> : " + c("min(nb_docs × sel_root, nb_res)") + ". Un filtre sur un tableau ne réduit pas "
        "le nombre de documents à lire (en DB5 chaque produit a ~110 commandes par jour).",
        "<b>Tailles</b> : " + c("keys_size") + " pour size_query et size_msg, " + c("document_size") + " pour size_doc.",
        "<b>Volumes et coûts</b> : avec index, chaque serveur lit 1 MB + sa part des documents trouvés ; sans index "
        "(" + c("index=False") + "), il lit tous ses documents. Puis les fonctions de " + c("costs.py") + ".",
    ])
    h2("6.3 filter_with_sharding / filter_without_sharding")
    code(src(ops.filter_with_sharding) + "\n" + src(ops.filter_without_sharding))
    p("Les deux opérateurs demandés appellent " + c("filter_op") + " avec S = 1 (requête routée vers le serveur qui "
      "possède la valeur) ou S = " + c("stats['servers']") + " (diffusion). « Avec sharding » n'a de sens que si la "
      "clé de sharding fait partie du WHERE.")
    h2("6.4 nested_loop et les deux opérateurs de jointure")
    code(src(ops.nested_loop))
    p("Formule de la slide 94 : " + c("C1' + |C1'| × C2'") + ". " + c("outer") + " est le résultat du filtre sur C1, "
      + c("inner") + " celui d'<b>une</b> recherche dans C2. Tous les volumes s'additionnent (formule « Joins » de "
      "la slide 96 pour le réseau ; recherches lancées l'une après l'autre pour la RAM).")
    code(src(ops.nested_loop_with_sharding) + "\n" + src(ops.nested_loop_without_sharding))
    p("« Avec sharding » : C2 est shardée sur la clé de jointure, chaque recherche touche 1 serveur. « Sans "
      "sharding » : chaque recherche est diffusée aux 1 000 serveurs et lit 1 000 index. Les clés de sortie de C1 "
      "doivent contenir la clé de jointure.")

    # ------------------------------------------------------------------
    h1("7. Section 3.1 : requêtes de filtre")
    query_section(ctx, "Q1", "7.1 Q1 — stock d'un produit dans un entrepôt",
                  "Sélectivité très forte : un seul stock par couple (produit, entrepôt).",
                  ["Avec sharding, le coût est négligeable partout : presque tout vient de l'index de 1 MB.",
                   "Sans sharding, le temps reste faible (index lus en parallèle) mais le <b>CO2 est multiplié par "
                   "1 000</b> : 1 000 serveurs lisent chacun 1 MB d'index pour un seul document.",
                   "<b>Meilleur choix</b> : Stock (ou Product en DB2) shardée sur IDP."])
    query_section(ctx, "Q2", "7.2 Q2 — produits d'une marque (Apple)",
                  "Le sujet donne 50 produits Apple (au lieu de 10<super>5</super> / 5 000 = 20 en moyenne) : on "
                  "passe " + c("selectivity={'brand': 50/100000}") + ".",
                  ["DB1 shardée sur brand est la meilleure solution (11,9 KB envoyés, 1 serveur).",
                   "DB2 et DB5 renvoient la même réponse mais lisent beaucoup plus de RAM : la projection réduit ce "
                   "qu'on <b>envoie</b>, pas ce qu'on <b>lit</b> (673 MB lus en DB5 pour 50 noms).",
                   "DB3 et DB4 renvoient des doublons ; DB4 est la pire (472 MB envoyés, 4,7 s) et oublie les "
                   "produits jamais commandés."])
    query_section(ctx, "Q3", "7.3 Q3 — lignes de commande d'une date",
                  "4·10<super>9</super> commandes sur 365 jours : ~11 millions de résultats.",
                  ["Le temps est dominé par le réseau : 438 MB à 100 MB/s, ~4,4 s dans toutes les bases.",
                   "Sharder sur date n'aide pas : un seul serveur lit 3,9 GB (point chaud) et reçoit toutes les "
                   "insertions du jour.",
                   "Le CO2 suit la RAM lue : DB4 ×3,5, <b>DB5 ×265</b> (37,7 kg) car les 10<super>5</super> "
                   "produits de 13,4 MB sont lus."])

    h1("8. Section 3.2 : requêtes de jointure")
    query_section(ctx, "Q4", "8.1 Q4 — stock d'un entrepôt (Stock ⋈ Product)",
                  "Un entrepôt contient 2·10<super>7</super> / 200 = 100 000 stocks : 100 000 recherches dans Product.",
                  ["DB1 avec sharding : 2,8 kg (chaque recherche relit 1 MB d'index, 100 GB au total). <b>Sans "
                   "sharding : 2 800 kg</b> (1 000 index par recherche).",
                   "DB3 : la jointure est déjà faite, un filtre suffit : <b>0,004 kg</b>, 700 fois moins.",
                   "DB2 marche sans jointure mais lit les 10<super>5</super> produits.",
                   "DB4 est inadaptée : chaque recherche ramène 40 000 commandes."])
    query_section(ctx, "Q5", "8.2 Q5 — produits Apple dans les entrepôts (Product ⋈ Stock)",
                  "50 produits Apple, 200 stocks chacun : 10 000 lignes.",
                  ["DB1 avec sharding : seulement 50 recherches, 0,0015 kg.",
                   "DB2 et DB3 : un filtre suffit (~0,0001 et 0,0004 kg).",
                   "Sans sharding, les 50 recherches lisent chacune 1 000 index : 1,4 kg.",
                   "DB4 part des 2 000 000 commandes Apple (doublons) : à éviter."])

    # ------------------------------------------------------------------
    h1("9. Synthèse : meilleure option par requête")
    rows = [["Requête", "DB1", "DB2", "DB3", "DB4", "DB5"]]
    for q in ["Q1", "Q2", "Q3", "Q4", "Q5"]:
        best = {}
        for case in CASES[q]:
            r = compute(ctx, case)
            if case["db"] not in best or r["co2"] < best[case["db"]][0]:
                best[case["db"]] = (r["co2"], case["shard"])
        rows.append([q] + [f"{num_html(best[i][0])} kg<br/><font size='7'>{best[i][1]}</font>" if i in best else "—"
                           for i in range(1, 6)])
    table(rows, [1.6, 3.0, 3.0, 3.0, 2.9, 2.9], small=True)
    p("CO2 de la meilleure stratégie de sharding pour chaque requête et chaque base. Aucune base n'est la meilleure "
      "partout : DB1 est bonne pour les filtres simples mais paie les jointures, DB3 est excellente pour Q4/Q5 mais "
      "renvoie des doublons pour Q2. La partie 5 pondère par les fréquences pour choisir.")
    note("<b>Cas Q3 :</b> le sharding sur date donne le CO2 le plus faible (un seul index lu), mais il concentre "
         "toutes les commandes d'une journée sur un serveur (point chaud). Il faut aussi regarder le temps et "
         "l'équilibre de charge.")

    h1("10. Tests")
    table([
        ["Test", "Ce qui est vérifié (valeurs calculées à la main)"],
        [c("test_query_and_msg_sizes"), "size_query Q1 = 40 B, size_msg Q1 = 112 B, size_msg Q2 = 236 B"],
        [c("test_key_in_nested_object_and_array"), "name dans Stock.Product (DB3), quantity dans Product.Stock[] (DB2)"],
        [c("test_unknown_key"), "une clé absente lève une KeyError"],
        [c("test_q1_with_sharding"), "réseau 152 B, RAM 1 000 152 B, temps et CO2 (section 7.1)"],
        [c("test_q1_without_sharding"), "réseau 40 112 B, RAM totale 1 000 000 152 B"],
        [c("test_q2_apple"), "50 résultats, réseau 11 892 B, RAM 1 058 800 B"],
        [c("test_default_selectivity"), "sans sélectivité donnée : 10<super>5</super> / 5 000 = 20 produits"],
        [c("test_filter_in_array_db2"), "DB2 Q1 : 1 Product lu (27 588 B) pour 1 élément renvoyé"],
        [c("test_filter_in_array_db5"), "DB5 Q3 : 4·10<super>9</super>/365 résultats, 10<super>5</super> produits lus"],
        [c("test_full_scan"), "sans index : chaque serveur lit ses 20 000 stocks"],
        [c("test_q5_db1_with_sharding"), "nested loop : réseau 12 892 + 50 × 8 020 B"],
    ], [6.2, 10.2], small=True)

    h1("11. Hypothèses et limites")
    bullets([
        "Débit réseau de 100 MB/s (bas de la fourchette de la slide 91, cohérent avec le rapport 250 de la slide 110).",
        "Index de 1 MB lu par <b>chaque</b> serveur contacté et à <b>chaque</b> recherche d'un nested loop.",
        "Valeurs réparties uniformément ; clés d'un AND indépendantes.",
        "Un filtre sur une clé de tableau ne réduit pas le nombre de documents lus.",
        "Les doublons de DB3/DB4 sont renvoyés tels quels puis dédoublonnés côté application.",
        "On ne peut pas sharder sur une clé contenue dans un tableau (MongoDB l'interdit).",
    ])

    h1("12. Questions probables à l'oral")
    qa_list([
        ("Pourquoi le CO2 est-il multiplié par 1 000 sans sharding alors que le temps change peu ?",
         "Le temps prend le MAX des serveurs (parallèles), le CO2 la SOMME (chaque serveur consomme) : 1 000 × 1 MB "
         "d'index = 1 GB lu pour un seul document."),
        ("D'où viennent size_query et size_msg ?",
         "Des clés du WHERE et du SELECT, avec le barème de la partie 2 (12 B + valeur). Ex. Q1 : IDP 20 + IDW 20 = "
         "40 B ; quantity 20 + location 92 = 112 B. C'est notre interprétation de la slide 96."),
        ("Pourquoi DB2 et DB5 lisent-elles plus de RAM que DB1 pour Q2 ?",
         "Un serveur lit le document entier, tableaux compris. La projection ne réduit que ce qui est envoyé."),
        ("Que fait nested_loop exactement ?",
         "C1' + |C1'| × C2' : coût du filtre sur C1 + coût d'une recherche dans C2 × nombre de résultats de C1."),
        ("Pourquoi le nested loop de Q4 coûte-t-il si cher ?",
         "100 000 recherches, chacune relit 1 MB d'index : 100 GB avec sharding, 100 TB sans. En DB3 un filtre suffit."),
        ("Comment est calculé le nombre de documents lus en DB5 pour Q3 ?",
         "min(nb_docs × sélectivité hors tableau, nb_res) = min(10<super>5</super> × 1, 1,1·10<super>7</super>) = "
         "10<super>5</super>."),
    ])
