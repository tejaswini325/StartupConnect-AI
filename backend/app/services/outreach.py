from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import EmailDraft, Founder, OutreachEvent, OutreachRecord
from app.models.entities import OUTREACH_STATUSES
from app.schemas.outreach import EventOut, FollowUpItem, OutreachDetail, OutreachItem, OutreachList, OutreachSummary

OPEN_STATUSES = ("draft", "ready_for_review", "test_sent", "follow_up_due")  # follow-up reminders apply to these


def log(db: Session, outreach_id: int | None, kind: str, text: str) -> None:
    db.add(OutreachEvent(outreach_id=outreach_id, kind=kind, text=text[:300]))


def follow_up_state(r: OutreachRecord, today: date | None = None) -> str:
    today = today or date.today()
    if r.next_follow_up is None or r.status in ("closed", "replied"):
        return "none"
    if r.next_follow_up < today:
        return "overdue"
    return "due_today" if r.next_follow_up == today else "upcoming"


def _query(db: Session):
    return select(OutreachRecord).options(joinedload(OutreachRecord.founder).joinedload(Founder.startup), joinedload(OutreachRecord.draft))


def _item(r: OutreachRecord) -> OutreachItem:
    d, f = r.draft, r.founder
    return OutreachItem(
        id=r.id, founder_id=f.id, founder_name=f.name, founder_designation=f.designation, startup_name=f.startup.name,
        startup_domain=f.startup.domain, draft_id=r.draft_id, subject=d.subject if d else "", status=r.status,
        test_send_status=d.test_send_status if d else "none", test_sent_at=d.test_sent_at if d else None, notes=r.notes or "",
        next_follow_up=r.next_follow_up, follow_up_state=follow_up_state(r), created_at=r.created_at or r.last_activity,
        updated_at=r.last_activity, reply_recorded_at=r.reply_recorded_at,
    )


def get(db: Session, oid: int) -> OutreachRecord | None:
    return db.scalar(_query(db).where(OutreachRecord.id == oid, OutreachRecord.user_id == 1))


def detail(db: Session, oid: int) -> OutreachDetail | None:
    r = get(db, oid)
    if r is None:
        return None
    events = db.scalars(select(OutreachEvent).where(OutreachEvent.outreach_id == oid).order_by(OutreachEvent.at.desc(), OutreachEvent.id.desc())).all()
    d = r.draft
    return OutreachDetail(**_item(r).model_dump(), body=d.body if d else "", recipient=d.recipient if d else "",
                          facts_used=(d.facts_used if d else []) or [], events=[EventOut(kind=e.kind, text=e.text, at=e.at) for e in events])


def list_records(db: Session, status="", domain="", founder="", created_from: date | None = None, created_to: date | None = None, sort="updated") -> OutreachList:
    items = [_item(r) for r in db.scalars(_query(db).where(OutreachRecord.user_id == 1)).unique()]
    if status:
        items = [i for i in items if i.status == status]
    if domain:
        items = [i for i in items if i.startup_domain == domain]
    if founder.strip():
        q = founder.strip().lower()
        items = [i for i in items if q in i.founder_name.lower() or q in i.startup_name.lower()]
    if created_from:
        items = [i for i in items if i.created_at.date() >= created_from]
    if created_to:
        items = [i for i in items if i.created_at.date() <= created_to]
    if sort == "oldest":
        items.sort(key=lambda i: (i.created_at, i.id))
    elif sort == "follow_up":
        items.sort(key=lambda i: (i.next_follow_up is None, i.next_follow_up or date.max, -i.id))
    else:
        items.sort(key=lambda i: (i.updated_at, i.id), reverse=True)
    return OutreachList(items=items, total=len(items))


def follow_ups(db: Session, horizon_days=30) -> tuple[list[FollowUpItem], list[FollowUpItem]]:
    today = date.today()
    over, up = [], []
    for r in db.scalars(_query(db).where(OutreachRecord.user_id == 1, OutreachRecord.next_follow_up.is_not(None))).unique():
        st = follow_up_state(r, today)
        if st == "none":
            continue
        row = FollowUpItem(outreach_id=r.id, founder_name=r.founder.name, startup_name=r.founder.startup.name, date=r.next_follow_up, state=st)
        if st == "overdue":
            over.append(row)
        elif r.next_follow_up <= today + timedelta(days=horizon_days):
            up.append(row)
    over.sort(key=lambda x: x.date)
    up.sort(key=lambda x: x.date)
    return over, up


def summary(db: Session) -> OutreachSummary:
    recs = list(db.scalars(_query(db).where(OutreachRecord.user_id == 1)).unique())
    counts = {s: sum(r.status == s for r in recs) for s in OUTREACH_STATUSES}
    over, up = follow_ups(db)
    due_ids = {x.outreach_id for x in over} | {x.outreach_id for x in up if x.state == "due_today"} | {r.id for r in recs if r.status == "follow_up_due"}
    return OutreachSummary(
        total=len(recs), draft=counts["draft"], ready_for_review=counts["ready_for_review"], test_sent=counts["test_sent"],
        follow_up_due=len(due_ids), replied=counts["replied"], closed=counts["closed"],
        test_emails_sent=sum(1 for r in recs if r.draft and r.draft.test_send_status == "sent"),
        test_emails_simulated=sum(1 for r in recs if r.draft and r.draft.test_send_status == "simulated"),
        overdue=over, upcoming=up,
    )


def create_for_draft(db: Session, draft: EmailDraft) -> OutreachRecord:
    r = OutreachRecord(user_id=1, founder_id=draft.founder_id, draft_id=draft.id, status="draft")
    db.add(r)
    db.flush()
    return r


def set_status(db: Session, r: OutreachRecord, status: str) -> None:
    if status not in OUTREACH_STATUSES:
        raise ValueError("Unknown status")
    old, r.status = r.status, status
    if status == "replied":
        r.reply_recorded_at = datetime.utcnow()
        r.next_follow_up = None
        log(db, r.id, "reply", f"Reply marked as received manually for {r.founder.name}")
    elif status == "closed":
        r.next_follow_up = None
        log(db, r.id, "status", f"Closed outreach to {r.founder.name}")
    else:
        log(db, r.id, "status", f"{r.founder.name}: {old.replace('_', ' ')} to {status.replace('_', ' ')}")
    if old == "replied" and status != "replied":
        r.reply_recorded_at = None
    db.commit()


def set_follow_up(db: Session, r: OutreachRecord, when: date | None) -> None:
    r.next_follow_up = when
    log(db, r.id, "follow_up", f"Follow-up for {r.founder.name} set to {when.isoformat()}" if when else f"Follow-up for {r.founder.name} cleared")
    db.commit()


def complete_follow_up(db: Session, r: OutreachRecord) -> None:
    r.next_follow_up = None
    log(db, r.id, "follow_up", f"Follow-up with {r.founder.name} marked completed")
    db.commit()


def update_notes(db: Session, r: OutreachRecord, notes: str) -> None:
    r.notes = notes.strip()
    log(db, r.id, "notes", f"Notes updated for {r.founder.name}")
    db.commit()


def delete(db: Session, r: OutreachRecord) -> None:
    name, draft = r.founder.name, r.draft
    log(db, None, "deleted", f"Deleted outreach record and draft for {name}")
    db.delete(r)
    if draft:
        db.delete(draft)
    db.commit()
