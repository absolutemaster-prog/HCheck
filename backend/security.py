import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from audit import add_audit_event
from config import settings
from database import get_db
from models import AuthSession, Personnel


def utcnow() -> datetime:
    return datetime.utcnow()


def random_token(size: int = 32) -> str:
    return secrets.token_urlsafe(size)


def hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def constant_time_equal(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


_PASSWORD_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PASSWORD_ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        _PASSWORD_ITERATIONS,
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str | None) -> bool:
    if not encoded:
        return False
    try:
        algorithm, iterations_raw, salt_raw, digest_raw = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_raw)
        salt = base64.urlsafe_b64decode(salt_raw.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_raw.encode("ascii"))
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def create_session(db: Session, personnel: Personnel) -> tuple[AuthSession, str]:
    now = utcnow()
    raw_token = random_token(48)
    csrf_token = random_token(32)

    # Sensitive application: one active browser session per account. A fresh
    # login revokes older sessions and limits the usefulness of a stolen cookie.
    # Lock the account row so concurrent logins cannot both observe zero active
    # sessions and create two valid sessions.
    db.query(Personnel).filter(Personnel.id == personnel.id).with_for_update().one()
    revoked_count = db.query(AuthSession).filter(
        AuthSession.personnel_id == personnel.id,
        AuthSession.revoked_at.is_(None),
    ).update({AuthSession.revoked_at: now}, synchronize_session=False)
    if revoked_count:
        add_audit_event(
            db,
            action="auth.session_revoke",
            outcome="success",
            actor=personnel,
            target=personnel,
            object_type="auth_session",
            metadata={"reason": "new_login", "revoked_count": revoked_count},
        )

    session = AuthSession(
        token_hash=hash_secret(raw_token),
        csrf_token=csrf_token,
        personnel_id=personnel.id,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(hours=settings.session_hours),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session, raw_token


def set_session_cookie(response, raw_token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        max_age=settings.session_hours * 60 * 60,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def delete_session_cookie(response) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def resolve_session(request: Request, db: Session) -> AuthSession:
    raw_token = request.cookies.get(settings.session_cookie_name, "")
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    session = (
        db.query(AuthSession)
        .filter(AuthSession.token_hash == hash_secret(raw_token))
        .first()
    )
    now = utcnow()
    idle_cutoff = now - timedelta(minutes=settings.session_idle_minutes)
    if (
        not session
        or session.revoked_at is not None
        or session.expires_at <= now
        or session.last_seen_at < idle_cutoff
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")

    if session.last_seen_at < now - timedelta(minutes=5):
        session.last_seen_at = now
        db.commit()
    return session


def get_current_session(request: Request, db: Session = Depends(get_db)) -> AuthSession:
    return resolve_session(request, db)


def get_current_user(
    session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> Personnel:
    user = db.query(Personnel).filter(Personnel.id == session.personnel_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable")
    return user


def require_password_ready(user: Personnel = Depends(get_current_user)) -> Personnel:
    if user.password_must_change:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PASSWORD_CHANGE_REQUIRED",
        )
    return user


def require_member(user: Personnel = Depends(require_password_ready)) -> Personnel:
    if user.role not in {"employee", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Employee access required")
    return user


def require_admin(user: Personnel = Depends(require_password_ready)) -> Personnel:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required")
    return user


def require_auditor(user: Personnel = Depends(require_password_ready)) -> Personnel:
    if user.role != "auditor":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Auditor access required")
    return user
