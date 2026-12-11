# S10 — Battle and prospective validation

**Audited commit:** `a9422d0b6e55dfe3fcd302d94da828923a8c18e1` (merge of PR #50). **Date:** 2026-12-10. **Mode:** read-only audit; no production change, provider call, credential, data acquisition or live observation. Every diagnostic ran against synthetic fixtures in a scratch directory. The official readiness record marks R-18 PASS; this report challenges that label.

## 0. Summary

Battle V002 is real engineering. A confirmed Lab configuration is frozen as a typed strategy state, a declared forecast family is scored with proper rules, a forward paper account is valued on a panel that starts after `as_of`, one outcome is recorded per forecast, a pre-declared group-sequential design is applied, and an execution boundary is exported that grants nothing. The quantile CRPS is correct: I checked it against independent quadrature to 1e-16. The state, paper and monitoring bindings and the export re-derivation are genuine controls.

The prospective *evidence* path is not yet trustworthy. Five defects matter most. **F01 (CRITICAL):** the Lab→Battle bridge checks a stage result's self-declared `result_sha256` field, never re-derives the body, and never calls the campaign verifier; a tampered result with an unchanged field becomes a frozen strategy and `battle-strategy-verify` reproduces it. **F02 (HIGH):** the ledger's `append` reads the tail and computes `seq`/`previous` before it takes the lock; two writers produced two `seq: 0` entries and the ledger then refused to load (`ENTRY_CHAIN`). **F03 (HIGH):** the forecast-family key omits the strategy state, so two strategies can join one family and `score` without `--strategy` reports a cross-strategy `best_minus_mean` (measured −2.485). **F06 (HIGH):** a review-only revision (alpha 0.05 → 0.20) is accepted after `STOP_ACCRUAL` and a new forecast is accepted on the revised state. **F05 (HIGH):** the Jev record labels a state `CONFIRMED` from the mere presence of a 64-hex hash; a hand-written retrospective state with a fake hash produced `CONFIRMED`.

R-18 should be **PARTIAL**, not PASS. The chain exists and a synthetic lifecycle runs; the provenance, atomicity, family identity and stop policy are not sound, and no real forward observation exists. The single most important change is **F01**: re-derive every stage result body and require a verified campaign status before any state is frozen.

## 1. Purpose, current implementation, consumers

Battle answers a different question from Crucible, Whetstone and Temper. Those stages describe a declared historical design; Battle records a forward commitment and the later observation. Its purpose is to test whether a confirmed configuration persists on genuinely new information, and to retain an adverse result. It must never become an execution system.

The implementation is in `src/research/battle_v1/`:

| Module | Function | Control that matters |
|---|---|---|
| `contract.py` | Strict schemas for strategy state, forecasts, observations and panel metadata | Unknown fields, unresolved values, weights that disagree with the portfolio rule, a live state frozen after `as_of`, and a live forecast outside the two-day clock are refused |
| `ledger.py` | Append-only, hash-chained forward ledger (`BATTLE_FORWARD_LEDGER_V001`) | Typed record payloads; one observation per forecast; V001 replay unchanged; a crash lock is never removed |
| `forecast.py` | Proper scoring: CRPS (normal closed form and exact quantile integral), pinball, Brier, PIT, KS, rank IC | Scores grouped by fixture, subject, horizon, representation and quantile grid; missing outcomes listed; family completeness |
| `monitoring.py` | Pre-declared Lan-DeMets spending and group-sequential boundaries; frozen expectation | Alert-only reading; dependence diagnostics; state binding |
| `paper.py` | Forward paper account on a panel strictly after `as_of` | Refuses a missing held price, an unadjusted panel, a retrain boundary, an unsupported execution pair and an ADV breach |
| `feedback.py` | Classification, Armoury entry, Jev discrepancy packet and Scout lesson | Coverage beside every count; pending and missing are visible; no mechanism falsification |
| `export.py` | `BATTLE_EXECUTION_SPEC_V001` | Fixed `execution_permitted: false`; re-derives the scoreboard and refuses different bytes |
| `lab_v1/battle_bridge.py` | Confirmed campaign → `BATTLE_STRATEGY_STATE_V001` + bindings | Every field read from a Lab artifact or a declared review file |
| `lab_v1/battle_lifecycle.py` | Build, verify, freeze, declare two forecasts, paper, observe, score, monitor, feedback, export | Output directory is create-once; no campaign rewrite |

Consumers are the `battle_v1` CLI, `lab_v1 battle-strategy|battle-strategy-verify|battle-lifecycle|battle-demo`, the Armoury memory, the Jev record, and an external consumer of the export. No consumer receives authority: `authorises` is always empty and `execution_permitted` is always false.

The scope of this audit is the Battle side and the bridge. The correctness of the Lab confirmation itself is S09's scope; this report treats it as an input and checks what Battle does with it.

## 2. Prior research and its implementation

| Prior item | Recommendation | Implemented? | Faithful? | Challenge |
|---|---|---|---|---|
| REC-PORT-8 (`04_portfolio_orchestration.md`) | Freeze the strategy state, not one number; score per subject and horizon; pre-register the forecast set and a kill rule | Yes: V002 strategy state, typed forecasts, families, monitoring | Mostly | The state is richer, but its provenance is not verified (F01, F05); the kill rule is state-local and resettable by a revision (F06) |
| Prior Battle review (`04_portfolio_orchestration.md` §2.6) | The V001 forecast object is too thin; `status` pools different subjects; many forecasts for one subject can be selected | V002 adds typed forecasts, families and grouping | Partial | `status` still pools scalar forecasts across subjects, horizons and strategies; many small families remain and no programme count exists |
| `COMPLETION_V001` §1 | Exact quantile CRPS; one grid per quantile family; paper/monitoring/scoreboard bindings; pending export; synthetic/live separation | Yes | Yes for CRPS, grid, bindings and pending | The grid control is faithful; the family identity still ignores the strategy (F03), and the lifecycle declares singleton families (F04) |
| `COMPLETION_V001` §1 | "Cross-strategy contamination FIXED" | Paper and monitoring paths fixed | Partial | A family can still mix two strategy states (F03); the completion record does not mention this path |
| `COMPLETION_V001` §5 | `confirmation_result_sha256` binds the whole confirmation and both stage result hashes | Record-level binding exists | Partial | The bridge trusts the result's self-declared hash and does not re-derive it (F01) |
| `COMPLETION_V001` §8, B-22 | Effective independent trial count is open; `family_size` is a declared count | Open | Yes, open | A per-strategy alpha is not a programme alpha; many families are not counted in any adjustment |
| `COMPLETION_V001` §3 / `docs/battle_v002.md` §12 | AR(1) φ=0.6 crosses the nominal 5% boundary at 23.2% | Measured and documented | The qualitative result is solid | The exact 23.2% is design-dependent; my four-look design gives 24.7–26.4%, and the test accepts 0.09–0.30 (F09) |
| `COMPLETION_V001` §8, B-25 | A real confirmation source is external | Open | Yes | R-18 cannot be PASS on synthetic evidence alone |

The prior review's most important insight still stands: a clean ledger for a weak forecast object is not prospective evidence. V002 fixed the weak object. It did not make the bridge's provenance or the ledger's concurrency sound.

## 3. Independent research

### 3.1 Group-sequential monitoring under dependence

The implemented design follows Lan–DeMets alpha spending (Lan & DeMets, *Biometrika* 70(3), 1983, 659–663, DOI 10.1093/biomet/70.3.659). The cumulative spend is `α*(t) = α t^ρ` with `ρ = 3` for an O'Brien–Fleming-like boundary and `ρ = 1` for a Pocock-like boundary. The critical values come from the joint normal law of the standardised statistics with `corr(Z_i, Z_j) = sqrt(t_i / t_j)`. This is the standard independent-increments construction (O'Brien & Fleming, *Biometrics* 35(3), 1979, 549–556; Pocock, *Biometrika* 64(2), 1977, 191–199; Jennison & Turnbull, *Group Sequential Methods with Applications to Clinical Trials*, Chapman & Hall/CRC, 2000).

For an AR(1) series with autocorrelation φ, the variance of the sample mean is inflated by approximately `(1 + φ)/(1 − φ)` for large `n`. At φ = 0.6 the factor is 4, so the standard deviation of the mean is twice the iid value. A one-sided 5% fixed-sample boundary at 1.645 therefore behaves like a 0.82 boundary on the standardised scale, and the crossing probability is about 20.6% before the multiplicity of the looks. Earlier looks raise the any-look rate. This is why the documented 23.2% is plausible.

