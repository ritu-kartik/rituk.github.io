"""Regression tests for the public-repository secret filename scanner."""
import unittest
from security_smoke import SENSITIVE_FILENAME


class SensitiveFileNames(unittest.TestCase):
    def test_private_material_patterns(self):
        for filename in (
            ".env", ".env.production", "config/.env.local",
            "id_rsa", "ssh/id_ed25519", "keys/service-account.json",
            "backups/credentials.json", "certs/private.key",
            "certs/client.pfx", "certs/client.p12", "certs/client.pem",
        ):
            with self.subTest(filename=filename):
                self.assertIsNotNone(SENSITIVE_FILENAME.search(filename))

    def test_normal_site_files_do_not_trigger(self):
        for filename in (
            "index.html", "assets/ritu-share-card.svg", "tests/security_smoke.py",
            "README.md", "archive/code-keyboard.txt", "environment.html",
        ):
            with self.subTest(filename=filename):
                self.assertIsNone(SENSITIVE_FILENAME.search(filename))


if __name__ == "__main__":
    unittest.main()
