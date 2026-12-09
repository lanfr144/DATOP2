"""LAM Events - version SIMPLE (Unit 05) : les 4 idées du projet dans UN fichier, sans base ni Docker obligatoire.

  client -> [1 passerelle: clé API + limite de débit] -> [2 API événements: validation + règle métier] -> [3 météo avec repli]

Ce que chaque morceau enseigne (voir la version complète dans ../enonce/lamevents) :
  1. passerelle     -> 401 (écriture sans clé), 429 (trop de requêtes)       (Unit 04, NGINX)
  2. validation     -> 422 si le corps est invalide (Pydantic Field)           (Unit 02)
  3. règle métier   -> 409 si complet / déjà inscrit / terminé (fonction pure)  (Unit 03)
  4. météo          -> si le service météo est en panne : 200 + weather=null    (Unit 01 + 03)
Les données sont gardées en mémoire (listes Python) : elles disparaissent à l'arrêt.
"""
import datetime as dt
import time

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

API_KEYS = {"demo-key": "student"}                 # clé de DÉMONSTRATION publique (pas un secret)
events: dict[int, dict] = {}
registrations: list[dict] = []
weather_is_down = False                            # interrupteur : simule « docker compose stop weather »


# ---------- 1. passerelle : clé API + limite de débit ---------------------------------
class RateLimiter:
    """Seau à jetons : `rate` requêtes/seconde + `burst` en réserve (comme limit_req rate=5r/s burst=10)."""
    def __init__(self, rate=5.0, burst=10, clock=time.monotonic):
        self.rate, self.capacity, self.clock = rate, burst + 1, clock
        self.tokens, self.last = float(self.capacity), clock()

    def allow(self) -> bool:
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


limiter = RateLimiter()
app = FastAPI(title="LAM Events - simple")


@app.middleware("http")
async def gateway(request: Request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    if not limiter.allow():
        return JSONResponse({"detail": "Too many requests"}, status_code=429)
    is_write = request.method not in ("GET", "HEAD", "OPTIONS")
    if is_write and request.headers.get("X-API-Key") not in API_KEYS:
        return JSONResponse({"detail": "API key required for POST, PUT and DELETE"}, status_code=401)
    return await call_next(request)


@app.get("/health")
def health():
    return {"status": "ok"}


# ---------- 2. validation (422) -------------------------------------------------------
class EventIn(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    date: dt.date
    outdoor: bool = False
    capacity: int = Field(ge=1, le=500)


class RegistrationIn(BaseModel):
    student_name: str = Field(min_length=2, max_length=80)


# ---------- 3. règle métier : une fonction PURE, donc testable sans HTTP (409) ----------
def registration_problem(capacity, registered, already_registered, event_date, today):
    """Pourquoi l'inscription est refusée, ou None. L'ORDRE compte."""
    if event_date < today:
        return "Event is over"
    if already_registered:
        return "Student already registered"
    if registered >= capacity:
        return "Event is full"
    return None


# ---------- 4. météo avec repli : panne -> None, jamais d'erreur 500 --------------------
def get_forecast(day: dt.date):
    try:
        if weather_is_down:
            raise ConnectionError("weather service is stopped")     # un vrai appel httpx lèverait httpx.HTTPError
        return {"date": day.isoformat(), "temp_max_c": 12.0, "rain_mm": 0.4, "outdoor_ok": True}
    except ConnectionError:
        return None


# ---------- les routes --------------------------------------------------------------------
@app.post("/events", status_code=201)
def create_event(payload: EventIn):
    event = {"id": len(events) + 1, **payload.model_dump(mode="json")}
    events[event["id"]] = event
    return event


@app.get("/events/{event_id}")
def read_event(event_id: int):
    event = events.get(event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    weather = get_forecast(dt.date.fromisoformat(event["date"])) if event["outdoor"] else None
    return {**event, "weather": weather}


@app.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int):
    if events.pop(event_id, None) is None:
        raise HTTPException(404, "Event not found")
    registrations[:] = [r for r in registrations if r["event_id"] != event_id]
    return Response(status_code=204)


@app.post("/events/{event_id}/registrations", status_code=201)
def register(event_id: int, payload: RegistrationIn):
    event = events.get(event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    mine = [r for r in registrations if r["event_id"] == event_id]
    already = any(r["student_name"].lower() == payload.student_name.lower() for r in mine)
    problem = registration_problem(event["capacity"], len(mine), already,
                                   dt.date.fromisoformat(event["date"]), dt.date.today())
    if problem:
        raise HTTPException(409, problem)
    entry = {"event_id": event_id, "student_name": payload.student_name}
    registrations.append(entry)
    return entry
