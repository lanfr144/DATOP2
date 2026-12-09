"""Book&Ride API - paquet installable (Unit 07, partie B).

Le dossier contient un __init__.py : c'est un PAQUET. On le lance avec
    uvicorn bookandride_api.main:app
"""
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("bookandride-api")   # lu dans les métadonnées de la distribution installée (pyproject.toml)
except PackageNotFoundError:                   # paquet non installé : ne devrait pas arriver avec le layout src/
    __version__ = "unknown"
