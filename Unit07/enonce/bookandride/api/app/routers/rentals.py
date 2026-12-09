import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Rental, User
from ..pricing import calculate_price
from ..schemas import RentalStart, RentalStop
from ..security import get_current_user

router = APIRouter(prefix="/rentals", tags=["rentals"])


# CP3: the identity now comes from the signed token, NOT from a header the client writes
# (before: "X-User-Id: 2" was believed blindly -> anybody could rent in anybody's name).
@router.post("/start", status_code=status.HTTP_201_CREATED)
def start_rental(payload: RentalStart, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    # a bike cannot be rented twice at the same time
    busy = db.scalar(select(Rental).where(Rental.bike_id == payload.bike_id,
                                          Rental.stopped_at.is_(None)))
    if busy:
        raise HTTPException(status_code=409, detail=f"{payload.bike_id} is already rented")
    rental = Rental(user_id=user.id, bike_id=payload.bike_id,
                    started_at=datetime.now(timezone.utc))
    db.add(rental)
    db.commit()
    db.refresh(rental)
    return {"rental_id": rental.id, "bike_id": rental.bike_id,
            "started_at": rental.started_at.isoformat()}


# CP3: somebody else's rental is answered 404 (not 403): we do not even confirm that this
# id exists (BOLA / IDOR, OWASP API1). An admin may stop any rental.
@router.post("/stop")
def stop_rental(payload: RentalStop, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    rental = db.get(Rental, payload.rental_id)
    if rental is None or (rental.user_id != user.id and user.role != "admin"):
        raise HTTPException(status_code=404, detail="Rental not found")
    if rental.stopped_at is not None:
        raise HTTPException(status_code=409, detail="Rental already stopped")
    now = datetime.now(timezone.utc)
    started = rental.started_at
    if started.tzinfo is None:                 # SQLite drops the timezone
        started = started.replace(tzinfo=timezone.utc)
    # every started minute counts
    minutes = max(1, math.ceil((now - started).total_seconds() / 60))
    rental.stopped_at = now
    rental.total_minutes = minutes
    rental.price_eur = calculate_price(minutes)
    db.commit()
    return {"rental_id": rental.id, "duration_min": minutes, "price_eur": rental.price_eur}


# CP3: a normal user only sees his own rentals; an admin sees all of them.
@router.get("")
def list_rentals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(Rental).order_by(Rental.id)
    if user.role != "admin":
        query = query.where(Rental.user_id == user.id)
    rentals = db.scalars(query).all()
    return [{"rental_id": r.id, "user_id": r.user_id, "bike_id": r.bike_id,
             "started_at": r.started_at, "stopped_at": r.stopped_at,
             "price_eur": r.price_eur} for r in rentals]
