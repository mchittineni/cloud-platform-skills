#!/usr/bin/env python3
"""
check-freshness.py — report versions in the skills that are out of support, or soon will be.

Reads freshness.json (product, version, skill) and looks up each release cycle in the free
endoflife.date API (https://endoflife.date/docs/api). Prints a Markdown report of every version
that is already out of support or reaches end of support within --window-days (default 90).

This is NOT a pull-request gate: it calls an outside service, which must never be able to block a
merge. The monthly "Version freshness" workflow runs it and keeps one issue up to date. Stdlib only.
It reads the network and nothing else; it never modifies a file unless --out is given.

Exit codes:
  0  every version is supported past the window
  1  at least one version is out of support or within the window (report printed)
  2  usage error, or the API could not be reached or returned something unexpected
  3  at least one configured release cycle could not be verified

Usage:
  python3 scripts/check-freshness.py
  python3 scripts/check-freshness.py --window-days 60 --out freshness-report.md
  python3 scripts/check-freshness.py --fixture api.json --today 2026-12-18   # offline (tests)
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_API = "https://endoflife.date/api/v1"
USER_AGENT = "cloud-platform-skills-freshness/1.0"


class ApiError(Exception):
    pass


def fetch_product(api: str, product: str, timeout: float) -> list[dict]:
    url = f"{api.rstrip('/')}/products/{product}/"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})  # noqa: S310
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https API base
            payload = json.load(resp)
    except urllib.error.HTTPError as exc:
        raise ApiError(f"{url}: HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ApiError(f"{url}: {getattr(exc, 'reason', exc)}") from exc
    except json.JSONDecodeError as exc:
        raise ApiError(f"{url}: response is not JSON") from exc
    releases = (payload.get("result") or {}).get("releases")
    if not isinstance(releases, list):
        raise ApiError(f"{url}: response has no result.releases list")
    return releases


def classify(entry: dict, releases: list[dict], today: date, window: int) -> dict:
    """Return the entry with status: eol, soon, ok or unknown, and the end-of-support date."""
    cycle = next((r for r in releases if str(r.get("name")) == str(entry["version"])), None)
    out = dict(entry)
    if cycle is None:
        known = ", ".join(str(r.get("name")) for r in releases[:5])
        out.update(status="unknown", eol=None, note=f"cycle not listed (latest: {known})")
        return out
    eol_raw = cycle.get("eolFrom")
    eol = date.fromisoformat(eol_raw) if eol_raw else None
    latest = releases[0].get("name") if releases else None
    out.update(eol=eol_raw, latest=latest)
    if cycle.get("isEol") or (eol and eol <= today):
        out["status"] = "eol"
    elif eol and eol <= today + timedelta(days=window):
        out["status"] = "soon"
    else:
        out["status"] = "ok"
    return out


def report(results: list[dict], today: date, window: int) -> str:
    due = [r for r in results if r["status"] in ("eol", "soon")]
    unknown = [r for r in results if r["status"] == "unknown"]
    lines = [
        f"Checked {len(results)} pinned version(s) from `freshness.json` against "
        f"[endoflife.date](https://endoflife.date) on {today.isoformat()}, "
        f"with a {window}-day warning window.",
        "",
    ]
    if due:
        lines += [
            "| Skill | Product | Version | Status | End of support | Latest | Where |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for r in sorted(due, key=lambda r: (r["status"] != "eol", r["skill"])):
            status = "out of support" if r["status"] == "eol" else f"ends within {window} days"
            lines.append(
                f"| `{r['skill']}` | {r['product']} | {r['version']} | {status} | {r.get('eol') or 'n/a'} "
                f"| {r.get('latest') or 'n/a'} | {r.get('where', '')} |"
            )
        lines += ["", "Update the example in the skill, then the entry in `freshness.json`."]
    elif not unknown:
        lines.append("Every pinned version is supported past the warning window.")
    if unknown:
        lines += ["", "Not found on endoflife.date (check the product slug and version):", ""]
        lines += [f"- `{r['skill']}`: {r['product']} {r['version']} ({r['note']})" for r in unknown]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=ROOT / "freshness.json", help="version inventory")
    ap.add_argument("--window-days", type=int, default=90, help="warn this many days before end of support")
    ap.add_argument("--api", default=DEFAULT_API, help="endoflife.date API base URL")
    ap.add_argument("--timeout", type=float, default=20.0, help="per-request timeout in seconds")
    ap.add_argument("--fixture", type=Path, help="JSON {product: releases[]} to use instead of the API")
    ap.add_argument("--today", type=date.fromisoformat, default=None, help="override today (YYYY-MM-DD)")
    ap.add_argument("--out", type=Path, help="also write the Markdown report to this file")
    args = ap.parse_args()

    try:
        entries = json.loads(args.data.read_text(encoding="utf-8"))["entries"]
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: cannot read entries from {args.data}: {exc}", file=sys.stderr)
        return 2
    today = args.today or date.today()
    fixture = json.loads(args.fixture.read_text(encoding="utf-8")) if args.fixture else None

    cache: dict[str, list[dict]] = {}
    results = []
    for entry in entries:
        product = entry["product"]
        if product not in cache:
            if fixture is not None:
                if product not in fixture:
                    print(f"error: fixture has no product '{product}'", file=sys.stderr)
                    return 2
                cache[product] = fixture[product]
            else:
                try:
                    cache[product] = fetch_product(args.api, product, args.timeout)
                except ApiError as exc:
                    print(
                        f"error: could not get end-of-support data from endoflife.date ({exc}). "
                        "Nothing was checked; re-run the workflow later or check the API status.",
                        file=sys.stderr,
                    )
                    return 2
        results.append(classify(entry, cache[product], today, args.window_days))

    text = report(results, today, args.window_days)
    print(text, end="")
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    if any(r["status"] == "unknown" for r in results):
        return 3
    return 1 if any(r["status"] in ("eol", "soon") for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
