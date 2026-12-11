# Executive summary

**2026-12-10. Audited commit `a9422d0`. Read-only audit. No production change.**

## 1. Verdict

Research OS has a strong control spine and a weak scientific connection. The repository can build a point-in-time panel, run a bounded campaign, chain a ledger, compute a deflated Sharpe and a CSCV, freeze a Battle strategy and refuse an unauthorised export. It cannot yet prove that the experiment it ran is the claim that was reviewed, that the confirmation used the selection accounting, that a writer did not alter a result, or that a provider answered with the model it was authorised to use.

The previous readiness assessment reported 10 PASS, 7 PARTIAL, 0 FAIL, 1 EXTERNALLY BLOCKED. **This audit reassesses all 18 criteria and finds 0 PASS, 17 PARTIAL, 0 FAIL, 1 EXTERNALLY BLOCKED.** Each previously marked PASS has a confirmed defect on the path the criterion claims to protect. The defects are internal and fixable. Real data, licences, live model calls, human review and prospective evidence remain external.

## 2. What is genuinely good

These must not be broken by the implementation.

- **One conductor.** `lab_v1` owns campaign execution. The plan hash binds the dataset, specs, policy, budgets, confirmation procedure and range. `run` refuses another hash.
- **Create-once artifacts and a hash-chained ledger.** Every stage run, tuning candidate, cost variant and error is appended. The confirmation is written once.
- **The dataset builder refuses structural defects.** Duplicate keys, future availability, clock disorder, non-finite prices, undeclared licences and conflicting corporate actions are refused. `pit-verify` re-derives the panel from retained inputs.
- **The DSR and CSCV functions are correct.** The golden case reproduces SR0 0.1132 and DSR 0.9004. An independent split-by-split reference matches the CSCV.
- **Temper's arithmetic is correct.** An independent dollar-accounting reference matches the engine to 4e-13 for fixed weights and about 5e-6 per day for drift, across five portfolio rules.
- **Whetstone fits only on training rows.** No test row reaches a scaler, model or hyperparameter in the tested paths.
- **Battle scores with proper rules.** Quantile CRPS matches independent quadrature. A missing outcome stays missing. Export grants nothing.
- **The source-custody path is honest.** It reports `publication_authenticity: UNKNOWN`, `dataset_completeness: UNKNOWN` and `scientific_meaning: NOT_ESTABLISHED`. Keep that honesty.
- **No confirmed real secret** in tracked content or history. The two committed EC keys are explicitly fictional loopback TLS fixtures.
- **The guarded suite is real.** 978 planned tests, exact static counts, full guard per shard. The weaknesses are coverage, not the guard.

## 3. The ten findings that decide the programme

1. **S01A-F01 / S12-F01 / S04-F01 (CRITICAL/HIGH): the reviewed claim is not the executed claim.** The Scout handoff validates a measurement plan, but `consumer.build` copies only nine Lab fields. The plan never reaches the campaign. The caller supplies one spec triple for every card, and any non-empty spec string is accepted. A stopped source can still produce `READY_FOR_LAB` (S01A-F03).
2. **S09-F01 (CRITICAL): confirmation uses the wrong deflation basis.** It uses the ledger count and `NULL_ESTIMATOR_APPROXIMATION` while selection requires the declared family count and dispersion. The record omits the basis and `status` reports `VERIFIED`. A weaker candidate would flip.
3. **S09-F02 / S13-F02 (CRITICAL): no programme registry.** A second campaign can reuse the same selection and confirmation panels and report `CONFIRMED`. A failed attempt can disappear by choosing a new output directory.
4. **S13-F01 / C3-F01 (CRITICAL): no tamper evidence and no outcome re-derivation.** All artifacts are unkeyed SHA-256 chains. A writer can rewrite a result and recompute every hash. `campaign.status` checks the ledger count, not its outcomes; flipping `TEMPER FAIL` to `PASS` still returned `VERIFIED`.
5. **S06-F01/F02 (HIGH): the inference is not calibrated.** The shipped HAC rejects 16.1% at 24 periods at the test's lag 8 (20.1% at a longer lag), 25.8% at φ=0.6, 14.3% at 60 and 9.6% at 250. The recorded 0.07 is not reproducible (0.096 ± 0.005). EWC holds 5–7% for φ≤0.6 but fails at φ≥0.8.
6. **S07-F01/F02/F04 (HIGH): the point-in-time Whetstone path is not usable as built.** `ENFORCED` retained one date per fold in the probe. The purge uses calendar days and ignores `target_realised_at`, so a five-trading-day label crossed a weekend into the test window. The model horizon and the portfolio holding period are never aligned.
7. **S02-F02/F03/F04/F05 / S13-F03/F04 (HIGH/CRITICAL): the provider path cannot run live as designed.** No vendor transport exists. One role cannot serve generation and criticism. The retry loop can dispatch three calls against one reservation. The returned model is never checked.
8. **S05-F01/F02/F03 + S08-F01 (HIGH): the panel cannot support a real return claim.** `delisting_return` is produced but never consumed; a held delisting aborts the experiment or is silently dropped. As-of fundamentals can let an old restatement override a newer period. Provenance is a label: the same synthetic bytes can be relabelled `LIVE`.
9. **S10-F01/F02/F03 (CRITICAL/HIGH): Battle can freeze a tampered result.** The bridge trusts a stage result's self-declared hash and never calls `campaign.status`. The ledger's read-check-write sits outside its lock; two writers produced `seq 0` twice. Family identity omits the strategy state.
10. **S11-F01/F02/F03 (HIGH): memory cannot do its job.** The campaign writes a seven-field Armoury entry with no mechanism, source or blockers. A `CONFIRMED` campaign is recorded as `success=False`, and a single `SUPPORTED_ASSOCIATION` enters `closed_mechanisms`. No campaign calls Jev or a consumer automatically.

