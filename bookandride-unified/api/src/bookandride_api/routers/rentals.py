"""Locations. L'identité vient du jeton JWT (Unit 07), pas d'un en-tête X-User-Id (Unit 04)."""
import json
import math
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from xml.etree.ElementTree import Element, SubElement, indent, tostring

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..metrics import RENTALS_STARTED, REVENUE
from ..models import Rental, User
from ..pricing import calculate_price
from ..schemas import RentalStart, RentalStop
from ..security import get_current_user

router = APIRouter(prefix="/rentals", tags=["rentals"])


def rental_dict(r: Rental) -> dict:
    return {"rental_id": r.id, "user_id": r.user_id, "bike_id": r.bike_id,
            "started_at": r.started_at, "stopped_at": r.stopped_at, "price_eur": r.price_eur}


@router.post("/start", status_code=status.HTTP_201_CREATED)
def start_rental(payload: RentalStart, response: Response, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    busy = db.scalar(select(Rental).where(Rental.bike_id == payload.bike_id,
                                          Rental.stopped_at.is_(None)))
    if busy:                                             # un vélo ne se loue pas deux fois en même temps
        raise HTTPException(status_code=409, detail=f"{payload.bike_id} is already rented")
    rental = Rental(user_id=user.id, bike_id=payload.bike_id, started_at=datetime.now(timezone.utc))
    db.add(rental)
    db.commit()
    db.refresh(rental)
    RENTALS_STARTED.inc()
    response.headers["Location"] = f"/rentals/{rental.id}"      # 201 + Location
    return {"rental_id": rental.id, "bike_id": rental.bike_id, "started_at": rental.started_at.isoformat()}


# La location d'un autre : 404 (pas 403) pour ne même pas confirmer que cet id existe (BOLA / IDOR).
# Un admin peut arrêter n'importe quelle location.
@router.post("/stop")
def stop_rental(payload: RentalStop, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rental = db.get(Rental, payload.rental_id)
    if rental is None or (rental.user_id != user.id and user.role != "admin"):
        raise HTTPException(status_code=404, detail="Rental not found")
    if rental.stopped_at is not None:
        raise HTTPException(status_code=409, detail="Rental already stopped")
    now = datetime.now(timezone.utc)
    started = rental.started_at
    if started.tzinfo is None:                 # SQLite perd le fuseau horaire
        started = started.replace(tzinfo=timezone.utc)
    minutes = max(1, math.ceil((now - started).total_seconds() / 60))   # toute minute commencée compte
    rental.stopped_at = now
    rental.total_minutes = minutes
    rental.price_eur = calculate_price(minutes)                          # plafond de 12 € PAR JOUR (Unit 03)
    db.commit()
    REVENUE.inc(rental.price_eur)
    return {"rental_id": rental.id, "duration_min": minutes, "price_eur": rental.price_eur}


# Un utilisateur normal ne voit que ses locations ; un admin les voit toutes.
@router.get("")
def list_rentals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(Rental).order_by(Rental.id)
    if user.role != "admin":
        query = query.where(Rental.user_id == user.id)
    return [rental_dict(r) for r in db.scalars(query).all()]


# MES locations, pour tout le monde (même un admin) : c'est ce que montre l'interface « Mes locations ».
@router.get("/me")
def my_rentals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rentals = db.scalars(select(Rental).where(Rental.user_id == user.id).order_by(Rental.id)).all()
    return [rental_dict(r) for r in rentals]


# ---------- export de MES locations (déclaré avant "/{rental_id}") ----------
EXPORT_FIELDS = ("bike_id", "started_at", "stopped_at", "total_minutes", "price_eur")


@router.get("/export")
def export_rentals(fmt: Literal["json", "xml"] = Query(default="json", alias="format"),
                   bike_id: str | None = None,
                   state: Literal["running", "finished"] | None = Query(default=None, alias="status"),
                   since: date | None = None, until: date | None = None,
                   db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Télécharge mes locations (JSON ou XML), filtrées. Pas d'import : les prix sont calculés par le serveur."""
    query = select(Rental).where(Rental.user_id == user.id).order_by(Rental.id)
    if bike_id:
        query = query.where(Rental.bike_id == bike_id.strip().upper())
    if state == "running":
        query = query.where(Rental.stopped_at.is_(None))
    elif state == "finished":
        query = query.where(Rental.stopped_at.is_not(None))
    if since:
        query = query.where(Rental.started_at >= datetime.combine(since, time.min, tzinfo=timezone.utc))
    if until:                                   # « until » est inclus : < le jour suivant
        query = query.where(Rental.started_at < datetime.combine(until + timedelta(days=1), time.min,
                                                                 tzinfo=timezone.utc))
    rentals = db.scalars(query).all()
    filters = {k: str(v) for k, v in {"bike_id": bike_id, "status": state, "since": since,
                                      "until": until}.items() if v}
    stamp = datetime.now(timezone.utc)
    name = f"rentals-user{user.id}-{stamp:%Y%m%d-%H%M%S}.{fmt}"
    rows = [{"rental_id": r.id, **{f: getattr(r, f) for f in EXPORT_FIELDS}} for r in rentals]
    for row in rows:
        for f in ("started_at", "stopped_at"):
            row[f] = row[f].isoformat() if row[f] else None
    if fmt == "json":
        body = json.dumps({"exported_at": stamp.isoformat(timespec="seconds"), "user_id": user.id,
                           "filters": filters, "count": len(rows), "rentals": rows},
                          ensure_ascii=False, indent=2)
        media = "application/json"
    else:
        root = Element("rentals", exported_at=stamp.isoformat(timespec="seconds"),
                       user_id=str(user.id), count=str(len(rows)), **filters)
        for row in rows:
            node = SubElement(root, "rental", id=str(row["rental_id"]))
            for f in EXPORT_FIELDS:
                if row[f] is not None:
                    SubElement(node, f).text = str(row[f])
        indent(root)
        body = '<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(root, encoding="unicode") + "\n"
        media = "application/xml"
    return Response(body.encode("utf-8"), media_type=f"{media}; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


# Cible de l'en-tête Location. Déclaré en dernier : "/me" et "/export" doivent être reconnus d'abord.
@router.get("/{rental_id}")
def get_rental(rental_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rental = db.get(Rental, rental_id)
    if rental is None or (rental.user_id != user.id and user.role != "admin"):
        raise HTTPException(status_code=404, detail="Rental not found")
    return rental_dict(rental)
