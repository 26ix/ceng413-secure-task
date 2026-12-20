import unittest
from app import app, init_db


class SecureTaskTestCase(unittest.TestCase):
    def setUp(self):
        init_db()
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_home_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"SecureTask Manager", response.data)

    def test_add_valid_task(self):
        response = self.client.post(
            "/add",
            data={"title": "Verify ISO 25010 Quality", "priority": "High"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Verify ISO 25010 Quality", response.data)

    def test_xss_sanitization(self):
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
