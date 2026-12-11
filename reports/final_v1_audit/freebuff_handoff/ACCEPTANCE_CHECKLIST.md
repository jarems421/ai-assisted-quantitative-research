# Final acceptance checklist

**Run on the final implementation commit. A checked box needs a command, an output and a commit.**

## G0 — Contracts

- [ ] `SCHEMAS` covers every new schema constant in `src/`.
- [ ] `validate` refuses an unknown field, a missing field and a bad enum.
- [ ] `canonical_bytes` is stable across dict order.
- [ ] `safe_relative` refuses `../`, an absolute path, a UNC path and a junction.
- [ ] `atomic_write_once` leaves no manifest after a simulated crash.
- [ ] `python -s -m unittest tests.test_schema_registry_v003` passes.
- [ ] The contract document is frozen and every owner has it.

## G1 — Integrity and engines

### Programme, anchor, status

- [ ] The same plan hash cannot run twice in one programme.
- [ ] A confirmation panel cannot be used twice for a confirmed claim.
- [ ] A failed or interrupted attempt remains visible.
- [ ] `recover` writes `ABANDONED`.
- [ ] A signed run reports `ANCHORED`; an unsigned run reports `UNANCHORED`.
- [ ] A re-hashed tamper reports `CONTENT_CHANGED`.
- [ ] A flipped stage outcome reports `LEDGER_OUTCOME_MISMATCH`.
- [ ] A changed source spec reports `PLAN_CONTENT_CHANGED`.
- [ ] A failed confirmation reports `CONFIRMATION_FAILED`.

### Providers

- [ ] `gemini-4-argon` is `DEPRECATED` and refused.
- [ ] `gpt-6.2-astra`, `gpt-6.2-sol`, `claude-opus-5-5`, `claude-fable-5-2`, `claude-sonnet-5-5`, `claude-haiku-5-5` and `gemini-4-carbon` are registered with a source and a verification date.
- [ ] A role is required; `role=None` is refused.
- [ ] A reply from a different model is refused and recorded.
- [ ] A caller transport is refused in production; a fixture is labelled.
- [ ] Three attempts reserve three calls.
- [ ] 20 threads stay within `max_calls`.
- [ ] A second process sees the spend ledger.
- [ ] `max_usd` `inf` is refused.
- [ ] An invalid JSON reply leaves a record.

### Inference and ML

- [ ] EWC size is 0.035–0.075 at nominal 0.05 for AR(1) φ 0/0.3/0.6 at T 36/60/250.
- [ ] φ=0.9 returns `UNRESOLVED_PERSISTENCE`.
- [ ] The MDE is computed and stored before the run.
- [ ] `PANEL` uses a within estimator or entity fixed effects.
- [ ] Cluster covariance uses t(G−1) and refuses fewer than 5 clusters.
- [ ] `ENFORCED` keeps every test date in the daily probe.
- [ ] A weekend-crossing target is purged by `target_realised_at`.
- [ ] A negative `minimum_skill` is refused.
- [ ] A 21-day model with a 1-day hold is refused.

### Temper and PIT

- [ ] A held delisting at −35% flows into the portfolio return.
- [ ] A missing terminal return is refused.
- [ ] A split-only series cannot be `TOTAL_RETURN`.
- [ ] A raw price cannot reach Temper.
- [ ] Derived 2× cost equals a real 2× run to 1e-12.
- [ ] A candidate with net(2×) ≤ 0 is `COST_SENSITIVE`.
- [ ] Drawdown on `[0.95, 0.97, 1.0]` is −5%.
- [ ] Relabelled synthetic bytes cannot reach `LIVE`.
- [ ] A restatement of an older period does not change an earlier decision.
- [ ] `DECLARED_ABSENT` builds with `WARN`.
- [ ] A survivorship-free panel passes `MISSINGNESS`.

### Security

- [ ] `../`, `C:\`, UNC, junctions and `E01/e01` are refused.
- [ ] An injected instruction cannot change an output schema.
- [ ] A licensed payload without an owner decision is refused.
- [ ] Audit records contain no body and no credential.
- [ ] Actions are pinned by SHA and permissions are least privilege.
- [ ] `AGENTS.md` is split without deleting a rule.

## G2 — Connection

- [ ] Handoff V002 carries a measurement plan and three spec hashes per card.
- [ ] A campaign built from a handoff carries the handoff hash, the claim hash and the spec hashes in the plan, ledger and summary.
- [ ] An unrelated experiment is refused.
- [ ] One changed spec byte is refused.
- [ ] A stopped source is refused.
- [ ] A cosmetic refinement does not resolve a HARD finding.
- [ ] The evaluation sheet and any seed cannot recover an arm.
- [ ] A failed arm scores zero.
- [ ] A `CONFIRMED` record is not in `prior_failures`.
- [ ] A `SUPPORTED` record is not in `closed_mechanisms`.
- [ ] A second campaign's prompt contains the first mechanism.
- [ ] Selection and confirmation use the same N and σ.
- [ ] A weaker candidate flips when the basis changes.
- [ ] The confirmation panel is one-use.
- [ ] PBO reports splits and split-level SE.
- [ ] A SOFTWARE M record is blocked.
- [ ] Battle refuses a tampered stage result.
- [ ] Two concurrent ledger appends produce distinct `seq`.
- [ ] A family with mixed `strategy_state_hash` is refused.
- [ ] A revision after `STOP_ACCRUAL` cannot resume accrual.

## G3 — Surface

- [ ] `repro` covers V003 and refuses an unknown schema.
- [ ] A tampered V003 tree is `DIFFERS`.
- [ ] A different bound dataset is `DIFFERS`.
- [ ] `reproduce-demo` exits non-zero when no campaign verified.
- [ ] `lab_v1 init` generates every spec from a declared plan.
- [ ] The owner journey runs with `main(argv)` and no Python import.
- [ ] `LIVE_SURFACE.md` classifies every entry point.
- [ ] The README starts with the seven-command path.

## G4 — Full acceptance

- [ ] Integrated lifecycle test passes with real components.
- [ ] 10-experiment rehearsal: `run == planned`, 0 skip, 0 missing.
- [ ] 50-experiment rehearsal: same.
- [ ] 100-experiment rehearsal: same; reservation exact.
- [ ] Clean checkout: 0 `DIFFERS`.
- [ ] Recovery: interrupted, lock, partial, duplicate, tampered, provider fault.
- [ ] Guarded suite green on Ubuntu and Windows.
- [ ] Public suite green.
- [ ] `docs/INDEX.md` current.
- [ ] `tests/offline_inventory.json` equals the test code.
- [ ] 0 open CRITICAL, 0 open HIGH.

## G5 — Readiness and records

- [ ] Every R-xx has an evidence file and a status.
- [ ] R-03 stays `EXTERNALLY BLOCKED`.
- [ ] A PASS has a closure condition met, not a label.
- [ ] The false records in `FINDINGS_REGISTER.md` §14 are corrected with a dated note.
- [ ] The execution boundary still has `execution_permitted: false` and `authorises: []`.
- [ ] The owner has the external action list.
