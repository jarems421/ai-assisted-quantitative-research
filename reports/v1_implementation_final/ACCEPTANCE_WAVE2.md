# Acceptance record: second wave (WP-02, WP-03, WP-09, WP-10, WP-13, WP-14, WP-15)

**Tested source state.** The working tree committed as the first commit of this wave on
`development/v1-implementation`. The commit hash is written in the closing section by a
follow-up commit that changes this record only.

**Baseline.** `0e404f4`, audit package unchanged.

**Environment.** Windows, CPython 3.13, Git Bash, `python -s`. Every test used a
temporary directory and a synthetic fixture. No network, provider, credential, real
dataset, human record or capital was touched.

## Commands and results

| Check | Command | Result |
| --- | --- | --- |
| New and changed modules | `python -s -m unittest tests.test_contracts_v003 tests.test_programme_v1 tests.test_adaptive_v1 tests.test_run_anchor_v1 tests.test_status_rederivation_v1 tests.test_provider_registry_v2 tests.test_provider_budget_v2 tests.test_inference_v2 tests.test_whetstone_v1 tests.test_whetstone_v2 tests.test_temper_v1 tests.test_temper_v2` | 146 tests, OK, 72.9 s |
| Lab and operational | `python -s -m unittest tests.test_lab_v1 tests.test_operational_integration_v1` | 51 tests, OK, 152.0 s |
| Conductor and Battle regression | `python -s -m unittest tests.test_lab_v1 tests.test_operational_integration_v1 tests.test_campaign_continuity_v1 tests.test_research_lifecycle_v1 tests.test_battle_lab_bridge tests.test_adaptive_v1` | 87 tests, OK, 434.4 s |
| Inventory | `src.research.offline_checks.inventory()` | 146 reviewed entries; the seven new modules match their declared tests |

The fast set is the final run after the independent audit corrections below. The earlier
wave-2 run was 110 tests; the corrections added nine tests and refreshed three inventory
entries.

## What each work package demonstrates

### WP-02 run anchor — `tests/test_run_anchor_v1.py`, 20 tests

- A sorted manifest covers every file under the run root, in both directions.
- A changed result, an extra file, a casefold collision and a changed anchor root are
  detected.
- A self-consistent hash chain without a key is `UNANCHORED`, never `VERIFIED`.
- A wrong key, a missing trust file, a key or anchor inside the run root, and a replay
  against another plan or run are refused.
- A trust file changed under the same key is refused when the caller pins its hash, and
  an owner pin is enforced.
- HMAC-SHA256 with an owner key and trust file outside the tree. It proves key possession,
  not human identity.

### WP-03 status re-derivation — `tests/test_status_rederivation_v1.py`, 11 tests

- A real synthetic demo campaign is clean.
- A mutated classification, candidate flag, result body, ledger row (with a recomputed
  valid chain), confirmation handoff binding and PBO membership are each refused with a
  specific code.
- Each of the four operational budget counters (`stage_runs`, `final_evaluations`,
  `cost_stress_runs`, `model_fits`) is checked against the ledger, the candidate artifact
  or the reservation. Setting any one to zero is refused.
- `status` recomputes the summary from the artifacts; it does not compare counts only.

### WP-09 provider registry V002 — 12 tests

- ProviderSet with explicit role routing, model identity, reasoning settings and
  structured outputs.
- A credential is named by its environment variable; no value is stored.
- Every model entry carries a source URL, access date and verification state. The Gemini 4
  Carbon price is `UNVERIFIED_CONFLICT`, and a production route for it is refused.
- Fixture and replay transports only.

### WP-10 provider budget and concurrency — 14 tests

- A cross-process hash-chained ledger with an OS file lock.
- A second ledger object cannot reset spend; a retry needs its own reservation; the
  worst-case reservation is never released.
- A request with a model, role or destination other than the authorised one is refused.
- Token and reasoning-token accounting; replay identity is strict.
- A settlement above the reservation, or an output above the reserved maximum, is
  refused. A declared ledger path cannot be swapped for a second file.

### WP-13 inference V002 — 9 tests

- EWC with ν = max(⌊0.4 T^(2/3)⌋, overlap), a 36-period floor, a persistence gate on the
  one-sided 95% upper bound at 0.80, and an exact-t 80% MDE.
- Measured size at 4,000 draws: 4.7–6.0% for iid, AR(1) 0.3/0.6, MA(4) and heavy tails at
  T=60/250/1000. AR(1) 0.9 has raw size 10.9–24.5% and the gate refuses 97.1–100%.
- Power at IC 0.05 is 0.723 at T=250 and 0.230 at T=60; MDE is 0.0537 and 0.1566.
- The module refuses below the floor and outside the declared domain.

### WP-14 Whetstone V002 — 13 tests

- Per-row decision clock; realised-target purge on the actual timestamp; explicit target
  horizon; model and portfolio horizon alignment.
- Train-only scaling and nested tuning that never reads the outer test.
- Seven baselines including train mean and persistence; a constant prediction cannot show
  a spread.
- A row available after its decision clock, a horizon mismatch and a zero or negative
  skill floor are refused.
