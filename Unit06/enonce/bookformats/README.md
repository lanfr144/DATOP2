# Book&Ride - Unit 06 : sérialisation (JSON, XML, YAML) - version ENONCE

Lab « Book&Ride parle JSON, XML et YAML » : les six checkpoints de la fiche, complétés à partir du starter kit.
Résultat : `pytest -q` -> **20 passed** (le kit de départ : 1 failed, 15 passed ; voir `docs/pytest_20_passed.txt`).

## Démarrer (Docker uniquement)

```bash
bash scripts/start.sh        # Docker ? -> .env ? -> port libre ? -> build + healthcheck (sinon : docker compose down)
bash scripts/demo_curl.sh    # démo expliquée des checkpoints 2 à 5 : prédiction, puis réponse réelle (24 cas)
bash scripts/demos_python.sh # checkpoints 1 et 5 (demo/serialize_demo.py, demo/pickle_danger.py)
bash scripts/test.sh         # 20 passed dans le conteneur
bash scripts/stop.sh
```

Swagger : `http://localhost:<API_PORT>/docs` (8083 par défaut : 8000 est pris par la passerelle de l'Unit 04).
Aucun secret : pas de base ni de clé, le `.env` ne contient que le port (ignoré par git ; `.env.example` fourni).

## Ce qui a été ajouté au kit

| Checkpoint | Fichier | Changement |
|---|---|---|
| CP3 | `app/models.py` | champ `isbn: str \| None = Field(default=None, pattern=r"^97[89][0-9]{10}$")` |
| CP3 | `schemas/book.schema.json` | régénéré (`python -m app.export_schema`) : le motif est dans `properties.isbn.anyOf` |
| CP4 | `app/main.py` | `/convert` : table `json/xml/yaml` (sinon 400), `parse_body(..., root="")`, une seule racine pour XML, `render()` |
| CP6 | `tests/test_formats.py` | `test_create_from_yaml`, `test_text_xml_alias_is_accepted`, `test_convert_unknown_target_400`, `test_isbn_rule` |

## Réponses

### CP1 - un objet, cinq formats (`docs/cp1_cp5_demos_output.txt`)
1. Tailles : **YAML 98 < JSON 126 < pickle 129 < JSON indent=2 154 < XML 208** octets. XML est le plus gros car chaque valeur
   est entourée d'une balise ouvrante **et** d'une balise fermante qui répète le nom, plus la déclaration `<?xml ...?>`.
2. `str` : JSON (compact et indenté), YAML, XML (texte). `bytes` : **pickle** (binaire, propre à Python).
3. L'aller-retour XML vaut `False` : XML ne connaît que du **texte**. `12.5` revient `'12.5'` (str), `3` revient `'3'`,
   `True` revient `'true'`, et la liste `tags` change de forme (une seule valeur n'est plus une liste).
4. `isoformat()` donne `2026-11-18T14:00:00+00:00` (ISO 8601, avec un **T**) que `new Date()` de JavaScript et tous les langages
   lisent ; `default=str` donne `2026-11-18 14:00:00+00:00` (avec une **espace**), non standard et mal lu.

### CP2 - négociation (les 7 commandes de la fiche ; réponses réelles : `docs/demo_curl_output.txt`)

| # | Ma prédiction | Réponse réelle | Fonction de `formats.py` qui la produit |
|---|---|---|---|
| 1 | 201, JSON, `Location: /books/1` | **201**, `application/json`, `Location: /books/1` | `parse_body` (JSON) puis `render` |
| 2 | 201, JSON (le texte XML devient un nombre) | **201**, `application/json` | `parse_body` (XML) ; conversion faite par Pydantic en mode lax |
| 3 | XML, puis YAML, puis JSON (`*/*` -> défaut) | **200** `application/xml`, `application/yaml`, `application/json` | `negotiate` choisit, `render` écrit |
| 4 | XML (q=1 bat q=0.5) | **200**, `application/xml` | `negotiate` (tri par q puis ordre de l'en-tête) |
| 5a | 406 (on ne produit pas de PDF) | **406** | `negotiate`, **avant** toute écriture |
| 5b | 415 (on ne lit pas le CSV) | **415** | `parse_body` (Content-Type inconnu) |
| 6 | 400 | **400** « Body is not valid application/json » | `parse_body` (`except Exception`) |
| 7 | `<books><book>...</book><book>...</book></books>` | **200** `application/xml`, deux `<book>` dans `<books>` | `render` (liste) |

### CP3 - validation (`docs/demo_curl_output.txt`)

| Corps JSON | Code | `loc` | Type d'erreur |
|---|---|---|---|
| `"price": "12.5"` | 422 | `["price"]` | `float_type` (JSON est strict : une chaîne n'est pas un nombre) |
| `"author": ""` | 422 | `["author"]` | `string_too_short` |
| `"genre": "SF"` | 422 | `["genre"]` | `extra_forbidden` (`extra="forbid"`) |
| `"price": null` | 422 | `["price"]` | `float_type` |

Le premier corps **en XML** (`<price>12.5</price>`) est accepté (201) : XML n'a pas de types, donc `validate_book` utilise le mode
**lax** (`strict=False`) et Pydantic convertit le texte `"12.5"` en `12.5`.
ISBN : `9780441172719` -> 201 en JSON **et** en XML ; `12345` -> 422 avec `loc: ["isbn"]` (`string_pattern_mismatch`) ;
le motif est dans `schemas/book.schema.json`. Piège YAML : `isbn: 9780441172719` sans guillemets est un **entier** -> 422
(`string_type`) ; il faut écrire `isbn: "9780441172719"`.

### CP4 - `/convert`
`json -> xml`, `xml -> yaml`, `yaml -> json` fonctionnent et `?to=csv` répond **400** (`docs/demo_curl_output.txt`). Une seule racine :
`{"title": ..., "price": ...}` a deux clés ; en XML il faut un élément englobant (`<root>`), alors que `{"book": {...}}` n'en a qu'une, qui
sert de racine. JSON et YAML n'ont pas besoin de racine : on ne « déballe » que pour XML.

### CP5 - sécurité
- **pickle** exécute du code : `__reduce__` permet à l'objet de choisir **n'importe quelle** fonction appelée par `pickle.loads()`
  (ici un `print`, ailleurs `os.system`). Règle : jamais `pickle.loads` sur des données qu'on n'a pas créées.
- **Billion laughs / XXE** : un document XML peut déclarer des entités qui en contiennent d'autres (10 niveaux de 10 -> 10^10 copies,
  ~3 Go depuis 1 Ko). La garde est la ligne `SafeET.fromstring(raw, forbid_dtd=True)` de `parse_body` (`app/formats.py`) :
  réponse **400** « XML with DTD or entities is not allowed ».
- **Expérience, garde en commentaire** (`docs/cp5_without_guard_output.txt`) : avec `xmltodict 1.0.6` la requête est quand même refusée
  (**400** « entities are disabled », levé par la bibliothèque). Avec d'anciennes versions le titre aurait été vide (422) et, avec un parseur
  qui développe les entités, la mémoire aurait explosé. La leçon : le comportement sûr doit être **explicite** (notre garde), pas un
  défaut de la version installée. La garde a été remise (l'expérience a eu lieu dans une copie jetable).
- YAML : `yaml.safe_load` jamais `yaml.load` (qui peut construire n'importe quel objet Python).

### CP6 - tests
4 tests ajoutés ; `pytest -q` -> **20 passed** (`docs/pytest_20_passed.txt`).

### Questions de bilan
1. **Quel en-tête décrit le corps envoyé, lequel le format voulu en retour ?** `Content-Type` décrit le corps envoyé ; `Accept` demande le format de la réponse.
2. **Pourquoi XML en lax et JSON en strict ?** JSON et YAML portent de vrais types (`"12.5"` est une chaîne, donc refusée) ; XML n'a que du
   texte, il faut donc convertir `"12.5"` en nombre. Même modèle, deux politiques.
3. **Source unique de la structure Book ?** `app/models.py` (`BookIn`). Les partenaires obtiennent le contrat par `schemas/book.schema.json`,
   généré depuis ce modèle (`python -m app.export_schema`) : on ne le recopie jamais à la main.
4. **Codes produits par `formats.py` ?** `parse_body` : **415** (format inconnu) et **400** (corps cassé, XML avec DTD) ; `negotiate` : **406** ;
   `render` : aucun code d'erreur (il sérialise). Le **422** vient de `validate_book` dans `main.py` ; le 404 du route handler.
5. **Une attaque par format ?** pickle : exécution de code à `loads()` ; YAML : `yaml.load` qui construit des objets arbitraires (`!!python/object`) ;
   XML : billion laughs (déni de service) et XXE (lecture de fichiers locaux).

## Ce qui n'a pas pu être vérifié ici
Docker n'est pas disponible dans l'environnement de travail : `docker compose up`, le healthcheck et `start.sh` jusqu'au bout sont à lancer chez toi.
Ont été exécutés pour de vrai (Python 3.10, `uvicorn` local) : les 20 tests, les 24 requêtes de `demo_curl.sh` (toutes conformes aux prédictions),
les démos Python, l'expérience sans garde, la régénération du schéma, la syntaxe et les cas d'échec des scripts.
