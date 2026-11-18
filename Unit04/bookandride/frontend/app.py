"""
Book&Ride - web interface (Streamlit).

The frontend is a CLIENT of the API: every request goes through the gateway (GATEWAY_URL),
exactly like curl. It never talks to the services or the databases directly, so the gateway
rules still apply (API keys, rate limiting, routing).
Run in Docker: docker compose up -d --build  ->  http://localhost:${FRONTEND_PORT} (8501)
"""
import json
import math
import os
import re
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import requests
import streamlit as st

GATEWAY = os.getenv("GATEWAY_URL", "http://localhost:8000").rstrip("/")
# the address of the gateway as seen by the BROWSER (photo previews in the database view)
PUBLIC_GATEWAY = os.getenv("PUBLIC_GATEWAY_URL", "http://localhost:8000").rstrip("/")
TZ = ZoneInfo(os.getenv("TZ_DISPLAY", "Europe/Luxembourg"))
MAX_PHOTO_MB = int(os.getenv("MAX_PHOTO_MB", "5"))
# lab only: the interface can act as user 1 / user 2 with the keys of .env
USERS = {"Utilisateur 1": os.getenv("API_KEY_USER1", ""), "Utilisateur 2": os.getenv("API_KEY_USER2", "")}
PHOTO_TYPES = ["jpg", "jpeg", "png", "webp"]
MIME = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
BIKE_ID = re.compile(r"^BIKE-\d{2,}$")
# What every status code means for a user of Book&Ride: (name, explanation, what to do)
STATUS_HELP = {
    400: ("Bad Request", "La requête est mal formée ou incomplète.",
          "Vérifie le fichier ou les valeurs envoyées (voir la réponse ci-dessous)."),
    401: ("Unauthorized", "Le gateway a refusé la requête : clé API absente ou inconnue.",
          "Choisis « Utilisateur 1 / 2 » dans la barre latérale, ou vérifie API_KEY_USER1/2 dans le .env."),
    403: ("Forbidden", "Action interdite (par exemple écrire dans /photos/, qui est en lecture seule).",
          "Utilise la route prévue par l'API."),
    404: ("Not Found", "La ressource ou la route demandée n'existe pas.",
          "Voir « Qui a répondu » : route inconnue du gateway, route inconnue du service, ou élément supprimé."),
    405: ("Method Not Allowed", "Cette URL existe, mais pas avec cette méthode HTTP.",
          "Vérifie la méthode (GET, POST, PUT, DELETE)."),
    409: ("Conflict", "L'action contredit l'état actuel (vélo déjà loué, location déjà terminée…).",
          "Actualise la page et réessaie."),
    413: ("Payload Too Large", "Le fichier envoyé dépasse la taille autorisée.",
          f"Envoie une photo ou un fichier de moins de {MAX_PHOTO_MB} Mo."),
    415: ("Unsupported Media Type", "Le fichier n'est pas une vraie image JPEG, PNG ou WebP.",
          "Choisis une autre image : le contenu est vérifié, pas seulement l'extension."),
    422: ("Unprocessable Content", "Les données ne respectent pas le format attendu par l'API.",
          "Corrige les champs listés dans la réponse."),
    429: ("Too Many Requests", "Le gateway limite le débit (10 requêtes/s, rafale de 20).",
          "Attends une seconde et réessaie (en-tête Retry-After)."),
    500: ("Internal Server Error", "Le service a planté pendant la requête (erreur non gérée).",
          "Regarde les logs : docker compose logs api rentals"),
    502: ("Bad Gateway", "Le gateway n'arrive pas à joindre le service (conteneur arrêté ?).",
          "docker compose ps, puis docker compose up -d"),
    503: ("Service Unavailable", "Le service fonctionne mais sa base de données ne répond pas.",
          "docker compose ps : db et rentals-db doivent être (healthy)."),
    504: ("Gateway Timeout", "Le service n'a pas répondu à temps.", "Réessaie ; sinon regarde les logs."),
}
GATEWAY_ERRORS = {"Unknown route", "Missing or invalid API key", "Too many requests, retry later",
                  "Upstream service unavailable", "Upstream service timeout"}
