"""PDF de la partie 4 : requêtes d'agrégation (section 4.1, homework 4.2)."""
import math

from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, Spacer, CondPageBreak

from pdf_lib import (S, story, h1, h2, h3, p, bullets, c, code, code_flowable, src, table, table_flowable,
                     note, quote, qa_list, fmt, num, num_html, CALC_BG)
import partie3

TITLE = "Partie 4 — Requêtes d'agrégation"
SUBTITLE = ("Sections 4.1 et 4.2 du sujet : modèle Map / Shuffle / Reduce, opérateurs d'agrégation avec ou "
            "sans sharding, coût de Q6 et Q7 sur DB1 à DB5")
OUTPUT = "partie4_agregats/explication.pdf"

NB = 20  # une valeur agrégée = 12 B de clé + 8 B de nombre
JOIN_PROD = dict(coll="Product", key="IDP", ok=["name", "price"])
JOIN_STOCK = dict(coll="Stock", key="IDP", ok=["name", "price"])


def A(db, mode, coll, gk, ak, ok, shard, index, algo, why, fk=None, nb_groups=None, k=100, join=None,
      filter_on_shard=False):
    return dict(db=db, mode=mode, coll=coll, gk=gk, ak=ak, ok=ok, shard=shard, index=index, algo=algo, why=why,
                fk=fk or [], nb_groups=nb_groups, k=k, join=join, filter_on_shard=filter_on_shard)


# Mêmes cas que partie4_agregats/queries.py
CASES = {
    "Q6": [
        A(1, "with", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDP, Prod #IDP", "OL : aucun / Prod : IDP",
          "Map/Reduce sans shuffle + NL",
          "OrderLine est shardée sur IDP, la clé du GROUP BY : toutes les commandes d'un produit sont sur le même "
          "serveur, chaque serveur calcule ses groupes en entier, pas de shuffle (slide 99). Product est shardée "
          "sur IDP pour la jointure.", join=JOIN_PROD),
        A(1, "without", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDC, Prod #IDP", "OL : aucun / Prod : IDP",
          "Map/Reduce avec shuffle + NL",
          "OrderLine est shardée sur IDC (choix favorable à Q7) : les commandes d'un produit sont réparties sur "
          "tous les serveurs. Chaque serveur calcule des sommes partielles et les envoie au serveur chargé du "
          "produit : c'est le shuffle (slide 98).", join=JOIN_PROD),
        A(2, "with", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDP, Prod #IDP", "OL : aucun / Prod : IDP",
          "Map/Reduce sans shuffle + NL",
          "OrderLine est identique à DB1 ; seule la jointure change : chaque recherche lit un Product de 27 588 B.",
          join=JOIN_PROD),
        A(2, "without", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDC, Prod #IDP", "OL : aucun / Prod : IDP",
          "Map/Reduce avec shuffle + NL", "Comme DB1 avec shuffle, avec les gros Product de DB2.", join=JOIN_PROD),
        A(3, "with", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDP, St #Product.IDP",
          "OL : aucun / St : Product.IDP", "Map/Reduce sans shuffle + NL (doublons)",
          "Pas de collection Product en DB3 : nom et prix sont dans Stock.Product. Chaque recherche renvoie les 200 "
          "stocks du produit (doublons).", join=JOIN_STOCK),
        A(4, "with", "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"], "OL #Product.IDP", "aucun",
          "Map/Reduce sans shuffle",
          "Le produit est recopié dans chaque commande : nom et prix sont renvoyés avec chaque groupe, <b>pas de "
          "jointure</b>. Mais chaque commande pèse 1 524 B au lieu de 356 B."),
        A(4, "without", "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"], "OL #IDC", "aucun",
          "Map/Reduce avec shuffle",
          "Comme ci-dessus avec shuffle ; chaque paire envoyée contient aussi nom et prix (276 B au lieu de 40 B)."),
        A(5, "with", "Product", ["IDP"], ["quantity"], ["IDP", "name", "price"], "Prod #IDP", "aucun",
          "Map/Reduce sans shuffle",
          "Les commandes sont dans le produit : chaque groupe est un document Product, la somme se fait dans le "
          "document. Pas de shuffle, pas de jointure."),
    ],
    "Q7": [
        A(1, "without", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDC, Prod #IDP", "OL : IDC / Prod : IDP",
          "Shard + Map/Reduce + NL",
          "OrderLine est shardée sur IDC, la clé du WHERE : les 400 commandes du client 125 sont sur un seul "
          "serveur (S = 1). IDP n'est pas la clé de sharding, donc l'opérateur est « sans sharding » (avec "
          "shuffle), mais le shuffle reste sur ce serveur.",
          fk=["IDC"], nb_groups=20, k=1, join=JOIN_PROD, filter_on_shard=True),
        A(1, "with", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDP, Prod #IDP", "OL : IDC / Prod : IDP",
          "Map/Reduce sans shuffle + NL",
          "OrderLine shardée sur IDP (choix favorable à Q6) : pas de shuffle, mais IDC n'est pas la clé de sharding "
          "et les 1 000 serveurs cherchent le client 125 dans leur index.",
          fk=["IDC"], nb_groups=20, k=1, join=JOIN_PROD),
        A(2, "without", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDC, Prod #IDP", "OL : IDC / Prod : IDP",
          "Shard + Map/Reduce + NL", "Comme DB1, mais la recherche dans Product lit 27 588 B.",
          fk=["IDC"], nb_groups=20, k=1, join=JOIN_PROD, filter_on_shard=True),
        A(2, "with", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDP, Prod #IDP", "OL : IDC / Prod : IDP",
          "Map/Reduce sans shuffle + NL", "Comme DB1 sans shuffle, avec le gros Product de DB2.",
          fk=["IDC"], nb_groups=20, k=1, join=JOIN_PROD),
        A(3, "without", "OrderLine", ["IDP"], ["quantity"], ["IDP"], "OL #IDC, St #Product.IDP",
          "OL : IDC / St : Product.IDP", "Shard + Map/Reduce + NL",
          "Pas de collection Product : le nom est cherché dans Stock.Product (200 doublons).",
          fk=["IDC"], nb_groups=20, k=1, join=JOIN_STOCK, filter_on_shard=True),
        A(4, "without", "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"], "OL #IDC", "IDC",
          "Shard + Map/Reduce", "Le produit est dans chaque commande : pas de jointure, et 1 seul serveur.",
          fk=["IDC"], nb_groups=20, k=1, filter_on_shard=True),
        A(4, "with", "OrderLine", ["IDP"], ["quantity"], ["IDP", "name", "price"], "OL #Product.IDP", "IDC",
          "Map/Reduce sans shuffle", "Pas de shuffle, mais les 1 000 serveurs lisent leur index sur IDC.",
          fk=["IDC"], nb_groups=20, k=1),
        A(5, "with", "Product", ["IDP"], ["quantity"], ["IDP", "name", "price"], "Prod #IDP",
          "OrderLine.IDC (multiclé)", "Map/Reduce sans shuffle (tableau)",
          "IDC est dans le tableau Product.OrderLine[] : on ne peut pas sharder dessus, les 1 000 serveurs "
          "travaillent. Chaque produit lu pèse 13,4 MB.", fk=["IDC"], nb_groups=20, k=1),
    ],
}

