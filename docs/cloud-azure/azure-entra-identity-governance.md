# Microsoft Entra ID & Azure RBAC Identity Governance

!!! info "Skill metadata"
    **Name** `azure-entra-identity-governance` · **Level** `senior` · **Tags** `azure` `entra-id` `rbac` `pim` `conditional-access` `workload-identity` `identity-governance`

    "Microsoft Entra ID and Azure RBAC governance: custom roles and management-group role assignments, Privileged Identity Management eligible vs active assignments with approval and expiry, Conditional Access MFA and legacy-auth blocking with break-glass exclusions, managed identities, workload identity federation, and access reviews. Use when engineers hold permanent Owner on production subscriptions and need just-in-time elevation with an approver, when GitHub Actions deploys to Azure with a stored service principal secret, when every user must be forced onto MFA and old IMAP/POP clients blocked without locking admins out, or when auditors ask who still has access."

    Source: [`skills/cloud-azure/azure-entra-identity-governance/SKILL.md`](https://github.com/mchittineni/cloud-platform-skills/blob/main/skills/cloud-azure/azure-entra-identity-governance/SKILL.md)


## When to Use This Skill

**Triggers — load this skill when:**

- Standing Owner/Contributor must become just-in-time, approved and time-limited, or custom roles and role assignments must be designed at management group scope
- Conditional Access must require MFA and block legacy authentication without tenant lockout
- CI/CD or Azure workloads must authenticate without client secrets, or privileged access needs recurring reviews

**Route elsewhere when:**

- AKS pods authenticating with Entra Workload ID -> `azure-aks-enterprise-landing-zones`
- Landing zone, network topology, Azure Policy and tagging -> `azure-cloud-engineering-patterns`
- Storing or rotating application secrets and keys -> `secrets-management-vault-kms`
- Benchmarking tenant posture against CIS controls -> `cloud-security-posture-cspm-cis`

## 1. Privileged Access with PIM at Management Group Scope (Terraform)

Assign roles to **groups**, at the **management group** that owns the subscriptions, and make every privileged role **eligible** rather than active. The role management policy is what turns eligibility into real control: without it, activation needs no approval and lasts the default duration.

```hcl
data "azurerm_management_group" "landing_zones" { name = "mg-landing-zones" }
data "azuread_group" "platform_admins" { display_name = "grp-platform-admins" }
data "azuread_group" "pim_approvers"   { display_name = "grp-pim-approvers" }
data "azurerm_role_definition" "contributor" {
  name  = "Contributor"
  scope = data.azurerm_management_group.landing_zones.id
}
resource "azurerm_pim_eligible_role_assignment" "platform_contributor" {
  scope              = data.azurerm_management_group.landing_zones.id
  role_definition_id = data.azurerm_role_definition.contributor.id
  principal_id       = data.azuread_group.platform_admins.object_id
  justification      = "Platform on-call elevation, reviewed quarterly"
  schedule {
    expiration { duration_days = 180 }   # eligibility itself expires; renew through review
  }
}
resource "azurerm_role_management_policy" "contributor_policy" {
  scope              = data.azurerm_management_group.landing_zones.id
  role_definition_id = data.azurerm_role_definition.contributor.id
  activation_rules {
    maximum_duration                   = "PT4H"   # one working session, not a day
    require_approval                   = true
    require_justification              = true
    require_multifactor_authentication = true
    approval_stage {
      primary_approver {
        object_id = data.azuread_group.pim_approvers.object_id
        type      = "Group"
      }
    }
  }
  eligible_assignment_rules { expire_after = "P180D" }
  active_assignment_rules   { expire_after = "P15D" }  # blocks new permanent active grants
}
# Custom job-function role: explicit actions, no wildcard on the provider namespace.
resource "azurerm_role_definition" "vm_operator" {
  name              = "VM Operator (custom)"
  scope             = data.azurerm_management_group.landing_zones.id
  assignable_scopes = [data.azurerm_management_group.landing_zones.id]
  permissions {
    actions = ["Microsoft.Compute/virtualMachines/read", "Microsoft.Compute/virtualMachines/start/action",
               "Microsoft.Compute/virtualMachines/restart/action", "Microsoft.Resources/subscriptions/resourceGroups/read"]
  }
}
```

Custom role limits that bite at management group scope: only **one** management group may appear in `assignable_scopes`, and a role with `data_actions` cannot be assigned at the management group itself — only on the subscriptions beneath it. Find the standing access you are replacing before you remove it: `az role assignment list --scope /providers/Microsoft.Management/managementGroups/mg-landing-zones --role Owner --include-inherited --output table`.

## 2. Conditional Access Baseline with Break-Glass Exclusion (azuread)

```hcl
data "azuread_group" "break_glass" { display_name = "grp-emergency-access" }
locals {
  ca_baseline = {
    "CA001-All users-Require MFA"       = { client_app_types = ["all"], control = "mfa" }
    "CA002-All users-Block legacy auth" = { client_app_types = ["exchangeActiveSync", "other"], control = "block" }
  }
}
resource "azuread_conditional_access_policy" "baseline" {
  for_each     = local.ca_baseline
  display_name = each.key
  state        = "enabledForReportingButNotEnforced"   # report-only until sign-in impact is read
  conditions {
    client_app_types = each.value.client_app_types     # "other" = IMAP, POP, SMTP AUTH: cannot do MFA
    applications { included_applications = ["All"] }
    users {
      included_users  = ["All"]
      excluded_groups = [data.azuread_group.break_glass.object_id]  # one exclusion, every policy
    }
  }
  grant_controls {
    operator          = "OR"
    built_in_controls = [each.value.control]
  }
}
```

Every blocking policy excludes the emergency access group; flip `state` to `enabled` only after reading report-only sign-in impact. The Terraform identity needs `Policy.ReadWrite.ConditionalAccess` and `Policy.Read.All`. Emergency access accounts: at least two, cloud-only (`*.onmicrosoft.com`), phishing-resistant auth (FIDO2 passkey or certificate) different from normal admins, Global Administrator assigned **permanent active** in PIM, a sign-in alert on every use, and a sign-in test at least every 90 days.

## 3. Managed Identities & Workload Identity Federation for CI

```hcl
resource "azurerm_user_assigned_identity" "deploy_prod" {
  name                = "id-deploy-payments-prod"
  resource_group_name = "rg-identity-prod"
  location            = "eastus2"
}
resource "azurerm_federated_identity_credential" "github_prod" {
  name                      = "github-payments-production"
  user_assigned_identity_id = azurerm_user_assigned_identity.deploy_prod.id
  issuer                    = "https://token.actions.githubusercontent.com"
  audience                  = ["api://AzureADTokenExchange"]
  subject                   = "repo:acme/payments:environment:production"  # exact match, no wildcards
}
resource "azurerm_role_assignment" "deploy_prod" {
  scope                = "/subscriptions/<subscription-id>/resourceGroups/rg-payments-prod"
  role_definition_name = "Contributor"
  principal_id         = azurerm_user_assigned_identity.deploy_prod.principal_id
}
```

<!-- example: fragment -->
```yaml
permissions:
  id-token: write   # lets the job request the OIDC token
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production   # must match the federated subject
    steps:
      - uses: azure/login@v2
        with:
          client-id: ${{ vars.AZURE_CLIENT_ID }}
          tenant-id: ${{ vars.AZURE_TENANT_ID }}
          subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
```

A pipeline should hold no Azure secret. A subject mismatch fails silently at token exchange, so pin the `environment` in the workflow and the credential together. Federation is supported only on **user-assigned** identities (max 20 federated credentials each), never system-assigned.

## 4. Access Reviews for Privileged Groups

Because PIM eligibility is granted to groups, an access review of each group's membership is the recertification. Create it through Microsoft Graph (requires `AccessReview.ReadWrite.All`):

```json
{
  "displayName": "Quarterly review - grp-platform-admins",
  "scope": { "@odata.type": "#microsoft.graph.accessReviewQueryScope", "queryType": "MicrosoftGraph",
             "query": "/groups/00000000-0000-0000-0000-000000000000/transitiveMembers" },
  "reviewers": [{ "query": "/groups/00000000-0000-0000-0000-000000000000/owners", "queryType": "MicrosoftGraph" }],
  "settings": {
    "instanceDurationInDays": 14, "justificationRequiredOnApproval": true,
    "defaultDecisionEnabled": true, "defaultDecision": "Deny", "autoApplyDecisionsEnabled": true,
    "recurrence": { "pattern": { "type": "absoluteMonthly", "interval": 3 }, "range": { "type": "noEnd", "startDate": "2027-01-04" } }
  }
}
```

Save it as `review.json` and run `az rest --method post --url https://graph.microsoft.com/v1.0/identityGovernance/accessReviews/definitions --body @review.json`. `defaultDecision: Deny` with auto-apply means an unanswered access review removes access — the safe failure for privileged groups.

## 5. Choosing Assignment and Identity Types

| Need | Use | Why not the alternative |
| --- | --- | --- |
| Humans who occasionally change prod | PIM eligible + approval + MFA, `PT1H`–`PT4H` | Active assignment is a standing target for token theft |
| Read-only or low-risk job function | Active, time-bound, to a group | Eligibility adds friction with no risk reduction |
| Emergency access accounts | Active permanent Global Administrator | Eligible + approval can lock the tenant if approvers are gone |
| Azure resource calling another Azure service | System-assigned managed identity | Lifecycle tied to the resource; nothing to clean up |
| Identity shared by several resources, or used by CI | User-assigned managed identity | Pre-provisioned and assignable before the resource exists; supports federation |
| CI outside Azure (GitHub, GitLab, Terraform Cloud) | Workload identity federation | Client secrets expire, leak and need rotation |
| Delegating "can grant access" to a team | Role Based Access Control Administrator with a condition | User Access Administrator can grant itself Owner |

## 6. Best Practices & Anti-Patterns

- **Do** assign roles to groups, never directly to users — group membership is what access reviews and PIM govern — and keep subscription owners to three or fewer, all eligible. **Anti-pattern:** per-user assignments nobody can enumerate when someone changes teams, or "everyone on the platform team is Owner"; one phished laptop becomes full control of production.
- **Do** list explicit actions in custom roles. **Anti-pattern:** `Microsoft.Compute/*`, which silently grants every future action the provider adds.
- **Do** roll out Conditional Access in report-only first. **Anti-pattern:** enforcing a tenant-wide block with no break-glass exclusion — the fix requires the access the policy just removed.
- **Do** pin federated subjects to an environment or protected branch. **Anti-pattern:** trusting `pull_request` subjects for a production identity, so unreviewed pull request code can run with production credentials.
- **Do** set `expire_after` on eligible assignments so access ends unless renewed. **Anti-pattern:** permanent eligibility, which turns PIM into a slower form of standing access.

## Sources

Last checked: 2026-12-18

- [Manage emergency access admin accounts](https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/security-emergency-access) — two cloud-only accounts, CA exclusion, permanent active Global Administrator, 90-day validation
- [Assign Azure resource roles in Privileged Identity Management](https://learn.microsoft.com/en-us/entra/id-governance/privileged-identity-management/pim-resource-roles-assign-roles) — eligible vs active assignment semantics
- [Azure custom roles](https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles) — one management group in AssignableScopes, DataActions not assignable at management group scope
- [Block legacy authentication with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-block-legacy-authentication) — Exchange ActiveSync + Other clients, report-only rollout
- [Create trust between a user-assigned managed identity and an external IdP](https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation-create-trust-user-assigned-managed-identity) — audience value, exact subject match, 20-credential limit, no system-assigned support