I measured the size against the real `monitoring.plan` and the real statistic, with 20,000 paths, four equal looks, `alpha = 0.05`, O'Brien–Fleming, seed 20261210:

| Process | T | Any-look size (MC SE) | Final-look size |
|---|---:|---:|---:|
| φ = 0.0 | 60 | 0.0531 (0.0016) | 0.0469 |
| φ = 0.0 | 250 | 0.0496 (0.0015) | 0.0444 |
| φ = 0.3 | 60 | 0.1262 (0.0023) | 0.1053 |
| φ = 0.3 | 250 | 0.1283 (0.0024) | 0.1051 |
| φ = 0.6 | 60 | **0.2474 (0.0031)** | 0.1915 |
| φ = 0.6 | 250 | **0.2635 (0.0031)** | 0.1965 |
| φ = 0.9 | 60 | 0.4139 (0.0035) | 0.3295 |
| φ = 0.9 | 250 | 0.4843 (0.0035) | 0.3422 |

The qualitative conclusion in the documentation is correct: under φ = 0.6 the nominal 5% boundary is not the error rate, and at φ = 0.9 it is worse. The exact 23.2% is not reproduced by the obvious four-look design; it is design-specific. The report should state the design, the seed, the number of paths and a Monte Carlo interval. A test that asserts only `0.09 < rate < 0.30` cannot distinguish a 10% regression from the documented 23.2%.

The alternatives deserve a clear disposition:

- **Non-overlapping horizon returns.** One observation per horizon removes the overlapping-target dependence, but the sample is small and the sequential design has few looks. This is the cleanest descriptive option for a 1–20 day horizon. It should be offered, not forced.
- **Long-run variance with a simulation-calibrated boundary.** A pre-declared dependence model (for example AR(1)) and a long-run variance can produce a calibrated fixed-sample test, but the group-sequential boundary needs the joint law of the partial sums under that model. The boundary must be calibrated by simulation for the declared design, and the calibration record must be stored.
- **Self-normalised CUSUM.** Shao & Zhang (*JASA* 105(491), 2010, 1228–1240) provide a self-normalised change-point test; it is attractive because it avoids estimating the variance, but its null distribution and boundary are not the Lan–DeMets boundary and must not be relabelled as one.
- **Chu–Stinchcombe–White (1996).** *Econometrica* 64(5), 1045–1065, monitors structural change with a boundary that grows with the look; it requires a stable historical model and a functional central limit argument. It is a different design, not an adjustment to this one.
- **Confidence sequences / e-processes.** Howard, Ramdas, McAuliffe & Sekhon (*Annals of Statistics* 49(2), 2021, 1055–1080, DOI 10.1214/20-AOS1991) give time-uniform, nonparametric, nonasymptotic sequences. They require a valid supermartingale or a bounded/sub-Gaussian assumption. Daily returns are unbounded, and the conditional mean and variance are not known. A confidence sequence is not free calibration; its assumptions must be declared and tested.
- **Descriptive monitoring.** If no dependence model is declared, the honest V1 is what the code already says: a crossing is a review trigger, never a significance test. The dependence diagnostics (lag-1, Ljung–Box, realised/declared sd) are the right descriptive companions.

The current implementation chooses the last option in words but exposes a `decision` string that a reader may treat as a test result. The design should carry a `monitoring_mode: DESCRIPTIVE|CALIBRATED` field. `CALIBRATED` must require a declared dependence model, a stored simulation calibration, and a minimum number of non-overlapping observations. No crossing should ever be described as significant.

### 3.2 Proper scoring, calibration and forecast comparison

The proper rules are correct. CRPS is `CRPS(F, y) = ∫ (F(x) − 1{x ≥ y})² dx`; the quantile identity is `CRPS = 2 ∫₀¹ ρ_τ(y − Q(τ)) dτ`, where `ρ_τ(u) = u τ` for `u ≥ 0` and `u(τ − 1)` otherwise. The implementation integrates the piecewise-linear quantile function exactly, with flat tails. I checked four cases against `scipy.integrate.quad` with the same piecewise-linear `Q`: the absolute differences were 0 to 2.2e-16. The normal closed form matched the published value 0.2336949773 at the median. The earlier equal-weighted sample formula was wrong for unequal grids; the replacement is right. This is an important strength to preserve.

Pinball, Brier, PIT, KS and rank IC are implemented as descriptive statistics. Two limits matter. First, the PIT of a quantile forecast is interpolated between the declared levels and clamped outside them; a discrete predictive distribution does not produce a exactly uniform PIT, so the KS p-value is a diagnostic, not a pass mark. The code says this. Second, the scoreboard contains no paired forecast-comparison test. A claim that arm A is better than arm B needs a pre-declared Diebold–Mariano or Giacomini–White test with a minimum sample and a multiplicity rule (Diebold & Mariano, *JBES* 13(3), 1995, 253–263; Giacomini & White, *Econometrica* 74(6), 2006, 1545–1578). The current board is a report, not a test. That is acceptable if no comparative claim is made; it is not acceptable to read a smaller CRPS as a significant improvement.

The family `best_minus_mean` gap is a selection diagnostic. It is not a significance test, and a family with one member has a gap of zero. It must be reported beside the family size; the code does.

### 3.3 Paper accounting

Three accounting conventions need to be explicit.

**Maximum drawdown.** The standard definition uses the initial net asset value: `MDD = min_t (NAV_t / max_{0≤s≤t} NAV_s − 1)` with `NAV_0 = 1`. The code's `_drawdown` starts from the first daily return, so a loss on the first day is invisible. `P._drawdown([0.95, 0.95, 0.96])` returns 0.0; the true drawdown is −5%. The strategy and benchmark curves have the same defect. This is a small fix with a large reporting consequence: a first-day loss is exactly the kind of adverse result the forward account exists to retain.

**Cost basis.** The engine computes `initial_turnover = 0.5 Σ|w|` and charges `initial_turnover × (commission_bps + slippage_bps) / 10000`. For a long-only book with gross 1.0 and a 10 bp commission, the first net return is −0.0005. If `commission_bps` is a per-side commission (the usual reading), the correct charge for buying 1.0 is −0.0010. The test `test_drifted_weights_and_rebalance_costs_are_accounted` asserts −0.001 when commission and slippage are 10 bp each, which shows that the intended convention is a **round-trip** rate: 20 bp round-trip × 0.5 one-way turnover = 10 bp. The code is arithmetically consistent with that convention, but the convention is not declared in the strategy state, the result or the documentation. A user who reads the fields as per-side costs is off by a factor of two in every result. Temper has the same undeclared convention (S08-F03); the two must use one declared `cost_basis`.

**Benchmark.** The paper benchmark is the equal-weight mean of the declared universe, with no cost. For a long-only book this is a defensible descriptive reference. For a dollar-neutral book it is a long-only market return, so the information ratio and total excess return mix beta with skill. A side-aware reference (zero for a dollar-neutral book, gross × universe for a long-only book) and a descriptive beta regression would separate the two. This is a research report, not a gate; it should never change a classification. The paper's constant costs, no fill model, no borrow availability and no capacity beyond the optional ADV check are documented limits; they must stay explicit.

**Delisting and corporate actions.** The paper refuses an unadjusted panel and refuses a held entity with no price. That is honest: it does not fill, interpolate or drop. It also means a held delisting aborts the run rather than using a terminal return. A real delisting return is a data-vendor assumption (Shumway, *Journal of Finance* 52(1), 1997, 327–340); the V1 position should be an explicit refusal with a `TERMINAL_RETURN` extension in a later version, not a silent fill.

### 3.4 Integrity: hashes, locks and revisions

A SHA-256 hash chain proves that a file has not changed *since the writer wrote it*, not that the writer was authorised or that the content is true. Any process that can write the file can recompute the chain. The repository's own S13 finding covers the general case: unkeyed hashes are integrity checks against accident, not authentication. In Battle the consequence is specific: `battle_bridge.build` compares `temper_result["result_sha256"]` with `confirmation["temper_result_sha256"]` and never recomputes the result body. Temper does define the body hash (`src/research/temper_v1/contract.py:157-159`: `digest({k: v for k, v in result.items() if k not in {"result_sha256", "derived_at_utc"}}) == result["result_sha256"]`). The bridge could call that check. It does not. A forged body with the old field passes, and the bridge reads the forged `holdings` and `daily_returns` into the state.

