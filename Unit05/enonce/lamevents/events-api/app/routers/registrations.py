from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Event, Registration
from ..rules import registration_problem
from ..schemas import RegistrationIn, RegistrationOut

router = APIRouter(prefix="/events/{event_id}/registrations", tags=["registrations"])


# ---------- GIVEN ----------
@router.get("", response_model=list[RegistrationOut])
def list_registrations(event_id: int, db: Session = Depends(get_db)):
    if db.get(Event, event_id) is None:
        raise HTTPException(status_code=404, detail="Event not found")
    query = select(Registration).where(Registration.event_id == event_id).order_by(Registration.id)
    return db.scalars(query).all()


# ---------- CP3 DONE ----------
@router.post("", response_model=RegistrationOut, status_code=status.HTTP_201_CREATED)
def register(event_id: int, payload: RegistrationIn, db: Session = Depends(get_db)):
    # 1. the event must exist
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    # 2. how many students are already registered?
    registered = db.scalar(select(func.count()).select_from(Registration)
                           .where(Registration.event_id == event_id))

    # 3. same student already registered? (upper/lower case ignored)
    already = db.scalar(select(Registration).where(
        Registration.event_id == event_id,
        func.lower(Registration.student_name) == payload.student_name.lower())) is not None

    # 4. the business rule lives in rules.py (a pure function, tested without HTTP nor database)
    problem = registration_problem(event.capacity, registered, already, event.date, date.today())
    if problem:
        raise HTTPException(status_code=409, detail=problem)     # valid request, but the data state blocks it

    # 5. create + return (201)
    registration = Registration(event_id=event_id, **payload.model_dump())
    db.add(registration)
    db.commit()
    db.refresh(registration)
    return registration
