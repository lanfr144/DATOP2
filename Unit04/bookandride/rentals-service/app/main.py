"""
Book&Ride - rentals microservice (Unit 04).

Routes are prefixed with /rentals so the gateway can forward /rentals/... unchanged.
X-User-Id is mandatory: it is set by the gateway after checking the X-API-Key.
This service must NOT publish its port: otherwise clients could bypass the gateway
and send any X-User-Id.
"""
import json
import math
import os
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from xml.etree.ElementTree import Element, SubElement, indent, tostring

from fastapi import (Depends, FastAPI, File, Header, HTTPException, Path, Query, Request, Response,
                     UploadFile, status)
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import dbview
from .db import Base, engine, get_db
from .models import Bike, Rental
from .photos import delete_photo, save_photo
from .pricing import calculate_price
from .schemas import RentalStart, RentalStop

APP_VERSION = os.getenv("APP_VERSION", "0.2.0")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Book&Ride - rentals service", version=APP_VERSION, lifespan=lifespan)

# ---------- metrics (Checkpoint 4) ----------
REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency", ["path"])
RENTALS_STARTED = Counter("rentals_started_total", "Rentals started")
REVENUE = Counter("rentals_revenue_eur_total", "Revenue in euros")


# counts every request and measures its duration (exported on /metrics)
@app.middleware("http")
async def count_requests(request: Request, call_next):
    path = request.url.path
    with LATENCY.labels(path).time():
        response = await call_next(request)
    REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    return response


# /metrics is internal: the gateway does not route it, Prometheus scrapes it directly
@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# ---------- health ----------
@app.get("/rentals/health", tags=["health"])
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ok", "service": "rentals", "version": APP_VERSION}


# ---------- business endpoints (moved from the monolith) ----------
@app.post("/rentals/start", status_code=status.HTTP_201_CREATED, tags=["rentals"])
def start_rental(payload: RentalStart, response: Response, db: Session = Depends(get_db),
                 x_user_id: int = Header()):        # set by the gateway: no default anymore
    busy = db.scalar(select(Rental).where(Rental.bike_id == payload.bike_id,
                                          Rental.stopped_at.is_(None)))
    if busy:
        raise HTTPException(status_code=409, detail=f"{payload.bike_id} is already rented")
    rental = Rental(user_id=x_user_id, bike_id=payload.bike_id,
                    started_at=datetime.now(timezone.utc))
    db.add(rental)
    db.commit()
    db.refresh(rental)
    RENTALS_STARTED.inc()
    response.headers["Location"] = f"/rentals/{rental.id}"   # 201 + Location (cheat sheet 04bis)
    return {"rental_id": rental.id, "bike_id": rental.bike_id, "user_id": rental.user_id,
            "started_at": rental.started_at.isoformat()}


@app.post("/rentals/stop", tags=["rentals"])
def stop_rental(payload: RentalStop, db: Session = Depends(get_db),
                x_user_id: int = Header()):
    rental = db.get(Rental, payload.rental_id)
    if rental is None or rental.user_id != x_user_id:   # you can only stop your own rental
        raise HTTPException(status_code=404, detail="Rental not found")
    if rental.stopped_at is not None:
        raise HTTPException(status_code=409, detail="Rental already stopped")
    now = datetime.now(timezone.utc)
    started = rental.started_at
    if started.tzinfo is None:                 # SQLite drops the timezone
        started = started.replace(tzinfo=timezone.utc)
    # every started minute counts: 61 seconds = 2 minutes
    minutes = max(1, math.ceil((now - started).total_seconds() / 60))
    rental.stopped_at = now
    rental.total_minutes = minutes
    rental.price_eur = calculate_price(minutes)
    db.commit()
    REVENUE.inc(rental.price_eur)
    return {"rental_id": rental.id, "duration_min": minutes, "price_eur": rental.price_eur}


# only the rentals of the caller (user id chosen by the gateway, not by the client)
@app.get("/rentals", tags=["rentals"])
def my_rentals(db: Session = Depends(get_db), x_user_id: int = Header()):
    rentals = db.scalars(select(Rental).where(Rental.user_id == x_user_id)
                         .order_by(Rental.id)).all()
    return [{"rental_id": r.id, "bike_id": r.bike_id, "started_at": r.started_at,
             "stopped_at": r.stopped_at, "price_eur": r.price_eur} for r in rentals]


# ---------- read-only view of the rentals database (declared before /rentals/{rental_id}) ----------
@app.get("/rentals/database", tags=["database"])
def view_database(table: str | None = None, limit: int = Query(default=50, ge=1, le=500),
                  offset: int = Query(default=0, ge=0)):
    """Tables, columns, row count and rows of THIS service's database (all users: admin view)."""
    return dbview.describe(engine, "rentals", table, limit, offset)


# ---------- export of MY rentals (declared before /rentals/{rental_id}) ----------
EXPORT_FIELDS = ("bike_id", "started_at", "stopped_at", "total_minutes", "price_eur")


