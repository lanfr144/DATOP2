"""Exercice 3 B (Python) : provoquer les codes avec requests, et comprendre les redirections.

   python scripts/ex3_requests.py                      # serveur local status_lab (http://localhost:8090)
   python scripts/ex3_requests.py https://httpbin.org  # le vrai httpbin
(pip install requests)
"""
import sys

import requests

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8090"
T = 10  # secondes : toujours un timeout sur un appel réseau

try:
    requests.get(f"{BASE}/get", timeout=5)
except requests.RequestException as e:      # pas de réponse HTTP du tout = erreur RÉSEAU, pas un code de statut
    sys.exit(f"Le serveur {BASE} ne répond pas ({type(e).__name__}). Lance : bash status_lab/scripts/start.sh")

print(f"== B. boucle sur /status/<code> ({BASE}) ==")
for code in [200, 201, 204, 301, 404, 418, 429, 500, 503]:
    r = requests.get(f"{BASE}/status/{code}", timeout=T)
    print(code, "->", r.status_code, r.reason, "ok" if r.ok else "ERROR")

print("\n== Pourquoi la boucle affiche 200 pour 301 ? ==")
r = requests.get(f"{BASE}/status/301", timeout=T)
print("r.status_code        :", r.status_code, "(le code de la DERNIÈRE réponse)")
print("r.history            :", r.history, "(les réponses intermédiaires : la 301 y est)")
print("r.history[0].headers['Location'] :", r.history[0].headers.get("Location"))
print("-> requests suit les redirections tout seul : il est allé sur Location et a reçu 200.")

print("\n== Avec allow_redirects=False ==")
r = requests.get(f"{BASE}/status/301", allow_redirects=False, timeout=T)
print("r.status_code        :", r.status_code, "| Location =", r.headers.get("Location"), "| history =", r.history)
print("-> on voit enfin la 301 elle-même ; indispensable pour DÉBOGUER une redirection.")

print("\n== Bonnes habitudes ==")
r = requests.get(f"{BASE}/status/404", timeout=T)
print("r.ok =", r.ok, "| tester le code AVANT r.json() : un corps d'erreur n'a pas la forme des données attendues")
try:
    r.raise_for_status()
except requests.HTTPError as e:
    print("raise_for_status() lève :", type(e).__name__, "-", e)
