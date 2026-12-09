# Unit 05 - Projet d'intégration « LAM Events »

| Dossier | Contenu | Pour quoi faire |
|---|---|---|
| `simple/` | un fichier `lamevents_simple.py` (passerelle 401/429, validation 422, règle métier 409, météo avec repli) + 13 tests + démo expliquée | comprendre les 4 idées sans les 4 conteneurs |
| `enonce/lamevents/` | le kit de départ **complété** (CP0 à CP5), 4 conteneurs, `check.py`, scripts, README avec les 5 réponses, captures dans `docs/` | le rendu de l'énoncé (zip sans `.env` : `bash scripts/make_zip.sh`) |

Fichiers du cours laissés tels quels : `Unit 05 - Integration Project.docx/.pdf/.pptx`, `Unit 05 - starter kit (lamevents).zip`, `todo_unit05.txt`.
Les fichiers « - sol » et « solution code » du professeur n'ont **pas** été ouverts.

Ports (voir `.env.example` de chaque projet) : enonce 8000 (passerelle) / 8080 (events-api) / 8081 (weather) ; simple 8085.
Les ports 8000 et 8080 sont aussi ceux de Unit03/Unit04 : un `check_ports.sh` bloque le démarrage s'ils sont pris.
