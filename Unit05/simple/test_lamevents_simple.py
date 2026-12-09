import datetime as dt

import pytest
from fastapi.testclient import TestClient

import lamevents_simple as m

KEY = {"X-API-Key": "demo-key"}
SOON = (dt.date.today() + dt.timedelta(days=3)).isoformat()


@pytest.fixture()
def client():
    m.events.clear(); m.registrations.clear()
    m.weather_is_down = False
    m.limiter = m.RateLimiter()                    # seau plein pour chaque test
    return TestClient(m.app)


def make_event(client, **extra):
    body = {"title": "Sports day", "date": SOON, "capacity": 2} | extra
    r = client.post("/events", json=body, headers=KEY)
    assert r.status_code == 201
    return r.json()["id"]


# --- la règle pure (aucun HTTP) ---------------------------------------------------------
TODAY = dt.date(2026, 11, 4)
NEXT = TODAY + dt.timedelta(days=7)

@pytest.mark.parametrize("args,expected", [
    ((30, 10, False, NEXT, TODAY), None),
    ((30, 29, False, NEXT, TODAY), None),                         # cas limite : il reste 1 place
    ((30, 30, False, NEXT, TODAY), "Event is full"),
    ((30, 10, True, NEXT, TODAY), "Student already registered"),
    ((30, 10, False, TODAY - dt.timedelta(days=1), TODAY), "Event is over"),
    ((30, 30, True, TODAY - dt.timedelta(days=1), TODAY), "Event is over"),   # l'ordre : « over » gagne
])
def test_rule(args, expected):
    assert m.registration_problem(*args) == expected


# --- 422 / 409 / 404 ---------------------------------------------------------------------
def test_validation_422(client):
    assert client.post("/events", json={"title": "ab", "date": SOON, "capacity": 5}, headers=KEY).status_code == 422
    assert client.post("/events", json={"title": "Party", "date": SOON, "capacity": 0}, headers=KEY).status_code == 422


def test_registration_409_and_404(client):
    eid = make_event(client)
    url = f"/events/{eid}/registrations"
    assert client.post(url, json={"student_name": "Ana"}, headers=KEY).status_code == 201
    assert client.post(url, json={"student_name": "ana"}, headers=KEY).json()["detail"] == "Student already registered"
    assert client.post(url, json={"student_name": "Ben"}, headers=KEY).status_code == 201
    assert client.post(url, json={"student_name": "Cleo"}, headers=KEY).json()["detail"] == "Event is full"
    assert client.post("/events/99/registrations", json={"student_name": "Ana"}, headers=KEY).status_code == 404


# --- la météo en panne : 200 et weather = null ----------------------------------------------
def test_weather_up_and_down(client):
    eid = make_event(client, outdoor=True)
    assert client.get(f"/events/{eid}").json()["weather"]["outdoor_ok"] is True
    m.weather_is_down = True
    r = client.get(f"/events/{eid}")
    assert r.status_code == 200 and r.json()["weather"] is None


def test_indoor_event_has_no_weather(client):
    eid = make_event(client, outdoor=False)
    assert client.get(f"/events/{eid}").json()["weather"] is None


# --- la passerelle : 401 et 429 ---------------------------------------------------------------
def test_gateway_401(client):
    body = {"title": "No key", "date": SOON, "capacity": 5}
    assert client.post("/events", json=body).status_code == 401
    assert client.post("/events", json=body, headers={"X-API-Key": "hacker"}).status_code == 401
    assert client.get("/events/1").status_code == 404           # lire est public : on arrive jusqu'à l'API


def test_gateway_429_then_recovers():
    fake_time = [0.0]
    lim = m.RateLimiter(rate=5, burst=10, clock=lambda: fake_time[0])
    results = [lim.allow() for _ in range(30)]
    assert results.count(True) == 11 and results.count(False) == 19   # 1 + burst accepté, le reste refusé
    fake_time[0] += 1.0                                                # 1 s plus tard : 5 jetons rendus
    assert [lim.allow() for _ in range(6)].count(True) == 5


def test_gateway_429_over_http(client):
    codes = [client.get("/events/1").status_code for _ in range(30)]
    assert 429 in codes and client.get("/health").status_code == 200   # /health n'est jamais limité
