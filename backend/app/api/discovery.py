
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.discovery import run_discovery

router = APIRouter(
    prefix="/discovery",
    tags=["Automated Discovery"],
)


@router.post("/run")
def start_discovery(
    candidate_id: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
):
    try:
        return run_discovery(db, candidate_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )
