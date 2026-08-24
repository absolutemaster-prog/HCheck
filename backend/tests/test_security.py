import unittest

from fastapi import HTTPException
from fastapi.responses import Response
from fastapi.testclient import TestClient

import main
from config import settings
from models import Personnel
from routers.upload import _detect_image
from security import (
    get_current_user,
    hash_password,
    hash_secret,
    random_token,
    require_admin,
    require_password_ready,
    set_session_cookie,
    verify_password,
)


class SecurityPrimitiveTests(unittest.TestCase):
    def test_session_token_is_random_and_only_hash_is_stable(self):
        first = random_token(48)
        second = random_token(48)
        self.assertNotEqual(first, second)
        self.assertNotEqual(first, hash_secret(first))
        self.assertEqual(len(hash_secret(first)), 64)

    def test_session_cookie_has_required_browser_protections(self):
        response = Response()
        set_session_cookie(response, "opaque-secret")
        header = response.headers["set-cookie"].lower()
        self.assertIn("httponly", header)
        self.assertIn("samesite=lax", header)
        self.assertIn("path=/", header)
        if settings.cookie_secure:
            self.assertIn("secure", header)

    def test_employee_cannot_pass_admin_dependency(self):
        with self.assertRaises(HTTPException) as context:
            require_admin(Personnel(role="employee"))
        self.assertEqual(context.exception.status_code, 403)

    def test_password_hash_is_salted_and_verifiable(self):
        first = hash_password("StrongPassword123")
        second = hash_password("StrongPassword123")
        self.assertNotEqual(first, second)
        self.assertTrue(verify_password("StrongPassword123", first))
        self.assertFalse(verify_password("WrongPassword123", first))

    def test_force_password_change_dependency_blocks_access(self):
        with self.assertRaises(HTTPException) as context:
            require_password_ready(Personnel(role="employee", password_must_change=True))
        self.assertEqual(context.exception.status_code, 403)
        self.assertEqual(context.exception.detail, "PASSWORD_CHANGE_REQUIRED")

    def test_upload_detection_uses_magic_bytes(self):
        self.assertEqual(_detect_image(b"\x89PNG\r\n\x1a\nrest"), (".png", "image/png"))
        self.assertIsNone(_detect_image(b"not an image.jpg"))


class ApiBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(main.app)

    def test_protected_employee_route_rejects_anonymous_user(self):
        response = self.client.get("/api/v1/employee/me")
        self.assertEqual(response.status_code, 401)

    def test_protected_admin_route_rejects_anonymous_user(self):
        response = self.client.get("/api/v1/admin/dashboard")
        self.assertEqual(response.status_code, 401)

    def test_employee_gets_403_from_admin_api(self):
        main.app.dependency_overrides[get_current_user] = lambda: Personnel(role="employee")
        try:
            for path in (
                "/api/v1/admin/personnel",
                "/api/v1/admin/vaccination-records",
                "/api/v1/admin/immunity-records",
                "/api/v1/admin/campaigns",
                "/api/v1/admin/evidence",
                "/api/v1/admin/dashboard",
            ):
                with self.subTest(path=path):
                    response = self.client.get(path)
                    self.assertEqual(response.status_code, 403)
        finally:
            main.app.dependency_overrides.pop(get_current_user, None)

    def test_unsafe_request_requires_integrity_header(self):
        response = self.client.post("/api/v1/survey/submit", json={})
        self.assertEqual(response.status_code, 403)

    def test_cross_site_unsafe_request_is_blocked(self):
        response = self.client.post(
            "/api/v1/survey/submit",
            json={},
            headers={
                "X-HCheck-Request": "XMLHttpRequest",
                "Sec-Fetch-Site": "cross-site",
            },
        )
        self.assertEqual(response.status_code, 403)

    def test_untrusted_origin_is_blocked(self):
        response = self.client.post(
            "/api/v1/survey/submit",
            json={},
            headers={
                "X-HCheck-Request": "XMLHttpRequest",
                "Origin": "https://attacker.example",
            },
        )
        self.assertEqual(response.status_code, 403)

    def test_api_responses_disable_caching_and_sniffing(self):
        response = self.client.get("/api/v1/auth/me")
        self.assertEqual(response.headers.get("cache-control"), "no-store")
        self.assertEqual(response.headers.get("x-content-type-options"), "nosniff")


if __name__ == "__main__":
    unittest.main()
