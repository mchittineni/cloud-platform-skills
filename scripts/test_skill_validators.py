"""Check the bundled validators and the repository's dependency gate together."""

import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
SKILL = SCRIPTS.parent / "skills" / "productivity" / "write-a-skill"


def load_script(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compliance = load_script(SCRIPTS / "compliance-check.py")
structure = load_script(SKILL / "scripts" / "skill_structure_validator.py")


class SkillValidatorTests(unittest.TestCase):
    def test_from_inside_skill(self):
        for tool, target in [
            ("skill_structure_validator.py", "."),
            ("skill_review_checklist_runner.py", "."),
            ("skill_review_checklist_runner.py", "SKILL.md"),
        ]:
            with self.subTest(tool=tool, target=target):
                result = subprocess.run(  # noqa: S603
                    [sys.executable, f"scripts/{tool}", target],
                    cwd=SKILL,
                    capture_output=True,
                    encoding="utf-8",
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                if tool == "skill_review_checklist_runner.py":
                    self.assertIn(SKILL.name, result.stdout)

    def test_bundled_imports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / SKILL.name
            shutil.copytree(SKILL, folder)
            script = folder / "scripts" / "example.py"
            for source, expected in [
                ("import argparse, gzip, signal\nfrom http.client import HTTPConnection", ""),
                ("import argparse, skill_description_validator", ""),
                ("import argparse, requests", "requests"),
                ("import argparse\nfrom requests import Session", "requests"),
                ("import argparse\nimport (", "syntax error"),
            ]:
                with self.subTest(source=source), patch.object(compliance, "ROOT", root):
                    script.write_text(source, encoding="utf-8")
                    issues = structure.validate_structure(folder)
                    report = compliance.check_skill(folder / "SKILL.md")
                    imports = [f["message"] for f in report["findings"] if f["point"] == 4]
                    for findings in (issues, imports):
                        if expected:
                            self.assertEqual(len(findings), 1, findings)
                            self.assertIn(expected, findings[0])
                        else:
                            self.assertEqual(findings, [])
