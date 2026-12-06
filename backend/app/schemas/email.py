import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


def _no_newlines(v: str) -> str:
    v = v.strip()
    if re.search(r"[\r\n]", v):
        raise ValueError("Subject can't contain line breaks")
    return v


class GenerateRequest(BaseModel):
    founder_id: int
    variant: int = Field(0, ge=0, le=1000)


class FactUsed(BaseModel):
    kind: str
    text: str
    sources: list[dict] = []


class GeneratedEmail(BaseModel):
    subject: str
    body: str
    facts_used: list[FactUsed]
    variant: int
    warnings: list[str]
    word_count: int
    founder_verified: bool


class DraftCreate(BaseModel):
    founder_id: int
    recipient: str = Field("", max_length=200)
    subject: str = Field(..., min_length=1, max_length=300)
    body: str = Field(..., min_length=1, max_length=5000)
    facts_used: list[FactUsed] = []
    generator: str = Field("template-v1", max_length=40)

    _subj = field_validator("subject")(_no_newlines)


class DraftUpdate(BaseModel):
    recipient: str | None = Field(None, max_length=200)
    subject: str | None = Field(None, min_length=1, max_length=300)
    body: str | None = Field(None, min_length=1, max_length=5000)

    @field_validator("subject")
    @classmethod
    def _s(cls, v):
        return None if v is None else _no_newlines(v)


class DraftOut(BaseModel):
    id: int
    founder_id: int
    founder_name: str
    startup_name: str
    outreach_id: int | None
    recipient: str
    subject: str
    body: str
    facts_used: list[FactUsed]
    generator: str
    status: str
    test_send_status: str
    test_sent_at: datetime | None
    test_send_note: str
    created_at: datetime
    updated_at: datetime


class TestSendRequest(BaseModel):
    draft_id: int
    recipient: str = Field(..., max_length=200)
    confirm: bool = False


class TestSendResult(BaseModel):
    mode: str  # sent | simulated | failed
    message: str
    draft: DraftOut


class MailStatus(BaseModel):
    mode: str  # smtp | simulated
    own_address: str
