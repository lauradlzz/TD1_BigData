"""PDF de la partie 5 : coût global d'une base et challenge (chapitre 5)."""
import json
import math

from pdf_lib import (S, story, h1, h2, h3, p, bullets, c, code, code_flowable, src, table, note, quote,
                     qa_list, fmt, num, num_html, flow_diagram, CALC_BG, INP, OBJ, OUT)

TITLE = "Partie 5 — Coût global et challenge"
SUBTITLE = ("Chapitre 5 du sujet : coût global d'une base (fréquences, cluster, prix, CO2), traduction "
            "automatique des requêtes en opérateurs, recherche de la dénormalisation la moins polluante")
OUTPUT = "partie5_challenge/explication.pdf"


def short(sharding):
    return ", ".join(f"{coll} #{key}" for coll, key in sharding.items()) or "—"


def build(ctx):
    dbs, params, gc, planner, strategy = ctx["dbs"], ctx["params"], ctx["gc"], ctx["planner"], ctx["strategy"]
    load_database = ctx["load_database"]
    with open("partie5_challenge/usecase/sujet.json", encoding="utf-8") as f:
        usecase = json.load(f)
    queries = usecase["queries"]
    db_list = [dbs[i] for i in range(1, 6)]
    d1 = dbs[1]

    # ------------------------------------------------------------------
    h1("1. Le but de la partie")
    p("Les parties 2 à 4 donnent le coût d'<b>une</b> requête. Le chapitre 5 demande de comparer des <b>bases "
      "entières</b> pour un ensemble de requêtes, puis de trouver la meilleure stratégie. C'est le challenge de la "
      "dernière séance, qui compte pour 30 % de la note (slide 15).")
    quote("« The goal of this last session is to challenge your program by: plug all operators for complex queries; "
          "test it with a new schema with corresponding queries and statistics; translate the queries into a "
          "sequence of operators; compute queries' costs; test different denormalizations to find the less costly "
          "and compete with other groups! » — sujet, chapitre 5")
    quote("« Challenge – 30 % : plug all packages together and apply it on a new data model & queries. Find the "
          "best strategy for the lowest carbon footprint! » — slide 15")
    table([
        ["Consigne", "Ce qu'on a fait"],
        ["Plug all operators for complex queries", "les opérateurs des parties 3 et 4 s'enchaînent (filtre → nested "
         "loop, agrégat → limit → nested loop)"],
        ["Compute queries' costs", "coût global d'une base pondéré par les fréquences : " + c("global_cost.py")],
        ["Translate the queries into a sequence of operators", "traducteur automatique : " + c("planner.py")],
        ["Test different denormalizations to find the less costly", "toutes les bases × toutes les clés de sharding, "
         "classées par CO2 : " + c("strategy.py") + ", " + c("challenge.py")],
        ["Test it with a new schema", "un schéma inventé (films) qui tourne sans modifier le code : "
         + c("exemple_challenge/")],
    ], [6.2, 10.2])

    h1("2. La démarche")
    bullets([
        "<b>Coût global</b> (slides 29, 106 à 110) : on somme le coût de chaque requête × sa fréquence, et on ajoute "
        "le coût fixe du cluster (nombre de serveurs, prix mensuel, CO2 du stockage et des serveurs).",
        "<b>Décrire les requêtes dans un fichier JSON</b>, comme en SQL (" + c("Entité.clé") + "), sans dire comment "
        "la base est dénormalisée. Le jour du challenge, on écrit seulement ces fichiers.",
        "<b>Traduire automatiquement</b> chaque requête en opérateurs selon la base : chercher où se trouve chaque "
        "entité, puis choisir filtre, nested loop ou agrégat, avec ou sans sharding.",
        "<b>Essayer toutes les combinaisons</b> de clés de sharding sur toutes les bases et les classer par CO2.",
        "<b>Vérifier</b> que le traducteur retrouve les plans écrits à la main (parties 3 et 4) et que tout marche "
        "sur un schéma inconnu.",
    ])
    flow_diagram(
        [(0, 3.9, 3.4, 1.6, "usecase.json", ["requêtes, fréquences,", "schémas, stats"], INP),
         (0, 1.6, 3.4, 1.6, "Database", ["(partie 2)"], OBJ),
         (4.4, 2.7, 3.3, 1.9, "strategy.py", ["toutes les clés", "de sharding"], None),
         (8.6, 2.7, 3.3, 1.9, "planner.py", ["requête →", "opérateurs"], None),
         (12.8, 4.1, 3.6, 1.6, "parties 3 et 4", ["filtre, nested loop,", "agrégat"], None),
         (12.8, 1.3, 3.6, 1.9, "global_cost.py", ["× fréquences,", "cluster, prix, CO2"], None),
         (8.6, 0.0, 3.3, 1.6, "classement", ["par CO2"], OUT)],
        [(3.4, 4.7, 4.4, 4.0), (3.4, 2.4, 4.4, 3.3), (7.7, 3.65, 8.6, 3.65), (11.9, 3.9, 12.8, 4.7),
         (11.9, 3.3, 12.8, 2.4), (12.8, 1.6, 11.9, 0.9), (6.05, 2.7, 8.6, 0.8)],
        5.9, "Figure 1 — Pour chaque base et chaque choix de sharding, chaque requête est traduite en opérateurs, "
             "puis le cas d'usage est chiffré et classé")

    h1("3. Les fichiers et comment lancer")
    table([
        ["Fichier", "Rôle"],
        [c("bigdata_sim/global_cost.py"), "coût global d'une base : cluster, fréquences, prix, CO2"],
        [c("bigdata_sim/planner.py"), "traduit une requête JSON en suite d'opérateurs"],
        [c("bigdata_sim/strategy.py"), "candidats de sharding, combinaisons, évaluation, classement"],
        [c("partie5_challenge/usecase/sujet.json"), "Q1 à Q7 du sujet, avec des fréquences (hypothèses)"],
        [c("partie5_challenge/challenge.py"), "lance la recherche et affiche le classement"],
        [c("partie5_challenge/global_costs.py"), "exemple de coût global avec les plans écrits à la main"],
        [c("partie5_challenge/exemple_challenge/"), "schéma inventé (films) : 3 dénormalisations, stats, requêtes"],
        [c("partie5_challenge/test_global_cost.py"), "5 tests du coût global"],
        [c("partie5_challenge/test_planner.py"), "16 tests du traducteur et de la recherche"],
    ], [6.8, 9.6])
    code("""python -m partie5_challenge.challenge partie5_challenge/usecase/sujet.json
python -m partie5_challenge.challenge partie5_challenge/exemple_challenge/usecase.json
python -m partie5_challenge.global_costs""")
    note("<b>Le jour du challenge</b>, il suffit d'écrire les fichiers d'entrée (JSON Schemas, stats, cas d'usage) "
         "et de lancer " + c("challenge.py") + " : <b>aucun code à modifier</b>.")

    # ------------------------------------------------------------------
    h1("4. Le coût global d'une base (slides 29, 106 à 110)")
    h2("4.1 Les formules")
    code("""Dimensionnement du cluster (slide 29)
  #serveurs = max( ceil(vol_DB × 3 / SSD), ceil(vol_DB / RAM) ) × 2
              (3 copies)                (toute la base en RAM)   (marge pour l'évolution)

Sur un mois, pour un cas d'usage (requêtes q avec leur fréquence freq(q))
  time(DB)   = Σ temps(q) × freq(q)                                        (slide 106)
  impact(DB) = Σ CO2(q) × freq(q)                                          (slides 109, 110)
  price(DB)  = prix(serveur) × #serveurs + Σ frais réseau(q) × freq(q)     (slides 29, 107, 110)

Coût fixe de l'infrastructure (slide 108)
  CO2 stockage = vol_DB × 3 × 0,0031 kg/GB
  CO2 serveurs = #serveurs × 1 283 kg (fabrication et fin de vie)""")
    h2("4.2 Les nouvelles constantes (data/cost_params.json)")
    rows = [["Clé", "Valeur", "Source"],
            [c("co2_storage"), "0,0031 kg CO2-eq / GB", "slide 108"],
            [c("co2_server"), "1 283 kg CO2-eq par serveur", "slide 108"],
            [c("replication"), "3 copies", "slides 29 et 107"]]
    for name, s in params["server_types"].items():
        rows.append([c(f"server_types.{name}"), f"RAM {s['ram_gb']} GB, SSD {fmt(s['ssd_gb'])} GB, "
                     f"{fmt(s['price_month'], 2)} €/mois", "slide 107 (Azure)"])
    table(rows, [4.6, 7.4, 4.4])
    h2("4.3 Les fonctions (global_cost.py)")
    for fn, txt in [
        (gc.cluster_size, "Applique la formule de la slide 29. Le volume de la base vient de " + c("database_size")
         + " (partie 2), converti en GB."),
        (gc.time_db, "Somme des temps de requête pondérés par la fréquence (secondes par mois)."),
        (gc.queries_co2, "Somme des CO2 de requête pondérés par la fréquence (kg par mois)."),
        (gc.queries_price, "Somme des frais réseau pondérés par la fréquence (€ par mois)."),
        (gc.infrastructure_co2, "Coût fixe : il ne dépend pas des requêtes et ne se mesure pas par mois, il est "
         "donc renvoyé à part."),
        (gc.global_cost, "Assemble le tout pour un type de serveur. Un cas d'usage est une liste "
         + c('{"name", "freq", "result"}') + ", où " + c("result") + " est le dictionnaire renvoyé par un opérateur."),
    ]:
        h3(fn.__name__)
        code(src(fn))
        p(txt)
    h2("4.4 Exemple détaillé : taille du cluster pour DB1")
    vol = d1.database_size() / 1e9
    calc = []
    for name, s in params["server_types"].items():
        st = math.ceil(vol * 3 / s["ssd_gb"])
        ram = math.ceil(vol / s["ram_gb"])
        n = gc.cluster_size(d1, s, params)
        calc.append(f"{name}\n"
                    f"  stockage  = ceil({num(vol)} × 3 / {fmt(s['ssd_gb'])}) = {st}\n"
                    f"  RAM       = ceil({num(vol)} / {s['ram_gb']}) = {ram}\n"
                    f"  #serveurs = max({st}, {ram}) × 2 = {n}\n"
                    f"  prix      = {n} × {num(s['price_month'])} € = {num(n * s['price_month'])} €/mois\n")
    p(f"Volume de DB1 : {num(vol)} GB (partie 2).")
    story.append(code_flowable("\n".join(calc), CALC_BG))
    p("")
    p("Les grosses machines (L8as) sont nettement moins chères ici : toute la base doit tenir en RAM, il faut 717 "
      "machines de 2 GB mais seulement 23 de 64 GB.")
    note("<b>Incohérence assumée</b> : le dimensionnement donne 46 serveurs L8as pour DB1, alors que les coûts des "
         "requêtes utilisent les 1 000 serveurs fixés par l'énoncé (" + c("data/stats.json") + "). Les deux sont "
         "gardés tels que le sujet et le cours les donnent.")

    # ------------------------------------------------------------------
    h1("5. Décrire les requêtes : le fichier de cas d'usage")
    p("Les requêtes sont écrites au niveau du modèle entité-relation (" + c("Entité.clé") + "), comme en SQL. Le "
      "fichier donne aussi les schémas à comparer, les stats, les paramètres, le type de serveur et d'éventuelles "
      "contraintes. Les chemins sont relatifs à la racine du projet.")
    q4 = next(q for q in queries if q["name"] == "Q4")
    q7 = next(q for q in queries if q["name"] == "Q7")
    extrait = {k: usecase[k] for k in ["stats", "cost_params", "server"]}
    extrait["schemas"] = usecase["schemas"][:2] + ["…"]
    extrait["queries"] = [q4, q7]
    code(json.dumps(extrait, ensure_ascii=False, indent=2))
    table([
        ["Clé d'une requête", "Sens", "Obligatoire ?"],
        [c("name"), "nom affiché", "oui"],
        [c("freq"), "nombre d'exécutions par mois", "oui"],
        [c("select"), "clés renvoyées (SELECT)", "oui"],
        [c("where"), "clés filtrées par égalité (WHERE)", "non"],
        [c("join"), "les deux clés de jointure", "si deux collections"],
        [c("group_by"), "clés du GROUP BY", "non"],
        [c("aggregate"), "clés agrégées (SUM)", "avec group_by"],
        [c("selectivity"), "sélectivité imposée {clé: valeur} (ex. Apple = 0,0005)", "non"],
        [c("nb_groups"), "nombre de groupes imposé (ex. 20 produits par client)", "non"],
        [c("limit"), "ORDER BY … LIMIT k", "non"],
    ], [3.4, 9.0, 4.0])
    rows = [["Requête", "freq / mois", "Description"]]
    descr = {"Q1": "stock d'un produit dans un entrepôt", "Q2": "produits Apple", "Q3": "commandes d'une date",
             "Q4": "stock d'un entrepôt avec le nom des produits", "Q5": "produits Apple dans les entrepôts",
             "Q6": "100 produits les plus commandés", "Q7": "produit préféré du client 125"}
    for q in queries:
        rows.append([q["name"], fmt(q["freq"]), descr[q["name"]]])
    table(rows, [2.2, 3.0, 11.2], align_right=(1,))
    note("<b>Les fréquences sont des hypothèses</b> : le sujet n'en donne pas. Elles ont été choisies pour un site "
         "marchand (consultations de stock très fréquentes, statistiques rares). Le classement final en dépend.")

    # ------------------------------------------------------------------
    h1("6. Traduire une requête en opérateurs (planner.py)")
    h2("6.1 Trouver où se trouve chaque entité")
    for fn, txt in [
        (planner.split, "Découpe " + c('"Stock.IDW"') + " en " + c('("Stock", "IDW")') + "."),
        (planner.contains_entity, "Cherche une entité imbriquée (objet ou tableau du même nom), à n'importe quelle "
         "profondeur."),
        (planner.entity_collection, "La collection qui porte le nom de l'entité, sinon celle qui l'imbrique."),
        (planner.keys_in, "Garde les clés dont l'entité est dans une collection donnée (sert à répartir le SELECT "
         "entre les deux collections d'une jointure)."),
    ]:
        h3(fn.__name__)
        code(src(fn))
        p(txt)
    rows = [["Entité"] + [f"DB{i}" for i in range(1, 6)]]
    for e in ["Product", "Stock", "OrderLine"]:
        rows.append([e] + [planner.entity_collection(dbs[i], e) for i in range(1, 6)])
    table(rows, [2.8, 2.7, 2.7, 2.7, 2.7, 2.8])
    p("C'est ce tableau qui fait toute la différence : en DB3, Product et Stock sont dans la même collection, donc Q4 "
      "devient un simple filtre ; en DB1, ils sont dans deux collections, donc il faut un nested loop.")
    h2("6.2 Choisir les opérateurs")
    for fn, txt in [
        (planner.run_filter, "Filtre avec sharding si la clé de sharding de la collection est dans le WHERE."),
        (planner.run_join, "Nested loop avec sharding si la deuxième collection est shardée sur la clé de jointure."),
        (planner.translate, "Une collection → filtre ; deux collections → filtre sur celle du WHERE puis nested loop. "
         "La première collection renvoie aussi la clé de jointure. Plus de deux collections : non géré."),
        (planner.translate_aggregate, "Agrégat sur la collection des lignes (sans shuffle si elle est shardée sur la "
         "clé de groupe), puis " + c("limit") + ", puis nested loop si des clés du SELECT sont ailleurs. Les clés "
         "du SELECT qui sont dans la même collection (nom et prix en DB4 et DB5) sont renvoyées avec chaque groupe."),
    ]:
        h3(fn.__name__)
        code(src(fn))
        p(txt)
    h2("6.3 Les plans obtenus")
    p("Plan de chaque requête avec la meilleure combinaison de sharding de chaque base (section 8) :")
    solutions = strategy.search(db_list, queries, params, usecase["server"])
    best_by_db = {}
    for s in solutions:
        best_by_db.setdefault(s["db"], s)
    rows = [["Req."] + [f"DB{i}" for i in range(1, 6)]]
    for qi, q in enumerate(queries):
        rows.append([q["name"]] + [" → ".join(best_by_db[f"DB{i}"]["details"][qi]["steps"]) for i in range(1, 6)])
    table(rows, [1.0, 3.1, 3.1, 3.1, 3.1, 3.0], small=True)
    rows = [["Base", "Sharding utilisé pour ce tableau"]]
    for i in range(1, 6):
        rows.append([f"DB{i}", short(best_by_db[f"DB{i}"]["sharding"])])
    table(rows, [2.0, 14.4], small=True)
    note("<b>Vérification</b> : les tests comparent le traducteur aux plans écrits à la main dans les parties 3 et "
         "4. Par exemple, DB1 avec Stock #IDP, Product #IDP, OrderLine #IDC donne exactement le même coût global "
         "(5 590,43 kg/mois) que " + c("global_costs.py") + ", où chaque plan est écrit à la main.")

    # ------------------------------------------------------------------
    h1("7. Chercher la meilleure stratégie (strategy.py)")
    for fn, txt in [
        (strategy.sharding_candidates, "Les seules clés qui peuvent éviter de contacter tous les serveurs sont celles "
         "d'un WHERE, d'une jointure ou d'un GROUP BY. Une clé dans un tableau est écartée (pas de sharding possible)."),
        (strategy.all_shardings, "Produit cartésien : une clé par collection."),
        (strategy.evaluate, "Traduit chaque requête, puis calcule le coût global."),
        (strategy.search, "Évalue toutes les bases et toutes les combinaisons, écarte celles qui dépassent les "
         "contraintes de temps ou de prix (slide 110 : optimiser le CO2 sous contraintes), puis trie par CO2."),
    ]:
        h3(fn.__name__)
        code(src(fn))
        p(txt)
    rows = [["Base", "Clés candidates par collection", "Combinaisons"]]
    total = 0
    for db in db_list:
        cand = strategy.sharding_candidates(db, queries)
        n = len(strategy.all_shardings(cand))
        total += n
        rows.append([db.name, " ; ".join(f"{coll} : {', '.join(keys)}" for coll, keys in cand.items()), str(n)])
    rows.append(["Total", "", str(total)])
    table(rows, [1.6, 12.4, 2.4], align_right=(2,), bold_last=True)
    p("En DB2, IDW n'est pas candidat pour Product : il est dans le tableau " + c("Product.Stock[]") + ". En DB5, "
      "date et IDC sont dans " + c("Product.OrderLine[]") + ".")

    # ------------------------------------------------------------------
    h1("8. Résultats sur le sujet")
    h2("8.1 Top 10 (CO2 des requêtes par mois)")
    rows = [["#", "Base", "Sharding", "CO₂ (kg/mois)", "Temps (s/mois)", "Prix (€/mois)", "Serveurs"]]
    for rank, s in enumerate(solutions[:10], 1):
        g = s["cost"]
        rows.append([str(rank), s["db"], short(s["sharding"]), fmt(g["co2_queries"], 2), fmt(g["time"], 1),
                     fmt(g["price"], 2), str(g["nb_servers"])])
    table(rows, [0.7, 1.2, 6.3, 2.2, 2.2, 2.4, 1.4], align_right=(3, 4, 5, 6), small=True)
    h2("8.2 Meilleure solution de chaque base")
    rows = [["Base", "Sharding", "CO₂ (kg/mois)", "Taille de la base"]]
    for name, s in sorted(best_by_db.items(), key=lambda kv: kv[1]["cost"]["co2_queries"]):
        db = next(d for d in db_list if d.name == name)
        rows.append([name, short(s["sharding"]), fmt(s["cost"]["co2_queries"], 2), fmt(db.database_size() / 1e9, 0)
                     + " GB"])
    table(rows, [1.4, 8.6, 3.2, 3.2], align_right=(2, 3))
    h2("8.3 Détail de la meilleure solution")
    best = solutions[0]
    p(f"<b>{best['db']} avec {short(best['sharding'])}</b> :")
    rows = [["Req.", "freq", "CO₂ (kg/mois)", "Temps (s/mois)", "Plan"]]
    for q in best["details"]:
        r = q["result"]
        rows.append([q["name"], fmt(q["freq"]), fmt(r["co2"] * q["freq"], 2), fmt(r["time"] * q["freq"], 1),
                     " → ".join(q["steps"])])
    g = best["cost"]
    rows.append(["Total", "", fmt(g["co2_queries"], 2), fmt(g["time"], 1), f"{fmt(g['price'], 2)} €/mois, "
                 f"{g['nb_servers']} serveurs"])
    table(rows, [1.2, 2.0, 2.4, 2.4, 8.4], align_right=(1, 2, 3), bold_last=True, small=True)
    h2("8.4 Analyse")
    bullets([
        "<b>DB3 et DB2 gagnent</b> : Q4 et Q5 deviennent de simples filtres, alors qu'en DB1 Q4 coûte ~2 800 kg/mois "
        "à cause des 100 000 recherches du nested loop.",
        "<b>Q6 pèse ~2 400 kg/mois partout</b> : l'agrégat lit toutes les commandes. Une matérialisation (stocker le "
        "total commandé dans Product) serait la prochaine piste.",
        "<b>OrderLine shardée sur IDC</b> est le meilleur choix : Q7 (100 000 fois par mois) ne touche alors qu'un "
        "serveur ; le shuffle de Q6, rare, est un prix acceptable.",
        "<b>DB4 et DB5 sont très loin</b> : documents énormes (DB5) et doublons massifs (DB4) dans les jointures.",
        "<b>Le classement dépend des fréquences</b> : avec d'autres fréquences, le résultat peut changer.",
    ])

    # ------------------------------------------------------------------
    h1("9. Test sur un schéma inconnu (films)")
    with open("partie5_challenge/exemple_challenge/usecase.json", encoding="utf-8") as f:
        films = json.load(f)
    fdbs = [load_database(s, films["stats"]) for s in films["schemas"]]
    p("Pour vérifier que rien n'est propre au sujet, on a inventé une plateforme de films : trois entités (Film, "
      "Viewer, View = un visionnage), trois dénormalisations et trois requêtes. Aucune ligne de code n'a été "
      "modifiée pour la faire tourner.")
    table([
        ["Base", "Signature", "Ce que ça veut dire"],
        ["DBA", "Film, Viewer, View", "aucune imbrication"],
        ["DBB", "Film{[View]}, Viewer", "les visionnages dans un tableau du film"],
        ["DBC", "View{Film}, Viewer", "le film recopié dans chaque visionnage"],
    ], [1.6, 5.0, 9.8])
    rows = [["Requête", "freq", "SELECT", "WHERE / JOIN / GROUP BY"]]
    for q in films["queries"]:
        extra = []
        if "where" in q:
            extra.append("WHERE " + ", ".join(q["where"]))
        if "join" in q:
            extra.append("JOIN " + " = ".join(q["join"]))
        if "group_by" in q:
            extra.append("GROUP BY " + ", ".join(q["group_by"]) + f", SUM {', '.join(q['aggregate'])}, "
                         f"LIMIT {q.get('limit')}")
        rows.append([q["name"], fmt(q["freq"]), ", ".join(q["select"]), " ; ".join(extra)])
    table(rows, [1.6, 1.8, 4.4, 8.6], small=True)
    sol = strategy.search(fdbs, films["queries"], params, films["server"])
    rows = [["#", "Base", "Sharding", "CO₂ (kg/mois)", "Temps (s/mois)"]]
    for rank, s in enumerate(sol, 1):
        rows.append([str(rank), s["db"], short(s["sharding"]), fmt(s["cost"]["co2_queries"], 2),
                     fmt(s["cost"]["time"], 1)])
    table(rows, [0.8, 1.4, 7.4, 3.4, 3.4], align_right=(3, 4), small=True)
    bullets([
        "Les résultats sont cohérents avec les parties 3 et 4 : <b>DBC</b> (film recopié) renvoie des doublons pour QA "
        "(10 millions de lignes pour 2 500 films), d'où un temps énorme, comme DB3 pour Q2.",
        "<b>DBA avec Film #genre</b> s'effondre (~56 000 kg) : les recherches du nested loop de QB sont diffusées.",
        "Le test " + c("test_films_example") + " vérifie que ce cas tourne et que DBA gagne.",
    ])

    # ------------------------------------------------------------------
    h1("10. Tests")
    table([
        ["Test", "Ce qui est vérifié"],
        [c("test_l8as") + ", " + c("test_b1s"), "taille du cluster de DB1 : 46 L8as, 2 150 B1s (calcul de la section 4.4)"],
        [c("test_weighted_sums"), "sommes pondérées du temps, du CO2 et du prix sur deux requêtes fictives"],
        [c("test_infrastructure"), "CO2 du stockage (vol × 3 × 0,0031) et des serveurs (46 × 1 283)"],
        [c("test_global_cost"), "prix = 46 × 313,25 + frais des requêtes"],
        [c("test_where_is_each_entity"), "Product, Stock, OrderLine retrouvés dans la bonne collection de DB1 à DB5"],
        [c("test_unknown_entity"), "une entité absente lève une erreur"],
        ["5 tests " + c("TestTranslateDB1"), "Q1, Q2, Q4, Q6, Q7 : le traducteur retrouve les plans écrits à la main"],
        ["4 tests " + c("TestTranslateDenormalized"), "DB3 Q4 = simple filtre, DB2 Q1 dans un tableau, DB4 Q7 sans "
         "jointure, DB5 Q6 dans les documents"],
        [c("test_candidates_not_in_array"), "DB2 : IDW (dans un tableau) n'est pas candidat"],
        [c("test_all_shardings"), "2 × 2 = 4 combinaisons"],
        [c("test_search_sorted_by_co2"), "12 combinaisons pour DB1, triées par CO2"],
        [c("test_constraint_removes_solutions"), "la contrainte de temps écarte les solutions trop lentes"],
        [c("test_films_example"), "le schéma inventé tourne : 9 combinaisons, DBA gagne"],
    ], [5.8, 10.6], small=True)

    h1("11. Hypothèses et limites")
    bullets([
        "<b>Fréquences inventées</b> : le classement n'est qu'un exemple.",
        "<b>Une jointure au plus par requête</b>, sur une seule clé ; le WHERE porte sur une seule collection.",
        "<b>Les clés sont retrouvées par leur nom</b> : si deux entités imbriquées ont une clé de même nom, c'est "
        "celle du niveau le plus haut qui est prise (name de Product avant name de Supplier).",
        "<b>Candidats de sharding</b> limités aux clés des WHERE, jointures et GROUP BY (les autres ne peuvent "
        "qu'obliger à contacter tous les serveurs).",
        "<b>Classement sur le CO2 des requêtes par mois</b> (impact(DB), slide 110) ; le CO2 fixe et le prix sont "
        "affichés à côté, et des contraintes de temps et de prix peuvent écarter des solutions.",
        "<b>Nombre de serveurs</b> : 1 000 pour les requêtes (énoncé), dimensionnement de la slide 29 pour le prix.",
    ])

    h1("12. Questions probables à l'oral")
    qa_list([
        ("Comment le programme sait-il qu'il faut un nested loop pour Q4 en DB1 mais un filtre en DB3 ?",
         c("entity_collection") + " : en DB1, Stock et Product sont deux collections ; en DB3, Product est "
         "imbriqué dans Stock, les deux entités sont dans la même collection, donc un seul filtre suffit."),
        ("Comment est choisi « avec » ou « sans sharding » ?",
         "Filtre : la clé de sharding est-elle dans le WHERE ? Nested loop : la deuxième collection est-elle shardée "
         "sur la clé de jointure ? Agrégat : la collection est-elle shardée sur la clé de groupe ?"),
        ("Pourquoi ne pas essayer toutes les clés comme clé de sharding ?",
         "Une clé qui n'apparaît dans aucun WHERE, jointure ou GROUP BY ne permet jamais de cibler un serveur : elle "
         "donne le même coût qu'une diffusion. Et une clé dans un tableau ne peut pas servir de clé de sharding."),
        ("Comment calcule-t-on le nombre de serveurs du cluster ?",
         "max(ceil(vol × 3 / SSD), ceil(vol / RAM)) × 2 : 3 copies, toute la base en RAM, × 2 de marge. DB1 en L8as : "
         "max(3, 23) × 2 = 46."),
        ("Pourquoi DB3 gagne-t-elle ?",
         "Q4 et Q5 y sont de simples filtres ; avec OrderLine #IDC, Q7 (très fréquente) ne touche qu'un serveur."),
        ("Que faut-il faire le jour du challenge ?",
         "Écrire les JSON Schemas, le fichier de stats et un cas d'usage, puis lancer challenge.py. Si une requête a "
         "deux jointures, il faudra l'adapter (limite actuelle du traducteur)."),
    ])
