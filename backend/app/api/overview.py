from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.stats import OverviewStats
from app.services import stats

router = APIRouter(prefix="/api", tags=["overview"])


@router.get("/overview", response_model=OverviewStats)
def get_overview(db: Session = Depends(get_db)):
    return stats.overview(db)
