"""Regression tests for the changelog rollover used by the release workflow."""

import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("next_version", Path(__file__).with_name("next-version.py"))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

GENERATED = "## [1.2.2] - 2026-12-26\n\n### Fixed\n\n- Commit summary\n"
PREVIOUS = "## [1.2.1] - 2026-12-24\n\n- A previous release\n"


class ReleaseChangelogTests(unittest.TestCase):
    def test_moves_manual_notes_and_retains_generated_entries(self):
        unreleased = "## [Unreleased]\n\n### Not verified\n\n- The integration test needs a live service.\n"
        original = f"# Changelog\n\n{PREVIOUS}\n{unreleased}"
        result = release.roll_changelog(original, "1.2.2", GENERATED)

        self.assertTrue(result.startswith("# Changelog\n\n## [Unreleased]\n\n## [1.2.2]"))
        self.assertIn("### Not verified\n\n- The integration test needs a live service.", result)
        self.assertIn("#### Fixed\n\n- Commit summary", result)
        self.assertTrue(result.endswith(PREVIOUS))
        self.assertEqual(release.roll_changelog(result, "1.2.2", GENERATED), result)

    def test_keeps_generated_section_when_there_are_no_manual_notes(self):
        for unreleased in ("", "## [Unreleased]\n\n"):
            with self.subTest(unreleased=unreleased):
                original = f"# Changelog\n\n{unreleased}{PREVIOUS}"
                expected = f"# Changelog\n\n## [Unreleased]\n\n{GENERATED}\n{PREVIOUS}"
                self.assertEqual(release.roll_changelog(original, "1.2.2", GENERATED), expected)
