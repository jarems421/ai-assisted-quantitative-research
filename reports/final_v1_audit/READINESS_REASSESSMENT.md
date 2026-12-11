# Readiness reassessment

**2026-12-10. Audited commit `a9422d0`. This reassessment supersedes the 10/7/0/1 table in `reports/implementation_v001/READINESS.md` for audit purposes. It does not edit that record.**

## 1. Result

| Status | Count | Criteria |
| --- | --- | --- |
| PASS | **0** | — |
| PARTIAL | **17** | R-01, R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11, R-12, R-13, R-14, R-15, R-16, R-17, R-18 |
| FAIL | **0** | — |
| EXTERNALLY BLOCKED | **1** | R-03 |

The previous assessment had 10 PASS. Each of those ten has at least one confirmed defect on the path the criterion claims to protect. A criterion is not PASS because a function exists; it is PASS when the path that uses the function produces the claimed property. On that definition none of the ten survives.

This is not a claim that the software is worthless. It is a claim that the evidence does not support the labels. The engineering is substantial; the scientific connection is not yet complete.

## 2. Six questions per criterion

### R-01 — Point-in-time dataset

**Status: PARTIAL.**

- **Engineering.** `LAB_DATASET_V002` builds a panel from five retained CSVs with observation, availability, ingestion and target-realisation clocks, a sealed manifest and `pit-verify` re-derivation. That is real.
- **Internal mathematics.** The target is blank until its horizon closes; `available_at` is the later of price and feature publication; a future row is refused. The as-of join is wrong: it selects the latest publication across all fiscal periods, so a restatement of an old period can override a newer period (S05-F02). `delisting_return` is produced but never consumed (S05-F01). `DECLARED_ABSENT` cannot build a usable panel (S05-F05).
- **Synthetic operations.** Twelve defect fixtures are refused as stated; split adjustment is continuous; a price after delisting is refused. A survivorship-free panel with genuine attrition fails `MISSINGNESS` because the gate divides by the global date grid (S05-F06).
- **External.** No licensed point-in-time panel exists.
- **Internally resolvable.** Consume the delisting return in the forward return and the target; select as-of fundamentals by `(entity, fiscal period)` then latest vintage; bind provenance evidence; fix the missingness window; separate `price_adjusted` from raw price for return use.
- **Closure.** PASS when a synthetic panel with a held delisting produces the correct portfolio return, a restatement does not change an earlier decision, and a relabelled synthetic panel cannot become `LIVE`.

### R-02 — Dataset builder correctness

**Status: PARTIAL.** The builder refuses duplicate keys, future availability, clock disorder, non-finite prices, unlicensed sources and conflicting corporate actions, and a manifest that disagrees with its hashed spec is refused. Those refusals are real and tested. But the same bytes can be relabelled `PUBLIC` / `PUBLIC_MARKET` / `CC0` and rebuild as `ELIGIBLE` for `LIVE_PILOT` with `evidence_grade: LIVE`; the panel hash is identical (S05-F03). A hash establishes identity, not provenance. A caller who rewrites the manifest and the spec and recomputes the hash can change a label. **Closure:** the build requires a provenance record (custody or licence) whose hash is bound into the spec, and `LIVE` requires a record that is not synthetic. No self-declaration can reach `LIVE`.

### R-03 — Data-licence clarity

**Status: EXTERNALLY BLOCKED.** No licence record exists for a real panel. `docs/data_access_v002.md` lists the routes, fields, retention terms and owner actions. Only the owner can accept a licence or spend. **Closure:** a named licence, a custody record for the exact extract, and the owner's recorded spend decision.

### R-04 — Correct deflated Sharpe

**Status: PARTIAL.** The DSR function is correct: the golden case reproduces SR0 0.1132 and DSR 0.9004, and the null control passes 0 of 40 replications. The campaign applies it incorrectly at two boundaries. Candidate discovery uses an order-dependent ledger count (base N 6, 11, 16 against the final N 3), so a marginal strategy can be suppressed before the final rerun (S09-F03). Confirmation uses the ledger count and `NULL_ESTIMATOR_APPROXIMATION`, not the declared selection count and dispersion (S09-F01). The formula is sound; the accounting around it is not.

### R-05 — Clean PBO matrix

