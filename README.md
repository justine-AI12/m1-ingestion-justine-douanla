# Collecte et ingestion de données — Python

## 1. Présentation du projet

Ce dépôt s'inscrit dans le cadre du module Collecte et ingestion de données du Master 1 Data Engineering.

Il regroupe les scripts Python permettant de collecter des données depuis différentes sources externes et de les ingérer dans une base de données Oracle.

Le projet adopte une approche professionnelle reposant sur la séparation des responsabilités entre la gestion de la structure de la base de données et les pipelines d'ingestion.

## 2. Technologies utilisées

- Python
- Requests
- Python-oracledb
- Python-dotenv
- Oracle Database Free
- Docker Desktop
- Git et GitHub
- Git Bash

## 3. Architecture des données

La base de données est organisée en trois schémas :

| Schéma | Responsabilité |
|---|---|
| staging | Conservation des données brutes |
| integration | Nettoyage, typage et transformation des données |
| mart | Préparation des données pour les analyses métier |

Les pipelines développés dans ce dépôt alimentent actuellement le schéma `staging`.

## 4. Structure du dépôt

```text
m1-ingestion-justine-douanla/
├── ingest/
│   ├── __init__.py
│   ├── meteo.py
│   └── coingecko.py
├── tests/
│   └── test_connexion.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

| Fichier ou dossier | Responsabilité |
|---|---|
| ingest/ | Scripts de collecte et d'ingestion |
| ingest/__init__.py | Initialisation du package Python |
| ingest/meteo.py | Pipeline Open-Meteo |
| ingest/coingecko.py | Pipeline CoinGecko |
| tests/ | Scripts de vérification |
| tests/test_connexion.py | Test de connexion à Oracle |
| requirements.txt | Dépendances Python |
| .env.example | Modèle de configuration |
| .gitignore | Exclusion des fichiers sensibles et temporaires |
| README.md | Documentation du projet |

Le fichier `.env` et l'environnement virtuel `.venv/` sont présents uniquement dans l'environnement local et ne sont pas versionnés.

## 5. Prérequis SQL

Le pipeline CoinGecko nécessite l'application des migrations du dépôt de base de données jusqu'à la version 002 incluse.

| Version | Migration | Responsabilité |
|---|---|---|
| 000 | migrations/000_create_schemas.sql | Création des schémas Oracle |
| 001 | migrations/001_init_staging.sql | Création de meteo_raw |
| 002 | migrations/002_init_coingecko.sql | Création de coingecko_raw |

Dépôt SQL associé :

https://github.com/justine-AI12/m1-db-justine-douanla

La structure de la base de données est exclusivement gérée par les migrations SQL.

Les scripts Python ne créent aucune table et ne modifient pas la structure de la base de données.

## 6. Installation et configuration

Toutes les commandes suivantes doivent être exécutées depuis la racine du dépôt.

### 6.1. Créer un environnement virtuel

```bash
python -m venv .venv
```

### 6.2. Activer l'environnement virtuel

Sous Windows avec Git Bash :

```bash
source .venv/Scripts/activate
```

### 6.3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 6.4. Configurer les identifiants Oracle

Lors de la première installation, créer un fichier `.env` à partir du modèle fourni :

```bash
cp .env.example .env
```

Renseigner les variables suivantes avec les identifiants Oracle locaux :

| Variable | Description |
|---|---|
| DB_USER | Utilisateur Oracle staging |
| DB_PASSWORD | Secret de connexion Oracle |
| DB_DSN | Adresse et service de connexion Oracle |

Le fichier `.env` ne doit jamais être versionné.

### 6.5. Démarrer Oracle

Pour un conteneur Oracle existant :

```bash
docker start oracle-free
```

Attendre que la base de données soit disponible avant de lancer les scripts Python.

### 6.6. Tester la connexion

```bash
python tests/test_connexion.py
```

## 7. Pipeline Open-Meteo

### 7.1. Objectif

Collecter les données météorologiques depuis l'API Open-Meteo et conserver les réponses brutes dans la table `staging.meteo_raw`.

### 7.2. Fonctionnement

1. Collecte des données depuis Open-Meteo.
2. Récupération de la réponse JSON.
3. Calcul de l'empreinte SHA-256.
4. Connexion au schéma staging.
5. Insertion de la réponse brute dans meteo_raw.
6. Gestion des doublons et validation de la transaction.

### 7.3. Exécution

```bash
python -m ingest.meteo
```

## 8. TP1 — Collecte et ingestion des données CoinGecko

### 8.1. Objectif

Développer un pipeline Python permettant de collecter les données d'une API publique et de les ingérer dans une table Oracle du schéma staging, en garantissant la traçabilité, l'historisation et l'idempotence des insertions.

### 8.2. Source de données

| Paramètre | Valeur |
|---|---|
| Fournisseur | CoinGecko |
| Méthode HTTP | GET |
| Format | JSON |
| Devise | EUR |
| Authentification | Aucune clé nécessaire lors des tests du 3 décembre 2026 |
| Chemin de la liste d'objets | Racine du JSON ($) |
| Identifiant externe | Champ id |
| Table cible | staging.coingecko_raw |

Endpoint utilisé :

https://api.coingecko.com/api/v3/coins/markets?vs_currency=eur

La réponse de l'API contient une liste d'objets représentant des cryptomonnaies et leurs données de marché.

Exemple simplifié de structure JSON :

```json
[
    {
        "id": "bitcoin",
        "symbol": "btc",
        "name": "Bitcoin",
        "current_price": 48770
    }
]
```

L'intégralité de chaque objet est conservée dans la colonne `payload`, sans transformation métier.

Le champ `id` de chaque objet alimente la colonne `external_id` dans Oracle.

### 8.3. Architecture du pipeline

```text
API CoinGecko
      |
      v
   fetch()
      |
      v