## 4. The architectural decisions

The audit makes these decisions. The specification implements them.

1. **One conductor, one programme.** `lab_v1` stays the only campaign conductor. A new append-only **programme registry** records every attempt, dataset use, confirmation use and anchor. The conductor does not gain a rival.
2. **Anchor the run, not every file.** One owner-signed digest over the run root manifest, stored outside the run tree, is the smallest fix that gives tamper evidence. Without an anchor, status says `UNANCHORED`, never `VERIFIED`.
3. **Bind the claim.** A campaign built from a handoff must carry the handoff hash, each card's claim hash and each spec's content hash in the plan, the ledger and the summary. The campaign refuses an experiment that is not the reviewed card.
4. **One provider set, closed transports.** The provider layer constructs Anthropic Messages, OpenAI Responses and Gemini `generateContent` transports itself. A role is required. The returned model must equal the authorised model. The reservation is `(1 + max_retries) × worst case`. A cross-process spend ledger holds the ceiling.
5. **EWC by default, with a persistence gate and a minimum effect.** Use the Lazarus–Lewis–Stock–Watson (2018) equal-weighted cosine estimator with `ν = floor(0.4 T^(2/3))` and a t_ν reference. Minimum 36 IC periods, `ν ≥ overlap`, refuse a persistence of 0.8 or more, and report the minimum detectable effect before the run. Keep the block bootstrap as a secondary method only after it is centred and studentised.
6. **Point-in-time by construction.** Whetstone uses a per-row `ROW_CLOSE` decision clock, purges on `target_realised_at`, requires a horizon and requires `ENFORCED` for any non-synthetic campaign.
7. **Temper V002 declares execution.** The spec declares the signal lag. The engine consumes a terminal return for a delisting, uses a total-return basis and declares cost units. Cost stress is derived from gross and cost series, not rerun. A candidate that fails at 2× cost is `COST_SENSITIVE` and not eligible.
8. **Confirmation is one-use and grade-aware.** Confirmation receives the selection accounting and records its basis. The programme registry makes the confirmation panel one-use. A 10-experiment pilot can produce `EXPLORATORY_CONFIRMED`, never `CONFIRMED`; `CONFIRMED` needs a confirmatory claim grade, adequate power and a bound Level A packet.
9. **Memory is typed and automatic.** `MEMORY_RECORD_V002` carries mechanism, predictor, outcome, population, dataset, blockers, failure class and a reconsideration condition. The campaign writes it, Scout reads it automatically, and Jev advice is evidence-referenced and advisory only.
10. **Archive, do not delete, the historical paths.** Search, Pipeline and Loop V001 remain reproducible. They are labelled `HISTORICAL`, refused as a current research route, and cannot write the live Armoury.

## 5. Readiness

