# AWS Multi-Account Landing Zone & Network Foundation

!!! info "Skill metadata"
    **Name** `aws-landing-zone-networking` · **Level** `staff` · **Tags** `aws` `landing-zone` `control-tower` `organizations` `transit-gateway` `ipam` `networking` `cloud`

    "AWS multi-account landing zone and network foundation: AWS Organizations OU and account structure, Control Tower landing zone, Account Factory and controls, a Log Archive and Security Tooling account pair, VPC IPAM address space and CIDR planning, Transit Gateway vs Cloud WAN, and centralized egress through NAT gateways and AWS Network Firewall. Use when an AWS estate has sprawled into dozens of unmanaged member account IDs with no OU structure, when VPCs reuse overlapping CIDRs and cannot be connected, or when every account pays for its own NAT gateways and outbound internet traffic is not inspected."

    Source: [`skills/cloud-aws/aws-landing-zone-networking/SKILL.md`](https://github.com/mchittineni/cloud-platform-skills/blob/main/skills/cloud-aws/aws-landing-zone-networking/SKILL.md)


## When to Use This Skill

**Triggers — load this skill when:**

- A new or sprawling AWS estate needs an OU/account structure and a Control Tower landing zone
- New accounts must be vended consistently (Account Factory / AFT) with baseline controls
- VPC address space must be planned across accounts and Regions without overlap (IPAM)
- VPCs must be interconnected (Transit Gateway or Cloud WAN) with centralized, inspected egress

**Route elsewhere when:**

- Writing SCPs, IAM policies or permission boundaries -> `aws-iam-zero-trust-policies`
- Pod IP exhaustion and cluster networking inside EKS -> `aws-eks-enterprise-patterns`
- Moving workloads into the new accounts (7 Rs, waves) -> `aws-cloud-migration-strategies`
- Scoring accounts against CIS or detecting drift at scale -> `cloud-security-posture-cspm-cis`
- Terragrunt layout for many accounts and environments -> `enterprise-iac-governance-terragrunt`

## 1. Account & OU Structure (the decision everything else hangs off)

| OU | Accounts | Why it is separate |
| --- | --- | --- |
| Root / management | Management (payer) only | It is exempt from SCPs; anything deployed here is ungoverned |
| Security | Log Archive, Security Tooling (Control Tower "Audit") | Immutable logs and delegated admin for GuardDuty / Security Hub live outside workload blast radius |
| Infrastructure | Network (TGW, IPAM, egress, Route 53 Resolver), Shared Services | Network admins own routing; workload teams cannot alter it |
| Workloads | `<app>-prod`, `<app>-nonprod` per team | Account = blast radius + billing boundary; prod and non-prod never share an account |
| Sandbox | Per-developer, budget-capped | Experiments without network connectivity to prod |
| Policy Staging, Suspended, Exceptions | As needed | Test guardrails before rollout; quarantine accounts; isolate deviations explicitly |

Rules: OUs group accounts by **policy**, not by org chart — a re-org should not move accounts.
Keep it shallow (Control Tower governs nested OUs, but every level multiplies the guardrails you
must reason about). Use the management account for Organizations, billing and Control Tower only.

## 2. Control Tower Landing Zone 4.0 & Controls (Terraform, management account)

```hcl
resource "aws_controltower_landing_zone" "this" {
  version = "4.0"
  manifest_json = jsonencode({
    governedRegions  = ["us-east-1", "eu-west-1"] # ungoverned Regions get no baseline
    accessManagement = { enabled = true }          # IAM Identity Center
    centralizedLogging = {
      enabled   = true
      accountId = "111122223333" # Log Archive
      configurations = {
        loggingBucket       = { retentionDays = 365 }
        accessLoggingBucket = { retentionDays = 3650 }
      }
    }
    config        = { enabled = true, accountId = "444455556666" } # aggregator in Security Tooling
    securityRoles = { enabled = true, accountId = "444455556666" }
    backup        = { enabled = false } # all `enabled` flags are mandatory in 4.0
  })
}

resource "aws_controltower_control" "ebs_encrypted" {
  control_identifier = "arn:aws:controltower:us-east-1::control/AWS-GR_ENCRYPTED_VOLUMES"
  target_identifier  = "arn:aws:organizations::<mgmt-account-id>:ou/o-exampleorgid/ou-exam-workloads"
}
```

- Landing zone **4.0** dropped `organizationStructure` from the manifest: you own the OU tree,
  with the one rule that the service-integration accounts sit in the same OU directly under root.
- Controls come in three behaviours: **preventive** (SCP/RCP-based), **detective** (AWS Config
  rules) and **proactive** (CloudFormation hooks). Enable them per OU; roll new ones into Policy
  Staging first. Authoring custom SCPs is out of scope here (see routing above).
- **Account Factory** vends accounts into an OU with the baseline applied; **Account Factory for
  Terraform (AFT)** (`aws-ia/control_tower_account_factory/aws`) makes vending a pull request
  with per-account customizations — use it once you vend more than a handful of accounts a month.

## 3. IPAM — CIDR Planning Before the First VPC

Overlapping `10.0.0.0/16` VPCs are the single most expensive landing-zone mistake: they cannot be
routed through Transit Gateway, and renumbering means rebuilding. Delegate IPAM to the Network
account and allocate hierarchically (org → Region → environment → VPC):

```hcl
resource "aws_vpc_ipam_organization_admin_account" "network" { # run in management account
  delegated_admin_account_id = "222233334444"
}

resource "aws_vpc_ipam" "org" { # run in Network account from here down
  operating_regions { region_name = "us-east-1" }
  operating_regions { region_name = "eu-west-1" }
}

resource "aws_vpc_ipam_pool" "top" {
  address_family = "ipv4"
  ipam_scope_id  = aws_vpc_ipam.org.private_default_scope_id
}
resource "aws_vpc_ipam_pool_cidr" "top" {
  ipam_pool_id = aws_vpc_ipam_pool.top.id
  cidr         = "10.0.0.0/8"
}

resource "aws_vpc_ipam_pool" "use1_prod" {
  address_family                    = "ipv4"
  ipam_scope_id                     = aws_vpc_ipam.org.private_default_scope_id
  source_ipam_pool_id               = aws_vpc_ipam_pool.top.id
  locale                            = "us-east-1"
  allocation_default_netmask_length = 20 # every VPC gets a /20 unless it asks
  allocation_max_netmask_length     = 24
}
resource "aws_vpc_ipam_pool_cidr" "use1_prod" {
  ipam_pool_id = aws_vpc_ipam_pool.use1_prod.id
  cidr         = "10.16.0.0/14"
}
# Share use1_prod to the Workloads/Prod OU with aws_ram_resource_share; spoke VPCs then use
# ipv4_ipam_pool_id + ipv4_netmask_length instead of a hand-picked cidr_block.
```

Reserve ranges for on-premises, a second Region and future acquisitions **before** carving
pools. This design needs the default `advanced` IPAM tier: `tier = "free"` cannot hold private
scope pools, pools outside the home Region, or allocations to other accounts.

## 4. Transit Gateway Hub With Centralized, Inspected Egress

```hcl
resource "aws_ec2_transit_gateway" "hub" {
  amazon_side_asn                 = 64512
  auto_accept_shared_attachments  = "enable"  # spokes attach via RAM share to the org
  default_route_table_association = "disable" # explicit route tables = explicit segmentation
  default_route_table_propagation = "disable"
}
resource "aws_ec2_transit_gateway_route_table" "spokes" { transit_gateway_id = aws_ec2_transit_gateway.hub.id }
resource "aws_ec2_transit_gateway_route_table" "egress" { transit_gateway_id = aws_ec2_transit_gateway.hub.id }

resource "aws_ec2_transit_gateway_route" "spokes_default" { # all spoke internet traffic -> egress VPC
  transit_gateway_route_table_id = aws_ec2_transit_gateway_route_table.spokes.id
  destination_cidr_block         = "0.0.0.0/0"
  transit_gateway_attachment_id  = aws_ec2_transit_gateway_vpc_attachment.egress.id
}
resource "aws_ec2_transit_gateway_route" "spokes_no_east_west" { # spoke-to-spoke denied by default
  transit_gateway_route_table_id = aws_ec2_transit_gateway_route_table.spokes.id
  destination_cidr_block         = "10.0.0.0/8"
  blackhole                      = true
}
# Spoke attachments: associate with "spokes", propagate into "egress" (return path).
# Shared Services propagates into "spokes": its more-specific route beats the /8 blackhole.
```

Egress VPC path per AZ: TGW subnet `0.0.0.0/0` → Network Firewall endpoint → NAT gateway → IGW,
and the return route `10.0.0.0/8` from the NAT subnet points back at the firewall endpoint.
Firewall before NAT means rules see the real spoke source IP; add every spoke CIDR to the
stateful `HOME_NET` variable or that traffic is not evaluated. Pure egress like this does not
need appliance mode; **east-west inspection** through a firewall VPC does
(`appliance_mode_support = "enable"` on that attachment) or asymmetric return paths drop flows.
Alternatively, attach Network Firewall directly to the TGW (`transit_gateway_id` on
`aws_networkfirewall_firewall`): AWS manages the inspection VPC and enables appliance mode.

## 5. Decisions & Trade-offs

| Question | Choose | When |
| --- | --- | --- |
| Hub | **Transit Gateway** | 1–3 Regions, team comfortable owning route tables and inter-Region peering (static routes only) |
| Hub | **AWS Cloud WAN** | Many Regions/branches; want one JSON core network policy, segments as global VRFs, tag-based attachment mapping and network function groups for inspection |
| Hub | VPC peering | ≤ a few VPCs, no transitive routing needed — it does not scale past that |
| Egress | Centralized (above) | Many spokes; need one inspection point and fewer NAT gateways |
| Egress | Distributed NAT per VPC | Very high-volume egress where TGW per-GB processing exceeds NAT hourly savings |
| Interconnect cost | Gateway endpoints for S3/DynamoDB in every spoke | Always — keeps bulk data off TGW and NAT processing charges |
| Account vending | Control Tower Account Factory | Low volume, console-driven |
| Account vending | AFT | GitOps, per-account Terraform customizations, audit trail in PRs |

## 6. Best Practices & Anti-Patterns

- **Do** put the Network account's TGW and IPAM pools behind RAM shares scoped to OUs, not
  individual account IDs. **Don't** share to "anyone in the org": a sandbox account attached to
  the prod route table is a lateral-movement path.
- **Do** keep Log Archive write-only for workloads (Control Tower's bucket policy) and give
  security teams read via the Security Tooling account. **Don't** let anyone routinely sign in
  to Log Archive — that is where an attacker would erase their tracks.
- **Do** run workloads only in member accounts. **Don't** deploy in the management account:
  SCPs never apply to it, so a compromise there bypasses every guardrail.
- **Do** allocate VPC CIDRs only from IPAM pools. **Don't** let teams pick `10.0.0.0/16` "because
  it is the console default" — the overlap surfaces months later as an unroutable attachment.
- **Do** disable TGW default route table association/propagation. **Don't** rely on the default
  table: every new attachment instantly reaches every other one, i.e. a flat network.
- **Do** deploy one NAT gateway and firewall endpoint per AZ in the egress VPC. **Don't** use a
  single-AZ NAT: one AZ outage takes out internet egress for every account at once.
- **Do** compare TGW data-processing charges against NAT savings before centralizing; **don't**
  route S3 or ECR pulls through it when gateway/interface endpoints exist.

## Sources

Last checked: 2026-12-18

- [Launch your landing zone using the AWS Control Tower APIs](https://docs.aws.amazon.com/controltower/latest/userguide/lz-api-launch.html) — landing zone 4.0 manifest fields, mandatory `enabled` flags, removed `organizationStructure`
- [Recommended OUs and accounts](https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/recommended-ous-and-accounts.html) — Security, Infrastructure, Workloads, Sandbox and procedural OUs
- [Using the NAT gateway with AWS Network Firewall for centralized IPv4 egress](https://docs.aws.amazon.com/whitepapers/latest/building-scalable-secure-multi-vpc-network-infrastructure/using-nat-gateway-with-firewall.html) — firewall-before-NAT path, blackhole routes, `HOME_NET`, no appliance mode for pure egress
- [How AWS Transit Gateway works](https://docs.aws.amazon.com/vpc/latest/tgw/how-transit-gateways-work.html) — appliance mode, network function attachments for Network Firewall
- [What is AWS Cloud WAN?](https://docs.aws.amazon.com/network-manager/latest/cloudwan/what-is-cloudwan.html) — core network policy, segments, network function groups
