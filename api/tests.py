from unittest.mock import patch
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APITestCase
from .models import Company, KBEntry, QueryLog

class BackendTests(APITestCase):
    def setUp(self):
        self.registration = {
            "username": "acmecorp", "password": "securepass123",
            "email": "dev@acmecorp.com", "company_name": "Acme Corp",
        }

    def register(self):
        response = self.client.post("/api/auth/register/", self.registration, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def authorize(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_registration_signal_and_duplicate(self):
        self.registration["role"] = "admin"
        data = self.register()
        company = User.objects.get(username="acmecorp").company
        self.assertEqual(company.role, Company.Role.CLIENT)
        self.assertEqual(company.company_name, "Acme Corp")
        self.assertEqual(len(company.api_key), 43)
        self.assertEqual(data["api_key"], company.api_key)
        self.assertTrue(data["access"])
        company.user.save()
        self.assertEqual(Company.objects.count(), 1)
        response = self.client.post("/api/auth/register/", self.registration, format="json")
        self.assertEqual(response.status_code, 400)

    def test_public_endpoints_ignore_invalid_token(self):
        self.authorize("invalid")
        data = self.register()
        response = self.client.post("/api/auth/login/", {
            "username": "acmecorp", "password": "securepass123",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["api_key"], data["api_key"])
        self.assertTrue(response.data["access"])

    def test_invalid_login(self):
        response = self.client.post("/api/auth/login/", {
            "username": "unknown", "password": "wrong",
        }, format="json")
        self.assertEqual(response.status_code, 401)

    def test_query_authentication_and_validation(self):
        self.assertEqual(self.client.post("/api/kb/query/", {"search": "JWT"}, format="json").status_code, 401)
        data = self.register()
        self.authorize(data["access"])
        for body in ({}, {"search": "  "}, {"search": "x" * 256}):
            self.assertEqual(self.client.post("/api/kb/query/", body, format="json").status_code, 400)
        self.assertEqual(QueryLog.objects.count(), 0)

    def test_search_and_zero_results_logged_for_authenticated_company(self):
        data = self.register()
        other = User.objects.create_user(username="other", password="anotherpass123")
        KBEntry.objects.create(question="JWT basics", answer="A signed token", category="api")
        KBEntry.objects.create(question="Authentication", answer="Use a JWT", category="api")
        self.authorize(data["access"])
        response = self.client.post("/api/kb/query/", {"search": "jwt", "company": other.company.pk}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertEqual(QueryLog.objects.get().company.user.username, "acmecorp")
        response = self.client.post("/api/kb/query/", {"search": "unmatched"}, format="json")
        self.assertEqual(response.data, {"search": "unmatched", "count": 0, "results": []})
        self.assertEqual(QueryLog.objects.get(search_term="unmatched").results_count, 0)

    def test_api_key_authentication(self):
        data = self.register()
        self.client.credentials(HTTP_X_API_KEY=data["api_key"])
        response = self.client.post("/api/kb/query/", {"search": "JWT"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(QueryLog.objects.count(), 1)
        self.client.credentials(HTTP_X_API_KEY="invalid")
        self.assertEqual(self.client.post("/api/kb/query/", {"search": "JWT"}, format="json").status_code, 401)

    def test_log_failure_rolls_back(self):
        data = self.register()
        self.authorize(data["access"])
        with patch("api.views.QueryLog.objects.create", side_effect=RuntimeError("log failure")):
            with self.assertRaises(RuntimeError):
                self.client.post("/api/kb/query/", {"search": "JWT"}, format="json")
        self.assertEqual(QueryLog.objects.count(), 0)

    def test_usage_summary_permissions_and_counts(self):
        data = self.register()
        self.authorize(data["access"])
        self.assertEqual(self.client.get("/api/admin/usage-summary/").status_code, 403)
        company = User.objects.get(username="acmecorp").company
        company.role = Company.Role.ADMIN
        company.save()
        other = User.objects.create_user(username="other").company
        for owner, term in [(company, "JWT"), (company, "JWT"), (other, "SQL")]:
            QueryLog.objects.create(company=owner, search_term=term, results_count=0)
        response = self.client.get("/api/admin/usage-summary/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_queries"], 3)
        self.assertEqual(response.data["active_companies"], 2)
        self.assertEqual(response.data["top_search_terms"][0], {"search_term": "JWT", "count": 2})
        self.client.credentials()
        self.assertEqual(self.client.get("/api/admin/usage-summary/").status_code, 401)

class SeedTests(TestCase):
    def test_seed_is_repeatable(self):
        call_command("seed_kb", verbosity=0)
        count = KBEntry.objects.count()
        self.assertGreaterEqual(count, 10)
        call_command("seed_kb", verbosity=0)
        self.assertEqual(KBEntry.objects.count(), count)
