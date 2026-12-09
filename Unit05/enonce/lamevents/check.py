"""LAM Events - automatic checker for the Unit 05 project.

Run it from the project folder while your containers are running:

    python check.py          # check every checkpoint
    python check.py 2        # check only checkpoint 2

It only uses the Python standard library: nothing to install.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta

EVENTS = os.getenv("EVENTS_URL", "http://localhost:8080")
WEATHER = os.getenv("WEATHER_URL", "http://localhost:8081")
GATEWAY = os.getenv("GATEWAY_URL", "http://localhost:8000")
API_KEY = os.getenv("API_KEY", "student-key-2026")

SOON = (date.today() + timedelta(days=2)).isoformat()
results = {"pass": 0, "fail": 0}


def call(method, url, body=None, headers=None):
    """Send one HTTP request. Returns (status code, parsed JSON or text). Status 0 = no answer."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            raw = r.read().decode() or "null"
            status = r.status
    except urllib.error.HTTPError as e:
        raw, status = e.read().decode() or "null", e.code
    except Exception as e:                      # connection refused, timeout...
        return 0, str(e)
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, raw


def check(label, ok, hint=""):
    if ok:
        results["pass"] += 1
        print(f"   PASS  {label}")
    else:
        results["fail"] += 1
        print(f"   FAIL  {label}")
        if hint:
            print(f"         -> {hint}")


def expect(label, method, url, status, body=None, headers=None, hint=""):
    code, data = call(method, url, body, headers)
    if code == 0:
        hint = "no answer: is the container running? (docker compose ps)" + (f"\n         -> {hint}" if hint else "")
    elif code != status:
        short = data if len(str(data)) < 160 else str(data)[:160] + "..."
        hint = f"got {code}: {short}" + (f"\n         -> {hint}" if hint else "")
    check(f"{label}  [{method} {url.split('//')[1]} -> {status}]", code == status, hint)
    return code, data


def new_event(base, headers=None, **extra):
    body = {"title": "Check event", "date": SOON, "location": "LAM hall", "capacity": 2} | extra
    code, data = call("POST", f"{base}/events", body, headers)
    return data.get("id") if code == 201 and isinstance(data, dict) else None


# ----------------------------------------------------------------------------------------
def cp0():
    print("\nCheckpoint 0 - the containers run")
    code, data = expect("events-api health", "GET", f"{EVENTS}/health", 200)
    check("events-api is connected to PostgreSQL", isinstance(data, dict) and data.get("status") == "ok",
          "look at: docker compose logs events-api")
    expect("weather health", "GET", f"{WEATHER}/weather/health", 200)


def cp1():
    print("\nCheckpoint 1 - weather service (Units 01 + 02)")
    code, data = expect("forecast in 2 days", "GET", f"{WEATHER}/weather/forecast?date={SOON}", 200)
    if code == 503:
        print("         -> 503: Open-Meteo is not reachable. Set WEATHER_OFFLINE=1 in .env, "
              "then: docker compose up -d")
    keys = {"date", "temp_max_c", "rain_mm", "outdoor_ok"}
    check("answer has date, temp_max_c, rain_mm, outdoor_ok",
          isinstance(data, dict) and keys <= set(data), f"got: {data}")
    expect("date too far away", "GET", f"{WEATHER}/weather/forecast?date=2099-01-01", 404)
    expect("invalid date", "GET", f"{WEATHER}/weather/forecast?date=next-friday", 422)


def cp2():
    print("\nCheckpoint 2 - events CRUD (Units 02 + 03)")
    code, data = expect("create an event", "POST", f"{EVENTS}/events", 201,
                        {"title": "Open day", "date": SOON, "location": "LAM hall", "capacity": 40})
    event_id = data.get("id") if isinstance(data, dict) else None
    check("the new event has an id", event_id is not None, "return the created event (with its id)")
    expect("capacity 0 is refused", "POST", f"{EVENTS}/events", 422,
           {"title": "Open day", "date": SOON, "location": "LAM hall", "capacity": 0},
           hint="add Field(ge=1, le=500) to capacity in EventIn")
    expect("title of 2 characters is refused", "POST", f"{EVENTS}/events", 422,
           {"title": "OD", "date": SOON, "location": "LAM hall", "capacity": 10},
           hint="add Field(min_length=3, max_length=100) to title in EventIn")
    expect("list upcoming events", "GET", f"{EVENTS}/events?upcoming=true", 200)
    if event_id:
        expect("read the event", "GET", f"{EVENTS}/events/{event_id}", 200)
        code, data = expect("update the capacity", "PUT", f"{EVENTS}/events/{event_id}", 200, {"capacity": 50})
        check("capacity is now 50", isinstance(data, dict) and data.get("capacity") == 50, f"got: {data}")
        expect("delete the event", "DELETE", f"{EVENTS}/events/{event_id}", 204)
        expect("deleted event is gone", "GET", f"{EVENTS}/events/{event_id}", 404)
    expect("update an unknown event", "PUT", f"{EVENTS}/events/999999", 404, {"capacity": 5})
    expect("delete an unknown event", "DELETE", f"{EVENTS}/events/999999", 404)


