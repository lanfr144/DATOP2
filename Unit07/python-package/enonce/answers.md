# Unit 07 - Python Package : réponses aux exercices théoriques

Exemples pris dans le projet Book&Ride de `bookandride/` (partie B).

## 1. Module, paquet, distribution

| Terme | Définition | Exemple Book&Ride |
|---|---|---|
| Module | Un fichier `.py`. | `pricing.py` (contient `calculate_price`) |
| Paquet | Un dossier avec un `__init__.py` : c'est ce qu'on **importe**. | `src/bookandride_api/` (avec le sous-paquet `routers/`) |
| Distribution | L'archive construite à partir du projet : c'est ce qu'on **installe**. | `bookandride_api-0.1.0-py3-none-any.whl` (nom du projet : `bookandride-api`) |

## 2. Le problème que résout `src/`

Python met le dossier courant en premier dans `sys.path`. Sans `src/`, `import bookandride_api` réussit depuis la
racine du projet **grâce au dossier local**, même si la distribution est incomplète.

Situation concrète : on oublie `routers/__init__.py`. `setuptools` ne trouve alors pas `bookandride_api.routers` et
le wheel est construit sans ce sous-paquet. Sans `src/`, pytest lancé à la racine importe quand même le dossier local :
les tests passent. Dans l'image Docker (`pip install .`), l'API plante au démarrage avec
`ModuleNotFoundError: No module named 'bookandride_api.routers'`. Avec `src/`, l'import ne marche qu'une fois le
paquet installé : les tests détectent l'erreur avant le déploiement.
(Vérifié dans la partie B : depuis `api/`, `python -c "import bookandride_api"` échoue tant que le paquet n'est pas installé.)

## 3. `pip install .` contre `pip install -e .`

- `pip install .` **copie** le paquet dans `site-packages` : c'est un instantané figé du code.
- `pip install -e .` (éditable) crée un **lien** vers `src/` : toute modification du code est visible sans réinstaller.
- Dans un Dockerfile on utilise `pip install .` : l'image contient le paquet et ne dépend plus du dossier source
  (ni d'un volume monté). Elle est reproductible et immuable ; avec `-e`, le conteneur aurait besoin que `src/` reste présent.

## 4. Pourquoi `pytest` et `build` sont dans `optional-dependencies`

Ce sont des outils de **développement** : ils ne servent pas à exécuter l'API. En production on installe seulement
`dependencies` (`pip install .`) : image plus petite, moins de code tiers donc moins de surface d'attaque, build plus rapide.
Les développeurs et la CI ajoutent le groupe à la demande : `pip install -e ".[dev]"`.
Dans ce projet, `httpx` (client de test de FastAPI) suit la même logique et se trouve aussi dans `[dev]`.

## 5. `ModuleNotFoundError: No module named 'models'`

**Cause** : un import absolu à l'intérieur du paquet (`import models` ou `from models import Book`). Il marchait quand on
lançait le code depuis le dossier qui contenait `models.py`. Après le déplacement, ce dossier n'est plus dans `sys.path` :
Python cherche un module `models` de premier niveau et ne le trouve pas.

**Correction** : utiliser un import relatif, `from . import models` ou `from .models import Book`
(depuis un sous-paquet : `from ..models import Book`), ou l'import absolu complet `from bookandride_api import models`.

## 6. Pourquoi un wheel versionné vaut mieux que « le dernier état de `main` »

- Un wheel est **immuable et identifiable** : `bookandride-api 0.1.0` désigne toujours exactement le même contenu.
  « Le dernier `main` » change à chaque commit : on ne sait plus ce qui tourne en production, ni le reproduire.
- Le même artefact est installé sur le portable, en CI et dans l'image Docker : on teste ce qu'on déploie.
- Les dépendances sont déclarées dans l'artefact (`pyproject.toml`), au lieu d'être déduites d'un dépôt.
- **Lien avec les stratégies de retour arrière de l'Unit 05** : annuler un déploiement revient à redéployer la version
  précédente (réinstaller `0.1.0` après un `0.2.0` défaillant, ou rebasculer le trafic vers l'ancienne version en
  blue/green ou canary). Avec `main`, il faudrait reconstruire un ancien commit, avec le risque d'obtenir autre chose
  (dépendances différentes). Une version = un tag Git = un artefact : le retour arrière est rapide et sûr.