SQL = {
    "Q6": """SELECT P.name, P.price, OL.NB
FROM Product P JOIN (
    SELECT O.IDP, SUM(O.quantity) AS NB
    FROM OrderLine O
    GROUP BY O.IDP
) OL ON P.IDP = OL.IDP
ORDER BY OL.NB DESC
LIMIT 100;      -- le sujet écrit LIMIT 1 mais le texte dit « les 100 produits »""",
    "Q7": """SELECT P.name, P.price, OL.NB
FROM Product P JOIN (
    SELECT O.IDP, SUM(O.quantity) AS NB
    FROM OrderLine O
    WHERE O.idClient = 125
    GROUP BY O.IDP
) OL ON P.IDP = OL.IDP
ORDER BY OL.NB DESC
LIMIT 1;""",
}

MQL = {
    "Q6": """DB1, DB2 (agrégat puis jointure côté application) :
  top = db.OrderLine.aggregate([
          {$group: {_id: "$IDP", NB: {$sum: "$quantity"}}},
          {$sort: {NB: -1}}, {$limit: 100} ])
  pour chaque g de top :  db.Product.findOne({IDP: g._id}, {name: 1, price: 1})
DB3 : même agrégat, puis db.Stock.find({"Product.IDP": g._id}, {"Product.name": 1, "Product.price": 1})
DB4 (le produit est dans la commande) :
  db.OrderLine.aggregate([
    {$group: {_id: "$Product.IDP", name: {$first: "$Product.name"},
              price: {$first: "$Product.price"}, NB: {$sum: "$quantity"}}},
    {$sort: {NB: -1}}, {$limit: 100} ])
DB5 (les commandes sont dans le produit) :
  db.Product.aggregate([
    {$project: {IDP: 1, name: 1, price: 1, NB: {$sum: "$OrderLine.quantity"}}},
    {$sort: {NB: -1}}, {$limit: 100} ])""",
    "Q7": """DB1, DB2 :
  top = db.OrderLine.aggregate([
          {$match: {IDC: 125}},
          {$group: {_id: "$IDP", NB: {$sum: "$quantity"}}},
          {$sort: {NB: -1}}, {$limit: 1} ])
  db.Product.findOne({IDP: top[0]._id}, {name: 1, price: 1})
DB3 : même agrégat, puis db.Stock.find({"Product.IDP": top[0]._id}, ...)
DB4 :
  db.OrderLine.aggregate([
    {$match: {IDC: 125}},
    {$group: {_id: "$Product.IDP", name: {$first: "$Product.name"},
              price: {$first: "$Product.price"}, NB: {$sum: "$quantity"}}},
    {$sort: {NB: -1}}, {$limit: 1} ])
DB5 :
  db.Product.aggregate([
    {$match: {"OrderLine.IDC": 125}}, {$unwind: "$OrderLine"},
    {$match: {"OrderLine.IDC": 125}},
    {$group: {_id: "$IDP", name: {$first: "$name"}, price: {$first: "$price"},
              NB: {$sum: "$OrderLine.quantity"}}},
    {$sort: {NB: -1}}, {$limit: 1} ])""",
}


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


