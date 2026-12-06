from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.founders import EmailDiscovery, FilterOptions, FounderCard, FounderDetail, FounderList, SimilarFounder
from app.services import email_discovery as email_discovery_svc
from app.services import founders as svc

router = APIRouter(prefix="/api", tags=["founders"])


@router.get("/founders", response_model=FounderList)
def list_founders(
    q: str = Query("", max_length=100), domain: str = "", location: str = "", stage: str = "",
    verification: str = Query("", pattern="^(|verified|unverified)$"),
    min_score: int = Query(0, ge=0, le=100), sort: str = Query("relevance", pattern="^(relevance|name)$"),
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0), db: Session = Depends(get_db),
):
    return svc.list_founders(db, q, domain, location, stage, verification, min_score, sort, limit, offset)


@router.get("/founders/filters", response_model=FilterOptions)
def filters(db: Session = Depends(get_db)):
    return svc.filter_options(db)


@router.get("/founders/{founder_id}", response_model=FounderDetail)
def founder_detail(founder_id: int, db: Session = Depends(get_db)):
    d = svc.get_detail(db, founder_id)
    if d is None:
        raise HTTPException(404, "Founder not found.")
    return d


@router.get("/founders/{founder_id}/similar", response_model=list[SimilarFounder])
def similar_founders(founder_id: int, db: Session = Depends(get_db)):
    r = svc.similar(db, founder_id)
    if r is None:
        raise HTTPException(404, "Founder not found.")
    return r


@router.get("/founders/{founder_id}/email-discovery", response_model=EmailDiscovery)
def email_discovery(founder_id: int, db: Session = Depends(get_db)):
    d = svc.get_detail(db, founder_id)
    if d is None:
        raise HTTPException(404, "Founder not found.")
    res = email_discovery_svc.check_domain(d.startup.website)
    return EmailDiscovery(
        **res, website_verified=d.startup_field_status.get("website") == "listed", pattern_templates=email_discovery_svc.PATTERN_TEMPLATES,
        caveats=[
            "Pattern templates are common conventions, not evidence about this company. Applying one to a person gives an unverified guess.",
            "Mailbox-level SMTP probing is not performed: many servers accept every recipient (catch-all) or block probes.",
            "This app never sends to a guessed address. Test emails go only to your own address.",
        ],
    )


@router.get("/saved", response_model=list[FounderCard])
def saved(db: Session = Depends(get_db)):
    return svc.list_saved(db)


@router.post("/saved/{founder_id}", status_code=204)
def save_founder(founder_id: int, db: Session = Depends(get_db)):
    if not svc.save(db, founder_id):
        raise HTTPException(404, "Founder not found.")
    return Response(status_code=204)


@router.delete("/saved/{founder_id}", status_code=204)
def unsave_founder(founder_id: int, db: Session = Depends(get_db)):
    svc.unsave(db, founder_id)
    return Response(status_code=204)
