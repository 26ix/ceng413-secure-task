import os
import tempfile
import unittest
import app as secure_task_app


class SecureTaskTestCase(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        secure_task_app.DB_NAME = self.db_path
        secure_task_app.init_db()
        secure_task_app.app.config["TESTING"] = True
        self.client = secure_task_app.app.test_client()

    def tearDown(self):
        try:
            os.close(self.db_fd)
        except OSError:
            pass
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except PermissionError:
            pass

    def login(self, username="member", password=None):
        if password is None:
            password = os.environ.get("DEMO_PASS", "Member@12345")
        return self.client.post(
            "/login",
            data={"username": username, "password": password},
            follow_redirects=True,
        )

    def test_requires_login_for_home(self):
        response = self.client.get("/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers.get("Location", ""))

    def test_home_page_loads_after_login(self):
        self.login()
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"SecureTask Manager", response.data)

    def test_add_valid_task(self):
        self.login()
        response = self.client.post(
            "/add",
            data={"title": "Verify ISO 25010 Quality", "priority": "High"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Verify ISO 25010 Quality", response.data)

    def test_xss_sanitization(self):
        self.login()
        payload = "<script>alert(1)</script>"
        response = self.client.post(
            "/add",
            data={"title": payload, "priority": "Medium"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"<script>alert(1)</script>", response.data)
        self.assertIn(b"&lt;script&gt;alert(1)&lt;/script&gt;", response.data)


if __name__ == "__main__":
    unittest.main()
    