def cp3():
    print("\nCheckpoint 3 - registrations + business rules (Unit 03)")
    event_id = new_event(EVENTS)
    if event_id is None:
        check("create an event first", False, "POST /events must work (checkpoint 2)")
        return
    url = f"{EVENTS}/events/{event_id}/registrations"
    expect("register Ana", "POST", url, 201, {"student_name": "Ana", "class_name": "B2AI"})
    code, data = expect("register Ana twice", "POST", url, 409, {"student_name": "ana", "class_name": "B2AI"})
    expect("register Ben", "POST", url, 201, {"student_name": "Ben", "class_name": "B2AI"})
    code, data = expect("event full (capacity 2)", "POST", url, 409, {"student_name": "Cleo", "class_name": "B2AI"})
    check("message says the event is full", isinstance(data, dict) and data.get("detail") == "Event is full",
          f"got: {data}")
    code, data = expect("list the registrations", "GET", url, 200)
    check("exactly 2 registrations", isinstance(data, list) and len(data) == 2, f"got: {data}")
    expect("unknown event", "POST", f"{EVENTS}/events/999999/registrations", 404,
           {"student_name": "Ana", "class_name": "B2AI"})
    expect("class_name missing", "POST", url, 422, {"student_name": "Dan"})


def cp4():
    print("\nCheckpoint 4 - events-api calls the weather service (Units 03 + 04)")
    outdoor = new_event(EVENTS, outdoor=True, title="Sports day")
    indoor = new_event(EVENTS, outdoor=False, title="Chess club")
    if outdoor is None:
        check("create an event first", False, "POST /events must work (checkpoint 2)")
        return
    code, data = expect("read an outdoor event", "GET", f"{EVENTS}/events/{outdoor}", 200)
    weather = data.get("weather") if isinstance(data, dict) else None
    check("outdoor event has a weather forecast", isinstance(weather, dict) and "outdoor_ok" in weather,
          "call get_forecast() in get_event() and check WEATHER_URL in .env "
          f"(got weather = {weather})")
    code, data = expect("read an indoor event", "GET", f"{EVENTS}/events/{indoor}", 200)
    check("indoor event has weather = null", isinstance(data, dict) and data.get("weather") is None,
          f"got: {data}")


def cp5():
    print("\nCheckpoint 5 - API gateway (Unit 04)")
    key = {"X-API-Key": API_KEY}
    expect("gateway health", "GET", f"{GATEWAY}/health", 200,
           hint="uncomment the gateway in docker-compose.yml, docker compose up -d, then docker compose logs gateway")
    expect("read events through the gateway (public)", "GET", f"{GATEWAY}/events", 200)
    expect("create without API key", "POST", f"{GATEWAY}/events", 401,
           {"title": "No key", "date": SOON, "location": "LAM", "capacity": 5})
    expect("create with a wrong API key", "POST", f"{GATEWAY}/events", 401,
           {"title": "Bad key", "date": SOON, "location": "LAM", "capacity": 5}, {"X-API-Key": "hacker"})
    expect("create with the API key", "POST", f"{GATEWAY}/events", 201,
           {"title": "With key", "date": SOON, "location": "LAM", "capacity": 5}, key)
    expect("weather through the gateway", "GET", f"{GATEWAY}/weather/forecast?date={SOON}", 200)
    expect("unknown route", "GET", f"{GATEWAY}/admin", 404)
    # /health is answered by NGINX itself ("return"), before the rate limit: use a proxied route
    codes = [call("GET", f"{GATEWAY}/weather/health")[0] for _ in range(30)]
    check(f"rate limit: 30 fast requests -> some 429  ({codes.count(200)} x 200, {codes.count(429)} x 429)",
          429 in codes, "add limit_req to the server block (5r/s, burst 10)")


CHECKPOINTS = [cp0, cp1, cp2, cp3, cp4, cp5]

if __name__ == "__main__":
    chosen = [CHECKPOINTS[int(a)] for a in sys.argv[1:]] or CHECKPOINTS
    print("LAM Events - project checker")
    for cp in chosen:
        cp()
    total = results["pass"] + results["fail"]
    print(f"\nResult: {results['pass']}/{total} checks passed")
    sys.exit(0 if results["fail"] == 0 else 1)
