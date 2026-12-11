# Challenge resolution

**Three independent challengers re-ran the highest-risk claims. This document records what survived, what changed and what the principal rejected. The challengers did not vote; the principal decided.**

## 1. Challenge C1 — Scout, models and providers

**Verdicts:** 18 claims tested; 16 confirmed, 1 partly true, 1 refuted. One confirmed claim needed a correction (a cosmetic refinement must change a non-whitespace character).

**Refuted.**

- "Activation is one authorisation record plus one environment variable." There is no vendor transport, one role cannot serve generation and criticism, and the default `max_usd=$1.00` refuses one Opus call at the list price. **Resolution:** the claim is false; WP-09/10/12 replace it.

**Partly true.**

- Jev's two paths were read but not run end to end. **Resolution:** WP-11 builds one path; the TypeSafe path is `HISTORICAL`.

**Missed by the specialists, accepted by the principal:**

- With no reported usage, the default token ceiling fails on call two.
- The retry loop can dispatch three calls against one reservation.
- A Scout card cannot honestly supply `comparison_family` or `review_tier`; the demo gives two cards one family and one spec triple.
- The consumer writes `campaign.json` before the campaign check, so a failed build blocks a retry.
- The registry's Argon entry is stale; AI Studio reroutes to Carbon on 2026-12-15, while Vertex lists Argon GA.

**Recommendation changes accepted:**

1. Do not make a new PROBE model stage or handoff V002 the **first** fix. Bind the existing `measurement_plans`, hash the specs, add `card_sha256` and `batch_sha256`, and require an investigation handoff for non-synthetic fixtures. **Resolution:** WP-05 does this first; the deterministic probe is a validation step, not a new generation stage.
2. Add a `ProviderSet`; make `role` required; check the returned model. **Resolution:** WP-09.
3. Reserve `1 + max_retries`; declare a per-call output cap; add a cross-process spend ledger. **Resolution:** WP-10.
4. Registry V002 must record the API surface and deprecation. **Resolution:** WP-09.
5. Keep three critics as an arm, not a proven default. **Resolution:** the default keeps three critics because the measurement critic catches the central defect; the evaluation tests their marginal value. This is a principal decision, not a consensus.

## 2. Challenge C2 — Inference, DSR and confirmation

**Verdicts:** 13 claims; 7 confirmed, 3 partly true, 3 refuted.

**Refuted.**

1. "The demo's `CONFIRMED` label is invalid under the campaign's own rule." The label survives under the correct N=3/σ=0.6559 accounting (DSR 0.9597, above 0.95). What is invalid is the **record**: it reports N=23 with `NULL_ESTIMATOR_APPROXIMATION` (DSR 0.9986), omits the basis, and `status` verifies it. A weaker candidate would flip. **Resolution:** S09-F01 is restated: the record and the basis are the defect; the label is not necessarily wrong. Severity stays CRITICAL because the record can misstate a confirmation.
2. "The demo's IC series are long enough for the claimed inference." Selection has 38 periods, confirmation 24. At 38, EWC power for IC 0.05 is ~15–18%, MDE 0.136; at 24, MDE 0.171. **Resolution:** the pilot is `EXPLORATORY` and must report the MDE; no absence claim.
3. "The HAC-versus-EWC difference is academic." On one dataset HAC(3) gives p=0.0358 and `INCREMENTAL_SKILL_SUPPORTED`; EWC gives p=0.0809. Same data, different conclusion. **Resolution:** that is a reason to use the calibrated method, not to keep the uncalibrated one.

**Partly true, accepted with correction:**

- The 20.1% at T=24 is lag-dependent; at lag 8 it is 16.1%. The defect stands.
- The 15.5% block-bootstrap figure is two-sided; the shipped positive-only classifier is 6.4% at T=60, still 14.2% at φ=0.9. The block bootstrap is not a null test as shipped.
- EWC size is 5.0–7.3% (8.1% under MA(4) at 24). **Resolution:** raise the floor to 36 and require `ν ≥ overlap`.

**Recommendation changes accepted:**

1. Pass the accounting into confirmation; record the basis; make the declared count the primary N.
2. Add programme-level error control.
3. Use dynamic PBO S and a 0.2 confirmation gate.
4. Add an IC-period and MDE gate to the pilot.
5. Mark R-04, R-05, R-06, R-07 and R-09 `PARTIAL`.

## 3. Challenge C3 — Security and adaptive orchestration

