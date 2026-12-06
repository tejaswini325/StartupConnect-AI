from sqlalchemy.orm import Session

from app.models import UserProfile
from app.schemas.profile import Completion, CompletionItem, ProfileOut, ProfileUpdate

# (key, label). Keep in sync with frontend/src/utils/completion.ts (it recomputes live while editing).
COMPLETION_FIELDS = [
    ("name", "Name"),
    ("email", "Email"),
    ("college", "College"),
    ("education", "Education"),
    ("skills", "Skills"),
    ("experience", "Experience"),
    ("projects", "Projects"),
    ("interests", "Interests"),
    ("career_goals", "Career objective"),
    ("preferred_domains", "Preferred domains"),
    ("preferred_locations", "Preferred locations"),
]


def _filled(key: str, value) -> bool:
    if key == "education":
        return any((e.get("degree") or e.get("institution")) for e in value or [])
    if key in ("experience", "projects"):
        return any(e.get("title") for e in value or [])
    if isinstance(value, str):
        return bool(value.strip())
    return bool(value)


def compute_completion(profile: UserProfile | None) -> Completion:
    items = [
        CompletionItem(key=k, label=label, done=_filled(k, getattr(profile, k, None) if profile else None))
        for k, label in COMPLETION_FIELDS
    ]
    done = sum(i.done for i in items)
    return Completion(percent=round(100 * done / len(items)), items=items)


def get_profile(db: Session) -> UserProfile:
    p = db.get(UserProfile, 1)
    if p is None:
        p = UserProfile(id=1)
        db.add(p)
        db.commit()
        db.refresh(p)
    return p


def to_out(p: UserProfile) -> ProfileOut:
    return ProfileOut(
        name=p.name or "",
        email=p.email or "",
        college=p.college or "",
        education=p.education or [],
        skills=p.skills or [],
        experience=p.experience or [],
        projects=p.projects or [],
        interests=p.interests or [],
        career_goals=p.career_goals or "",
        preferred_domains=p.preferred_domains or [],
        preferred_locations=p.preferred_locations or [],
        has_resume=bool(p.resume_text),
        updated_at=p.updated_at,
        completion=compute_completion(p),
    )


def save_profile(db: Session, data: ProfileUpdate) -> UserProfile:
    p = get_profile(db)
    payload = data.model_dump(exclude={"resume_text"})
    for key, value in payload.items():
        setattr(p, key, value)
    if data.resume_text is not None:
        p.resume_text = data.resume_text
    db.commit()
    db.refresh(p)
    return p
