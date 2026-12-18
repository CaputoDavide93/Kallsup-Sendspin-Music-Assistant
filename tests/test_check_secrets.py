"""tools/check-secrets.sh must refuse while secrets.yaml holds the example values,
above all fallback_password, which guards reflashing over the fallback hotspot."""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "check-secrets.sh"
GOOD = {"wifi_ssid": "home-net", "wifi_password": "a-long-wifi-passphrase",
        "fallback_password": "a-strong-hotspot-pass",
        "api_encryption_key": "dGhpcyBpcyBhIDMyIGJ5dGUga2V5IGZvciB0ZXN0cyE="}


def check(values, quote='"'):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "secrets.yaml"
        path.write_text("".join(f"{k}: {quote}{v}{quote}   # note\n" for k, v in values.items()))
        return subprocess.run(["sh", str(SCRIPT), str(path)], capture_output=True, text=True)


class CheckSecrets(unittest.TestCase):
    def test_real_values_pass(self):
        r = check(GOOD)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_the_example_fallback_password_is_refused(self):
        r = check({**GOOD, "fallback_password": "CHANGE_ME"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("fallback_password", r.stderr)

    def test_single_quotes_do_not_get_past_it(self):
        r = check({**GOOD, "fallback_password": "CHANGE_ME"}, quote="'")
        self.assertEqual(r.returncode, 1)

    def test_the_example_key_and_wifi_values_are_refused(self):
        for key, value in (("api_encryption_key", "CHANGE_ME_KEY"),
                           ("wifi_ssid", "CHANGE_ME"), ("wifi_password", "CHANGE_ME")):
            with self.subTest(key=key):
                r = check({**GOOD, key: value})
                self.assertEqual(r.returncode, 1)
                self.assertIn(key, r.stderr)

    def test_an_empty_or_missing_value_is_refused(self):
        self.assertEqual(check({**GOOD, "fallback_password": ""}).returncode, 1)
        without = {k: v for k, v in GOOD.items() if k != "fallback_password"}
        self.assertEqual(check(without).returncode, 1)

    def test_a_missing_file_is_refused_with_a_hint(self):
        r = subprocess.run(["sh", str(SCRIPT), "/nonexistent/secrets.yaml"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("secrets.yaml.example", r.stderr)

    def test_no_value_is_ever_printed(self):
        r = check({**GOOD, "wifi_password": "CHANGE_ME"})
        self.assertNotIn(GOOD["fallback_password"], r.stdout + r.stderr)

    def test_the_shipped_example_is_refused(self):
        r = subprocess.run(["sh", str(SCRIPT), str(ROOT / "firmware" / "secrets.yaml.example")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)


class FlashTarget(unittest.TestCase):
    def test_make_flash_checks_the_secrets_before_it_runs_esphome(self):
        r = subprocess.run(["make", "-n", "flash"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("check-secrets.sh", r.stdout)
        self.assertIn("esphome run", r.stdout)
        self.assertLess(r.stdout.index("check-secrets.sh"), r.stdout.index("esphome run"))


if __name__ == "__main__":
    unittest.main()
