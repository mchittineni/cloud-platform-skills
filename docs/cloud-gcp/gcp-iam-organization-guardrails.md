# Google Cloud IAM Deny Policies, Identity Org Policies & Service Account Hygiene

!!! info "Skill metadata"
    **Name** `gcp-iam-organization-guardrails` · **Level** `senior` · **Tags** `gcp` `google-cloud` `iam` `deny-policy` `org-policy` `service-accounts` `least-privilege`

    "Google Cloud IAM guardrails beyond allow policies: IAM deny policies, identity Organization Policy constraints (iam.disableServiceAccountKeyCreation, iam.managed.allowedPolicyMembers, iam.automaticIamGrantsForDefaultServiceAccounts), keyless service account impersonation and Token Creator scoping, IAM Conditions, Privileged Access Manager, and IAM Recommender cleanup. Use when someone downloaded a service account JSON key and keys must be blocked everywhere, when even project Owners must be unable to delete production projects or edit custom roles, when gmail.com accounts keep getting roles, or when permanent Owner grants should become time-limited, approved access."

    Source: [`skills/cloud-gcp/gcp-iam-organization-guardrails/SKILL.md`](https://github.com/mchittineni/cloud-platform-skills/blob/main/skills/cloud-gcp/gcp-iam-organization-guardrails/SKILL.md)


## When to Use This Skill

**Triggers — load this skill when:**

- Service account keys, external members or default-SA Editor grants must be blocked organization-wide
- A permission must be impossible for everyone except a named group, whatever roles they hold
- Humans need temporary or approved elevation instead of standing Owner/Editor
- Over-granted roles must be found and removed with evidence

**Route elsewhere when:**

- Folder/project hierarchy, Shared VPC, VPC Service Controls, or Workload Identity Federation for CI -> `gcp-cloud-engineering-patterns`
- GKE tenant isolation and Workload Identity for pods -> `gcp-gke-autopilot-multi-tenant`
- CIS benchmark scoring across AWS, Azure and GCP -> `cloud-security-posture-cspm-cis`
- Storing and rotating application secrets -> `secrets-management-vault-kms`

## 1. Organization Identity Guardrails (Terraform)

Use the v2 `google_org_policy_policy` (dry-run and managed, parameterised constraints), not the
legacy `google_organization_policy`. Orgs created on or after 3 May 2024 already enforce a
baseline (`iam.allowedPolicyMemberDomains`, `iam.managed.disableServiceAccountKeyCreation`,
`iam.disableServiceAccountKeyUpload`, `iam.automaticIamGrantsForDefaultServiceAccounts`); older
orgs usually enforce none, so check first. `iam.serviceAccountKeyExpiryHours` caps unavoidable keys.

```hcl
locals {
  org = "organizations/123456789012"
  boolean_guardrails = toset([
    "iam.disableServiceAccountKeyCreation",                             # + SA HMAC keys; or iam.managed.*
    "iam.disableServiceAccountKeyUpload",                               # no external public keys
    "iam.automaticIamGrantsForDefaultServiceAccounts",                  # no Editor at SA creation
    "iam.managed.preventPrivilegedBasicRolesForDefaultServiceAccounts", # no Owner/Editor ever
  ])
}

resource "google_org_policy_policy" "identity" {
  for_each = local.boolean_guardrails
  name     = "${local.org}/policies/${each.key}"
  parent   = local.org
  spec {
    rules { enforce = "TRUE" }
  }
}

# Domain-restricted sharing, managed form (legacy: iam.allowedPolicyMemberDomains with is:C0xxxxxxx IDs)
resource "google_org_policy_policy" "allowed_members" {
  name   = "${local.org}/policies/iam.managed.allowedPolicyMembers"
  parent = local.org
  dry_run_spec { # observe violations first; promote to spec after review
    rules {
      enforce = "TRUE"
      parameters = jsonencode({
        allowedPrincipalSets  = ["//cloudresourcemanager.googleapis.com/organizations/123456789012"]
        allowedMemberSubjects = ["user:auditor@partner.example.com"]
      })
    }
  }
}
```

**IAM deny policy** — a permission nobody may use, even project Owners. Deny is checked before
allow; permissions use `service.googleapis.com/resource.verb`, and only [supported
permissions](https://cloud.google.com/iam/docs/deny-permissions-support) can be denied.

```hcl
resource "google_iam_deny_policy" "org_guardrails" {
  parent = urlencode("cloudresourcemanager.googleapis.com/organizations/123456789012")
  name   = "org-identity-guardrails"
  rules {
    description = "Custom roles and SA keys are owned by platform-security"
    deny_rule {
      denied_principals    = ["principalSet://goog/public:all"]
      exception_principals = ["principalSet://goog/group/gcp-platform-security@example.com"]
      denied_permissions = [
        "iam.googleapis.com/roles.create",
        "iam.googleapis.com/roles.update",
        "iam.googleapis.com/serviceAccountKeys.create",
      ]
    }
  }
  rules {
    description = "No project deletion where tagged env=prod"
    deny_rule {
      denied_principals  = ["principalSet://goog/public:all"]
      denied_permissions = ["cloudresourcemanager.googleapis.com/projects.delete"]
      denial_condition { # deny conditions accept resource tag functions only
        title      = "prod-only"
        expression = "resource.matchTag('123456789012/env', 'prod')"
      }
    }
  }
}
```

Managing deny policies needs `roles/iam.denyAdmin` — grant it to almost nobody, or the guardrail
is one self-service edit from gone (gcloud: `gcloud iam policies create --kind=denypolicies`).

## 2. Service Accounts Without Keys

```bash
# Grant impersonation on ONE service account, to a group — never project-wide
gcloud iam service-accounts add-iam-policy-binding \
  deployer@example-prod-project.iam.gserviceaccount.com \
  --member="group:prod-deployers@example.com" \
  --role="roles/iam.serviceAccountTokenCreator"

# gcloud mints a short-lived token per command; audit logs show both identities
gcloud storage ls gs://example-prod-bucket \
  --impersonate-service-account=deployer@example-prod-project.iam.gserviceaccount.com
```

Two different powers, often confused (`gcloud auth application-default login` takes the same
flag, so Terraform and SDKs need no key either):

| Role | Permission | Lets the holder |
| --- | --- | --- |
| `roles/iam.serviceAccountUser` | `iam.serviceAccounts.actAs` | Attach the SA to a VM, Cloud Run service, job — then act through that workload |
| `roles/iam.serviceAccountTokenCreator` | `iam.serviceAccounts.getAccessToken`, `signJwt` | Mint tokens as the SA directly |

Granted at **project** level, either covers every SA in the project — bind on the individual SA.

## 3. IAM Conditions and Privileged Access Manager

Conditions make a binding time-boxed or resource-scoped. They cannot be used on basic roles
(Owner/Editor/Viewer) or on `allUsers`/`allAuthenticatedUsers` — one more reason to retire them.

```bash
gcloud projects add-iam-policy-binding example-prod-project \
  --member="user:oncall@example.com" --role="roles/cloudsql.admin" \
  --condition='expression=request.time < timestamp("2027-01-15T00:00:00Z"),title=incident-4711-expiry'
```

For recurring elevation, Privileged Access Manager (PAM) replaces hand-made expiring bindings
with entitlements (`google_privileged_access_manager_entitlement`: `eligible_users`, the
`role_bindings` granted, `max_request_duration`, optional `approval_workflow`). Eligible users
request a grant with a justification; access is revoked automatically when it ends:

```bash
gcloud pam grants create --entitlement=prod-db-breakglass --location=global \
  --project=example-prod-project --requested-duration=3600s --justification="INC-4711 failover"
```

## 4. Choosing the Control

| Need | Use | Why not the others |
| --- | --- | --- |
| Give a team access | Allow policy, predefined role, on the narrowest resource | Deny/org policy grant nothing |
| Access only until a date or on tagged resources | Allow + IAM Condition | Deny conditions only see tags |
| Nobody (except a group) may use permission X, whatever roles exist | Deny policy with `exception_principals` | Removing roles one-by-one is never complete |
| A resource _configuration_ must be impossible (keys, external members) | Organization Policy constraint | Deny stops a permission, not a config shape, and has no domain logic |
| Standing admin is too risky but needed occasionally | PAM entitlement | Conditions lack request/approval/audit flow |
| Find what is over-granted today | IAM Recommender | Guessing breaks workloads |

## 5. Removing Unused Permissions with IAM Recommender

Compares granted permissions with the last 90 days of use; suggests `REMOVE_ROLE` or `REPLACE_ROLE`.

```bash
gcloud recommender recommendations list \
  --project=example-prod-project --location=global \
  --recommender=google.iam.policy.Recommender \
  --format="table(name.basename(), recommenderSubtype, priority, description)"
```

Apply them in the Terraform that owns the binding; a console Apply is undone by the next apply.

## 6. Best Practices & Anti-Patterns

- **Do** roll every new constraint out with `dry_run_spec` first; **don't** enforce
  `iam.managed.allowedPolicyMembers` blind — it also blocks the automatic Owner/Folder Admin
  grants made at project and folder creation, which looks like a broken project factory.
- **Do** keep a documented, tag-scoped or project-scoped exception for the rare system that truly
  needs a key; **don't** disable `iam.disableServiceAccountKeyCreation` org-wide to unblock one
  vendor, which re-opens key creation for every project.
- **Do** put a break-glass group in `exception_principals`; **don't** write a deny rule with
  no exception that covers the people who maintain it, or you cannot fix a bad rule quickly.
- **Don't** grant `roles/iam.serviceAccountUser` or Token Creator at project level "to make
  deployments work"; it lets any member become the project's most privileged SA.
- **Don't** treat the default SA's Editor grant as harmless — anyone who can attach it to a VM
  inherits project-wide Editor through that VM.

## Sources

Last checked: 2026-12-18

- [Deny policies](https://cloud.google.com/iam/docs/deny-overview) — deny-before-allow evaluation, rule fields, permission format, attachment points
- [Organization policy constraints](https://cloud.google.com/resource-manager/docs/organization-policy/org-policy-constraints) — IAM constraint names, managed variants and secure-by-default enforcement
- [Restricting identities by domain](https://cloud.google.com/resource-manager/docs/organization-policy/restricting-domains) — `iam.managed.allowedPolicyMembers` parameters and creation-grant side effect
- [google_iam_deny_policy](https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/iam_deny_policy) — Terraform deny policy arguments and URL-encoded parent
- [Privileged Access Manager overview](https://cloud.google.com/iam/docs/pam-overview) — entitlements, grants, approvals
