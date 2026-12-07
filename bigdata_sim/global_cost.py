"""
Modèle de coût global d'une base (slides 29, 106 à 110).
Un "cas d'usage" est une liste de requêtes, chacune avec son résultat (dictionnaire renvoyé
par un opérateur) et sa fréquence = nombre d'exécutions par mois.
  use_case = [{"name": "Q1", "freq": 1000000, "result": r1}, ...]
Nouveaux paramètres de cost_params.json :
  - co2_storage  : 0,0031 kg CO2-eq / GB stocké   (slide 108)
  - co2_server   : 1 283 kg CO2-eq par serveur, sur sa durée de vie (slide 108)
  - replication  : 3 copies de chaque donnée     (slides 29 et 107)
  - server_types : machines Azure (RAM, SSD, prix par mois) (slide 107)
"""
import math

from .model import GB


# ---------- Dimensionnement du cluster (slide 29) ----------

def cluster_size(db, server, params):
    """#serveurs = max(ceil(vol x 3 / SSD), ceil(vol / RAM)) x 2
    - stockage : chaque donnée est copiée 3 fois (réplication)
    - RAM      : toute la base doit tenir en mémoire (pas de cold start, slide 107)
    - x 2      : marge pour l'évolution de la base"""
    vol = db.database_size() / GB
    by_storage = math.ceil(vol * params["replication"] / server["ssd_gb"])
    by_ram = math.ceil(vol / server["ram_gb"])
    return max(by_storage, by_ram) * 2


# ---------- Coûts des requêtes, pondérés par les fréquences ----------

def time_db(use_case):
    """Slide 106 : time(DB) = somme des temps de requête x fréquence (secondes par mois)."""
    return sum(q["result"]["time"] * q["freq"] for q in use_case)


def queries_co2(use_case):
    """Slide 109 : impact(DB) = somme des impacts (réseau + RAM) x fréquence (kg par mois)."""
    return sum(q["result"]["co2"] * q["freq"] for q in use_case)


def queries_price(use_case):
    """Slide 107 : frais de communication externe x fréquence (€ par mois)."""
    return sum(q["result"]["price"] * q["freq"] for q in use_case)


# ---------- Coût fixe de l'infrastructure (slide 108) ----------

def infrastructure_co2(db, nb_servers, params):
    """Coût fixe, qui ne dépend pas des requêtes :
    - stockage : volume de la base x 3 copies x 0,0031 kg/GB
    - serveurs : nb serveurs x 1 283 kg (fabrication et fin de vie)"""
    vol = db.database_size() / GB
    return {
        "co2_storage": vol * params["replication"] * params["co2_storage"],
        "co2_servers": nb_servers * params["co2_server"],
    }


# ---------- Tout ensemble (slide 110) ----------

def global_cost(db, use_case, params, server_name):
    """Coût global d'une base pour un cas d'usage, avec un type de serveur Azure."""
    server = params["server_types"][server_name]
    nb_servers = cluster_size(db, server, params)
    price_servers = nb_servers * server["price_month"]
    price_q = queries_price(use_case)
    infra = infrastructure_co2(db, nb_servers, params)
    return {
        "server": server_name,
        "nb_servers": nb_servers,
        "time": time_db(use_case),                 # s / mois
        "price_servers": price_servers,            # € / mois
        "price_queries": price_q,                  # € / mois
        "price": price_servers + price_q,          # € / mois (slide 110)
        "co2_queries": queries_co2(use_case),      # kg / mois (slide 110)
        "co2_storage": infra["co2_storage"],       # kg, coût fixe
        "co2_servers": infra["co2_servers"],       # kg, coût fixe (durée de vie)
    }