**Status: PARTIAL.** Grouped CSCV is implemented, refuses a mixed family and uses common dates. But it uses six blocks and 20 splits with a 0.5 gate; the split-level standard error is about 0.11, so a PBO of 0.4 is not distinguishable from 0.5 (S09-F04). There is no minimum selection or group size: a three-strategy campaign can confirm with a two-member group (S09-F05). `maximum_pbo` can be 1.0, which disables the gate (S09-F07). `status` does not re-derive the matrix (S09-F09).

### R-06 — Complete trial ledger

**Status: PARTIAL.** Every executed stage, tuning candidate, cost variant, error and confirmation is appended to a hash chain. That is real. But the confirmation and candidate paths read the count, not the same declared set; an `ADAPTIVE_DECLARATION` row is refused (`TRIAL_FIELDS`), so an adaptive child's trial cannot be recorded (S12-F04); and `campaign.status` verifies the count but not the outcomes. A writer can flip `TEMPER FAIL` to `PASS`, recompute the chain, and still get `VERIFIED` (C3-F01). The ledger is complete in form, not trustworthy in content.

### R-07 — Untouched confirmation period

**Status: PARTIAL.** The confirmation panel is fixed before the run, starts after selection and is written once. Within one output directory, the separation is real. But there is no programme registry: a second campaign with the same selection and confirmation panels ran and returned `CONFIRMED` (S09-F02, S13-F02). The confirmation records the wrong deflation basis, omits it, and `status` cannot detect it (S09-F01). A failed confirmation can disappear by choosing a new output directory (S14-F03).

### R-08 — Purge by target horizon

**Status: PARTIAL.** Outer folds purge training rows whose target reaches the test start; inner tuning applies the same purge. The implementation is not faithful. `ENFORCED` retained one test date per fold in a two-fold probe, against 20 periods in `RETROSPECTIVE` (S07-F01). The purge uses calendar days and ignores `target_realised_at`: a five-trading-day target over a weekend kept a row whose label ended after the test start (S07-F02). The horizon is optional (S07-F02). The model target horizon is never aligned with the Temper holding period (S07-F04).

### R-09 — Dependence-aware inference

**Status: PARTIAL.** A campaign must declare `HAC` or `BLOCK_BOOTSTRAP` and an explicit baseline. But the shipped HAC rejects a true null 16.1% of the time at 24 periods at the test's lag 8 (20.1% at a longer lag), 25.8% at φ=0.6, 14.3% at 60 and 9.6% at 250 (S06-F01). The 24-period floor is the worst-calibrated point (S06-F02). The block bootstrap is worse: 15.5% at 60 and 28.8% at φ=0.9 (S06-F03). The recorded 0.07 at 250 is not reproducible; 4,000 draws give 0.096 ± 0.005 (S06-F04). Inference is optional in Whetstone: a direct run can use an iid t (S06-F05). `PANEL` is pooled OLS with a panel label (S06-F06). Cluster covariance uses `n-k` degrees of freedom and admits two clusters (S06-F07). At 60 periods the calibrated test has power 0.25 for IC 0.05 (S06-F09).

### R-10 — Measurement-ready Scout

**Status: PARTIAL.** The operational Scout runs one objective through a lane, three anchored critics, one refinement, duplicate control and a handoff validated against the exact Lab field set. The consumer turns that handoff into a campaign. But the measurement plan never reaches the campaign (S01A-F01); one caller-supplied spec triple is applied to every card (S12-F02); any non-empty spec string is accepted; a stopped source can still be `READY_FOR_LAB` (S01A-F03); stage 2 silently drops mechanisms with an empty rejected list (S01A-F04); there is no external novelty check (S01A-F05); the batch does not record the dispatched model or its cutoff (S01A-F06); the handoff cannot express the derived tier or a claim (S01A-F09); a cosmetic edit resolves a HARD critic finding (S01A-F12). The remaining gap is not only human.

### R-11 — Active memory

**Status: PARTIAL.** A campaign declares a memory root, reads a brief before each experiment, records the brief hash and writes a fingerprint. The integrated test shows one outcome in the next prompt. But the campaign writes a seven-field Armoury entry with no mechanism, source or blockers (S11-F01); a `CONFIRMED` campaign is recorded as `success=False` and appears in `prior_failures` (S11-F02); a single `SUPPORTED_ASSOCIATION` enters `closed_mechanisms` (S11-F02); no campaign calls Jev or a consumer automatically (S11-F03); the brief Scout saw is not the brief the campaign records (S11-F05); stored lessons enter the prompt as instructions (S11-F06). The evidence gap is real, but the code path is thin and semantically wrong.

