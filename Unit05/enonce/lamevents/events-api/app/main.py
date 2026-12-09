import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from .db import Base, engine
from .routers import events, registrations

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)          # create the tables if they don't exist
    yield


app = FastAPI(title="LAM Events - events API", version=APP_VERSION, lifespan=lifespan)


@app.get("/health", tags=["health"])
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ok", "service": "events-api", "version": APP_VERSION}


app.include_router(events.router)
app.include_router(registrations.router)
