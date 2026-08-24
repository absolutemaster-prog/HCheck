"""Create ignored, local-only staging secrets and a self-signed TLS certificate."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import ipaddress
import os
import secrets
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
SECRETS_DIR = ROOT / "secrets"
TLS_DIR = ROOT / "tls"


def write_private(path: Path, content: str) -> None:
    if path.exists():
        content = path.read_text(encoding="utf-8").strip()
    path.write_bytes((content.rstrip("\r\n") + "\n").encode("utf-8"))
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def require_line_credentials() -> tuple[str, str]:
    values = dotenv_values(ROOT / "backend" / ".env")
    channel_id = (values.get("LINE_CHANNEL_ID") or "").strip()
    channel_secret = (values.get("LINE_CHANNEL_SECRET") or "").strip()
    if not channel_id or not channel_secret:
        raise RuntimeError(
            "LINE staging credentials are missing from backend/.env; "
            "add them locally before preparing staging."
        )
    return channel_id, channel_secret


def prepare_secrets() -> None:
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    channel_id, channel_secret = require_line_credentials()

    password_path = SECRETS_DIR / "postgres_password.txt"
    if password_path.exists():
        postgres_password = password_path.read_text(encoding="utf-8").strip()
    else:
        postgres_password = secrets.token_hex(32)
        write_private(password_path, postgres_password)

    write_private(
        SECRETS_DIR / "database_url.txt",
        f"postgresql://hcheck_app:{postgres_password}@postgres:5432/hcheck",
    )
    write_private(SECRETS_DIR / "line_channel_id.txt", channel_id)
    write_private(SECRETS_DIR / "line_channel_secret.txt", channel_secret)
    write_private(
        SECRETS_DIR / "evidence_key.txt",
        base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii"),
    )
    write_private(SECRETS_DIR / "restic_password.txt", secrets.token_hex(32))


def prepare_tls(hostname: str) -> None:
    TLS_DIR.mkdir(parents=True, exist_ok=True)
    cert_path = TLS_DIR / "fullchain.pem"
    key_path = TLS_DIR / "privkey.pem"
    if cert_path.exists() and key_path.exists():
        return

    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    subject = issuer = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, hostname)]
    )
    now = dt.datetime.now(dt.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=30))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName(hostname),
                    x509.DNSName("localhost"),
                    x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
                ]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    write_private(
        key_path,
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ).decode("ascii"),
    )
    write_private(cert_path, cert.public_bytes(serialization.Encoding.PEM).decode("ascii"))


def prepare_env(hostname: str) -> None:
    path = ROOT / ".env.production"
    if path.exists():
        return
    path.write_bytes(
        (
            f"PUBLIC_HOST={hostname}\n"
            f"PUBLIC_ORIGIN=https://{hostname}:8443\n"
            "HTTP_PORT=8080\n"
            "HTTPS_PORT=8443\n"
            "BACKUP_INTERVAL_SECONDS=86400\n"
        ).encode("utf-8")
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hostname", default="hcheck.localhost")
    args = parser.parse_args()
    prepare_secrets()
    prepare_tls(args.hostname)
    prepare_env(args.hostname)
    print("Local staging material is ready (values were not displayed).")


if __name__ == "__main__":
    main()