The lock defect is a time-of-check/time-of-use race. `Ledger.append` calls `load`, validates the record, computes `seq = len(rows)` and `previous = rows[-1]["hash"]` or zeros, and only then creates the lock with `O_CREAT | O_EXCL`. Two writers can both read the same tail, both pass the family and duplicate checks, and both write. I reproduced exactly that: two threads froze the same forecast, and the resulting file had two entries with `"seq": 0`, `"previous": "000…"` and the same `FORECAST` payload. The next `load` refused `ENTRY_CHAIN`. The failure is fail-closed (good) but the ledger is destroyed and the run cannot be recovered by the software. The same path serves `freeze`, `observe`, `record_paper` and `record_monitoring`; the duplicate-observation and family-size checks have the same race. The fix is to take an exclusive OS-level lock before the read and hold it through the write, or to have one writer process. A lock file created after the sequence is computed is not a lock on the sequence.

A revision is a new `strategy_state_hash`, and the stop rule is stored against the hash. I confirmed the consequence: after a `STOP_ACCRUAL` at look 10, a forecast on the stopped state was refused (`STRATEGY_STOPPED_FOR_ACCRUAL`); a revision that changed only `review.alpha` from 0.05 to 0.20 was accepted with a reason, and a new forecast on the revised state was accepted. The old record remains, so the history is visible, but a reader who follows the latest state sees accrual resume after a stop. The revision path needs a policy: a review-only change after any monitoring decision is refused; a substantive change after a stop requires a new declared question and a programme record; the new state carries the prior decision and assessment hash.

**Backdating.** A `LIVE` forecast frozen in 2020 is refused by the two-day clock and the on-`as_of` rule. A `RETROSPECTIVE` forecast with a 2020 `as_of` is accepted by design, and can be observed in the same session with a 2020 `observed_at`; the export's `freeze_lag_days` is the only warning. The label `RETROSPECTIVE_UNVERIFIED` is present in the export and the feedback, so the evidence is not silently live. Still, a forecast or observation should carry a `freeze_lag_days` field, and a scoreboard used in a prospective claim should refuse a retrospective member unless the claim itself is labelled retrospective. The current behaviour is a documented reconstruction path, not a live-evidence path; it must not be counted with a live result.

**Stage provenance.** The bridge also sets `lag_days: 1` on every feature (`battle_bridge.py:244`) without reading a declared lag. The feature list is part of the state hash, so a 5-day feature is frozen as a 1-day feature. This is a provenance error in the exact configuration the forward test claims to evaluate. The bridge should read the Whetstone feature lag, or record `null` and say the lag is undeclared. This is outside the ten numbered findings only to keep the digest at ten; it belongs in WP01.

### 3.5 Multiplicity across families and strategies

The family cap stops growth *inside* one declared family. It does not count the number of families, strategies or campaigns. `status` lists families, and the export lists them, but no level of the system applies a programme-level error control to the collection of prospective claims. A per-strategy alpha of 0.05 is not a programme alpha when a researcher opens many small families. Harvey, Liu & Zhu (*Review of Financial Studies* 29(1), 2016, 5–68, DOI 10.1093/rfs/hhv059) make the same point for the historical factor zoo: the hurdle must reflect the search, not one test. The right V1 position is descriptive: report the number of families and strategies, state that no programme-level error rate is claimed, and treat `PROSPECTIVE_ALIGNED` as a review trigger. A programme registry is a cross-component requirement (S09/S13), not a Battle-local fix; Battle should expose the counts that the registry needs.

## 4. Findings

### S10-F01 — Confirmed-campaign bridge trusts self-declared stage hashes

**Severity** CRITICAL · **Confidence** CONFIRMED · **Priority** P0 · **Component** Lab→Battle bridge · **Effort** M · **Disposition** REPLACE

**Locations.** `src/research/lab_v1/battle_bridge.py:177` (`temper_result.get("result_sha256") == confirmation.get("temper_result_sha256")`), `:187` (handoff hash), `:190` (`holdings` read from the result), `:372` (`verify`); `src/research/lab_v1/battle_lifecycle.py:135` (calls `BRIDGE.verify` only); `src/research/temper_v1/contract.py:157-159` (the body-hash check that the bridge does not use).

**Current behaviour.** `build` reads the Temper and Whetstone result files, checks each result's own `result_sha256` field against the confirmation's declared hash, then reads `holdings` and `daily_returns` from those files. It never recomputes the canonical hash of the result body and never calls `lab_v1.campaign.status`. `verify` rebuilds the state from the same artifacts and bindings and compares bytes. A result body edited after the campaign, with its `result_sha256` field left unchanged, passes `build`; the forged holdings and expectation become the frozen state. A new bindings record hashes the forged bytes, so `verify` against the new bindings reports `VERIFIED`. The check detects an edited state document against an *old* bindings record, not a stage body used at build time.

**Evidence.** `VERIFIED-CODE`: the only stage check is the field equality at `:177`; a grep for `campaign.status` in `battle_bridge.py` and `battle_lifecycle.py` returns no call. `VERIFIED-CODE`: Temper's own contract at `contract.py:157-159` recomputes `digest(body)` excluding `result_sha256` and `derived_at_utc`, so the bridge has a ready verifier and does not call it. `RECORDED`: `COMPLETION_V001` §5 says the confirmation "binds ... both stage result hashes"; it binds the record's declared values, not the bytes.

**Root cause.** The bridge was designed as a field mapper. Stage verification was assumed to have happened in the campaign, but the lifecycle never invokes the campaign verifier.

**References.** `docs/battle_lab_integration_v001.md`; `reports/battle_v002/COMPLETION_V001.md` §5; S09 confirmation path; S13 unkeyed-hash finding.

**Alternatives considered.** (a) Call only `lab_v1.campaign.status` and require `VERIFIED`; strong but couples Battle to the Lab status implementation. (b) Recompute the stage body hashes with `temper_v1.contract.validate_result` and the Whetstone equivalent; direct and local. (c) A detached signature over the confirmation; the correct external anchor, but not sufficient alone for an internal clean-checkout guarantee. The recommendation is (b) plus (a): re-derive the bodies, then require the campaign status to be VERIFIED, and bind both.

**Recommended solution.** Add `verify_campaign_stage_results(campaign, confirmation)` that (i) loads each stage result, (ii) recomputes its canonical body hash using the owning package's validator, (iii) compares it with the confirmation's declared hash, and (iv) calls `lab_v1.campaign.status` and refuses `ARTIFACT_CHANGED`, `STALE_INPUT` or a missing status. Record the status hash in the bindings. `battle-strategy-verify` runs the same verifier before rebuilding. Refusals: `STAGE_RESULT_TAMPERED`, `CONFIRMATION_NOT_VERIFIED`, `CAMPAIGN_STATUS_STALE`. A state built from a campaign that fails the verifier is not written.

**Expected benefit.** A forward state can only be built from the exact stage results the campaign actually recorded. The confirmation label becomes evidence, not a field.

**Scientific risks.** A legitimate re-run produces a new confirmation clock and a new state; that is intended. A campaign status that is unavailable in an old run must be reported, not assumed.

**Verification.** `test_bridge_refuses_edited_temper_body_with_unchanged_hash` (tamper body, keep `result_sha256`; expect `STAGE_RESULT_TAMPERED`); `test_bridge_refuses_artifact_changed_status`; `test_genuine_campaign_builds_and_verifies`; `test_battle_strategy_verify_rechecks_stage_bodies`.

**Readiness.** R-18.

### S10-F02 — Ledger append is not atomic; concurrent writers corrupt the chain

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P1 · **Component** Battle ledger · **Effort** M · **Disposition** REPLACE

**Locations.** `src/research/battle_v1/ledger.py:169-176` (`append`: `load`, validate, compute `seq`/`previous`, then `os.open(lock)`), `:209` (`freeze`), `:221` (`_check_family`), `:285` (`observe`), `:317` (`record_paper`), `:325` (`record_monitoring`), `:354` (`status`).

**Current behaviour.** Every write path calls `load`, performs its duplicate/family/observation checks, computes the next `seq` and `previous`, and only then creates the exclusive lock file. Two writers can read the same tail, pass the checks, and append two entries with the same `seq` and `previous`. The lock serialises the two writes but not the read-check-write sequence. The resulting ledger is invalid; `load` refuses `ENTRY_CHAIN`. The same race can create two observations for one forecast or exceed `family_size`.

