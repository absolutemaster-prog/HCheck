import base64
import hashlib
from datetime import timedelta
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from audit import add_audit_event
from config import settings
from database import get_db
from models import AccountBinding, AuthSession, OAuthLoginState, Personnel
from schemas import AuthResponse, LineBindRequest, PasswordChangeRequest, PasswordLoginRequest
from security import (
    constant_time_equal,
    create_session,
    delete_session_cookie,
    get_current_session,
    get_current_user,
    hash_password,
    hash_secret,
    random_token,
    set_session_cookie,
    utcnow,
    verify_password,
)


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

LINE_AUTH_URL = "https://access.line.me/oauth2/v2.1/authorize"
LINE_TOKEN_URL = "https://api.line.me/oauth2/v2.1/token"
LINE_VERIFY_URL = "https://api.line.me/oauth2/v2.1/verify"
_DUMMY_PASSWORD_HASH = hash_password(random_token(32))
_MAX_PASSWORD_ATTEMPTS = 5
_PASSWORD_LOCK_MINUTES = 15


def _password_is_strong(password: str) -> bool:
    return (
        len(password) >= 12
        and any(ch.islower() for ch in password)
        and any(ch.isupper() for ch in password)
        and any(ch.isdigit() for ch in password)
    )


def _set_private_cookie(response: Response, name: str, value: str, max_age: int) -> None:
    response.set_cookie(
        key=name,
        value=value,
        max_age=max_age,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _delete_private_cookie(response: Response, name: str) -> None:
    response.delete_cookie(
        key=name,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _auth_response(user: Personnel, session: AuthSession) -> AuthResponse:
    return AuthResponse(
        id=user.id,
        employee_id=user.employee_id,
        full_name=user.full_name,
        role=user.role,
        csrf_token=session.csrf_token,
        password_must_change=bool(user.password_must_change),
    )


@router.post("/password/login", response_model=AuthResponse)
def password_login(
    data: PasswordLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    employee_id = data.employee_id.strip()
    # Serialize authentication attempts per account. This prevents concurrent
    # failures from losing counter increments and concurrent successful logins
    # from creating more than one active session.
    user = (
        db.query(Personnel)
        .filter(Personnel.employee_id == employee_id)
        .with_for_update()
        .first()
    )
    now = utcnow()

    if user and user.password_locked_until and user.password_locked_until > now:
        # Keep locked-account response timing close to a normal password check
        # and return the same public error to avoid account enumeration.
        verify_password(data.password, _DUMMY_PASSWORD_HASH)
        add_audit_event(
            db,
            action="auth.login",
            outcome="failure",
            target=user,
            target_employee_id=employee_id,
            object_type="password",
            metadata={"reason": "temporarily_locked"},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid employee ID or password")

    encoded = user.password_hash if user and user.password_hash else _DUMMY_PASSWORD_HASH
    valid = verify_password(data.password, encoded)
    if not user or not user.password_hash or not valid:
        if user and user.password_hash:
            user.password_failed_attempts = (user.password_failed_attempts or 0) + 1
            if user.password_failed_attempts >= _MAX_PASSWORD_ATTEMPTS:
                user.password_locked_until = now + timedelta(minutes=_PASSWORD_LOCK_MINUTES)
        add_audit_event(
            db,
            action="auth.login",
            outcome="failure",
            target=user,
            target_employee_id=employee_id,
            object_type="password",
            metadata={"reason": "invalid_credentials"},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid employee ID or password")

    user.password_failed_attempts = 0
    user.password_locked_until = None
    session, raw_session = create_session(db, user)
    add_audit_event(
        db,
        action="auth.login",
        outcome="success",
        actor=user,
        target=user,
        object_type="password",
    )
    db.commit()
    set_session_cookie(response, raw_session)
    response.headers["Cache-Control"] = "no-store"
    return _auth_response(user, session)


@router.post("/password/change", response_model=AuthResponse)
def change_password(
    data: PasswordChangeRequest,
    session: AuthSession = Depends(get_current_session),
    user: Personnel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Serialize password changes with login and administrator resets, and refresh
    # the identity-map entry after waiting for a concurrent transaction.
    user = (
        db.query(Personnel)
        .filter(Personnel.id == user.id)
        .populate_existing()
        .with_for_update()
        .one()
    )
    if not verify_password(data.current_password, user.password_hash):
        add_audit_event(
            db,
            action="auth.password_change",
            outcome="failure",
            actor=user,
            target=user,
            object_type="password",
            metadata={"reason": "invalid_current_password"},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if not _password_is_strong(data.new_password):
        raise HTTPException(
            status_code=400,
            detail="New password must be at least 12 characters and include uppercase, lowercase, and a number",
        )
    if verify_password(data.new_password, user.password_hash):
        raise HTTPException(status_code=400, detail="New password must be different from the current password")

    user.password_hash = hash_password(data.new_password)
    user.password_must_change = False
    user.password_failed_attempts = 0
    user.password_locked_until = None
    user.password_changed_at = utcnow()
    revoked_count = db.query(AuthSession).filter(
        AuthSession.personnel_id == user.id,
        AuthSession.id != session.id,
        AuthSession.revoked_at.is_(None),
    ).update({AuthSession.revoked_at: utcnow()}, synchronize_session=False)
    if revoked_count:
        add_audit_event(
            db,
            action="auth.session_revoke",
            outcome="success",
            actor=user,
            target=user,
            object_type="auth_session",
            metadata={"reason": "password_change", "revoked_count": revoked_count},
        )
    add_audit_event(
        db,
        action="auth.password_change",
        outcome="success",
        actor=user,
        target=user,
        object_type="password",
    )
    db.commit()
    db.refresh(user)
    return _auth_response(user, session)


@router.get("/line")
def line_login(db: Session = Depends(get_db)):
    if not settings.line_channel_id or not settings.line_channel_secret:
        raise HTTPException(status_code=503, detail="LINE Login is not configured")

    now = utcnow()
    db.query(OAuthLoginState).filter(OAuthLoginState.expires_at <= now).delete(
        synchronize_session=False
    )

    flow_token = random_token(32)
    state = random_token(32)
    nonce = random_token(32)
    code_verifier = random_token(64)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")

    db.add(
        OAuthLoginState(
            flow_hash=hash_secret(flow_token),
            state_hash=hash_secret(state),
            nonce=nonce,
            code_verifier=code_verifier,
            expires_at=now + timedelta(minutes=settings.oauth_minutes),
        )
    )
    db.commit()

    params = urlencode(
        {
            "response_type": "code",
            "client_id": settings.line_channel_id,
            "redirect_uri": settings.line_redirect_uri,
            "state": state,
            "scope": "profile openid",
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )
    response = RedirectResponse(f"{LINE_AUTH_URL}?{params}", status_code=302)
    _set_private_cookie(
        response,
        settings.oauth_cookie_name,
        flow_token,
        settings.oauth_minutes * 60,
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/line/callback")
async def line_callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    db: Session = Depends(get_db),
):
    flow_token = request.cookies.get(settings.oauth_cookie_name, "")
    if error:
        add_audit_event(db, action="auth.login", outcome="failure", object_type="line_oauth", metadata={"reason": "cancelled"})
        db.commit()
        raise HTTPException(status_code=400, detail="LINE Login was cancelled")
    if not code or not state or not flow_token:
        add_audit_event(db, action="auth.login", outcome="failure", object_type="line_oauth", metadata={"reason": "invalid_callback"})
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid LINE Login response")

    login_state = (
        db.query(OAuthLoginState)
        .filter(OAuthLoginState.flow_hash == hash_secret(flow_token))
        .first()
    )
    now = utcnow()
    if (
        not login_state
        or login_state.expires_at <= now
        or not constant_time_equal(login_state.state_hash, hash_secret(state))
    ):
        add_audit_event(
            db,
            action="auth.login",
            outcome="failure",
            object_type="line_oauth",
            metadata={"reason": "invalid_or_expired_state"},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="LINE Login session expired or invalid")

    nonce = login_state.nonce
    code_verifier = login_state.code_verifier

    # Consume before contacting LINE so parallel callback replays cannot both win.
    db.delete(login_state)
    db.commit()

    timeout = httpx.Timeout(10.0, connect=5.0)
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            token_res = await client.post(
                LINE_TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": settings.line_redirect_uri,
                    "client_id": settings.line_channel_id,
                    "client_secret": settings.line_channel_secret,
                    "code_verifier": code_verifier,
                },
            )
            token_res.raise_for_status()
            token_data = token_res.json()
            id_token = token_data.get("id_token", "")
            if not id_token:
                raise ValueError("Missing ID token")

            verify_res = await client.post(
                LINE_VERIFY_URL,
                data={
                    "id_token": id_token,
                    "client_id": settings.line_channel_id,
                    "nonce": nonce,
                },
            )
            verify_res.raise_for_status()
            identity = verify_res.json()
    except (httpx.HTTPError, ValueError):
        add_audit_event(
            db,
            action="auth.login",
            outcome="failure",
            object_type="line_oauth",
            metadata={"reason": "provider_verification_failed"},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="Unable to verify LINE identity")

    line_user_id = identity.get("sub", "")
    if not line_user_id:
        add_audit_event(
            db,
            action="auth.login",
            outcome="failure",
            object_type="line_oauth",
            metadata={"reason": "invalid_identity"},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid LINE identity")

    user = db.query(Personnel).filter(Personnel.line_user_id == line_user_id).first()
    if user:
        session, raw_session = create_session(db, user)
        add_audit_event(
            db,
            action="auth.login",
            outcome="success",
            actor=user,
            target=user,
            object_type="line_oauth",
        )
        db.commit()
        destination = "/admin/dashboard" if user.role == "admin" else "/audit" if user.role == "auditor" else "/me"
        response = RedirectResponse(f"{settings.frontend_url}{destination}", status_code=303)
        set_session_cookie(response, raw_session)
    else:
        db.query(AccountBinding).filter(AccountBinding.expires_at <= now).delete(
            synchronize_session=False
        )
        db.query(AccountBinding).filter(
            AccountBinding.line_user_id == line_user_id
        ).delete(synchronize_session=False)
        binding_token = random_token(48)
        db.add(
            AccountBinding(
                ticket_hash=hash_secret(binding_token),
                line_user_id=line_user_id,
                expires_at=now + timedelta(minutes=settings.binding_minutes),
            )
        )
        add_audit_event(
            db,
            action="auth.binding",
            outcome="pending",
            object_type="account_binding",
            metadata={"reason": "identity_not_bound"},
        )
        db.commit()
        response = RedirectResponse(f"{settings.frontend_url}/bind", status_code=303)
        _set_private_cookie(
            response,
            settings.binding_cookie_name,
            binding_token,
            settings.binding_minutes * 60,
        )
        delete_session_cookie(response)

    _delete_private_cookie(response, settings.oauth_cookie_name)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.post("/bind", response_model=AuthResponse)
def bind_account(
    data: LineBindRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    raw_ticket = request.cookies.get(settings.binding_cookie_name, "")
    binding = None
    if raw_ticket:
        binding = (
            db.query(AccountBinding)
            .filter(AccountBinding.ticket_hash == hash_secret(raw_ticket))
            .first()
        )

    now = utcnow()
    if not binding or binding.expires_at <= now or binding.attempts >= 5:
        add_audit_event(
            db,
            action="auth.binding",
            outcome="failure",
            target_employee_id=data.employee_id.strip(),
            object_type="account_binding",
            metadata={"reason": "expired_invalid_or_locked"},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="Binding session expired or invalid")

    binding.attempts += 1
    user = (
        db.query(Personnel)
        .filter(
            Personnel.employee_id == data.employee_id.strip(),
            Personnel.phone_number == data.phone_number.strip(),
            Personnel.id_card_last4 == data.id_card_last4,
        )
        .first()
    )

    if not user or (user.line_user_id and user.line_user_id != binding.line_user_id):
        add_audit_event(
            db,
            action="auth.binding",
            outcome="failure",
            target=user,
            target_employee_id=data.employee_id.strip(),
            object_type="account_binding",
            metadata={"reason": "identity_mismatch", "attempt": binding.attempts},
        )
        db.commit()
        raise HTTPException(status_code=400, detail="Unable to verify account information")

    user.line_user_id = binding.line_user_id
    db.delete(binding)
    db.commit()

    session, raw_session = create_session(db, user)
    add_audit_event(
        db,
        action="auth.binding",
        outcome="success",
        actor=user,
        target=user,
        object_type="account_binding",
    )
    db.commit()
    set_session_cookie(response, raw_session)
    _delete_private_cookie(response, settings.binding_cookie_name)
    response.headers["Cache-Control"] = "no-store"
    return _auth_response(user, session)


@router.get("/me", response_model=AuthResponse)
def get_me(
    session: AuthSession = Depends(get_current_session),
    user: Personnel = Depends(get_current_user),
):
    return _auth_response(user, session)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db),
):
    session.revoked_at = utcnow()
    user = db.query(Personnel).filter(Personnel.id == session.personnel_id).first()
    add_audit_event(
        db,
        action="auth.logout",
        outcome="success",
        actor=user,
        target=user,
        object_type="auth_session",
        object_id=session.id,
    )
    add_audit_event(
        db,
        action="auth.session_revoke",
        outcome="success",
        actor=user,
        target=user,
        object_type="auth_session",
        object_id=session.id,
        metadata={"reason": "logout", "revoked_count": 1},
    )
    db.commit()
    delete_session_cookie(response)
    response.headers["Cache-Control"] = "no-store"
    response.status_code = status.HTTP_204_NO_CONTENT
