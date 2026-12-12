# Capability matrix: eight adaptive dimensions

**Status: IMPLEMENTED_TESTED on synthetic fixtures for seven dimensions.
POPULATION has compiler support only because the engine emits no admissible
parent class.** No dimension acquires data. A sample-dependent dimension
executes only when the caller supplies a verified child dataset.

| Dimension | Compiler | Executes on a synthetic child | Required evidence or precondition | Refusal boundary |
| --- | --- | --- | --- | --- |
| `MODEL` | `adaptive._apply_dimension` | Yes | parent model equals `from` | a different model is refused when `from` does not match |
| `COST` | `adaptive._apply_dimension` | Yes | gross/net/turnover decomposition | only a higher cost; a weaker assumption is refused |
| `PORTFOLIO` | `adaptive._apply_dimension` | Yes | declared field and value | `hold_mode: DRIFT` stays fixed; unknown field refused |
| `HORIZON` | `adaptive._apply_dimension` | Yes, with a rebuilt target and later folds | `target_built` receipt naming the builder; a child sample that contains the parent range and extends past it; a test window that begins after the parent range; every stored target value must equal the recomputed forward return; every parent observation must survive unchanged on all non-target fields | field-only relabel; fake receipt; target value mismatch; changed parent prices or features; earlier or disjoint sample; unchanged folds; a fold set with no test window after the parent range |
| `POWER` | `adaptive._apply_dimension` | Yes, with a larger verified sample | more observations and `power_analysis.smallest_detectable_effect` | unchanged sample; missing power analysis |
| `POPULATION` | `adaptive._apply_dimension` | Compiler path only; no admissible parent class is produced by the current synthetic engine | `materiality_basis`; Crucible filter objects; a verified child dataset | a broader population is refused for insufficient-evidence and model failures; missing dataset, basis or filter fields |
| `MEASUREMENT` | `adaptive._apply_dimension` | Yes, with a direction-contradicted parent and a verified child dataset | `new_source_or_join: true`; declared predictor or outcome | stage error without a verified result is refused as operational; undeclared feature replacement without `replace: true` |
| `REPLICATION` | `adaptive._apply_dimension` | Yes, on a disjoint synthetic date slice with new folds | a verified child dataset with zero observation overlap with the parent; new folds that differ from the parent and lie inside the child range | a renamed or sliced parent; any overlap; missing or reused folds; folds outside the child sample; confirmation exposure overlap |

## Shared enforcement

- One child id is one declaration. A second declaration for the same id is
  refused.
- A child outside the programme's declared dimensions needs the exact child plan
  hash.
- Every child runs through `campaign.run`, so it enters the same ledger, budget
  and status path.
- Trial and cost accounting derives from programme state; there are no fabricated
  defaults.
- A stage `ERROR` with no verified result is refused as operational, not
  diagnosed as a scientific failure.
- The parent stage result is re-read and its hash, classification and spec hash
  are cross-checked against the summary.

## Not implemented by design

- Automatic dataset acquisition.
- A real target contract with corporate actions, market calendars and vendor rules.
- A successful independent replication on a genuinely independent sample.
- A second conductor, a second adaptation rule or a second anchor form.
