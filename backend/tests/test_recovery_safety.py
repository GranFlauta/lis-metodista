"""Las guardas de recuperación fallan antes de cualquier conexión o subproceso."""
import unittest

from app.core.recovery_safety import validate_recovery_environment


class TestRecoverySafety(unittest.TestCase):
    def setUp(self):
        self.archive = "/backups/lis_20261126_153859.dump"
        self.env = {
            "RECOVERY_ENV": "recovery",
            "PGHOST": "db_recovery",
            "PGPORT": "5432",
            "PGDATABASE": "lis_recovery",
            "PGUSER": "lis_recovery_admin",
            "PGPASSWORD": "clave_ficticia",
            "RECOVERY_CONFIRM": "RESTORE_LIS_RECOVERY",
        }

    def test_accepts_only_exact_recovery_target(self):
        self.assertEqual(validate_recovery_environment(self.env, self.archive), self.archive)

    def test_rejects_active_and_test_destinations(self):
        changes = (
            ("PGHOST", "db"), ("PGHOST", "db_test"),
            ("PGDATABASE", "lis"), ("PGDATABASE", "lis_test"),
            ("PGUSER", "lis_app"), ("PGUSER", "lis_test_admin"),
            ("PGPORT", "5433"), ("RECOVERY_ENV", "production"),
            ("RECOVERY_CONFIRM", ""), ("PGPASSWORD", ""),
        )
        for key, value in changes:
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    validate_recovery_environment({**self.env, key: value}, self.archive)

    def test_rejects_archive_outside_fixed_directory(self):
        archives = (
            "/tmp/lis_20261126_153859.dump",
            "/backups/../lis_20261126_153859.dump",
            "/backups/produccion.dump",
            "/backups/lis_20261126_153859.dump/extra",
            "backups/lis_20261126_153859.dump",
        )
        for archive in archives:
            with self.subTest(archive=archive):
                with self.assertRaises(ValueError):
                    validate_recovery_environment(self.env, archive)

    def test_errors_never_include_password(self):
        with self.assertRaises(ValueError) as error:
            validate_recovery_environment({**self.env, "PGHOST": "db"}, self.archive)
        self.assertNotIn("clave_ficticia", str(error.exception))
