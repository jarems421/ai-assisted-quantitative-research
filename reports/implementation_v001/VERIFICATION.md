# Lab scientific corrections: implementation and verification report

> **Integration note (2026-12-10).** This is workstream A's report for branch
> `work/lab-scientific-corrections-v2`. It records that branch's state and its
> full-suite results. After integration, the demo uses a separate PBO family for
> `EXP-C` (the weak strategy), the final DSR uses the family's cross-trial Sharpe
> dispersion, and a 50-experiment rehearsal has run. The authoritative integrated
> state and the final acceptance results are in
> `reports/implementation_v001/INTEGRATION_VERIFICATION.md`. The results below are
> not a verification of the integrated branch.

**2026-12-10. Branch `work/lab-scientific-corrections-v2`, based on `accc25d`. Worktree `C:/Users/runni/quant-lab-scientific-corrections`. No push to `main`. No live data, provider call, order or campaign authority.**

## Scope

This workstream owns the scientific engine and campaign execution path. It does not own Scout/Jev/Armoury, Quarry/Discovery/Anvil, Battle or final integration. The main checkout is shared with another workstream; only the scientific, test and documentation files below were copied into this worktree. The other workstream's `scout.py` and `intelligence_v1/` changes were not touched.

## Changes

| Area | File | Change |
| --- | --- | --- |
| Grouped PBO | `src/research/lab_v1/campaign.py` | Groups all completed base cost variants by identical portfolio and cost policy. Failing variants stay in the group. Stores matrix hash, PBO result hash, group screen and experiments. The campaign screen is PASS only when every candidate group passes. |
| Candidate-specific PBO | `src/research/lab_v1/campaign.py` | Attaches the candidate's own group screen. `PASS` is required; `FAIL` and `NOT_COMPUTED` block confirmation. |
| Final DSR accounting | `src/research/lab_v1/driver.py` | Reruns each candidate's base Temper configuration with `trials = selection_family_trials` after selection ends. The rerun is not added to the selection ledger. |
| Confirmation procedure | `src/research/lab_v1/driver.py`, `campaign.py` | Freezes `RETUNE_EACH_CONFIRMATION_FOLD` and `FIRST_ELIGIBLE_IN_DECLARED_ORDER`. Retunes each confirmation fold on its training rows and writes `model.per_fold`. Fixed-model candidates keep their declared model. |
| Target-horizon purge | `src/research/whetstone_v1/tuning.py` | Inner tuning gap is `embargo_days + target_horizon_days + 1`; result records `inner_purge_days`. |
| Status checks | `src/research/lab_v1/campaign.py` | Checks PBO result bodies and campaign screen, candidate group membership, final spec/result ownership and trial count, confirmation candidate, ranges, per-fold parameters, classifications and handoff hash. |
| Demo | `src/research/lab_v1/__main__.py` | Three strategies: EXP-A and EXP-B pass, EXP-C completes Temper but fails deflation. In the integrated demo EXP-C uses a different portfolio rule and is a separate PBO family. Adds `maximum_pbo` for the fail path. |
| Inventory | `tests/offline_inventory.json` | Declared lists and reasons match 35 Lab tests and 11 Whetstone tests. |
| Tests | `tests/test_lab_v1.py` | Adds grouped PBO, failed-variant inclusion, candidate PBO eligibility, PBO screen and block, final trial count, swapped-final and changed-PBO/confirmation tamper refusal, confirmation gap and inner purge coverage. |
| Documentation | `docs/lab_v1.md`, `reports/implementation_v001/READINESS.md`, `AGENTS.md` | PBO, DSR, purge, confirmation and readiness updated. |
| Campaign template | `config/lab_campaign_template.json` | Declares a review tier and an explicit maximum PBO. |
| Audit status | `reports/implementation_v001/LOOP_REGRESSION_AUDIT.md` | Records which audit gaps are now closed and which remain. |

## Interface contracts

### PBO

```text
LAB_PBO_V002
  status: COMPUTED | NOT_COMPUTED
  screen: PASS | FAIL | NOT_COMPUTED | NOT_APPLICABLE
  maximum: number
  groups[]:
    group: sha256 of {portfolio, costs}
    experiments: [experiment ids]
    status: COMPUTED | NOT_COMPUTED
    screen: PASS | FAIL | NOT_COMPUTED
    pbo: number | null
    matrix_sha256: sha256 | absent
    result_sha256: sha256 | absent
```

