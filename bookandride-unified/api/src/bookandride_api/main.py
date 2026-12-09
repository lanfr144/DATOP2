import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from . import models  # noqa: F401  (enregistre les tables dans Base.metadata)
from .db import Base, engine
from .metrics import count_requests, metrics_endpoint
from .routers import admin, auth, bikes, books, rentals

APP_VERSION = os.getenv("APP_VERSION", "0.2.0")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)     # crée les tables si elles n'existent pas
    yield


app = FastAPI(title="Book&Ride API (monolithe modulaire, unifié)", version=APP_VERSION, lifespan=lifespan)
app.middleware("http")(count_requests)


@app.get("/health", tags=["health"])
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ok", "version": APP_VERSION}


# /metrics est interne : la passerelle ne le route pas (Prometheus le lit directement)
app.add_api_route("/metrics", metrics_endpoint, include_in_schema=False)

# un seul code, plusieurs modules : un monolithe modulaire. Ordre : "/rentals/bikes" AVANT "/rentals/{id}".
app.include_router(auth.router)
app.include_router(books.router)
app.include_router(bikes.router)
app.include_router(rentals.router)
app.include_router(admin.router)