**Evidence.** `VERIFIED-RUN`: two threads, with a barrier inside the patched `Ledger.load`, both called `freeze` for the same forecast. The resulting file had two lines: `seq 0, previous 000…, forecast_id BTL-TEST-001` twice. The next `load` raised `BattleError: ENTRY_CHAIN`. `VERIFIED-CODE`: all four record types use `append`; the checks at `freeze`, `_check_family` and `observe` occur before the lock. The observe race was not separately completed because the freeze race corrupted the shared script; it uses the same `append` path and the same pre-lock check.

**Root cause.** The lock is acquired after the sequence is computed; the read-check-write sequence is not under the lock.

**References.** `docs/battle_v002.md` §4 ("one observation per forecast"); `COMPLETION_V001` §4 (second freeze refused); the repository's general lock discipline in `src/research/artifact_v1/`.

**Alternatives considered.** (a) A single global writer process; safe but operationally heavy. (b) An OS-level exclusive lock on the ledger file (`msvcrt.locking` on Windows, `fcntl.flock` on POSIX) held from before `load` to after `fsync`; portable with a small adapter. (c) A lock file created before `load`; simpler, but stale-lock recovery must stay manual. The recommendation is (b) with a bounded wait and a refusal, or (c) with the same discipline. The existing crash-lock refusal is preserved.

**Recommended solution.** Add a `_locked()` context manager that acquires an exclusive OS lock on the ledger (or a sidecar lock) before `load`; hold it through validation, `seq`/`previous` computation, write and `fsync`; release it after the write. Move `_check_family`, the duplicate forecast and observation checks, and the family-size check inside the lock. A second writer either waits a bounded time and then succeeds with a valid chain, or is refused `LEDGER_LOCKED`. Add a `verify` command or a `load` assertion that a race cannot produce duplicate seq. Do not delete a stale lock automatically.

**Expected benefit.** A concurrent command cannot destroy the prospective record; one writer at a time becomes true.

**Scientific risks.** A bounded wait can refuse a legitimate retry; the refusal is explicit and recoverable by the owner.

**Verification.** `test_two_concurrent_freezes_produce_one_record_or_a_clean_refusal`; `test_two_concurrent_observes_produce_one_observation`; `test_family_size_cannot_be_exceeded_concurrently`; `test_chain_loads_after_contention`.

**Readiness.** R-18.

### S10-F03 — Forecast family identity omits the strategy state

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P1 · **Component** forecast families and scoring · **Effort** S · **Disposition** OPTIMISE

**Locations.** `src/research/battle_v1/contract.py:511` (`forecast_family_key`), `src/research/battle_v1/ledger.py:221` (`_check_family`), `src/research/battle_v1/forecast.py` (`scoreboard`, family construction).

**Current behaviour.** `_check_family` enforces one fixture, subject, subject kind, horizon and quantile grid, but not the `strategy_state_hash`. Two forecasts about two different frozen strategies can share one `family_id`. `scoreboard` without a `strategy_state_hash` scope groups them and computes `best_minus_mean` across different strategies. `export` requires a strategy scope, so the boundary is protected; the `score` command without `--strategy` is not. `status` lists families without a strategy scope.

**Evidence.** `VERIFIED-RUN`: two valid synthetic strategy states, one family `BTF-MIX`, two POINT forecasts with different state hashes. Both freezes were accepted. `scoreboard` returned one family with `members: 2`, `comparable: true`, `best_minus_mean: -2.485`. `VERIFIED-CODE`: `forecast_family_key` returns `[fixture, subject, subject_kind, horizon_days, quantile_grid]`; no strategy field.

**Root cause.** Family identity was defined by the question (fixture, subject, horizon) and the representation, not by the configuration that answers it.

**References.** `docs/battle_v002.md` §3 ("All members must share one subject, subject kind, horizon and fixture"); `COMPLETION_V001` §1 (cross-strategy contamination fixed on paper and monitoring paths).

**Alternatives considered.** (a) Filter at `score` only; leaves the ledger able to store a mixed family. (b) Refuse at freeze; best. (c) Add strategy to the group key only; scoring would split, but the family row would still claim one family. The recommendation is (b) plus (c).

**Recommended solution.** Add `strategy_state_hash` to `forecast_family_key` and `_check_family`. A member with a different hash is refused `FAMILY_STRATEGY_MISMATCH`; `None` is its own group. In `scoreboard`, if a family row would contain more than one hash, refuse `FAMILY_MIXED_STRATEGY` rather than report a gap. Keep `--strategy` as an additional scope, not the only defence.

**Expected benefit.** A family compares one strategy's declared forecasts. A cross-strategy gap cannot be reported as a within-strategy selection diagnostic.

**Scientific risks.** Existing synthetic ledgers with a mixed family will not replay under the new rule; they are test fixtures and must be regenerated, not reinterpreted.

**Verification.** `test_family_refuses_second_strategy_state`; `test_score_without_scope_does_not_mix_strategies`; `test_non_strategy_family_with_all_none_still_works`.

**Readiness.** R-18.

### S10-F04 — The lifecycle declares two singleton "families", not one family

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Component** Lab prospective lifecycle · **Effort** S · **Disposition** OPTIMISE

**Locations.** `src/research/lab_v1/battle_lifecycle.py:72` (`_forecast_family` docstring), `:103` and `:107` (`family_size: 1`), `:114` (`run`).

**Current behaviour.** The lifecycle declares a point `STRATEGY_RETURN` family of size 1 and a quantile family of size 1, with different `family_id`s. The docstring says "Two declared representations of the same frozen expectation" and "both are scored, so a reader sees the whole family rather than the better member." Because they are separate singleton families, there is no `best_minus_mean` across the two, no shared completeness, and no family-level protection against reading one member as the whole. `feedback.classify` still sees `pending` across both forecasts for the state, so a pending member blocks `PROSPECTIVE_ALIGNED`; the family report itself is not the claimed family.

**Evidence.** `VERIFIED-RUN`: `_forecast_family` returned `[('BTF-BTS-LC-POINT', 1, 'STRATEGY_RETURN'), ('BTF-BTS-LC-DIST', 1, 'QUANTILES')]`. `VERIFIED-CODE`: both dictionaries set `"family_size": 1` at lines 103 and 107.

**Root cause.** The family cap was applied per representation rather than to the declared pair.

**References.** `docs/battle_v002.md` §3 and §12; `COMPLETION_V001` §6 ("The two declared forecast representations are scored and retained").

**Alternatives considered.** (a) One family with two representations and `family_size: 2`; the scoreboard reports `comparable: false` and no gap, and `complete` requires both. (b) Keep two families and rename them as two separate questions, removing the "whole family" claim. The recommendation is (a): it is the honest encoding of the design intent.

**Recommended solution.** Use one `family_id` and `family_size: 2`; set the point and quantile members' representations; `scoreboard` reports `comparable: false` with `comparability: REPRESENTATIONS_DIFFER`, `mean_loss: null`, `best_minus_mean: null`, and `complete` only when both are recorded. Add a test that a missing quantile member keeps the family incomplete. If a future design needs two separate questions, give them two subjects and say so.

**Expected benefit.** The declared pair is one commitment. A reader cannot see a complete point family while its distribution member is missing.

**Scientific risks.** The mixed family has no comparable loss gap; that is the correct limitation, not a loss of information.

**Verification.** `test_lifecycle_declares_one_family_of_two_representations`; `test_lifecycle_family_incomplete_when_one_member_pending`; `test_mixed_representation_family_reports_not_comparable`.

**Readiness.** R-18.

### S10-F05 — Jev record infers CONFIRMED from an unverified hash

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P1 · **Component** feedback / Jev adapter · **Effort** M · **Disposition** EXTEND

**Locations.** `src/research/battle_v1/feedback.py:253` (`"confirmation": "CONFIRMED" if strategy.get("confirmation_result_sha256") else "NONE"`); `src/research/battle_v1/contract.py` (`validate_strategy`: a `LIVE` state needs a 64-hex confirmation hash, not a verified source); `src/research/battle_v1/__main__.py` (`strategy` freezes any state file).

**Current behaviour.** A state with a non-null `confirmation_result_sha256` is described to Jev as `CONFIRMED`, regardless of whether the hash names a real confirmation, a real campaign, or a `CONFIRMED` record. A hand-written retrospective state with `"a" * 64` produced `CONFIRMED` in `jev_record`. The direct `battle_v1 strategy` command accepts such a state; the Lab bridge is not the only door. The export's `evidential_status` says `RETROSPECTIVE_UNVERIFIED`, so the warning exists in one document, but the Jev record itself has no status field beyond `CONFIRMED`.

