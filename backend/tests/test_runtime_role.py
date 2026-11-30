"""Validación pura de la separación entre conexión runtime y migradora."""
import unittest

from app.core.provision_runtime import validate_runtime_urls


class TestRuntimeRoleConfiguration(unittest.TestCase):
    def setUp(self):
        self.runtime = "postgresql+psycopg://lis_runtime:runtime_ficticio@db:5432/lis"
        self.migration = "postgresql+psycopg://lis_admin:admin_ficticio@db:5432/lis"

    def test_accepts_distinct_roles_on_same_internal_database(self):
        password, admin, database = validate_runtime_urls(self.runtime, self.migration)
        self.assertEqual((password, admin, database), ("runtime_ficticio", "lis_admin", "lis"))

    def test_rejects_reused_or_external_identity(self):
        invalid = (
            (self.runtime.replace("lis_runtime", "lis_admin"), self.migration),
            (self.runtime, self.migration.replace("lis_admin", "lis_runtime")),
            (self.runtime.replace("@db:", "@db_test:"), self.migration),
            (self.runtime, self.migration.replace("/lis", "/otra")),
            (self.runtime + "?sslmode=disable", self.migration),
            ("", self.migration),
        )
        for runtime, migration in invalid:
            with self.subTest(runtime_user="invalid"):
                with self.assertRaises(ValueError):
                    validate_runtime_urls(runtime, migration)

    def test_errors_do_not_include_passwords(self):
        with self.assertRaises(ValueError) as error:
            validate_runtime_urls(self.runtime.replace("@db:", "@otro:"), self.migration)
        self.assertNotIn("runtime_ficticio", str(error.exception))
        self.assertNotIn("admin_ficticio", str(error.exception))
