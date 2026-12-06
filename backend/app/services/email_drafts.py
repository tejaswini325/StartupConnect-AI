from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import EmailDraft, Founder, OutreachRecord
from app.schemas.email import DraftCreate, DraftOut, DraftUpdate, TestSendResult
from app.services import email_gen, mail, outreach
from app.services.founders import profile_dict
from app.services.profile import get_profile


class NotFound(Exception):
    pass


def own_email(db: Session) -> str:
    return (get_profile(db).email or "").strip()


def check_saved_recipient(db: Session, recipient: str) -> str:
    """Drafts may only ever carry the user's own address (or be blank)."""
    if not recipient.strip():
        return own_email(db)
    return mail.require_own_address(own_email(db), recipient)


def _q():
    return select(EmailDraft).options(joinedload(EmailDraft.founder).joinedload(Founder.startup))


def _record(db: Session, draft_id: int) -> OutreachRecord | None:
    return db.scalar(select(OutreachRecord).where(OutreachRecord.draft_id == draft_id))


def to_out(db: Session, d: EmailDraft) -> DraftOut:
    r = _record(db, d.id)
    return DraftOut(
        id=d.id, founder_id=d.founder_id, founder_name=d.founder.name, startup_name=d.founder.startup.name,
        outreach_id=r.id if r else None, recipient=d.recipient or "", subject=d.subject, body=d.body, facts_used=d.facts_used or [],
        generator=d.generator, status=r.status if r else "draft", test_send_status=d.test_send_status or "none",
        test_sent_at=d.test_sent_at, test_send_note=d.test_send_note or "", created_at=d.created_at, updated_at=d.updated_at,
    )


def generate(db: Session, founder_id: int, variant: int) -> dict:
    f = db.scalar(select(Founder).where(Founder.id == founder_id).options(joinedload(Founder.startup), joinedload(Founder.sources)))
    if f is None:
        raise NotFound("Founder not found.")
    return email_gen.generate(profile_dict(get_profile(db)), f, variant)


def list_drafts(db: Session) -> list[DraftOut]:
    return [to_out(db, d) for d in db.scalars(_q().where(EmailDraft.user_id == 1).order_by(EmailDraft.updated_at.desc(), EmailDraft.id.desc())).unique()]


def get_draft(db: Session, draft_id: int) -> EmailDraft:
    d = db.scalar(_q().where(EmailDraft.id == draft_id, EmailDraft.user_id == 1))
    if d is None:
        raise NotFound("Draft not found.")
    return d


def create(db: Session, body: DraftCreate) -> DraftOut:
    f = db.get(Founder, body.founder_id)
    if f is None:
        raise NotFound("Founder not found.")
    recipient = check_saved_recipient(db, body.recipient)
    d = EmailDraft(user_id=1, founder_id=f.id, subject=body.subject, body=body.body, facts_used=[x.model_dump() for x in body.facts_used],
                   generator=body.generator, recipient=recipient)
    db.add(d)
    db.flush()
    r = outreach.create_for_draft(db, d)
    outreach.log(db, r.id, "draft", f"Draft created for {f.name}")
    db.commit()
    return to_out(db, get_draft(db, d.id))


def update(db: Session, draft_id: int, body: DraftUpdate) -> DraftOut:
    d = get_draft(db, draft_id)
    if body.recipient is not None:
        d.recipient = check_saved_recipient(db, body.recipient)
    changed = False
    if body.subject is not None and body.subject != d.subject:
        d.subject, changed = body.subject, True
    if body.body is not None and body.body != d.body:
        d.body, changed = body.body, True
    d.updated_at = datetime.utcnow()
    r = _record(db, d.id)
    if r:
        outreach.log(db, r.id, "draft", f"Draft saved for {d.founder.name}")
        r.last_activity = datetime.utcnow()
    db.commit()
    return to_out(db, get_draft(db, draft_id))


def delete(db: Session, draft_id: int) -> None:
    d = get_draft(db, draft_id)
    r = _record(db, d.id)
    if r:
        outreach.log(db, None, "deleted", f"Deleted draft and outreach record for {d.founder.name}")
        db.delete(r)
    db.delete(d)
    db.commit()


def test_send(db: Session, draft_id: int, recipient: str, confirm: bool) -> TestSendResult:
    if not confirm:
        raise mail.RecipientError("Confirm the test send first.")
    to = mail.require_own_address(own_email(db), recipient)  # backend-enforced: only the user's own address
    d = get_draft(db, draft_id)
    if not d.subject.strip() or not d.body.strip():
        raise ValueError("The draft needs a subject and a body before it can be test-sent.")
    res = mail.send_test(to, d.subject, d.body)
    d.recipient, d.test_send_status, d.test_send_note = to, res.status, res.note
    r = _record(db, d.id)
    if res.status in ("sent", "simulated"):
        d.test_sent_at = datetime.utcnow()
        if r:
            r.send_mode = "smtp_test" if res.status == "sent" else "simulated"
            if r.status in ("draft", "ready_for_review"):
                r.status = "test_sent"
    if r:
        label = {"sent": "Test copy emailed to you", "simulated": "Test send simulated (nothing was sent)", "failed": "Test send failed"}[res.status]
        outreach.log(db, r.id, "test_send", f"{label} for {d.founder.name}")
    db.commit()
    return TestSendResult(mode=res.status, message=res.note, draft=to_out(db, get_draft(db, draft_id)))
