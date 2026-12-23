"""Read the single-line frontmatter values used in the generated skill indexes."""

import re


def field(frontmatter: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:[ \t]*(.*)$", frontmatter, re.M)
    if not match:
        return ""
    value = match.group(1).strip()
    if len(value) < 2 or value[0] != value[-1]:
        return value
    if value[0] == '"':
        return re.sub(r'\\(["\\])', r"\1", value[1:-1])
    if value[0] == "'":
        return value[1:-1].replace("''", "'")
    return value