HTTP = requests.Session()
HTTP.trust_env = False     # never send calls to the gateway through a school / company proxy

st.set_page_config(page_title="Book&Ride", page_icon="🚲", layout="wide")
st.markdown("""
<style>
.ph {height: 190px; border-radius: 12px; background: rgba(128,128,128,.12);
     display: flex; align-items: center; justify-content: center; font-size: 64px; margin-bottom: .5rem;}
[data-testid="stImage"] img {border-radius: 12px; max-height: 240px; object-fit: cover;}
</style>""", unsafe_allow_html=True)


# ---------------------------------------------------------------- errors
@st.cache_resource
def error_store() -> OrderedDict:
    """Errors kept in the server's memory, so that a link (?error=<id>) can show all their details."""
    return OrderedDict()


def mask(headers: dict) -> dict:
    return {k: ("••••" + v[-3:] if k.lower() == "x-api-key" and v else v) for k, v in headers.items()}


def who_answered(code: int | None, body_json, detail) -> str:
    if code is None:
        return "Personne : la connexion au gateway a échoué (aucune réponse HTTP)."
    if body_json is None:
        return ("Pas l'API Book&Ride : la réponse n'est pas du JSON. Un proxy ou un autre programme "
                "a répondu à la place du gateway (mauvaise URL, proxy d'école/entreprise, port déjà pris ?).")
    if isinstance(detail, str) and (detail in GATEWAY_ERRORS or detail.startswith("Photo too large")):
        return "Le gateway NGINX lui-même (la requête n'a pas atteint les services)."
    if detail == "Not Found":
        return "Un service FastAPI : il ne connaît pas cette route (service pas à jour ? docker compose up -d --build)."
    return "Le service FastAPI (books ou rentals), à travers le gateway."


def record_error(method, url, req_headers, req_info, response=None, exc=None) -> str:
    """Store the full details of a failed request; return the markdown message with a link to them."""
    code = response.status_code if response is not None else None
    body_json, detail, text = None, None, ""
    if response is not None:
        text = response.text[:10000]
        try:
            body_json = response.json()
            detail = body_json.get("detail") if isinstance(body_json, dict) else None
        except ValueError:
            pass
    name, explain, todo = STATUS_HELP.get(code, (response.reason if response is not None else "Connexion impossible",
                                                 f"Impossible de joindre {GATEWAY}." if code is None else "",
                                                 "Vérifie que les conteneurs tournent : docker compose ps"))
    if isinstance(detail, list):              # FastAPI validation errors -> readable summary
        summary = " ; ".join(f"{'.'.join(str(x) for x in e.get('loc', [])[1:])} : {e.get('msg')}" for e in detail)
    else:
        summary = detail if isinstance(detail, str) else explain
    eid = uuid.uuid4().hex[:10]
    store = error_store()
    store[eid] = {
        "when": datetime.now(TZ).strftime("%d/%m/%Y %H:%M:%S"), "method": method, "url": url,
        "code": code, "name": name, "explain": explain, "todo": todo, "summary": summary,
        "who": who_answered(code, body_json, detail), "detail": detail,
        "request_headers": mask(req_headers), "request": req_info,
        "response_headers": dict(response.headers) if response is not None else {},
        "body": json.dumps(body_json, ensure_ascii=False, indent=2) if body_json is not None else text,
        "elapsed_ms": round(response.elapsed.total_seconds() * 1000) if response is not None else None,
        "exception": repr(exc) if exc else None,
    }
    while len(store) > 200:
        store.popitem(last=False)
    title = f"Erreur {code} · {name}" if code else "Gateway injoignable"
    return f"**{title}** — {summary}  \n[🔎 Voir le détail de l'erreur](?error={eid})"


