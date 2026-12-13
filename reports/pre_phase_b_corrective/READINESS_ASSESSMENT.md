# Pre-Phase B readiness assessment

Date: 13 December 2026. Basis: the corrective commit in this directory. Audit
source: `ec33ce8`. Audit package: `e762a07`. The audit's evidence is unchanged.

This is the Step 12 exit report. It separates software verification from
scientific readiness. Passing tests do not authorise market research.

## 1. What was completed

| Step | Status | Evidence |
|---|---|---|
| 00 Reproduce and bound | COMPLETE | `PROGRESS_LOG.md`; baseline audit script; scope decision |
| 01 Scientific states end to end | COMPLETE for the recorded vocabulary | One status vocabulary through ledger, contract, programme, status and memory; round-trip tests |
| 02 Truth before gates | COMPLETE for the harness design | Six controls, truth matrix, per-assignment record, dry-run and job gate; no main calibration |
| 03 Clocks, folds, capacity | COMPLETE for the exposed geometry | Paired EWC floor 36; 23/24/35/36 and 78/26 tests |
| 04 Fitting and comparator | COMPLETE for the repaired paths | `per_fold` used verbatim; ambiguity refused; selection-only vector cannot enter confirmation; V003 rerun refused by name; `FIXED` comparator; default preserved |
| 05 Statistical claim scope | PARTIAL | Block p resolution; AR(2) failure locked; EWC restricted; margin test absent |
| 06 Future-conditioned data | DEFERRED | Required before real or confirmatory data; synthetic study disclaims it |
| 07 Shares, trading, wealth | DEFERRED | No economic or executable-return claim |
| 08 Selection diagnostics | DEFERRED | No PBO, DSR or nomination claim |
| 09 Independent exposure/recovery | PARTIAL | Large-panel overlap fails closed; single-writer atomicity open |
| 10 Integrate repaired route | DEFERRED | Depends on 06–09; not claimed |
| 11 Freeze comparison proposal | COMPLETE | `PHASE_B_PROPOSAL_V001.md` |
| 12 Release verification | See section 6 | Local checks and exact-SHA CI status recorded there |

Deferred does not mean passed. It means the affected claim is excluded and an
enforceable restriction is stated.

## 2. Exit table

| Evidence required | Decision for this proposal |
|---|---|
| Common states, truth, denominator and reproducible inputs | **PASS for the isolated synthetic scope.** One claim vocabulary round-trips through evidence and Jev; six truth-labelled controls; every assignment has one record with per-experiment entries; a fatal exception stays in the denominator. |
| Relevant date, sample, estimator, comparator, accounting and exposure properties | **PARTIAL.** Feasibility geometry, paired floor, per-fold receipt and comparator policy are repaired. Real-date, executable-return, accounting and exact exposure properties are not. They block reduced, full and real studies. |
| Reduced/full fidelity for any surrogate claim | **EXCLUDED.** No surrogate claim is made. Step 10 is not built. |
| Valid method domains and known failure worlds | **PASS for identification, not certification.** AR(2) 0.85 is a known invalid world; EWC is diagnostic under unvalidated dependence. No formal EWC claim is permitted. |
| Frozen alternatives, precision, runtime, independent challenge and stop criteria | **PASS as a proposal.** `PHASE_B_PROPOSAL_V002.md` freezes R0/C1/L1, the method and stage layers, partition rule, counts, decision bands, challenge seed hash and stop rules, and names `tools/calibrate_isolated.py`. No execution is authorised; full-tranche runtime is not yet measured. |
| Exact source, clean diff, guarded checks and both hosted workflows | **PASS.** Section 6 records commit `d9393d5` and the checks actually observed on it. A different SHA's green CI is not used. |

## 3. Study readiness

| Study | Verdict | Why |
|---|---|---|
| Status/refusal round-trip on synthetic fixtures | **READY** | Writer, validator, programme, status and memory agree; unknown labels refuse. |
| Per-fold parameter and comparator audit | **READY** | Declared vector is honoured; ambiguity and undeclared comparator refuse. |
| Confirmation geometry at 1 day | **READY as a design** | 250-day panel supplies 78 test days and 78 EWC periods; at least 36 paired dates. |
| Confirmation geometry at 2 days | **THIN SENSITIVITY** | 39 periods against the 36 floor; any missingness removes the margin. |
| Confirmation geometry at 3, 5, 20, 40 days on 250 dates | **BLOCKED** | 26, 16, 4 and 2 paired periods. Refused before execution. |
| Isolated EWC size/power calibration | **CONDITIONALLY DEFENSIBLE** | `tools/calibrate_isolated.py` executes the V002 layers with truth-labelled worlds, and the engineering smoke reconciled one stage assignment across three arms. EWC formal use remains restricted and the first tranche needs owner approval. |
| Reduced or full comparative campaign | **BLOCKED** | W3/W4 and step 10 are open. |
| Real historical study | **EXTERNALLY BLOCKED** | No licensed, representative, dated source denominator or PIT identity. |
| Economic, forward or learning claim | **BLOCKED** | No executable target, no future outcomes, no Battle mapping. |

