import datetime as dt
import os

import requests
from fastapi import FastAPI, HTTPException

from .fake import fake_open_meteo

OPEN_METEO_URL = os.getenv("OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast")
LUXEMBOURG = {"latitude": 49.61, "longitude": 6.13}

app = FastAPI(title="LAM Events - weather service", version="1.0.0")


@app.get("/weather/health", tags=["health"])
def health():
    return {"status": "ok", "service": "weather", "offline": os.getenv("WEATHER_OFFLINE") == "1"}


def fetch_daily_forecast() -> dict:
    """Return the Open-Meteo JSON for the next 16 days in Luxembourg (Unit 01: requests)."""
    if os.getenv("WEATHER_OFFLINE") == "1":
        return fake_open_meteo()          # same JSON structure as Open-Meteo, without internet
    params = {
        **LUXEMBOURG,
        "daily": "temperature_2m_max,precipitation_sum",
        "timezone": "Europe/Luxembourg",
        "forecast_days": 16,
    }
    # TODO 1 (CP1) DONE: GET with a timeout (never wait forever), error status -> exception
    response = requests.get(OPEN_METEO_URL, params=params, timeout=3)
    response.raise_for_status()
    return response.json()


@app.get("/weather/forecast", tags=["weather"])
def forecast(date: dt.date):              # FastAPI checks the format: "next-friday" -> 422
    # TODO 2 DONE: Open-Meteo unreachable / error status -> 503 (the provider is down, not us)
    try:
        data = fetch_daily_forecast()
    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Weather provider unavailable")

    # TODO 3 DONE: find the position of the requested day in the 3 parallel lists
    daily = data["daily"]
    day = date.isoformat()
    if day not in daily["time"]:
        raise HTTPException(status_code=404, detail="No forecast for this date (only the next 16 days)")
    i = daily["time"].index(day)

    # TODO 4 DONE: the 4 keys of the answer
    temp_max = daily["temperature_2m_max"][i]
    rain_mm = daily["precipitation_sum"][i]
    return {
        "date": day,
        "temp_max_c": temp_max,
        "rain_mm": rain_mm,
        "outdoor_ok": temp_max >= 5 and rain_mm < 2,
    }
