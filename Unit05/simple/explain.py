"""Démo expliquée à l'écran : python explain.py  (aucun serveur : on appelle l'API avec TestClient)."""
import datetime as dt

from fastapi.testclient import TestClient

import lamevents_simple as m

c = TestClient(m.app)
KEY = {"X-API-Key": "demo-key"}
SOON = (dt.date.today() + dt.timedelta(days=3)).isoformat()


def show(title, why, r):
    print(f"\n### {title}\n    {why}\n    -> {r.status_code}  {r.text[:110] if r.text else '(pas de corps)'}")


print("LAM Events simple : la passerelle, la validation, la règle métier et la météo en 9 appels")
show("1. Écrire SANS clé", "La passerelle refuse avant même de regarder le corps.",
     c.post("/events", json={"title": "Open day", "date": SOON, "capacity": 2, "outdoor": True}))
show("2. Écrire AVEC la clé", "Clé connue : la requête arrive jusqu'à l'API.",
     c.post("/events", json={"title": "Open day", "date": SOON, "capacity": 2, "outdoor": True}, headers=KEY))
show("3. capacity = 0", "La validation Pydantic (Field ge=1) refuse : 422, la requête est mal formée.",
     c.post("/events", json={"title": "Bad", "date": SOON, "capacity": 0}, headers=KEY))
url = "/events/1/registrations"
show("4. Inscrire Ana", "Règle OK -> 201.", c.post(url, json={"student_name": "Ana"}, headers=KEY))
show("5. Inscrire « ana »", "Même nom, casse ignorée -> 409 (la requête est valide, c'est l'état des données qui bloque).",
     c.post(url, json={"student_name": "ana"}, headers=KEY))
c.post(url, json={"student_name": "Ben"}, headers=KEY)
show("6. Inscrire Cleo (capacité 2)", "2 inscrits sur 2 -> « Event is full » (409).", c.post(url, json={"student_name": "Cleo"}, headers=KEY))
show("7. Lire l'événement extérieur", "Le service météo répond : weather est rempli.", c.get("/events/1"))
m.weather_is_down = True
show("8. Météo ARRÊTÉE puis relire", "Dégradation gracieuse : toujours 200, weather = null (un 500 serait pire).", c.get("/events/1"))
m.weather_is_down = False
m.limiter = m.RateLimiter()          # seau plein pour la démonstration
codes = [c.get("/events/1").status_code for _ in range(30)]
print(f"\n### 9. 30 lectures d'affilée\n    5 req/s + burst 10 : {codes.count(200)} x 200 (1 + burst de 10) puis {codes.count(429)} x 429 (Too Many Requests).")