### R-12 — One campaign entry point

**Status: PARTIAL.** `lab_v1` is the only extended conductor and the consumer of the Scout handoff. `pipeline_v1`, `loop_v1` and `search_v1` are historical and labelled. But the handoff is outside the plan (S12-F01); spec paths are silently substituted (S12-F02); campaign memory does not accumulate in the declared root (S12-F03); adaptive children cannot execute (S12-F04); `status` reports `VERIFIED` after a source-spec edit (S12-F05); `max_experiments` can truncate a declared list silently (S12-F06); `campaign-from-handoff` reports `BUILT` for a refused plan (S12-F07); there is no resume (S12-F10). The owner still needs Python for the objective, Scout, interpretation and adaptation (S15-F01).

### R-13 — Reproducibility

**Status: PARTIAL.** Stage `verify`, dataset re-derivation, ledger re-derivation, `status` artifact checks and `reproduce` exist, with an adversarial test that alters a substantive value and requires a refusal. But `repro.reproduce` accepts only `LAB_CAMPAIGN_SUMMARY_V002`; the current campaign is V003. A tree with valid datasets and a tampered V003 stage result returns `REPRODUCED` (3 datasets, 0 campaigns), while `campaign.status` returns `ARTIFACT_CHANGED` (S14-F01). `BINDINGS_ONLY` returns `SUBSTANTIVE_MATCH` without resolving the stripped binding, so two summaries binding different dataset hashes compare as a match (S14-F04). A clean-clone 3-experiment run reproduced substantively (21 identical, 23 clock-only, 63 bindings-only, 0 differing), but no test or CI job runs it for a campaign (S14-F02).

### R-14 — Campaign pre-registration

**Status: PARTIAL.** One path-independent `plan_sha256` binds the dataset, spec hashes, tiers, policy, budgets, maximum PBO, confirmation procedure and range, optional handoff and memory root. But the handoff hash is not in the manifest or plan, so `check` can produce a plan for a campaign bound to a different handoff (S12-F01); `status` does not verify source bindings after a run (S12-F05); `max_experiments` can run fewer than declared without refusal (S12-F06); `maximum_pbo` can be 1.0 (S09-F07). The hash binds the manifest, not the reviewed claim.

### R-15 — Operability at 100 runs

**Status: PARTIAL.** The 100-experiment synthetic campaign completes inside its declared budget and `index` reports every run root. But the rehearsal is synthetic and single-process; there is no resume (S12-F10), no progress view, no failure triage, no programme registry, and no owner-facing way to start a Scout or interpret a result (S15-F01). `recover` offers a new output directory with no programme record, so an abandoned attempt can disappear (S14-F03). R-15 is a claim about operating 100 runs, not about running 100 once.

### R-16 — Review tiering

**Status: PARTIAL.** Three tiers differ in evidence and route: `EXPLORATORY_PANEL` runs a Lab campaign, `DOCUMENTARY` needs a named human M review, `CONFIRMATORY` needs a Level A packet and is refused by a campaign. The derivation and handoff re-derivation are sound. But the campaign never compares its experiments with the handoff (S04-F01); M records are accepted from `SOFTWARE` reviewers (S04-F02); the tier is derived from a self-declared claim type (S04-F03); the claim hash never reaches the specs or results (S04-F04); duplicate records collapse last-wins and unknown checks are ignored (S04-F05); three tier vocabularies coexist, and the campaign's `review_tier` gates nothing (S04-F06); `PANEL_MEASUREMENT_SCREEN` computes nothing (S04-F08); a confirmatory packet has no execution route (S04-F09).

### R-17 — Independent quality evaluation

**Status: PARTIAL.** The harness requires explicit human sources and two raters; five arms, three interpretation comparisons and memory on/off are declared. But the rater sheet publishes the shuffle seed, so every arm can be recovered (S01B-F01); failed arm batches are dropped from scoring (S01B-F02); arms carry no model identity (S01B-F03); there is no rating export/import CLI (S01B-F04); the power statement is wrong (S01B-F05); the bootstrap is anticonservative and unadjusted (S01B-F06); kappa uses arbitrary rater order and degenerates at extremes (S01B-F07); rating rows accept free text that can leak the arm (S01B-F08).

