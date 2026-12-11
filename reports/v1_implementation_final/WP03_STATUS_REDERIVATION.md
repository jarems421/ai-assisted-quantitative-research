# WP-03 — Status re-derivation

**Baseline** `25f6475` (`development/v1-implementation`). **Owner** Workstream A.
**Files** `src/research/lab_v1/campaign.py`, `tests/test_status_rederivation_v1.py`.

## The defect

The audit finding C3-F01 is an outcome-manipulation finding: a campaign summary is
a derived record, but `campaign.status` compared counts and input hashes. It did
verify every stage result body, the plan, the PBO matrices and the confirmation
results. It did **not** recompute the summary's own claims — each experiment's
classification and status, the candidate flag and candidate fields, the candidate
set, PBO group membership, review-tier counts, the handoff binding or the
confirmation basis. A changed summary could therefore pass a `VERIFIED` check.

## What the correction does

`status` now calls `_rederive_status`, which recomputes from recorded artifacts,
never from the summary:

| Claim | Re-derived from | Refusal code |
| --- | --- | --- |
| Dataset identity | `plan.json` dataset hash and fixture | `SUMMARY_DATASET_CHANGED` |
| Selection policy | the hashed plan | `SUMMARY_POLICY_CHANGED` |
| Experiment set | the plan's declared experiments and `max_experiments` | `SUMMARY_EXPERIMENT_SET_CHANGED` |
| Experiment status | presence of recorded stages | `SUMMARY_OUTCOME_CHANGED` |
| Stage classification, spec hash, result path | the hashed stage result and its plan | `SUMMARY_OUTCOME_CHANGED` |
| Whetstone model, metrics, folds | the hashed Whetstone result body | `SUMMARY_OUTCOME_CHANGED` |
| Temper classification and cost variant | the hashed Temper result body | `SUMMARY_OUTCOME_CHANGED` |
| Candidate flag and candidate set | the base Temper classification | `CANDIDATE_SET_CHANGED` |
| Candidate fields | the base result, spec, tuning and Whetstone result | `CANDIDATE_SET_CHANGED` |
| Review-tier counts | the recorded experiments | `SUMMARY_REVIEW_TIERS_CHANGED` |
| PBO family membership | family, portfolio and costs from each base result | `PBO_MEMBERSHIP_CHANGED` |
| Ledger content | every result hash, family, status and derived outcome | `LEDGER_CONTENT_CHANGED` |
| Tuning content | `tuning.json` hash, chosen parameters, candidate count | `TUNING_CHANGED` |
| Handoff binding | the handoff file hash and row count | `HANDOFF_CHANGED` |
| Budget tuning count | the ledger's selection tuning rows | `BUDGET_ACCOUNTING_CHANGED` |
| Confirmation basis | the confirmation results, model, handoff row count and ledger rows | `CONFIRMATION_BASIS_CHANGED`, `LEDGER_CONTENT_CHANGED` |

The stop reason is now checked as a state machine: a failed Crucible must say
`ASSOCIATION_NOT_SUPPORTED`, a failed Whetstone `NO_INCREMENTAL_SKILL`, a failed
base Temper its own classification, a tuning error `TUNING_ERROR`, and a
successful pipeline must carry no stop. A missing later stage after a success must
be a budget or stage error.

The check is conservative. It re-verifies every stage result through the existing
`_verify_result`, which binds the result body, its spec, the spec plan and the
dataset bytes. It also requires that every ledger row with a result hash is claimed
by exactly one summary stage or cost variant, so a deleted or inserted row is
refused. Confirmation rows are matched to the confirmation record instead.

Plan hashing and run behaviour are unchanged. The diff touches only `status` and
new private helpers.

## C3-F01 reversal

A manipulated outcome is now detected even when the attacker recomputes the
ledger hash chain. The tests change one derived value at a time and require the
specific refusal code:

| Test | Mutation | Refusal |
| --- | --- | --- |
| `test_changed_classification_is_refused` | a summary Crucible classification | `SUMMARY_OUTCOME_CHANGED` |
| `test_changed_candidate_flag_is_refused` | a candidate flag | `SUMMARY_OUTCOME_CHANGED` |
| `test_changed_result_body_is_refused` | a recorded Whetstone result body | `STAGE_RESULT_CHANGED` |
| `test_changed_ledger_record_is_refused` | a ledger status with a **recomputed valid chain** | `LEDGER_CONTENT_CHANGED` |
| `test_changed_confirmation_basis_is_refused` | the confirmation handoff row count | `CONFIRMATION_BASIS_CHANGED` |
| `test_changed_pbo_membership_is_refused` | a PBO group's experiment list | `PBO_MEMBERSHIP_CHANGED` |
| `test_clean_status_is_verified` | none | `VERIFIED` |

## Commands and results

Run in a detached worktree at `25f6475` with only `campaign.py` and the new test
copied in, because two sibling work packages were mid-change on the shared
Temper and Whetstone contracts:

```bash
python -s -m unittest tests.test_status_rederivation_v1 -v
# Ran 7 tests in 10.458s — OK
```

Regression, in the same worktree:

```bash
python -s -m unittest tests.test_lab_v1 tests.test_operational_integration_v1
```

```
Ran 51 tests in 153.516s

OK
EXIT=0
```

Both suites passed with the re-derivation in place. They cover `status` on a real
synthetic campaign, artifact tampering, recovery and the operational index.

## Cross-component items for the integration agent

1. **Temper/Whetstone contract drift.** A sibling changed `temper_v1/contract.py`
   to require `costs.cost_basis` and `costs.financing_bps_per_year`, but the demo
   specs in `lab_v1/__main__.py` were not updated. `demo()` currently fails with
   `EXP-A_TEMPER_INVALID: COSTS: missing ['financing_bps_per_year']`. This is not
   a WP-03 defect; it must be resolved when WP-14 and WP-15 are integrated.
2. **Test inventory.** `tests/test_status_rederivation_v1.py` needs one reviewed
   entry in `tests/offline_inventory.json`. The main agent owns that shared file.
3. **CLI.** No command was added. `status` already has a CLI verb; the re-derived
   refusal appears through the existing `status` command.

## Claim boundary

This is engineering evidence. It shows that the recorded summary cannot silently
disagree with its artifacts. It is not evidence about any market, strategy or
scientific claim. Every output still carries `authorises: []`.