def run_agg(ctx, d, case):
    agg = ctx["agg"]
    if case["mode"] == "with":
        return agg.aggregate_with_sharding(d, case["coll"], case["gk"], case["ak"], case["ok"], ctx["params"],
                                           filter_keys=case["fk"] or None, nb_groups=case["nb_groups"])
    return agg.aggregate_without_sharding(d, case["coll"], case["gk"], case["ak"], case["ok"], ctx["params"],
                                          filter_keys=case["fk"] or None, nb_groups=case["nb_groups"],
                                          filter_on_sharding_key=case["filter_on_shard"])


def compute(ctx, case):
    d = ctx["dbs"][case["db"]]
    a = run_agg(ctx, d, case)
    top = ctx["agg"].limit(a, case["k"])
    if case["join"] is None:
        return a, top
    j = case["join"]
    return a, ctx["ops"].nested_loop_with_sharding(d, top, j["coll"], j["key"], j["ok"], ctx["params"])


def detail_aggregate(ctx, d, dbname, case):
    """Recalcule toutes les variables d'un agrégat (mêmes étapes que aggregate_op) et vérifie le résultat."""
    ops, params = ctx["ops"], ctx["params"]
    coll_name, gk, ak, ok, fk = case["coll"], case["gk"], case["ak"], case["ok"], case["fk"]
    coll = d.collections[coll_name]
    servers = d.stats["servers"]
    nb_docs = d.stats["nb_docs"]
    shard1 = case["shard"].split(",")[0]

    if case["mode"] == "with":
        Sv = servers
        s_txt = (f"collection shardée sur la clé du GROUP BY ({shard1}) : tous les serveurs calculent leurs groupes"
                 + (" (le filtre ne porte pas sur la clé de sharding)" if fk else " (pas de filtre : tout est lu)"))
    elif case["filter_on_shard"]:
        Sv = 1
        s_txt = f"le WHERE porte sur la clé de sharding ({shard1}) : un seul serveur a les données (slide 93)"
    else:
        Sv = servers
        s_txt = "pas de sharding sur la clé de groupe ni sur le filtre : tous les serveurs"

    # Map : comme filter_op
    sel_total, sel_root, sel_txt, array_filter = 1, 1, [], False
    for k in fk:
        _, array = ops.get_key(d, coll_name, k)
        dist = d.stats["distinct_values"][k]
        sel_total *= 1 / dist
        t = f"{k} = 125 : 1 / {fmt(dist)} (valeurs distinctes, data/stats.json)"
        if array is not None:
            t += f" — <i>clé dans le tableau {array.name}</i>"
            array_filter = True
        else:
            sel_root *= 1 / dist
        sel_txt.append(t)
    nb_lines_all, lines_txt = coll.nb_docs, f"nb_docs({coll_name}) = {fmt(coll.nb_docs)}"
    for k in gk + ak:
        _, array = ops.get_key(d, coll_name, k)
        if array is not None:
            L = d.avg_array_length(array.name, coll_name)
            nb_lines_all = coll.nb_docs * L
            lines_txt = (f"{k} est dans le tableau {array.name} : {fmt(coll.nb_docs)} × {fmt(L)} "
                         f"(= {fmt(nb_docs[array.name])} / {fmt(nb_docs[coll_name])})")
            break
    nb_lines = sel_total * nb_lines_all
    docs_read = min(coll.nb_docs * sel_root, nb_lines)

    if case["nb_groups"] is not None:
        nb_groups = case["nb_groups"]
        g_txt = "donné par le sujet : « un client commande 20 produits différents » (paramètre nb_groups)"
    else:
        dist = 1
        for k in gk:
            dist *= d.stats["distinct_values"][k]
        nb_groups = min(dist, nb_lines)
        g_txt = f"min(valeurs distinctes de {', '.join(gk)}, nb lignes) = min({fmt(dist)}, {num_html(nb_lines)})"

    def parts(keys):
        return [(k, d.field_size(ops.get_key(d, coll_name, k)[0], coll_name)) for k in keys]
    q_parts, o_parts = parts(fk + gk), parts(ok)
    size_query = sum(v for _, v in q_parts)
    size_msg = sum(v for _, v in o_parts) + NB * len(ak)
    size_doc = d.document_size(coll_name)

    keys_per_server = min(nb_groups, nb_lines / Sv)
    shuffle_needed = case["mode"] == "without"
    shuffle = keys_per_server * Sv if shuffle_needed else 0
    idx = params["index_size"] if fk else 0
    red_local = docs_read / Sv * size_doc * 2
    red_global = shuffle / Sv * size_msg * 2
    ram_max = idx + red_local + red_global
    ram_tot = Sv * ram_max
    net = Sv * size_query + shuffle * size_msg + nb_groups * size_msg
    t_net, t_ram = net / params["bandwidth_network"], ram_max / params["bandwidth_ram"]
    co2_net, co2_ram = net / 1e9 * params["co2_network"], ram_tot / 1e9 * params["co2_ram"]
    price = net / 1e9 * params["external_fees"]

    r = run_agg(ctx, d, case)
    for key, mine in [("nb_res", nb_groups), ("shuffle", shuffle), ("vol_network", net), ("vol_ram_max", ram_max),
                      ("vol_ram_total", ram_tot), ("time", t_net + t_ram), ("co2", co2_net + co2_ram),
                      ("price", price), ("nb_lines", nb_lines), ("nb_docs_read", docs_read)]:
        assert close(r[key], mine), (dbname, coll_name, key, r[key], mine)

    if fk:
        lines_row = ["nb lignes", num_html(nb_lines), "sélectivité × lignes = " + " × ".join(sel_txt) +
                     f" × {lines_txt}"]
    else:
        lines_row = ["nb lignes", num_html(nb_lines), f"pas de filtre : toutes les lignes, {lines_txt}"]
    if array_filter or (not fk and nb_lines != coll.nb_docs):
        dr_txt = (f"min(nb_docs × sélectivité hors tableau, nb lignes) = min({fmt(coll.nb_docs)} × "
                  f"{num_html(sel_root)}, {num_html(nb_lines)}) : les lignes sont dans les documents {coll_name}")
    else:
        dr_txt = "= nb lignes (chaque ligne est un document)"
    if shuffle_needed:
        sh_txt = (f"min(nb groupes, nb lignes / S) × S = min({num_html(nb_groups)}, {num_html(nb_lines / Sv)}) × "
                  f"{fmt(Sv)} : une paire par clé de groupe et par serveur (slide 98)")
    else:
        sh_txt = "0 : collection shardée sur la clé de groupe, chaque groupe est entier sur un serveur (slide 99)"
    rows = [
        ["Variable", "Valeur", "D'où vient la valeur"],
        ["Collection", f"{coll_name} ({dbname})", "collection qui contient les lignes à agréger dans cette base"],
        ["S", fmt(Sv), s_txt],
        lines_row,
        ["docs lus", num_html(docs_read), dr_txt],
        ["nb groupes", num_html(nb_groups), g_txt],
        [c("size_query"), f"{fmt(size_query)} B", "clés du WHERE et du GROUP BY : " +
         " + ".join(f"{k} {v:g}" for k, v in q_parts)],
        [c("size_msg"), f"{fmt(size_msg)} B", "clés renvoyées : " + " + ".join(f"{k} {v:g}" for k, v in o_parts) +
         " + NB 20 (valeur agrégée : 12 B + 8 B)"],
        [c("size_doc"), f"{fmt(size_doc)} B", f"document {coll_name} complet en {dbname} (partie 2)"],
        ["shuffle", num_html(shuffle) + " paires", sh_txt],
    ]
    story.append(Paragraph("<b>Étape 1 — agrégat</b> (Map + Shuffle + Reduce) :", S["p"]))
    story.append(table_flowable(rows, [2.3, 2.7, 11.4], small=True))
    story.append(Spacer(1, 5))
    if shuffle_needed:
        sh_calc = (f"shuffle       = min(nb groupes, nb lignes / S) × S                 shuffle_volume\n"
                   f"              = min({num(nb_groups)}, {num(nb_lines)} / {num(Sv)}) × {num(Sv)}\n"
                   f"              = {num(keys_per_server)} × {num(Sv)} = {num(shuffle)} paires")
    else:
        sh_calc = "shuffle       = 0 paires (collection shardée sur la clé de groupe)    shuffle_volume"
    calc = f"""{sh_calc}

vol_network   = S × size_query + shuffle × size_msg + nb groupes × size_msg   vol_network_aggregate
              = {num(Sv)} × {num(size_query)} + {num(shuffle)} × {num(size_msg)} + {num(nb_groups)} × {num(size_msg)}
              = {num(net)} B

reduce local  = (docs lus / S) × size_doc × 2                       reduce_volume
              = ({num(docs_read)} / {num(Sv)}) × {num(size_doc)} × 2 = {num(red_local)} B
reduce global = (shuffle / S) × size_msg × 2                        reduce_volume
              = ({num(shuffle)} / {num(Sv)}) × {num(size_msg)} × 2 = {num(red_global)} B
vol_RAM max   = index + reduce local + reduce global      (index seulement s'il y a un filtre)
              = {num(idx)} + {num(red_local)} + {num(red_global)} = {num(ram_max)} B
vol_RAM tot   = S × vol_RAM max = {num(Sv)} × {num(ram_max)} = {num(ram_tot)} B

temps = {num(net)} / 100 000 000 + {num(ram_max)} / 25 000 000 000
      = {num(t_net)} + {num(t_ram)} = {num(t_net + t_ram)} s
CO2   = {num(net / 1e9)} × 0,011 + {num(ram_tot / 1e9)} × 0,028
      = {num(co2_net)} + {num(co2_ram)} = {num(co2_net + co2_ram)} kg CO2-eq
prix  = {num(net / 1e9)} × 0,011 = {num(price)} €"""
    story.append(code_flowable(calc, CALC_BG))
    story.append(Spacer(1, 8))
    return r


