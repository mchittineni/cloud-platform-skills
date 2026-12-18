---
type: llm
---

The answer passes only if all of these hold:

- Uses a VPC Service Controls perimeter around the BigQuery projects
- Mentions authorized views or column-level policy tags to limit what analysts can read
- Explains that IAM alone does not stop copying data to a project outside the perimeter
