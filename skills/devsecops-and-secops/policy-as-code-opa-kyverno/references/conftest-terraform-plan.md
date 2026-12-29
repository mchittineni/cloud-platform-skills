# Conftest on the Terraform plan

Open this when a guardrail must block a Terraform change in CI, before `apply`. It is the
shift-left half of section 4 of `../SKILL.md`.

Blocking at admission is too late for infrastructure: by then the bucket exists. Gate the plan.

```rego
# policy/terraform/s3.rego
package main

deny contains msg if {
  some r in input.resource_changes
  r.type == "aws_s3_bucket"
  r.change.after != null
  not r.change.after.tags_all.Owner
  not r.change.after.tags.Owner
  msg := sprintf("%s: missing required tag 'Owner'", [r.address])
}
```

Use the same case-sensitive `Owner` key as the FinOps example. The AWS provider merges
`default_tags` into `tags_all`. Check `tags` too for an explicit owner when the merged map
is unknown at plan time. A delete has no final state to tag.

Inspect `r.change.actions` the same way to block _removals_ — a rule that only checks the final
state will happily allow encryption to be deleted.

```bash
terraform plan -out=tfplan
terraform show -json tfplan > tfplan.json
conftest test --policy policy/terraform tfplan.json   # non-zero exit fails the pipeline
```