**Evidence.** `VERIFIED-RUN`: `FB.jev_record(strategy, feedback)["design"]["confirmation"]` returned `CONFIRMED` for a RETROSPECTIVE state with a fabricated 64-hex hash and no campaign. `VERIFIED-CODE`: the contract requires only `HEX.fullmatch(confirmation)` for `LIVE`; `jev_record` checks only truthiness.

**Root cause.** Provenance is inferred from the presence of a field, not from a verified binding.

**References.** `docs/battle_v002.md` §10; `docs/battle_lab_integration_v001.md` §5; `COMPLETION_V001` §5; S09 confirmation path; S13 unkeyed-hash finding.

**Alternatives considered.** (a) Require the bridge for all states; breaks the direct CLI and existing tests. (b) Add a `confirmation_binding` object to a V002 state; the bridge writes `VERIFIED`, a direct state writes `UNVERIFIED` or `NONE`, and `jev_record` reports it. (c) Remove the confirmation field from the Jev record; loses useful provenance. The recommendation is (b).

**Recommended solution.** `BATTLE_STRATEGY_STATE_V002` adds `confirmation_binding: {status: VERIFIED|UNVERIFIED|NONE, campaign_id, confirmation_sha256, plan_sha256, verified_at_utc, verifier}`. `validate_strategy` requires a binding for `LIVE` and refuses `VERIFIED` without a campaign id and a plan hash. The bridge sets `VERIFIED` only after F01's verifier. `jev_record` reports the binding status; it never synthesises `CONFIRMED`. A state without a binding is `UNVERIFIED`, even if a hash is present. The V001 state still replays for old ledgers; a V001 state is read as `UNVERIFIED`.

**Expected benefit.** A downstream reader can distinguish a bridge-verified confirmation from a hand-written claim.

**Scientific risks.** A key is not a human identity and a verifier is not a truth claim; the status is provenance, not proof of the economic result. The export must keep its `LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED` label.

**Verification.** `test_direct_state_with_fake_confirmation_is_unverified`; `test_bridge_state_is_verified_confirmed`; `test_live_state_without_binding_refused`; `test_jev_record_preserves_binding_status`.

**Readiness.** R-18.

### S10-F06 — A revision can reset STOP_ACCRUAL

**Severity** HIGH · **Confidence** CONFIRMED · **Priority** P1 · **Component** strategy revision / monitoring · **Effort** M · **Disposition** EXTEND

**Locations.** `src/research/battle_v1/ledger.py:257` (`freeze_strategy`: a revision needs `supersedes` and a reason, and must supersede the latest), `:221` (`_check_family`: `STOP_ACCRUAL` is checked only for the same `strategy_state_hash`), `src/research/battle_v1/monitoring.py` (decision), `src/research/battle_v1/contract.py` (`strategy_hash` includes `review`).

**Current behaviour.** A monitoring record with `STOP_ACCRUAL` blocks a new forecast for that exact state hash. A revision creates a new hash; `freeze_strategy` accepts it with any reason and no check of the prior monitoring record. A revision that changes only `review.alpha` from 0.05 to 0.20 is accepted; a new forecast on the revised state is accepted. The old state and its stop remain in the ledger, but the latest state can continue accrual after a stop.

**Evidence.** `VERIFIED-RUN`: `monitoring.assess` on a synthetic losing paper series recorded `STOP_ACCRUAL` at look 10; a forecast on the stopped state was refused `STRATEGY_STOPPED_FOR_ACCRUAL`; a revision with only `review.alpha = 0.20` was accepted; a forecast on the revised state was accepted. `VERIFIED-CODE`: the stop check filters by `strategy_state_hash`; `freeze_strategy` does not inspect monitoring records.

**Root cause.** The stop rule is state-local and the revision path has no policy for a prior decision.

**References.** `docs/battle_v002.md` §2 (revision) and §6 (STOP_ACCRUAL); `COMPLETION_V001` §8, B-22 and "Monitoring under dependence"; S09 confirmation isolation; S13 cross-campaign registry.

**Alternatives considered.** (a) Forbid all revisions after a decision; too strict, because a genuine model change is a new question. (b) Require a `revision_context` and classify the change; best. (c) Require a programme registry entry; stronger, cross-component. The recommendation is (b) now, (c) with the programme registry.

**Recommended solution.** `BATTLE_STRATEGY_STATE_V002` adds `revision_context: {prior_decision, prior_assessment_sha256, substantive_change: bool, reason, new_question_id}`. A revision that changes only `review` or only the monitoring design is refused after any monitoring decision (`REVIEW_ONLY_REVISION_AFTER_DECISION`). A substantive revision after `STOP_ACCRUAL` is accepted only with a new question id and a reason; the new state's report and Jev record carry the prior decision and assessment hash. A revision before any decision needs only the existing `supersedes` and reason.

**Expected benefit.** A stop cannot be erased by widening alpha; a genuine new configuration remains possible and is visibly linked to the old decision.

**Scientific risks.** A substantive revision is still a new test; its forward evidence must not be pooled with the old state. The new state's `confirmation_binding` and review must be declared before the new forward window.

**Verification.** `test_review_only_revision_after_stop_refused`; `test_substantive_revision_after_stop_requires_new_question`; `test_revision_carries_prior_decision_in_export`; `test_revision_before_decision_still_works`.

**Readiness.** R-18.

### S10-F07 — Maximum drawdown ignores the starting NAV

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P2 · **Component** paper accounting · **Effort** S · **Disposition** OPTIMISE

**Locations.** `src/research/battle_v1/paper.py:58` (`_drawdown`), `:...` (`equity_curve = np.cumprod(...)` after the daily loop).

**Current behaviour.** `equity_curve` starts at the first daily net return, and `_drawdown` takes the running peak from that value. A loss on the first forward day is invisible. The benchmark curve has the same problem.

**Evidence.** `VERIFIED-RUN`: `P._drawdown(np.array([0.95, 0.95, 0.96]))` returned `0.0`; the true drawdown from an initial NAV of 1.0 is `-0.05`. `P._drawdown(np.array([1.0, 0.95, 0.96]))` returned `-0.05`, which shows the missing initial point is the cause.

**Root cause.** The drawdown series omits `NAV_0 = 1.0`.

**References.** Standard maximum-drawdown definition; the Temper S08-F06 finding has the same defect in the historical engine.

**Alternatives considered.** (a) Patch the V001 result in place; breaks frozen result hashes. (b) Version the paper result (`BATTLE_PAPER_RESULT_V002`) and prepend 1.0; recommended.

**Recommended solution.** `drawdown = _drawdown(np.concatenate(([1.0], equity_curve)))` for the strategy and benchmark; report `initial_nav: 1.0` and the drawdown convention in the result. Keep the V001 schema unchanged for replay; write V002 for new runs.

**Expected benefit.** A first-day loss is reported. The metric matches the convention a reader expects.

**Scientific risks.** A larger drawdown can change a descriptive classification only if a future rule uses it; today it does not. The change is a correction, not a threshold change.

**Verification.** `test_drawdown_includes_initial_nav`; `test_drawdown_benchmark_includes_initial_nav`; `test_v001_result_still_replays`.

**Readiness.** R-18.

### S10-F08 — Cost basis is undeclared; the formula implies a round-trip rate

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P2 · **Component** paper costs · **Effort** S · **Disposition** OPTIMISE

**Locations.** `src/research/battle_v1/paper.py:124-128` (`initial_turnover = 0.5 * sum(abs(w))`; `initial_cost = initial_turnover * (commission + slippage) / 10000`), `docs/battle_v002.md` §7; `tests/test_battle_v2.py:649` (asserts −0.001 for 10 bp commission + 10 bp slippage on gross 1.0).

**Current behaviour.** For a long-only book with gross 1.0 and a 10 bp commission, the first net return is −0.0005. If `commission_bps` is a per-side rate, the correct charge for buying 1.0 is −0.0010. The test's expected −0.001 with 10 + 10 bp shows the code treats the sum as a round-trip rate and the 0.5 factor as one-way turnover. The strategy state, the result and the documentation do not declare this. The same ambiguity exists in Temper (S08-F03). The arithmetic is consistent under the round-trip reading, but a reader using the per-side reading is off by a factor of two in every result.

**Evidence.** `VERIFIED-RUN`: a constant-price panel, weights `{A: 1.0}`, commission 10 bp, slippage 0, gross 1.0 gave `daily[0].net_return = -0.0005` and `costs.commission = 0.0005`. `VERIFIED-CODE`: the test at line 649 expects `-0.001` for 10 + 10 bp, the round-trip convention.

**Root cause.** The cost model inherited a round-trip convention without naming it.

**References.** `docs/temper_v001.md`; S08-F03; `COMPLETION_V001` §6.

