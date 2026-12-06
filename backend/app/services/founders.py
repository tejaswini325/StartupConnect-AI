from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Founder, SavedFounder, UserProfile
from app.schemas.founders import FounderCard, FounderDetail, FilterOptions, FounderList, Match, SimilarFounder, SourceOut, StartupBrief
from app.services import matching
from app.services.profile import get_profile


def profile_dict(p: UserProfile) -> dict:
    return {k: getattr(p, k) or ([] if k not in ("name", "email", "college", "career_goals") else "")
            for k in ("name", "email", "college", "education", "skills", "experience", "projects", "interests",
                      "career_goals", "preferred_domains", "preferred_locations")}


def profile_has_data(p: dict) -> bool:
    return any(p.get(k) for k in ("skills", "experience", "projects", "preferred_domains", "preferred_locations"))


def _startup_dict(f: Founder) -> dict:
    s = f.startup
    return {"domain": s.domain, "location": s.location, "tags": s.tags or [], "name": s.name}


def _founder_dict(f: Founder) -> dict:
    return {"education": f.education or [], "experience": f.experience or []}


def _load_all(db: Session) -> list[Founder]:
    return list(db.scalars(select(Founder).options(joinedload(Founder.startup), joinedload(Founder.sources)).order_by(Founder.id)).unique())


def _saved_ids(db: Session) -> set[int]:
    return set(db.scalars(select(SavedFounder.founder_id).where(SavedFounder.user_id == 1)))


def _card(f: Founder, profile: dict, saved: set[int]) -> FounderCard:
    s = f.startup
    return FounderCard(
        id=f.id, name=f.name, designation=f.designation,
        startup=StartupBrief(id=s.id, name=s.name, domain=s.domain, location=s.location, stage=s.stage, website=s.website),
        description=s.description, verification_status=f.verification_status, linkedin_url=f.linkedin_url,
        saved=f.id in saved, match=Match(**matching.score_match(profile, _founder_dict(f), _startup_dict(f))),
    )


def _sort_key(c: FounderCard):
    return (c.match.score is None, -(c.match.score or 0), c.verification_status != "verified", c.name.lower())


def list_founders(db: Session, q="", domain="", location="", stage="", verification="", min_score=0, sort="relevance", limit=100, offset=0) -> FounderList:
    profile = profile_dict(get_profile(db))
    saved = _saved_ids(db)
    cards = [_card(f, profile, saved) for f in _load_all(db)]
    ql = q.strip().lower()
    if ql:
        cards = [c for c in cards if ql in c.name.lower() or ql in c.startup.name.lower()]
    if domain:
        cards = [c for c in cards if c.startup.domain == domain]
    if location:
        cards = [c for c in cards if matching.city_key(c.startup.location) == matching.city_key(location)]
    if stage:
        cards = [c for c in cards if (c.startup.stage or "unknown") == stage]
    if verification:
        cards = [c for c in cards if c.verification_status == verification]
    if min_score:
        cards = [c for c in cards if (c.match.score or 0) >= min_score]
    cards.sort(key=_sort_key if sort == "relevance" else lambda c: c.name.lower())
    return FounderList(items=cards[offset:offset + limit], total=len(cards), profile_has_data=profile_has_data(profile))


def filter_options(db: Session) -> FilterOptions:
    founders = _load_all(db)
    stages = sorted({f.startup.stage or "unknown" for f in founders})
    return FilterOptions(
        domains=sorted({f.startup.domain for f in founders}),
        locations=sorted({f.startup.location for f in founders if f.startup.location}),
        stages=stages, total_founders=len(founders),
        verified_founders=sum(f.verification_status == "verified" for f in founders),
    )


def _src(x) -> SourceOut:
    return SourceOut(url=x.url, title=x.title, publisher=x.publisher, supports=x.supports)


def get_detail(db: Session, founder_id: int) -> FounderDetail | None:
    f = db.scalar(select(Founder).where(Founder.id == founder_id).options(joinedload(Founder.startup), joinedload(Founder.sources)))
    if f is None:
        return None
    card = _card(f, profile_dict(get_profile(db)), _saved_ids(db))
    s = f.startup
    return FounderDetail(
        **card.model_dump(), education=f.education or [], experience=f.experience or [], tags=s.tags or [], notes=s.notes or "",
        startup_verification_status=s.verification_status, last_checked=f.last_checked or s.last_checked,
        field_status=f.field_status or {}, startup_field_status=s.field_status or {},
        startup_sources=[SourceOut(**x) for x in (s.source_urls or [])], founder_sources=[_src(x) for x in f.sources],
    )


def similar(db: Session, founder_id: int, limit=6) -> list[SimilarFounder] | None:
    founders = _load_all(db)
    base = next((f for f in founders if f.id == founder_id), None)
    if base is None:
        return None
    profile, saved = profile_dict(get_profile(db)), _saved_ids(db)
    out = []
    for f in founders:
        if f.startup_id == base.startup_id:
            continue
        sim, why = matching.similarity(_startup_dict(base), _startup_dict(f))
        if sim > 0:
            out.append(SimilarFounder(founder=_card(f, profile, saved), similarity=sim, why=why))
    out.sort(key=lambda x: (-x.similarity, x.founder.name.lower()))
    return out[:limit]


def save(db: Session, founder_id: int) -> bool:
    if db.get(Founder, founder_id) is None:
        return False
    if not db.scalar(select(SavedFounder).where(SavedFounder.user_id == 1, SavedFounder.founder_id == founder_id)):
        db.add(SavedFounder(user_id=1, founder_id=founder_id))
        db.commit()
    return True


def unsave(db: Session, founder_id: int) -> None:
    row = db.scalar(select(SavedFounder).where(SavedFounder.user_id == 1, SavedFounder.founder_id == founder_id))
    if row:
        db.delete(row)
        db.commit()


def list_saved(db: Session) -> list[FounderCard]:
    profile, saved = profile_dict(get_profile(db)), _saved_ids(db)
    rows = db.scalars(select(SavedFounder).where(SavedFounder.user_id == 1).order_by(SavedFounder.saved_at.desc(), SavedFounder.id.desc())).all()
    by_id = {f.id: f for f in _load_all(db)}
    return [_card(by_id[r.founder_id], profile, saved) for r in rows if r.founder_id in by_id]
