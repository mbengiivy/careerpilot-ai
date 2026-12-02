
import os

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models.candidate import CandidateProfile
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse
from app.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    hash_password,
    verify_password,
    get_current_user,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


def _get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(
        select(User).where(func.lower(User.email) == email.lower())
    )


def _sync_account(
    db: Session,
    user: User,
    email: str,
    password: str,
    role: str,
    candidate_id: int | None,
    is_active: bool = True,
) -> None:
    email = email.strip().lower()

    conflicting_user = _get_user_by_email(db, email)

    if conflicting_user is not None and conflicting_user.id != user.id:
        raise RuntimeError(
            f"The configured {role} email belongs to another account."
        )

    user.email = email
    user.role = role
    user.candidate_id = candidate_id
    user.is_active = is_active

    if not verify_password(password, user.hashed_password):
        user.hashed_password = hash_password(password)


def bootstrap_auth_users() -> None:
    candidate_id = int(os.getenv("AUTH_CANDIDATE_ID", "2"))
    candidate_email = os.getenv("AUTH_CANDIDATE_EMAIL", "").strip()
    candidate_password = os.getenv("AUTH_CANDIDATE_PASSWORD", "")

    reviewer_email = os.getenv("AUTH_REVIEWER_EMAIL", "").strip()
    reviewer_password = os.getenv("AUTH_REVIEWER_PASSWORD", "")

    required_values = {
        "AUTH_CANDIDATE_EMAIL": candidate_email,
        "AUTH_CANDIDATE_PASSWORD": candidate_password,
        "AUTH_REVIEWER_EMAIL": reviewer_email,
        "AUTH_REVIEWER_PASSWORD": reviewer_password,
    }

    missing = [
        name for name, value in required_values.items() if not value
    ]

    if missing:
        raise RuntimeError(
            "Missing authentication configuration: "
            + ", ".join(missing)
        )

    if len(candidate_password) < 12 or len(reviewer_password) < 12:
        raise RuntimeError(
            "Candidate and reviewer passwords must be at least "
            "12 characters long."
        )

    if candidate_email.lower() == reviewer_email.lower():
        raise RuntimeError(
            "Candidate and reviewer accounts must use different emails."
        )

    with SessionLocal() as db:
        try:
            candidate_profile = db.get(CandidateProfile, candidate_id)

            if candidate_profile is None:
                raise RuntimeError(
                    f"Candidate profile {candidate_id} does not exist."
                )

            # Find the existing candidate account by its profile link.
            candidate_user = db.scalar(
                select(User).where(User.candidate_id == candidate_id)
            )

            if candidate_user is None:
                candidate_user = _get_user_by_email(
                    db, candidate_email
                )

                if candidate_user is not None:
                    if (
                        candidate_user.role != "candidate"
                        or candidate_user.candidate_id not in (None, candidate_id)
                    ):
                        raise RuntimeError(
                            "The configured candidate email belongs "
                            "to an incompatible account."
                        )
                else:
                    candidate_user = User(
                        email=candidate_email.lower(),
                        hashed_password=hash_password(candidate_password),
                        role="candidate",
                        candidate_id=candidate_id,
                        is_active=True,
                    )
                    db.add(candidate_user)
                    db.flush()

            _sync_account(
                db=db,
                user=candidate_user,
                email=candidate_email,
                password=candidate_password,
                role="candidate",
                candidate_id=candidate_id,
                is_active=True,
            )

            # Find the existing reviewer account instead of creating
            # another reviewer whenever the configured email changes.
            reviewer_users = db.scalars(
                select(User).where(
                    User.role == "reviewer",
                    User.candidate_id.is_(None),
                )
            ).all()

            if len(reviewer_users) > 1:
                raise RuntimeError(
                    "Multiple reviewer accounts exist. "
                    "Manual review is required."
                )

            if reviewer_users:
                reviewer_user = reviewer_users[0]
            else:
                reviewer_user = _get_user_by_email(
                    db, reviewer_email
                )

                if reviewer_user is not None:
                    raise RuntimeError(
                        "The configured reviewer email belongs "
                        "to an incompatible account."
                    )

                reviewer_user = User(
                    email=reviewer_email.lower(),
                    hashed_password=hash_password(reviewer_password),
                    role="reviewer",
                    candidate_id=None,
                    is_active=False,
                )
                db.add(reviewer_user)
                db.flush()

            _sync_account(
                db=db,
                user=reviewer_user,
                email=reviewer_email,
                password=reviewer_password,
                role="reviewer",
                candidate_id=None,
                is_active=False,
            )

            db.commit()

        except Exception:
            db.rollback()
            raise


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    user = _get_user_by_email(db, str(payload.email))

    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(
        access_token=create_access_token(user),
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        candidate_id=user.candidate_id,
        role=user.role,
    )


@router.get("/me", response_model=UserResponse)
def get_my_account(
    current_user: User = Depends(get_current_user),
):
    return current_user
