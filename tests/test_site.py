import unittest
from unittest.mock import patch

from app import app


class WebsiteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pages_share_header_and_logo(self):
        for path in ("/", "/index", "/about", "/Services", "/projects", "/contact"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                page = response.get_data(as_text=True)
                self.assertEqual(page.count('class="site-header"'), 1)
                self.assertEqual(page.count('class="site-logo"'), 1)
                self.assertIn("site-navigation", page)
                self.assertIn("/static/css/site.css", page)

    def test_contact_requires_valid_data(self):
        for payload in ({}, {"name": "Tester", "email": "bad", "message": "Hi"},
                        {"name": "X\nFake", "email": "a@b.com", "message": "Hi"}):
            with self.subTest(payload=payload):
                self.assertEqual(self.client.post("/submit-contact", json=payload).status_code, 400)

    @patch("app.send_email")
    def test_contact_sends_optional_project_details(self, mock_send):
        payload = {"name": "Tester", "email": "tester@example.com", "message": "Hello",
                   "idea_type": "Game", "game_platforms": ["PC", "Mobile"]}
        response = self.client.post("/submit-contact", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Game platforms: PC, Mobile", mock_send.call_args.args[1])
        self.assertEqual(mock_send.call_args.kwargs["reply_to"], "tester@example.com")

    @patch("app.send_email")
    def test_contact_honeypot(self, mock_send):
        response = self.client.post("/submit-contact", json={"website": "spam"})
        self.assertEqual(response.status_code, 200)
        mock_send.assert_not_called()

    def test_health(self):
        self.assertEqual(self.client.get("/health").json, {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
