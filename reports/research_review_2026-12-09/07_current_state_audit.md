# B. Current-state audit

**2026-12-09. Baseline `d5228607`. The working tree also holds the concurrent agent's staged changes. "Verified" means the lead read the code or a read-only command output.**

## 1. Repository scale

| Metric | Value | Method |
| --- | ---: | --- |
| Python files under `src/` | 370 | `find` |
| Lines of Python | 53,766 | `wc` |
| Test files under `tests/` | 117 | `find` |
| Markdown documents in `docs/` | 283 | `find` (282 indexed + `INDEX.md`) |
| Lines of documentation | about 55,000 | agent count |
| `__main__.py` entry points under `src/research` | 26 at depth 2; 32 including deeper packages | `find` |
| argparse subcommands | 184 | agent count |
| Named human-record schemas (approval, attestation, scope, claims, review) | at least 17 | agent count |
| Modules importing `logging` | 0 | agent count |
| `print(` calls | 279 | agent count |
| Top-level modules in `src/research/` | 96, of which 67 are historical campaign code | agent count |
| Licence file / git tags / pyproject | none / 0 / none | agent count |

Documentation lines roughly equal source lines. The written contract is a major product surface, and it has become a coordination cost.

## 2. Component status

| Component | Code | Status | Verified limits |
| --- | --- | --- | --- |
| **Scout cards and archive** | `src/research/opportunity_scout/` | Implemented, tested offline | MAX_CARDS 4 per batch; 6,000-token batch output; `knowledge_cutoff` is a workflow cutoff, not the model's training cutoff; no external novelty check; no automated GAP lane |
| **Scout generation runner** | `exploratory_v001/` | Implemented offline, one attempt per plan | No live run; one claim per attempt; raw bytes private; owner consent and provider setup outstanding |
| **Scout critics** | `critic_v1/` | Implemented offline, advisory | No human anchors; calibration not established; critics never route |
| **Provider adapters** | `automation_v001/` | Implemented offline, draft history | Codex, Gemini API and Antigravity paths; Antigravity is a permanent refusal; no live run; model identity unverified |
| **Discovery Lab** | `src/research/discovery/` | Implemented, tested | Append-only hash-chained ledgers; M review is human; no live campaign this year; no panel builder |
| **Measurement Gate M** | docs + `discovery/review.py` | Implemented as a checklist | Mechanical blockers only; M passes require a human; designed for documentary claims, not standard factor studies |
| **Quarry** | `src/research/quarry_v1/` | Implemented offline | Import/export contracts; no acquisition; V002 custody path |
| **Source Retrieval** | `src/research/source_v1/` | Implemented offline | One exact-URL HTTPS attempt; 16 MiB per response; redirects refused; never run live |
| **Source Custody** | `src/research/source_custody_v1/` | Implemented offline | One receipt → one package; human claims record per document |
| **Source Search** | `src/research/source_search_v1/` | Implemented offline | Inspects supplied bytes; no dispatcher; overlaps Quarry |
| **Graph v1.1** | `src/research/graph/` | Implemented, tested | Derived read-only view; R3 INCONCLUSIVE; R4 NOT_RUN; catalogue is the durable asset |
| **Jev navigation** | `src/research/jev_navigation_v1/` | Implemented offline | Task builders and a local report; no provider; Memory Navigator passes `ledgers=[]` and sees only the 7-item catalogue; the loop's Jev output has no consumer |
| **Armoury** | `src/research/armoury_v1/` | Implemented | Append-only hash chain; `brief()` does not filter by `hypothesis_id`; each run writes its own memory file; no cross-campaign query |
| **Crucible** | `src/research/crucible_v1/` | Implemented, tested | OLS/LOGIT/DIFF_IN_MEANS; HAC is allowed on panels (defect); `PANEL` is pooled OLS; power is a normal approximation |
| **Whetstone** | `src/research/whetstone_v1/` | Implemented, tested | Walk-forward folds, embargo, train-only scaler; no target-horizon purge; rank-IC t-test assumes independent periods; baseline is the training mean; per-fold tuning is correct but staged |
| **Whetstone model registry** | `whetstone_v1/engine.py` | Implemented | OLS, Ridge, Elastic Net, Random Forest, Extra Trees, HistGradientBoosting; deterministic |
| **Temper** | `src/research/temper_v1/` | Implemented, tested | Equal/inverse-vol/long-only risk parity; flat costs; no weight drift; no capacity; deflated Sharpe is mis-scaled (defect) |
| **PBO** | `temper_v1/pbo.py` | Implemented, tested | Faithful CSCV; refuses short/ragged/degenerate matrices; loop feeds it a mixed cost/portfolio matrix (defect) |
| **Search V001** | `src/research/search_v1/` | Implemented offline | Declared stages, hash-chained journal, resumable; does not enforce stage order; `status` does not re-verify hashes |
| **Pipeline V001** | `src/research/pipeline_v1/` | Implemented offline | Preflight, full-chain rule, PBO and forecast binding; caller-supplied PBO matrix |
| **Research Loop V001** | `src/research/loop_v1/` | Implemented offline | One-approval plan binding; automatic handoff; per-fold tuning; adaptive cost/portfolio search (scientific defect); first candidate stops the loop; no confirmation period |
| **Battle V001** | `src/research/battle_v1/` | Implemented offline | One scalar forecast; one observation after horizon; hash chain; pooled calibration mixes subjects; no thread to strategy state |
| **artifact_v1** | `src/research/artifact_v1/` | Implemented | Good owner primitive; the three stage runners keep local `read_json`/`_write_once` copies |
| **Legacy V1 / Nexus** | `src/research/cli.py`, `src/research/nexus.py`, `phase3d/` | Historical, tested on fixtures | 20-command CLI; `python -m src.research` does not expose the new stages; no live Nexus route |
| **Presentation** | `src/presentation/` | Implemented | Generates README tables and EXP001 figures from canonical records |

