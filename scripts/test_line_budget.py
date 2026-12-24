"""Exercise the published line limits in each skill validation gate."""

import contextlib
import importlib.util
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
AUTHOR_SKILL = SCRIPTS.parent / "skills" / "productivity" / "write-a-skill"


def load_gate(filename):
    spec = importlib.util.spec_from_file_location(filename, SCRIPTS / f"{filename}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validation = load_gate("validate-skills")
compliance = load_gate("compliance-check")


class LineBudgetTests(unittest.TestCase):
    def test_comfort_and_ceiling_boundaries(self):
        for lines, justified, rejected, advisory in [
            (199, False, False, False),
            (200, False, False, False),
            (201, False, False, True),
            (499, False, False, True),
            (500, False, False, True),
            (501, False, True, False),
            (501, True, False, True),
        ]:
            with self.subTest(lines=lines, justified=justified), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                skill = root / "skills" / AUTHOR_SKILL.name
                shutil.copytree(AUTHOR_SKILL, skill)
                path = skill / "SKILL.md"
                base = path.read_text(encoding="utf-8").splitlines()
                if justified:
                    base.append("<!-- line-budget-justified: Extended reference example. -->")
                path.write_text(
                    "\n".join(base + ["Extra fixture text."] * (lines - len(base))) + "\n", encoding="utf-8"
                )

                output = io.StringIO()
                with (
                    patch.object(validation, "ROOT", root),
                    patch.object(validation, "SKILLS_DIR", root / "skills"),
                    patch.object(sys, "argv", ["validate-skills.py", "--strict"]),
                    contextlib.redirect_stdout(output),
                ):
                    self.assertEqual(validation.main(), int(rejected), output.getvalue())
                self.assertEqual("comfort budget" in output.getvalue(), advisory)

                # The test runs a fixed repository validator with a temporary fixture.
                author = subprocess.run(  # noqa: S603
                    [
                        sys.executable,
                        str(AUTHOR_SKILL / "scripts" / "skill_structure_validator.py"),
                        str(skill),
                    ],
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                self.assertEqual(author.returncode, int(rejected), author.stdout + author.stderr)
                self.assertEqual("comfort budget" in author.stdout, advisory)

                with patch.object(compliance, "ROOT", root):
                    findings = compliance.check_skill(path)["findings"]
                self.assertEqual(any(finding["point"] == 7 for finding in findings), rejected)
