# Support FAQ and troubleshooting

This guide collects common questions and first checks for Cloud and Platform Engineering Skills. It complements the [README](https://github.com/mchittineni/cloud-platform-skills/blob/main/README.md), [INSTALLATION.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/INSTALLATION.md), [CONTRIBUTING.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/CONTRIBUTING.md), and [SECURITY.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/SECURITY.md).

## Getting support

See [SUPPORT.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/SUPPORT.md) for where to ask questions and what to include in a report. Never include cloud credentials, tokens, account identifiers, private infrastructure details, or customer data. For security concerns, follow [SECURITY.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/SECURITY.md).

## FAQ

### How do I browse and search skills?

Browse the `skills/` folder in this repository, or the topic folders under `docs/` such as `docs/cloud-aws`, `docs/cloud-azure` and `docs/cloud-gcp`. Use GitHub search in this repository to find a skill by name or keyword.

### Which cloud is a skill for?

Check the folder the skill lives in and the front matter in its `SKILL.md`. Skills under the AWS, Azure and GCP topic areas are for that cloud, while core, DevOps and platform skills are cloud neutral unless the skill says otherwise.

### How do I install a skill from this repo?

Follow [INSTALLATION.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/INSTALLATION.md) for the agent tool you use. It covers how skills are synced into each tool, so use the steps there rather than copying folders by hand.

### Which agent tools are supported?

The skills are designed to be portable across tools such as Claude Code, Antigravity and Gemini, Codex, Cursor, and Copilot. Follow [INSTALLATION.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/INSTALLATION.md) for the tool you use.

### Where do skills live?

Canonical skill content lives in `skills/`. Tool-specific folders such as `.agents`, `.claude`, and `.cursor` should stay in sync through the project tooling rather than manual edits. Run `make sync` and `make docs` to regenerate them.

### What does eval-gated mean?

Skills are expected to pass the repository checks and evaluations before release. If a change affects skill behaviour, update or add evaluation material as described in [CONTRIBUTING.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/CONTRIBUTING.md) and SKILL-AUTHORING-STANDARD.md.

### How do I check my change locally?

Run `make check` for the repository checks, and `make lint` separately for linting. Report the exact failing gate if a check fails.

## Troubleshooting

### A skill is not discovered by my agent tool

Confirm the skill was installed for that tool, restart the tool, and check that the skill folder and front matter match nearby skills. Run `make sync` after pulling new changes, and follow [INSTALLATION.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/INSTALLATION.md) for your tool.

### Generated files look out of date

Do not edit generated copies by hand. Edit the canonical skill in `skills/`, then run `make sync` and `make docs` so the tool-specific folders and documentation are regenerated.

### A check or lint fails

Run `make check` and `make lint`, read the first error, and fix that before rerunning. See [CONTRIBUTING.md](https://github.com/mchittineni/cloud-platform-skills/blob/main/CONTRIBUTING.md) for the contributor workflow.
