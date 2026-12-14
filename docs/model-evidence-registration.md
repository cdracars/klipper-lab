# December 14 model evidence registration

The initial pilot and private-config handoffs have been reconciled into
model-testing-ground. Their original pending statuses remain preserved as dated
source captures; they are not the current registration status.

The model catalog now contains three records:

- `klipper-review-20261214-preflight` preserves the model-free RAM refusal.
- `klipper-review-20261214-two-arms` preserves the batch-format failure and the
  evidence arm's incorrect macro judgments.
- `klipper-review-20261214-user-config` records the blinded private-case review
  and its verification limits.

The three source snapshots, catalog records, model-guide decision and next-step
note are backed up in private model-testing-ground commit
`3932b9b` on `evidence/klipper-review-20261214`. Its clean checkout passed catalog
validation, diff checks and 137 unit tests with five platform skips. No inference
was rerun by the backfill.

The same scoped additions were applied to the active model catalog so normal
local lookup can find them. Its original HEAD and staged tree were checked
unchanged. Existing unrelated edits remain in place. The active catalog also
passes validation. The backup branch has not been merged into main.

Lab's experiment source and aggregate results are backed up on
`experiment/local-review-pilot`. The final local Lab suite has eight passing
tests. Exact-commit CI was inspected for the pushed branches; no check runs were
registered. That is an absence of CI evidence, not a CI pass.

The private user config, detailed findings, prompts, raw model responses,
receipts and scratch candidate remain local. The original attachment hash still
matches. No printer settings or model services were changed. The separate local
specialist feasibility research remains in its own thread and report.
