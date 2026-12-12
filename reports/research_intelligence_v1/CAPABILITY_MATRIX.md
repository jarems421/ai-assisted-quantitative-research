# Capability matrix: eight adaptive dimensions

**Status: IMPLEMENTED_TESTED on synthetic fixtures.** No dimension acquires data.
A sample-dependent dimension executes only when the caller supplies a verified
child dataset.

| Dimension | Compiler | Executes on a synthetic child | Required evidence or precondition | Refusal boundary |
| --- | --- | --- | --- | --- |
| `MODEL` | `adaptive._apply_dimension` | Yes | parent model equals `from` | a different model is refused when `from` does not match |
| `COST` | `adaptive._apply_dimension` | Yes | gross/net/turnover decomposition | only a higher cost; a weaker assumption is refused |
| `PORTFOLIO` | `adaptive._apply_dimension` | Yes | declared field and value | `hold_mode: DRIFT` stays fixed; unknown field refused |
| `HORIZON` | `adaptive._apply_dimension` | Compiler path only; not executed without a rebuilt target | `target_built: true`; a child sample that extends past the parent range; regenerated folds for a longer target; inference overlap/lag/block updated | field-only relabel of a precomputed target; earlier sample; missing or unchanged folds |
| `POWER` | `adaptive._apply_dimension` | Yes, with a larger verified sample | more observations and `power_analysis.smallest_detectable_effect` | unchanged sample; missing power analysis |
| `POPULATION` | `adaptive._apply_dimension` | Compiler path only; no admissible parent class is produced by the current synthetic engine | `materiality_basis`; Crucible filter objects; a verified child dataset | a broader population is refused for insufficient-evidence and model failures; missing dataset, basis or filter fields |
| `MEASUREMENT` | `adaptive._apply_dimension` | Yes, with a direction-contradicted parent and a verified child dataset | `new_source_or_join: true`; declared predictor or outcome | stage error without a verified result is refused as operational; undeclared feature replacement without `replace: true` |
| `REPLICATION` | `adaptive._apply_dimension` | Refused without an independent sample | a verified child dataset with zero observation overlap with the parent | a renamed or sliced parent; any overlap; confirmation exposure overlap |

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
- Target construction for a new horizon.
- A successful independent replication without an independent sample.
- A second conductor, a second adaptation rule or a second anchor form.
