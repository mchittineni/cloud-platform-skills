# Installation

Install this library into whichever agent runtime you use. `skills/` is the source of truth; every
runtime target (`.claude/skills/`, `.agents/skills/`, `.cursor/rules/`, `AGENTS.md`, `CLAUDE.md`,
`.github/copilot-instructions.md`) is generated from it by `scripts/sync-all.py` and verified fresh
in CI, so all runtimes always see identical skill content.

Nothing here needs network access at runtime, and no gate needs a model or an API key.

## Requirements

| Requirement | Version | Needed for |
| --- | --- | --- |
| Python | 3.10 or newer | every quality gate (standard library only — no pip install) |
| Node.js | 24 or newer | markdown/JSON/YAML linting only (`make lint`), never to use a skill |
| `git` | any | cloning; not required if you install via the Claude Code marketplace |

Using the skills requires **only your agent**. Python and Node are for contributing.

## Claude Code and Claude Desktop

Skills are discovered automatically from `.claude/skills/<name>/SKILL.md`.

### Option A — marketplace (recommended)

Each domain is a separate plugin, so you install only what you need. A Kubernetes team should not
carry the FinOps or Azure catalogue in context.

```text
/plugin marketplace add mchittineni/cloud-platform-skills
/plugin install cloud-aws@cloud-platform-skills
/plugin list
```

| Plugin | Skills |
| --- | --- |
| `devops-core` | 15 |
| `devsecops-and-secops` | 9 |
| `sre-slo-sla-observability` | 5 |
| `cloud-aws` | 5 |
| `cloud-azure` | 3 |
| `cloud-gcp` | 3 |
| `platform-engineering` | 5 |
| `finops-cloud-economics` | 1 |
| `productivity` | 1 |

After installing or updating a plugin, reload it in the current session:

```text
/reload-plugins
```

### Option B — clone

```bash
git clone https://github.com/mchittineni/cloud-platform-skills
cd cloud-platform-skills
```

`.claude/skills/` is already committed and current, so the clone is ready to use as a project.
Claude Code also reads individual skill folders under `~/.claude/skills`. From the clone, copy
the skill you want to use across projects:

```bash
skill=terraform-iac-modules
mkdir -p "$HOME/.claude/skills"
destination="$HOME/.claude/skills/$skill"
if [ ! -e "$destination" ] && [ ! -L "$destination" ]; then
  cp -R "$PWD/.claude/skills/$skill" "$destination"
fi
```

Repeat with each skill name you want. The command skips existing folders and links with that name.
If your system supports directory symlinks, use `ln -s` in place of `cp -R` to follow edits in the clone.

## Use the skills in your own project

The sections below for Codex, Cursor and Copilot describe working **inside a clone of this
repository**. To use a skill in your own Terraform or Kubernetes repository, copy it into a folder
your agent reads. Codex, Cursor and Copilot all load `SKILL.md` folders directly:

