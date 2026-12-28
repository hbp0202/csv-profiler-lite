import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from profile_csv import guess_type, profile_csv  # noqa: E402


class ProfileCsvTests(unittest.TestCase):
    def write_csv(self, text):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", encoding="utf-8", delete=False
        )
        handle.write(text)
        handle.close()
        self.addCleanup(Path(handle.name).unlink, missing_ok=True)
        return handle.name

    def test_sample_messy_csv(self):
        profile = profile_csv(ROOT / "examples" / "sample_messy.csv")
        self.assertEqual(profile["rows"], 5)
        self.assertEqual(profile["columns"], 4)
        self.assertEqual(profile["empty_rows"], 1)
        self.assertEqual(profile["duplicate_rows"], 0)
        self.assertEqual(profile["normalised_duplicate_rows"], 1)
        self.assertEqual(
            profile["per_column"]["Email"]["type_guess"], "mostly email-like"
        )

    def test_blanks_nulls_ragged_and_duplicate_headers(self):
        path = self.write_csv("name,name,score\nAlice,,10\nBob,N/A\nAlice,,10\n")
        profile = profile_csv(path)
        self.assertEqual(profile["ragged_rows"], 1)
        self.assertEqual(profile["duplicate_rows"], 1)
        self.assertEqual(profile["per_column"]["name (2)"]["blanks"], 2)
        self.assertEqual(profile["per_column"]["name (2)"]["null_like"], 1)
        self.assertEqual(profile["per_column"]["score"]["blanks"], 1)

    def test_type_guesses(self):
        self.assertEqual(guess_type(["1", "-2", "3"]), "integer")
        self.assertEqual(guess_type(["1.5", "2"]), "number")
        self.assertEqual(guess_type(["2026-01-03", "03/01/2026"]), "date-like")
        self.assertEqual(guess_type(["", "N/A"]), "empty")
        self.assertEqual(guess_type(["hello", "world"]), "text")

    def test_cli_json_and_missing_file(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "profile_csv.py"),
             str(ROOT / "examples" / "sample_messy.csv"), "--json"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(json.loads(result.stdout)["rows"], 5)

        missing = subprocess.run(
            [sys.executable, str(ROOT / "profile_csv.py"), "does-not-exist.csv"],
            capture_output=True, text=True,
        )
        self.assertEqual(missing.returncode, 1)
        self.assertIn("error:", missing.stderr)


if __name__ == "__main__":
    unittest.main()
