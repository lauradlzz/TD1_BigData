# TD1_BigData — Big Data Structure (ESILV A5)

Package Python (sans dépendance) qui simule le coût d'un modèle de données NoSQL sur le cloud :
il prend un **JSON Schema** et des **statistiques**, construit un objet `Database`, calcule les tailles
et le sharding (partie 2), le coût des requêtes de filtre et de jointure (partie 3) et d'agrégation
(partie 4), puis cherche la dénormalisation la moins polluante (partie 5, challenge).

## Organisation du projet

```
├── bigdata_sim/                 le package, branché de partie en partie
│   ├── model.py                 partie 2 : schéma -> objet Database, tailles, sharding
│   ├── costs.py, operators.py   partie 3 : fonctions de coût, filtre et nested loop
│   ├── aggregates.py            partie 4 : agrégats (GROUP BY) et limit
│   └── global_cost.py, planner.py, strategy.py   partie 5 : coût global, traducteur, recherche
├── data/                        les entrées, communes à toutes les parties
│   ├── schema/db1.json … db5.json   JSON Schemas des 5 dénormalisations (2.4)
│   ├── stats.json                   statistiques (2.2)
│   ├── cost_params.json             constantes du modèle de coût (slides du cours)
│   └── exemples/product.json        exemples de documents Product (2.3.1)
├── partie2_denormalisation/     2.5 tailles, 2.6 sharding : main.py + tests + explication.pdf
├── partie3_filtres_jointures/   3.1, 3.2 : Q1 à Q5 (queries.py) + tests + explication.pdf
├── partie4_agregats/            4.1 : Q6, Q7 (queries.py) + tests + explication.pdf
├── partie5_challenge/           chapitre 5 : challenge.py, global_costs.py, usecase/, exemple_challenge/
│                                + tests + explication.pdf
├── docs/                        sujet.pdf, generateur_pdf/ (génère les explication.pdf)
└── demo.ipynb                   démonstration pas à pas de toutes les parties
```

Le package reste **un seul dossier** : chaque partie réutilise la précédente (`operators.py` utilise
`model.py`, `aggregates.py` utilise `operators.py`, …). Les scripts, les tests et les données propres à
chaque partie sont rangés dans le dossier de la partie.

## Lancer le code

Toujours **depuis la racine du projet** (avec `-m`, pour que Python trouve le package) :

```
python -m partie2_denormalisation.main            # 2.5 et 2.6
python -m partie3_filtres_jointures.queries       # 3.1 et 3.2 : Q1 à Q5
python -m partie4_agregats.queries                # 4.1 : Q6 et Q7
python -m partie5_challenge.global_costs          # coût global d'un exemple
python -m partie5_challenge.challenge partie5_challenge/usecase/sujet.json
python -m partie5_challenge.challenge partie5_challenge/exemple_challenge/usecase.json
python -m unittest                                # tous les tests (51)
```

Chaque dossier de partie contient un `explication.pdf` : le but de la partie, la démarche, les fichiers, le
code expliqué fonction par fonction, les résultats avec le calcul détaillé de chaque ligne (et l'origine de
chaque valeur), les hypothèses, les tests et les questions probables à l'oral. Pour les régénérer après une
modification du code (il faut `pip install reportlab`) :

```
python docs/generateur_pdf/make_pdf.py          # les 4 PDF
python docs/generateur_pdf/make_pdf.py 3        # seulement la partie 3
```

Les chiffres et les extraits de code sont lus dans le package : chaque calcul détaillé est recalculé et
comparé au résultat des opérateurs, donc les PDF suivent toujours le code.

---

# Partie 2 — Dénormalisation, tailles et sharding (homework 2.7)

Utilisation depuis un autre programme :

```python
from bigdata_sim import load_database
db = load_database("data/schema/db2.json", "data/stats.json")
db.document_size("Product")           # octets
db.collection_size("Product")         # octets
db.database_size()                    # octets
db.sharding_stats("Product", "brand") # {used_servers, docs_per_server, distinct_per_server}
```

## Conventions

