from datetime import datetime
from pydantic import BaseModel

from app.schemas.outreach import FollowUpItem


class ActivityItem(BaseModel):
    kind: str
    text: str
    at: datetime


class DomainCount(BaseModel):
    domain: str
    count: int


class StatusCount(BaseModel):
    status: str
    count: int


class OverviewStats(BaseModel):
    total_founders: int
    recommended_founders: int
    saved_founders: int
    emails_drafted: int
    test_emails_sent: int
    test_emails_simulated: int
    follow_ups_due: int
    replies_recorded: int
    profile_complete: bool
    profile_completion: int
    founders_by_domain: list[DomainCount]
    outreach_by_status: list[StatusCount]
    recent_activity: list[ActivityItem]
    upcoming_follow_ups: list[FollowUpItem]