def detail_case(ctx, case):
    d = ctx["dbs"][case["db"]]
    dbname = f"DB{case['db']}"
    a = detail_aggregate(ctx, d, dbname, case)
    k = case["k"]
    top = ctx["agg"].limit(a, k)
    p(f"<b>Étape 2 — ORDER BY NB DESC LIMIT {k}</b> : l'application trie les {num_html(a['nb_res'])} groupes reçus "
      f"et garde les {k} premiers (" + c("limit(result, k)") + "). Le tri en RAM côté application est négligeable ; "
      f"les volumes de l'étape 1 ne changent pas (les groupes ont déjà été transférés).")
    if case["join"] is None:
        p("Pas de jointure dans cette base : nom et prix ont été renvoyés avec chaque groupe. <b>Coût final = coût "
          "de l'étape 1.</b>")
        return
    j = case["join"]
    shard2 = case["shard"].split(",")[1].strip()
    r2 = partie3.detail_filter(ctx, d, dbname, j["coll"], [j["key"]], j["ok"], "with", None, shard2,
                               f"<b>Étape 3 — UNE recherche dans {j['coll']}</b> sur {j['key']} = produit trouvé "
                               f"(répétée pour chacun des {k} produits gardés) :")
    r = ctx["ops"].nested_loop_with_sharding(d, top, j["coll"], j["key"], j["ok"], ctx["params"])
    net = top["vol_network"] + k * r2["vol_network"]
    rmax = top["vol_ram_max"] + k * r2["vol_ram_max"]
    rtot = top["vol_ram_total"] + k * r2["vol_ram_total"]
    for key, mine in [("vol_network", net), ("vol_ram_max", rmax), ("vol_ram_total", rtot),
                      ("nb_res", k * r2["nb_res"])]:
        assert close(r[key], mine), (dbname, key, r[key], mine)
    params = ctx["params"]
    t_net, t_ram = net / params["bandwidth_network"], rmax / params["bandwidth_ram"]
    co2_net, co2_ram = net / 1e9 * params["co2_network"], rtot / 1e9 * params["co2_ram"]
    p(f"<b>Étape 4 — combinaison</b> (nested loop, slide 94 : agrégat + {k} × recherche) :")
    calc = f"""n = {k} (groupes gardés par LIMIT)
nb_res      = n × nb_res(recherche) = {k} × {num(r2['nb_res'])} = {num(r['nb_res'])}
vol_network = {num(top['vol_network'])} + {k} × {num(r2['vol_network'])} = {num(net)} B
vol_RAM max = {num(top['vol_ram_max'])} + {k} × {num(r2['vol_ram_max'])} = {num(rmax)} B
vol_RAM tot = {num(top['vol_ram_total'])} + {k} × {num(r2['vol_ram_total'])} = {num(rtot)} B

temps = {num(net)} / 100 000 000 + {num(rmax)} / 25 000 000 000 = {num(t_net)} + {num(t_ram)} = {num(r['time'])} s
CO2   = {num(net / 1e9)} × 0,011 + {num(rtot / 1e9)} × 0,028 = {num(co2_net)} + {num(co2_ram)} = {num(r['co2'])} kg
prix  = {num(net / 1e9)} × 0,011 = {num(r['price'])} €"""
    story.append(code_flowable(calc, CALC_BG))
    story.append(Spacer(1, 8))


