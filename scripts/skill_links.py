"""Resolve bundled references for formats that publish only the skill body."""

from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit

REFERENCE_LINK = re.compile(r"\]\((?:\./)?(references/[^\s()<>]+)")


def link_bundled_references(markdown: str, skill_dir: Path, root: Path, repository: str) -> str:
    prefix = f"{repository}/blob/main/{quote(skill_dir.relative_to(root).as_posix())}/"

    def replace(match: re.Match) -> str:
        destination = match[1]
        if (skill_dir / unquote(urlsplit(destination).path)).is_file():
            return f"]({prefix}{destination}"
        return match[0]

    return REFERENCE_LINK.sub(replace, markdown)