A group is comparable only when all entries share the same portfolio and cost policy. Every completed base variant enters its group, regardless of classification. A group needs at least two distinct, aligned return columns and 24 common dates. The campaign `screen` is `PASS` only when every candidate group passes; one failing candidate group makes it `FAIL`.

### Campaign summary

```text
LAB_CAMPAIGN_SUMMARY_V002
  selection_family_trials: complete ledger configurations before final evaluation
  confirmation_procedure: RETUNE_EACH_CONFIRMATION_FOLD
  confirmation_selection: FIRST_ELIGIBLE_IN_DECLARED_ORDER
  pbo: LAB_PBO_V002
  candidates[]:
    pbo_group: group hash
    pbo: {group, status, screen, pbo, experiments}
    pbo_pass: bool
    final_evaluation: {status, trials, classification, result_sha256, spec_sha256, spec_path, result_path}
    eligible: bool
    confirmation: CONFIRMED | REJECTED | NOT_RUN
```

### Confirmation

```text
LAB_CONFIRMATION_V001
  status: CONFIRMED | REJECTED
  procedure: RETUNE_EACH_CONFIRMATION_FOLD | FIXED_DECLARED_MODEL
  selection: FIRST_ELIGIBLE_IN_DECLARED_ORDER
  model.per_fold: [{...}, ...]
  tuning: {chosen, chosen_by_fold, candidates, sha256}
  selection_range, confirmation_range
  whetstone_result_sha256, temper_result_sha256, handoff_sha256
  authorises: []
```

The confirmation tuning record, Whetstone run, Temper run and confirmation record are appended to the trial ledger. The confirmation dataset is fixed before the run and is not reused.

## Checks run

```sh
python -m unittest tests.test_lab_v1 tests.test_whetstone_v1
```

Result: **46 tests, OK** (73.929 s). Lab has 35 tests; Whetstone has 11.

```sh
python -m src.research.offline_checks --inventory
python -m src.research.docs_index build
```

Result: reviewed inventory accepted (35 Lab methods, 11 Whetstone methods). The docs index was rebuilt with 283 documents.

```sh
python -m src.research.offline_checks
python -m src.research.public_checks
```

Result: see the latest run recorded at the end of this file. These are the two shared CI suites. A passing local run is not proof that Ubuntu CI passed.

## Demo evidence

Command: `python -m src.research.lab_v1 demo --out <temp>/demo`, then `status`.

```text
plan e9384fac547ed067e16baaf9889ddd8fae472d44d3b7cabd849366bd457736d1
configurations 24
selection_family_trials 18
PBO PASS, group PBO 0.4, experiments EXP-A, EXP-C, EXP-B
EXP-C completed Temper with POSITIVE_BUT_NOT_DEFLATED and is in the PBO group
EXP-A final POSITIVE_NET_PERFORMANCE_AFTER_COSTS, trials 18, eligible true
EXP-B final POSITIVE_NET_PERFORMANCE_AFTER_COSTS, trials 18, eligible true
confirmation CONFIRMED, procedure RETUNE_EACH_CONFIRMATION_FOLD
confirmation selection FIRST_ELIGIBLE_IN_DECLARED_ORDER, experiment EXP-A
status VERIFIED
```

The final trial count is 18 for both candidates. It is the number of complete selection-family configurations, not the count when each candidate ran. The PBO group contains a strategy that failed the deflated after-cost gate, so the group is not built only from positive candidates.

## What the checks establish

- Grouped PBO includes all completed comparable strategies, including failures.
- A candidate cannot use another group's `PASS`. Its own `FAIL` or `NOT_COMPUTED` blocks confirmation.
- The final candidate DSR count is the complete selection-family count and is independent of candidate order.
- Confirmation retunes each confirmation fold, not the first tuned fold. If several candidates are eligible, the first in declared order is confirmed.
- `status` refuses a changed PBO result body, a swapped final evaluation and a changed confirmation range. The new tamper tests exercise all three.
- Whetstone outer evaluation, inner tuning and confirmation folds all apply target-horizon purge. The demo checks the outer horizon field, the inner purge value and the confirmation gaps.
- `status` rechecks the PBO result body and group membership, the final spec/result ownership and trial count, the confirmation candidate and both ranges, per-fold parameters, classifications and handoff hash.
- The campaign PBO screen is not any-pass: one failing candidate group makes it `FAIL`.
- The demo runs three strategies through the complete grouped PBO and confirmation path.

