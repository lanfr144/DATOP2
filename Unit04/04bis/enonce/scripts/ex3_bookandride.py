"""Exercice 3, plan B « pas d'internet » : provoquer les codes avec l'API Book&Ride elle-même.

   python scripts/ex3_bookandride.py http://localhost:8080      # l'API de l'Unit 07 / du paquet (ou Unit 03)
Chaque cas est prédit PUIS vérifié ; la dernière étape (couper la base) est manuelle : voir l'affichage.
"""
import sys

import requests

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8080"
T = 10
ok_all = True


def check(label, expected, resp):
    global ok_all
    good = resp.status_code == expected
    ok_all &= good
    allow = " | Allow: " + resp.headers["Allow"] if "Allow" in resp.headers else ""
    print(f"{'OK  ' if good else 'FAIL'} {label:<50} attendu {expected}, obtenu {resp.status_code}{allow}")


check("GET /books/999999 (id inconnu)", 404, requests.get(f"{BASE}/books/999999", timeout=T))
check("DELETE /health (la route n'accepte que GET)", 405, requests.delete(f"{BASE}/health", timeout=T))
check("POST /books avec un JSON invalide (price='abc')", 422, requests.post(f"{BASE}/books", json={"title": "", "author": "x", "price": "abc"}, timeout=T))
check("GET /health (base joignable)", 200, requests.get(f"{BASE}/health", timeout=T))
print("\nDernière étape, à la main : docker compose stop db  puis  curl -i", BASE + "/health   -> 503 (la base est injoignable)")
print("Puis : docker compose start db")
sys.exit(0 if ok_all else 1)
