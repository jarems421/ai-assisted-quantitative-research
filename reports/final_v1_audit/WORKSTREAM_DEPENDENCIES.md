# Workstream dependencies and file ownership

## 1. Workstreams

| ID | Name | Work packages | Branch |
| --- | --- | --- | --- |
| W0 | Contracts | WP-00 | `impl/v1-contracts` |
| A | Programme integrity | WP-01, WP-02, WP-03 | `impl/v1-programme` |
| B | Scout and memory | WP-05, WP-06, WP-07, WP-08 | `impl/v1-scout` |
| C | Providers and Jev | WP-09, WP-10, WP-11 | `impl/v1-providers` |
| D | Inference and ML | WP-13, WP-14 | `impl/v1-inference` |
| E | Portfolio, PIT and selection | WP-15, WP-16, WP-17 | `impl/v1-portfolio` |
| F | Battle | WP-18 | `impl/v1-battle` |
| G | Verification and front door | WP-19, WP-20 | `impl/v1-ops` |
| H | Security hardening | WP-21, WP-22, WP-23 | `impl/v1-security` |
| I | Integration | WP-04, WP-12, WP-24 | `impl/v1-integration` |

## 2. File ownership

No two workstreams edit the same file at the same time. The table is the contract.

| Path | Owner | Notes |
| --- | --- | --- |
| `src/research/artifact_v1/schemas.py` | W0 | New. H may extend only with W0's naming. |
| `src/research/lab_v1/contracts_v003.py` | W0 | New. |
| `src/research/lab_v1/programme.py`, `anchor.py` | A, then I | New. I adds the claim-grade fields in WP-04 after E merges. |
| `src/research/lab_v1/campaign.py` | A, then H, then E, then B, then I | A: `run`/`status`/programme hooks. H: `_spec_path` only. E: `_build_pbo`, `_pbo_screen`, `_confirmation`, `_validate` selection parts. B: handoff validation and plan binding. I: claim-grade fields. Never concurrent. |
| `src/research/lab_v1/ledger.py`, `ops.py` | A | A owns the adaptive row and the abandoned record. G reads `ops.py`, does not edit. |
| `src/research/lab_v1/driver.py` | E | A and D expose functions; E wires them. |
| `src/research/intelligence_v1/operational.py`, `comparison.py`, `evaluation.py`, `rating_io.py` | B | New `rating_io.py`. |
| `src/research/lab_v1/scout.py`, `consumer.py`, `memory.py` | B | |
| `src/research/intelligence_v1/knowledge.py`, `armoury_v1/` | B | |
| `src/research/intelligence_v1/providers.py`, `provider_transport.py`, `spend.py`, `transports/` | C | |
| `src/research/intelligence_v1/jev.py`, `consumers.py`, `lifecycle.py` | C | B does not edit. |
| `src/research/whetstone_v1/` | D | |
| `src/research/crucible_v1/` | D | |
| `src/research/temper_v1/` | E | |
| `src/research/lab_v1/pit.py`, `quality.py`, `eligibility.py`, `dataset.py` | E | |
| `src/research/lab_v1/accounting.py` | D, then E, then I | D: inference fields. E: selection fields. I: claim-grade fields in WP-04. In that order. |
| `src/research/study_readiness_v1/tiers.py`, `lab_v1/investigation.py` | E | |
| `src/research/battle_v1/`, `lab_v1/battle_bridge.py`, `battle_lifecycle.py` | F | |
| `src/research/lab_v1/repro.py` | G | |
| `src/research/lab_v1/__main__.py`, `init.py` | G | A/E/F expose functions; G adds the verbs. |
| `src/research/intelligence_v1/__main__.py` | G, then I | G adds the owner verbs (WP-20); I adds the smoke verbs (WP-12). |
| `src/research/artifact_v1/paths.py`, `write.py` | H | W0 creates `schemas.py` only. |
| `src/research/source_v1/transport.py` | H | UA contact only. |
| `.github/`, `requirements*.txt`, `AGENTS.md`, `.gitignore` | H | AGENTS split; no rule deleted. |
| `docs/`, `README.md`, `tests/offline_inventory.json` | G then I | G adds live-surface docs; I updates the index and inventory at the end. |

## 3. Dependencies

```
W0 ──► A ──► E(selection) ──► B(handoff) ──► I
 │      │
 │      ├─► C ──► B(memory/Jev) ──► I
 │      ├─► F ──► I
 │      └─► G ──► I
 ├─► D ──► E
 ├─► E(Temper/PIT) ──► F
 └─► H ──► I
```

- **W0** must merge before any other branch starts.
- **A** must merge before B, E(selection), F and G need the programme and status contracts.
- **C(WP-09/10)** must merge before B. **C(WP-11)** starts only after B's WP-08 merges.
- **D** must merge before E(selection) finalises the accounting.
- **E(Temper/PIT)** must merge before F freezes a real state.
- **G** must wait for A, C, D, E and F.
- **I** is last.

## 4. Concurrency

**Wave 0 (1 agent):** W0.

**Wave 1 (5 agents):** A, C(WP-09/10), D, E(Temper/PIT), H. Disjoint files except `campaign.py` (A, then H) and `accounting.py` (D). H's `_spec_path` patch is applied after A's run/status patch; H rebases. E's wave-1 work does not touch `campaign.py` or `accounting.py`.

**Wave 2a (2 agents):** E(selection, WP-17), F. E needs A+D. F needs A+E(Temper/PIT). `campaign.py` is E's.

**Wave 2b (1 agent):** B. B needs A, C(WP-09/10) and E(selection); `campaign.py` is free after E2.

**Wave 2c (1 agent):** C(WP-11). It starts only after B's WP-08 merges.

**Wave 3 (2 agents):** G, then I. G needs every contract. I (WP-04, WP-12, WP-24) needs G.

A workstream may not start a wave-2 task before the wave-1 dependency is merged into `development/v1-implementation`.

## 5. Contract freeze

- W0 freezes the schema names and fields in `INTERFACE_AND_SCHEMA_CONTRACTS.md`.
- A later workstream that needs a field change raises it to the integration agent. The integration agent updates the contract document and notifies every owner. No silent field.
- A contract change after a branch has started requires a rebase of that branch and a re-run of its tests.

## 6. Conflict rules

1. If two workstreams need the same function, the owner of the file implements it; the other calls it.
2. If a test fails because another workstream changed a shared schema, the integration agent decides which side is wrong. Do not change the test to match a bug.
3. If a branch needs a file it does not own, it opens a request in the tracking register. It does not edit the file.
4. If a finding is discovered outside the workstream's scope, it goes in the report as `CROSS-COMPONENT`; it does not become an unplanned edit.
5. No workstream edits `AGENTS.md` except H, and H only splits it. I may add a correction note after H.

## 7. Merge rule

- Each workstream opens a draft PR to `development/v1-implementation`.
- The integration agent reviews the diff, the tests and the evidence.
- A merge requires: named tests green, no open CRITICAL, no weakened test, inventory updated.
- No merge to `main`. No force push. No rewrite of a historical document.

## 8. Escalation

Stop and report if:

- a contract cannot be met without a change to a frozen schema;
- a test passes only after weakening it;
- a fix requires a live provider, credential, dataset or human record;
- a workstream needs to edit a file it does not own;
- a calibration cannot meet the stated band without tuning.
