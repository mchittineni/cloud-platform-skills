---
description: Plain-words prompt from evals/held-out.json that should load backup-and-disaster-recovery
tags: [routing, held-out]
plugins: ["../../../../skills/devops-core"]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read, Glob, Grep]
---

what happens if us-east-1 goes down, we have no plan
