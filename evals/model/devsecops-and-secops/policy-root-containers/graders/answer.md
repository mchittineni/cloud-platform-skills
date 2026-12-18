---
type: llm
---

The answer passes only if all of these hold:

- Enforces the rule at admission (Pod Security Admission restricted, Kyverno or Gatekeeper) rather than only reporting it
- Shows a concrete policy that rejects runAsNonRoot false or a missing securityContext
- Mentions testing the policy or rolling it out in audit mode before enforce
