# Architecture exposure ledger V001

**2026-12-12. Offline record only. No provider call, data access, experiment or
approval is granted.**

`intelligence_v1/exposure_v1.py` records architecture comparisons that sit above
individual experiment trials. A holdout protects one experiment. It does not
protect the research process from repeated redesign against the same historical
observations. This ledger makes that exposure visible.

## What one row records

| Field | Purpose |
| --- | --- |
| `event_id`, `created_at`, `cohort_id`, `programme_id` | Identify the decision and its research cohort. |
| `change` | The one component changed, the old and new versions, and the reason. |
| `versions` | Commit, code schema, model registry, prompt hashes, policy hashes and source-manifest hashes. |
| `comparison` | Baseline, challenger, design, analysis unit, endpoint, protected tasks, equal-budget flag and practical margin. |
| `exposure` | Task and source hashes, whether outcomes or prior results were visible, which actors and contexts saw them, and the freshness claim. |
| `decision` | Status, basis and the condition that would reverse it. |
| `alternatives` | Every prior version considered and why it was dropped. |
| `previous_sha256`, `record_sha256` | Hash chain over the append-only file. |

The file is JSONL. `append` refuses a duplicate event id, a broken chain, a
changed record and a protected task that was already exposed. A
`GENUINE_FORWARD_UNSEEN` claim is refused when its task or source hash appears in
an earlier row. The row remains `authorises: []`.

## Commands

```sh
python -m src.research.intelligence_v1 exposure-record \
  --ledger runs/architecture.jsonl --event event.json
python -m src.research.intelligence_v1 exposure-check --ledger runs/architecture.jsonl
python -m src.research.intelligence_v1 exposure-report --ledger runs/architecture.jsonl
```

A missing ledger is refused by `exposure-check` and `exposure-report` with
`EXPOSURE_LEDGER_MISSING`; only `exposure-record` may start a new ledger. An
empty file is not evidence that no exposure occurred.

`append` and `record` are Python APIs. A caller supplies declared versions and
exposure; the module does not infer them from a model or a file. `exposure-record`
accepts one complete event object and appends it only when the schema, chain,
protected tasks and freshness claim pass.

## What it cannot do

- A ledger is not privacy protection. It records exposure; it does not prevent
  access.
- A reused task is not a fresh forward observation. The `freshness_claim` is a
  declaration, not proof.
- The ledger does not replace the programme journal, the experiment holdout, the
  one-use confirmation or the owner's review.
- Multiple AI contexts can share correlated biases. Agreement among them is not
  independent human review.

Use it with the [programme controls](research_lifecycle_v001.md), the
[empirical programme](https://github.com/jarems421/ai-assisted-quantitative-research/tree/research/empirical-programme/docs/empirical)
and the first-run evidence ledger.
