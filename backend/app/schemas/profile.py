from datetime import datetime

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, Field, field_validator

from app.core.constants import STARTUP_DOMAINS


def _clean_tags(values: list[str], max_items: int, max_len: int = 60) -> list[str]:
    seen, out = set(), []
    for v in values:
        v = " ".join(str(v).split())
        if not v:
            continue
        if len(v) > max_len:
            raise ValueError(f"'{v[:20]}…' is longer than {max_len} characters")
        if v.lower() not in seen:
            seen.add(v.lower())
            out.append(v)
    if len(out) > max_items:
        raise ValueError(f"Too many items (max {max_items})")
    return out


class EducationItem(BaseModel):
    degree: str = Field("", max_length=200)
    institution: str = Field("", max_length=200)
    period: str = Field("", max_length=60)


class EntryItem(BaseModel):
    title: str = Field("", max_length=250)
    details: str = Field("", max_length=1500)


class ProfileData(BaseModel):
    name: str = Field("", max_length=120)
    email: str = Field("", max_length=200)
    college: str = Field("", max_length=200)
    education: list[EducationItem] = []
    skills: list[str] = []
    experience: list[EntryItem] = []
    projects: list[EntryItem] = []
    interests: list[str] = []
    career_goals: str = Field("", max_length=1000)
    preferred_domains: list[str] = []
    preferred_locations: list[str] = []

    @field_validator("name", "college", "career_goals")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip()
        if not v:
            return ""
        try:
            return validate_email(v, check_deliverability=False).normalized
        except EmailNotValidError:
            raise ValueError("Enter a valid email address")

    @field_validator("skills")
    @classmethod
    def _skills(cls, v):
        return _clean_tags(v, 60)

    @field_validator("interests")
    @classmethod
    def _interests(cls, v):
        return _clean_tags(v, 30)

    @field_validator("preferred_locations")
    @classmethod
    def _locations(cls, v):
        return _clean_tags(v, 12)

    @field_validator("preferred_domains")
    @classmethod
    def _domains(cls, v):
        v = _clean_tags(v, len(STARTUP_DOMAINS))
        bad = [d for d in v if d not in STARTUP_DOMAINS]
        if bad:
            raise ValueError(f"Unknown startup domain: {bad[0]}")
        return v

    @field_validator("education")
    @classmethod
    def _education(cls, v):
        v = [e for e in v if e.degree.strip() or e.institution.strip() or e.period.strip()]
        if len(v) > 10:
            raise ValueError("Too many education entries (max 10)")
        return v

    @field_validator("experience", "projects")
    @classmethod
    def _entries(cls, v):
        v = [e for e in v if e.title.strip() or e.details.strip()]
        if len(v) > 12:
            raise ValueError("Too many entries (max 12)")
        return v


class ProfileUpdate(ProfileData):
    # None leaves the stored resume text untouched
    resume_text: str | None = Field(None, max_length=60_000)


class CompletionItem(BaseModel):
    key: str
    label: str
    done: bool


class Completion(BaseModel):
    percent: int
    items: list[CompletionItem]


class ProfileOut(ProfileData):
    has_resume: bool
    updated_at: datetime | None
    completion: Completion


class ParsedResume(ProfileData):
    resume_text: str
    pages: int
    # fields the parser could not find, so the UI can ask the user to fill them in
    not_found: list[str]


class ProfileOptions(BaseModel):
    domains: list[str]
    location_suggestions: list[str]
    max_upload_mb: int
