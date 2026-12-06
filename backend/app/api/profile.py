from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import LOCATION_SUGGESTIONS, STARTUP_DOMAINS
from app.core.database import get_db
from app.schemas.profile import ParsedResume, ProfileOptions, ProfileOut, ProfileUpdate
from app.services import profile as svc
from app.services.resume_parser import ResumeError, parse_resume

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("", response_model=ProfileOut)
def read_profile(db: Session = Depends(get_db)):
    return svc.to_out(svc.get_profile(db))


@router.put("", response_model=ProfileOut)
def update_profile(body: ProfileUpdate, db: Session = Depends(get_db)):
    return svc.to_out(svc.save_profile(db, body))


@router.get("/options", response_model=ProfileOptions)
def options():
    return ProfileOptions(
        domains=STARTUP_DOMAINS,
        location_suggestions=LOCATION_SUGGESTIONS,
        max_upload_mb=get_settings().max_upload_mb,
    )


@router.post("/resume", response_model=ParsedResume)
def parse_uploaded_resume(file: UploadFile = File(...)):
    """Parses a PDF in memory and returns the extracted fields. Nothing is saved until the user
    reviews the result and saves the profile; the PDF itself is never written to disk."""
    max_bytes = get_settings().max_upload_mb * 1024 * 1024

    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(415, "Upload a PDF file (.pdf).")

    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"The file is larger than {get_settings().max_upload_mb} MB.")
    if not data:
        raise HTTPException(422, "The file is empty.")
    if not data.lstrip()[:5] == b"%PDF-":
        raise HTTPException(415, "This file isn't a real PDF, even though its name ends in .pdf.")

    try:
        return parse_resume(data)
    except ResumeError as e:
        raise HTTPException(422, str(e))