| Tool | Project folder it reads | Docs |
| --- | --- | --- |
| Codex | `.agents/skills/` | [Codex skills](https://developers.openai.com/codex/skills) |
| Cursor | `.agents/skills/` or `.cursor/skills/` | [Cursor skills](https://cursor.com/docs/skills) |
| GitHub Copilot | `.github/skills/`, `.claude/skills/` or `.agents/skills/` | [Copilot agent skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) |
| Claude Code | `.claude/skills/` | [Claude Code skills](https://code.claude.com/docs/en/skills) |

### With Node.js: the `skills` installer

Run this from the root of your own repository. It copies one skill into `.agents/skills/` (read by
Codex, Cursor and Copilot) and links it into `.claude/skills/` for Claude Code:

```bash
npx skills@1.11.0 add mchittineni/cloud-platform-skills --skill terraform-iac-modules --agent codex cursor claude-code -y
```

List every skill the installer can see with `npx skills@1.11.0 add mchittineni/cloud-platform-skills --list`.
The [installer](https://github.com/vercel-labs/skills) is a third-party tool: pin its version, as
above, and read what it wrote before you commit it. CI installs one skill into an empty project with
this exact version on every pull request, and fails if the installer lists fewer skills than
`skills/` contains.

### Without Node.js: copy the folder

```bash
git clone --depth 1 https://github.com/mchittineni/cloud-platform-skills "$HOME/src/cloud-platform-skills"
mkdir -p .agents/skills
cp -R "$HOME/src/cloud-platform-skills/.agents/skills/terraform-iac-modules" .agents/skills/
```

Use `.claude/skills/` (or `.github/skills/`) as the destination instead when that is the folder your
tool reads. Copy only the skills your repository needs: the agent reads every installed
description when it picks a skill, so unrelated skills cost context and routing accuracy.

To update, run the same command again (or `git -C "$HOME/src/cloud-platform-skills" pull` before
the copy). To pin a version, check out a release tag in the clone, or use a release download from
[Download a release and verify it](#download-a-release-and-verify-it).

## Google Antigravity and Gemini CLI

```bash
bash scripts/gemini-install.sh                    # workspace only: ./.agents/skills
bash scripts/gemini-install.sh --global           # also installs to ~/.gemini/skills
bash scripts/gemini-install.sh --global --link    # symlink instead of copy, so edits track
```

This regenerates `.agents/skills/<name>/SKILL.md` and the `.agents/rules/` routing index
(`GEMINI.md` and `AGENTS.md`) that Gemini reads on startup. `scripts/export-to-antigravity.sh` is a
thin wrapper over `python3 scripts/sync-all.py --only agents` for the same targets.

## OpenAI Codex CLI, OpenClaw, Amp, Jules

These read the [Open AGENTS.md standard](https://agents.md). Clone the repository — `AGENTS.md` at
the root carries the engineering principles and the full routing table, and is picked up
automatically with no configuration.

```bash
git clone https://github.com/mchittineni/cloud-platform-skills
cd cloud-platform-skills
```

## Cursor

Clone the repository. `.cursor/rules/` is read automatically:

- `00-index.mdc` — `alwaysApply: true`, the routing index and engineering principles only
- `skills/<name>.mdc` — `alwaysApply: false`, fetched on request when its description matches

That split is deliberate: the index is small enough to stay resident, and individual skills load
only when relevant, which is what keeps routing accurate.

```bash
bash scripts/export-to-cursor.sh   # wrapper for: python3 scripts/sync-all.py --only cursor,copilot
```

## GitHub Copilot

Clone the repository. `.github/copilot-instructions.md` carries the principles and routing index and
is picked up automatically for the repository.

## Download a release and verify it

Each GitHub release after v1.1.0 carries one zip per plugin, `skills-manifest.json` and
`SHA256SUMS`, with a [GitHub artifact attestation](https://docs.github.com/en/actions/concepts/security/artifact-attestations)
that proves each file was built by this repository's release workflow. Use it when you need a fixed
version, or when your network cannot reach GitHub's git endpoints.

```bash
VERSION=1.2.0
gh release download "v${VERSION}" --repo mchittineni/cloud-platform-skills \
  --pattern "cloud-aws-${VERSION}.zip" --pattern SHA256SUMS
sha256sum --check --ignore-missing SHA256SUMS
gh attestation verify "cloud-aws-${VERSION}.zip" --repo mchittineni/cloud-platform-skills
unzip -q "cloud-aws-${VERSION}.zip" -d cloud-aws
```

On macOS use `shasum -a 256 --check --ignore-missing SHA256SUMS`. A checksum only proves the file
matches the list next to it; the attestation proves who built both. Each zip unpacks to a plugin
folder with `.claude-plugin/plugin.json` and its skills, which you can add as a local Claude Code
plugin or copy into one of the project folders above.

## Verify the installation

Local gates cannot prove installation works, so check it in the agent itself. Ask a question that
should trigger exactly one skill and confirm the right one loads:

| Prompt | Should load |
| --- | --- |
| "Our EKS pods are failing to get IPs" | `aws-eks-enterprise-patterns` |
| "Set an SLO for our checkout API" | `sli-slo-error-budget-design` |
| "A leaked access key was already used" | `secops-incident-triage-forensics` |

If the wrong skill loads, that is a routing defect worth an issue — the offline routing eval
(`python3 scripts/run-evals.py`) is a proxy for this behaviour, not a substitute for it.

## Using the library correctly

Read the index, load **one** skill whose triggers match, read its `## When to Use This Skill` block
first, and follow the "Route elsewhere" pointers. **Never bulk-load the library.** These skills are
written for progressive disclosure and lose accuracy when concatenated into always-on context —
depth beyond a skill body lives in its `references/` and `scripts/`, loaded on demand.

## Contributing setup

Only needed if you are changing skills. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full pipeline.

```bash
make check     # every quality gate — stdlib Python only, no install step
make lint      # markdownlint + prettier + ruff (installs its own pinned toolchain)
make hooks     # install the same gates as pre-commit hooks
```

`make lint` installs Node tools from `package.json` via `npm ci` and `ruff` into a repo-local
`.venv-lint`, both at pinned versions. Nothing is installed into your system Python.

## Uninstall

| Runtime | Remove |
| --- | --- |
| Claude Code (marketplace) | `/plugin uninstall <domain>@cloud-platform-skills` |
| Claude Code (clone) | Remove only the individual copies or links you added under `~/.claude/skills/`. If you linked the whole directory with an older guide, verify it points to this clone before removing that symlink. |
| Gemini / Antigravity | For a global install, remove only the individual copies or links from this library under `~/.gemini/skills/`. For a workspace install, remove the clone when you no longer need it. |
| Cursor | delete `.cursor/rules/00-index.mdc` and `.cursor/rules/skills/` |
| Codex / Copilot | delete the cloned repository |
| Your own project | delete the skill's folder from `.agents/skills/`, `.claude/skills/` or `.github/skills/` |