**Verdicts:** 16 items; 9 upheld, 3 re-graded, 1 split, 1 partly refuted, 1 not independently challenged, 1 new (C3-F01).

**New finding, accepted as CRITICAL:**

- **C3-F01.** `campaign.status` verifies the ledger **count**, not its **outcomes**. A flipped `EXP-C TEMPER FAIL` to `PASS`, with a recomputed chain, returned `VERIFIED`. This is the most direct scientific-integrity defect in the audit. **Resolution:** WP-03.

**Re-graded:**

- S13-F02 (no programme registry): CRITICAL for programme integrity, HIGH for a single pilot. **Resolution:** the register keeps CRITICAL and notes the split.
- S13-F04: HIGH for model identity, MEDIUM for `role=None`. **Resolution:** keep HIGH; the identity check is the defence against an alias.
- S13-F05 (any env var as a credential): MEDIUM. **Resolution:** accepted; WP-09 allowlist.
- S13-F08 (unauthorised review records): MEDIUM exploratory, HIGH documentary. **Resolution:** keep HIGH for a documentary claim; WP-17.
- S13-F09 (`AGENTS.md` truncation): HIGH. **Resolution:** accepted; WP-23.
- S12-F05 (`status` VERIFIED after a spec edit): downgraded to MEDIUM. **Resolution:** keep HIGH. `status` is the only verifier; a false `VERIFIED` is a scientific-integrity failure even without a remote attacker.

**Partly refuted:**

- S13-F07's campaign-id part. The experiment-id and spec-path part stands. **Resolution:** WP-21 covers the path and case issues; the campaign-id claim is dropped.

**Not independently challenged:**

- S12-F02/F03/F06–F10 and S04-F02/F03/F05. **Resolution:** the principal read the code and accepted them; they are in the register with their original severity.

**Smallest fix set accepted for the pilot:**

1. One owner-signed anchor per accepted run, with `ANCHORED`/`UNANCHORED`.
2. A ledger-to-result cross-check in `status`.
3. Required role, returned-model check, `(1+retries) × worst` reservation.
4. Handoff-to-experiment spec hashes.
5. A programme registry keyed by owner-assigned ids.
6. Casefold and relative-only paths.

**Deferred:** transparency logs, per-artifact signatures, a database registry, a remote attestation service.

## 4. Decisions the principal made against a specialist

| Question | Specialist | Challenger | Principal |
| --- | --- | --- | --- |
| Is the demo `CONFIRMED` label invalid? | Yes (S09) | No; the record is invalid | The record and basis are the defect; the label is not necessarily wrong. Fix the record. |
| Is the 24-period floor acceptable with HAC? | No, but kept | No | Remove it; T≥36, EWC, persistence gate. |
| Is a new PROBE stage the first fix? | Yes (S01A) | No; bind first | Bind first; the probe is deterministic validation, not a new model stage. |
| Is three critics a proven default? | Yes (S01A) | Only an arm | Default keeps three because the measurement critic is necessary; the evaluation tests marginal value. |
| Is the 23.2% monitoring figure a fact? | Recorded | Design-specific | Remove the figure; report the measured range and the design. |
| Is S13-F02 CRITICAL? | Yes | HIGH for one pilot | CRITICAL for the programme; the pilot scope is noted. |
| Is S12-F05 MEDIUM? | HIGH | MEDIUM | HIGH: a false `VERIFIED` is a scientific-integrity failure. |

## 5. What the challenges changed in the package

- The confirmation finding is stated as a record/basis defect, not a label defect.
- The inference floor is 36, not 24; EWC is the default with a persistence gate.
- The handoff binding is the first Scout fix; the probe is not a model stage.
- The provider layer is a `ProviderSet` with closed transports, not a caller callable.
- The PBO gate is 0.2 for confirmation, not 0.5.
- The pilot label is `EXPLORATORY_CONFIRMED`, not `CONFIRMED`.
- `status` re-derives outcomes, not counts.
- The monitoring claim is descriptive only.
- The programme registry is the smallest fix for cross-campaign reuse.

## 6. What remains unresolved

- The EWC calibration at 30–42 periods.
- A head-to-head persistence test between EWC and a dependence-aware DSR.
- A PBO S simulation on realistic matrices.
- Whether a real panel's dependence matches the synthetic processes.
- Whether three critics improve the measurement-ready rate.
- Whether memory improves it.

These are the objects of the implementation acceptance and the evaluation. They are not settled by this audit.
