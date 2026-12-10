# Evidence integrity V001: dataset eligibility and refusal rules

**2026-12-10. IMPLEMENTED OFFLINE. SYNTHETIC FIXTURES ONLY. NO VENDOR EXTRACT, LICENCE OR LIVE PANEL.**
Branch `completion/evidence-operations`. Code: `src/research/lab_v1/eligibility.py`,
`src/research/lab_v1/quality.py`, `src/research/lab_v1/pit.py`.

This note closes the internally resolvable part of readiness criterion R-01. It does not
claim that a real panel exists. It does not certify a vendor, a timestamp or a market result.

---

## 1. The gap this note closes

The point-in-time builder already enforced vintages, as-of joins, link windows, delisting
returns, split adjustment and a realised-target clock. Two gaps survived:

1. **A verified panel was treated as a usable panel.** `campaign._validate` compared the
   panel hash and the fixture label, and nothing else. A panel with a `FAIL` quality report
   could start a campaign.
2. **A legacy V001 manifest had no metadata binding.** Its bytes verified against their own
   hash, but `fixture`, `licence` and `universe` were asserted labels. Nothing re-derived
   them, so a rename could not be caught.

Both are now refused in code, not in prose.

## 2. What eligibility means

`python -m src.research.lab_v1 pit-eligibility --manifest M --purpose P` returns one record.
It is read-only, deterministic, path-free and carries no clock.

A purpose states what the panel will be used for. Different purposes need different evidence:

| Purpose | Accepts | Meaning |
| --- | --- | --- |
| `DEMO` | `SYNTHETIC` | A mechanical rehearsal. The chain must run. No claim about markets follows. |
| `RETROSPECTIVE_PILOT` | `RETROSPECTIVE`, `PUBLIC` | A declared retrospective panel. Quality must be computed. |
| `LIVE_PILOT` | `PUBLIC`, `LICENSED` | A panel that could carry a point-in-time claim about real securities. |

The status is `ELIGIBLE`, `ELIGIBLE_WITH_WARNINGS` or `REFUSED`. A refusal names one reason
code. `--requires-features` adds the requirement that a published vintage exists, because a
price-only panel cannot support an as-of fundamental predictor.

## 3. Refusal rules

| Code | Refused for | Why |
| --- | --- | --- |
| `DATASET_NOT_VERIFIED` | All | The panel does not re-derive from its retained inputs. |
| `FIXTURE_NOT_ELIGIBLE:<fixture>` | Per purpose | A synthetic panel cannot enter a pilot. A retrospective panel cannot enter a live pilot. |
| `SOURCE_KIND_NOT_ELIGIBLE:<kind>` | Per purpose | The declared source kind must match the purpose. |
| `LEGACY_V001_METADATA_UNBOUND` | Pilot purposes | A V001 manifest has no spec hash, so its labels are asserted, not bound. |
| `QUALITY_FAILED` | All | A gate reported a defect. |
| `QUALITY_NOT_COMPUTED` | Pilot purposes | A slice inherits its verified parent report and gate results. A missing parent report is not a pass. |
| `QUALITY_GATES_ABSENT` | Pilot purposes | No measured gate report exists. |
| `GATE_FAILED:<gate>` | All | A named gate (delisting coverage, link window, identifier reuse, target clock) failed. |
| `SURVIVORSHIP_UNKNOWN` | `LIVE_PILOT` | The universe is not declared point-in-time. |
| `DELISTING_POLICY_DECLARED_ABSENT` | `LIVE_PILOT` | A return panel without delisting returns overstates performance. |
| `LICENCE_PLACEHOLDER` | Pilot purposes | `UNKNOWN`, `NONE`, `TBD` and `N/A` are not a licence. |
| `CUSTODY_MISSING` | Licensed sources | A licensed extract needs one verified dataset-level custody record. |
| `CUSTODY_USE_NOT_PERMITTED` | All | The custody record does not permit research use. |
| `CUSTODY_DELISTED_EXCLUDED` | `LIVE_PILOT` | The custody record states that delisted names are absent. |
| `CUSTODY_NOT_POINT_IN_TIME` | `LIVE_PILOT` | The custody record states that the vendor overwrites history. |
| `KNOWN_DEFECTS_DECLARED` | `LIVE_PILOT` | A declared defect is a statement that the panel is not campaign-grade. |
| `PIT_FEATURE_ABSENT` | With `--requires-features` | There is no published vintage to join as of a decision date. |

A `WARN` from the quality report stays a warning. It is recorded in the eligibility record and
in the handoff, so a reader sees it. It is not silently promoted to a pass.

The grade is a property of the dataset, not of the request. `evidence_grade` is derived from the
fixture class (`SYNTHETIC`, `PUBLIC`, `LICENSED`) and the record carries `own_grade`: the
strongest purpose the panel can serve on its own and the result of that evaluation. A
`RETROSPECTIVE_PILOT` request against a public panel therefore reports `evidence_grade: LIVE`
and `own_grade: {purpose: LIVE_PILOT, status: ...}`. A weaker purpose cannot relabel the panel.

## 4. The four clocks and the other point-in-time concerns