Liste de dictionnaires Python
      |
      v
   store()
      |
      v
Oracle - staging.coingecko_raw
```

Le script `ingest/coingecko.py` repose sur deux fonctions principales.

#### Fonction fetch()

- Envoi d'une requête HTTP GET.
- Vérification du statut HTTP.
- Conversion de la réponse JSON.
- Vérification que la réponse contient une liste.
- Retour des données collectées.

#### Fonction store()

- Extraction de l'identifiant externe.
- Sérialisation du JSON avec tri des clés.
- Calcul de l'empreinte SHA-256 pour chaque objet.
- Insertion des données dans Oracle.
- Gestion des doublons avec ORA-00001.
- Comptabilisation des insertions et des doublons.
- Validation de la transaction à la fin de la boucle.

Une seule connexion Oracle et un seul curseur sont utilisés pendant l'ingestion.

### 8.4. Traçabilité des exécutions

Un identifiant `run_id` unique est généré pour chaque exécution du pipeline.

Il permet de regrouper les lignes insérées lors d'une même exécution.

La colonne `ingested_at` permet de connaître la date et l'heure d'insertion de chaque ligne.

### 8.5. Gestion de l'idempotence

Chaque objet JSON est sérialisé avec un ordre stable des clés, puis une empreinte SHA-256 est calculée.

Cette empreinte est enregistrée dans la colonne `payload_hash`.

La table Oracle possède la contrainte d'unicité suivante :

```sql
UNIQUE (source, external_id, payload_hash)
```

Lorsque le même objet est collecté plusieurs fois avec un contenu identique, Oracle refuse sa réinsertion avec l'erreur ORA-00001.

Le pipeline intercepte cette erreur, comptabilise le doublon et poursuit l'ingestion.

Lorsque le contenu d'un objet évolue, une nouvelle empreinte est calculée, permettant l'insertion d'un nouvel état.

Le calcul du hash est indépendant du `run_id`.

### 8.6. Exécution du pipeline

Prérequis :

- Oracle démarré et disponible.
- Migrations SQL appliquées jusqu'à la version 002.
- Environnement virtuel Python actif.
- Dépendances installées.
- Fichier `.env` configuré.

Lancer le pipeline depuis la racine du dépôt :

```bash
python -m ingest.coingecko
```

Le programme affiche :

- L'identifiant de l'exécution.
- Le nombre d'objets collectés.
- Le nombre de lignes insérées.
- Le nombre de doublons ignorés.

### 8.7. Tests d'idempotence

Tests réalisés le 3 décembre 2026.

| Heure UTC | Collectés | Insérés | Doublons | Statut |
|---|---:|---:|---:|---|
| 11:46:44 | 100 | 100 | 0 | Réussite |
| 11:50:55 | 100 | 100 | 0 | Réussite |
| 11:51:18 | 100 | 0 | 100 | Réussite |
| 11:51:37 | 100 | 0 | 100 | Réussite |
| 12:02:23 | — | 0 | — | Panne simulée |
| 12:04:53 | 100 | 100 | 0 | Reprise réussie |
| **Total** | **500** | **300** | **200** | |

La deuxième exécution a inséré 100 nouvelles lignes car les données retournées par l'API avaient évolué.

Les troisième et quatrième exécutions n'ont ajouté aucune ligne, car les objets collectés étaient déjà présents dans Oracle.

Le pipeline conserve ainsi les différents états des données sans réinsérer des contenus identiques.

L'API CoinGecko fournit des données dynamiques. Une augmentation du nombre de lignes entre deux collectes ne constitue donc pas nécessairement un défaut d'idempotence.

### 8.8. Vérifications SQL

Les requêtes de vérification sont disponibles dans le dépôt SQL associé, dans le fichier :

`tests/test_coingecko.sql`

Après les quatre premières exécutions :

- Nombre total de lignes : 200.
- Deux exécutions ayant inséré chacune 100 lignes.
- Aucun doublon exact détecté.
- Lecture des données JSON avec JSON_VALUE réussie.

Après la simulation de panne et la reprise :

- Nombre total de lignes : 300.
- Trois exécutions ayant inséré chacune 100 lignes.
- Aucun doublon exact détecté.

#### Vérification du nombre total de lignes

```sql
SELECT COUNT(*) AS total_lignes
FROM coingecko_raw;
```

Résultat final obtenu : 300 lignes.

#### Vérification des insertions par exécution

```sql
SELECT run_id,
       COUNT(*) AS nb_insertions
