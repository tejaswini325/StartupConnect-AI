import datetime as dt

from pydantic import BaseModel, Field

from app.schemas.email import FactUsed


class EventOut(BaseModel):
    kind: str
    text: str
    at: dt.datetime


class OutreachItem(BaseModel):
    id: int
    founder_id: int
    founder_name: str
    founder_designation: str
    startup_name: str
    startup_domain: str
    draft_id: int | None
    subject: str
    status: str
    test_send_status: str  # none | simulated | sent | failed  (a test copy to YOU, never to the founder)
    test_sent_at: dt.datetime | None
    notes: str
    next_follow_up: dt.date | None
    follow_up_state: str  # none | overdue | due_today | upcoming
    created_at: dt.datetime
    updated_at: dt.datetime
    reply_recorded_at: dt.datetime | None


class OutreachDetail(OutreachItem):
    body: str
    recipient: str
    facts_used: list[FactUsed]
    events: list[EventOut]


class OutreachList(BaseModel):
    items: list[OutreachItem]
    total: int


class FollowUpItem(BaseModel):
    outreach_id: int
    founder_name: str
    startup_name: str
    date: dt.date
    state: str


class OutreachSummary(BaseModel):
    total: int
    draft: int
    ready_for_review: int
    test_sent: int
    follow_up_due: int
    replied: int
    closed: int
    test_emails_sent: int
    test_emails_simulated: int
    overdue: list[FollowUpItem]
    upcoming: list[FollowUpItem]


class StatusChange(BaseModel):
    status: str = Field(..., pattern="^(draft|ready_for_review|test_sent|follow_up_due|replied|closed)$")


class FollowUpSet(BaseModel):
    date: dt.date | None = None


class NotesUpdate(BaseModel):
    notes: str = Field("", max_length=5000)