| Concern | Where it is enforced | What it cannot do |
| --- | --- | --- |
| Observation clock | `date` on every price row | Nothing: a supplied date is not authenticated. |
| Availability clock | `available_at`; refused when later than `date` | Cannot prove a vendor's publication time. |
| Ingestion clock | `ingested_at`; refused when earlier than `available_at`; used by `decision_clock: INGESTED_AT` | Cannot prove receipt time. |
| Target-realisation clock | `target_realised_at`; a target is blank until its horizon closes; no earlier than the target row's selected clock | Cannot prove the outcome was knowable earlier. |
| Restatements and vintages | Latest vintage with `published_at <= decision - lag`; two same-day vintages for one period are refused | Cannot stop a vendor that overwrites its own history. |
| Delisting returns | Declared return on the last row; a missing or unexplained end is a `FAIL`; `0` is never filled | Cannot recover a return the vendor did not supply. |
| Historical universe | `universe.survivorship`; `UNKNOWN` refuses a live pilot | Cannot reconstruct index membership from a price file. |
| Corporate actions | Split divides earlier prices; a duplicate ex-date with a different ratio is refused | Cannot infer an undeclared action. |
| Identifier validity | Every row must sit inside a `(entity, sec_id)` window; overlapping windows are a `FAIL` | Cannot prove that a window is complete. |
| As-of joins | One declared rule, one lag, no hidden tie-break | Cannot certify that a fundamental was publicly known. |
| Missingness | Reported, never imputed; coverage gates are declared | A weak declared limit can still pass. |
| Source identity | `source.kind`, `source.name`, `source.received_at`, and the spec hash in the manifest | The name is declared, not authenticated. |
| Licence binding | `licence` must be real; a licensed panel needs a verified custody record; the record's use, delisting and point-in-time facts are read | Cannot prove that the terms were honoured. |
| Reconstruction | `pit-verify` re-derives the panel and the quality report byte for byte from retained inputs | Cannot prove the inputs were complete. |

## 5. Adversarial synthetic data defects

Each defect is injected into a synthetic fixture and must be refused or reported. The focused
suite covers them:

| Defect | Result |
| --- | --- |
| Future `available_at` | Refused at build: `PRICE_ROW_n_FUTURE_AVAILABLE`. |
| `ingested_at` before `available_at` | Refused at build. |
| Duplicate key, same row | Refused as a duplicate. |
| Duplicate key, conflicting row | Refused: `CONFLICTING_DUPLICATE_KEY`. |
| Price outside a link window | Refused: `ENTITY_LINK_WINDOW`. |
| Two overlapping windows | Quality `FAIL`: `IDENTIFIER_REUSE`. |
| Price after the declared delisting | Refused: `PRICE_AFTER_DELISTING`. |
| Same-day vintages for one period | Refused: `AMBIGUOUS_VINTAGE`. |
| Vintage published before period end | Refused: `PUBLISHED_BEFORE_PERIOD_END`. |
| Entity that stops with no delisting record | Quality `FAIL`: `DELISTING_COVERAGE`. |
| Undated corporate action | Refused; a declared action with no row is a `FAIL`. |
| Two ratios on one ex-date | Refused: `DUPLICATE_CONFLICT`. |
| Non-finite price or return | Refused; the quality gate raises. |
| Thin entity coverage | Quality `FAIL`: `ENTITY_COVERAGE`. |
| A synthetic manifest renamed `PUBLIC` | Refused by spec binding, and refused again by eligibility. |
| A slice of a `FAIL` parent | Refused: `QUALITY_FAILED`, inherited from the verified parent. |
| A legacy V001 manifest presented for a pilot | Refused: `LEGACY_V001_METADATA_UNBOUND`. |

The tests are in `tests/test_pit_dataset_v1.py`, `tests/test_operational_integration_v1.py` and
`tests/test_pit_eligibility_v1.py`. They use synthetic fixtures only.

## 6. Where eligibility is enforced

- `investigation` writes the eligibility record into `INVESTIGATION_HANDOFF_V001`. A refusal
  becomes a blocker, so the handoff cannot be `READY_FOR_LAB`. `investigation-verify`
  re-derives the record and refuses a changed copy.
- `campaign._validate` calls eligibility for the purpose the fixture can support and refuses
  `DATASET_NOT_ELIGIBLE:<codes>`. The plan value records the status, purpose, grade, own grade,
  refusals and warnings, so the owner-approved hash covers them. It also refuses a handoff whose
  review route is not `LAB_CAMPAIGN`.
- `dataset-custody` now has a CLI entry point. Before this branch, dataset custody could only be
  created by importing the module, so the documented command did not exist.

## 7. What this does not establish

- No real panel, vendor extract or licence record exists. R-03 and E-06 stay blocked.
- The quality limits are declared by the builder. A bad panel that declares weak limits can
  pass. The limits are visible in the report and in the plan.
- A refused code is a statement about declared inputs. It is not a finding about a market.
- Eligibility is checked twice for a handoff (build and verify) because the check calls
  `pit-verify` again. That is deliberate: readiness must not be trusted as text.

## 8. Checks

```sh
python -m unittest tests.test_pit_eligibility_v1 tests.test_pit_dataset_v1 \
  tests.test_operational_integration_v1 tests.test_investigation_handoff_v1
python -m src.research.lab_v1 pit-eligibility --manifest <manifest> --purpose LIVE_PILOT
python -m src.research.docs_index build
```
