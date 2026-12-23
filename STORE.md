# Marketplace listing — cloud-platform-skills

> A library of <!-- sync:skills -->47<!-- /sync --> evaluated, compliance-gated engineering skills for Cloud, Platform, SRE, Security and FinOps.
> Portable across Claude Code, Antigravity/Gemini CLI, Codex, Cursor and GitHub Copilot.

## Install

### Claude Code

```text
/plugin marketplace add mchittineni/cloud-platform-skills
/plugin install cloud-aws@cloud-platform-skills
/plugin list
```

Install only the domains you need — each is a separate plugin, so a Kubernetes team does not
carry the FinOps or Azure catalogue in context.

| Plugin | Skills | Covers |
| --- | --- | --- |
| `devops-core` | 15 | Linux, Git, Docker, CI/CD, Terraform, Helm, GitOps, progressive delivery, DR, DORA, load testing |
| `devsecops-and-secops` | 9 | SAST/SCA/SBOM, Vault & KMS, Falco runtime detection, CSPM/CIS, incident forensics, AI/LLM agent security, detection engineering, policy-as-code, SLSA supply chain |
| `sre-slo-sla-observability` | 5 | SLI/SLO/error budgets, OpenTelemetry, host monitoring, incident command, chaos engineering |
| `cloud-aws` | 5 | Landing zone and network foundation, EKS, IAM zero-trust, migration 6Rs, scalability & HA |
| `cloud-azure` | 3 | AKS landing zones, CAF platform architecture, Entra ID and PIM governance |
| `cloud-gcp` | 3 | Org hierarchy & keyless CI, IAM deny policies and org guardrails, GKE multi-tenancy |
| `platform-engineering` | 5 | Service mesh, 12-factor services, Backstage IDP, AWS serverless/event-driven, LLM inference on Kubernetes |
| `finops-cloud-economics` | 1 | FinOps lifecycle, allocation, commitments, unit economics |
| `productivity` | 1 | Skill authoring meta-skill |

### Other runtimes

```bash
git clone https://github.com/mchittineni/cloud-platform-skills
cd cloud-platform-skills

bash scripts/gemini-install.sh --global   # Gemini CLI / Antigravity
# Codex CLI / OpenClaw / Amp / Jules: AGENTS.md is read automatically
# Cursor: .cursor/rules/ is picked up automatically
# Copilot: .github/copilot-instructions.md is picked up automatically

# Or add one skill to your own repository (Codex, Cursor, Copilot, Claude Code):
npx skills@1.11.0 add mchittineni/cloud-platform-skills --skill terraform-iac-modules --agent codex cursor claude-code -y
```

## What makes these different

- **Evaluated, not asserted.** <!-- sync:evals -->240<!-- /sync --> eval cases; a skill only ships if its own description wins its
  own trigger prompts against all <!-- sync:siblings -->46<!-- /sync --> siblings in an offline word-overlap check. Held-out prompts in
  plain user words are scored separately, so the gate's 100% is not mistaken for real-model routing.
- **Compliance-gated.** Every skill passes an 8-point inspection covering destructive commands,
  credential leakage, description accuracy, and **agent-directed harm** — the risk that matters
  when an agent executes instructions with your credentials.
- **Progressive disclosure.** Every `SKILL.md` is under 200 lines and declares when to route
  elsewhere, so an agent loads one skill instead of a library.
- **Anti-patterns included.** Every recommendation states what fails in production and why.

## Verify before you trust

These skills instruct an agent that holds your credentials. Read `SECURITY.md`, pin to a commit
rather than tracking `main` in automated pipelines, and run agents with short-lived scoped
credentials.

## Support

- Issues: <https://github.com/mchittineni/cloud-platform-skills/issues>
- Security: private reporting per [SECURITY.md](SECURITY.md)
- Licence: MIT
