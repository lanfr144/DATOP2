"""
Book&Ride - web interface (Streamlit).

The frontend is a CLIENT of the API: every request goes through the gateway (GATEWAY_URL),
exactly like curl. It never talks to the services or the databases directly, so the gateway
rules still apply (API keys, rate limiting, routing).
Run in Docker: docker compose up -d --build  ->  http://localhost:${FRONTEND_PORT} (8501)
"""
import math
import os
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import requests
import streamlit as st

GATEWAY = os.getenv("GATEWAY_URL", "http://localhost:8000").rstrip("/")
TZ = ZoneInfo(os.getenv("TZ_DISPLAY", "Europe/Luxembourg"))
MAX_PHOTO_MB = int(os.getenv("MAX_PHOTO_MB", "5"))
# lab only: the interface can act as user 1 / user 2 with the keys of .env
USERS = {"Utilisateur 1": os.getenv("API_KEY_USER1", ""), "Utilisateur 2": os.getenv("API_KEY_USER2", "")}
PHOTO_TYPES = ["jpg", "jpeg", "png", "webp"]
MIME = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
BIKE_ID = re.compile(r"^BIKE-\d{2,}$")
FRIENDLY = {
    401: "Clé API manquante ou invalide : choisis un compte dans la barre latérale.",
    413: f"Photo trop lourde (maximum {MAX_PHOTO_MB} Mo).",
    415: "Format refusé : seulement de vraies images JPEG, PNG ou WebP.",
    429: "Trop de requêtes en même temps : attends une seconde et réessaie.",
    500: "Erreur interne du service.",
    502: "Service indisponible (le conteneur est-il arrêté ?).",
    503: "Base de données indisponible.",
    504: "Le service ne répond pas.",
}

st.set_page_config(page_title="Book&Ride", page_icon="🚲", layout="wide")
st.markdown("""
<style>
.ph {height: 190px; border-radius: 12px; background: rgba(128,128,128,.12);
     display: flex; align-items: center; justify-content: center; font-size: 64px; margin-bottom: .5rem;}
[data-testid="stImage"] img {border-radius: 12px; max-height: 240px; object-fit: cover;}
</style>""", unsafe_allow_html=True)


# ---------------------------------------------------------------- API helpers
def call(method: str, path: str, key: str | None = None, **kwargs):
    """One request through the gateway. Returns (data, None) or (None, friendly error message)."""
    headers = {"X-API-Key": key} if key else {}
    try:
        r = requests.request(method, GATEWAY + path, headers=headers, timeout=10, **kwargs)
    except requests.RequestException:
        return None, f"Impossible de joindre le gateway ({GATEWAY}). Les conteneurs sont-ils démarrés ?"
    if r.ok:
        return (r.json() if r.content else None), None
    try:
        body = r.json()
        detail = body.get("detail") if isinstance(body, dict) else None
    except ValueError:
        detail = None
    if r.status_code == 422 and isinstance(detail, list):        # FastAPI validation errors
        detail = " ; ".join(f"{e['loc'][-1]} : {e['msg']}" for e in detail)
    return None, f"{FRIENDLY.get(r.status_code) or detail or r.reason} (HTTP {r.status_code})"


def upload(path: str, file, key: str | None):
    """Send a photo as multipart/form-data, field "photo" (same as curl -F)."""
    ext = file.name.rsplit(".", 1)[-1].lower()
    return call("PUT", path, key=key, files={"photo": (file.name, file.getvalue(), MIME.get(ext, file.type))})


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
    r = requests.get(GATEWAY + url, timeout=10)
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
    flash("error", err) if err else flash("success", ok_msg)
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


def start_rental(bike_id: str, key: str):
    data, err = call("POST", "/rentals/start", key=key, json={"bike_id": bike_id})
    done(f"🚲 {bike_id} est à toi ! Location n°{data['rental_id']} démarrée." if data else "", err)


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

tab_books, tab_bikes, tab_rentals = st.tabs(["📚 Livres", "🚲 Vélos", "🧾 Mes locations"])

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
