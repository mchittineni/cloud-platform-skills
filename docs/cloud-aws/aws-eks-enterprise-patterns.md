# Enterprise AWS EKS Architecture & Karpenter Node Autoscaling

!!! info "Skill metadata"
    **Name** `aws-eks-enterprise-patterns` · **Level** `senior` · **Tags** `aws` `eks` `karpenter` `irsa` `kubernetes` `cloud`

    "Enterprise AWS EKS architecture: VPC CNI prefix delegation and IP planning, Karpenter NodePool/EC2NodeClass autoscaling, IRSA and EKS Pod Identity, add-on lifecycle, and upgrade strategy. Use when designing, scaling, hardening, or upgrading an EKS cluster, or fixing pod IP exhaustion and node-scaling problems."

    Source: [`skills/cloud-aws/aws-eks-enterprise-patterns/SKILL.md`](https://github.com/mchittineni/cloud-platform-skills/blob/main/skills/cloud-aws/aws-eks-enterprise-patterns/SKILL.md)


## When to Use This Skill

**Triggers — load this skill when:**

- An EKS cluster needs node autoscaling, IP planning, or add-on decisions
- Pods need AWS API access via IRSA or Pod Identity instead of node roles
- Cluster or node-group upgrades must be planned safely

**Route elsewhere when:**

- Account-level guardrails and SCPs -> `aws-iam-zero-trust-policies`
- Workload packaging -> `helm-kubernetes-deployment`
- Node cost optimization -> `finops-framework-inform-optimize-operate`

## 1. Karpenter NodePool & EC2NodeClass Specification

```yaml
apiVersion: karpenter.sh/v1
kind: NodePool
metadata:
  name: general-compute
spec:
  template:
    spec:
      requirements:
        - key: karpenter.sh/capacity-type
          operator: In
          values: ["spot", "on-demand"]
        - key: karpenter.k8s.aws/instance-category
          operator: In
          values: ["c", "m", "r"]
        - key: karpenter.k8s.aws/instance-generation
          operator: Gt
          values: ["5"]
      nodeClassRef:
        group: karpenter.k8s.aws # v1 requires group + kind, not just name
        kind: EC2NodeClass
        name: default-ec2-class
      expireAfter: 720h # 30-day node recycling; moved under template.spec in v1
  limits:
    cpu: "500"
    memory: 1000Gi
  disruption:
    consolidationPolicy: WhenEmptyOrUnderutilized
    consolidateAfter: 1m
---
apiVersion: karpenter.k8s.aws/v1
kind: EC2NodeClass
metadata:
  name: default-ec2-class
spec:
  amiSelectorTerms:
    - alias: al2023@latest # pin a tested version (al2023@vYYYYMMDD) in production
  role: "KarpenterNodeRole-Production"
  subnetSelectorTerms:
    - tags:
        karpenter.sh/discovery: "production-eks-cluster"
  securityGroupSelectorTerms:
    - tags:
        karpenter.sh/discovery: "production-eks-cluster"
```

---

## 2. EKS Production Hardening Guidelines

- **EKS Pod Identity / IRSA**: Never attach IAM policies directly to EC2 Worker Node IAM roles; use IAM Roles for Service Accounts (IRSA) or AWS EKS Pod Identity.
- **VPC CNI Prefix Delegation**: Enable `ENABLE_PREFIX_DELEGATION=true` to allow large pod densities per node without exhausting VPC subnets.
- **Control Plane Logging**: Send API, Audit, and Authenticator logs to Amazon CloudWatch with 30-day retention policies.

## Sources

Last checked: 2026-12-18

- [Amazon EKS Best Practices Guide](https://docs.aws.amazon.com/eks/latest/best-practices/introduction.html) — hardening, networking and scaling guidance
- [Assign more IP addresses to Amazon EKS nodes with prefixes](https://docs.aws.amazon.com/eks/latest/userguide/cni-increase-ip-addresses.html) — VPC CNI prefix delegation
- [Learn how EKS Pod Identity grants pods access to AWS services](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html) — Pod Identity versus IRSA
- [Karpenter: NodePools](https://karpenter.sh/docs/concepts/nodepools/) — `karpenter.sh/v1` NodePool fields, disruption and `expireAfter`
- [Karpenter: NodeClasses](https://karpenter.sh/docs/concepts/nodeclasses/) — `EC2NodeClass` and `amiSelectorTerms` aliases
