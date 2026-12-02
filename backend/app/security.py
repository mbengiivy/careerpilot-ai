from datetime import datetime, timedelta, timezone
import hmac

import jwt
from pwdlib import PasswordHash

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.application import Application
from app.models.job_match import JobMatch
from app.models.user import User


JWT_SECRET_KEY = settings.JWT_SECRET_KEY
JWT_ALGORITHM = settings.JWT_ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": expires_at,
        "iat": now,
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    x_automation_token: str | None = Header(default=None, alias="X-CareerPilot-Automation-Key"),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required or token is invalid",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # The machine credential is deliberately limited to discovery and
    # matching routes. It cannot authenticate to profile, application,
    # document, or administrative endpoints.
    if x_automation_token is not None:
        configured_token = settings.AUTOMATION_API_TOKEN
        allowed_path = (
            request.url.path == "/discovery/run"
            or request.url.path.startswith("/matches/")
        )
        if (
            not configured_token
            or not allowed_path
            or not hmac.compare_digest(x_automation_token, configured_token)
        ):
            raise unauthorized

        requested_id = (
            request.query_params.get("candidate_id")
            if request.url.path == "/discovery/run"
            else request.path_params.get("candidate_id")
        )
        if requested_id is not None and str(requested_id) != str(settings.AUTOMATION_CANDIDATE_ID):
            raise HTTPException(status_code=403, detail="Automation token is not authorized for this candidate")

        user = db.query(User).filter(
            User.role == "candidate",
            User.candidate_id == settings.AUTOMATION_CANDIDATE_ID,
            User.is_active.is_(True),
        ).first()
        if user is None:
            raise unauthorized
        return user

    if credentials is None:
        raise unauthorized

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )

        subject = payload.get("sub")

        if not subject:
            raise unauthorized

        user_id = int(subject)

    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise unauthorized

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise unauthorized

    return user


def require_reviewer(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != "reviewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewer access required",
        )

    return current_user


def authorize_candidate_access(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role == "reviewer":
        return current_user

    candidate_id = request.path_params.get("candidate_id")

    if candidate_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only reviewers can list or create candidate profiles",
        )

    if current_user.candidate_id != int(candidate_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access another candidate's profile",
        )

    return current_user


def authorize_application_access(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    path = request.url.path

    is_decision_endpoint = (
        path.endswith("/approve") or path.endswith("/reject")
    )

    if is_decision_endpoint:
        # Reviewers retain administrative access. Candidates may make
        # approval decisions only on applications they personally own.
        if current_user.role == "reviewer":
            return current_user

        if current_user.candidate_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is not linked to a candidate profile",
            )

        application_id = request.path_params.get("application_id")
        if application_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Application access denied",
            )

        application = db.get(Application, int(application_id))
        if application is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found",
            )

        if application.candidate_id != current_user.candidate_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot approve or reject another candidate's application",
            )

        return current_user

    if current_user.role == "reviewer":
        return current_user

    if current_user.candidate_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is not linked to a candidate profile",
        )

    application_id = request.path_params.get("application_id")

    if application_id is not None:
        application = db.get(Application, int(application_id))

        if application is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found",
            )

        if application.candidate_id != current_user.candidate_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot access another candidate's application",
            )

        return current_user

    match_id = request.path_params.get("match_id")

    if match_id is not None:
        match = db.get(JobMatch, int(match_id))

        if match is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job match not found",
            )

        if match.candidate_id != current_user.candidate_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot create an application from another candidate's match",
            )

        return current_user

    candidate_id = request.path_params.get("candidate_id")

    if candidate_id is not None:
        if int(candidate_id) != current_user.candidate_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot access another candidate's applications",
            )

        return current_user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Application access denied",
    )


def authorize_discovery_access(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role == "reviewer":
        return current_user

    if current_user.role != "candidate":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Discovery access denied",
        )

    if current_user.candidate_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Candidate profile required",
        )

    requested_candidate_id = request.query_params.get("candidate_id")

    if requested_candidate_id is not None:
        try:
            requested_id = int(requested_candidate_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid candidate_id",
            )

        if requested_id != current_user.candidate_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot run discovery for another candidate",
            )

    return current_user


def authorize_job_write(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> User:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return current_user

    if current_user.role != "reviewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewer access required for job administration",
        )

    return current_user