def summary_table(ctx, q):
    rows = [["Base", "Sharding", "Index local", "Algo", "nb rés.", "Shuffle", "Temps (s)", "CO₂ (kg)", "Prix (€)"]]
    for case in CASES[q]:
        a, r = compute(ctx, case)
        rows.append([f"DB{case['db']}", case["shard"], case["index"], case["algo"], num_html(r["nb_res"]),
                     num_html(a["shuffle"]), num_html(r["time"]), num_html(r["co2"]), num_html(r["price"])])
    table(rows, [0.9, 2.6, 2.0, 2.8, 1.1, 1.2, 1.9, 1.9, 2.0], align_right=(4, 5, 6, 7, 8), small=True)


def query_section(ctx, q, title, intro, analysis):
    h2(title)
    p(intro)
    code(SQL[q])
    p("<b>Traduction MQL (MongoDB)</b> selon la base :")
    code(MQL[q])
    p("<b>Tableau demandé par le sujet</b> (la colonne Shuffle donne le nombre de paires échangées) :")
    summary_table(ctx, q)
    p("<b>Analyse</b>")
    bullets(analysis)
    p("<b>Calcul détaillé de chaque ligne</b> (recalculé et vérifié contre les opérateurs du package) :")
    for case in CASES[q]:
        story.append(CondPageBreak(6 * cm))
        h3(f"{q} — DB{case['db']} — {case['algo']} ({case['shard']})")
        p("<i>Pourquoi :</i> " + case["why"])
        detail_case(ctx, case)


