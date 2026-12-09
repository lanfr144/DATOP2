"""Outils d'administration : vue en lecture seule de la base (rôle admin)."""
from fastapi import APIRouter, Depends, Query

from .. import dbview
from ..db import engine
from ..security import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/database")
def view_database(table: str | None = None, limit: int = Query(default=50, ge=1, le=500),
                  offset: int = Query(default=0, ge=0), _admin=Depends(require_admin)):
    """Tables, colonnes, nombre de lignes et lignes de la base. Les noms de table viennent de la base elle-même
    (jamais du client) : aucune injection SQL possible. Attention : la table users contient les hashes Argon2."""
    return dbview.describe(engine, "bookandride", table, limit, offset)