**Alternatives considered.** (a) Declare the convention as round-trip and keep the arithmetic; smallest change. (b) Switch to per-side costs and charge `sum|Δw|`; more intuitive but changes every result. (c) Support both with `cost_basis`; best for compatibility and clarity. The recommendation is (c), with `ROUND_TRIP` the default for V001 replay and `PER_SIDE` the recommended new default.

**Recommended solution.** Add `cost_basis: ROUND_TRIP|PER_SIDE` to `BATTLE_STRATEGY_STATE_V002` and `BATTLE_PAPER_RESULT_V002`, and to the Temper spec. `PER_SIDE`: initial and rebalance cost = `sum|Δw| * (commission + slippage) / 10000`; both legs of a long-short trade are charged. `ROUND_TRIP`: the current `0.5 * sum|Δw| * (commission + slippage)`. Report the basis and the per-side equivalent in the result. Tests: a per-side fixture with 10 bp and gross 1.0 gives −0.001; a round-trip fixture gives −0.0005; a long-short initial trade charges both legs under the declared basis.

**Expected benefit.** The cost number is interpretable and comparable across Temper and Battle.

**Scientific risks.** A per-side convention lowers apparent net performance; that is the correct direction if the previous number was half the intended cost. The convention must be declared before the forward window.

**Verification.** `test_cost_basis_per_side_initial_trade`; `test_cost_basis_round_trip_initial_trade`; `test_cost_basis_reported_in_result`; `test_temper_and_battle_share_the_basis`.

**Readiness.** R-18.

### S10-F09 — The 23.2% monitoring calibration is not pinned; the test accepts 0.09–0.30

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Component** monitoring calibration and tests · **Effort** M · **Disposition** OPTIMISE

**Locations.** `src/research/battle_v1/monitoring.py:143` (`assess`), `tests/test_battle_v2.py:593-614` (`test_declared_boundary_does_not_control_error_under_autocorrelation`), `docs/battle_v002.md` §12, `COMPLETION_V001` §3.

**Current behaviour.** The documentation states 23.2% for a nominal 5% boundary under AR(1) φ = 0.6, from 20,000 paths, without the information fractions, the number of looks, `min_observations` or the seed. The test uses 20,000 paths and asserts only `0.09 < rate < 0.30`. Under the natural four-look design (`looks = [0.25, 0.5, 0.75, 1.0]`, OBF, alpha 0.05), I measured 24.74% (SE 0.31) at T = 60 and 26.35% (SE 0.31) at T = 250. The qualitative claim is confirmed; the exact 23.2% is not reproduced. A regression to 10% would still pass the test.

**Evidence.** `VERIFIED-RUN`: 20,000 AR(1) paths, stationary variance 1, seed 20261210, the real `monitoring.plan` critical values `[3.1629, 2.5229, 2.0812, 1.7068]`; sizes in the table above. `VERIFIED-CODE`: the test's lower bound 0.09 and upper bound 0.30 at lines 613–614. `RECORDED`: `COMPLETION_V001` §3 gives 0.232 for the same qualitative setup.

**Root cause.** The calibration number was recorded from one design and the test does not store the design or a tight tolerance.

**References.** Lan & DeMets (1983); O'Brien & Fleming (1979); Jennison & Turnbull (2000); Shao & Zhang (2010); Chu, Stinchcombe & White (1996); Howard et al. (2021).

**Alternatives considered.** (a) Store a full calibration record and assert a 95% interval around the measured rate; best. (b) Only document the qualitative result and remove the precise number; honest but loses a regression signal. (c) Add a calibrated dependence-aware design; a larger project, not V1. The recommendation is (a) plus (c) as a deferred `CALIBRATED` mode.

**Recommended solution.** Add `MONITORING_CALIBRATION_V001` with `{process, phi, T, looks, alpha, spending, min_observations, seed, paths, rate, mc_se, tolerance}`. A slow test asserts the rate within a pre-declared two-sided interval (for example 0.22–0.28 at T = 60, φ = 0.6, four looks), and a fast test asserts only the qualitative ordering. Add φ = 0.3, 0.9, an MA(h−1) overlap, a GARCH process and a regime shift. Report size and power. Do not tune the boundary to make a favourable rate; the aim is an honest measured rate. Add `monitoring_mode: DESCRIPTIVE|CALIBRATED`; `CALIBRATED` requires a declared dependence model and a stored calibration. Never describe a crossing as significant.

**Expected benefit.** The documented number is reproducible; a regression is caught; the alpha claim is bounded by its assumptions.

**Scientific risks.** A tighter test can fail on a different platform or library version; use a fixed seed and a tolerance that covers Monte Carlo error, not a different design.

**Verification.** `test_monitoring_calibration_phi06_T60_within_interval`; `test_monitoring_independence_close_to_alpha`; `test_monitoring_alert_is_not_significance`; `test_monitoring_mode_requires_calibration_record`.

**Readiness.** R-18.

### S10-F10 — PROSPECTIVE_ALIGNED without a monitoring assessment

**Severity** MEDIUM · **Confidence** CONFIRMED · **Priority** P1 · **Component** feedback classification · **Effort** S · **Disposition** OPTIMISE

**Locations.** `src/research/battle_v1/feedback.py:60-82` (`classify`), `src/research/battle_v1/__main__.py` (`feedback`: `assessment = _latest_monitoring(...)`, which is `None` if no monitoring record exists).

**Current behaviour.** `classify` requires a large enough sample, a positive and complete paper result, no pending forecasts, no missing outcomes and complete families. It does not require a monitoring assessment. With `assessment=None`, a positive complete paper returns `PROSPECTIVE_ALIGNED`. The lifecycle always supplies an assessment, but the `feedback` command can be run before `monitor`; it passes `None`.

**Evidence.** `VERIFIED-RUN`: `FB.classify(strategy, board, paper, None, pending=0)` returned `PROSPECTIVE_ALIGNED` for a positive complete paper. With `{"decision": "CONTINUE"}` it also returned `PROSPECTIVE_ALIGNED`.

**Root cause.** The label was defined around the paper result, not around the pre-declared monitoring design.

**References.** `docs/battle_v002.md` §8; `COMPLETION_V001` §6; the pre-declared review rule.

**Alternatives considered.** (a) Require an assessment for ALIGNED; smallest fix. (b) Add a separate `PROSPECTIVE_ALIGNED_UNMONITORED` label; preserves information but adds a label. (c) Remove the ALIGNED label; too strong. The recommendation is (a) plus (b) as a distinct refusal path.

**Recommended solution.** `classify` returns `PROSPECTIVE_ALIGNED` only when an assessment exists with a decision in `{CONTINUE, NO_DECISION_YET}` and the paper is positive, complete, with no missing/pending and complete families. Without an assessment it returns `PROSPECTIVE_ALIGNED_UNMONITORED` (or `PROSPECTIVE_INCONCLUSIVE`), and the evidence records `monitoring_required_for_alignment: true`. The `feedback` CLI prints the missing-monitoring reason. Tests: no assessment → not ALIGNED; CONTINUE → ALIGNED; STOP → DETERIORATION; a positive paper with a pending member → not ALIGNED.

**Expected benefit.** A positive forward result cannot be called aligned before the pre-declared test has run.

**Scientific risks.** A legitimate early report before monitoring becomes `UNMONITORED`; that is the honest label.

**Verification.** `test_aligned_requires_monitoring_assessment`; `test_aligned_with_continue`; `test_stop_is_deterioration`; `test_aligned_requires_no_pending`.

**Readiness.** R-18.

## 5. Readiness criterion R-18

The official record marks R-18 "Forward plan" **PASS** with the evidence that a confirmed configuration becomes a hash-bound strategy state, a forward paper account, one observation after the horizon, scoring, monitoring, memory, Jev and an export that grants nothing. The engineering exists; the label is not supported at PASS.

| Dimension | Assessment | Evidence |
|---|---|---|
| Engineering capability | Substantial | All commands, schemas and the bridge exist; 64 targeted tests pass; the synthetic lifecycle runs and retains an adverse outcome |
| Internal mathematical verification | Mixed | Quantile CRPS is exact against quadrature; the boundary is correct under independence (5.31% at T=60, 4.96% at T=250); the dependence size is 24.7–26.4% at φ=0.6 and 41–48% at φ=0.9, so the nominal alpha is not the error rate; drawdown and cost basis are wrong or undeclared |
| Synthetic operational evidence | Present | `battle_v1 demo` and `lab_v1 battle-demo` run; the lifecycle writes one state, a paper result, two forecasts, a scoreboard, monitoring, feedback, a Jev packet and an export |
| External empirical evidence | None | No licensed forward panel, no real confirmed campaign, no real horizon, no human review of a monitoring decision |
| Provenance and integrity | Not sound | F01 (stage bodies not re-derived), F02 (append race), F03 (family mixes strategies), F05 (CONFIRMED from a hash), F06 (revision resets a stop) |

