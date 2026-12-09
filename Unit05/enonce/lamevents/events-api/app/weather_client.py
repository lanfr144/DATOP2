"""Call the weather microservice (Unit 03: 'the same call, two architectures')."""
import os
from datetime import date

import httpx

WEATHER_URL = os.getenv("WEATHER_URL", "http://weather:8080")


def get_forecast(day: date) -> dict | None:
    """Return the forecast, or None if the weather service is down, slow or has no data."""
    try:
        r = httpx.get(f"{WEATHER_URL}/weather/forecast", params={"date": day.isoformat()}, timeout=2.0)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError:
        # service down, too slow (timeout 2 s), 404 (date too far) or 503: the event is still returned, without weather
        return None
