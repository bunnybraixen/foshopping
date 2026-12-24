import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Db, engine
from app.models import LoginSession, Member

COOKIE_NAME = "foshopping_session"
MAX_FAILED_ATTEMPTS = 5
LOCK_TIME = timedelta(minutes=1)

_hasher = PasswordHasher()


def now() -> datetime:
    return datetime.now(UTC)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def check_password(db: Session, member: Member, password: str) -> None:
    """Verify a password, slowing down guessing. `member` must be locked FOR UPDATE."""
    if member.locked_until and member.locked_until > now():
        raise HTTPException(429, "Demasiados intentos. Espera un minuto y prueba de nuevo.")
    if member.password_hash is None or not verify_password(member.password_hash, password):
        member.failed_attempts += 1
        if member.failed_attempts >= MAX_FAILED_ATTEMPTS:
            member.failed_attempts = 0
            member.locked_until = now() + LOCK_TIME
        db.commit()
        raise HTTPException(400, "La contraseña no es correcta.")
    member.failed_attempts = 0
    member.locked_until = None


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


def start_session(db: Session, response: Response, member: Member) -> None:
    db.execute(delete(LoginSession).where(LoginSession.expires_at < now()))
    token = secrets.token_urlsafe(32)
    db.add(
        LoginSession(
            token_hash=_hash_token(token),
            member_id=member.id,
            expires_at=now() + timedelta(days=settings.session_days),
        )
    )
    _set_cookie(response, token)


def end_all_sessions(db: Session, member_id: int) -> None:
    db.execute(delete(LoginSession).where(LoginSession.member_id == member_id))


def end_session(db: Session, response: Response, token: str | None) -> None:
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == _hash_token(token)))
    response.delete_cookie(COOKIE_NAME)


def is_signed_in(token: str | None) -> bool:
    """For long connections: checks with its own short database session."""
    if not token:
        return False
    with Session(engine) as db:
        session = db.get(LoginSession, _hash_token(token))
        return session is not None and session.expires_at > now()


SessionToken = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


def get_optional_member(db: Db, response: Response, token: SessionToken = None) -> Member | None:
    if not token:
        return None
    session = db.get(LoginSession, _hash_token(token))
    if session is None or session.expires_at < now():
        return None
    # Renew at most once a day, so people who use the app never have to sign in again.
    full_life = timedelta(days=settings.session_days)
    if session.expires_at < now() + full_life - timedelta(days=1):
        session.expires_at = now() + full_life
        db.commit()
        _set_cookie(response, token)
    return session.member


OptionalMember = Annotated[Member | None, Depends(get_optional_member)]


def get_current_member(member: OptionalMember) -> Member:
    if member is None:
        raise HTTPException(401, "Tu sesión terminó. Vuelve a entrar.")
    return member


CurrentMember = Annotated[Member, Depends(get_current_member)]


def get_admin(member: CurrentMember) -> Member:
    if not member.is_admin:
        raise HTTPException(403, "Solo el administrador puede hacer esto.")
    return member


AdminMember = Annotated[Member, Depends(get_admin)]
