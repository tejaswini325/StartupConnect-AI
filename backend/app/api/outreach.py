from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.outreach import FollowUpSet, NotesUpdate, OutreachDetail, OutreachList, OutreachSummary, StatusChange
from app.services import outreach as svc

router = APIRouter(prefix="/api/outreach", tags=["outreach"])


def _rec(db: Session, oid: int):
    r = svc.get(db, oid)
    if r is None:
        raise HTTPException(404, "Outreach record not found.")
    return r


@router.get("", response_model=OutreachList)
def list_outreach(
    status: str = Query("", pattern="^(|draft|ready_for_review|test_sent|follow_up_due|replied|closed)$"), domain: str = "",
    founder: str = Query("", max_length=100), created_from: date | None = None, created_to: date | None = None,
    sort: str = Query("updated", pattern="^(updated|oldest|follow_up)$"), db: Session = Depends(get_db),
):
    return svc.list_records(db, status, domain, founder, created_from, created_to, sort)


@router.get("/summary", response_model=OutreachSummary)
def summary(db: Session = Depends(get_db)):
    return svc.summary(db)


@router.get("/{oid}", response_model=OutreachDetail)
def detail(oid: int, db: Session = Depends(get_db)):
    d = svc.detail(db, oid)
    if d is None:
        raise HTTPException(404, "Outreach record not found.")
    return d


@router.put("/{oid}", response_model=OutreachDetail)
def update_notes(oid: int, body: NotesUpdate, db: Session = Depends(get_db)):
    svc.update_notes(db, _rec(db, oid), body.notes)
    return svc.detail(db, oid)


@router.post("/{oid}/status", response_model=OutreachDetail)
def set_status(oid: int, body: StatusChange, db: Session = Depends(get_db)):
    svc.set_status(db, _rec(db, oid), body.status)
    return svc.detail(db, oid)


@router.post("/{oid}/follow-up", response_model=OutreachDetail)
def set_follow_up(oid: int, body: FollowUpSet, db: Session = Depends(get_db)):
    if body.date and abs((body.date - date.today()).days) > 366:
        raise HTTPException(422, "Pick a follow-up date within a year of today.")
    svc.set_follow_up(db, _rec(db, oid), body.date)
    return svc.detail(db, oid)


@router.post("/{oid}/follow-up/complete", response_model=OutreachDetail)
def complete_follow_up(oid: int, db: Session = Depends(get_db)):
    r = _rec(db, oid)
    if r.next_follow_up is None:
        raise HTTPException(409, "There is no follow-up to complete.")
    svc.complete_follow_up(db, r)
    return svc.detail(db, oid)


@router.delete("/{oid}", status_code=204)
def delete(oid: int, confirm: bool = False, db: Session = Depends(get_db)):
    if not confirm:
        raise HTTPException(400, "Deleting needs confirmation (confirm=true).")
    svc.delete(db, _rec(db, oid))
    return Response(status_code=204)
