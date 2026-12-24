"""Check linked references in generated skill content."""

from pathlib import Path
import tempfile
import unittest

from skill_links import link_bundled_references


class SkillLinksTests(unittest.TestCase):
    def test_file_links_keep_fragments_and_titles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "demo" / "sample"
            references = skill / "references"
            references.mkdir(parents=True)
            (references / "example file.md").touch()
            markdown = '[Example](./references/example%20file.md#setup "Setup")'

            result = link_bundled_references(markdown, skill, root, "https://github.com/example/skills")

            self.assertEqual(
                result,
                "[Example](https://github.com/example/skills/blob/main/skills/demo/sample/"
                'references/example%20file.md#setup "Setup")',
            )

    def test_missing_and_unrelated_links_are_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "demo" / "sample"
            markdown = "[Missing](references/missing.md) [External](https://example.com/references/file.md)"
            self.assertEqual(
                link_bundled_references(markdown, skill, root, "https://github.com/example/skills"), markdown
            )
