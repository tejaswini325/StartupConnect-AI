"""Tiny additive migration: SQLAlchemy's create_all() never alters existing tables, so databases created
in Phases 1-2 get the new Phase 3 columns added here. (A real project would use Alembic.)"""
from sqlalchemy import inspect, text

ADDITIONS = {
    "startups": {
        "last_checked": "DATE",
        "verification_status": "VARCHAR(20) DEFAULT 'unverified'",
        "notes": "TEXT DEFAULT ''",
    },
    "email_drafts": {
        "recipient": "VARCHAR(200) DEFAULT ''",
        "test_send_status": "VARCHAR(20) DEFAULT 'none'",
        "test_sent_at": "DATETIME",
        "test_send_note": "TEXT DEFAULT ''",
    },
    "outreach_records": {"created_at": "DATETIME", "reply_recorded_at": "DATETIME"},
    "founders": {
        "last_checked": "DATE",
        "verification_status": "VARCHAR(20) DEFAULT 'unverified'",
    },
}


def ensure_columns(engine) -> None:
    insp = inspect(engine)
    with engine.begin() as conn:
        for table, cols in ADDITIONS.items():
            if not insp.has_table(table):
                continue
            existing = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
