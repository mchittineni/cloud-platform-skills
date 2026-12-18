# Conftest on the Terraform plan

Open this when a guardrail must block a Terraform change in CI, before `apply`. It is the
shift-left half of section 4 of `../SKILL.md`.

Blocking at admission is too late for infrastructure: by then the bucket exists. Gate the plan.

```rego
# policy/terraform/s3.rego
package main

deny[msg] {
  r := input.resource_changes[_]
  r.type == "aws_s3_bucket"
  not r.change.after.tags.owner
  msg := sprintf("%s: missing required tag 'owner'", [r.address])
}
```

Inspect `r.change.actions` the same way to block _removals_ — a rule that only checks the final
state will happily allow encryption to be deleted.

```bash
terraform plan -out=tfplan
terraform show -json tfplan > tfplan.json
conftest test --policy policy/terraform tfplan.json   # non-zero exit fails the pipeline
```