## 4. The six Phase A checkpoint questions

1. **V005 MDE rule.** Implemented and tested: point estimate, interval support,
   evidence against the declared magnitude and uncertain magnitude are separate;
   prospective power is separate; a small effect is not called underpowered.
   Owner approval of the policy is still absent. This pass did not approve it.
2. **Predictive-only restriction.** Preserved. No executable target exists, so
   no economic-value claim is permitted.
3. **One-day pilot, two-day sensitivity.** One day remains provisional and is
   structurally feasible on 250 dates. Two days has 39 paired periods, a thin
   margin. Three days and longer are refused. No real execution occurred.
4. **Acceptance criteria and staged allocation.** The proposal is inside the
   stated ceilings but requests only 40,000 isolated replications, zero reduced
   and zero full campaigns. The ceilings remain planning values, not approval.
5. **PBO investigation.** Not run. Production PBO policy is unchanged. W4
   findings 25, 26, 28 and 32 remain open.
6. **Data route.** No route is certified. Real-data work stays externally
   blocked; Loughborough, WRDS, CRSP and Compustat still need owner action.

## 5. What this pass does not establish

- It does not establish that EWC is calibrated. The AR(2) world still rejects
  28.4% at a nominal 5% in the deterministic test.
- It does not establish that the comparator policy improves decisions.
- It does not establish population, label, accounting, exposure or PBO validity.
- It does not execute the proposal or spend calibration compute.
- It does not change a production threshold, the PBO gate or the predictive-only
  restriction.
- It does not turn any synthetic fixture into market evidence.

## 6. Verification record

Focused checks and their exact outcomes are recorded here after execution.
The full release path is:

```text
python -m unittest tests.test_claim_grade_v1 tests.test_feasibility_v1 \
  tests.test_inference_v2 tests.test_whetstone_v2 -v
python -m unittest tests.test_features_population_v1 tests.test_pit_provenance_v2 \
  tests.test_temper_v2 tests.test_programme_v1 tests.test_selection_v3 -v
python -m unittest tests.test_status_rederivation_v1 \
  tests.test_integration_acceptance_v1 tests.test_lab_v1 -v
python -m src.research.offline_checks --inventory
python -m unittest tests.test_offline_checks.GuardTests -v
python tools/guarded_shards.py --jobs 4
python -m src.research.public_checks
git diff --check
```

Review-follow-up commit `d9393d5` passed both hosted workflows:

| Check | Result |
|---|---|
| Offline verification, [run 49139983671](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49139983671) | ubuntu-latest success; windows-latest success |
| Public synthetic checks, [run 49139983569](https://github.com/jarems421/ai-assisted-quantitative-research/actions/runs/49139983569) | success |
| F2 focused suite | 53 tests, OK |
| F3 and integration acceptance | 66 tests, OK |
| F1 runner and worlds | 16 + 7 tests, OK; programme regression 24 tests, OK |
| Inventory | 178 reviewed modules |
| Engineering stage dispatch | 20 P1 assignments, 60 rows, 0 fatal, exact reconciliation |
| `git diff --check` | clean |

The earlier `13045cc` passed its own workflows; `75435e9` passed public checks.
The fixup commit closes the follow-up audit gaps, including the exact-panel
identity path, the study-key throughput gate, the engineering cap and the
method report shape. No check was skipped or weakened, and no CI result from a
different SHA is used as a substitute.

## 7. Recommendation

Approve, or reject, one bounded study: the isolated synthetic calibration in
`PHASE_B_PROPOSAL_V002.md`, 29,200 method assignments and 18,600 stage
assignments, zero reduced and zero full campaigns. Make the first 1,000
assignments a throughput and reconciliation gate. Do not approve reduced, full,
real or forward work in the same decision.

If that study is approved, its result can support or restrict a method inside a
declared synthetic domain. It cannot support a market, economic, causal or
investment claim. A later reduced campaign needs Steps 06–10 and a new proposal.
