#!/usr/bin/env python3
"""
build-release-assets.py — build the files attached to a GitHub release. Stdlib only.

Writes into --out (default dist/):

  <plugin>-<version>.zip   one per domain plugin: skills/<plugin>/ with its .claude-plugin/plugin.json,
                           so the zip unpacks to a plugin folder Claude Code can load
  skills-manifest.json     the skill inventory from check-release.py --manifest
  SHA256SUMS               sha256 of every file above, in `sha256sum --check` format

Zips are reproducible: entries are sorted, timestamps are fixed and permissions normalised, so the
same commit always yields the same bytes and the same checksums. The release workflow attests
these files with GitHub artifact attestations after this script runs.

Blast radius: writes only inside --out, which must not exist or must be empty unless --force is
given; --force overwrites only the files this script writes. It never modifies skills/.

Usage:
  python3 scripts/build-release-assets.py --version 1.2.0
  python3 scripts/build-release-assets.py --version 1.2.0 --out /tmp/release --force
  python3 scripts/build-release-assets.py --version 1.2.0 --verify    # rebuild and compare checksums

Exit codes: 0 ok, 1 verification failed, 2 usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
FIXED_TIME = (2020, 1, 1, 0, 0, 0)  # zip cannot store dates before 1980; any fixed value works
SKIP_PARTS = {"__pycache__", ".DS_Store"}


def plugins() -> list[Path]:
    return sorted(p.parent.parent for p in SKILLS.glob("*/.claude-plugin/plugin.json"))


def build_zip(plugin: Path, dest: Path) -> int:
    files = sorted(
        p
        for p in plugin.rglob("*")
        if p.is_file() and not SKIP_PARTS.intersection(p.relative_to(plugin).parts)
    )
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for f in files:
            info = zipfile.ZipInfo(f"{plugin.name}/{f.relative_to(plugin).as_posix()}", date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if f.stat().st_mode & 0o111 else 0o644) << 16
            zf.writestr(info, f.read_bytes())
    return len(files)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(version: str, out: Path) -> list[Path]:
    written: list[Path] = []
    for plugin in plugins():
        manifest = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        if manifest.get("version") != version:
            raise SystemExit(
                f"error: {plugin.name} plugin.json is at {manifest.get('version')}, not {version} "
                "(run scripts/check-release.py --version first)"
            )
        dest = out / f"{plugin.name}-{version}.zip"
        n = build_zip(plugin, dest)
        print(f"  {dest.name}: {n} files", file=sys.stderr)
        written.append(dest)

    manifest_path = out / "skills-manifest.json"
    subprocess.run(  # noqa: S603 - fixed argv: this repository's own stdlib script
        [sys.executable, str(ROOT / "scripts" / "check-release.py"), "--manifest", str(manifest_path)],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    written.append(manifest_path)

    sums = out / "SHA256SUMS"
    sums.write_text("".join(f"{sha256(p)}  {p.name}\n" for p in sorted(written)), encoding="utf-8")
    written.append(sums)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="release version, X.Y.Z (must match every plugin.json)")
    ap.add_argument("--out", type=Path, default=ROOT / "dist", help="output directory (default dist/)")
    ap.add_argument("--force", action="store_true", help="overwrite this script's files in a non-empty --out")
    ap.add_argument("--verify", action="store_true", help="build twice and fail if the checksums differ")
    args = ap.parse_args()

    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
        print(f"error: --version must be X.Y.Z, got {args.version!r}", file=sys.stderr)
        return 2
    out = args.out.resolve()
    if out.exists() and any(out.iterdir()) and not args.force:
        print(f"error: {out} is not empty; pass --force to overwrite", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)

    print(f"building release assets for {args.version} in {out}", file=sys.stderr)
    written = build(args.version, out)

    if args.verify:
        first = (out / "SHA256SUMS").read_text(encoding="utf-8")
        build(args.version, out)
        if (out / "SHA256SUMS").read_text(encoding="utf-8") != first:
            print(
                "error: a second build produced different checksums; the zips are not reproducible",
                file=sys.stderr,
            )
            return 1
        print("reproducible: a second build produced identical checksums", file=sys.stderr)

    for p in written:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
