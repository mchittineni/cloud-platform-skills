#!/usr/bin/env python3
"""
check-examples.py — syntax-check the code examples inside every SKILL.md.

Agents copy these blocks into real projects, so a broken example spreads. This gate extracts each
fenced block from skills/**/SKILL.md and checks it with the matching parser:

  json              json.loads
  yaml / yml        yaml.safe_load_all (PyYAML; skipped with a notice when it is not installed,
                    unless --require-yaml is given, which is what CI does)
  bash / sh / shell `bash -n` (skipped with a notice when bash is not on PATH)
  python / py       compile()

It also fails on API versions that upstream projects have removed (DENIED_API_VERSIONS): a schema
catalog still carries those versions, so a schema check alone passes them.

A block that is incomplete on purpose (a fragment, or one with <placeholders>) is skipped when the
line directly above its opening fence is:

  <!-- example: fragment -->

Every finding names the file and the line of the opening fence. Exit codes: 0 clean, 1 findings,
2 usage or environment error. Read-only: it never modifies a file.

Usage:
  python3 scripts/check-examples.py
  python3 scripts/check-examples.py --require-yaml       # CI: fail if PyYAML is missing
  python3 scripts/check-examples.py --verbose            # list every checked and skipped block
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"

FRAGMENT_MARK = "<!-- example: fragment -->"
FENCE_RE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})(?P<lang>[\w+-]*)")

LANGS = {
    "json": "json",
    "yaml": "yaml",
    "yml": "yaml",
    "bash": "bash",
    "sh": "bash",
    "shell": "bash",
    "python": "python",
    "py": "python",
}

# apiVersion -> why it is denied and what replaces it. Add an entry only with an upstream source.
DENIED_API_VERSIONS = {
    "karpenter.sh/v1beta1": "removed in Karpenter 1.1; use karpenter.sh/v1",
    "karpenter.k8s.aws/v1beta1": "removed in Karpenter 1.1; use karpenter.k8s.aws/v1",
    "external-secrets.io/v1beta1": "not served since External Secrets Operator 0.17; use external-secrets.io/v1",
    "extensions/v1beta1": "removed in Kubernetes 1.22; use apps/v1 or networking.k8s.io/v1",
    "policy/v1beta1": "removed in Kubernetes 1.25 (PodSecurityPolicy is gone; PDB is policy/v1)",
    "batch/v1beta1": "CronJob batch/v1beta1 removed in Kubernetes 1.25; use batch/v1",
    "autoscaling/v2beta2": "removed in Kubernetes 1.26; use autoscaling/v2",
}
API_VERSION_RE = re.compile(r"^\s*apiVersion:\s*[\"']?([\w./-]+)", re.M)


def extract_blocks(path: Path) -> list[dict]:
    """Return fenced blocks as {lang, line, code, fragment}; line is the opening fence (1-based)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    blocks: list[dict] = []
    i = 0
    while i < len(lines):
        m = FENCE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        fence, lang, start = m.group("fence"), m.group("lang").lower(), i
        prev = next((lines[j].strip() for j in range(start - 1, -1, -1) if lines[j].strip()), "")
        body: list[str] = []
        i += 1
        while i < len(lines) and not lines[i].lstrip().startswith(fence):
            body.append(lines[i])
            i += 1
        indent = len(m.group("indent"))
        code = "\n".join(line[indent:] if line[:indent].isspace() else line for line in body)
        blocks.append(
            {"lang": lang, "line": start + 1, "code": code + "\n", "fragment": prev == FRAGMENT_MARK}
        )
        i += 1
    return blocks


def check_json(code: str) -> str | None:
    try:
        json.loads(code)
    except json.JSONDecodeError as exc:
        return f"JSON: {exc.msg} (block line {exc.lineno})"
    return None


def check_yaml(code: str, yaml_mod) -> str | None:
    try:
        list(yaml_mod.safe_load_all(code))
    except yaml_mod.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" (block line {mark.line + 1})" if mark else ""
        problem = getattr(exc, "problem", None) or str(exc).splitlines()[0]
        return f"YAML: {problem}{where}"
    return None


def check_bash(code: str, bash: str) -> str | None:
    proc = subprocess.run(  # noqa: S603 - fixed argv, code goes to stdin and is never executed (-n)
        [bash, "-n"], input=code, capture_output=True, text=True, check=False
    )
    if proc.returncode:
        msg = proc.stderr.strip().splitlines()[0] if proc.stderr.strip() else "syntax error"
        return "bash -n: " + re.sub(r"^\S*bash: ", "", msg)
    return None


def check_python(code: str) -> str | None:
    try:
        compile(code, "<example>", "exec")
    except SyntaxError as exc:
        return f"Python: {exc.msg} (block line {exc.lineno})"
    return None


def denied_versions(code: str) -> list[str]:
    return [
        f"apiVersion {v}: {DENIED_API_VERSIONS[v]}"
        for v in API_VERSION_RE.findall(code)
        if v in DENIED_API_VERSIONS
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--require-yaml", action="store_true", help="fail (exit 2) if PyYAML is not installed")
    ap.add_argument("--verbose", action="store_true", help="list every checked and skipped block")
    ap.add_argument("paths", nargs="*", type=Path, help="SKILL.md files to check (default: all)")
    args = ap.parse_args()

    try:
        import yaml as yaml_mod  # optional: the gate stays stdlib-only without it
    except ImportError:
        yaml_mod = None
        if args.require_yaml:
            print("error: --require-yaml given but PyYAML is not installed", file=sys.stderr)
            return 2
    bash = shutil.which("bash")

    files = args.paths or sorted(SKILLS.rglob("SKILL.md"))
    findings: list[str] = []
    checked = skipped = 0
    unchecked: dict[str, int] = {}

    for path in files:
        rel = path.resolve().relative_to(ROOT)
        for b in extract_blocks(path):
            where = f"{rel}:{b['line']}"
            # Removed APIs are wrong even in a fragment, so this check ignores the fragment mark.
            findings += [f"{where}: {msg}" for msg in denied_versions(b["code"])]
            kind = LANGS.get(b["lang"])
            if not kind:
                continue
            if b["fragment"]:
                skipped += 1
                if args.verbose:
                    print(f"skip {where} ({b['lang']}, marked fragment)", file=sys.stderr)
                continue
            if (kind == "yaml" and yaml_mod is None) or (kind == "bash" and bash is None):
                unchecked[kind] = unchecked.get(kind, 0) + 1
                continue
            if kind == "json":
                err = check_json(b["code"])
            elif kind == "yaml":
                err = check_yaml(b["code"], yaml_mod)
            elif kind == "bash":
                err = check_bash(b["code"], bash)
            else:
                err = check_python(b["code"])
            checked += 1
            if err:
                findings.append(f"{where}: {err}")
            elif args.verbose:
                print(f"ok   {where} ({b['lang']})", file=sys.stderr)

    for f in findings:
        print(f)
    for kind, n in sorted(unchecked.items()):
        tool = "PyYAML" if kind == "yaml" else "bash"
        print(f"note: {n} {kind} block(s) not checked because {tool} is not available", file=sys.stderr)
    print(
        f"\n{checked} block(s) checked, {skipped} marked fragment, {len(findings)} finding(s)"
        + ("" if not findings else f" — mark an intentional fragment with {FRAGMENT_MARK}")
    )
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
