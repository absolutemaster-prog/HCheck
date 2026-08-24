import base64
import os
import shutil
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

import main
from config import settings
from database import SessionLocal, engine
from evidence_storage import EvidenceStorage
from audit import add_audit_event
from models import AccountBinding, AuditEvent, AuthSession, OAuthLoginState, Personnel, VaccinationRecord
from routers import upload
from security import create_session, hash_password, hash_secret, random_token, utcnow


class _FakeLineResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _FakeLineClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, data=None):
        if url.endswith("/token"):
            return _FakeLineResponse({"id_token": "signed-id-token"})
        return _FakeLineResponse({"sub": "LINE-INTEGRATION-USER"})


class PostgresSecurityIntegrationTests(unittest.TestCase):
    """HTTP-boundary security tests backed by a real, disposable PostgreSQL DB."""

    @classmethod
    def setUpClass(cls):
        db_name = engine.url.database or ""
        if "test" not in db_name.lower():
            raise RuntimeError(
                f"Refusing destructive integration tests against non-test database: {db_name!r}"
            )
        cls._storage_temp = tempfile.TemporaryDirectory()
        os.environ["EVIDENCE_STORAGE_DIR"] = cls._storage_temp.name
        os.environ["EVIDENCE_ENCRYPTION_KEY"] = base64.urlsafe_b64encode(b"hcheck-test-encryption-key-32byt"[:32]).decode("ascii")
        cls.upload_dir = Path(cls._storage_temp.name)

    def setUp(self):
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    TRUNCATE TABLE
                        account_bindings,
                        oauth_login_states,
                        auth_sessions,
                        vaccine_survey_responses,
                        vaccination_records,
                        immunity_records,
                        vaccine_campaigns,
                        personnel
                    RESTART IDENTITY CASCADE
                    """
                )
            )
        if self.upload_dir.exists():
            shutil.rmtree(self.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.client = TestClient(main.app)

    def tearDown(self):
        self.client.close()
        if self.upload_dir.exists():
            shutil.rmtree(self.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def _user(self, employee_id: str, *, role: str = "employee", line_user_id=None):
        db = SessionLocal()
        try:
            user = Personnel(
                employee_id=employee_id,
                full_name=f"Test {employee_id}",
                position="Tester",
                department="QA",
                phone_number=f"081000{employee_id[-4:].zfill(4)}",
                id_card_last4=employee_id[-4:].zfill(4),
                line_user_id=line_user_id,
                role=role,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            db.expunge(user)
            return user
        finally:
            db.close()

    def _session(self, user: Personnel):
        db = SessionLocal()
        try:
            attached = db.query(Personnel).filter(Personnel.id == user.id).one()
            session, raw = create_session(db, attached)
            csrf = session.csrf_token
            return raw, csrf
        finally:
            db.close()

    def _client_for(self, user: Personnel):
        raw, csrf = self._session(user)
        client = TestClient(main.app)
        client.cookies.set(settings.session_cookie_name, raw)
        return client, raw, csrf

    @staticmethod
    def _unsafe_headers(csrf=None):
        headers = {"X-HCheck-Request": "XMLHttpRequest"}
        if csrf is not None:
            headers["X-CSRF-Token"] = csrf
        return headers

    def _vaccination(self, user: Personnel, *, evidence_file_url=None):
        db = SessionLocal()
        try:
            record = VaccinationRecord(
                employee_id=user.id,
                vaccine_name="Influenza",
                dose_number=1,
                date_administered=utcnow().date(),
                source="Self Report",
                is_verified=False,
                evidence_file_url=evidence_file_url,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            db.expunge(record)
            return record
        finally:
            db.close()

    def test_oauth_wrong_state_is_rejected(self):
        flow = random_token(32)
        state = random_token(32)
        db = SessionLocal()
        try:
            db.add(
                OAuthLoginState(
                    flow_hash=hash_secret(flow),
                    state_hash=hash_secret(state),
                    nonce="nonce",
                    code_verifier="verifier",
                    expires_at=utcnow() + timedelta(minutes=5),
                )
            )
            db.commit()
        finally:
            db.close()

        self.client.cookies.set(settings.oauth_cookie_name, flow)
        response = self.client.get(
            "/api/v1/auth/line/callback?code=test-code&state=wrong-state",
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 400)

    def test_oauth_state_cannot_be_reused(self):
        flow = random_token(32)
        state = random_token(32)
        db = SessionLocal()
        try:
            db.add(
                OAuthLoginState(
                    flow_hash=hash_secret(flow),
                    state_hash=hash_secret(state),
                    nonce="nonce",
                    code_verifier="verifier",
                    expires_at=utcnow() + timedelta(minutes=5),
                )
            )
            db.commit()
        finally:
            db.close()

        with patch("routers.auth.httpx.AsyncClient", _FakeLineClient):
            first = TestClient(main.app)
            first.cookies.set(settings.oauth_cookie_name, flow)
            response = first.get(
                f"/api/v1/auth/line/callback?code=test-code&state={state}",
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 303)
            first.close()

            replay = TestClient(main.app)
            replay.cookies.set(settings.oauth_cookie_name, flow)
            response = replay.get(
                f"/api/v1/auth/line/callback?code=test-code&state={state}",
                follow_redirects=False,
            )
            self.assertEqual(response.status_code, 400)
            replay.close()

    def test_binding_ticket_expired_and_reuse_are_rejected(self):
        user = self._user("E1001")
        expired_ticket = random_token(32)
        db = SessionLocal()
        try:
            db.add(
                AccountBinding(
                    ticket_hash=hash_secret(expired_ticket),
                    line_user_id="LINE-EXPIRED",
                    attempts=0,
                    expires_at=utcnow() - timedelta(seconds=1),
                )
            )
            db.commit()
        finally:
            db.close()

        expired = TestClient(main.app)
        expired.cookies.set(settings.binding_cookie_name, expired_ticket)
        payload = {
            "employee_id": user.employee_id,
            "phone_number": user.phone_number,
            "id_card_last4": user.id_card_last4,
        }
        response = expired.post("/api/v1/auth/bind", json=payload, headers=self._unsafe_headers())
        self.assertEqual(response.status_code, 400)
        expired.close()

        ticket = random_token(32)
        db = SessionLocal()
        try:
            db.add(
                AccountBinding(
                    ticket_hash=hash_secret(ticket),
                    line_user_id="LINE-BOUND",
                    attempts=0,
                    expires_at=utcnow() + timedelta(minutes=5),
                )
            )
            db.commit()
        finally:
            db.close()

        first = TestClient(main.app)
        first.cookies.set(settings.binding_cookie_name, ticket)
        response = first.post("/api/v1/auth/bind", json=payload, headers=self._unsafe_headers())
        self.assertEqual(response.status_code, 200)
        first.close()

        replay = TestClient(main.app)
        replay.cookies.set(settings.binding_cookie_name, ticket)
        response = replay.post("/api/v1/auth/bind", json=payload, headers=self._unsafe_headers())
        self.assertEqual(response.status_code, 400)
        replay.close()

    def test_binding_is_locked_after_five_failed_attempts(self):
        user = self._user("E1002")
        ticket = random_token(32)
        db = SessionLocal()
        try:
            db.add(
                AccountBinding(
                    ticket_hash=hash_secret(ticket),
                    line_user_id="LINE-LOCKED",
                    attempts=4,
                    expires_at=utcnow() + timedelta(minutes=5),
                )
            )
            db.commit()
        finally:
            db.close()

        client = TestClient(main.app)
        client.cookies.set(settings.binding_cookie_name, ticket)
        bad_payload = {
            "employee_id": user.employee_id,
            "phone_number": "0899999999",
            "id_card_last4": user.id_card_last4,
        }
        first = client.post("/api/v1/auth/bind", json=bad_payload, headers=self._unsafe_headers())
        second = client.post("/api/v1/auth/bind", json=bad_payload, headers=self._unsafe_headers())
        self.assertEqual(first.status_code, 400)
        self.assertEqual(second.status_code, 400)
        db = SessionLocal()
        try:
            binding = db.query(AccountBinding).filter(AccountBinding.ticket_hash == hash_secret(ticket)).one()
            self.assertEqual(binding.attempts, 5)
        finally:
            db.close()
        client.close()

    def test_expired_session_and_logged_out_session_cannot_be_reused(self):
        user = self._user("E1003")
        raw, csrf = self._session(user)
        db = SessionLocal()
        try:
            session = db.query(AuthSession).filter(AuthSession.token_hash == hash_secret(raw)).one()
            session.expires_at = utcnow() - timedelta(seconds=1)
            db.commit()
        finally:
            db.close()

        expired = TestClient(main.app)
        expired.cookies.set(settings.session_cookie_name, raw)
        self.assertEqual(expired.get("/api/v1/auth/me").status_code, 401)
        expired.close()

        raw, csrf = self._session(user)
        active = TestClient(main.app)
        active.cookies.set(settings.session_cookie_name, raw)
        logout = active.post("/api/v1/auth/logout", headers=self._unsafe_headers(csrf))
        self.assertEqual(logout.status_code, 204)
        active.close()

        reused = TestClient(main.app)
        reused.cookies.set(settings.session_cookie_name, raw)
        self.assertEqual(reused.get("/api/v1/auth/me").status_code, 401)
        reused.close()

    def test_new_login_revokes_old_session(self):
        user = self._user("E1004")
        old_raw, _ = self._session(user)
        new_raw, _ = self._session(user)

        old_client = TestClient(main.app)
        old_client.cookies.set(settings.session_cookie_name, old_raw)
        self.assertEqual(old_client.get("/api/v1/auth/me").status_code, 401)
        old_client.close()

        new_client = TestClient(main.app)
        new_client.cookies.set(settings.session_cookie_name, new_raw)
        self.assertEqual(new_client.get("/api/v1/auth/me").status_code, 200)
        new_client.close()

    def test_concurrent_password_attempts_are_serialized(self):
        user = self._user("E1006")
        password = "TemporaryPass123"
        db = SessionLocal()
        try:
            attached = db.query(Personnel).filter(Personnel.id == user.id).one()
            attached.password_hash = hash_password(password)
            attached.password_must_change = True
            db.commit()
        finally:
            db.close()

        def concurrent_logins(candidate, count):
            barrier = threading.Barrier(count)

            def attempt(_):
                client = TestClient(main.app)
                try:
                    barrier.wait(timeout=10)
                    response = client.post(
                        "/api/v1/auth/password/login",
                        json={"employee_id": user.employee_id, "password": candidate},
                        headers=self._unsafe_headers(),
                    )
                    return response.status_code
                finally:
                    client.close()

            with ThreadPoolExecutor(max_workers=count) as executor:
                return list(executor.map(attempt, range(count)))

        self.assertEqual(concurrent_logins("WrongPassword123", 5), [401] * 5)
        db = SessionLocal()
        try:
            attached = db.query(Personnel).filter(Personnel.id == user.id).one()
            self.assertEqual(attached.password_failed_attempts, 5)
            self.assertGreater(attached.password_locked_until, utcnow())
            attached.password_failed_attempts = 0
            attached.password_locked_until = None
            db.commit()
        finally:
            db.close()

        self.assertEqual(concurrent_logins(password, 2), [200] * 2)
        db = SessionLocal()
        try:
            active_sessions = db.query(AuthSession).filter(
                AuthSession.personnel_id == user.id,
                AuthSession.revoked_at.is_(None),
            ).count()
            self.assertEqual(active_sessions, 1)
        finally:
            db.close()

    def test_password_change_revokes_other_sessions(self):
        user = self._user("E1007")
        temporary_password = "TemporaryPass123"
        client = TestClient(main.app, base_url="https://testserver")
        db = SessionLocal()
        try:
            attached = db.query(Personnel).filter(Personnel.id == user.id).one()
            attached.password_hash = hash_password(temporary_password)
            attached.password_must_change = True
            db.commit()
        finally:
            db.close()

        login = client.post(
            "/api/v1/auth/password/login",
            json={"employee_id": user.employee_id, "password": temporary_password},
            headers=self._unsafe_headers(),
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.json()["password_must_change"])
        csrf = login.json()["csrf_token"]

        other_raw = random_token(48)
        db = SessionLocal()
        try:
            db.add(
                AuthSession(
                    token_hash=hash_secret(other_raw),
                    csrf_token=random_token(32),
                    personnel_id=user.id,
                    created_at=utcnow(),
                    last_seen_at=utcnow(),
                    expires_at=utcnow() + timedelta(hours=1),
                )
            )
            db.commit()
        finally:
            db.close()

        blocked = client.get("/api/v1/employee/me")
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.json()["detail"], "PASSWORD_CHANGE_REQUIRED")

        changed = client.post(
            "/api/v1/auth/password/change",
            json={
                "current_password": temporary_password,
                "new_password": "ReplacementPass456",
            },
            headers=self._unsafe_headers(csrf),
        )
        self.assertEqual(changed.status_code, 200)
        self.assertFalse(changed.json()["password_must_change"])
        self.assertEqual(client.get("/api/v1/employee/me").status_code, 200)

        other = TestClient(main.app)
        other.cookies.set(settings.session_cookie_name, other_raw)
        self.assertEqual(other.get("/api/v1/auth/me").status_code, 401)
        other.close()
        client.close()

    def test_csrf_missing_or_wrong_is_403(self):
        user = self._user("E1005")
        client, _, csrf = self._client_for(user)
        payload = {
            "vaccine_name": "Influenza",
            "dose_number": 1,
            "date_administered": "2026-08-24",
        }
        missing = client.post(
            "/api/v1/employee/me/report/vaccination",
            json=payload,
            headers=self._unsafe_headers(),
        )
        wrong = client.post(
            "/api/v1/employee/me/report/vaccination",
            json=payload,
            headers=self._unsafe_headers("wrong-token"),
        )
        valid = client.post(
            "/api/v1/employee/me/report/vaccination",
            json=payload,
            headers=self._unsafe_headers(csrf),
        )
        self.assertEqual(missing.status_code, 403)
        self.assertEqual(wrong.status_code, 403)
        self.assertEqual(valid.status_code, 201)
        client.close()

    def test_authorization_matrix(self):
        employee_a = self._user("E1101")
        employee_b = self._user("E1102")
        admin = self._user("A1103", role="admin")

        anonymous = TestClient(main.app)
        self.assertEqual(anonymous.get("/api/v1/employee/me").status_code, 401)
        self.assertEqual(anonymous.get(f"/api/v1/employee/{employee_b.employee_id}").status_code, 401)
        self.assertEqual(anonymous.get("/api/v1/admin/dashboard").status_code, 401)
        anonymous.close()

        emp, _, _ = self._client_for(employee_a)
        self.assertEqual(emp.get("/api/v1/employee/me").status_code, 200)
        self.assertEqual(emp.get(f"/api/v1/employee/{employee_b.employee_id}").status_code, 403)
        self.assertEqual(emp.get("/api/v1/admin/dashboard").status_code, 403)
        emp.close()

        adm, _, _ = self._client_for(admin)
        self.assertEqual(adm.get("/api/v1/employee/me").status_code, 200)
        self.assertEqual(adm.get(f"/api/v1/employee/{employee_b.employee_id}").status_code, 200)
        self.assertEqual(adm.get("/api/v1/admin/dashboard").status_code, 200)
        adm.close()

    def test_auditor_can_only_read_audit_viewer(self):
        employee = self._user("E1151")
        admin = self._user("A1152", role="admin")
        auditor = self._user("U1153", role="auditor")

        db = SessionLocal()
        try:
            add_audit_event(
                db,
                action="health.profile_view",
                outcome="success",
                actor=admin,
                target=employee,
                object_type="employee_profile",
            )
            db.commit()
        finally:
            db.close()

        auditor_client, _, auditor_csrf = self._client_for(auditor)
        employee_client, _, _ = self._client_for(employee)
        admin_client, _, _ = self._client_for(admin)

        response = auditor_client.get("/api/v1/audit/events")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["total"], 1)
        first = response.json()["items"][0]
        self.assertNotIn("actor_personnel_id", first)
        self.assertNotIn("target_personnel_id", first)

        self.assertEqual(employee_client.get("/api/v1/audit/events").status_code, 403)
        self.assertEqual(admin_client.get("/api/v1/audit/events").status_code, 403)
        self.assertEqual(auditor_client.get("/api/v1/employee/me").status_code, 403)
        self.assertEqual(auditor_client.get("/api/v1/campaigns/").status_code, 403)
        self.assertEqual(
            auditor_client.post(
                "/api/v1/audit/events",
                json={},
                headers=self._unsafe_headers(auditor_csrf),
            ).status_code,
            405,
        )

        auditor_client.close()
        employee_client.close()
        admin_client.close()

    def test_employee_cannot_modify_other_employees_record(self):
        employee_a = self._user("E1201")
        employee_b = self._user("E1202")
        record = self._vaccination(employee_b)
        client, _, csrf = self._client_for(employee_a)
        response = client.post(
            "/api/v1/upload/evidence",
            data={"record_type": "vaccination", "record_id": str(record.id)},
            files={"file": ("proof.png", b"\x89PNG\r\n\x1a\nvalid", "image/png")},
            headers=self._unsafe_headers(csrf),
        )
        self.assertEqual(response.status_code, 403)
        client.close()

    def test_private_evidence_access_is_owner_or_admin_only(self):
        employee_a = self._user("E1301")
        employee_b = self._user("E1302")
        admin = self._user("A1303", role="admin")
        original = b"\x89PNG\r\n\x1a\nprivate-evidence"
        storage_id = EvidenceStorage.from_env().put(original)
        file_url = f"/api/v1/upload/files/{storage_id}"
        self._vaccination(employee_b, evidence_file_url=file_url)
        encrypted = (self.upload_dir / f"{storage_id}.bin").read_bytes()
        self.assertNotIn(original, encrypted)

        outsider, _, _ = self._client_for(employee_a)
        owner, _, _ = self._client_for(employee_b)
        admin_client, _, _ = self._client_for(admin)
        self.assertEqual(outsider.get(file_url).status_code, 403)
        owner_response = owner.get(file_url)
        admin_response = admin_client.get(file_url)
        self.assertEqual(owner_response.status_code, 200)
        self.assertEqual(owner_response.content, original)
        self.assertEqual(admin_response.status_code, 200)
        self.assertEqual(admin_response.content, original)
        outsider.close()
        owner.close()
        admin_client.close()

    def test_fake_oversize_and_mime_mismatch_uploads_are_rejected(self):
        user = self._user("E1401")
        record = self._vaccination(user)
        client, _, csrf = self._client_for(user)
        headers = self._unsafe_headers(csrf)
        data = {"record_type": "vaccination", "record_id": str(record.id)}

        fake = client.post(
            "/api/v1/upload/evidence",
            data=data,
            files={"file": ("fake.png", b"not-an-image", "image/png")},
            headers=headers,
        )
        self.assertEqual(fake.status_code, 400)

        mismatch = client.post(
            "/api/v1/upload/evidence",
            data=data,
            files={"file": ("mismatch.jpg", b"\x89PNG\r\n\x1a\nvalid", "image/jpeg")},
            headers=headers,
        )
        self.assertEqual(mismatch.status_code, 400)

        too_large = b"\x89PNG\r\n\x1a\n" + b"x" * upload.MAX_FILE_SIZE
        oversize = client.post(
            "/api/v1/upload/evidence",
            data=data,
            files={"file": ("huge.png", too_large, "image/png")},
            headers=headers,
        )
        self.assertEqual(oversize.status_code, 413)
        client.close()

    def test_audit_metadata_allowlist_excludes_sensitive_keys(self):
        user = self._user("E1501")
        db = SessionLocal()
        try:
            attached = db.query(Personnel).filter(Personnel.id == user.id).one()
            event = add_audit_event(
                db,
                action="test.audit",
                outcome="success",
                actor=attached,
                target=attached,
                object_type="test",
                metadata={
                    "reason": "allowed",
                    "session_cookie": "secret-cookie",
                    "oauth_state": "secret-state",
                    "csrf_token": "secret-csrf",
                    "id_card_last4": "1234",
                    "request_body": {"health": "private"},
                },
            )
            db.commit()
            db.refresh(event)
            self.assertEqual(event.metadata_json, {"reason": "allowed"})
        finally:
            db.close()

    def test_audit_table_is_append_only(self):
        user = self._user("E1502")
        db = SessionLocal()
        try:
            attached = db.query(Personnel).filter(Personnel.id == user.id).one()
            event = add_audit_event(db, action="test.append_only", outcome="success", actor=attached, target=attached)
            db.commit()
            event_id = event.id
        finally:
            db.close()

        with self.assertRaises(DBAPIError):
            with engine.begin() as connection:
                connection.execute(text("UPDATE audit_events SET outcome='failure' WHERE id=:id"), {"id": event_id})
        with self.assertRaises(DBAPIError):
            with engine.begin() as connection:
                connection.execute(text("DELETE FROM audit_events WHERE id=:id"), {"id": event_id})
        with self.assertRaises(DBAPIError):
            with engine.begin() as connection:
                connection.execute(text("TRUNCATE TABLE audit_events"))

    def test_health_view_and_role_change_are_audited(self):
        employee = self._user("E1503")
        admin = self._user("A1504", role="admin")
        self._vaccination(employee)

        admin_client, _, csrf = self._client_for(admin)
        viewed = admin_client.get("/api/v1/admin/vaccination-records")
        self.assertEqual(viewed.status_code, 200)
        changed = admin_client.put(
            f"/api/v1/admin/personnel/{employee.id}",
            json={"role": "admin"},
            headers=self._unsafe_headers(csrf),
        )
        self.assertEqual(changed.status_code, 200)
        admin_client.close()

        db = SessionLocal()
        try:
            view_event = db.query(AuditEvent).filter(
                AuditEvent.action == "health.vaccination_view",
                AuditEvent.actor_employee_id == admin.employee_id,
                AuditEvent.target_employee_id == employee.employee_id,
            ).first()
            role_event = db.query(AuditEvent).filter(
                AuditEvent.action == "admin.role_change",
                AuditEvent.actor_employee_id == admin.employee_id,
                AuditEvent.target_employee_id == employee.employee_id,
            ).first()
            self.assertIsNotNone(view_event)
            self.assertIsNotNone(role_event)
            self.assertEqual(role_event.metadata_json, {"old_role": "employee", "new_role": "admin"})
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