def show_error_page(eid: str):
    e = error_store().get(eid)
    st.markdown("[← Retour à Book&Ride](/)")
    if e is None:
        st.warning("Cette erreur n'est plus en mémoire (l'interface a redémarré). Refais l'action pour la revoir.")
        return
    st.title(f"🔎 Erreur {e['code'] or ''} · {e['name']}")
    st.error(e["summary"] or e["explain"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Code HTTP", e["code"] or "—")
    c2.metric("Durée", f"{e['elapsed_ms']} ms" if e["elapsed_ms"] is not None else "—")
    c3.metric("Quand", e["when"])
    st.subheader("Ce que ça veut dire")
    st.write(e["explain"])
    st.markdown(f"**Qui a répondu :** {e['who']}")
    st.markdown(f"**Que faire :** {e['todo']}")
    st.subheader("Requête envoyée")
    st.code(f"{e['method']} {e['url']}", language="http")
    st.json({"headers": e["request_headers"], **e["request"]})
    st.subheader("Réponse reçue")
    if e["exception"]:
        st.code(e["exception"])
    st.markdown("**En-têtes**")
    st.json(e["response_headers"])
    st.markdown("**Corps**")
    st.code(e["body"] or "(vide)", language="json" if e["body"].lstrip().startswith(("{", "[")) else "html")
    with st.expander("Tous les codes HTTP de Book&Ride"):
        st.table([{"Code": c, "Nom": n, "Signification": x, "Que faire": t}
                  for c, (n, x, t) in STATUS_HELP.items()])


# ---------------------------------------------------------------- API helpers
def call(method: str, path: str, key: str | None = None, raw: bool = False, **kwargs):
    """One request through the gateway. Returns (data, None) or (None, error message with a detail link).
    raw=True returns the response itself (file downloads)."""
    headers = {"X-API-Key": key} if key else {}
    url = GATEWAY + path
    req_info = {"params": kwargs.get("params"), "json": kwargs.get("json"),
                "files": {k: f"{v[0]} ({len(v[1])} octets, {v[2]})" for k, v in kwargs.get("files", {}).items()}}
    try:
        r = HTTP.request(method, url, headers=headers, timeout=15, **kwargs)
    except requests.RequestException as exc:
        return None, record_error(method, url, headers, req_info, exc=exc)
    if r.ok:
        return (r if raw else (r.json() if r.content else None)), None
    return None, record_error(method, url, headers, req_info, response=r)


@st.cache_data(ttl=5, show_spinner=False)
def list_books(search: str):
    data, err = call("GET", "/books", params={"search": search} if search else None)
    return data or [], err


@st.cache_data(ttl=15, show_spinner=False)
def is_up(path: str) -> bool:
    return call("GET", path)[1] is None


@st.cache_data(show_spinner=False, max_entries=300)
def photo_bytes(url: str) -> bytes:
    # every upload gets a NEW file name (ADR-003), so a photo can be cached forever
    r = HTTP.get(GATEWAY + url, timeout=10)
    r.raise_for_status()               # an exception is not cached: a failed load is retried
    return r.content


def show_photo(url: str | None, placeholder: str):
    try:
        if url and url.startswith(("http://", "https://")):
            st.image(url)              # external link: the browser loads it
            return
        if url:
            st.image(photo_bytes(url)) # our file server, through the gateway
            return
    except Exception:
        pass
    st.markdown(f"<div class='ph'>{placeholder}</div>", unsafe_allow_html=True)


def flash(kind: str, msg: str):
    st.session_state.setdefault("flash", []).append((kind, msg))


def done(ok_msg: str, err: str | None):
    """Show the result on the next run, refresh the cached data and reload the page."""
    if err:
        flash("error", err)
    elif ok_msg:
        flash("success", ok_msg)
    list_books.clear()
    st.rerun()


def to_local(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(TZ)


def estimate(minutes: int) -> float:
    """Same rule as the rentals service: 0.25 EUR per started minute, max 12 EUR per day."""
    days, rest = divmod(minutes, 24 * 60)
    return round(days * 12 + min(rest * 0.25, 12), 2)


def rows_of(items: list, n: int):
    for i in range(0, len(items), n):
        yield items[i:i + n]


def prepare_download(slot: str, path: str, params: dict, key: str | None = None):
    """Ask the API for an export file and keep it for the download button."""
    params = {k: v for k, v in params.items() if v not in (None, "", 0) or k == "format"}
    response, err = call("GET", path, key=key, raw=True, params=params)
    if err:
        st.error(err)
        return
    match = re.search(r'filename="([^"]+)"', response.headers.get("content-disposition", ""))
    st.session_state[slot] = (response.content, match.group(1) if match else f"export.{params['format']}",
                              response.headers.get("content-type", "application/octet-stream"))


def download_button(slot: str):
    if slot in st.session_state:
        data, name, mime = st.session_state[slot]
        st.download_button(f"💾 Télécharger {name} ({len(data) / 1024:.1f} Ko)", data=data, file_name=name,
                           mime=mime, use_container_width=True)


def start_rental(bike_id: str, key: str):
    data, err = call("POST", "/rentals/start", key=key, json={"bike_id": bike_id})
    done(f"🚲 {bike_id} est à toi ! Location n°{data['rental_id']} démarrée." if data else "", err)


# ---------------------------------------------------------------- error detail page (?error=<id>)
if st.query_params.get("error"):
    show_error_page(st.query_params["error"])
    st.stop()

# ---------------------------------------------------------------- sidebar: account + status
with st.sidebar:
    st.title("🚲📚 Book&Ride")
    st.caption("Librairie-café & location de vélos")
    choice = st.radio("Compte", [*USERS, "Autre clé…", "Visiteur (sans clé)"])
    if choice == "Autre clé…":
        key = st.text_input("Clé API", type="password") or None
    elif choice in USERS:
        key = USERS[choice] or None
        if not key:
            st.warning(f"Aucune clé configurée pour « {choice} » dans le .env.")
    else:
        key = None
    if key is None:
        st.info("Sans clé : consultation des livres uniquement. Les vélos, les locations "
                "et l'envoi de photos demandent une clé.")
    st.divider()
    st.subheader("État des services")
    for label, path in [("Gateway", "/health"), ("Livres", "/books/health"), ("Locations", "/rentals/health")]:
        st.write(("🟢 " if is_up(path) else "🔴 ") + label)
    if st.button("🔄 Actualiser", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.caption("Tarif : 0,25 € par minute entamée, plafonné à 12 € par jour.")
    st.caption(f"API : {GATEWAY}")

st.title("Book&Ride")
for kind, msg in st.session_state.pop("flash", []):
    getattr(st, kind)(msg)

tab_books, tab_bikes, tab_rentals, tab_db = st.tabs(
    ["📚 Livres", "🚲 Vélos", "🧾 Mes locations", "🗄️ Base de données"])

# ---------------------------------------------------------------- books
with tab_books:
    search = st.text_input("Rechercher", placeholder="🔍 Titre ou auteur…", label_visibility="collapsed")
    books, err = list_books(search.strip())
    if err:
        st.error(err)

    with st.expander("➕ Ajouter un livre"):
        with st.form("add-book", clear_on_submit=True):
            c1, c2, c3 = st.columns([3, 3, 1])
            title = c1.text_input("Titre")
            author = c2.text_input("Auteur")
            stock = c3.number_input("Stock", min_value=0, value=1, step=1)
            cover = st.file_uploader("Couverture (JPEG, PNG ou WebP)", type=PHOTO_TYPES)
            link = st.text_input("… ou lien vers une image en ligne", placeholder="https://…")
            if st.form_submit_button("Ajouter le livre", type="primary"):
                if not title.strip() or not author.strip():
                    st.warning("Le titre et l'auteur sont obligatoires.")
                else:
                    payload = {"title": title.strip(), "author": author.strip(), "stock": int(stock)}
                    if link.strip():
                        payload["photo_url"] = link.strip()
                    book, err = call("POST", "/books", json=payload)
                    if book and cover:
                        if key:
                            _, err_photo = upload(f"/books/{book['id']}/photo", cover, key)
                            if err_photo:
                                flash("warning", f"Livre ajouté, mais pas la couverture : {err_photo}")
                        else:
                            flash("warning", "Livre ajouté. Pour la couverture, choisis un compte (clé API).")
                    done(f"« {title.strip()} » a été ajouté.", err)

    with st.expander("📦 Exporter / importer les livres (JSON ou XML)"):
        exp, imp = st.columns(2, gap="large")
        with exp:
            st.markdown("**Exporter** — seulement les livres qui correspondent aux restrictions")
            fmt = st.radio("Format", ["json", "xml"], horizontal=True, key="exp-fmt", format_func=str.upper)
            exp_search = st.text_input("Titre ou auteur contient", value=search.strip(), key="exp-search")
            exp_author = st.text_input("Auteur contient", key="exp-author")
            exp_min = st.number_input("Stock minimum", min_value=0, value=0, step=1, key="exp-min")
            if st.button("Préparer l'export", key="exp-go", use_container_width=True):
                prepare_download("books-export", "/books/export",
                                 {"format": fmt, "search": exp_search.strip(), "author": exp_author.strip(),
                                  "min_stock": int(exp_min)})
            download_button("books-export")
        with imp:
            st.markdown("**Importer** — un fichier exporté ici, ou écrit à la main")
            source = st.file_uploader("Fichier JSON ou XML", type=["json", "xml"], key="imp-file")
            mode = st.radio("Mode", ["merge", "replace"], horizontal=True, key="imp-mode",
                            format_func={"merge": "Fusionner", "replace": "Remplacer"}.get,
                            help="Fusionner : un livre de même titre + auteur est mis à jour, sinon créé. "
                                 "Remplacer : les livres qui correspondent aux restrictions sont d'abord supprimés.")
            imp_search = st.text_input("N'importer que les livres dont le titre ou l'auteur contient",
                                       key="imp-search")
            imp_min = st.number_input("… et dont le stock est au moins", min_value=0, value=0, step=1,
                                      key="imp-min")
            sure = mode == "replace" and st.checkbox(
                "Je confirme : les livres concernés seront supprimés avant l'import", key="imp-sure")
            if key is None:
                st.caption("🔑 L'import demande une clé API (choisis un compte).")
            if st.button("Importer", key="imp-go", type="primary", use_container_width=True,
                         disabled=source is None or key is None or (mode == "replace" and not sure)):
                kind = "application/xml" if source.name.lower().endswith(".xml") else "application/json"
                report, err = call("POST", "/books/import", key=key,
                                   params={"mode": mode, "confirm": str(bool(sure)).lower(),
                                           "search": imp_search.strip() or None, "min_stock": int(imp_min) or None},
                                   files={"file": (source.name, source.getvalue(), kind)})
                if report:
                    flash("success", f"Import terminé : {report['created']} créé(s), {report['updated']} mis à jour, "
                                     f"{report['deleted']} supprimé(s), {report['skipped']} hors restrictions "
                                     f"(sur {report['received']} reçus).")
                    for e in report["errors"][:10]:
                        flash("warning", f"Livre n°{e['index'] + 1} du fichier ignoré : {e['error']}")
                    for w in report["warnings"][:10]:
                        flash("info", f"Livre n°{w['index'] + 1} : {w['warning']}")
                done("", err)

    st.caption(f"{len(books)} livre(s)" + (f" pour « {search.strip()} »" if search.strip() else ""))
    if not books and not err:
        st.info("Aucun livre pour l'instant : ajoute le premier avec le formulaire ci-dessus.")
    for row in rows_of(books, 4):
        for col, b in zip(st.columns(4), row):
            with col, st.container(border=True):
                show_photo(b.get("photo_url"), "📖")
                st.markdown(f"**{b['title']}**  \n{b['author']}")
                st.caption(f"Stock : {b['stock']}" if b["stock"] else "Stock : 0 · en rupture")
                with st.popover("⚙️ Gérer", use_container_width=True):
                    with st.form(f"edit-{b['id']}"):
                        t = st.text_input("Titre", b["title"])
                        a = st.text_input("Auteur", b["author"])
                        s = st.number_input("Stock", min_value=0, value=int(b["stock"]), step=1)
                        if st.form_submit_button("💾 Enregistrer"):
                            _, err = call("PUT", f"/books/{b['id']}",
                                          json={"title": t, "author": a, "stock": int(s)})
                            done("Livre mis à jour.", err)
                    new = st.file_uploader("Nouvelle couverture", type=PHOTO_TYPES, key=f"up-{b['id']}")
                    if st.button("📤 Envoyer la couverture", key=f"send-{b['id']}",
                                 disabled=new is None or key is None, use_container_width=True):
                        _, err = upload(f"/books/{b['id']}/photo", new, key)
                        done("Couverture mise à jour.", err)
                    if b.get("photo_url") and st.button("🗑️ Retirer la couverture", key=f"rm-{b['id']}",
                                                        disabled=key is None, use_container_width=True):
                        _, err = call("DELETE", f"/books/{b['id']}/photo", key=key)
                        done("Couverture retirée.", err)
                    if key is None:
                        st.caption("🔑 Choisis un compte pour changer la couverture.")
                    st.divider()
                    sure = st.checkbox("Je confirme la suppression", key=f"sure-{b['id']}")
                    if st.button("❌ Supprimer le livre", key=f"del-{b['id']}", disabled=not sure,
                                 type="primary", use_container_width=True):
                        _, err = call("DELETE", f"/books/{b['id']}")
                        done(f"« {b['title']} » a été supprimé.", err)

# ---------------------------------------------------------------- bikes
with tab_bikes:
    if key is None:
        st.info("🔑 Choisis un compte dans la barre latérale pour voir et louer les vélos.")
    else:
        bikes, err = call("GET", "/rentals/bikes", key=key)
        bikes = bikes or []
        if err:
            st.error(err)
        free = [b for b in bikes if not b["rented"]]
        m1, m2, m3 = st.columns(3)
        m1.metric("Vélos", len(bikes))
        m2.metric("Disponibles", len(free))
        m3.metric("En location", len(bikes) - len(free))

        c1, c2 = st.columns(2)
        with c1.expander("➕ Ajouter un vélo / changer sa photo"):
            with st.form("bike-photo", clear_on_submit=True):
                bid = st.text_input("Numéro du vélo", placeholder="BIKE-01")
                pic = st.file_uploader("Photo", type=PHOTO_TYPES)
                if st.form_submit_button("Enregistrer", type="primary"):
                    bid = bid.strip().upper()
                    if not BIKE_ID.match(bid):
                        st.warning("Le numéro doit avoir la forme BIKE-01, BIKE-02…")
                    elif pic is None:
                        st.warning("Choisis une photo.")
                    else:
                        _, err = upload(f"/rentals/bikes/{bid}/photo", pic, key)
                        done(f"Photo de {bid} enregistrée.", err)
        with c2.expander("🔢 Louer un vélo par son numéro"):
            with st.form("rent-by-id", clear_on_submit=True):
                bid = st.text_input("Numéro du vélo", placeholder="BIKE-07")
                if st.form_submit_button("Louer", type="primary"):
                    bid = bid.strip().upper()
                    if BIKE_ID.match(bid):
                        start_rental(bid, key)
                    else:
                        st.warning("Le numéro doit avoir la forme BIKE-01, BIKE-02…")

        if not bikes and not err:
            st.info("Aucun vélo enregistré : ajoute une photo de vélo pour le faire apparaître ici.")
        for row in rows_of(bikes, 4):
            for col, b in zip(st.columns(4), row):
                with col, st.container(border=True):
                    show_photo(b.get("photo_url"), "🚲")
                    st.markdown(f"**{b['bike_id']}**  \n" + ("🔴 En location" if b["rented"] else "🟢 Disponible"))
                    if st.button("Louer ce vélo", key=f"rent-{b['bike_id']}", disabled=b["rented"],
                                 type="primary", use_container_width=True):
                        start_rental(b["bike_id"], key)

# ---------------------------------------------------------------- my rentals
with tab_rentals:
    if key is None:
        st.info("🔑 Choisis un compte dans la barre latérale pour voir tes locations.")
    else:
        rentals, err = call("GET", "/rentals", key=key)
        rentals = rentals or []
        if err:
            st.error(err)
        running = [r for r in rentals if r["stopped_at"] is None]
        finished = [r for r in rentals if r["stopped_at"] is not None]
        m1, m2, m3 = st.columns(3)
        m1.metric("En cours", len(running))
        m2.metric("Terminées", len(finished))
        m3.metric("Total dépensé", f"{sum(r['price_eur'] or 0 for r in finished):.2f} €")

        with st.expander("📦 Exporter mes locations (JSON ou XML)"):
            c1, c2, c3 = st.columns(3)
            r_fmt = c1.radio("Format", ["json", "xml"], horizontal=True, key="r-fmt", format_func=str.upper)
            r_bike = c2.text_input("Vélo", placeholder="BIKE-01 (tous si vide)", key="r-bike")
            r_state = c3.selectbox("Statut", [None, "running", "finished"], key="r-state",
                                   format_func={None: "Toutes", "running": "En cours", "finished": "Terminées"}.get)
            d1, d2 = st.columns(2)
            r_since = d1.date_input("Depuis le", value=None, key="r-since", format="DD/MM/YYYY")
            r_until = d2.date_input("Jusqu'au (inclus)", value=None, key="r-until", format="DD/MM/YYYY")
            st.caption("Pas d'import des locations : les prix sont calculés par le serveur, "
                       "ils ne doivent pas venir d'un fichier.")
            if st.button("Préparer l'export", key="r-go"):
                prepare_download("rentals-export", "/rentals/export",
                                 {"format": r_fmt, "bike_id": r_bike.strip().upper(), "status": r_state,
                                  "since": r_since.isoformat() if r_since else None,
                                  "until": r_until.isoformat() if r_until else None}, key=key)
            download_button("rentals-export")

        st.subheader("En cours")
        if not running:
            st.caption("Aucune location en cours. Va dans l'onglet 🚲 Vélos pour en démarrer une.")
        now = datetime.now(TZ)
        for r in running:
            start = to_local(r["started_at"])
            minutes = max(1, math.ceil((now - start).total_seconds() / 60))
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([2, 3, 2, 2])
                c1.markdown(f"### 🚲 {r['bike_id']}")
                c2.write(f"Depuis {start:%d/%m à %H:%M}  \n{minutes} min")
                c3.metric("Prix estimé", f"{estimate(minutes):.2f} €")
                if c4.button("⏹️ Terminer", key=f"stop-{r['rental_id']}", type="primary",
                             use_container_width=True):
                    data, err = call("POST", "/rentals/stop", key=key, json={"rental_id": r["rental_id"]})
                    done(f"Location terminée : {data['duration_min']} min, {data['price_eur']:.2f} €."
                         if data else "", err)

        st.subheader("Historique")
        if finished:
            table = []
            for r in reversed(finished):
                start, end = to_local(r["started_at"]), to_local(r["stopped_at"])
                table.append({"N°": r["rental_id"], "Vélo": r["bike_id"],
                              "Début": f"{start:%d/%m/%Y %H:%M}", "Fin": f"{end:%d/%m/%Y %H:%M}",
                              "Durée (min)": max(1, math.ceil((end - start).total_seconds() / 60)),
                              "Prix (€)": r["price_eur"]})
            st.dataframe(table, hide_index=True, use_container_width=True)
        else:
            st.caption("Pas encore de location terminée.")

# ---------------------------------------------------------------- database viewer (read-only)
DATABASES = {
    "books": ("📚 Base des livres", "conteneur db",
              "Table books : un livre par ligne. photo_url = point d'accès de la photo (ADR-003)."),
    "rentals": ("🚲 Base des locations", "conteneur rentals-db",
                "rentals.bike_id désigne bikes.id : lien logique, sans clé étrangère. Les livres sont dans "
                "l'autre base : pas de jointure possible entre livres et locations (database per service)."),
}


def preview(url):
    if not url:
        return None
    return url if url.startswith(("http://", "https://")) else PUBLIC_GATEWAY + url


with tab_db:
    if key is None:
        st.info("🔑 Choisis un compte dans la barre latérale pour visualiser les bases de données.")
    else:
        st.caption("Vue d'administration en **lecture seule**. Chaque service possède SA base : l'interface ne s'y "
                   "connecte jamais directement, elle demande à chaque service de décrire sa propre base, "
                   "à travers le gateway.")
        which = st.radio("Base", list(DATABASES), horizontal=True, key="db-which",
                         format_func=lambda k: f"{DATABASES[k][0]} ({DATABASES[k][1]})")
        overview, err = call("GET", f"/{which}/database", key=key, params={"limit": 1})
        if err:
            st.error(err)
        else:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Moteur", overview["dialect"])
            m2.metric("Base", overview["database"] or "—")
            m3.metric("Tables", len(overview["tables"]))
            m4.metric("Taille sur disque", overview["size"] or "—")
            st.caption(DATABASES[which][2])
            size = st.selectbox("Lignes par page", [25, 50, 100, 200], index=1, key="db-size")
            tables = overview["tables"]
            if not tables:
                st.info("Cette base ne contient encore aucune table.")
            for t, tab in zip(tables, st.tabs([f"{t['name']} · {t['count']} ligne(s)" for t in tables]) if tables else []):
                with tab:
                    st.markdown("**Structure**")
                    st.dataframe([{"Colonne": c["name"], "Type": c["type"],
                                   "Clé primaire": "🔑" if c["primary_key"] else "",
                                   "Peut être vide": "oui" if c["nullable"] else "non"} for c in t["columns"]],
                                 hide_index=True, use_container_width=True)
                    pages = max(1, math.ceil(t["count"] / size))
                    c1, c2 = st.columns([1, 3])
                    page = c1.selectbox("Page", range(1, pages + 1), key=f"db-page-{which}-{t['name']}")
                    text = c2.text_input("Filtrer cette page", placeholder="texte contenu dans une colonne…",
                                         key=f"db-filter-{which}-{t['name']}")
                    data, err = call("GET", f"/{which}/database", key=key,
                                     params={"table": t["name"], "limit": size, "offset": (page - 1) * size})
                    if err:
                        st.error(err)
                        continue
                    rows = data["tables"][0]["rows"]
                    if text.strip():
                        rows = [r for r in rows if text.strip().lower() in json.dumps(r, ensure_ascii=False).lower()]
                    config = {}
                    if any(c["name"] == "photo_url" for c in t["columns"]):
                        for r in rows:
                            r["aperçu"] = preview(r.get("photo_url"))
                        config["aperçu"] = st.column_config.ImageColumn("Aperçu", width="small")
                    first = (page - 1) * size + 1 if t["count"] else 0
                    st.markdown(f"**Contenu** — lignes {first} à {min(page * size, t['count'])} sur {t['count']}"
                                + (f" · {len(rows)} après filtre" if text.strip() else ""))
                    if rows:
                        st.dataframe(rows, hide_index=True, use_container_width=True, column_config=config)
                    else:
                        st.caption("Aucune ligne.")

