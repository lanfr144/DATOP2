from datetime import date, timedelta

import requests
from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_forecast_offline(monkeypatch):
    monkeypatch.setenv("WEATHER_OFFLINE", "1")
    day = (date.today() + timedelta(days=2)).isoformat()
    r = client.get("/weather/forecast", params={"date": day})
    assert r.status_code == 200
    body = r.json()
    assert body["date"] == day
    assert set(body) == {"date", "temp_max_c", "rain_mm", "outdoor_ok"}


def test_date_too_far_is_404(monkeypatch):
    monkeypatch.setenv("WEATHER_OFFLINE", "1")
    r = client.get("/weather/forecast", params={"date": "2099-01-01"})
    assert r.status_code == 404


def test_invalid_date_is_422():
    r = client.get("/weather/forecast", params={"date": "next-friday"})
    assert r.status_code == 422


def test_provider_down_is_503(monkeypatch):
    monkeypatch.setenv("WEATHER_OFFLINE", "0")

    def broken(*args, **kwargs):
        raise requests.ConnectionError("no network")

    monkeypatch.setattr(main.requests, "get", broken)
    r = client.get("/weather/forecast", params={"date": date.today().isoformat()})
    assert r.status_code == 503
