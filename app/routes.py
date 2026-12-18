from collections import defaultdict
import logging
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import register_citizen, verify_password
from app.dependencies import get_db
from app.models import User
from app.schemas.auth import RegisterRequest
from app.security import create_access_token


logger = logging.getLogger("civiccare.auth")

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


# --------------------------------------------------
# LOGIN RATE LIMITING
# --------------------------------------------------

MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 15 * 60

login_attempts = defaultdict(list)
login_attempts_lock = Lock()


def get_client_ip(request: Request) -> str:
    if request.client:
        return request.client.host
    return "unknown"


def check_login_rate_limit(client_ip: str):
    current_time = monotonic()

    with login_attempts_lock:
        attempts = login_attempts[client_ip]

        attempts[:] = [
            attempt
            for attempt in attempts
            if current_time - attempt < LOGIN_WINDOW_SECONDS
        ]

        if len(attempts) >= MAX_LOGIN_ATTEMPTS:
            retry_after = max(
                1,
                int(LOGIN_WINDOW_SECONDS - (current_time - attempts[0]))
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )


def record_failed_login(client_ip: str):
    current_time = monotonic()

    with login_attempts_lock:
        attempts = login_attempts[client_ip]

        attempts[:] = [
            attempt
            for attempt in attempts
            if current_time - attempt < LOGIN_WINDOW_SECONDS
        ]

        attempts.append(current_time)

        expired_ips = [
            ip for ip, values in login_attempts.items()
            if not values
        ]

        for ip in expired_ips:
            login_attempts.pop(ip, None)


def clear_failed_logins(client_ip: str):
    with login_attempts_lock:
        login_attempts.pop(client_ip, None)


# --------------------------------------------------
# CITIZEN REGISTRATION
# --------------------------------------------------

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db),
):
    email = str(data.email).strip().lower()
    existing_user = db.scalar(
        select(User.id).where(User.email == email)
    )
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    try:
        user = register_citizen(data, db)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from None

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Account created successfully. You can now sign in.",
        "email": user.email,
    }


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@router.post("/login")
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    client_ip = get_client_ip(request)

    check_login_rate_limit(client_ip)

    email = form_data.username.strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if not user or not verify_password(
        form_data.password,
        user.password_hash if user else "",
    ):
        record_failed_login(client_ip)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive.",
        )

    clear_failed_logins(client_ip)

    token = create_access_token(
        user.id,
        user.role,
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 1800,
    }