# Support FAQ and troubleshooting

This guide collects common questions and first checks for Cloud and Platform Engineering Skills. It complements the README, INSTALLATION.md, CONTRIBUTING.md, and SECURITY.md.

## Getting support

Search existing issues before opening a new one. Include the skill name, the agent tool you use, the repository commit, your operating system, and the exact command and error text. For skill behaviour problems, add a small redacted prompt and explain what the skill should have done.

Never include cloud credentials, tokens, account identifiers, private infrastructure details, or customer data. For security concerns, follow SECURITY.md.

## FAQ

### Which agent tools are supported?

The skills are designed to be portable across tools such as Claude Code, Antigravity and Gemini, Codex, Cursor, and Copilot. Follow INSTALLATION.md for the tool you use.

### Where do skills live?

Canonical skill content lives in `skills`. Tool-specific folders such as `.agents`, `.claude`, and `.cursor` should stay in sync through the project tooling rather than manual edits.

### What does eval-gated mean?

Skills are expected to pass the repository checks and evaluations before release. If a change affects skill behaviour, update or add evaluation material as described in CONTRIBUTING.md and SKILL-AUTHORING-STANDARD.md.

### How do I check my change locally?

Run the repository checks documented in the README and Makefile, including `make check` where available. Report the exact failing gate if a check fails.

## Troubleshooting

### A skill is not discovered by my agent tool

Confirm the skill was installed for that tool, restart the tool, and check that the skill folder and front matter match nearby skills. Run the sync step documented in INSTALLATION.md after pulling new changes.

### Generated folders are out of sync

Edit the canonical source in `skills`, then run the documented sync command, such as `make sync-all` where available. Review the generated diff before committing.

### `make check` fails

Read the first failing gate, fix that issue, and re-run the same command. Common causes include Markdown lint errors, missing front matter, broken links, and stale generated files.

### An evaluation fails

Run the single failing evaluation first. Check whether the skill instructions changed, whether the expected behaviour is still correct, and whether the test input contains secrets or environment-specific assumptions.

### A skill suggests an unsafe cloud change

Stop before applying it. Capture a redacted prompt and response, note the cloud provider and service, and report the issue so the guardrails can be improved.