## What the checks do not establish

- No real point-in-time market data was used. All evidence is synthetic.
- The PBO pass is a software test on one synthetic group. It is not evidence of a market edge.
- No real delisting, restatement, split or vendor vintage fixture was tested.
- No independent human reviewed the Scout cards.
- No campaign was re-derived byte for byte from scratch after the fact.
- Ubuntu CI has not run this branch. Only Windows local checks are available here.
- Battle is not linked to the demo candidate. R-18 remains FAIL.
- There is no 100-run index or tier-specific review evidence. R-15 remains FAIL and R-16 remains PARTIAL.

## Dependencies

No new package dependency was added. The path uses the existing Python 3.13 environment, NumPy, SciPy, scikit-learn and statsmodels already required by the repository. No network, provider, credential, order or live-data dependency was added.

## External requirements for the 10-experiment pilot

These are owner or external actions. Code changes cannot satisfy them.

1. A confirmed point-in-time, delisting-inclusive data licence and access grant.
2. Owner approval of the data spend, with a recorded budget.
3. A named owner who approves the plan hash and the ten predeclared hypotheses.
4. Ten predeclared hypotheses and stage specs, each with a review tier.
5. A verified later, disjoint confirmation panel that is fixed before the run.
6. A storage and licence record for the data, with retention terms.
7. No live provider, order or capital authority in this path.

## Readiness effect

R-05 (clean PBO matrix) and R-08 (target-horizon purge) move from FAIL to PASS on synthetic evidence. R-04, R-06, R-07 and R-14 remain PASS. The campaign is not ready for a real 10-experiment claim until the external data requirements above are met. A synthetic pass must not be described as market readiness.

## Reproduction

```sh
python -m src.research.lab_v1 doctor
python -m src.research.lab_v1 demo --out /tmp/lab-demo
python -m src.research.lab_v1 status --out /tmp/lab-demo/run
python -m unittest tests.test_lab_v1 tests.test_whetstone_v1
python -m src.research.offline_checks
python -m src.research.public_checks
```

## Full CI suite results (Windows, current worktree)

| Command | Result |
| --- | --- |
| `python -s -m src.research.offline_checks` | 565 tests, OK (1522.958 s), 0 guard violations, 11 excluded |
| `python -m src.research.public_checks` | 521 tests, OK (1096.633 s) |
| `python -m src.research.opportunity_scout.v004_checks` | 456 tests, OK (1212.061 s) |
| `python -m unittest tests.test_scout_v004_process_assurance tests.test_scout_v004_r3_process_assurance tests.test_scout_exploratory_capture_process_assurance tests.test_scout_automation_admin_process_assurance tests.test_source_retrieval_transport_v1 tests.test_scout_n1_collector_process_assurance` | 51 tests, OK (78.667 s) |
| `python -m unittest tests.test_scout_n1_preflight_process_assurance -v` | 9 tests, OK (104.930 s) |
| `python -m unittest tests.test_offline_checks.GuardTests tests.test_offline_checks.WindowsGuardTests -v` | 8 tests, OK (0.756 s) |
| `python -m unittest tests.test_docs_index` | 6 tests, OK (1.038 s) |

The exact host command `python -m src.research.offline_checks` failed with 18 `ForbiddenOperation` errors because a host user-site package, `glcontext`, has an entry-point file outside the reviewed runtime. The guard is correct to refuse it. `python -s` disables only that host user site; the guard, inventory and tests are unchanged, and the clean run had zero violations. CI on a clean runner does not have that user-site package.

A first process-assurance run overlapped the three earlier suites, which the interrupted runner had left running. It failed one N1 collector monitor-timing check. The same test passed on the untouched baseline and the full process-assurance command passed 51/51 after the duplicate suites were stopped. Ubuntu CI has not run this branch. These are local Windows results only.