- V001 specs and their frozen results are untouched.

### WP-15 Temper V002 — 13 tests

- Signal lag, execution timing and the same-close cap; lag one reverses a bounce.
- Terminal return flows through the portfolio; a missing terminal return is refused.
- `TOTAL_RETURN` requires the adjusted column; split-only prices are not total returns.
- Per-side cost basis charges twice the combined basis; derived 2× stress equals a real
  rerun to 1e-12; break-even zeroes the net return.
- Returns and costs match an independent dollar-accounting reference; the drawdown starts
  from 1.0.

## Independent audit corrections

A separate auditor reviewed this wave after its first commit and reproduced three
failures. All three are corrected, with tests:

| Failure | Correction | Test |
| --- | --- | --- |
| `status` trusted four of the six budget counters; setting them to zero still returned `VERIFIED` | `stage_runs`, `final_evaluations` and `cost_stress_runs` are re-derived from the ledger and artifacts; `model_fits` must equal the reservation and carry the `RESERVED_UPPER_BOUND` label | four `BUDGET_ACCOUNTING_CHANGED` tests |
| A second spend ledger at a new path authorised a second call against a ceiling of one | A routing may declare one `ledger_path`; `ProviderSet` refuses any other file | `test_a_declared_ledger_path_cannot_be_swapped` |
| A settlement could exceed its reservation and the programme ceiling | `settle` refuses actual spend above the batch reservation and output above the reserved maximum | `test_a_settlement_cannot_exceed_the_reservation`, `test_settlement_output_above_the_ceiling_is_refused` |

Two further corrections: `verify_anchor` accepts a trust-file hash pin and an owner pin;
Temper reports cash held after a terminal exit instead of only lowering gross exposure.

## Limitations of this wave

1. The run anchor is not sealed by the conductor, and `status` does not report its verdict.
   The module is a library until that integration lands.
2. Provider V002 is not the path Scout or Jev uses. `LiveTransport` is unexercised. The
   ledger path is optional in a fixture routing; WP-12 must make it mandatory for a
   production activation.
3. Inference V002, Whetstone V002 and Temper V002 are not campaign defaults. WP-17 must
   consume them. Whetstone V002 still classifies with the V001 HAC/block p-values; the EWC
   test is not wired into it.
4. The campaign still builds V001 Whetstone specs and Temper V001 defaults. A campaign
   that uses a V002 Whetstone spec or the new Temper fields is not yet exercised
   end-to-end.
5. The evaluation, error-control, discovery and Level A designs are specified only.
6. The 10- and 100-experiment interruption cases are still not run.
7. No guarded full suite, remote CI or clean-checkout reproduction ran across the tree.
8. No readiness criterion is upgraded.

## Files changed

New production modules:

- `src/research/lab_v1/anchor.py`
- `src/research/lab_v1/inference_v2.py`
- `src/research/intelligence_v1/provider_registry_v2.py`
- `src/research/intelligence_v1/provider_budget_v2.py`
- `src/research/whetstone_v1/engine_v2.py`

Changed production modules:

- `src/research/lab_v1/campaign.py` (status re-derivation)
- `src/research/lab_v1/contracts_v003.py` (anchor schemas)
- `src/research/temper_v1/contract.py`, `engine.py`, `runner.py`
- `src/research/whetstone_v1/__init__.py`, `contract.py`, `runner.py`

Tests and inventory:

- `tests/test_run_anchor_v1.py`
- `tests/test_status_rederivation_v1.py`
- `tests/test_provider_registry_v2.py`
- `tests/test_provider_budget_v2.py`
- `tests/test_inference_v2.py`
- `tests/test_whetstone_v2.py`
- `tests/test_temper_v2.py`
- `tests/test_contracts_v003.py` (anchor scan)
- `tests/offline_inventory.json` (seven entries)

Records:

- `reports/v1_implementation_final/WP02_RUN_ANCHOR.md`
- `reports/v1_implementation_final/WP03_STATUS_REDERIVATION.md`
- `reports/v1_implementation_final/WP09_WP10_PROVIDERS.md`
- `reports/v1_implementation_final/WP13_INFERENCE_V2.md`
- `reports/v1_implementation_final/WP14_WHETSTONE_V2.md`
- `reports/v1_implementation_final/WP15_TEMPER_V2.md`
- `reports/v1_implementation_final/MASTER_IMPLEMENTATION_REGISTER.md`
- `reports/v1_implementation_final/PROGRAMME_STATE.md`
- `reports/v1_implementation_final/ACCEPTANCE_WAVE2.md`
- `AGENTS.md`

## Claim boundary

A passing synthetic test proves that software behaviour is present. It is not evidence
that a method works on markets. Every output keeps `authorises: []`.

## Source commit

The tested production and test source is commit `d6704f1`
(`d6704f1809fa91079a1634ea30affd6066baf886`), which includes the independent audit
corrections. This line was added in the follow-up commit, which changes only this file
and `PROGRAMME_STATE.md`; the production source is unchanged. Verify with:

```bash
git log --oneline 0e404f4..development/v1-implementation
```
