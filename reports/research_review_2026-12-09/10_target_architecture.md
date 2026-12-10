# E. Research-backed target architecture

**2026-12-09. A target design for the first ~100-experiment campaign and the path beyond it. It keeps the existing scientific controls and removes duplicated orchestration.**

## 1. Principles

1. **One dataset object, one identity.** Every stage consumes the same dataset manifest and hash. A result names the dataset, the claim and the experiment.
2. **One conductor, three modes.** Fixed enumeration, pipeline order and adaptive selection share preflight, stage execution, event chain, summary and status.
3. **One trial ledger.** Every inspected configuration is written before or when it runs. The ledger, not a counter, feeds deflated Sharpe and campaign correction.
4. **One confirmation boundary.** Selection and confirmation use disjoint periods. A candidate is `SELECTED_NOT_CONFIRMED` until one pre-declared confirmation run.
5. **One memory query.** Scout and the conductor read the same typed memory. Model opinions never choose the next experiment.
6. **One front door.** `python -m src.research run|status|report|doctor` and a small number of component groups.
7. **Refuse, do not repair.** Keep the write-once and no-fill rules.

## 2. Layers

```mermaid
flowchart TB
    subgraph U["Interface"]
        CLI["one dispatcher<br/>run · status · report · doctor"]
        IDX["read-only run index<br/>status --all"]
    end
    subgraph C["Conductor"]
        PLAN["campaign plan<br/>one owner hash"]
        EXEC["execution engine<br/>FIXED · PIPELINE · ADAPTIVE"]
        TRIAL["trial ledger<br/>every configuration"]
        CONF["confirmation split<br/>SELECTED_NOT_CONFIRMED"]
    end
    subgraph S["Science core"]
        CRU["Crucible<br/>association"]
        WHE["Whetstone<br/>prediction"]
        TEM["Temper + PBO<br/>portfolio and selection"]
        BAT["Battle<br/>forward freeze"]
    end
    subgraph D["Data plane"]
        REG["dataset registry<br/>vintage · universe · delisting"]
        BUILD["deterministic builder"]
        HASH["dataset hash + manifest"]
    end
    subgraph M["Memory"]
        ARM["campaign memory<br/>typed append-only"]
        Q["deterministic query<br/>subject · budget"]
        CAT["catalogue + graph view<br/>read-only"]
    end
    subgraph A["Artifact core"]
        ART["artifact_v1<br/>hash · strict JSON · create-once"]
    end
    SCOUT["Scout<br/>diverge → measure"]

    SCOUT -->|"measurement-ready card"| PLAN
    PLAN --> EXEC
    REG --> BUILD --> HASH
    HASH --> CRU & WHE & TEM & BAT
    EXEC --> CRU --> WHE --> TEM --> BAT
    EXEC --> TRIAL
    TRIAL --> TEM
    CONF --> EXEC
    CRU & WHE & TEM & BAT --> ARM
    ARM --> Q
    Q --> SCOUT
    Q --> EXEC
    CAT --> Q
    ARM --> ART
    CLI --> EXEC
    CLI --> IDX
    IDX --> ART
```

## 3. Component responsibilities

### 3.1 Data plane (new)

- **Dataset registry**: one JSON manifest per dataset. Fields: dataset id, version, vendor or source, licence, universe, date range, frequency, entity identifier, vintage policy, delisting policy, restatement policy, builder version, SHA-256, known defects.
- **Deterministic builder**: reads raw vintages and writes one analysis panel. It records the mapping from raw file to output row count and rejects unknown columns.
- **Point-in-time layer**: each row carries `available_at` and `vintage`. The builder refuses to use a later vintage for an earlier decision time.
- **Quality gates**: row counts, duplicate keys, missingness by period, entity coverage, extreme returns, split/dividend reconciliation, and a small set of injected defects that the tests must catch.

The data plane is the highest-value addition. Without it, every other improvement is a claim about code.

### 3.2 Research objects

| Object | Owner | Key fields |
| --- | --- | --- |
| Hypothesis | Scout archive | id, version, mechanism, predictor, outcome, units, falsifier, source route, measurement plan, model cutoff |
| Claim | Discovery Lab | claim id, version, object, units, clocks, population, join, omissions, M review |
| Experiment | Campaign manifest | experiment id, hypothesis id, claim id, dataset id, stage specs, variants, trial budget, confirmation period |
| Result | Stage runner | result hash, classification, diagnostics, limitations, `authorises: []` |
| Trial | Trial ledger | configuration id, stage, parameters, status, result hash, parent, failure class |
| Memory record | Armoury | hypothesis fingerprint, stage, classification, failure class, blocker, cost, lineage |

The **hypothesis fingerprint** is the join key across all six. It should be a hash of the mechanism and predictor/outcome definitions, not the prose title.

### 3.3 Science core

Unchanged in role, corrected in detail:

- **Crucible**: one estimator, declared inference, diagnostics, placebo, power. Add panel fixed effects (or rename `PANEL`), refuse HAC outside a single ordered series, add a strong baseline, record the claim hash.
- **Whetstone**: explicit folds, purge by target horizon, embargo, train-only transforms and fitting, per-fold tuning, strong baseline, HAC or block-bootstrap IC inference.
- **Temper + PBO**: quantile portfolios, cost stress, weight drift, capacity cap, correct DSR, one PBO matrix per fixed cost/portfolio rule, complete trial count.
- **Battle**: distribution or quantile forecast plus strategy-state hash, per-subject scoring, counted forecast sets, kill rule.

### 3.4 Conductor

One engine with three modes:

- `FIXED`: run a list of predeclared hypotheses in order (Search behaviour).
- `PIPELINE`: run the full chain, then PBO, then an optional forecast freeze (Pipeline behaviour).
- `ADAPTIVE`: run the loop's declared variants, with a trial ledger and a confirmation split (Loop behaviour, corrected).

Shared responsibilities: manifest validation, dataset hash, stage execution, result verification, event chain, summary, report, status, lock and recovery. One status vocabulary:

`READY · RUNNING · SELECTED_NOT_CONFIRMED · CONFIRMED · STALE_INPUT · ARTIFACT_MISSING · ARTIFACT_CHANGED · STOPPED · COMPLETE · FAILED`

### 3.5 Memory

- **One campaign memory**, typed and append-only. Records carry a stable hypothesis fingerprint, failure class, blocker type, configuration, trial count, cost and lineage.
- **Deterministic query**: `memory.query(fingerprint, tags, budget)` returns prior outcomes, blockers, near-duplicates and closed families. Ranking is lexical plus recency plus requirement overlap. No model score.
- **Query journal**: every query is recorded, so a later reviewer can see what the generator knew.
- **Catalogue and graph**: read-only, cited, no decisions.
- **Jev**: optional deterministic reading aid. Not in the campaign loop. No provider in the default path.

### 3.6 Interface and operations

- One dispatcher with lazy imports.
- `status --all` from a rebuildable run index.
- `doctor` checks Python, dependencies, dataset hashes, writable paths and the offline guard.
- One JSONL run log per command.
- `report` generates the campaign report from canonical records, including nulls, failures and trial counts.

## 4. Data flows

### 4.1 A single experiment

```text
dataset manifest + hash
  → Crucible spec (claim hash, estimator, inference)
  → result (association, diagnostics, limitations)
  → Whetstone spec (features from the claim, target horizon, folds)
  → result (OOS predictions, rank IC, uncertainty, baseline)
  → Temper spec (portfolio rule, costs, borrow, confirmation flag)
  → result (net returns, turnover, DSR, PBO group key)
  → trial ledger entry per configuration
  → memory record
```

### 4.2 A campaign

```text
campaign plan (hypotheses, variants, budget, confirmation period)
  → one owner hash
  → conductor selects the next experiment by declared rule
  → trial ledger grows
  → memory query informs the next selection
  → candidates are marked SELECTED_NOT_CONFIRMED
  → one confirmation run per candidate on the untouched period
  → confirmed results may freeze one Battle forecast
```

### 4.3 Feedback

```text
failures and blockers → memory → Scout brief → next generation
confirmed results → memory → campaign report → owner decision
Battle observation → memory → calibration report
```

## 5. What this architecture deliberately does not include

- A scheduler, bandit or Bayesian optimiser before 100 measured outcomes.
- A portfolio optimiser or factor risk model before a signal survives costs and a benchmark.
- Neural networks, reinforcement learning or online learning.
- A live trading adapter.
- A second experiment tracker, data-versioning tool or workflow server.
- A graph operator expansion before the catalogue proves useful.
- A provider call inside the conductor.

## 6. Migration path

| Step | Change | Risk control |
| --- | --- | --- |
| 1 | Build the dataset registry and one PIT panel | Injected-defect tests; no production result until they pass |
| 2 | Fix DSR, PBO grouping and trial ledger | Golden tests from the papers; old results remain labelled |
| 3 | Add purge, strong baseline and confirmation split | Synthetic leakage tests; preserve old result hashes |
| 4 | Add the thin dispatcher and one campaign mode | Lazy imports; keep component entry points |
| 5 | Add typed memory and query | Append-only; query journal; no model ranking |
| 6 | Add Scout two-stage and `FORGE-M` | Separate arms; blinded two-rater evaluation |
| 7 | Merge conductors | Hash-parity tests; defer if it delays the campaign |
| 8 | Archive historical modules | Import-path tests; no deletion |

The first campaign can start after steps 1–4 and 6. Step 5 is needed for learning across the campaign. Steps 7–8 improve operability and can run in parallel with the campaign.

## 7. Why this is the right size

Every added layer must change a decision inside the 100 experiments. The data plane changes whether an experiment is possible. Correct inference changes whether a result is believable. The trial ledger changes which result survives multiple testing. The confirmation split changes whether a candidate is real. The memory query changes the next hypothesis. The dispatcher changes whether the owner can run the campaign at all.

Portfolio optimisation, CPCV, bandits, factor models and multi-agent ideation do not change a decision at this stage. They are valuable later, and the architecture leaves room for them.
