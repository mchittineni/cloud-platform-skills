---
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:[\w-]+:)?backup-and-disaster-recovery"'
---

Claude loaded the `backup-and-disaster-recovery` skill. In a with/without run this is reported as an indicator, not
scored, because the no-plugin arm cannot load it.
