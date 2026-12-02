import sys
import unittest
from pathlib import Path
from werkzeug.security import generate_password_hash

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from api.app import app
from database.db import create_user, delete_user, get_user_by_email_or_username


class AuthValidationAndForgotPasswordTest(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()
        self.app.config["TESTING"] = True

        existing = get_user_by_email_or_username("reset_tester")
        if existing:
            delete_user(existing["id"])
        self.test_user_id = create_user(
            username="reset_tester",
            email="reset_tester@ayurleaf.com",
            full_name="Reset Tester",
            password_hash=generate_password_hash("initial123"),
            role="user",
        )

    def tearDown(self):
        if self.test_user_id:
            delete_user(self.test_user_id)

    def test_01_login_page_has_validation_and_forgot_link(self):
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)
        self.assertIn("novalidate", html)
        self.assertIn("/forgot-password", html)
        self.assertIn("auth_validation.js", html)

    def test_02_login_validation_rejects_invalid_inputs(self):
        # Empty fields
        r1 = self.client.post("/api/auth/login", json={"identifier": "", "password": ""})
        self.assertEqual(r1.status_code, 400)
        self.assertIn("identifier", r1.get_json()["field_errors"])
        self.assertIn("password", r1.get_json()["field_errors"])

        # Spaces in identifier
        r2 = self.client.post("/api/auth/login", json={"identifier": "bad user", "password": "initial123"})
        self.assertEqual(r2.status_code, 400)
        self.assertIn("spaces", r2.get_json()["error"])

        # Invalid email format
        r3 = self.client.post("/api/auth/login", json={"identifier": "user@invalid", "password": "initial123"})
        self.assertEqual(r3.status_code, 400)
        self.assertIn("valid email", r3.get_json()["error"])

        # Short username (<3 chars)
        r4 = self.client.post("/api/auth/login", json={"identifier": "ab", "password": "initial123"})
        self.assertEqual(r4.status_code, 400)
        self.assertIn("3", r4.get_json()["error"])

        # Short password (<6 chars)
        r5 = self.client.post("/api/auth/login", json={"identifier": "reset_tester", "password": "123"})
        self.assertEqual(r5.status_code, 400)
        self.assertIn("6 characters", r5.get_json()["error"])

    def test_03_forgot_and_reset_password_end_to_end(self):
        # Page renders
        page = self.client.get("/forgot-password")
        self.assertEqual(page.status_code, 200)

        # Invalid identifier rejected
        bad_id = self.client.post("/api/auth/forgot-password", json={"identifier": "x"})
        self.assertEqual(bad_id.status_code, 400)

        # Unknown account rejected
        unknown = self.client.post("/api/auth/forgot-password", json={"identifier": "nobody@ayurleaf.com"})
        self.assertEqual(unknown.status_code, 404)

        # Generate code for test user
        req_res = self.client.post("/api/auth/forgot-password", json={"identifier": "reset_tester@ayurleaf.com"})
        self.assertEqual(req_res.status_code, 200)
        req_data = req_res.get_json()
        self.assertTrue(req_data["success"])
        code = req_data["demo_reset_code"]
        self.assertRegex(code, r"^\d{6}$")

        # Wrong reset code rejected
        wrong_code = "000000" if code != "000000" else "111111"
        r_wrong = self.client.post("/api/auth/reset-password", json={
            "identifier": "reset_tester@ayurleaf.com",
            "reset_code": wrong_code,
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        })
        self.assertEqual(r_wrong.status_code, 400)

        # Mismatched passwords rejected
        r_mismatch = self.client.post("/api/auth/reset-password", json={
            "identifier": "reset_tester@ayurleaf.com",
            "reset_code": code,
            "new_password": "newpass123",
            "confirm_password": "different123",
        })
        self.assertEqual(r_mismatch.status_code, 400)

        # Valid reset succeeds
        r_ok = self.client.post("/api/auth/reset-password", json={
            "identifier": "reset_tester@ayurleaf.com",
            "reset_code": code,
            "new_password": "newpass123",
            "confirm_password": "newpass123",
        })
        self.assertEqual(r_ok.status_code, 200)
        self.assertTrue(r_ok.get_json()["success"])

        # Token cannot be reused
        r_reuse = self.client.post("/api/auth/reset-password", json={
            "identifier": "reset_tester@ayurleaf.com",
            "reset_code": code,
            "new_password": "another123",
            "confirm_password": "another123",
        })
        self.assertEqual(r_reuse.status_code, 400)

        # Old password fails, new password succeeds
        r_old_login = self.client.post("/api/auth/login", json={"identifier": "reset_tester", "password": "initial123"})
        self.assertEqual(r_old_login.status_code, 401)

        r_new_login = self.client.post("/api/auth/login", json={"identifier": "reset_tester", "password": "newpass123"})
        self.assertEqual(r_new_login.status_code, 200)
        self.assertTrue(r_new_login.get_json()["success"])


if __name__ == "__main__":
    unittest.main()
