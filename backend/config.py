import os
from dataclasses import dataclass
from urllib.parse import urlparse

from dotenv import load_dotenv


load_dotenv()


def _as_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _secret(name: str, default: str = "") -> str:
    file_path = os.getenv(f"{name}_FILE", "").strip()
    if file_path:
        try:
            with open(file_path, "r", encoding="utf-8") as secret_file:
                return secret_file.read().strip()
        except OSError as exc:
            raise RuntimeError(f"Unable to read {name}_FILE") from exc
    return os.getenv(name, default).strip()


def _as_int(name: str, default: int, minimum: int, maximum: int) -> int:
    value = int(os.getenv(name, str(default)))
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}")
    return value


@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "development").strip().lower()
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    database_url: str = _secret("DATABASE_URL")
    line_channel_id: str = _secret("LINE_CHANNEL_ID")
    line_channel_secret: str = _secret("LINE_CHANNEL_SECRET")
    line_redirect_uri: str = os.getenv(
        "LINE_REDIRECT_URI",
        "http://localhost:8000/api/v1/auth/line/callback",
    ).strip()
    cookie_secure: bool = _as_bool("COOKIE_SECURE", True)
    session_hours: int = _as_int("SESSION_HOURS", 8, 1, 24)
    session_idle_minutes: int = _as_int("SESSION_IDLE_MINUTES", 30, 5, 240)
    oauth_minutes: int = _as_int("OAUTH_FLOW_MINUTES", 10, 2, 15)
    binding_minutes: int = _as_int("BINDING_FLOW_MINUTES", 10, 2, 15)
    allowed_hosts_raw: str = os.getenv(
        "ALLOWED_HOSTS",
        "localhost,127.0.0.1,testserver",
    )

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def session_cookie_name(self) -> str:
        return "__Host-hcheck_session" if self.cookie_secure else "hcheck_session"

    @property
    def oauth_cookie_name(self) -> str:
        return "__Host-hcheck_oauth" if self.cookie_secure else "hcheck_oauth"

    @property
    def binding_cookie_name(self) -> str:
        return "__Host-hcheck_binding" if self.cookie_secure else "hcheck_binding"

    @property
    def allowed_hosts(self) -> list[str]:
        return [host.strip() for host in self.allowed_hosts_raw.split(",") if host.strip()]

    @property
    def allowed_origins(self) -> set[str]:
        origins = {self.frontend_url}
        redirect = urlparse(self.line_redirect_uri)
        if redirect.scheme and redirect.netloc:
            origins.add(f"{redirect.scheme}://{redirect.netloc}")
        return origins

    def validate(self) -> None:
        if not self.is_production:
            return
        if not self.cookie_secure:
            raise RuntimeError("COOKIE_SECURE must be true in production")
        if not self.frontend_url.startswith("https://"):
            raise RuntimeError("FRONTEND_URL must use HTTPS in production")
        if not self.line_redirect_uri.startswith("https://"):
            raise RuntimeError("LINE_REDIRECT_URI must use HTTPS in production")
        if not self.line_channel_id or not self.line_channel_secret:
            raise RuntimeError("LINE credentials are required in production")
        if not self.database_url:
            raise RuntimeError("DATABASE_URL is required in production")
        if "postgres:postgres" in self.database_url.lower():
            raise RuntimeError("Default PostgreSQL credentials are forbidden in production")
        if not self.allowed_hosts:
            raise RuntimeError("ALLOWED_HOSTS is required in production")
        if not (_secret("EVIDENCE_ENCRYPTION_KEY") or os.getenv("EVIDENCE_ENCRYPTION_KEY_FILE", "").strip()):
            raise RuntimeError("Evidence encryption key is required in production")


settings = Settings()
settings.validate()
