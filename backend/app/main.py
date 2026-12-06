from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registers tables)
from app import seed
from app.api import email, founders, outreach, overview, profile
from app.core.migrate import ensure_columns
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.models import UserProfile


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    ensure_columns(engine)
    with SessionLocal() as db:
        if db.get(UserProfile, 1) is None:
            db.add(UserProfile(id=1))
            db.commit()
        seed.run(db)  # idempotent
    yield


app = FastAPI(title="StartupConnect AI", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(overview.router)
app.include_router(profile.router)
app.include_router(founders.router)
app.include_router(email.router)
app.include_router(outreach.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
