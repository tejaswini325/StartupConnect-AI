
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import get_settings

settings = get_settings()

if settings.turso_database_url:
    if not settings.turso_auth_token:
        raise RuntimeError("TURSO_AUTH_TOKEN is required")

    turso_host = settings.turso_database_url.removeprefix(
        "libsql://"
    ).rstrip("/")

    engine = create_engine(
        f"sqlite+libsql://{turso_host}?secure=true",
        connect_args={"auth_token": settings.turso_auth_token},
        pool_pre_ping=True,
    )
    _is_local_sqlite = False

else:
    engine = create_engine(
        settings.database_url,
        connect_args=(
            {"check_same_thread": False}
            if settings.database_url.startswith("sqlite")
            else {}
        ),
    )
    _is_local_sqlite = settings.database_url.startswith("sqlite")


if _is_local_sqlite:

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