**Status: PARTIAL.** The forward *plan* exists; the forward *record* can be false or corrupt. Internally resolvable: F01–F10 through WP01–WP05, plus a clean-checkout lifecycle re-derivation. External: a licensed forward panel, a real confirmed campaign and a closed horizon. R-18 can close to PASS only when the five work packages pass, a clean checkout reproduces the lifecycle byte for byte, and the forward evidence is labelled with its true fixture class; the empirical part remains external.

## 6. Work packages

### S10-WP01 — Verified campaign-to-Battle bridge

**Objective.** A state can only be built from stage result bodies that re-derive to the confirmation's declared hashes and from a campaign whose status is VERIFIED. **Resolves** F01, F05. **Files** `src/research/lab_v1/battle_bridge.py`, `battle_lifecycle.py`, `src/research/battle_v1/contract.py`, `feedback.py`, `src/research/temper_v1/contract.py` (reuse), tests. **Design.** Add `verify_campaign_stage_results(campaign, confirmation)`; call `temper_v1.contract.validate_result` (or the equivalent Whetstone function) on each stage result; call `lab_v1.campaign.status` and refuse `ARTIFACT_CHANGED`, `STALE_INPUT` or a missing status; record the status hash in the bindings. Add `BATTLE_STRATEGY_STATE_V002.confirmation_binding`; the bridge sets `VERIFIED`, a direct state is `UNVERIFIED`; `jev_record` reports the binding, never a bare `CONFIRMED`. Read the Whetstone feature lag from the spec; if absent, record `null` and a `lag_source: UNDECLARED`; do not invent 1. **Refusals** `STAGE_RESULT_TAMPERED`, `CONFIRMATION_NOT_VERIFIED`, `CAMPAIGN_STATUS_STALE`, `FEATURE_LAG_UNDECLARED` (warning or refusal per the spec). **Tests** the five named in F01 plus `test_feature_lag_read_from_whetstone_spec`, `test_feature_lag_not_defaulted_to_one`. **Acceptance** a tampered body is refused; a genuine campaign builds and verifies; a hand-written state is `UNVERIFIED`; the feature lag equals the spec. **Non-goals** no real campaign, no signature infrastructure, no change to the Lab confirmation record. **Dependencies** S09 confirmation status, S12 campaign status, S13 trust anchor.

### S10-WP02 — Atomic ledger and strategy-scoped families

**Objective.** A concurrent write cannot corrupt the chain; a family belongs to one strategy. **Resolves** F02, F03, F04. **Files** `ledger.py`, `contract.py`, `forecast.py`, `battle_lifecycle.py`, tests. **Design.** An exclusive OS lock held from before `load` to after `fsync`; `seq`/`previous` computed under the lock; the duplicate, family-size and observation checks under the lock; a bounded wait or `LEDGER_LOCKED`. `forecast_family_key` adds `strategy_state_hash`; `_check_family` refuses `FAMILY_STRATEGY_MISMATCH`; `scoreboard` refuses `FAMILY_MIXED_STRATEGY`. The lifecycle declares one family of size 2 with two representations; `comparable: false`, `complete` only when both recorded. **Tests** the concurrency tests in F02; `test_family_refuses_second_strategy_state`; `test_lifecycle_declares_one_family_of_two_representations`. **Acceptance** two concurrent writers produce a valid chain or a clean refusal; no duplicate observation; a mixed family is refused; the lifecycle family is size 2. **Non-goals** no multi-process scheduler, no change to the V001 envelope. **Dependencies** F01 for the state schema; S14 for the lock adapter on Windows and POSIX.

### S10-WP03 — Revision and stop policy

**Objective.** A review-only revision cannot resume accrual after a monitoring decision; a substantive revision is explicit and linked to the prior decision. **Resolves** F06. **Files** `ledger.py`, `contract.py`, `monitoring.py`, `feedback.py`, tests. **Design.** `BATTLE_STRATEGY_STATE_V002.revision_context`; `freeze_strategy` reads the prior state's monitoring records; a change confined to `review` or `monitoring` after any decision is refused; a substantive change after `STOP_ACCRUAL` requires a new question id and carries `prior_decision`/`prior_assessment_sha256`; the export and Jev record show them. **Tests** the four named in F06 plus `test_substantive_revision_carries_prior_assessment`. **Acceptance** the review-only revision is refused; the substantive revision is accepted with the prior decision; a revision before any decision still works. **Non-goals** no new model, no new confirmation. **Dependencies** F01/F05 state V002; S09 programme registry.

### S10-WP04 — Paper accounting corrections

**Objective.** Drawdown includes the initial NAV; cost basis is declared; the benchmark is side-aware and descriptive. **Resolves** F07, F08. **Files** `paper.py`, `contract.py`, `docs/battle_v002.md`, tests. **Design.** Prepend 1.0 to the strategy and benchmark equity curves for drawdown; version `BATTLE_PAPER_RESULT_V002`; add `cost_basis` to the state and result; `PER_SIDE` charges `sum|Δw|`, `ROUND_TRIP` keeps `0.5*sum|Δw|`; report the basis and the per-side equivalent; add an optional `benchmark.reference` (`ZERO_FOR_DOLLAR_NEUTRAL`, `GROSS_TIMES_UNIVERSE`, `EQUAL_WEIGHT_UNIVERSE`) and a descriptive beta versus the universe, never gating. **Tests** the three named in F07 and F08; `test_dollar_neutral_benchmark_is_zero`; `test_beta_regression_is_descriptive`. **Acceptance** a first-day −5% shows −0.05; a per-side 10 bp on gross 1.0 shows −0.001; the basis is in the result; the benchmark reference is explicit. **Non-goals** no market impact, no borrow availability, no execution model. **Dependencies** S08 cost basis and benchmark; S05 delisting data if a terminal return is added.

### S10-WP05 — Monitoring calibration and the aligned label

**Objective.** The calibration is reproducible and bounded; `PROSPECTIVE_ALIGNED` requires the pre-declared monitoring assessment. **Resolves** F09, F10. **Files** `monitoring.py`, `feedback.py`, `tests/test_battle_v2.py`, `docs/battle_v002.md`. **Design.** `MONITORING_CALIBRATION_V001` with the design, seed, paths, rate, MC SE and tolerance; a slow test with a two-sided interval; additional processes (φ 0.3/0.9, MA overlap, GARCH, regime shift); `monitoring_mode` DESCRIPTIVE/CALIBRATED; `CALIBRATED` requires a declared dependence model and a stored record. `classify` requires an assessment in `{CONTINUE, NO_DECISION_YET}` for ALIGNED; otherwise `PROSPECTIVE_ALIGNED_UNMONITORED`. **Tests** the four named in F09 and F10; `test_calibrated_mode_requires_record`; `test_alert_is_not_significance`. **Acceptance** the calibration rate is within the recorded interval; the independence rate is close to 0.05; no assessment means no ALIGNED. **Non-goals** no new boundary adjustment, no claim of exact alpha under dependence. **Dependencies** S06 inference calibration; S14 runtime budget.

## 7. External dependencies

- A licensed, point-in-time, delisting-inclusive, adjusted forward price panel with an ADV column; no vendor call is authorised by this audit.
- One real confirmed Lab campaign, with a real `confirmation.json` and stage results, to replace the synthetic fixture.
- A closed forward horizon and a real observation; the lifecycles cannot produce one before the horizon.
- A named human to review a monitoring decision and any strategy revision; software cannot supply that judgment.
- An external trust anchor (owner-held signing key or an append-only registry outside the checkout) for tamper evidence; re-derivation fixes the internal check, not the authority.
- A Jev/interpretation provider only if advisory interpretation is authorised; the Battle packet is offline data and needs no provider.

## 8. Preserve

