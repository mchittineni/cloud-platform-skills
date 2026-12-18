---
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:[\w-]+:)?gcp-cloud-engineering-patterns"'
---

Claude loaded the `gcp-cloud-engineering-patterns` skill. In a with/without run this is reported as an indicator, not
scored, because the no-plugin arm cannot load it.