| Status | Count | Criteria |
| --- | --- | --- |
| PASS | **0** | — |
| PARTIAL | **17** | R-01, R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11, R-12, R-13, R-14, R-15, R-16, R-17, R-18 |
| FAIL | **0** | — |
| EXTERNALLY BLOCKED | **1** | R-03 |

`READINESS_REASSESSMENT.md` gives the six-question assessment for each criterion and the exact closure conditions. The previous PASS labels for R-02, R-04, R-05, R-06, R-07, R-08, R-09, R-14, R-16 and R-18 are not supported by the code or by the reproduced evidence.

## 6. The programme

Twenty-five work packages in five waves. The full design is in `FINAL_IMPLEMENTATION_SPECIFICATION.md`; the order and gates are in `IMPLEMENTATION_ORDER.md`.

| Wave | Work | Why first | Effort |
| --- | --- | --- | --- |
| 0 | Contracts and schema registry (WP-00) | Every other workstream needs the versioned names | 3 days |
| 1 | Programme registry, anchors, status re-derivation (WP-01–03) | Integrity of every later result | 2 weeks |
| 1 | Provider set and transports (WP-09–10) | No live intelligence without it | 2 weeks |
| 1 | Inference and Whetstone V002 (WP-13–14) | The first real experiment depends on calibration | 2 weeks |
| 1 | Temper V002, PIT provenance (WP-15–16) | Real panels need delisting and total return | 2 weeks |
| 1 | Filesystem and injection hardening (WP-21–23) | Cheap, and blocks a later rewrite | 1 week |
| 2 | Scout handoff V002, measurement plan, critics (WP-05–07) | Needs the provider and programme contracts | 3 weeks |
| 2 | Selection and confirmation V003 (WP-17) | Needs the accounting and the registry | 2 weeks |
| 2 | Memory and Jev consumption (WP-08, WP-11) | Needs the typed record and the provider set | 2 weeks |
| 2 | Battle integrity (WP-18) | Needs the anchor and the re-derived result | 1 week |
| 3 | Repro, front door, owner journey (WP-19–20) | The surface is stable by now | 2 weeks |
| 3 | Claim grade and error control (WP-04), activation (WP-12) | Needs the whole path | 1 week |
| 4 | Integration acceptance (WP-24) | Only after every workstream passes | 2 weeks |

Total: about 21.6 engineer-weeks, or up to 27 with 25% contingency. The estimate is `ENGINEERING-JUDGEMENT`, not a quote. The critical path is WP-00 → WP-01 → WP-17 → WP-05 → WP-24.

## 7. Cost of the first real work

- **Provider smoke test:** three calls, one per vendor, 256 output tokens and a $1 ceiling each. Actual cost is below $1 total at the published prices. The reservation is larger by design.
- **Scout batch:** six calls (two generation, three critics, one refinement). At Opus 5.5 rates with 30k input tokens and an 8k output cap, about **$1.68**. The worst-case reservation with a 128k output cap is about **$16.08**. The plan must declare the output cap, not rely on the reserve.
- **Intelligence evaluation:** eight arms × 150 cards, with a generation and a critic call per card. At the same assumptions, about **$900–$1,800** including refinement and failures, before rater time. The protocol computes the exact figure from the declared model mix.
- **Data:** external. The realistic routes range from a free institutional WRDS account (if Loughborough sponsors one) to a paid personal panel. `DATA_ACQUISITION_PLAN.md` gives the sequence and the questions to ask. No price is asserted without a vendor page.

## 8. What remains external

- A licensed, delisting-inclusive, point-in-time panel and a named licence.
- The owner's acceptance of the spend and the storage terms.
- Provider credentials and a provider-side hard spend limit.
- Two independent human raters and an adjudicator.
- A named human M review for documentary claims.
- A signed Level A packet for confirmatory claims, with trust outside the checkout.
- Real experiments and a prospective horizon that closes.

After the implementation programme, these are the only things that should remain. The audit does not claim they are resolved now.

## 9. What this audit did not do

It did not implement a fix. It did not call a model, acquire data, accept a licence, draft a human record or run a real experiment. It did not re-run the full guarded suite; it relies on the recorded green CI at the audited commit and on targeted modules. It did not prove that any financial mechanism exists. It did not make Research OS a better researcher. It made the next programme precise.
