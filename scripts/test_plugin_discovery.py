import json
from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"


class PluginDiscoveryTest(unittest.TestCase):
    def test_manifest_discovers_every_advertised_skill(self):
        for domain in SKILLS.iterdir():
            expected = set(domain.rglob("SKILL.md"))
            if not expected:
                continue
            with self.subTest(domain=domain.name):
                manifest = json.loads((domain / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
                roots = manifest["skills"]
                if isinstance(roots, str):
                    roots = [roots]
                # Claude Code looks one directory below each configured root.
                found = [skill for root in roots for skill in (domain / root).glob("*/SKILL.md")]
                self.assertEqual(set(found), expected)
                self.assertEqual(len(found), len(expected))
                self.assertIn(f": {len(found)} production-grade skills (", manifest["description"])


if __name__ == "__main__":
    unittest.main()
