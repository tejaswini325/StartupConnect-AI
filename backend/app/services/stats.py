"""Overview metrics. Every number is a query against real rows."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import EmailDraft, Founder, OutreachEvent, OutreachRecord, SavedFounder, Startup, UserProfile
from app.models.entities import OUTREACH_STATUSES
from app.services import founders as founders_svc
from app.services import outreach as outreach_svc
from app.services.profile import compute_completion
from app.schemas.stats import ActivityItem, DomainCount, OverviewStats, StatusCount

RECOMMENDED_MIN_SCORE = 50  # "recommended" = at least a 50% match on the data available


def _count(db: Session, model, *where) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*where)) or 0


def profile_is_complete(p: UserProfile | None) -> bool:
    return bool(p and p.name and p.skills and (p.preferred_domains or p.interests))


def overview(db: Session) -> OverviewStats:
    profile = db.get(UserProfile, 1)

    by_domain = db.execute(
        select(Startup.domain, func.count(Founder.id))
        .join(Founder, Founder.startup_id == Startup.id)
        .group_by(Startup.domain)
        .order_by(func.count(Founder.id).desc())
    ).all()

    status_rows = dict(
        db.execute(select(OutreachRecord.status, func.count()).group_by(OutreachRecord.status)).all()
    )

    out = outreach_svc.summary(db)
    activity = [ActivityItem(kind=e.kind, text=e.text, at=e.at)
                for e in db.scalars(select(OutreachEvent).order_by(OutreachEvent.at.desc(), OutreachEvent.id.desc()).limit(8))]

    return OverviewStats(
        total_founders=_count(db, Founder),
        recommended_founders=sum(1 for c in founders_svc.list_founders(db, limit=200).items if (c.match.score or 0) >= RECOMMENDED_MIN_SCORE),
        saved_founders=_count(db, SavedFounder),
        emails_drafted=_count(db, EmailDraft),
        test_emails_sent=out.test_emails_sent + out.test_emails_simulated,
        test_emails_simulated=out.test_emails_simulated,
        replies_recorded=out.replied,
        follow_ups_due=out.follow_up_due,
        profile_complete=profile_is_complete(profile),
        profile_completion=compute_completion(profile).percent,
        founders_by_domain=[DomainCount(domain=d, count=c) for d, c in by_domain],
        outreach_by_status=[StatusCount(status=s, count=status_rows.get(s, 0)) for s in OUTREACH_STATUSES],
        recent_activity=activity,
        upcoming_follow_ups=(out.overdue + out.upcoming)[:6],
    )
