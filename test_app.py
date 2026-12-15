import unittest
from app import app, init_db


class QualityTestSuite(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        init_db()

    def test_home_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_add_valid_task(self):
        response = self.client.post(
            "/add",
            data={"title": "Security Audit", "priority": "High"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Security Audit", response.data)

    def test_xss_sanitization(self):
        response = self.client.post(
            "/add",
            data={"title": "<script>alert(1)</script>", "priority": "Low"},
            follow_redirects=True,
        )
        self.assertNotIn(b"<script>alert(1)</script>", response.data)


if __name__ == "__main__":
    unittest.main()