@app.get("/rentals/export", tags=["rentals"])
def export_rentals(fmt: Literal["json", "xml"] = Query(default="json", alias="format"),
                   bike_id: str | None = None,
                   state: Literal["running", "finished"] | None = Query(default=None, alias="status"),
                   since: date | None = None, until: date | None = None,
                   db: Session = Depends(get_db), x_user_id: int = Header()):
    """Download the caller's rentals (JSON or XML), filtered by bike, status and period.
    No import: prices are computed by the server and must not come from a file."""
    query = select(Rental).where(Rental.user_id == x_user_id).order_by(Rental.id)
    if bike_id:
        query = query.where(Rental.bike_id == bike_id.strip().upper())
    if state == "running":
        query = query.where(Rental.stopped_at.is_(None))
    elif state == "finished":
        query = query.where(Rental.stopped_at.is_not(None))
    if since:
        query = query.where(Rental.started_at >= datetime.combine(since, time.min, tzinfo=timezone.utc))
    if until:                                   # "until" is included: < the next day
        query = query.where(Rental.started_at < datetime.combine(until + timedelta(days=1), time.min,
                                                                 tzinfo=timezone.utc))
    rentals = db.scalars(query).all()
    filters = {k: str(v) for k, v in {"bike_id": bike_id, "status": state, "since": since,
                                      "until": until}.items() if v}
    stamp = datetime.now(timezone.utc)
    name = f"rentals-user{x_user_id}-{stamp:%Y%m%d-%H%M%S}.{fmt}"
    rows = [{"rental_id": r.id, **{f: getattr(r, f) for f in EXPORT_FIELDS}} for r in rentals]
    for row in rows:
        for f in ("started_at", "stopped_at"):
            row[f] = row[f].isoformat() if row[f] else None
    if fmt == "json":
        body = json.dumps({"exported_at": stamp.isoformat(timespec="seconds"), "user_id": x_user_id,
                           "filters": filters, "count": len(rows), "rentals": rows},
                          ensure_ascii=False, indent=2)
        media = "application/json"
    else:
        root = Element("rentals", exported_at=stamp.isoformat(timespec="seconds"),
                       user_id=str(x_user_id), count=str(len(rows)), **filters)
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


# ---------- bikes and their photo (ADR-003) ----------
# Declared BEFORE /rentals/{rental_id}: otherwise "bikes" would be read as a rental id.
BIKE_ID = Path(pattern=r"^BIKE-\d{2,}$")


def _bike_dict(bike_id: str, photo_url: str | None, db: Session) -> dict:
    rented = db.scalar(select(Rental).where(Rental.bike_id == bike_id,
                                            Rental.stopped_at.is_(None))) is not None
    return {"bike_id": bike_id, "photo_url": photo_url, "rented": rented}


@app.get("/rentals/bikes", tags=["bikes"])
def list_bikes(db: Session = Depends(get_db)):
    return [_bike_dict(b.id, b.photo_url, db) for b in db.scalars(select(Bike).order_by(Bike.id))]


@app.get("/rentals/bikes/{bike_id}", tags=["bikes"])
def get_bike(bike_id: str = BIKE_ID, db: Session = Depends(get_db)):
    bike = db.get(Bike, bike_id)
    if bike is None:
        raise HTTPException(status_code=404, detail="Bike not found")
    return _bike_dict(bike.id, bike.photo_url, db)


@app.put("/rentals/bikes/{bike_id}/photo", tags=["bikes"])
def upload_bike_photo(bike_id: str = BIKE_ID, photo: UploadFile = File(...),
                      db: Session = Depends(get_db)):
    """Upload (or replace) the photo of a bike: multipart/form-data, field \"photo\"."""
    bike = db.get(Bike, bike_id) or Bike(id=bike_id)    # first photo registers the bike
    old_photo = bike.photo_url
    bike.photo_url = save_photo(photo, "bikes", bike_id.lower())    # 415 / 413 if invalid
    db.add(bike)
    db.commit()
    delete_photo(old_photo)
    return _bike_dict(bike.id, bike.photo_url, db)


@app.delete("/rentals/bikes/{bike_id}/photo", status_code=status.HTTP_204_NO_CONTENT, tags=["bikes"])
def delete_bike_photo(bike_id: str = BIKE_ID, db: Session = Depends(get_db)):
    bike = db.get(Bike, bike_id)
    if bike is None:
        raise HTTPException(status_code=404, detail="Bike not found")
    old_photo, bike.photo_url = bike.photo_url, None
    db.commit()
    delete_photo(old_photo)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Target of the Location header. Declared last so that "/rentals/health" is matched first.
@app.get("/rentals/{rental_id}", tags=["rentals"])
def get_rental(rental_id: int, db: Session = Depends(get_db), x_user_id: int = Header()):
    rental = db.get(Rental, rental_id)
    if rental is None or rental.user_id != x_user_id:   # same rule as stop: only your own rental
        raise HTTPException(status_code=404, detail="Rental not found")
    return {"rental_id": rental.id, "bike_id": rental.bike_id, "started_at": rental.started_at,
            "stopped_at": rental.stopped_at, "price_eur": rental.price_eur}
