"""PDF de la partie 2 : dénormalisation, JSON Schema, tailles et sharding (homework 2.7)."""
import json

from pdf_lib import (story, h1, h2, h3, p, bullets, c, code, src, table, note, quote, qa_list,
                     fmt, flow_diagram, INP, OBJ, OUT)

TITLE = "Partie 2 — Dénormalisation, tailles et sharding"
SUBTITLE = ("Sections 2.3 à 2.7 du sujet : JSON Schema, dénormalisations DB1 à DB5, taille des documents, "
            "des collections et des bases, distribution des documents par sharding")
OUTPUT = "partie2_denormalisation/explication.pdf"


def build(ctx):
    dbs, model = ctx["dbs"], ctx["model"]
    GB = model.GB
    d1, d2, d3, d4, d5 = (dbs[i] for i in range(1, 6))

    # ------------------------------------------------------------------
    h1("1. Le but de la partie")
    p("Le sujet part d'une base relationnelle de vente en ligne (produits, catégories, fournisseurs, stocks, "
      "entrepôts, lignes de commande, clients) et demande de la transformer en documents JSON pour une base "
      "NoSQL distribuée sur 1 000 serveurs. Les consignes de la partie :")
    table([
        ["Section", "Consigne du sujet"],
        ["2.3.1", "Donner un exemple de document JSON de la collection Product, avec les catégories et le "
                  "fournisseur imbriqués, le prix détaillé (devise, TVA), des catégories indépendantes."],
        ["2.3.2", "Produire le JSON Schema correspondant (toutes les clés obligatoires)."],
        ["2.4", "Produire les JSON Schemas des 5 dénormalisations DB1 à DB5 (signatures du sujet)."],
        ["2.5.1 à 2.5.3", "Calculer la taille d'un document de chaque collection, de chaque collection (GB) et de "
                          "chaque base (GB), avec Integer 8 B, String 80 B, Date 20 B, LongString 200 B, "
                          "clé 12 B + valeur."],
        ["2.5.4", "Quels problèmes posent ces dénormalisations ?"],
        ["2.6.1", "Pour 6 stratégies de sharding, donner le nombre moyen de documents et de valeurs "
                  "distinctes de la clé par serveur."],
        ["2.7 (homework)", "Un package qui prend un JSON Schema et des statistiques, construit un objet "
                           "réutilisable, calcule les tailles et la distribution par sharding."],
    ], [2.8, 13.6])
    quote("« Submit a program (package) which automatizes the previous steps: take a JSON Schema and set of "
          "statistics as inputs; generate a structure (object) to be manipulated in future programs; functions "
          "to compute size of documents, collections and database; functions to compute the statistics of "
          "documents distribution with given sharding keys on a given collection. » — sujet, 2.7")

    # ------------------------------------------------------------------
    h1("2. La démarche")
    bullets([
        "<b>Écrire les données d'entrée en JSON</b> : un JSON Schema par dénormalisation (DB1 à DB5) et un fichier "
        "de statistiques. Aucune valeur métier n'est écrite dans le code.",
        "<b>Charger le schéma dans un arbre d'objets Python</b> (" + c("Field") + ", " + c("Collection") + ", " +
        c("Database") + ") : c'est la « structure réutilisable » demandée, que les parties 3, 4 et 5 utilisent.",
        "<b>Calculer les tailles en parcourant l'arbre</b> de façon récursive : une clé coûte 12 B + sa valeur, un "
        "objet coûte la somme de ses clés, un tableau coûte sa longueur moyenne × un élément.",
        "<b>Déduire la longueur des tableaux des statistiques</b> : un tableau de Stock dans Product contient "
        "nb(Stock) / nb(Product) = 200 éléments.",
        "<b>Calculer la distribution par sharding</b> : avec moins de valeurs distinctes que de serveurs, certains "
        "serveurs restent vides.",
        "<b>Vérifier chaque formule par des tests</b> avec des valeurs calculées à la main.",
    ])
    flow_diagram(
        [(0, 3.4, 3.6, 1.9, "data/schema/dbX.json", ["JSON Schema", "(structure)"], INP),
         (0, 0.6, 3.6, 1.9, "data/stats.json", ["statistiques", "(volumes)"], INP),
         (4.7, 1.95, 3.4, 2.0, "load_database()", ["parse_field()", "récursif"], None),
         (9.2, 1.6, 3.0, 2.7, "Database", ["Collections", "└ Fields (arbre)", "+ stats"], OBJ),
         (13.2, 4.75, 3.2, 0.95, "document_size()", [], OUT),
         (13.2, 3.45, 3.2, 0.95, "collection_size()", [], OUT),
         (13.2, 2.15, 3.2, 0.95, "database_size()", [], OUT),
         (13.2, 0.85, 3.2, 0.95, "sharding_stats()", [], OUT)],
        [(3.6, 4.35, 4.7, 3.4), (3.6, 1.55, 4.7, 2.5), (8.1, 2.95, 9.2, 2.95),
         (12.2, 2.95, 13.2, 5.22), (12.2, 2.95, 13.2, 3.92), (12.2, 2.95, 13.2, 2.62), (12.2, 2.95, 13.2, 1.32)],
        6.2, "Figure 1 — Entrées JSON → objet Database → fonctions de calcul")

    # ------------------------------------------------------------------
    h1("3. Les fichiers et comment lancer")
    table([
        ["Fichier", "Rôle"],
        [c("bigdata_sim/model.py"), "Toute la logique de la partie : constantes de taille, classes Field / "
         "Collection / Database, chargement du JSON Schema, tailles, sharding."],
        [c("data/schema/db1.json … db5.json"), "Les JSON Schemas des cinq dénormalisations (2.3.2 et 2.4)."],
        [c("data/stats.json"), "Les statistiques de la section 2.2."],
        [c("data/exemples/product.json"), "Deux exemples de documents Product (2.3.1)."],
        [c("partie2_denormalisation/main.py"), "Affiche les réponses 2.5 et 2.6 pour DB1 à DB5."],
        [c("partie2_denormalisation/test_bigdata_sim.py"), "9 tests avec des valeurs calculées à la main."],
    ], [6.4, 10.0])
    code("""python -m partie2_denormalisation.main       # depuis la racine du projet
python -m unittest                            # tous les tests du projet""")
    bullets([
        "<b>Un seul fichier de logique</b> (" + c("model.py") + ", ~150 lignes) : le découper en plusieurs modules "
        "n'apporterait rien, ses sections jouent ce rôle.",
        "<b>Un package plutôt qu'un script</b> : le sujet demande un programme « branché » avec les suivants. Les "
        "parties 3, 4 et 5 ajoutent leurs fichiers à côté de " + c("model.py") + " et l'importent.",
        "<b>Les calculs sont des méthodes de Database</b> : une taille dépend à la fois du schéma (quels champs) et "
        "des statistiques (combien d'éléments dans un tableau). L'objet Database détient les deux.",
        "<b>Aucune dépendance externe</b> : uniquement " + c("json") + " et " + c("unittest") + ".",
    ])

    # ------------------------------------------------------------------
    h1("4. Les entrées")
    h2("4.1 Le JSON Schema (2.3.2 et 2.4)")
    p("Chaque fichier " + c("data/schema/dbX.json") + " est un JSON Schema (draft-07). Conventions :")
    bullets([
        "chaque propriété à la racine est une <b>collection</b> de la base ;",
        "chaque objet liste toutes ses clés dans " + c("required") + " (« all keys are mandatory ») ;",
        "un objet imbriqué est un " + c('"type": "object"') + ", un tableau un " + c('"type": "array"') +
        " avec " + c("items") + " ;",
        "JSON Schema ne distingue pas les tailles de chaînes, on utilise le mot-clé " + c("format") + " : " +
        c('"date"') + " (20 B) et " + c('"longstring"') + " (200 B, description et commentaire).",
    ])
    p("Extrait de DB2 (Product avec le tableau de stocks imbriqué) :")
    code('''"Product": {
  "type": "object",
  "properties": {
    "IDP":         { "type": "integer" },
    "description": { "type": "string", "format": "longstring" },
    ...
    "Stock": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "IDW":      { "type": "integer" },
          "quantity": { "type": "integer" },
          "location": { "type": "string" }
        },
        "required": ["IDW", "quantity", "location"]
      }
    }
  },
  "required": ["IDP", "name", "price", "brand", "description", "image_url",
               "Categories", "Supplier", "Stock"]
}''')

    h2("4.2 Exemple de document Product (2.3.1)")
    p("Le fichier " + c("data/exemples/product.json") + " contient deux produits. Le prix est un objet avec le "
      "montant, la devise et le taux de TVA ; les catégories sont un tableau d'objets indépendants ; le fournisseur "
      "est un objet imbriqué (relation 1-1 vue du produit). Les fournisseurs sont fictifs.")
    with open("data/exemples/product.json", encoding="utf-8") as f:
        first = json.load(f)[0]
    code(json.dumps(first, ensure_ascii=False, indent=2))
    p("Le test " + c("test_product_example_matches_schema") + " vérifie que chaque exemple a exactement les "
      "clés du schéma Product de DB1 (ni plus, ni moins) et les bons types.")

    h2("4.3 Les cinq dénormalisations (2.4)")
    sigs = {1: "Prod{[Cat],Supp}, St, Wa, OL, Cl", 2: "Prod{[Cat],Supp,[St]}, Wa, OL, Cl",
            3: "St{Prod{[Cat],Supp}}, Wa, OL, Cl", 4: "St, Wa, OL{Prod{[Cat],Supp}}, Cl",
            5: "Prod{[Cat],Supp,[OL]}, St, Wa, Cl"}
    meaning = {1: "Product embarque ses catégories (tableau) et son fournisseur (objet).",
               2: "Les stocks sont dans un tableau du produit : plus de collection Stock.",
               3: "Le produit est recopié dans chaque stock : plus de collection Product.",
               4: "Le produit est recopié dans chaque ligne de commande : plus de collection Product.",
               5: "Les lignes de commande sont dans un tableau du produit : plus de collection OrderLine."}
    rows = [["Base", "Signature", "Ce que ça veut dire", "Collections"]]
    for i in range(1, 6):
        rows.append([f"DB{i}", sigs[i], meaning[i], ", ".join(dbs[i].collections)])
    table(rows, [1.1, 4.4, 6.4, 4.5], small=True)
    note("<b>Choix de modélisation :</b> dans une imbrication, l'identifiant redondant avec le parent est "
         "supprimé (DB2 " + c("Product.Stock[].IDP") + ", DB3 " + c("Stock.IDP") + ", DB4 " + c("OrderLine.IDP") +
         ", DB5 " + c("Product.OrderLine[].IDP") + "). L'information est déjà portée par le document parent ou "
         "l'objet imbriqué ; la garder gonflerait la taille (20 B × 4·10<super>9</super> = 80 GB en DB5).")

    h2("4.4 Les statistiques (2.2)")
    table([
        ["Clé de data/stats.json", "Contenu", "Utilisée pour"],
        [c("servers"), "1 000 serveurs", "sharding"],
        [c("nb_docs"), "Client 10<super>7</super>, Product 10<super>5</super>, OrderLine 4·10<super>9</super>, "
         "Warehouse 200, Stock 2·10<super>7</super>", "nombre de documents ; longueur des tableaux"],
        [c("distinct_values"), "IDC, IDP, IDW, brand (5 000), date (365)", "sharding ; sélectivité (partie 3)"],
        [c("array_lengths"), "Categories = 2", "tableaux qui ne sont pas une collection"],
    ], [3.6, 8.0, 4.8])
    p("Le nombre de stocks n'est pas donné directement : il se déduit de la règle « même si la quantité est "
      "nulle, l'instance existe ». Chaque produit a une ligne de stock dans chaque entrepôt : "
      "10<super>5</super> × 200 = 2·10<super>7</super>.")

    # ------------------------------------------------------------------
    h1("5. La structure objet")
    table([
        ["Classe", "Attributs", "Représente"],
        [c("Field"), c("name, kind, children, item"),
         "Une clé d'un document. " + c("kind") + " = type primitif (integer, string, date…), " + c('"object"') +
         " (sous-clés dans children) ou " + c('"array"') + " (type des éléments dans item)."],
        [c("Collection"), c("name, fields, nb_docs"), "Une collection : ses champs de premier niveau et son "
         "nombre de documents."],
        [c("Database"), c("name, collections, stats"), "Une base (DB1…DB5) : nom → Collection, plus les "
         "statistiques. Porte les méthodes de calcul."],
    ], [2.6, 4.6, 9.2])
    code(src(model.Field) + "\n" + src(model.Collection))
    p("Un document est un <b>arbre</b> de Field. Exemple, Product en DB2 :")
    code('''Collection "Product"   (nb_docs = 100 000)
├── IDP           integer
├── name          string
├── price         object
│   ├── amount    number
│   ├── currency  string
│   └── vat       integer
├── brand         string
├── description   longstring
├── image_url     string
├── Categories    array ─ item : object
│                              └── title  string
├── Supplier      object
│   ├── IDS, name, SIRET, headOffice, Revenue
└── Stock         array ─ item : object
                               ├── IDW       integer
                               ├── quantity  integer
                               └── location  string''')
    p("Cette représentation permet de traiter <b>n'importe quelle</b> dénormalisation avec le même code : "
      "DB3 ou DB5 ne sont que des arbres de formes différentes.")

    # ------------------------------------------------------------------
    h1("6. Le chargement")
    h3("parse_field(name, schema)")
    code(src(model.parse_field))
    p("Convertit un nœud du JSON Schema en Field, de façon <b>récursive</b> : pour un objet, elle s'appelle sur "
      "chaque propriété ; pour un tableau, sur " + c("items") + ". Quand " + c("format") + " est présent, il "
      "remplace le type " + c("string") + " : on obtient directement les types " + c("date") + " et " +
      c("longstring") + ".")
    h3("load_database(schema_path, stats_path)")
    code(src(model.load_database))
    p("Lit les deux fichiers, parcourt les collections à la racine du schéma et prend le nombre de documents de "
      "chacune dans " + c("stats['nb_docs']") + ". Le nom de la collection sert de clé : en DB3, la collection "
      "s'appelle Stock, elle a donc 2·10<super>7</super> documents.")

    # ------------------------------------------------------------------
    h1("7. Calcul des tailles (2.5)")
    h2("7.1 Les règles du sujet")
    table([
        ["Élément", "Taille", "Constante"],
        ["Integer / Number", "8 B", c('TYPE_SIZES["integer"]') + ", " + c('["number"]')],
        ["String", "80 B", c('TYPE_SIZES["string"]')],
        ["Date", "20 B", c('TYPE_SIZES["date"]')],
        ["LongString", "200 B", c('TYPE_SIZES["longstring"]')],
        ["Clé (paire clé+valeur, tableau)", "12 B + valeur", c("KEY_SIZE = 12")],
        ["1 GB", "10<super>9</super> B", c("GB = 10 ** 9")],
    ], [5.4, 3.0, 8.0])
    h2("7.2 Deux fonctions qui s'appellent l'une l'autre")
    bullets([
        c("field_size") + " = 12 B (la clé) + " + c("value_size") + " (la valeur) ;",
        c("value_size") + " d'un type primitif = la constante ci-dessus ;",
        c("value_size") + " d'un objet = somme des " + c("field_size") + " de ses sous-clés ;",
        c("value_size") + " d'un tableau = longueur moyenne × " + c("value_size") + " d'un élément.",
    ])
    code(src(model.Database.value_size) + "\n" + src(model.Database.field_size))
    p("Un élément de tableau n'a pas de clé (c'est une position) : on appelle " + c("value_size") + " sur " +
      c("field.item") + ", et les 12 B ne sont comptés qu'une fois, pour la clé du tableau. Un document n'a pas "
      "non plus de clé : sa taille est la somme des " + c("field_size") + " de ses champs.")
    code(src(model.Database.document_size))
    h2("7.3 Longueur moyenne d'un tableau : la notion de parent")
    code(src(model.Database.avg_array_length))
    table([
        ["Tableau", "Parent", "Calcul", "Longueur"],
        ["Categories (toutes DB)", "Product", "valeur imposée par " + c("array_lengths"), "2"],
        ["Stock (DB2)", "Product", "2·10<super>7</super> / 10<super>5</super>", "200"],
        ["OrderLine (DB5)", "Product", "4·10<super>9</super> / 10<super>5</super>", "40 000"],
    ], [4.4, 2.6, 6.4, 3.0], align_right=(3,))
    p("Le paramètre " + c("parent_name") + " transporte le nom de l'entité englobante pendant la récursion : il "
      "part du nom de la collection et change quand on descend dans un objet qui est lui-même une entité (son nom "
      "est dans " + c("nb_docs") + "), par exemple Stock → Product en DB3.")
    note("<b>Pourquoi ne pas écrire 200 et 40 000 en dur ?</b> Ces valeurs dépendent du schéma. Avec le ratio, le "
         "même code marche pour n'importe quelle imbrication, y compris celles du challenge.")
    h2("7.4 Exemple détaillé : un document Product (DB1)")
    rows = [["Clé", "Détail", "Taille (B)"]]
    for k, dd, v in [("IDP", "12 + 8", 20), ("name", "12 + 80", 92),
                     ("price", "12 + (amount 20 + currency 92 + vat 20)", 144), ("brand", "12 + 80", 92),
                     ("description", "12 + 200", 212), ("image_url", "12 + 80", 92),
                     ("Categories", "12 + 2 × (title 12 + 80)", 196),
                     ("Supplier", "12 + (IDS 20 + name 92 + SIRET 92 + headOffice 92 + Revenue 20)", 328)]:
        rows.append([c(k), dd, str(v)])
    rows.append(["Total", "", fmt(d1.document_size("Product"))])
    table(rows, [3.0, 10.6, 2.8], align_right=(2,), bold_last=True)
    h2("7.5 Effet des imbrications")
    table([
        ["Base", "Document", "Calcul", "Taille (B)"],
        ["DB1", "Stock", "IDP 20 + IDW 20 + quantity 20 + location 92", fmt(d1.document_size("Stock"))],
        ["DB1", "OrderLine", "IDC 20 + IDP 20 + date 32 + quantity 20 + deliveryDate 32 + comment 212 + grade 20",
         fmt(d1.document_size("OrderLine"))],
        ["DB1", "Client", "IDC 20 + ln, fn, address, nationality, email 5 × 92 + birthDate 32",
         fmt(d1.document_size("Client"))],
        ["DB2", "Product", "1 176 + clé Stock 12 + 200 × (IDW 20 + quantity 20 + location 92)",
         fmt(d2.document_size("Product"))],
        ["DB3", "Stock", "Stock sans IDP 132 + clé Product 12 + Product 1 176", fmt(d3.document_size("Stock"))],
        ["DB4", "OrderLine", "OrderLine sans IDP 336 + clé Product 12 + Product 1 176",
         fmt(d4.document_size("OrderLine"))],
        ["DB5", "Product", "1 176 + clé OrderLine 12 + 40 000 × 336", fmt(d5.document_size("Product"))],
    ], [1.4, 2.2, 10.0, 2.8], align_right=(3,))
    h2("7.6 Collections et base")
    code(src(model.Database.collection_size) + "\n" + src(model.Database.database_size))

    # ------------------------------------------------------------------
    h1("8. Sharding (2.6)")
    p("Avec un sharding sur une clé, tous les documents qui ont la même valeur de clé sont sur le même serveur. "
      "On suppose les valeurs réparties uniformément.")
    bullets([
        "serveurs utilisés = min(nombre de serveurs, nombre de valeurs distinctes de la clé) ;",
        "documents par serveur = nombre de documents / serveurs utilisés ;",
        "valeurs distinctes par serveur = valeurs distinctes / serveurs utilisés.",
    ])
    code(src(model.Database.sharding_stats))
    p("<b>Le cas « moins de valeurs que de serveurs »</b> justifie le " + c("min") + " : avec St #IDW, il n'y a "
      "que 200 entrepôts. Une valeur ne peut pas être coupée entre deux serveurs, donc 200 serveurs reçoivent "
      "100 000 documents chacun et 800 restent vides. Diviser par 1 000 donnerait 0,2 valeur par serveur, ce qui "
      "n'a pas de sens.")
    code(src(model.find_field))
    p(c("find_field") + " vérifie que la clé existe, y compris dans un objet imbriqué (en DB4, " + c("brand") +
      " est dans " + c("OrderLine.Product") + "). Elle ne descend <b>pas</b> dans les tableaux : un document "
      "contient plusieurs valeurs pour une clé de tableau, il ne peut pas être rangé sur un seul serveur selon "
      "cette clé (MongoDB l'interdit). Une clé absente lève une " + c("KeyError") + ".")

    # ------------------------------------------------------------------
    h1("9. Résultats")
    h2("9.1 Taille des bases (2.5.3)")
    rows = [["Base", "Signature", "Taille (GB)"]]
    for i in range(1, 6):
        rows.append([f"DB{i}", sigs[i], fmt(dbs[i].database_size() / GB, 2)])
    table(rows, [1.6, 10.6, 4.2], align_right=(2,))
    h2("9.2 Détail par collection (2.5.1 et 2.5.2)")
    rows = [["Base", "Collection", "Doc (B)", "Nb docs", "Taille (GB)"]]
    for i in range(1, 6):
        for name, coll in dbs[i].collections.items():
            rows.append([f"DB{i}", name, fmt(dbs[i].document_size(name)), fmt(coll.nb_docs),
                         fmt(dbs[i].collection_size(name) / GB, 4)])
    table(rows, [1.6, 3.2, 3.6, 4.0, 4.0], align_right=(2, 3, 4))
    h2("9.3 Sharding (2.6.1)")
    rows = [["Stratégie", "Docs total", "Serveurs utilisés", "Docs / serveur", "Valeurs distinctes / serveur"]]
    for coll, key, label in [("Stock", "IDP", "St - #IDP"), ("Stock", "IDW", "St - #IDW"),
                             ("OrderLine", "IDC", "OL - #IDC"), ("OrderLine", "IDP", "OL - #IDP"),
                             ("Product", "IDP", "Prod - #IDP"), ("Product", "brand", "Prod - #brand")]:
        s = d1.sharding_stats(coll, key)
        rows.append([label, fmt(d1.collections[coll].nb_docs), fmt(s["used_servers"]),
                     fmt(s["docs_per_server"]), fmt(s["distinct_per_server"])])
    table(rows, [3.0, 3.2, 3.0, 3.2, 4.0], align_right=(1, 2, 3, 4))
    h2("9.4 Les problèmes de ces dénormalisations (2.5.4)")
    bullets([
        "<b>OrderLine domine tout</b> : 4·10<super>9</super> documents, ~1 424 GB sur ~1 432 GB en DB1.",
        "<b>Duplication (DB3, DB4)</b> : en DB4, les 1 176 B de Product sont recopiés dans les "
        "4·10<super>9</super> commandes, la base est 4,3 fois plus grosse (6 104 GB). En DB3, Product est recopié "
        "dans ses 200 stocks (+23 GB).",
        "<b>Mises à jour et cohérence</b> : changer le prix d'un produit en DB4 oblige à modifier ~40 000 documents ; "
        "si une copie est oubliée, la base devient incohérente.",
        "<b>Documents énormes (DB5)</b> : ~13,4 MB par produit, proche de la limite de 16 MB d'un document MongoDB, "
        "et le tableau grossit à chaque commande. Lire un produit charge toutes ses commandes.",
        "<b>Données perdues</b> : en DB4, un produit jamais commandé n'existe nulle part.",
        "<b>DB2 et DB5 sont un peu plus petites que DB1</b> : imbriquer du côté « 1 » d'une relation 1-n ne "
        "duplique rien, et on retire l'IDP de chaque élément.",
    ])

    # ------------------------------------------------------------------
    h1("10. Choix et hypothèses")
    table([
        ["Choix", "Justification"],
        ["Identifiants redondants supprimés dans les imbrications", "déjà portés par le parent ; évite de gonfler la taille"],
        ["12 B une fois par clé et une fois pour un tableau (pas par élément)",
         "lecture de « Key+Value pairs/Arrays : 12B + values » ; un élément de tableau n'a pas de nom"],
        ["Categories = tableau d'objets {title}", "catégories indépendantes (2.3.1), extensibles"],
        ["price = {amount, currency, vat}, amount en number", "demandé en 2.3.1 ; un prix est décimal"],
        ["1 GB = 10<super>9</super> B", "unité décimale, plus simple pour les calculs à la main"],
        ["Longueurs moyennes, répartition uniforme", "le sujet ne donne que des moyennes"],
    ], [6.8, 9.6])

    h1("11. Tests")
    table([
        ["Test", "Ce qui est vérifié"],
        [c("test_product_example_matches_schema"), "les exemples 2.3.1 respectent le schéma Product de DB1"],
        [c("test_document_sizes_db1"), "taille des 5 documents de DB1"],
        [c("test_nested_arrays"), "200 stocks (DB2) et 40 000 commandes (DB5) par produit"],
        [c("test_nested_objects"), "Product imbriqué dans Stock (DB3) et OrderLine (DB4)"],
        [c("test_database_size_db1"), "somme des collections"],
        [c("test_more_values_than_servers"), "St #IDP : 1 000 serveurs, 20 000 docs, 100 valeurs"],
        [c("test_fewer_values_than_servers"), "St #IDW : seulement 200 serveurs utilisés"],
        [c("test_nested_key"), "sharding sur brand imbriqué dans OrderLine.Product (DB4)"],
        [c("test_unknown_key"), "une clé absente lève une erreur"],
    ], [6.4, 10.0])

    h1("12. Questions probables à l'oral")
    qa_list([
        ("Pourquoi 12 B ne sont-ils pas comptés pour chaque élément d'un tableau ?",
         "Un élément de tableau n'a pas de clé, seulement une position. Les 12 B sont ceux de la clé du tableau ; "
         "chaque élément objet paie ensuite 12 B par sous-clé."),
        ("D'où vient la longueur 200 du tableau Stock en DB2 ?",
         "Du ratio nb_docs(Stock) / nb_docs(Product) = 2·10<super>7</super> / 10<super>5</super>, calculé par "
         + c("avg_array_length") + "."),
        ("Pourquoi DB2 est-elle plus petite que DB1 alors qu'on a dénormalisé ?",
         "Imbriquer du côté « 1 » d'une relation 1-n ne duplique aucune donnée, et on retire l'IDP de chaque stock "
         "(20 B × 2·10<super>7</super> = 0,4 GB)."),
        ("Que se passe-t-il pour St - #IDW ?",
         "200 valeurs pour 1 000 serveurs : 200 serveurs utilisés avec 100 000 documents chacun, 800 vides. D'où le "
         + c("min") + "."),
        ("Pourquoi les calculs sont-ils des méthodes de Database ?",
         "Une taille dépend du schéma et des statistiques ; Database détient les deux."),
        ("Comment le programme sait-il qu'un champ est une date ou un texte long ?",
         "Par le mot-clé " + c("format") + " du JSON Schema, lu dans " + c("parse_field") + "."),
    ])
