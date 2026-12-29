"""Regression tests for the changelog rollover used by the release workflow."""

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("next_version", Path(__file__).with_name("next-version.py"))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

GENERATED = "## [1.2.2] - 2026-12-26\n\n### Fixed\n\n- Commit summary\n"
PREVIOUS = "## [1.2.1] - 2026-12-24\n\n- A previous release\n"


class SkillReleaseTests(unittest.TestCase):
    def test_docs_release_depends_on_changed_paths(self):
        with TemporaryDirectory() as directory, patch.object(release, "ROOT", Path(directory)):
            git = release.git
            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.org")
            root = Path(directory)
            (root / "README.md").write_text("Intro", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "docs: update README")
            current = release.current_version()
            self.assertEqual(release.decide(), (current, None))

            skill = root / "skills" / "domain" / "example" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("Example", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "docs(example): correct instructions")
            self.assertEqual(release.decide(), (current, release.apply_bump(current, "patch")))
            notes = release.notes("1.0.1")
            self.assertIn("### Changed", notes)
            self.assertIn("**example**: correct instructions", notes)
            self.assertNotIn("update README", notes)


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
