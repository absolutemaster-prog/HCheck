from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import inspect, text

from config import settings
from database import engine, SessionLocal
from security import constant_time_equal, resolve_session
from routers import campaigns, employee, survey, upload, auth, admin, audit_viewer

REQUIRED_DB_REVISION = "0005_password_login"

app = FastAPI(
    title="HCheck API",
    version="1.0.0",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)

if settings.is_production:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    inspector = inspect(engine)
    required_tables = {"auth_sessions", "oauth_login_states", "account_bindings", "alembic_version"}
    missing_tables = required_tables.difference(inspector.get_table_names())
    personnel_columns = {column["name"] for column in inspector.get_columns("personnel")} if "personnel" in inspector.get_table_names() else set()
    required_personnel_columns = {"role", "password_hash", "password_must_change", "password_failed_attempts", "password_locked_until", "password_changed_at"}
    if missing_tables or not required_personnel_columns.issubset(personnel_columns):
        raise RuntimeError("Database migrations are required before production startup")

    with engine.connect() as connection:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    if revision != REQUIRED_DB_REVISION:
        raise RuntimeError("Database is not at the required Alembic revision")

app.include_router(campaigns.router)
app.include_router(employee.router)
app.include_router(survey.router)
app.include_router(upload.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(audit_viewer.router)

@app.middleware("http")
async def security_middleware(request: Request, call_next):
    unsafe = request.method in {"POST", "PUT", "PATCH", "DELETE"}
    if unsafe and request.url.path.startswith("/api/"):
        if request.headers.get("sec-fetch-site", "").lower() == "cross-site":
            return JSONResponse(status_code=403, content={"detail": "Cross-site request blocked"})

        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") not in settings.allowed_origins:
            return JSONResponse(status_code=403, content={"detail": "Invalid request origin"})

        if request.headers.get("x-hcheck-request") != "XMLHttpRequest":
            return JSONResponse(status_code=403, content={"detail": "Missing request integrity header"})

        raw_session = request.cookies.get(settings.session_cookie_name, "")
        csrf_exempt_paths = {"/api/v1/auth/bind", "/api/v1/auth/password/login"}
        if raw_session and request.url.path not in csrf_exempt_paths:
            db = SessionLocal()
            try:
                session = resolve_session(request, db)
                supplied_csrf = request.headers.get("x-csrf-token", "")
                if not supplied_csrf or not constant_time_equal(supplied_csrf, session.csrf_token):
                    return JSONResponse(status_code=403, content={"detail": "Invalid CSRF token"})
            except Exception as exc:
                if getattr(exc, "status_code", None) == 401:
                    return JSONResponse(status_code=401, content={"detail": "Session expired"})
                raise
            finally:
                db.close()

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if settings.cookie_secure:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.get("/health/live", include_in_schema=False)
def health_live():
    return {"status": "ok"}


@app.get("/health/ready", include_in_schema=False)
def health_ready():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    if revision != REQUIRED_DB_REVISION:
        return JSONResponse(status_code=503, content={"status": "not_ready"})
    return {"status": "ready"}


@app.get("/")
def root():
    return {"message": "HCheck API is running", "docs": "/docs"}
