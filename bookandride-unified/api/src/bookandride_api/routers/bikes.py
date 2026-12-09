"""Vélos et leur photo (ADR-003). Lecture publique ; envoi/suppression de photo : rôle admin.

Ce routeur est inclus AVANT celui des locations : "/rentals/bikes" ne doit pas être lu comme "/rentals/{rental_id}".
"""
from fastapi import APIRouter, Depends, File, HTTPException, Path, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Bike, Rental
from ..photos import delete_photo, save_photo
from ..security import require_admin

router = APIRouter(prefix="/rentals/bikes", tags=["bikes"])
BIKE_ID = Path(pattern=r"^BIKE-\d{2,}$")


def bike_dict(bike_id: str, photo_url: str | None, db: Session) -> dict:
    rented = db.scalar(select(Rental).where(Rental.bike_id == bike_id,
                                            Rental.stopped_at.is_(None))) is not None
    return {"bike_id": bike_id, "photo_url": photo_url, "rented": rented}


@router.get("")
def list_bikes(db: Session = Depends(get_db)):
    return [bike_dict(b.id, b.photo_url, db) for b in db.scalars(select(Bike).order_by(Bike.id))]


@router.get("/{bike_id}")
def get_bike(bike_id: str = BIKE_ID, db: Session = Depends(get_db)):
    bike = db.get(Bike, bike_id)
    if bike is None:
        raise HTTPException(status_code=404, detail="Bike not found")
    return bike_dict(bike.id, bike.photo_url, db)


@router.put("/{bike_id}/photo")
def upload_bike_photo(bike_id: str = BIKE_ID, photo: UploadFile = File(...),
                      db: Session = Depends(get_db), _admin=Depends(require_admin)):
    """Envoie (ou remplace) la photo d'un vélo ; la première photo enregistre le vélo."""
    bike = db.get(Bike, bike_id) or Bike(id=bike_id)
    old_photo = bike.photo_url
    bike.photo_url = save_photo(photo, "bikes", bike_id.lower())    # 415 / 413 si invalide
    db.add(bike)
    db.commit()
    delete_photo(old_photo)
    return bike_dict(bike.id, bike.photo_url, db)


@router.delete("/{bike_id}/photo", status_code=status.HTTP_204_NO_CONTENT)
def delete_bike_photo(bike_id: str = BIKE_ID, db: Session = Depends(get_db), _admin=Depends(require_admin)):
    bike = db.get(Bike, bike_id)
    if bike is None:
        raise HTTPException(status_code=404, detail="Bike not found")
    old_photo, bike.photo_url = bike.photo_url, None
    db.commit()
    delete_photo(old_photo)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