## 3. What is concurrent work, not baseline

The following are staged changes by the other engineering agent, not committed at `d5228607`:

- `artifact_v1/runtime.py` (new).
- Whetstone `contract.py`, `engine.py`, `runner.py`, `tuning.py`: per-fold tuning selection and related validation.
- Crucible, Temper and Loop runner changes.
- `phase3d/proof.py`.
- `AGENTS.md`, `docs/loop_v001.md`, `docs/whetstone_v001.md`.
- `tests/test_loop_v1.py`, `tests/test_whetstone_v1.py`, `tests/offline_inventory.json`.

The review treats the per-fold tuning change as the correct fix to a real leakage path, but marks it **staged, not shipped**. No recommendation in this package depends on the staged code remaining unchanged.

## 4. What the tests actually prove

The suite is large (1,597 test methods) and strong on refusal and tamper detection. It proves that the code refuses changed bytes, duplicate results, bad folds, future rows, rank-deficient designs and overwrite attempts. It proves that CSCV matches an independent reference and that noise sits near PBO 0.5.

It does **not** prove:

- that the deflated Sharpe matches the published formula (no golden test);
- that the loop refuses a mixed-cost PBO matrix (it does not);
- that turnover reflects drifted weights (it does not);
- that tuning never reads the outer test window (the staged change adds this; the baseline does not test it);
- that a real point-in-time panel can be built (no panel builder exists);
- that any hypothesis has been through the full chain on real data (none has).

A passed test is a software claim. It is not a scientific claim. The repository says this repeatedly, and the review agrees.

## 5. What the completed experiments actually show

| Record | Outcome | What it establishes |
| --- | --- | --- |
| EXP001 | Complete; SPY timing candidate underperformed passive SPY out of sample | A truthful negative result and a working evaluation spine. It does not establish a method failure in general. |
| EXP002 | Abandoned before freeze | Population and omission-as-zero evidence failed feasibility |
| EXP003 | Closed before freeze | Joint source inception/coverage uncertified |
| EXP004 | Paused | 26 execution gaps unresolved; performance NOT_RUN |
| EXP005 | Abandoned before creation | Inference failed synthetic size calibration |
| EXP006 | Abandoned at identity gate | Historical Item 2.02 population/identity unresolved |
| EXP007 | Closed at source gate | House-only repair failed historical source validation |
| Measurement campaign (F19, SH09, eight families) | No original M pass | Missing data and blocked access do not falsify a mechanism |
| Graph R3 | INCONCLUSIVE, two pairs, potentially unblinded | No graph improvement and no graph null |
| Scout 24 vs 20 comparison | 17.9 vs 22.5 mean | A confounded, single-rater signal that measurement and source feasibility are the weak criteria |

The pattern is consistent: **the repository is good at stopping and bad at finishing**. Six of the seven legacy experiments stopped before a real performance result; EXP001 is the only completed one, and it is an honest negative. That is a good scientific habit, but it is not yet a research system.

## 6. The gap, stated plainly

| Vision need | Current state | Gap |
| --- | --- | --- |
| Generate measurable hypotheses | One memory-free call, 2–4 cards, novelty-oriented | No measurement pass, no archive brief, no failure feedback |
| Acquire real evidence | Document custody with heavy attestations | No panel, no vintages, no delisting returns, no bulk licensed data path |
| Investigate | Correct-looking estimators with a few defects | HAC on panels, pooled "PANEL", weak baseline |
| Predict | Walk-forward with embargo | No purge by label horizon, optimistic IC inference, weak baseline |
| Evaluate portfolios | Quantile backtests with flat costs | DSR bug, mixed PBO matrix, cost-variant search, no confirmation sample |
| Remember | Append-only logs and a Graph | No query, no cross-campaign learning, no effect on Scout |
| Operate | 26+ entry points, three conductors, no logs | No single interface, no portfolio status, no run index |
| Accumulate trust | Many refusals and hashes | No licence, no tags, no packaging, no live evidence |

## 7. Maturity verdict

Research OS is a **well-instrumented prototype of a research method**, not an operational research system. Its scientific controls are stronger than its research throughput. Its documentation is stronger than its data. Its ability to say "no" is stronger than its ability to produce a result worth saying yes to.

That is a solvable position. The next section identifies exactly which parts to keep and which to change.
