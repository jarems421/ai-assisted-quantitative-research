# Implementation order

**The audit does not execute this plan. It is the order for the Freebuff engineering programme.**

## 1. Principle

Fix integrity before capability. A better model on a broken accounting is worse than the current model on a correct one. The order is:

1. Contracts.
2. Programme, anchor and status.
3. Providers and scientific engines.
4. Scout, selection and Battle.
5. Repro, front door and security.
6. Integration.

## 2. Waves and gates

### Wave 0 — Contracts (3 days)

**Work:** W0 (WP-00).
**Gate G0:** every new schema is registered; `safe_relative` and `atomic_write_once` pass; no unregistered schema constant; `python -s -m unittest tests.test_schema_registry_v003` green.

Nothing else starts before G0. A later workstream that invents a field without a schema is refused at review.

### Wave 1 — Integrity and engines (4–5 weeks, 5 parallel workstreams)

| Workstream | Work | Gate |
| --- | --- | --- |
| A | WP-01, WP-02, WP-03 | Programme refuses a reused plan and a reused confirmation panel; anchor detects a re-hashed tamper; status detects a flipped outcome |
| C | WP-09, WP-10 | Deprecated model refused; role required; model identity checked; three attempts reserve three; cross-process ledger |
| D | WP-13, WP-14 | EWC size in band; φ≥0.8 unresolved; ENFORCED keeps test dates; weekend label purged |
| E1 | WP-15, WP-16 | Delisting flows into the portfolio; derived stress equals a real run; relabelled synthetic refused for LIVE |
| H | WP-21, WP-22, WP-23 | Path escapes refused; injection cannot change schema; CI pinned |

**Gate G1:** all P0 tests for A/C/D/E1/H green; 0 open CRITICAL; each work package's named regression fails on the old code and passes on the new.

### Wave 2 — Connection (4–6 weeks, sequential after 2a)

| Step | Workstream | Work | Gate |
| --- | --- | --- | --- |
| 2a | E2 | WP-17 | Selection and confirmation use the same accounting; confirmation panel one-use; PBO split SE; SOFTWARE M refused |
| 2a | F | WP-18 | Tampered result refused; ledger race fixed; family key includes state; stop cannot be resumed |
| 2b | B | WP-05, WP-06, WP-07, WP-08 | Handoff V002 binds claim and spec hashes; stopped source refused; cosmetic refinement refused; memory semantics correct |
| 2c | C | WP-11 | Jev consumes the typed memory record; no second key path |

B starts after E2; C(WP-11) starts after B(WP-08). B and E2 both edit `campaign.py`, so they never run together.

**Gate G2:** 0 open HIGH; integrated Scout→campaign test passes; confirmation basis re-derived; Battle cannot freeze an unverified result.

### Wave 3 — Surface and acceptance (3–4 weeks)

| Workstream | Work | Gate |
| --- | --- | --- |
| G | WP-19, WP-20 | Repro covers V003; unknown schema fails; owner journey runs with commands; LIVE_SURFACE complete |
| I | WP-04, WP-12, WP-24 | Claim grade; provider smoke fixture; 10/50/100 rehearsals; clean checkout; guarded suite; docs index; records corrected |

**Gate G3:** integrated lifecycle, 10/50/100, clean checkout, recovery.
**Gate G4:** guarded suite, public suite, Ubuntu and Windows CI green on the final commit.
**Gate G5:** all 18 readiness criteria have evidence; external ones stay external; 0 open CRITICAL/HIGH.

## 3. Effort

| Workstream | Engineer-weeks | Notes |
| --- | --- | --- |
| W0 | 0.6 | Contracts only |
| A | 2.5 | Programme, anchor, status |
| B | 3.0 | Scout, measurement, critics, memory |
| C | 2.5 | Three transports, routing, budget, Jev |
| D | 2.5 | Inference and Whetstone |
| E | 3.5 | Temper, PIT, selection |
| F | 1.5 | Battle |
| G | 2.0 | Repro, front door |
| H | 1.5 | Security, CI |
| I | 2.0 | Integration and acceptance |
| **Total** | **21.6** | `ENGINEERING-JUDGEMENT`; add 25% contingency |

The critical path: W0 → A → E2 → B → I. The fastest safe calendar with five parallel agents is about 10–12 weeks.

## 4. What can run concurrently

- Wave 1: A, C, D, E1, H. File ownership is disjoint except `campaign.py`: A's run/status patch lands first, then H's `_spec_path` patch. H rebases. A and D both touch `accounting.py`? No: D owns the inference part, A does not touch it. E1 does not touch `campaign.py` or `accounting.py`.
- Wave 2a: E2 and F. E2 needs A+D; F needs A+E1. Disjoint files.
- Wave 2b: B. B needs A, C(WP-09/10) and E2.
- Wave 2c: C(WP-11). It needs B's WP-08.
- Wave 3: G then I. I is the only agent that may edit a file it does not own, and only with a recorded reason.

Do not run two workstreams on `campaign.py`, `driver.py` or `__main__.py` at the same time.

## 5. Stop/go rules

Stop the wave if:

- a P0 gate fails and the fix needs a contract change;
- a test must be weakened to pass;
- a workstream needs a live provider, dataset or human record;
- two workstreams disagree about a contract and the integration agent cannot resolve it within a day.

Do not stop for a MEDIUM finding that is not on the P0 path. Record it and continue.

## 6. Definition of done

1. All 25 WPs merged with their named tests.
2. 0 open CRITICAL and HIGH findings.
3. The integrated lifecycle test passes with real components.
4. 10, 50 and 100 rehearsals pass with `run == planned`.
5. A clean checkout reproduces a 10-experiment campaign with 0 differing.
6. The guarded suite and public suite pass on Ubuntu and Windows.
7. `docs/INDEX.md` is current; `tests/offline_inventory.json` equals the test code.
8. Every readiness criterion has an evidence file and an honest status.
9. The execution boundary still grants nothing.
10. The official records that are false are corrected with a dated note and a link.

## 7. What happens after

The owner performs the external acts: licence, credentials, budget, raters, M review, pilot. The first real work is the 10-experiment pilot in `PILOT_10_EXPERIMENT_PROTOCOL.md`. No engineering programme can replace those acts.
