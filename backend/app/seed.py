"""Idempotent seed: `python -m app.seed`. Safe to run any number of times (upserts by startup name,
founder name within a startup, and source URL within a founder)."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.core.migrate import ensure_columns
from app.data.startups import STARTUPS
from app.models import Founder, FounderSource, Startup


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def validate(records: list[dict]) -> None:
    names = [r["name"] for r in records]
    assert len(names) == len(set(names)), "duplicate startup names in dataset"
    for r in records:
        if r["verification"] == "verified":
            assert r["sources"], f"{r['name']}: verified startup needs at least one source URL"
        for f in r["founders"]:
            assert "email" not in f and "public_email" not in f, "do not store founder emails"
            if f.get("verification") == "verified":
                assert f.get("sources"), f"{f['name']}: verified founder needs at least one source URL"
            if f.get("linkedin_url"):
                assert f.get("sources"), f"{f['name']}: LinkedIn link needs a source"


def run(db: Session, records: list[dict] = STARTUPS) -> dict:
    validate(records)
    stats = {"startups": 0, "founders": 0, "sources": 0}
    for r in records:
        s = db.scalar(select(Startup).where(Startup.name == r["name"]))
        if s is None:
            s = Startup(name=r["name"])
            db.add(s)
        s.domain, s.location, s.website = r["domain"], r["location"], r["website"]
        s.stage, s.description, s.tags = r.get("stage"), r["description"], r["tags"]
        s.source_urls = r["sources"]
        s.verification_status = r["verification"]
        s.last_checked = _d(r["last_checked"])
        s.notes = " ".join(x for x in [r.get("notes", ""), r.get("stage_note", "")] if x)
        s.field_status = {
            "founders": r["verification"],
            "website": "listed" if r["website"] and r["verification"] == "verified" else ("unverified" if r["website"] else "unknown"),
            "location": r["verification"],
            "stage": "listed" if r.get("stage") else "unknown",
            "description": "listed" if r["verification"] == "verified" else "inferred",
            "tags": "inferred",
        }
        db.flush()
        stats["startups"] += 1
        for fd in r["founders"]:
            f = db.scalar(select(Founder).where(Founder.startup_id == s.id, Founder.name == fd["name"]))
            if f is None:
                f = Founder(startup_id=s.id, name=fd["name"])
                db.add(f)
            f.designation = fd["designation"]
            f.education = fd.get("education", [])
            f.experience = fd.get("experience", [])
            f.linkedin_url = fd.get("linkedin_url")
            f.verification_status = fd.get("verification", r["verification"])
            f.last_checked = _d(r["last_checked"]) if f.verification_status == "verified" else None
            f.public_email, f.email_status = None, "unknown"
            f.field_status = {
                "identity": f.verification_status,
                "designation": f.verification_status,
                "education": "listed" if f.education else "unknown",
                "experience": "listed" if f.experience else "unknown",
                "linkedin": "listed" if f.linkedin_url else "unknown",
            }
            db.flush()
            stats["founders"] += 1
            for sd in fd.get("sources", []):
                fs = db.scalar(select(FounderSource).where(FounderSource.founder_id == f.id, FounderSource.url == sd["url"]))
                if fs is None:
                    fs = FounderSource(founder_id=f.id, url=sd["url"])
                    db.add(fs)
                fs.title, fs.publisher, fs.supports = sd["title"], sd["publisher"], sd["supports"]
                fs.accessed_on = _d(r["last_checked"])
                stats["sources"] += 1
    db.commit()
    return stats


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    ensure_columns(engine)
    with SessionLocal() as session:
        print(run(session))
