import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"        # set BEFORE importing the app
os.environ["WEATHER_URL"] = "http://127.0.0.1:9"          # nothing listens there: weather is "down"

from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app

Base.metadata.drop_all(bind=engine)
SOON = (date.today() + timedelta(days=3)).isoformat()


def new_event(client, **extra):
    body = {"title": "Sports day", "date": SOON, "location": "LAM gym", "capacity": 2} | extra
    r = client.post("/events", json=body)
    assert r.status_code == 201
    return r.json()["id"]


def test_events_crud():
    with TestClient(app) as client:
        event_id = new_event(client)
        assert client.get(f"/events/{event_id}").status_code == 200
        assert client.put(f"/events/{event_id}", json={"capacity": 50}).json()["capacity"] == 50
        assert client.delete(f"/events/{event_id}").status_code == 204
        assert client.get(f"/events/{event_id}").status_code == 404


def test_validation():
    with TestClient(app) as client:
        r = client.post("/events", json={"title": "Party", "date": SOON, "location": "Hall", "capacity": 0})
        assert r.status_code == 422


def test_registrations():
    with TestClient(app) as client:
        event_id = new_event(client)
        url = f"/events/{event_id}/registrations"
        assert client.post(url, json={"student_name": "Ana", "class_name": "B2AI"}).status_code == 201
        assert client.post(url, json={"student_name": "ana", "class_name": "B2AI"}).status_code == 409
        assert client.post(url, json={"student_name": "Ben", "class_name": "B2AI"}).status_code == 201
        full = client.post(url, json={"student_name": "Cleo", "class_name": "B2AI"})
        assert full.status_code == 409 and full.json()["detail"] == "Event is full"
        assert len(client.get(url).json()) == 2
        assert client.post("/events/9999/registrations",
                           json={"student_name": "Ana", "class_name": "B2AI"}).status_code == 404


def test_weather_down_still_returns_event():
    with TestClient(app) as client:
        event_id = new_event(client, outdoor=True)
        r = client.get(f"/events/{event_id}")
        assert r.status_code == 200
        assert r.json()["weather"] is None          # graceful degradation