### R-18 — Forward plan

**Status: PARTIAL.** A confirmed configuration becomes one hash-bound Battle V002 state; the state is frozen, valued on a forward panel, observed once after the horizon, scored, monitored and exported with `execution_permitted: false`. The quantile CRPS is exact against independent quadrature. But the Lab bridge trusts a stage result's self-declared `result_sha256` and never re-derives the body or calls `campaign.status`; a tampered body with the old field becomes a frozen strategy (S10-F01). The ledger's read-check-write sits outside its lock; two concurrent freezes produced two `seq 0` entries (S10-F02). The family key omits `strategy_state_hash` (S10-F03). A review-only revision resumes accrual after `STOP_ACCRUAL` (S10-F06). A retrospective state was labelled `CONFIRMED` from a fake 64-hex hash (S10-F05). The 23.2% monitoring calibration is not pinned; the test accepts 0.09–0.30 (S10-F09).

## 3. Why the previous PASSes fail

| Criterion | Previous claim | Confirmed counter-evidence |
| --- | --- | --- |
| R-02 | PASS | Relabelled synthetic bytes become `LIVE` (S05-F03) |
| R-04 | PASS | Confirmation uses the wrong N and approximation (S09-F01) |
| R-05 | PASS | S=6/20, no minimum group, `maximum_pbo=1.0` allowed (S09-F04/F05/F07) |
| R-06 | PASS | Status verifies count, not outcomes (C3-F01); adaptive rows refused (S12-F04) |
| R-07 | PASS | Confirmation panel reusable across campaigns (S09-F02) |
| R-08 | PASS | Calendar-day purge and ENFORCED collapse (S07-F01/F02) |
| R-09 | PASS | Size 16.1% at 24 (lag 8), 9.6% at 250 (S06-F01/F04) |
| R-14 | PASS | Handoff outside plan; silent truncation (S12-F01/F06) |
| R-16 | PASS | Campaign ignores handoff; SOFTWARE M records accepted (S04-F01/F02) |
| R-18 | PASS | Tampered stage result becomes a frozen state (S10-F01) |

## 4. The six dimensions

| Dimension | Assessment |
| --- | --- |
| Engineering completeness | **Substantial but not connected.** The components exist; the handoff, the accounting, the provider and the memory boundaries do not carry the claim. |
| Internal mathematical verification | **Mixed.** DSR, CSCV, the Temper reference and the Battle CRPS are sound. The applied inference, purge, candidate count and confirmation basis are not. |
| Synthetic operational evidence | **Real but narrow.** The 10/50/100 rehearsals run; they do not exercise a delisting, a restatement, a real dependency structure, a live provider or a human review. |
| External empirical evidence | **None.** No real data, no real experiment, no prospective observation. |
| Security and integrity | **Control spine strong, authenticity weak.** No secret leak found. Unkeyed chains, no programme registry, retry overrun, unchecked model identity and no disclosure gate are confirmed. |
| Product usability | **Middle of the journey works.** The ends still need Python; every spec is hand-written. |

## 5. Conditions for the 10-experiment pilot

1. Every P0 work package in `freebuff_handoff/TRACKING_REGISTER.md` is accepted; WP-04 (claim grade) is also required.
2. A licensed panel with a custody record and a delisting policy.
3. A disjoint confirmation panel fixed before the run, registered in the programme.
4. Ten cards with a measurement plan, a comparison family and ≥5 comparable base configurations per family.
5. An owner-approved `plan_sha256`, an output cap per provider call and a spend ceiling.
6. Declared MDE and claim grade `EXPLORATORY`.
7. No live provider call, order or capital authority in the path.

## 6. Conditions for the 100-experiment campaign

The pilot conditions, plus:

- a panel wide enough for 100 experiments and families of ≥20;
- programme-level error control (Benjamini–Hochberg at a declared q, or a hierarchical gate);
- one-use confirmation panels enforced by the registry;
- a recorded owner decision on spend, storage and retention;
- a clean-checkout 10-experiment acceptance and a 50/100 rehearsal on the final commit.

## 7. External residue

Only these remain after the programme:

- licence, data spend and custody;
- provider credentials and a provider-side hard limit;
- two human raters and an adjudicator;
- a named human M review;
- a signed Level A packet with trust outside the checkout;
- real experiments and a closed prospective horizon.

Everything else in the 18 criteria is internally resolvable.