**JSON Schema** : chaque propriété racine est une collection. Types : `integer`, `number`, `string`,
`object`, `array`. Comme JSON Schema ne distingue pas les tailles de chaînes, on utilise
`"format": "date"` (20 B) et `"format": "longstring"` (200 B).

**Statistiques** (`data/stats.json`) :
- `nb_docs` : nombre d'instances par entité. `Stock` = 10^5 produits × 200 entrepôts = 2·10^7
  (une instance existe même si la quantité est 0).
- `distinct_values` : nombre de valeurs distinctes par clé (pour le sharding).
- `array_lengths` : longueur moyenne d'un tableau quand elle ne se déduit pas des comptes (Categories = 2).

## Formules

Tailles (section 2.5.1) : integer/number 8 B, string 80 B, date 20 B, longstring 200 B, clé 12 B.

- taille(clé) = 12 + taille(valeur)
- taille(objet) = somme des taille(clé) de ses champs
- taille(tableau) = longueur moyenne × taille(élément)
- longueur moyenne d'un tableau d'entité X dans le parent P = nb_docs(X) / nb_docs(P)
  (ex. Stock dans Product : 2·10^7 / 10^5 = 200 ; OrderLine dans Product : 4·10^9 / 10^5 = 40 000)
- taille(collection) = taille(document) × nb_docs ; taille(base) = somme des collections
- 1 GB = 10^9 B

Sharding (section 2.6) :
- serveurs utilisés = min(nb serveurs, nb valeurs distinctes de la clé)
- docs par serveur = nb_docs / serveurs utilisés
- valeurs distinctes par serveur = nb valeurs distinctes / serveurs utilisés

Ex. `St - #IDW` : seulement 200 entrepôts → 200 serveurs utilisés (800 vides), 100 000 docs chacun.

## Choix de modélisation

Dans les documents imbriqués, l'identifiant redondant avec le parent est supprimé
(DB2 `Product.Stock[].IDP`, DB3 `Stock.IDP`, DB4 `OrderLine.IDP`, DB5 `Product.OrderLine[].IDP`).

## Résultats

| Base | Taille |
|---|---|
| DB1 | 1 432,28 GB |
| DB2 | 1 431,88 GB |
| DB3 | 1 455,52 GB |
| DB4 | 6 104,16 GB |
| DB5 | 1 352,28 GB |

| Stratégie | Serveurs utilisés | Docs / serveur | Valeurs distinctes / serveur |
|---|---|---|---|
| St - #IDP | 1 000 | 20 000 | 100 |
| St - #IDW | 200 | 100 000 | 1 |
| OL - #IDC | 1 000 | 4 000 000 | 10 000 |
| OL - #IDP | 1 000 | 4 000 000 | 100 |
| Prod - #IDP | 1 000 | 100 | 100 |
| Prod - #brand | 1 000 | 100 | 5 |

---

# Partie 3 — Requêtes de filtre et de jointure (homework 3.3)

## Utilisation

```python
from bigdata_sim import (load_database, load_cost_params, filter_with_sharding,
                         filter_without_sharding, nested_loop_with_sharding)

db = load_database("data/schema/db1.json", "data/stats.json")
params = load_cost_params("data/cost_params.json")

# Q1 : filtre sur la clé de sharding (St #IDP)
r = filter_with_sharding(db, "Stock", ["IDP", "IDW"], ["quantity", "location"], params)
r["nb_res"], r["size_res"], r["time"], r["co2"], r["price"]

# Q5 : filtre sur Product puis, pour chaque produit, recherche de ses stocks
outer = filter_with_sharding(db, "Product", ["brand"], ["IDP", "name", "price"], params,
                             selectivity={"brand": 50 / 100000})
r = nested_loop_with_sharding(db, outer, "Stock", "IDP", ["IDW", "quantity"], params)
```

Chaque opérateur renvoie un dictionnaire : `S`, `nb_res`, `size_msg`, `size_res`, `nb_docs_read`,
`vol_network`, `vol_ram_max`, `vol_ram_total`, `time` (s), `co2` (kg CO2-eq), `price` (€).

## Paramètres (`data/cost_params.json`)

