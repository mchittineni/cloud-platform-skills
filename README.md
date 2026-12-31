# Cloud & Platform Engineering Skills (`cloud-platform-skills`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Skills](https://img.shields.io/badge/Skills-47-blue.svg)](#skill-index)
[![Quality tier](https://img.shields.io/badge/Quality-POWERFUL%20100%2F100-brightgreen.svg)](#quality-gates)
[![Eval pass rate](https://img.shields.io/badge/Routing%20evals-100%25%20(2%20documented%20residuals)-brightgreen.svg)](#quality-gates)
[![Runtimes](https://img.shields.io/badge/Runtimes-Claude%20%7C%20Antigravity%20%7C%20Codex%20%7C%20Cursor%20%7C%20Copilot-purple.svg)](#use-it-in-your-agent)
[![CI](https://github.com/mchittineni/cloud-platform-skills/actions/workflows/skills-ci.yml/badge.svg)](https://github.com/mchittineni/cloud-platform-skills/actions/workflows/skills-ci.yml)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=000000)](https://buymeacoffee.com/mchittineni)
[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-24292F?style=for-the-badge&logo=githubsponsors&logoColor=EA4AAA)](https://github.com/sponsors/mchittineni)

This library contains <!-- sync:skills -->47<!-- /sync --> production-grade, evaluated engineering skills for **Cloud, Platform, SRE, Security and
FinOps** work — portable across every major AI coding agent, and usable by humans as runbooks,
ADRs and SOPs.

Each skill is a routing decision plus an expert body: it declares the symptoms that should load
it, the sibling skill to use instead when the task is adjacent, production-shaped artifacts, and
the anti-patterns that cause incidents.

## Why this library is different

- **Every skill is evaluated, not just written.** <!-- sync:evals -->240<!-- /sync --> eval cases (at least 3 should-trigger and
  2 should-not-trigger per skill) gate CI through an offline harness. It is a quick check of word
  overlap between a prompt and each skill's description, not a model of how an agent picks a skill:
  gated routing is **100%**, with two near-ties between sibling security skills recorded as
  justified residuals. A separate set of held-out prompts in plain user words
  ([`evals/held-out.json`](evals/held-out.json)) is reported beside it and never gates; that is the
  honest number for routing on wording the descriptions were not written for. Model-graded runs
  live in [`evals/model/`](evals/model/).
- **Every skill is compliance-gated.** A deterministic 8-point inspection covers destructive
  commands, credential leaks, description accuracy, stdlib-only scripts, frontmatter validity,
  reference resolution, line budget, and eval completeness. Average score: **100/100**.
  All <!-- sync:skills -->47<!-- /sync --> skills reached POWERFUL tier.
- **Progressive disclosure is enforced.** Generated context files carry an index, never full skill
  bodies. Every `SKILL.md` is at most 200 lines. A few skills (`write-a-skill`,
  `policy-as-code-opa-kyverno`) move extra depth into a `references/` folder; most fit in one file.
- **One source of truth.** `skills/` is authoritative; every runtime target is generated and
  CI-verified as fresh.

## Use it in your agent

| Runtime | How skills are discovered | Setup |
| --- | --- | --- |
| **Claude Code / Desktop** | `.claude/skills/<name>/SKILL.md`, auto-discovered | Clone the repo, or `/plugin marketplace add mchittineni/cloud-platform-skills` then `/plugin install <domain>` |
| **Google Antigravity / Gemini CLI** | `.agents/skills/`, `.agents/rules/GEMINI.md` | `bash scripts/gemini-install.sh --global` |
| **OpenAI Codex CLI** | `SKILL.md` folders in `.agents/skills/`; `AGENTS.md` routing table | In your own repo: `npx skills@1.11.0 add mchittineni/cloud-platform-skills --skill <name> --agent codex`; or clone this repo |
| **Cursor** | `SKILL.md` folders in `.agents/skills/` or `.cursor/skills/`; `.cursor/rules/` in this repo | In your own repo: `npx skills@1.11.0 add mchittineni/cloud-platform-skills --skill <name> --agent cursor`; or clone this repo |
| **GitHub Copilot** | `SKILL.md` folders in `.github/skills/`, `.claude/skills/` or `.agents/skills/`; `.github/copilot-instructions.md` | In your own repo: copy the skill folder (see [INSTALLATION.md](INSTALLATION.md#use-the-skills-in-your-own-project)); or clone this repo |
| **OpenClaw / Amp / Jules** | `AGENTS.md` + YAML frontmatter triggers | Clone the repo |

Full per-runtime steps, a manual copy command for people without Node, release downloads with
checksums and attestations, verification prompts and uninstall instructions are in
[INSTALLATION.md](INSTALLATION.md). Regenerate every target after editing a skill:

```bash
python3 scripts/sync-all.py
```

**How an agent should use this library:** read the index, load **one** skill whose triggers match,
read its `## When to Use This Skill` block first, and follow the "Route elsewhere" pointers. Never
bulk-load the library — these skills are written for progressive disclosure and lose accuracy when
concatenated into always-on context.

### Verify Claude Code plugin discovery

After installing the plugin, run `claude plugin details devops-core@cloud-platform-skills`.
The inventory should list all 15 skills. If it shows only six, Claude Code found the top-level
skills but missed the nine grouped by experience level. Claude Code searches one directory
below each configured root, so the generator lists the domain root and each nested directory
that directly contains skills.

After moving or adding skills, regenerate the manifests with
`python3 scripts/sync-all.py --only plugins` and run `python3 scripts/test_plugin_discovery.py`.
The test checks each plugin against its source files and advertised count, including duplicate
entries. It runs without Claude Code and does not verify marketplace installation.

## Skill index

### DevOps Core Progression (15)

| Skill | Level | Load when |
| --- | --- | --- |
| [`backup-and-disaster-recovery`](skills/devops-core/backup-and-disaster-recovery/SKILL.md) | senior | Use when designing a DR strategy, setting RPO/RTO targets, automating backups, or running a restore or failover exercise. |
| [`cicd-pipeline-design`](skills/devops-core/mid-level-automation/cicd-pipeline-design/SKILL.md) | mid | Use when a pipeline is slow because every job reinstalls dependencies, when long-lived AWS or cloud access keys stored as CI secrets must be removed, or when building, gating and speeding up a build-test-deploy workflow. |
| [`configuration-management-ansible`](skills/devops-core/configuration-management-ansible/SKILL.md) | mid | Use when applying a hardening or CIS baseline repeatably across many Ubuntu or RHEL hosts, refactoring a monolithic playbook into roles, or fixing a playbook that reports 'changed' on every run. |
| [`database-devops-lifecycle`](skills/devops-core/database-devops-lifecycle/SKILL.md) | senior | Use when adding, renaming or dropping a column on a large Postgres or MySQL table without downtime, running migrations from a deploy pipeline, or diagnosing read replicas lagging behind the primary and serving stale data. |
| [`devops-metrics-dora-kpis`](skills/devops-core/devops-metrics-dora-kpis/SKILL.md) | senior | Use when measuring delivery performance, building an engineering-metrics dashboard, or diagnosing why throughput or stability is poor. |
| [`docker-containerization-basics`](skills/devops-core/junior-foundation/docker-containerization-basics/SKILL.md) | junior | Use when writing or reviewing a Dockerfile, shrinking image size, fixing slow builds, or hardening containers before they reach a registry. |
| [`enterprise-iac-governance-terragrunt`](skills/devops-core/senior-staff-architect/enterprise-iac-governance-terragrunt/SKILL.md) | staff | Use when Terraform has been copy-pasted across many accounts or environments, or when non-compliant resources such as S3 buckets that are not encrypted or tagged must be blocked in CI before apply rather than found afterwards. |
| [`git-branching-merge-strategies`](skills/devops-core/junior-foundation/git-branching-merge-strategies/SKILL.md) | junior | Use when choosing a branching model, defining merge/rebase rules for a team, resolving conflicts, or recovering from a bad commit, push, or revert. |
| [`gitops-multi-cluster-argo-flux`](skills/devops-core/senior-staff-architect/gitops-multi-cluster-argo-flux/SKILL.md) | senior | Use when managing many clusters or environments declaratively, deciding how to structure repositories, branches and overlays to promote a release from staging to production, or debugging an Application stuck OutOfSync. |
| [`helm-kubernetes-deployment`](skills/devops-core/mid-level-automation/helm-kubernetes-deployment/SKILL.md) | mid | Use when authoring or reviewing a Helm chart, templating Kubernetes manifests, or debugging a failed or stuck Helm release. |
| [`linux-sysadmin-troubleshooting`](skills/devops-core/junior-foundation/linux-sysadmin-troubleshooting/SKILL.md) | junior | Use when a server or VM is degraded, crawling, or unresponsive and needs live hands-on diagnosis, when writes fail with 'No space left on device' despite free space, or when a stuck process must be traced. |
| [`performance-load-testing`](skills/devops-core/performance-load-testing/SKILL.md) | mid | Use when writing a k6 or Locust script, deciding whether an API can handle a peak traffic event, capacity planning before launch, or investigating why average latency looks fine while users report slowness. |
| [`scripting-and-automation`](skills/devops-core/scripting-and-automation/SKILL.md) | mid | Use when writing, reviewing, or hardening an operational script, cron job, or internal CLI tool. |
| [`terraform-iac-modules`](skills/devops-core/mid-level-automation/terraform-iac-modules/SKILL.md) | mid | Use when structuring or restructuring a Terraform repository across dev, staging and production environments, writing reusable modules, configuring a state backend, or investigating unexplained infrastructure drift. |
| [`zero-downtime-release-strategies`](skills/devops-core/senior-staff-architect/zero-downtime-release-strategies/SKILL.md) | senior | Use when releasing to a small percentage of traffic first while watching error rate and latency, when a bad deploy must roll back automatically without a human, or when choosing between canary, blue-green and rolling deployment. |

### DevSecOps & SecOps (9)

| Skill | Level | Load when |
| --- | --- | --- |
| [`ai-agent-security-llm-threats`](skills/devsecops-and-secops/ai-agent-security-llm-threats/SKILL.md) | senior | Use when an agent is given tools or credentials, when retrieved documents or repository files could carry injected instructions, or when reviewing an AI feature before it reaches production. |
| [`cloud-security-posture-cspm-cis`](skills/devsecops-and-secops/cloud-security-posture-cspm-cis/SKILL.md) | senior | Use when auditing an account or organization's security posture, finding unused and over-permissive permissions across hundreds of roles, preparing for a CIS or compliance review, or triaging misconfiguration findings. |
| [`container-runtime-security-falco`](skills/devsecops-and-secops/container-runtime-security-falco/SKILL.md) | senior | Use when alerting on attacker behaviour inside a running container such as an interactive shell being opened in production, writing or tuning a noisy Falco rule, or triaging a runtime alert. |
| [`detection-engineering-threat-hunting`](skills/devsecops-and-secops/detection-engineering-threat-hunting/SKILL.md) | senior | Use when security alerts are too noisy to act on, when deciding which detections to write and which telemetry to collect first, or when hunting for attacker activity nothing has alerted on. |
| [`policy-as-code-opa-kyverno`](skills/devsecops-and-secops/policy-as-code-opa-kyverno/SKILL.md) | senior | Use when privileged containers or pods without resource limits must be rejected at admission rather than reported, when admission policies need tests so a rule cannot silently stop matching, or when choosing between Kyverno and OPA Gatekeeper. |
| [`secops-incident-triage-forensics`](skills/devsecops-and-secops/secops-incident-triage-forensics/SKILL.md) | staff | Use when a host, container or cloud credential is suspected compromised, when a leaked access key found in a public repository has already been used, or when capturing evidence. |
| [`secrets-management-vault-kms`](skills/devsecops-and-secops/secrets-management-vault-kms/SKILL.md) | senior | Use when a database password or API key sits in a plain Kubernetes Secret or a manifest checked into Git, or when workloads need credential material injected at runtime without storing it. |
| [`shift-left-security-sast-sca`](skills/devsecops-and-secops/shift-left-security-sast-sca/SKILL.md) | mid | Use when adding code, dependency or image scanning to a CI pipeline, when a scanner reports hundreds of findings that developers now ignore and gates need tuning for false positives, or when a customer or auditor asks for an SBOM produced by the build. |
| [`supply-chain-security-slsa-sigstore`](skills/devsecops-and-secops/supply-chain-security-slsa-sigstore/SKILL.md) | senior | Use when release artifacts or container images need signing, provenance or attestation, when a customer or auditor asks which SLSA level a build meets, or when only trusted and verified images should be allowed to run in a cluster. |

### SRE, SLO/SLA & Observability (5)

| Skill | Level | Load when |
| --- | --- | --- |
| [`chaos-engineering-resilience-testing`](skills/sre-slo-sla-observability/chaos-engineering-resilience-testing/SKILL.md) | senior | Use when a failover or redundancy claim has never actually been tested, when planning a GameDay or resilience exercise, or when deciding whether it is safe to inject failure into production and how to bound it. |
| [`incident-management-and-postmortem`](skills/sre-slo-sla-observability/incident-management-and-postmortem/SKILL.md) | staff | Use when running or improving incident response, declaring severity, coordinating an active outage, or writing a post-mortem. |
| [`infrastructure-host-monitoring`](skills/sre-slo-sla-observability/infrastructure-host-monitoring/SKILL.md) | mid | Use when standing up monitoring or dashboards across a fleet of nodes, authoring or tuning infrastructure alert rules, or arranging to be paged before a filesystem fills rather than after it is already full. |
| [`prometheus-grafana-otel-tracing`](skills/sre-slo-sla-observability/prometheus-grafana-otel-tracing/SKILL.md) | senior | Use when instrumenting services so a latency spike can be followed to the exact trace and log line, building the metrics-logs-traces stack, or fixing missing telemetry and cardinality blowups. |
| [`sli-slo-error-budget-design`](skills/sre-slo-sla-observability/sli-slo-error-budget-design/SKILL.md) | senior | Use when defining reliability targets or an SLO target for a user-facing API or service, replacing noisy threshold alerts with burn-rate alerts, or governing releases against a spent budget. |

### AWS Cloud Architecture (5)

| Skill | Level | Load when |
| --- | --- | --- |
| [`aws-cloud-migration-strategies`](skills/cloud-aws/aws-cloud-migration-strategies/SKILL.md) | senior | Use when planning a datacenter exit or lease expiry, deciding whether a legacy monolith should be rehosted or refactored, or moving a large Oracle, SQL Server or Postgres database with minimal downtime. |
| [`aws-eks-enterprise-patterns`](skills/cloud-aws/aws-eks-enterprise-patterns/SKILL.md) | senior | Use when designing, scaling, hardening, or upgrading an EKS cluster, or fixing pod IP exhaustion and node-scaling problems. |
| [`aws-iam-zero-trust-policies`](skills/cloud-aws/aws-iam-zero-trust-policies/SKILL.md) | senior | Use when writing or reviewing an SCP or IAM policy, scoping down a role that has AdministratorAccess, or designing multi-account guardrails and federated access. |
| [`aws-landing-zone-networking`](skills/cloud-aws/aws-landing-zone-networking/SKILL.md) | staff | Use when an AWS estate has sprawled into dozens of unmanaged member account IDs with no OU structure, when VPCs reuse overlapping CIDRs and cannot be connected, or when every account pays for its own NAT gateways and outbound internet traffic is not inspected. |
| [`scalability-high-availability-patterns`](skills/cloud-aws/scalability-high-availability-patterns/SKILL.md) | senior | Use when a service must survive an availability zone failure, when it collapses under traffic spikes and drags downstream services with it, or when CPU is the wrong autoscaling signal. |

### Azure Cloud Architecture (3)

| Skill | Level | Load when |
| --- | --- | --- |
| [`azure-aks-enterprise-landing-zones`](skills/cloud-azure/azure-aks-enterprise-landing-zones/SKILL.md) | senior | Use when building or hardening AKS to an enterprise baseline, when AKS pods must authenticate to Key Vault or other Azure services without any stored secret, or when enforcing Kubernetes governance on Azure. |
| [`azure-cloud-engineering-patterns`](skills/cloud-azure/azure-cloud-engineering-patterns/SKILL.md) | senior | Use when designing an Azure landing zone or network topology, making Storage, SQL or other PaaS unreachable from the internet, or enforcing tagging and allowed regions across every subscription. |
| [`azure-entra-identity-governance`](skills/cloud-azure/azure-entra-identity-governance/SKILL.md) | senior | Use when engineers hold permanent Owner on production subscriptions and need just-in-time elevation with an approver, when GitHub Actions deploys to Azure with a stored service principal secret, when every user must be forced onto MFA and old IMAP/POP clients blocked without locking admins out, or when auditors ask who still has access. |

### GCP Cloud Architecture (3)

| Skill | Level | Load when |
| --- | --- | --- |
| [`gcp-cloud-engineering-patterns`](skills/cloud-gcp/gcp-cloud-engineering-patterns/SKILL.md) | senior | Use when designing a Google Cloud resource hierarchy or network, letting GitHub Actions or another external CI deploy to GCP without a service account key, or building a data perimeter. |
| [`gcp-gke-autopilot-multi-tenant`](skills/cloud-gcp/gcp-gke-autopilot-multi-tenant/SKILL.md) | senior | Use when designing a multi-tenant GKE platform, isolating tenant workloads, or choosing between Autopilot and Standard. |
| [`gcp-iam-organization-guardrails`](skills/cloud-gcp/gcp-iam-organization-guardrails/SKILL.md) | senior | Use when someone downloaded a service account JSON key and keys must be blocked everywhere, when even project Owners must be unable to delete production projects or edit custom roles, when gmail.com accounts keep getting roles, or when permanent Owner grants should become time-limited, approved access. |

### Coverage by cloud

The three clouds do not cover the same topics yet. A gap means an agent may answer that cloud's
question from another cloud's skill, so check this table before trusting an answer.

| Topic | AWS | Azure | GCP |
| --- | --- | --- | --- |
| Organization, landing zone and network foundation | `aws-landing-zone-networking` | `azure-cloud-engineering-patterns` | `gcp-cloud-engineering-patterns` |
| Identity and access in depth | `aws-iam-zero-trust-policies` | `azure-entra-identity-governance` | `gcp-iam-organization-guardrails` |
| Kubernetes | `aws-eks-enterprise-patterns` | `azure-aks-enterprise-landing-zones` | `gcp-gke-autopilot-multi-tenant` |
| Moving to the cloud | `aws-cloud-migration-strategies` | Missing | Missing |
| Serverless and events | `serverless-event-driven-architecture` | Missing | Missing |
| High availability and scaling | `scalability-high-availability-patterns` | Missing | Missing |

### Platform Engineering (5)

| Skill | Level | Load when |
| --- | --- | --- |
| [`api-gateway-service-mesh`](skills/platform-engineering/api-gateway-service-mesh/SKILL.md) | senior | Use when configuring ingress routing, enforcing zero-trust service-to-service traffic, or debugging mesh routing and mTLS failures. |
| [`cloud-native-microservices-patterns`](skills/platform-engineering/cloud-native-microservices-patterns/SKILL.md) | senior | Use when pods are killed during a deploy and drop in-flight requests, when Kubernetes restarts a container that is merely slow to start, or when refactoring a service to run correctly on Kubernetes. |
| [`internal-developer-portal-backstage`](skills/platform-engineering/internal-developer-portal-backstage/SKILL.md) | staff | Use when building self-service so developers can create a new production-ready service in one click, defining golden paths, onboarding services into a catalog, or measuring platform adoption. |
| [`llm-inference-platform-kubernetes`](skills/platform-engineering/llm-inference-platform-kubernetes/SKILL.md) | senior | Use when GPU nodes sit idle at night or overnight, when model pods keep restarting while weights load, or when deciding whether to host an open-weights model or pay per token. |
| [`serverless-event-driven-architecture`](skills/platform-engineering/serverless-event-driven-architecture/SKILL.md) | senior | Use when designing event-driven flows, choosing FIFO versus standard for per-customer ordering at high throughput, or when events are lost, duplicated or throttled. |

### FinOps & Cloud Economics (1)

| Skill | Level | Load when |
| --- | --- | --- |
| [`finops-framework-inform-optimize-operate`](skills/finops-cloud-economics/finops-framework-inform-optimize-operate/SKILL.md) | senior | Use when a cloud bill has jumped unexpectedly and the driver is unknown, when deciding whether to buy commitments, or when charging shared spend back to teams. |

### Productivity & Meta-Skills (1)

| Skill | Level | Load when |
| --- | --- | --- |
| [`write-a-skill`](skills/productivity/write-a-skill/SKILL.md) | staff | Use when creating, refactoring, auditing, or reviewing an AI agent skill in this repository or any skills library. |

## Quality gates

```bash
make check     # runs every gate below
make lint      # markdownlint + prettier + ruff (blocking in CI; installs its own pinned toolchain)

# or individually
python3 scripts/validate-skills.py --check-sync --strict   # structure, frontmatter, index and mirror sync
python3 scripts/run-evals.py --min-pass-rate 95            # routing + content-coverage evals
python3 scripts/compliance-check.py                        # 8-point compliance inspection
python3 scripts/audit-workflows.py                         # CI least-privilege, pinning, injection
python3 scripts/sync-all.py --check                        # generated targets are fresh
python3 scripts/generate-docs.py --check                   # documentation site is fresh
python3 scripts/check-examples.py                          # code blocks parse; no removed API versions
python3 -m unittest discover -s scripts -p 'test_*.py'     # unit tests for the gate scripts
python3 scripts/check-freshness.py                         # not a gate: versions past end of support (network)
python3 scripts/check-release.py --version X.Y.Z           # release consistency
```

| Gate | Current result |
| --- | --- |
| Structure, frontmatter, mirror sync | <!-- sync:skills -->47<!-- /sync --> passed, 0 failed, 0 warnings |
| Compliance (8-point) | <!-- sync:skills -->47<!-- /sync -->/<!-- sync:skills -->47<!-- /sync --> POWERFUL, average **100.0**, 0 blockers |
| Routing + coverage evals | overall **100.0%** POWERFUL, 2 documented residuals |
| Held-out routing (reported, not gated) | 42.6% of 94 plain-words prompts reach their skill; 5 of 10 no-skill prompts match nothing |
| Code examples | 92 blocks checked (JSON, YAML, Bash, Python), 0 findings |
| Workflow security audit | 0 blocker, 0 major, 0 minor across 6 workflows |
| Release consistency | tag, 9 plugin manifests, marketplace.json and CHANGELOG agree |
| Linters (`make lint`) | markdownlint 0 issues, prettier clean, ruff clean |

All gates are stdlib-only Python 3.10+, run offline, need no model or API key, and are enforced in CI
(`.github/workflows/skills-ci.yml`, `security.yml`, `auto-release.yml`). Install them locally as
pre-commit hooks with `make hooks`. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full production
pipeline and [CHANGELOG.md](CHANGELOG.md) for what has shipped.

The bundled validators and the compliance check use the running Python interpreter's
`sys.stdlib_module_names` to identify standard-library imports without loading the modules.

Beyond content, the gates also hold the repository's own supply chain: every GitHub Action is pinned
to a commit SHA whose tag comment is verified, pin exceptions expire and are owned, and every lint
tool version has exactly one home (`package.json` for node, `RUFF_VERSION` in the `Makefile` for
ruff, `requirements-dev.txt` for the docs site) — a second copy inside a workflow fails check W13,
because a locally green lint run must mean the same thing CI means.

### Toolchain

| Tool | Version defined in |
| --- | --- |
| Python | `pyproject.toml`, workflow matrix |
| Node.js | `package.json` `engines`, `NODE_VERSION` |
| `markdownlint-cli2` | `package.json` |
| `prettier` | `package.json` |
| `ruff` | `RUFF_VERSION` in the `Makefile` |
| `mkdocs-material` | `requirements-dev.txt` |

## Security

These skills are **instructions an agent executes with your credentials**, so the threat model is
not the usual dependency-CVE one. The highest-severity defect here is a malicious or careless
instruction — exfiltration, concealment from the operator, confirmation bypass, an unguarded
destructive command. `scripts/compliance-check.py` scans skill content in CI. The security workflow
also audits workflow configuration and reviews dependency changes on public pull requests.
For a local pass that includes a Git history scan, install Gitleaks and run `make scan`.

Before trusting these skills in an automated pipeline: read [SECURITY.md](SECURITY.md), pin to a
commit rather than tracking `main`, and run agents with short-lived scoped credentials so a bad
instruction has a bounded blast radius.

## Repository layout

```text
cloud-platform-skills/
├── skills/<domain>/<skill-name>/     # SOURCE OF TRUTH
│   ├── SKILL.md                      # < 200 lines, frontmatter + routing block + expert body
│   ├── evals/evals.json              # 5 eval cases + must_cover anchors
│   ├── references/                   # optional: depth loaded on demand
│   ├── scripts/                      # stdlib-only Python CLI tools
│   └── assets/                       # templates, fixtures, expected output
├── scripts/                          # validate · run-evals · compliance-check · sync-all · generate-docs
├── templates/                        # skill-template/ + eval-schema.json
├── Makefile                          # every gate and linter, with the ruff pin
├── docs/ + mkdocs.yml                # generated documentation site
├── AGENTS.md · CLAUDE.md             # generated agent entrypoints
├── .claude/skills/ · .agents/skills/ # generated runtime mirrors
├── .cursor/rules/ · .github/copilot-instructions.md
└── .claude-plugin/marketplace.json   # generated plugin packaging
```

Everything outside `skills/`, `scripts/`, `templates/` and the root markdown files is generated —
edit a skill, then run `scripts/sync-all.py`.

## Skill anatomy

1. **Frontmatter** — `name` (matching the directory), a third-person `description` with explicit
   `Use when …` triggers, `level`, `tags`, `compatible_runtimes`.
2. **When to Use This Skill** — triggers, plus "Route elsewhere" cross-links.
3. **Production artifacts** — working Terraform, Kubernetes, CI, policy and script snippets.
4. **The reasoning that generalises** — decision tables and trade-offs, not just recipes.
5. **Best practices & anti-patterns** — what not to do, and why it fails in production.

## Contributing & licence

| Document | What it covers |
| --- | --- |
| [INSTALLATION.md](INSTALLATION.md) | Per-runtime install, verification and uninstall |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute — start here |
| [SKILL_PIPELINE.md](SKILL_PIPELINE.md) | The normative 9-phase production pipeline, gates and tiers |
| [SKILL-AUTHORING-STANDARD.md](SKILL-AUTHORING-STANDARD.md) | The normative content standard for a `SKILL.md` |
| [SECURITY.md](SECURITY.md) | Threat model, reporting, and the consumer trust boundary |
| [CHANGELOG.md](CHANGELOG.md) | What shipped, and what is explicitly unverified |

New skills must pass all gates and ship at POWERFUL tier. Start from
`templates/skill-template/`. Licensed under the [MIT License](LICENSE).
