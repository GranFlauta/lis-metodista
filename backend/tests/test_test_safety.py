"""Pruebas puras: no importan la aplicación ni conectan a PostgreSQL."""
import unittest

from app.core.test_safety import redact_database_url, validate_test_environment


class TestIsolatedEnvironment(unittest.TestCase):
    def setUp(self):
        self.url = "postgresql+psycopg://lis_test_app:clave_ficticia@db_test:5432/lis_test"
        self.env = {"LIS_ENV": "test", "DATABASE_URL": self.url, "TEST_DATABASE_URL": self.url,
                    "TEST_ADMIN_DATABASE_URL": "postgresql+psycopg://lis_test_admin:admin_ficticio@db_test:5432/lis_test"}

    def test_accepts_only_explicit_isolated_application(self):
        self.assertEqual(validate_test_environment(self.env), self.url)
        self.assertIn("lis_test_admin", validate_test_environment(self.env, administrative=True))

    def test_rejects_invalid_targets_without_connection(self):
        for target in (self.url.replace("db_test", "db"), self.url.replace("/lis_test", "/lis"),
                       self.url.replace("lis_test_app", "lis_app"), self.url + "?host=db",
                       self.url.replace(":5432", ":5433"), "", "postgresql+psycopg://[incorrecto"):
            with self.subTest(target=redact_database_url(target)):
                env = {**self.env, "DATABASE_URL": target, "TEST_DATABASE_URL": target}
                with self.assertRaises(ValueError) as error:
                    validate_test_environment(env)
                self.assertNotIn("clave_ficticia", str(error.exception))

    def test_missing_marker_or_different_application_rejected(self):
        for env in ({**self.env, "LIS_ENV": "production"}, {**self.env, "DATABASE_URL": "otra"}):
            with self.assertRaises(ValueError):
                validate_test_environment(env)

    def test_administrative_role_is_never_an_application_connection(self):
        url = self.env["TEST_ADMIN_DATABASE_URL"]
        with self.assertRaises(ValueError):
            validate_test_environment({**self.env, "DATABASE_URL": url, "TEST_DATABASE_URL": url})

    def test_error_redaction(self):
        output = redact_database_url(self.url)
        self.assertNotIn("clave_ficticia", output)
        self.assertNotIn("lis_test_app", output)
