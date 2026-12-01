
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.security import get_current_user
from app.services.discovery import run_discovery


router = APIRouter(
    prefix="/discovery",
    tags=["Automated Discovery"],
)


@router.post("/run")
def start_discovery(
    candidate_id: int | None = Query(default=None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "candidate":
        candidate_id = current_user.candidate_id

    elif current_user.role == "reviewer":
        if candidate_id is None:
            raise HTTPException(
                status_code=422,
                detail="Reviewers must provide a candidate_id",
            )

    else:
        raise HTTPException(
            status_code=403,
            detail="Discovery access denied",
        )

    if candidate_id is None:
        raise HTTPException(
            status_code=403,
            detail="This account is not linked to a candidate profile",
        )

    try:
        return run_discovery(db, candidate_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error
