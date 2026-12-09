"""Fake weather data, used when WEATHER_OFFLINE=1 (no internet at school, tests).

It returns exactly the same JSON structure as Open-Meteo, so the rest of the
code does not need to know whether the data is real or fake.
"""
from datetime import date, timedelta


def fake_open_meteo(days: int = 16) -> dict:
    today = date.today()
    times, temps, rain = [], [], []
    for i in range(days):
        d = today + timedelta(days=i)
        times.append(d.isoformat())
        temps.append(round(8 + (d.toordinal() % 7) * 1.5, 1))   # 8.0 ... 17.0 °C
        rain.append(round((d.toordinal() % 4) * 1.2, 1))       # 0.0 ... 3.6 mm
    return {
        "latitude": 49.61,
        "longitude": 6.13,
        "daily_units": {"time": "iso8601", "temperature_2m_max": "°C", "precipitation_sum": "mm"},
        "daily": {"time": times, "temperature_2m_max": temps, "precipitation_sum": rain},
    }
