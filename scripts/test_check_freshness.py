"""Offline tests for scripts/check-freshness.py: no network, a fixed date and a fixture API response."""

import contextlib
from datetime import date
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent / "check-freshness.py"
spec = importlib.util.spec_from_file_location("check_freshness", SCRIPT)
freshness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(freshness)

TODAY = date(2026, 12, 18)
RELEASES = {
    "go": [
        {"name": "1.27", "isEol": False, "eolFrom": None},
        {"name": "1.26", "isEol": False, "eolFrom": None},
        {"name": "1.22", "isEol": True, "eolFrom": "2025-02-11"},
    ],
    "nodejs": [
        {"name": "24", "isEol": False, "eolFrom": "2028-04-30"},
        {"name": "22", "isEol": False, "eolFrom": "2027-02-28"},
    ],
}


def entry(product, version):
    return {"product": product, "version": version, "skill": "example-skill", "where": "test"}


class ClassifyTest(unittest.TestCase):
    def test_old_go_is_reported_out_of_support(self):
        r = freshness.classify(entry("go", "1.22"), RELEASES["go"], TODAY, 90)
        self.assertEqual(r["status"], "eol")
        self.assertEqual(r["latest"], "1.27")

    def test_supported_version_is_ok(self):
        self.assertEqual(freshness.classify(entry("go", "1.26"), RELEASES["go"], TODAY, 90)["status"], "ok")

    def test_end_of_support_inside_window_is_soon(self):
        r = freshness.classify(entry("nodejs", "22"), RELEASES["nodejs"], TODAY, 90)
        self.assertEqual(r["status"], "soon")

    def test_unknown_cycle_is_flagged_not_hidden(self):
        r = freshness.classify(entry("go", "0.9"), RELEASES["go"], TODAY, 90)
        self.assertEqual(r["status"], "unknown")


class MainTest(unittest.TestCase):
    def run_main(self, entries, fixture):
        with tempfile.TemporaryDirectory() as tmp:
            data, fix = Path(tmp, "freshness.json"), Path(tmp, "api.json")
            data.write_text(json.dumps({"entries": entries}), encoding="utf-8")
            fix.write_text(json.dumps(fixture), encoding="utf-8")
            argv = ["check-freshness.py", "--data", str(data), "--fixture", str(fix), "--today", "2026-12-18"]
            out, err = io.StringIO(), io.StringIO()
            old = sys.argv
            sys.argv = argv
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = freshness.main()
            finally:
                sys.argv = old
            return code, out.getvalue(), err.getvalue()

    def test_go_1_22_fails_and_appears_in_report(self):
        code, out, _ = self.run_main([entry("go", "1.22"), entry("go", "1.26")], RELEASES)
        self.assertEqual(code, 1)
        self.assertIn("| go | 1.22 | out of support | 2025-02-11 |", out)
        self.assertNotIn("| go | 1.26 |", out)

    def test_all_supported_exits_zero(self):
        code, out, _ = self.run_main([entry("go", "1.26")], RELEASES)
        self.assertEqual(code, 0)
        self.assertIn("supported past the warning window", out)

    def test_unknown_cycle_exits_with_distinct_status(self):
        for versions in (["v1.26"], ["v1.26", "1.22"]):
            with self.subTest(versions=versions):
                code, out, _ = self.run_main([entry("go", version) for version in versions], RELEASES)
                self.assertEqual(code, 3)
                self.assertIn("go v1.26", out)
                self.assertNotIn("supported past the warning window", out)
                if "1.22" in versions:
                    self.assertIn("| go | 1.22 | out of support |", out)

    def test_missing_product_data_is_a_clear_error(self):
        code, _, err = self.run_main([entry("python", "3.11")], RELEASES)
        self.assertEqual(code, 2)
        self.assertIn("no product 'python'", err)


if __name__ == "__main__":
    unittest.main()
