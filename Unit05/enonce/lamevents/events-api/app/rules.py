"""Business rules for registrations (Unit 03: keep the logic in a pure function, test it)."""
from datetime import date


def registration_problem(capacity: int, registered: int, already_registered: bool,
                         event_date: date, today: date) -> str | None:
    """Return why a registration is refused, or None if it is accepted.

    Rules, checked in this order:
      1. the event date is before today        -> "Event is over"
      2. the student is already registered     -> "Student already registered"
      3. there are no places left              -> "Event is full"
    Otherwise the registration is accepted   -> None
    """
    # The ORDER matters: an old event is "over" even if it is also full.
    if event_date < today:
        return "Event is over"
    if already_registered:
        return "Student already registered"
    if registered >= capacity:          # >= : with 30/30 the event is full; 29/30 still has one place
        return "Event is full"
    return None