- Exact quantile CRPS integration; the normal closed form; pinball, Brier, PIT, KS and rank IC as proper or descriptive scores.
- Grouping by fixture, subject, horizon, representation and quantile grid; no pooled score across incomparable groups; the family gap only when comparable.
- Missing outcomes listed and counted; pending forecasts listed; a family complete only when every declared member is recorded.
- State/paper/monitoring bindings; `expected_state_hash`; `MONITORING_STRATEGY_MISMATCH`; `PAPER_RESULT_OTHER_STRATEGY`.
- Export re-derivation, `execution_permitted: false`, `authorises: []`, fixed approval fields.
- Alert-only wording and dependence diagnostics; never a significance claim under dependence.
- Create-once artifacts; crash-lock refusal; no automatic lock removal.
- Synthetic and retrospective labels; no relabelling to live evidence.

## 9. Cross-component notes and further observations

**S13 (security).** The general unkeyed-hash finding applies: the bridge's re-derivation is an integrity check, not authentication. A writer who can rewrite the campaign and recompute every hash can still forge a confirmation. The external trust anchor is the only closure; do not describe the re-derived hash as tamper-proof.

**S09 (selection and confirmation).** The programme registry is the right home for the family/strategy count and the confirmation one-use rule. Battle's `status` should expose `families`, `strategies` and `campaigns` for that registry. A revision after a stop is a new test; its trials must not be pooled with the old selection family.

**S12 (orchestration).** `Ledger.status` still pools all scalar forecasts into one bias, MAE, RMSE and hit rate across subjects, horizons, fixtures and strategies. The note says the metrics are descriptive, and `score` is the grouped path. For an owner-facing status, either remove the pooled metrics or label them `POOLED_DESCRIPTIVE_NOT_CALIBRATION`. The `feedback` command can run before `monitor`; F10 closes that path.

**S08 (Temper).** The cost-basis ambiguity and the drawdown omission are shared. The two packages should use one `cost_basis` and one drawdown convention. The paper benchmark is long-only for a dollar-neutral book; a side-aware reference belongs with the Temper benchmark work (S08-F05).

**S05/S08 (data).** The paper refuses a missing held price and an unadjusted panel. That is correct. A real delisting return is not modelled; a later `TERMINAL_RETURN` extension must be a declared data field, never a fill. The forward panel's `fixture` is caller-declared; `LIVE_INPUT_NOT_INDEPENDENTLY_CERTIFIED` is the visible warning.

**S07 (Whetstone).** The bridge sets `lag_days: 1` for every feature. If Whetstone features can have other lags, the frozen state misdescribes the model. Read the lag or record `null`; the state hash is only as honest as its fields.

**Official records to correct.** `COMPLETION_V001` §1 says "Cross-strategy contamination FIXED"; the family path F03 remains. §3 states 23.2% without the design; state the design or the interval. `READINESS.md` R-18 is PASS; this audit assesses PARTIAL. The corrections should be new records, not edits to the historical completion report; the historical record stays as written and the new record explains the difference.

## Appendix A — Diagnostics performed

All commands ran from `C:\Users\runni\quant` with `python -s`; scratch files were in `/tmp/s10/` (Git Bash) and the Windows temp directory. No production file changed.

| Command | Result |
|---|---|
| `python -s /tmp/s10/probe.py` | CRPS vs `scipy.integrate.quad`: absolute differences 0 to 2.22e-16 on four cases. Paper: first net return −0.0005 for 10 bp on gross 1.0; `_drawdown([0.95,0.95,0.96]) = 0.0`. Monitoring: φ=0.6, four looks, 20,000 paths: any-look 0.2474 (SE 0.0031) at T=60, 0.2635 (SE 0.0031) at T=250; φ=0.9: 0.4139/0.4843; φ=0: 0.0531/0.0496. Family: two strategies in `BTF-MIX`, `members=2`, `comparable=true`, `best_minus_mean=-2.485`. Lifecycle: two singleton families. Jev: `CONFIRMED` from a fake hash. Backdate: RETROSPECTIVE accepted, LIVE refused. |
| `python -s /tmp/s10/probe2.py` | Family accepted two strategy states in one family; `scoreboard` mixed them. Freeze race: two threads, barrier in `Ledger.load`; the file had two lines with `seq 0`, `previous 000…`, forecast id `BTL-TEST-001`; the post-race `load` raised `BattleError: ENTRY_CHAIN`. The observe race was not separately completed; it uses the same `append` path. |
| `python -s /tmp/s10/revise.py` | `monitoring.assess` recorded `STOP_ACCRUAL` at look 10; forecast on the stopped state refused `STRATEGY_STOPPED_FOR_ACCRUAL`; a revision with only `alpha=0.20` accepted; forecast on the revised state accepted. |
| `python -s /tmp/s10/align.py` | `FB.classify(..., assessment=None)` returned `PROSPECTIVE_ALIGNED`; with `CONTINUE` also `PROSPECTIVE_ALIGNED`. |
| `python -s -m unittest tests.test_battle_v2 tests.test_battle_lab_bridge tests.test_battle_v1` | 64 tests, OK, 9.072 s. The suite does not cover F01–F10. |
| `grep`/`read_files` | No `campaign.status` call in `battle_bridge.py` or `battle_lifecycle.py`; `temper_v1/contract.py:157-159` defines the body hash; `battle_bridge.py:177` checks the field only; `battle_bridge.py:244` sets `lag_days: 1`; `forecast_family_key` at `contract.py:511` omits the strategy; `ledger.py:169-176` computes `seq` before the lock. |

**Limits of the diagnostics.** The monitoring sizes are synthetic and design-specific; they do not establish the error rate of any market series. The race was reproduced with threads and a patched `load`; it demonstrates the read-check-write window, not every Windows scheduler interleaving. The bridge tamper is a code-level finding; I did not build a full campaign fixture, so the exact refusal message is proposed, not observed. The 64 tests passing is not evidence that the findings are absent; it is evidence that the suite does not cover them.

## Appendix B — References

1. Lan, K.K.G. & DeMets, D.L. (1983). "Discrete sequential boundaries for clinical trials." *Biometrika* 70(3), 659–663. DOI 10.1093/biomet/70.3.659. Accessed 2026-12-10.
2. O'Brien, P.C. & Fleming, T.R. (1979). "A multiple testing procedure for clinical trials." *Biometrics* 35(3), 549–556.
3. Pocock, S.J. (1977). "Group sequential methods in the design and analysis of clinical trials." *Biometrika* 64(2), 191–199.
4. Jennison, C. & Turnbull, B.W. (2000). *Group Sequential Methods with Applications to Clinical Trials*. Chapman & Hall/CRC.
5. Shao, X. & Zhang, X. (2010). "Testing for change points in time series." *Journal of the American Statistical Association* 105(491), 1228–1240. (Bibliographic details REPORTED; the self-normalised CUSUM method is the cited contribution.)
6. Chu, C.-S.J., Stinchcombe, M. & White, H. (1996). "Monitoring structural change." *Econometrica* 64(5), 1045–1065.
7. Howard, S.R., Ramdas, A., McAuliffe, J. & Sekhon, J. (2021). "Time-uniform, nonparametric, nonasymptotic confidence sequences." *Annals of Statistics* 49(2), 1055–1080. DOI 10.1214/20-AOS1991. Accessed 2026-12-10.
8. Gneiting, T. & Raftery, A.E. (2007). "Strictly proper scoring rules, prediction, and estimation." *Journal of the American Statistical Association* 102(477), 359–378. DOI 10.1198/016214506000001437.
9. Gneiting, T., Balabdaoui, F. & Raftery, A.E. (2007). "Probabilistic forecasts, calibration and sharpness." *Journal of the Royal Statistical Society: Series B* 69(2), 243–268.
10. Diebold, F.X. & Mariano, R.S. (1995). "Comparing predictive accuracy." *Journal of Business & Economic Statistics* 13(3), 253–263.
11. Giacomini, R. & White, H. (2006). "Tests of conditional predictive ability." *Econometrica* 74(6), 1545–1578.
12. Diebold, F.X., Gunther, T.A. & Tay, A.S. (1998). "Evaluating density forecasts with applications to financial risk management." *International Economic Review* 39(4), 863–883.
13. Harvey, C.R., Liu, Y. & Zhu, H. (2016). "…and the cross-section of expected returns." *Review of Financial Studies* 29(1), 5–68. DOI 10.1093/rfs/hhv059.
14. Shumway, T. (1997). "The delisting bias in CRSP data." *Journal of Finance* 52(1), 327–340.
15. Internal records: `docs/battle_v002.md`; `docs/battle_lab_integration_v001.md`; `docs/battle_execution_boundary_v001.md`; `reports/battle_v002/COMPLETION_V001.md`; `reports/implementation_v001/READINESS.md`; `reports/research_review_2026-12-09/04_portfolio_orchestration.md`; `AGENTS.md` (2026-12-10 sections).
