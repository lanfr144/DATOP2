"""myproject : le dossier avec un __init__.py est un PAQUET (package)."""
from .core import add_numbers   # import relatif : on reste à l'intérieur du paquet

__all__ = ["add_numbers"]       # interface publique : ce que les utilisateurs ont le droit d'importer