def build(ctx):
    agg, costs = ctx["agg"], ctx["costs"]

    h1("1. Le but de la partie")
    p("Après les filtres et les jointures, la partie 4 traite les requêtes d'<b>agrégation</b> (GROUP BY + SUM), "
      "calculées par un mécanisme Map / Reduce sur les serveurs.")
    table([
        ["Section", "Consigne du sujet"],
        ["4.1", "Q6 : les 100 produits les plus commandés (nom, prix, somme des quantités). Q7 : le produit le plus "
                "commandé par le client 125. Même tableau qu'en partie 3, avec l'algo Map/Reduce."],
        ["4.2 (homework)", "Un package avec les opérateurs « aggregate with sharding » et « aggregate without "
                           "sharding ». Entrées : la collection, la ou les clés de regroupement (liées aux stats), le "
                           "format de sortie, une clé filtrée optionnelle. Sorties : nombre de documents / de clés "
                           "distinctes et taille, coûts. Recommandé : des fonctions pour le volume, le shuffle, le "
                           "reduce. Tester avec Q6 et Q7."],
    ], [2.8, 13.6])
    quote("« It should be recommended to provide functions that compute different type of costs which estimates "
          "the volume of data, shuffle, reduce, etc. » — sujet, 4.2")

    h1("2. La démarche")
    bullets([
        "<b>Reprendre le modèle Map / Shuffle / Reduce</b> des slides 98 à 100.",
        "<b>Réutiliser le filtre de la partie 3 pour le Map</b> : « Filter data first (S) => Map » (slide 98).",
        "<b>Ajouter trois fonctions de coût</b> dans " + c("costs.py") + " : volume du shuffle, volume du reduce, "
        "volume réseau d'un agrégat.",
        "<b>Distinguer « avec » et « sans sharding »</b> : avec sharding sur la clé de groupe, pas de shuffle.",
        "<b>Enchaîner avec la partie 3</b> : " + c("limit") + " garde les k premiers groupes, puis un nested loop "
        "cherche leur nom et leur prix.",
    ])

    h1("3. Les fichiers et comment lancer")
    table([
        ["Fichier", "Rôle"],
        [c("bigdata_sim/aggregates.py"), "aggregate_op (le calcul), les 2 opérateurs demandés, et limit."],
        [c("bigdata_sim/costs.py"), "shuffle_volume, reduce_volume, vol_network_aggregate (+ fonctions de la partie 3)."],
        [c("partie4_agregats/queries.py"), "Le tableau du sujet pour Q6 et Q7 sur DB1 à DB5."],
        [c("partie4_agregats/test_aggregates.py"), "10 tests calculés à la main."],
    ], [5.8, 10.6])
    code("python -m partie4_agregats.queries        # depuis la racine du projet")
    bullets([
        "<b>Mêmes fonctions de coût</b> qu'en partie 3 pour le temps, le CO2 et le prix : seuls les volumes changent.",
        "<b>Même format de résultat</b> qu'un filtre : on peut le passer directement à " +
        c("nested_loop_with_sharding") + ".",
        c("partie4_agregats/queries.py") + " réutilise l'affichage et les bases de la partie 3 au lieu de les recopier.",
    ])

    h1("4. Le modèle de coût des agrégats (slides 98 à 100)")
    code("""1. Map      : chaque serveur filtre ses documents              (S serveurs, comme un filtre)
2. Shuffle  : chaque serveur envoie une paire (clé, valeur partielle) par clé de groupe
              shuffle = nb clés par serveur × nb serveurs          (slide 98 : « Avg »)
              shuffle = 0 si sharding sur la clé de groupe         (slide 99)
3. Reduce   : reduce = nb docs × taille × 2                        (lecture + écriture, slide 100)
              local  : documents lus par le serveur × size_doc
              global : paires reçues par le shuffle × size_msg

vol_network      = S × size_query + shuffle × size_msg + |res| × size_msg       (slide 100)
vol_RAM(serveur) = index (s'il y a un filtre) + reduce local + reduce global
temps, CO2, prix : mêmes formules qu'en partie 3 (MAX des vol_RAM pour le temps, SOMME pour le CO2)""")
    table([
        ["Variable", "Définition", "Comment on l'obtient"],
        ["S", "serveurs qui travaillent", "1 si le WHERE porte sur la clé de sharding, sinon tous"],
        ["nb lignes", "lignes qui passent le filtre", "calcul de " + c("filter_op") + " (partie 3)"],
        ["docs lus", "documents lus pour obtenir ces lignes", "calcul de " + c("filter_op")],
        ["nb groupes", "valeurs du GROUP BY = |res|", "valeurs distinctes (stats) sans dépasser nb lignes, ou "
         + c("nb_groups")],
        ["clés par serveur", "groupes présents sur un serveur", "min(nb groupes, nb lignes / S)"],
        ["shuffle", "paires échangées entre serveurs", "clés par serveur × S, ou 0"],
        [c("size_query"), "taille de la requête", "clés du WHERE + clés du GROUP BY"],
        [c("size_msg"), "taille d'une paire / d'un groupe", "clés renvoyées + 20 B par valeur agrégée (NB)"],
    ], [2.6, 4.6, 9.2])
    note("<b>Pourquoi « clés par serveur × S » ?</b> Sans sharding sur la clé de groupe, chaque serveur fait d'abord "
         "une somme partielle par produit qu'il possède (reduce local), puis envoie <b>une</b> paire par produit au "
         "serveur responsable. Pour Q6 en DB1, chaque serveur a 4·10<super>6</super> commandes qui couvrent les "
         "10<super>5</super> produits : 10<super>5</super> paires par serveur, 10<super>8</super> au total (« Max = "
         "#key × #shard », slide 98).")

    h1("5. Le code")
    h2("5.1 Les fonctions de coût des agrégats (costs.py)")
    for fn, txt in [
        (costs.shuffle_volume, "Slides 98 et 99. Exemple, Q6 sans sharding : " +
         c("shuffle_volume(100 000, 1 000, True)") + f" = {fmt(costs.shuffle_volume(100_000, 1000, True))} paires ; "
         "avec sharding sur la clé de groupe : 0."),
        (costs.reduce_volume, "Slide 100 : chaque document est lu puis écrit, d'où le × 2. Exemple, Q7 : " +
         c("reduce_volume(400, 356)") + f" = {fmt(costs.reduce_volume(400, 356))} B."),
        (costs.vol_network_aggregate, "Slide 100 : la requête part vers S serveurs, les paires du shuffle circulent "
         "entre serveurs, puis les groupes reviennent. Exemple, Q7 : " + c("vol_network_aggregate(1, 40, 20, 20, 40)") +
         f" = {fmt(costs.vol_network_aggregate(1, 40, 20, 20, 40))} B."),
    ]:
        h3(fn.__name__)
        code(src(fn))
        p(txt)
    h2("5.2 aggregate_op : le cœur du calcul")
    code(src(agg.aggregate_op))
    bullets([
        "<b>Map</b> : appel de " + c("filter_op") + " avec les clés du WHERE et, en clés de sortie, les clés de "
        "groupe + agrégées. En DB5, " + c("quantity") + " est dans le tableau OrderLine : les lignes sont les "
        "commandes (4·10<super>9</super>), pas les produits.",
        "<b>Nombre de groupes</b> : valeurs distinctes des clés de groupe, sans dépasser le nombre de lignes, sauf si "
        + c("nb_groups") + " est donné.",
        "<b>Tailles</b> : " + c("size_query") + " = WHERE + GROUP BY ; " + c("size_msg") + " = clés renvoyées + 20 B "
        "(" + c("KEY_SIZE + TYPE_SIZES['number']") + ") par valeur agrégée.",
        "<b>Shuffle</b> : " + c("shuffle_volume(min(nb_groups, nb_lines / S), S, shuffle_needed)") + ".",
        "<b>Reduce</b> : " + c("reduce_volume") + " sur les documents lus (local) puis sur les paires reçues "
        "(global). L'index (1 MB) n'est compté que s'il y a un filtre.",
        "<b>Volumes et coûts</b> : " + c("vol_network_aggregate") + ", puis les fonctions de la partie 3.",
    ])
    h2("5.3 aggregate_with_sharding / aggregate_without_sharding")
    code(src(agg.aggregate_with_sharding) + "\n" + src(agg.aggregate_without_sharding))
    p("« Avec sharding » suit la slide 99 : la collection est shardée sur la <b>clé de groupe</b>, pas de shuffle. "
      "Attention, ce n'est pas le même sens qu'en partie 3 (« le filtre porte sur la clé de sharding »). Pour un "
      "agrégat filtré, les deux questions sont indépendantes : c'est le rôle de " + c("filter_on_sharding_key") +
      " (Q7 avec OrderLine shardée sur IDC : S = 1, mais avec shuffle).")
    h2("5.4 limit")
    code(src(agg.limit))
    p("Garde k résultats sans changer les volumes (les groupes sont déjà chez l'application, qui les trie). La "
      "jointure qui suit ne fait que k recherches (100 pour Q6, 1 pour Q7) au lieu de 10<super>5</super>.")

    h1("6. Section 4.1 : Q6 et Q7")
    query_section(ctx, "Q6", "6.1 Q6 — les 100 produits les plus commandés",
                  "Agrégat sur les 4·10<super>9</super> commandes, 10<super>5</super> groupes, puis jointure pour les "
                  "100 premiers. Le texte dit « les 100 produits », le SQL dit LIMIT 1 : on garde 100.",
                  ["Le <b>shuffle</b> fait la différence de temps : sans sharding sur IDP, 10<super>8</super> paires × "
                   "40 B = 4 GB, soit <b>40 s</b> au lieu de 0,16 s.",
                   "Le <b>CO2 reste énorme partout (~80 kg)</b> : il faut lire les 1,4 TB d'OrderLine, × 2.",
                   "<b>DB4</b> évite la jointure mais lit des commandes 4 fois plus grosses : <b>341 kg</b>.",
                   "<b>DB5</b> est la moins chère (75 kg) : chaque groupe est un document, sans IDP dans les commandes.",
                   "La jointure ne coûte presque rien : 100 recherches grâce au LIMIT."])
    query_section(ctx, "Q7", "6.2 Q7 — le produit le plus commandé par le client 125",
                  "Filtre IDC = 125 : 4·10<super>9</super> / 10<super>7</super> = 400 commandes ; le sujet dit 20 "
                  "produits différents : 20 groupes. Puis jointure pour 1 produit.",
                  ["L'inverse de Q6 : OrderLine shardée sur <b>IDC</b> donne 1 serveur et <b>0,00006 kg</b> ; shardée "
                   "sur IDP, pas de shuffle mais 1 000 index lus : <b>0,028 kg</b>, 400 fois plus.",
                   "Le shuffle de 20 paires est négligeable : c'est le nombre de serveurs qui compte.",
                   "DB4 est la meilleure (pas de jointure, 1 serveur) ; DB5 la pire (IDC dans un tableau, produits de "
                   "13,4 MB)."])

    h1("7. Synthèse")
    rows = [["Requête", "DB1", "DB2", "DB3", "DB4", "DB5"]]
    for q in ["Q6", "Q7"]:
        best = {}
        for case in CASES[q]:
            _, r = compute(ctx, case)
            if case["db"] not in best or r["co2"] < best[case["db"]][0]:
                best[case["db"]] = (r["co2"], r["time"], case["shard"])
        rows.append([q] + [f"{num_html(best[i][0])} kg / {num_html(best[i][1])} s<br/>"
                           f"<font size='7'>{best[i][2]}</font>" for i in range(1, 6)])
    table(rows, [1.4, 3.0, 3.0, 3.0, 3.0, 3.0], small=True)
    bullets([
        "Q6 veut OrderLine shardée sur <b>IDP</b> ; Q7 la veut shardée sur <b>IDC</b>. Une collection n'a qu'une clé "
        "de sharding : il faut choisir selon la fréquence des requêtes (partie 5).",
        "Un agrégat sur toute la collection coûte cher en CO2 quel que soit le sharding : si Q6 est fréquente, une "
        "<b>matérialisation</b> (slide 21 : stocker NB dans Product) serait à étudier.",
        "Les dénormalisations qui grossissent OrderLine (DB4) sont pénalisées par tous les agrégats.",
    ])

    h1("8. Tests")
    table([
        ["Test", "Ce qui est vérifié"],
        [c("test_shuffle_volume"), "10<super>5</super> × 1 000 = 10<super>8</super> paires ; 0 avec sharding sur la clé de groupe"],
        [c("test_reduce_volume"), "400 × 356 × 2"],
        [c("test_vol_network_aggregate"), "40 + 20 × 40 + 20 × 40"],
        [c("test_q6_with_sharding"), "S = 1 000, shuffle 0, 10<super>5</super> groupes, réseau et RAM"],
        [c("test_q6_without_sharding"), "shuffle 10<super>8</super>, réseau et reduce global en plus"],
        [c("test_q7_filter_on_sharding_key"), "S = 1, 400 lignes, shuffle 20, réseau et RAM"],
        [c("test_q7_with_join"), "1 résultat, réseau 1 640 + 20 + 236"],
        [c("test_denormalized_output"), "DB4 : size_msg = IDP 20 + name 92 + price 144 + NB 20"],
        [c("test_aggregate_in_array_db5"), "DB5 : 10<super>5</super> produits lus, 4·10<super>9</super> lignes"],
        [c("test_limit"), "limit garde 100 résultats sans changer les volumes"],
    ], [5.8, 10.6], small=True)

    h1("9. Hypothèses et limites")
    bullets([
        "Q6 : 100 produits (texte du sujet) et non LIMIT 1 (SQL du sujet).",
        "Q7 : 20 groupes (« un client commande 20 produits différents ») au lieu de 400 avec la répartition uniforme.",
        "DB5 Q7 : avec la répartition uniforme, 400 produits de 13,4 MB lus ; en réalité 20 (borne haute).",
        "Le tri et la limite sont faits par l'application ; leur coût CPU est négligé (slide 91).",
        "Le reduce local compte les documents entiers (size_doc), comme la slide 100.",
        "Les sommes partielles sont faites avant le shuffle (combiner) : une paire par clé et par serveur.",
    ])

    h1("10. Questions probables à l'oral")
    qa_list([
        ("Qu'est-ce que le shuffle et quand vaut-il 0 ?",
         "L'échange des sommes partielles entre serveurs pour regrouper chaque clé sur un serveur. 0 quand la "
         "collection est shardée sur la clé de groupe (slide 99)."),
        ("Pourquoi 10<super>8</super> paires de shuffle pour Q6 sans sharding ?",
         "Chaque serveur a 4·10<super>6</super> commandes qui couvrent les 10<super>5</super> produits : "
         "1 000 × 10<super>5</super>."),
        ("Pourquoi Q6 coûte ~80 kg de CO2 même sans shuffle ?",
         "Il faut lire toutes les commandes : 4·10<super>9</super> × 356 B × 2 = 2,85 TB × 0,028 kg/GB ≈ 80 kg."),
        ("Pourquoi Q7 préfère IDC alors que Q6 préfère IDP ?",
         "Q7 filtre sur un client : avec IDC, un seul serveur travaille. Q6 n'a pas de filtre : seul le shuffle peut "
         "être évité, en shardant sur la clé de groupe."),
        ("Pourquoi aggregate_op appelle-t-il filter_op ?",
         "Le Map d'un agrégat est un filtre (slide 98) : on réutilise le calcul des lignes et des documents lus."),
        ("Pourquoi des fonctions séparées pour le shuffle et le reduce ?",
         "C'est la recommandation de la 4.2 : une fonction par formule, testable seule et réutilisable."),
    ])
