# Unit 07 - Structure d'un paquet Python - version SIMPLE

Le plus petit exemple qui montre **module / paquet / distribution**, le **layout `src/`**, `pyproject.toml`,
l'installation éditable et la construction d'un wheel (parties A et C de l'énoncé). La partie B (Book&Ride)
et les réponses théoriques sont dans `../enonce/`.

```
myproject/
  pyproject.toml          # nom, version, dépendances, outil de build
  src/myproject/          # le PAQUET (ce qu'on importe)
    __init__.py           # interface publique
    core.py               # un MODULE : add_numbers
  tests/test_core.py      # les tests, hors du paquet
```

## Lancer la démo expliquée (Docker uniquement)

```bash
bash scripts/run_in_docker.sh
```

Sept étapes affichées à l'écran : les trois mots, l'import qui échoue sans installation (raison d'être de `src/`),
`pip install -e ".[dev]"`, `pytest` (1 passed), `pip show` + import depuis un autre dossier, `python -m build`,
puis installation du seul wheel dans un environnement neuf. Le dossier du projet est monté en lecture seule :
rien n'est écrit chez toi. Si une étape échoue, la démo s'arrête.

Sans Docker (si tu préfères) : `cd myproject && python -m venv .venv && . .venv/bin/activate && python -m pip install -e ".[dev]" && pytest -q`.

## Secrets, ports, healthchecks

Aucun secret, aucun port, aucun service : il n'y a donc ni `.env` ni healthcheck dans cette version.