| Clé | Valeur | Source |
|---|---|---|
| `bandwidth_network` | 100 MB/s | slide 91 (et slide 110 : RAM = 250 × réseau) |
| `bandwidth_ram` | 25 GB/s | slide 91 |
| `index_size` | 1 MB | slide 96 (index secondaire local) |
| `co2_network` | 0,011 kg CO2-eq / GB | slide 108 |
| `co2_ram` | 0,028 kg CO2-eq / GB | slide 108 |
| `external_fees` | 0,011 € / GB | slide 107 |

## Formules

Variables d'une requête :
- `S` : nombre de serveurs contactés = 1 si le filtre porte sur la clé de sharding, sinon 1 000 (slide 93)
- `size_query` : taille des clés du WHERE (12 B + valeur chacune)
- `size_msg` : taille des clés du SELECT (12 B + valeur chacune)
- `size_doc` : taille d'un document complet (TD1)
- sélectivité d'une clé = 1 / nb valeurs distinctes (ou valeur donnée, ex. Apple = 50 / 10^5) ;
  plusieurs clés (AND) : on multiplie
- `nb_res` = sélectivité × nb lignes (nb lignes = nb éléments du tableau si on renvoie des clés d'un tableau imbriqué)

Filtre (slides 92, 96) :
- `vol_network = S × size_query + nb_res × size_msg`
- `vol_RAM(serveur) = index + documents lus par le serveur × size_doc` (sans index : tous ses documents)

Nested loop (slide 94) : `coût = C1' + |C1'| × C2'` (pour chaque résultat de C1, une recherche dans C2).
"Avec sharding" = C2 est shardée sur la clé de jointure (1 serveur par recherche).

Coûts (slides 106 à 109) :
- temps = `vol_network / bandwidth_network + max(vol_RAM) / bandwidth_ram` (serveurs en parallèle)
- CO2 = `vol_network × co2_network + somme(vol_RAM) × co2_ram` (en GB)
- prix = `vol_network × external_fees` (le prix des serveurs est un coût fixe mensuel, pas par requête)

## Hypothèses

- `size_query` / `size_msg` = clés du WHERE / du SELECT : la slide 96 donne la formule mais pas leur contenu.
- Index de 1 MB lu sur **chaque** serveur contacté (et à chaque recherche d'un nested loop).
- Filtre sur une clé dans un tableau (ex. DB5 Q3, `date` dans `Product.OrderLine[]`) : il ne réduit
  pas le nombre de documents lus (chaque produit a ~110 commandes par jour), seulement les résultats.
- On ne peut pas sharder sur une clé contenue dans un tableau.
- DB3 et DB4 n'ont pas de collection Product : Q2, Q4 et Q5 renvoient des doublons
  (le produit est recopié dans chaque stock / commande), dédoublonnés côté application.

---

# Partie 4 — Requêtes d'agrégation (homework 4.2)

## Utilisation

```python
from bigdata_sim import (aggregate_with_sharding, aggregate_without_sharding, limit,
                         nested_loop_with_sharding)

# Q6 : SUM(quantity) GROUP BY IDP, OrderLine shardée sur IDP (pas de shuffle)
agg = aggregate_with_sharding(db, "OrderLine", ["IDP"], ["quantity"], ["IDP"], params)
# 100 premiers (tri côté application), puis nom et prix dans Product
r = nested_loop_with_sharding(db, limit(agg, 100), "Product", "IDP", ["name", "price"], params)

# Q7 : filtre IDC = 125, OrderLine shardée sur IDC (1 serveur, avec shuffle)
agg = aggregate_without_sharding(db, "OrderLine", ["IDP"], ["quantity"], ["IDP"], params,
                                 filter_keys=["IDC"], nb_groups=20, filter_on_sharding_key=True)
```

Paramètres : collection, clés du GROUP BY (`group_keys`), clés agrégées (`agg_keys`, ex. `quantity`
pour `SUM(quantity)`), clés renvoyées par groupe (`output_keys`), filtre optionnel (`filter_keys`,
`selectivity`) et nombre de groupes optionnel (`nb_groups`, sinon nb de valeurs distinctes).
En plus des clés des autres opérateurs, le résultat contient `shuffle`, `reduce_local`, `reduce_global`, `nb_lines`.

## Formules (slides 98 à 100)

1. **Map** : filtre de chaque serveur (calcul de `filter_op`) → lignes et documents lus
2. **Shuffle** : `shuffle = min(nb_groupes, lignes / S) × S` paires (une par clé de groupe et par serveur) ;
   **0 si la collection est shardée sur la clé de groupe** (« avec sharding », slide 99)
3. **Reduce** : `reduce = nb docs × taille × 2` (lecture + écriture)
   - local : documents lus par le serveur × `size_doc`
   - global : paires reçues par le shuffle × `size_msg`

Ces formules sont des fonctions séparées de `costs.py` (recommandation de la 4.2) : `shuffle_volume`,
`reduce_volume` et `vol_network_aggregate`, appelées par `aggregate_op`.

- `vol_network = S × size_query + shuffle × size_msg + nb_groupes × size_msg`
- `vol_RAM(serveur) = index (si filtre) + reduce local + reduce global`
- `size_query` = clés du WHERE + du GROUP BY ; `size_msg` = clés renvoyées + 20 B par valeur agrégée
- temps, CO2 et prix : mêmes fonctions que pour le TD 3 (`costs.py`)

## Hypothèses

- Q6 : le texte du sujet dit « les 100 produits les plus commandés » mais le SQL dit `LIMIT 1` : on garde 100.
- Q7 : le sujet dit qu'un client commande 20 produits différents → `nb_groups=20` (400 commandes).
- `ORDER BY ... LIMIT k` est fait par l'application sur les groupes reçus (`limit`), puis la jointure
  ne porte que sur les k premiers.
- DB5 Q7 : avec une répartition uniforme, les 400 commandes du client tombent dans 400 produits différents
  (borne haute : en réalité 20 produits, donc 20 documents lus).

---

# Partie 5 — Modèle de coût global (slides 29, 106 à 110)

`bigdata_sim/global_cost.py` donne le coût d'une **base entière** pour un cas d'usage (une liste de
requêtes avec leur fréquence = nombre d'exécutions par mois). Exemple : `python -m partie5_challenge.global_costs`.

```python
from bigdata_sim.global_cost import global_cost
use_case = [{"name": "Q1", "freq": 1_000_000, "result": r1}, ...]   # r1 = résultat d'un opérateur
g = global_cost(db, use_case, params, "L8as")
g["nb_servers"], g["time"], g["price"], g["co2_queries"], g["co2_storage"], g["co2_servers"]
```

| Fonction | Formule |
|---|---|
| `cluster_size` | `#serveurs = max(ceil(vol × 3 / SSD), ceil(vol / RAM)) × 2` (slide 29) |
| `time_db` | `Σ temps(q) × freq(q)` (slide 106) |
| `queries_co2` | `Σ CO2(q) × freq(q)` (slides 109, 110) |
| `queries_price` | `Σ frais réseau(q) × freq(q)` (slide 107) |
| `infrastructure_co2` | stockage `vol × 3 × 0,0031 kg/GB` + serveurs `#serveurs × 1 283 kg` (slide 108) |
| `global_cost` | prix = `prix(serveur) × #serveurs + frais des requêtes` (slide 110) |

Nouveaux paramètres dans `data/cost_params.json` : `co2_storage`, `co2_server`, `replication` et
`server_types` (machines Azure B1ms, B1s, L8as de la slide 107 : RAM, SSD, prix par mois).

Hypothèses :
- les fréquences de `global_costs.py` sont **inventées** (le sujet n'en donne pas) ;
- le CO2 fixe (stockage, durée de vie des serveurs) est donné à part : il ne se mesure pas par mois ;
- le dimensionnement donne 46 serveurs L8as pour DB1, alors que les coûts des requêtes utilisent les
  1 000 serveurs de l'énoncé (`data/stats.json`) : les deux sont gardés tels que le sujet et le cours les donnent.

---

# Partie 5 — Le challenge (chapitre 5)

```
python -m partie5_challenge.challenge partie5_challenge/usecase/sujet.json                # le sujet
python -m partie5_challenge.challenge partie5_challenge/exemple_challenge/usecase.json    # schéma inventé (films)
```

Le jour du challenge, il suffit d'écrire les fichiers d'entrée (schémas, stats, cas d'usage) :
**aucun code à modifier**.

## Fichier de cas d'usage

```json
{
  "stats": "data/stats.json", "cost_params": "data/cost_params.json", "server": "L8as",
  "schemas": ["data/schema/db1.json", "data/schema/db2.json"],
  "constraints": {"max_time": 10000, "max_price": 20000},
  "queries": [
    {"name": "Q4", "freq": 1000, "select": ["Product.name", "Stock.quantity"],
     "where": ["Stock.IDW"], "join": ["Stock.IDP", "Product.IDP"]},
    {"name": "Q7", "freq": 100000, "select": ["Product.name", "Product.price"],
     "where": ["OrderLine.IDC"], "group_by": ["OrderLine.IDP"], "aggregate": ["OrderLine.quantity"],
     "nb_groups": 20, "limit": 1}
  ]
}
```

Les requêtes sont écrites sur le modèle entité-relation (`Entité.clé`), comme en SQL, sans savoir comment
la base est dénormalisée. Les chemins sont relatifs à la racine du projet. Optionnels : `join`, `group_by` + `aggregate`, `selectivity` (`{clé: valeur}`),
`nb_groups`, `limit`, et `constraints` (temps en s/mois, prix en €/mois).

## Traduction d'une requête en opérateurs (`planner.py`)

1. On cherche dans quelle collection se trouve chaque entité (`entity_collection`) : la collection qui
   porte son nom, sinon celle qui l'imbrique (ex. Product en DB3 → Stock, Stock en DB2 → Product).
2. Si tout est dans une seule collection → **filtre** (la jointure est déjà faite par la dénormalisation).
3. Si deux collections → filtre sur celle du WHERE, puis **nested loop** sur l'autre.
4. Si `group_by` → **agrégat**, puis `limit`, puis nested loop si le SELECT a des clés dans une autre collection.
5. « Avec » ou « sans » sharding selon les clés choisies : filtre avec sharding si la clé de sharding est
   dans le WHERE ; nested loop avec sharding si la collection est shardée sur la clé de jointure ;
   agrégat sans shuffle si la collection est shardée sur la clé de groupe.

## Recherche de la meilleure stratégie (`strategy.py`)

- `sharding_candidates` : pour chaque collection, les clés utilisées dans un WHERE, une jointure ou un
  GROUP BY, sauf celles dans un tableau (on ne peut pas sharder dessus).
- `all_shardings` : toutes les combinaisons (une clé par collection).
- `search` : coût global de chaque base × chaque combinaison, tri par **CO2 des requêtes par mois**
  (slide 15 : « lowest carbon footprint »), avec contraintes de temps et de prix optionnelles (slide 110).

## Résultat sur le sujet (fréquences inventées)

| Rang | Base | Sharding | CO2 (kg/mois) |
|---|---|---|---|
| 1 | DB3 | Stock #IDP, OrderLine #IDC | 2 794 |
| 2 | DB2 | Product #IDP, OrderLine #IDC | 2 864 |
| 5 | DB1 | Stock #IDP, Product #IDP, OrderLine #IDC | 5 590 |
| … | DB5 | Stock #IDP, Product #IDP | 79 942 |
| … | DB4 | Stock #IDP, OrderLine #IDP | 249 870 |

DB3 et DB2 gagnent car Q4 et Q5 deviennent de simples filtres (jointures déjà faites). Il reste Q6
(~2 400 kg/mois) : l'agrégat lit toutes les commandes. **Le classement dépend des fréquences**, qui sont
des hypothèses : avec les vraies fréquences du challenge, le résultat peut changer.

## Limites

- Au plus 2 collections par requête (une jointure) ; une seule clé de jointure.
- Le WHERE doit être dans une seule collection (celle qui est filtrée en premier).
- Les clés sont cherchées par leur nom : si deux entités imbriquées ont une clé de même nom,
  c'est celle du niveau le plus haut qui est prise (ex. `name` de Product avant `name` de Supplier).
