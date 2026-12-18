---
description: Plain-words prompt from evals/held-out.json that should load gcp-cloud-engineering-patterns
tags: [routing, held-out]
plugins: ["../../../../skills/cloud-gcp"]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read, Glob, Grep]
---

make sure analysts cannot copy bigquery data out to their own projects
