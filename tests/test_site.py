import unittest
from unittest.mock import patch

from app import app
from catalog import PROJECTS, projects_for


class WebsiteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pages_share_header_and_logo(self):
        for path in ("/", "/index", "/about", "/Services", "/projects", "/contact", "/business", "/nerd"):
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

    def test_landing_has_two_working_paths_and_animation_hooks(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn('href="/business"', page)
        self.assertIn('href="/nerd"', page)
        self.assertIn('data-animation-scene="business-laptop"', page)
        self.assertIn('data-animation-scene="nerd-barricade"', page)
        self.assertIn('data-animation-slot="wolfie-idle"', page)

    def test_business_page_only_shows_business_projects(self):
        page = self.client.get("/business").get_data(as_text=True)
        self.assertIn("Software &amp; SaaS", page)
        self.assertIn("VantaCore Website", page)
        self.assertIn("SoloStack", page)
        self.assertIn('<table class="business-table">', page)
        self.assertNotIn("The Lost Adventurer", page)
        self.assertNotIn("Snake (Rust)", page)

    def test_nerd_page_has_quest_stack_and_separate_content(self):
        page = self.client.get("/nerd").get_data(as_text=True)
        self.assertIn("The Lost Adventurer", page)
        self.assertIn("Snake (Rust)", page)
        self.assertIn("AI Assistant", page)
        self.assertIn('class="nerd-stack"', page)
        self.assertNotIn("SoloStack", page)
        self.assertNotIn("Troubleshooting Assistant", page)

    def test_catalog_is_a_single_source_of_truth(self):
        self.assertEqual(projects_for("invalid"), [])
        self.assertTrue(all("business" in p["audiences"] for p in projects_for("business")))
        self.assertTrue(all("nerd" in p["audiences"] for p in projects_for("nerd")))
        for audience in ("business", "nerd"):
            forgewell = next(p for p in projects_for(audience) if p["slug"] == "forgewell")
            self.assertEqual(forgewell["status"], "Planned")
        self.assertNotIn("summary", PROJECTS[0])

    def test_contextual_navigation_and_contact(self):
        business = self.client.get("/business").get_data(as_text=True)
        nerd = self.client.get("/nerd").get_data(as_text=True)
        self.assertIn('href="/nerd"', business)
        self.assertIn('href="/business"', nerd)
        business_contact = self.client.get("/contact?audience=business").get_data(as_text=True)
        nerd_contact = self.client.get("/contact?audience=nerd").get_data(as_text=True)
        self.assertIn("Let's talk about your project", business_contact)
        self.assertIn("Say hello, fellow nerd", nerd_contact)
        self.assertIn('name="audience" value="business"', business_contact)
        self.assertIn('name="audience" value="nerd"', nerd_contact)
        other = self.client.get("/contact?audience=other").get_data(as_text=True)
        self.assertNotIn('name="audience" value="other"', other)

    @patch("app.send_email")
    def test_contact_email_records_allowlisted_audience(self, mock_send):
        data = {"name": "Tester", "email": "a@example.com", "message": "Hello", "audience": "nerd"}
        self.assertEqual(self.client.post("/submit-contact", json=data).status_code, 200)
        self.assertIn("Site audience: nerd", mock_send.call_args.args[1])

    def test_legacy_routes_preserved(self):
        for path in ("/index", "/Services", "/projects", "/about"):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json, {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
