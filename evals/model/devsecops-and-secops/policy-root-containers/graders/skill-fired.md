---
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:[\w-]+:)?policy-as-code-opa-kyverno"'
---

Claude loaded the `policy-as-code-opa-kyverno` skill. In a with/without run this is reported as an indicator, not
scored, because the no-plugin arm cannot load it.
