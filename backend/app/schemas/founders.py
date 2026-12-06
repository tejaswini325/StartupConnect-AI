from datetime import date
from pydantic import BaseModel


class MatchComponent(BaseModel):
    key: str
    label: str
    weight: int
    available: bool
    score: int | None
    detail: str
    matched: list[str] = []


class RelevantProject(BaseModel):
    title: str
    matched: list[str]


class Match(BaseModel):
    score: int | None
    coverage: int
    components: list[MatchComponent]
    reasons: list[str]
    missing: list[str]
    relevant_projects: list[RelevantProject]
    overlapping_skills: list[str]


class StartupBrief(BaseModel):
    id: int
    name: str
    domain: str
    location: str
    stage: str | None
    website: str


class FounderCard(BaseModel):
    id: int
    name: str
    designation: str
    startup: StartupBrief
    description: str
    verification_status: str
    linkedin_url: str | None
    saved: bool
    match: Match


class SourceOut(BaseModel):
    url: str
    title: str
    publisher: str
    supports: str


class FounderDetail(FounderCard):
    education: list[str]
    experience: list[str]
    tags: list[str]
    notes: str
    startup_verification_status: str
    last_checked: date | None
    field_status: dict
    startup_field_status: dict
    startup_sources: list[SourceOut]
    founder_sources: list[SourceOut]


class FounderList(BaseModel):
    items: list[FounderCard]
    total: int
    profile_has_data: bool


class FilterOptions(BaseModel):
    domains: list[str]
    locations: list[str]
    stages: list[str]
    total_founders: int
    verified_founders: int


class SimilarFounder(BaseModel):
    founder: FounderCard
    similarity: int
    why: list[str]


class EmailDiscovery(BaseModel):
    domain: str
    status: str  # mx_found | no_mx | no_domain | unavailable | no_website
    mx_hosts: list[str]
    provider: str | None
    note: str
    website_verified: bool
    pattern_templates: list[str]
    public_email: None = None  # no founder email is stored anywhere in this app
    caveats: list[str]
