from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.email import DraftCreate, DraftOut, DraftUpdate, GeneratedEmail, GenerateRequest, MailStatus, TestSendRequest, TestSendResult
from app.services import email_drafts as svc
from app.services import mail
from app.services.email_gen import EmailGenError

router = APIRouter(prefix="/api/email", tags=["email"])


def _guard(fn, *a, recipient_status=422):
    try:
        return fn(*a)
    except svc.NotFound as e:
        raise HTTPException(404, str(e))
    except mail.RecipientError as e:
        raise HTTPException(recipient_status, str(e))
    except (EmailGenError, ValueError) as e:
        raise HTTPException(422, str(e))


@router.get("/status", response_model=MailStatus)
def status(db: Session = Depends(get_db)):
    return MailStatus(mode="smtp" if mail.smtp_configured() else "simulated", own_address=svc.own_email(db))


@router.post("/generate", response_model=GeneratedEmail)
def generate(body: GenerateRequest, db: Session = Depends(get_db)):
    return _guard(svc.generate, db, body.founder_id, body.variant)


@router.get("/drafts", response_model=list[DraftOut])
def drafts(db: Session = Depends(get_db)):
    return svc.list_drafts(db)


@router.post("/drafts", response_model=DraftOut, status_code=201)
def create_draft(body: DraftCreate, db: Session = Depends(get_db)):
    return _guard(svc.create, db, body)


@router.get("/drafts/{draft_id}", response_model=DraftOut)
def get_draft(draft_id: int, db: Session = Depends(get_db)):
    return _guard(lambda: svc.to_out(db, svc.get_draft(db, draft_id)))


@router.put("/drafts/{draft_id}", response_model=DraftOut)
def update_draft(draft_id: int, body: DraftUpdate, db: Session = Depends(get_db)):
    return _guard(svc.update, db, draft_id, body)


@router.delete("/drafts/{draft_id}", status_code=204)
def delete_draft(draft_id: int, db: Session = Depends(get_db)):
    _guard(svc.delete, db, draft_id)
    return Response(status_code=204)


@router.post("/test-send", response_model=TestSendResult)
def test_send(body: TestSendRequest, db: Session = Depends(get_db)):
    return _guard(svc.test_send, db, body.draft_id, body.recipient, body.confirm, recipient_status=403)
