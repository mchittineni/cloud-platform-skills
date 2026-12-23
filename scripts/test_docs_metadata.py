"""Check that generated skill metadata comes from source files."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


docs = load_script("generate-docs")
sync = load_script("sync-all")


class DocsMetadataTests(unittest.TestCase):
    def test_page_prints_the_value_of_a_quoted_description(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skills" / "demo" / "sample" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(
                '---\nname: sample\ndescription: "A fixture: use \\"Cache\\" in C:\\\\app."\n'
                "level: 'senior'\ntags: [one, two]\n---\n# Sample\n\nBody.\n",
                encoding="utf-8",
            )
            with patch.object(docs, "ROOT", root), patch.object(docs, "SKILLS", root / "skills"):
                rendered = docs.page(docs.read(skill))
            self.assertIn('    A fixture: use "Cache" in C:\\app.\n', rendered)
            self.assertIn("**Level** `senior`", rendered)

    def test_sync_updates_counts_and_versions_in_marked_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skill"
            (skill / "evals").mkdir(parents=True)
            (skill / "evals" / "evals.json").write_text(json.dumps({"cases": [{}, {}]}), encoding="utf-8")
            (root / "package.json").write_text(
                json.dumps({"devDependencies": {"markdownlint-cli2": "1.2.3", "prettier": "4.5.6"}}), encoding="utf-8"
            )
            (root / "requirements-dev.txt").write_text("mkdocs-material==7.8.9\n", encoding="utf-8")
            (root / "Makefile").write_text("RUFF_VERSION ?= 1.0.0\n", encoding="utf-8")
            readme, store = root / "README.md", root / "STORE.md"
            readme.write_text("Version <!-- sync:prettier -->0<!-- /sync -->.\n", encoding="utf-8")
            store.write_text("<!-- sync:skills -->2<!-- /sync --> skills, <!-- sync:evals -->0<!-- /sync --> evals.\n", encoding="utf-8")

            with patch.object(sync, "ROOT", root):
                check = sync.Writer(check=True)
                sync.gen_project_metadata(check, [{"dir": skill}])
                self.assertEqual(check.stale, ["README.md", "STORE.md"])
                sync.gen_project_metadata(sync.Writer(check=False), [{"dir": skill}])
                check = sync.Writer(check=True)
                sync.gen_project_metadata(check, [{"dir": skill}])
                self.assertEqual(check.stale, [])

            self.assertEqual(readme.read_text(encoding="utf-8"), "Version <!-- sync:prettier -->4.5.6<!-- /sync -->.\n")
            self.assertEqual(store.read_text(encoding="utf-8"),
                             "<!-- sync:skills -->1<!-- /sync --> skills, <!-- sync:evals -->2<!-- /sync --> evals.\n")