FROM coingecko_raw
GROUP BY run_id
ORDER BY run_id;
```

| Run ID | Insertions |
|---|---:|
| 20261203T114644Z_c136ad26e93742f49e1c990eaa834545 | 100 |
| 20261203T115055Z_800038d8d401468d8301e86b81bf0688 | 100 |
| 20261203T120453Z_a1c0b5a2c59447b8b3108340c8d216ed | 100 |

#### Vérification de l'absence de doublons

```sql
SELECT source,
       external_id,
       payload_hash,
       COUNT(*) AS occurrences
FROM coingecko_raw
GROUP BY source, external_id, payload_hash
HAVING COUNT(*) > 1;
```

Résultat obtenu : aucune ligne.

#### Vérification de l'historisation

```sql
SELECT external_id,
       JSON_VALUE(payload, '$.name') AS nom,
       JSON_VALUE(payload, '$.current_price'
                  RETURNING NUMBER) AS prix_eur,
       ingested_at
FROM coingecko_raw
WHERE external_id = 'bitcoin'
ORDER BY ingested_at;
```

Deux états du Bitcoin ont été observés lors des premiers tests :

| Date | Heure UTC | Prix EUR |
|---|---|---:|
| 03/12/2026 | 11:46:45 | 48 830 |
| 03/12/2026 | 11:50:55 | 48 699 |

Ces résultats démontrent la conservation de différents états d'une même cryptomonnaie.

### 8.9. Simulation d'une panne réseau

L'endpoint CoinGecko a été temporairement remplacé par une adresse locale inaccessible sur le port 1.

Erreurs obtenues :

```text
ConnectionRefusedError: [WinError 10061]
requests.exceptions.ConnectionError
```

L'erreur est survenue dans la fonction `fetch()`, avant l'appel à `store()`.

Le programme s'est arrêté sans effectuer d'insertion pendant cette exécution.

L'endpoint initial a ensuite été restauré et le pipeline a de nouveau fonctionné, avec 100 nouvelles insertions.

Le nombre de lignes n'a pas été mesuré directement entre la panne et la reprise. La vérification finale confirme néanmoins la cohérence du nombre total de lignes avec les insertions enregistrées.

### 8.10. Bilan du TP1

| Indicateur | Résultat |
|---|---:|
| Exécutions totales | 6 |
| Exécutions réussies | 5 |
| Objets collectés | 500 |
| Lignes insérées | 300 |
| Doublons ignorés | 200 |
| Doublons présents dans Oracle | 0 |
| Panne simulée | 1 |

Le pipeline CoinGecko est opérationnel.

Les tests réalisés démontrent :

- La collecte de données depuis une API publique.
- L'ingestion des objets JSON dans Oracle.
- L'idempotence des insertions à contenu identique.
- L'historisation des différents états des données.
- La traçabilité des exécutions.
- L'absence de doublons exacts en base.
- La reprise du fonctionnement après une panne réseau simulée.

## 9. Sécurité et bonnes pratiques

- Externalisation des secrets dans `.env`.
- Exclusion de `.env` et `.venv/` du versionnement Git.
- Utilisation de `.env.example` comme modèle de configuration.
- Isolation des dépendances Python.
- Séparation des migrations SQL et des scripts Python.
- Conservation des données brutes.
- Séparation des fonctions de collecte et d'ingestion.
- Calcul du hash indépendamment du run_id.
- Gestion des doublons par une contrainte Oracle.
- Traçabilité des exécutions.
- Respect des frontières des schémas Oracle.

## 10. Organisation Git

La branche `main` est destinée à contenir uniquement les fonctionnalités opérationnelles et relues.

Chaque nouvelle fonctionnalité ou correction doit être développée sur une branche dédiée.

### 10.1. Convention de nommage des branches

| Type | Utilisation |
|---|---|
| feature/ | Nouvelle fonctionnalité |
| fix/ | Correction |
| refactor/ | Réorganisation du code |
| docs/ | Documentation |
| chore/ | Configuration et outillage |

### 10.2. Convention des messages de commit

| Préfixe | Utilisation |
|---|---|
| feat: | Nouvelle fonctionnalité |
| fix: | Correction |
| refactor: | Réorganisation |
| docs: | Documentation |
| test: | Tests |
| chore: | Configuration |
| perf: | Performance |
| style: | Mise en forme |

Les commits doivent représenter des étapes cohérentes et être relus avant publication.

### 10.3. Intégration des fonctionnalités

Les nouvelles fonctionnalités doivent rejoindre la branche `main` par une Pull Request.

Avant chaque fusion, les modifications, les tests, la documentation et la sécurité doivent être vérifiés.

La fusion doit être réalisée avec l'option Create a merge commit afin de conserver l'historique des commits intermédiaires.

Branche de développement du TP1 : `feature/connecteur-coingecko`.

Branche cible de livraison : `main`.

## 11. Dépôt SQL associé

**m1-db-justine-douanla**

https://github.com/justine-AI12/m1-db-justine-douanla

Ce dépôt centralise les migrations SQL nécessaires à la création des schémas, des tables et à la gestion des privilèges Oracle.

Version SQL nécessaire pour le TP1 : migrations 000 à 002 incluses.


# TP2 — Connecteurs robustes et reprise après interruption

## Partie 1 — Connecteur API robuste

### Objectifs

- Séparer les responsabilités du connecteur.
- Collecter l'ensemble des pages disponibles de l'API CoinGecko.
- Gérer les erreurs réseau et HTTP transitoires.
- Assurer la reprise après une interruption.
- Garantir l'idempotence du stockage.
- Automatiser les tests sans dépendre du réseau ni d'Oracle.

### Architecture du connecteur

| Module | Responsabilité |
|---|---|
| `ingest/http.py` | Collecte HTTP, retry, backoff, jitter et journalisation des quotas |
| `ingest/store.py` | Insertion, calcul du hash, gestion des doublons et commit |
| `ingest/db.py` | Connexion Oracle et gestion des checkpoints |
| `ingest/coingecko.py` | Orchestration du pipeline et pagination |

### Installation et configuration

Créer et activer un environnement virtuel :

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

Créer le fichier de configuration :

```bash
cp .env.example .env
```

Renseigner les variables suivantes :

- `DB_USER` : utilisateur Oracle.
- `DB_PASSWORD` : mot de passe Oracle.
- `DB_DSN` : adresse de connexion Oracle.
- `COINGECKO_ENDPOINT` : URL de départ de l'API CoinGecko.

Le fichier `.env` ne doit pas être versionné.

### Migrations SQL

Les migrations sont disponibles dans le dépôt SQL associé :

https://github.com/justine-AI12/m1-db-justine-douanla

Elles doivent être exécutées dans l'ordre suivant :

| Migration | Description |
|---|---|
| `000_create_schemas.sql` | Création des schémas |
| `001_init_staging.sql` | Initialisation du staging |
| `002_init_coingecko.sql` | Création de la table CoinGecko |
| `003_create_checkpoints.sql` | Création de la table des checkpoints |

### Commandes d'exécution

Vérifier la connexion Oracle :

```bash
python -m tests.test_connexion
```

Lancer le connecteur :

```bash
python -m ingest.coingecko
```

Exécuter les tests automatisés :

```bash
python -m pytest -q
```

### Pagination

Le connecteur récupère les données par pages de 100 objets.

Chaque page est collectée, enregistrée dans Oracle et commitée avant la sauvegarde du checkpoint.

La collecte se termine lorsque l'API renvoie une liste vide.

### Gestion des erreurs

Le connecteur effectue au maximum cinq tentatives HTTP.

Le mécanisme de retry prend en charge :

- Les erreurs réseau et les timeouts.
- Les erreurs HTTP 429, 500, 502, 503 et 504.
- Le backoff exponentiel.
- Le jitter aléatoire.
- Un plafond de backoff de 60 secondes.
- L'en-tête `Retry-After`, exprimé en secondes ou sous forme de date HTTP.

Les autres erreurs HTTP 4xx provoquent un arrêt immédiat.

Les informations de quota sont journalisées lorsque les en-têtes correspondants sont disponibles.

### Gestion des checkpoints

La table `staging.checkpoints` conserve la dernière page traitée avec succès pour chaque connecteur.

Trois fonctions assurent sa gestion :

- `get_checkpoint()` : lecture de la progression.
- `set_checkpoint()` : sauvegarde ou actualisation de la progression.
- `reset_checkpoint()` : suppression du checkpoint après une collecte complète réussie.

Le checkpoint est enregistré uniquement après le commit des données.

### Expérience de reprise après une panne réseau

Expérience réalisée le 14 décembre 2026.

L'état initial de la base contenait 500 lignes et aucun checkpoint.

Une interruption réseau a été provoquée après la collecte des dix premières pages.

| Indicateur | Avant la panne | Après la reprise | Total |
|---|---:|---:|---:|
| Objets collectés | 1 000 | 15 910 | 16 910 |
| Lignes insérées | 1 000 | 15 909 | 16 909 |
| Doublons ignorés | 0 | 1 | 1 |
| Pages traitées | 10 | 160 | 170 |

Le checkpoint conservé après la panne était égal à 10.

Le mécanisme de retry a effectué cinq tentatives avant de propager l'exception réseau.

Extrait des logs :

```text
Page 10 | Lus : 100 | Inseres : 100 | Doublons : 0
HTTP 429. Retry dans 60.00s
Erreur reseau. Retry dans 2.24s
Erreur reseau. Retry dans 4.03s
Erreur reseau. Retry dans 8.13s
requests.exceptions.ConnectionError
```

Après rétablissement du réseau, le connecteur a poursuivi la collecte à partir de la page 11.

Résultats de fin de collecte :

```text
Total collectes : 15910
Total inseres : 15909
Total doublons : 1
Ingestion terminee.
```

### Vérifications SQL

```sql
SELECT COUNT(*)
FROM staging.coingecko_raw;
```

Résultat : 17 409 lignes.

```sql
SELECT *
FROM staging.checkpoints;
```

Résultat : aucune ligne.

```sql
SELECT source, external_id, payload_hash, COUNT(*)
FROM staging.coingecko_raw
GROUP BY source, external_id, payload_hash
HAVING COUNT(*) > 1;
```

Résultat : aucun groupe de doublons.

### Tests automatisés

| Test | Résultat |
|---|---|
| Retry après une erreur transitoire | PASSED |
| Arrêt sur une erreur permanente | PASSED |
| Épuisement des tentatives | PASSED |
| Pagination complète | PASSED |
| Gestion des doublons | PASSED |
| Reprise après une interruption | PASSED |

Résultat final :

```text
...... [100%]
6 passed in 0.29s
```

Les tests utilisent des réponses HTTP simulées, des mocks et de faux curseurs Oracle afin d'éviter les appels externes.

### Comparaison avec et sans panne

Une comparaison contrôlée a été réalisée sur un jeu de données stable de 500 objets.

| Scénario | Objets enregistrés |
|---|---:|
| Collecte sans panne | 500 |
| Collecte interrompue | 200 |
| Collecte après reprise | 300 |
| Total après reprise | 500 |

Les deux scénarios produisent exactement les mêmes données.



## 12. Évolution du projet

Ce dépôt sera progressivement enrichi avec de nouvelles sources de données, de nouveaux mécanismes d'ingestion et des tests supplémentaires au fil des travaux pratiques du module.

Chaque évolution sera développée sur une branche dédiée avant son intégration dans la branche principale.