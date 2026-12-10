# Architecture, usability and operational efficiency

**Research OS review · 2026-12-09 · baseline `d5228607da0ae7f410a7440422db62aa6b680ef7` · read-only review**

This report covers component boundaries, duplication, operational cost and the interface the owner must use. It proposes a smaller front door and one artefact owner. It does not propose a rewrite.

The tree also holds uncommitted work by the concurrent engineering agent: `artifact_v1/runtime.py`, changes to the Crucible, Whetstone, Temper and Loop runners, `tests/offline_inventory.json` and `AGENTS.md`. All measurements describe that tree at about 23:00 on 2026-12-09, not a clean commit.

## 1. Measurements

| Metric | Value | Method |
| --- | ---: | --- |
| Python files under `src/` | 370 | `find` |
| Lines of Python | 53,766 | `wc` |
| Mean file size | 145 lines | computed |
| Test files / lines / declared methods | 117 / 21,923 / 1,597 | `find`, `grep` |
| Markdown documents in `docs/` | 283 | 282 indexed + `INDEX.md` |
| Lines of documentation | 55,042 | computed |
| Doc lines per source line | 1.02 | computed |
| CLI entry points (`__main__.py`) | 32 | `find` |
| `argparse` subcommand definitions | 184 | `grep add_parser` |
| Distinct quoted `*_Vnnn` schemas | at least 32 | `grep` |
| Human-record schemas (approval, attestation, scope, claims, review) | at least 17 | `grep` |
| Files importing `hashlib` | 109 | `grep -rl` |
| Exclusive-create sites | 66 | `grep` |
| `.lock` references | 54 | `grep` |
| Canonical-JSON definitions or `sort_keys` calls | 45 | `grep` |
| Modules importing `logging` | 0 | `grep -rl` |
| `print(` calls | 279 | `grep` |
| Top-level modules in `src/research/` | 96 | `ls` |
| Those matching a historical campaign family | 67 | `grep -cE` |
| Commits in 90 days / authors | 376 / 1 | `git log` |
| Git tags / licence file | 0 / none | `git tag`, `ls` |
| Packaging files (`pyproject`, `setup`, `Makefile`) | none | `ls` |
| Import: `src.research.cli` / `loop_v1` / `temper_v1` | 0.51 / 0.82 / 0.39 s | `time` |
| One test module (`tests.test_crucible_v1`) | 5.8 s | `time` |

Two ratios matter. Documentation equals code: 55k doc lines against 54k source lines. The written contract, not the code, is the main product. And the interface has grown faster than its users: 32 entry points for one author. That is the central usability finding.

## 2. Verified current state

### 2.1 The artefact owner is good

`src/research/artifact_v1/__init__.py` is small and strict. `out_path` refuses symlinks, junctions and private directories. `read_json` refuses duplicate keys, non-finite numbers and invalid JSON. `write_once` uses exclusive create, checks byte equality on repeat and calls `fsync`. `hash_file` streams. `runtime.py` gives a subprocess-free platform label.

This is the scientific spine in code: one byte identity per artefact, one refusal if the bytes differ.

### 2.2 Adoption is partial, and that is the main duplication risk

`artifact_v1` is imported by the Crucible, Whetstone, Temper, Loop, Pipeline, Search and PBO runners and by `phase3d/proof.py`. But the three stage runners import only `artifact_v1.runtime.platform_label`. They keep local copies:

| File | Local helpers | Lines |
| --- | --- | --- |
| `crucible_v1/runner.py` | `read_json`, `_write_once` | 41, 48 |
| `whetstone_v1/runner.py` | `read_json`, `_write_once` | 35, 50 |
| `temper_v1/runner.py` | `read_json`, `_write_once` | 36, 51 |

`AGENTS.md` says shared create-once writes, hashing and strict JSON reads live in `artifact_v1`, and that Search, PBO and the pipeline must use that owner. That is true for the conductors, not for the stages they call.

The copies are similar but not identical: each uses its own error class and its own strict-JSON wrapper. A change to newline normalisation, key order or duplicate-key policy can drift between the stage that writes `result.json` and the loop that re-verifies it. That is a hash-integrity risk, not style.

### 2.3 Four orchestration layers, three status vocabularies

1. **Legacy experiment CLI.** `src/research/cli.py` has 20 commands. `python -m src.research` runs this path. Its help does not list Crucible, Whetstone, Temper, Search, Pipeline or Loop.
2. **Operator V001.** `src/research/operator/` is 2,496 lines; `profile.py` alone is 915.
3. **Search and Pipeline.** Search runs declared hypotheses. Pipeline calls Search, then PBO, then a Battle freeze. Together 570 lines of runner plus 304 of contract.
4. **Loop V001.** 672 lines. It calls the three stages directly and does not call Search.

The three conductors total about 1,200 lines of runner code. Pipeline and Loop both reproduce preflight, stage sequencing, summary writing, report writing and event binding. Their status names differ: `STALE_INPUT` and `ARTIFACT_MISSING` versus `ARTIFACT_CHANGED`, plus lock errors in Armoury and Battle. A portfolio of 100 runs needs one status model.

### 2.4 Entry points and verbs are inconsistent

| Component | Verbs |
| --- | --- |
| Crucible, Whetstone, Temper | `plan`, `run`, `verify`, `demo` |
| Search | `run`, `status` |
| Pipeline, Loop | `check`, `run`, `status` |
| Battle | `freeze`, `observe`, ledger checks |
| Armoury | `append`, `brief`, `verify` |
| Scout scan | `configure`, `scan` |
| Operator | `plan`, `run`, `continue`, `status`, `report` |

A user cannot guess the verb. They must read eight documents.

### 2.5 Observability is absent

There is no logging module in `src/` and no event log outside per-run artefacts. Output is 279 `print` calls. Each conductor writes its own `events.jsonl`, with different formats and no cross-run query. Per-run `status` is good. It cannot answer: which runs are stale, which failed, which wait on a horizon, and what the last 20 experiments cost.

### 2.6 Onboarding is under-engineered

A clean clone needs Python 3.11+, four requirements files in the right order, and repo-root execution (`python -m src.research...`). Two runners add `tests/` to `sys.path` directly. The full suite needs ignored private originals. Direct dependencies are pinned; there is no transitive lock. The hashes protect the science, but the environment that produced a hash is not itself locked.

For one owner on one Windows host this cost is low. It becomes high for a second operator, a reviewer or an agent.

### 2.7 Positive findings

- Layer direction is mostly clean: `src/research` imports `src.nexus` six times and `src.presentation` once, inside a `cli.py` branch. No stage/presentation cycle.
- The offline guard is strong: an audit hook denies network, subprocess, private reads and writes outside scratch. 918 selected tests pass on Windows and 893 on Linux, per `docs/offline_ci_hardening.md`.
- The artefact and lock design is honest. It refuses rather than repairs.

## 3. Duplication and complexity

**F1. Three create-once implementations and 45 canonical-JSON sites.** `canonical()` is defined in `spec.py`, `custom_signals.py` and `sec_pilot/parsing.py`; `graph/ai_review.py` has its own `canonical_sha256`. `docs/offline_ci_hardening.md` warns against one global serialiser because line endings are context-specific. That is reasonable for the Graph closure, whose implementation hash depends on its bytes. It does not justify four live copies of the same primitive. Rule: one canonicaliser for new artefacts; frozen copies only where a hash depends on old bytes.

**F2. Three conductors, about 1,200 lines.** Pipeline calls `search_v1.controller`; Loop has its own `_stage()` that plans, runs and verifies a module. Both write `summary.json`, `report.md`, an event chain and a source record. Both validate a manifest and refuse a changed dataset. The split is not accidental — fixed order versus adaptive — but they share most of their preflight and output contract, and they already use different status names.

**F3. Ninety-six top-level modules, 67 historical.** `exp004_*` (19), `item202_*` (18), `congress_*` (5), `house_*` (4), plus FDA, procurement, merger and phase scripts. These are frozen evidence code and must not be deleted: they produced hash-bound reports and some tests use them. They still sit in the live namespace and make "what is live?" a research question.

**F4. Largest files.** `graph/pilot.py` 1,348; `graph/ai_review.py` 1,005; `operator/profile.py` 915; `automation_v001/pipeline.py` 751; `source_v1/retrieve.py` 725; `loop_v1/runner.py` 672; `exploratory_v001/runner.py` 629; `graph/operators.py` 614. Eight files exceed 600 lines.

I did not compute cognitive complexity. Measure only these eight first. The metric is contested: a 2023 empirical study found it predicts understandability about as well as traditional measures. File size and change frequency are cheaper and more honest.

**F5. Configuration debt.** The loop manifest binds a dataset hash, three stage templates, model variants with tune grids, portfolio variants, cost variants and seven rules. The owner writes this JSON by hand. `check` returns a plan hash, but it does not scaffold a missing field or explain a type error in the owner's terms.

**F6. Approval surface.** At least 17 named human-record schemas exist, each with its own validator and document. Many are frozen and hash-bound, so they cannot be merged now. But the owner must learn a different record per gate. One envelope with a `kind` field is a P2 change, after the campaign.

**F7. Documentation is a coordination cost.** 283 documents, 15 areas, 33 owner-decision documents. The index and search are good. But "what is live?" returns 282 summaries, many saying PROPOSED, NOT ACTIVE or unauthorised. The repo needs one generated "live surface" page, not more prose.

## 4. Gap to the vision

| Vision need | Current state | Gap |
| --- | --- | --- |
| One approval per campaign | Loop has one hash confirmation | Works, but only for Loop; other paths have their own gates |
| 100 experiments | Loop caps at `max_experiments` and runs sequentially | No portfolio view, scheduler, parallel run or cost roll-up |
| Reproducible evidence | Byte hashes, create-once, verify | Partial: stage writers bypass the shared owner |
| Accumulated memory | Armoury JSONL, Graph, docs | Per-run memory; no cross-run query |
| Efficient operation | 32 entry points, 3 status vocabularies, 0 logs | High manual cost per campaign |
| External credibility | No licence, no tags, no packaging | FAIR R1.1 (licence) fails today |

## 5. External research

| Source | Date | Finding | Relevance | Limitation | Type |
| --- | --- | --- | --- | --- | --- |
| Sculley et al., [Hidden Technical Debt in ML Systems](https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf) | 2015-12 | Names glue code, pipeline jungles, configuration debt, dead experimental paths | Matches 96 modules, four conductors, hand-written JSON | Google-scale experience, no controlled study | Industry experience |
| Sculley et al., [High-Interest Credit Card of Technical Debt](https://research.google.com/pubs/archive/43146.pdf) | 2014-11 | Obsolete experimental paths interact; re-examine and remove | Supports quarantining historical modules | Same | Industry experience |
| Sandve et al., [Ten Simple Rules](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003285) | 2013-10-24 | Record how each result was produced; archive tool versions; version scripts | Confirms hash-and-verify; flags the missing environment lock | Guidance | Methodology |
| Wilson et al., [Good Enough Practices](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1005510) | 2017-06-22 | One driver script; eliminate duplication; keep raw data | Supports one dispatcher and the archive split | Small-team scope | Guidance |
| Wilkinson et al., [FAIR Principles](https://www.nature.com/articles/sdata201618) | 2016-03-15 | R1.1 licence, R1.2 provenance, F1 persistent identifier | Provenance strong; licence and persistent IDs absent | Not enforced | Standard |
| [DVC Data Pipelines](https://doc.dvc.org/start/data-pipelines/data-pipelines) | accessed 2026-12-09 | `dvc.yaml`/`dvc.lock` give reproducible stages and caching | Confirms declared pipelines and locks | Another source of truth | Tool docs |
| [Kedro + DVC](https://docs.kedro.org/en/stable/integrations-and-plugins/dvc) | accessed 2026-12-09 | Each dataset must be added by hand; code and parameters not tracked explicitly | Shows DVC would not replace byte binding | Vendor docs | Tool docs |
| [Prefect](https://docs.prefect.io/orchestration) | accessed 2026-12-09 | State tracking, retries, resume from last success | The missing operational layer for 100 runs | Server/cloud surface | Tool docs |
| [ZenML: Dagster vs Prefect](http://www.zenml.io/blog/dagster-vs-prefect) | 2026-07-22 | Dagster is asset-first with lineage and staleness | Asset/stale model matches artefacts | Vendor comparison | Secondary |
| Winters et al., [Software Engineering at Google, ch. 16](https://abseil.io/resources/swe-book/html/ch16.html) and [21](https://abseil.io/resources/swe-book/html/ch21.html) | 2020 | One Version; monorepo; dependency policy | Supports one pinned dependency set | Google-scale | Industry experience |
| Campbell, [Cognitive Complexity](https://www.sonarsource.com/docs/CognitiveComplexity.pdf) | 2023-08-30, v1.7 | Measures control-flow understandability | Useful for the eight large files | Definition, not validation | Metric spec |
| [Empirical evaluation of Cognitive Complexity](https://www.sciencedirect.com/science/article/abs/pii/S0164121222002370) | 2023-03 | Predicts understandability about as well as traditional measures | Argues against a new gate on faith | One study | Empirical |
| [Hypothesis](https://hypothesis.readthedocs.io/) | accessed 2026-12-09 | Property-based tests with shrinking | Fits canonical JSON, hashing and matrix invariants | Learning cost; slower | Tool docs |
| [Property-Based Testing in Practice](https://dl.acm.org/doi/10.1145/3597503.3639581) | 2024-04 | Strong on complex code; writing properties is hard | Use on core primitives only | One company, interviews | Empirical |
| [mutmut](https://github.com/boxed/mutmut) | accessed 2026-12-09 | Mutation testing; Windows starts a process per mutant | Scoped use on `artifact_v1` | Slow; equivalent mutants | Tool docs |
| [Workflow-ready software](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1009823) | 2022-03-24 | Byte-level reproducibility via checksums and consistent serialisation | Supports the existing hash design | Guidance | Methodology |

## 6. Alternatives

| Option | Benefit | Cost | Verdict |
| --- | --- | --- | --- |
| Dagster, Prefect or Temporal | Durable state, retries, lineage UI, scheduling | Server or cloud surface, second authority, new failure modes | **DEFER.** Revisit at more than one operator or host, or parallel campaigns. |
| DVC | Standard data and pipeline versioning | Manual tracking; duplicates byte hashes | **REJECT.** Current binding is stronger here. |
| MLflow or W&B | Tracking UI and metric comparison | Second authority; schema mismatch | **REJECT** now. A read-only index gives most of the value. |
| Click or Typer | Less CLI boilerplate | New dependency; project rule | **REJECT.** Use `argparse` with one dispatcher. |
| Keep 32 entry points | No migration risk | 32 mental models; hard to document | **REJECT.** |
| Keep three conductors | Each matches a contract | Drift and duplicated sequencing | **REJECT** long term; migrate with hash-parity tests. |
| Read-only run index | One status view; portfolio queries | 3–5 days | **ACCEPT.** |
| Packaging and one lock | Onboarding and environment reproduction | 1–2 days | **ACCEPT**, minimally. |

## 7. Recommendations

Priorities: **P0** before the 100-experiment campaign; **P1** before or during initial validation; **P2** after first results; **P3** later.

### REC-ARCH-1 — One command surface (P0)

**Current.** 32 entry points; `python -m src.research` runs the legacy 20-command CLI.
**Proposed.** One dispatcher with groups `run`, `status`, `report`, `doctor`, `scout`, `source`, `memory`, `experiment`. Stage modules keep their entry points for tests. The documented path is:

```text
python -m src.research run     --plan campaign.json --out runs/X --owner NAME --confirm <hash>
python -m src.research status  --out runs/X
python -m src.research status  --all
python -m src.research report  --out runs/X
python -m src.research doctor
```

**Benefit.** One interface to learn and document. **Cost.** 3–5 days. **Risk.** Import cycles if the dispatcher loads every stage eagerly; use lazy imports. **Validation.** A test that every entry point is reachable through the dispatcher.

### REC-ARCH-2 — Finish `artifact_v1` adoption in the three stages (P0)

**Current.** Local `read_json` and `_write_once` in Crucible, Whetstone and Temper.
**Proposed.** Use `artifact_v1.read_json` and `write_json_once`, with a thin wrapper for stage error types. Keep frozen Graph canonicalisation where its hash depends on the bytes.
**Benefit.** One newline, duplicate-key and symlink policy; removes hash drift between stage result and Loop verifier. **Cost.** 1–2 days. **Risk.** Exact error strings in tests. **Validation.** Golden hash fixtures before and after; byte equality.

### REC-ARCH-3 — One conductor with three modes (P1)

**Current.** Search, Pipeline and Loop each sequence stages and write a summary.
**Proposed.** One engine with `FIXED`, `PIPELINE` and `ADAPTIVE` modes. Shared preflight, manifest validation, stage execution, event chain, summary, report and status.
**Benefit.** Removes about 1,200 lines of duplicated sequencing and three status vocabularies. **Cost.** 1–2 weeks. **Risk.** Frozen output formats; use hash-parity fixtures, and defer until after the first campaign if time is short. **Validation.** Existing Pipeline and Loop tests pass unchanged; identical summary hashes on synthetic fixtures.

### REC-ARCH-4 — Read-only run index and `status --all` (P1)

**Current.** Per-run status only.
**Proposed.** A derived SQLite or JSONL index: run id, mode, approval hash, stage, last event, stale/missing flag, horizon, trial count. It is never authoritative and can be rebuilt.
**Benefit.** The operational answer for 100 runs. **Cost.** 3–5 days. **Risk.** Index drift; rebuild from artefacts and flag a stale index. **Validation.** Rebuild equals scanned result; tampering shows `STALE_INPUT`.

### REC-ARCH-5 — Configuration scaffolding (P1)

**Current.** Hand-written manifest, three templates and variant lists.
**Proposed.** `research plan --template loop > loop.json` with explicit `UNKNOWN` fields; `check` reports missing fields as a numbered list, not a trace.
**Benefit.** Cuts the most common failure mode. **Cost.** 2–3 days. **Risk.** Templates fossilise; generate them from the live contract. **Validation.** Clone to `check` pass in under 15 minutes.

### REC-ARCH-6 — Quarantine historical campaign code (P1)

**Current.** 67 of 96 top-level modules are historical.
**Proposed.** Move them to `src/research/archive/` with a README mapping each family to its report and commit. Keep reproduction commands. Do not delete or rewrite.
**Benefit.** About 30 live top-level modules; a legible surface. **Cost.** 1 day plus test updates. **Risk.** Import paths in tests and reports. **Validation.** Public suite and offline inventory pass.

### REC-ARCH-7 — Minimal packaging and environment lock (P1)

**Current.** No `pyproject.toml`, lock or tag; four requirements files; repo-root only.
**Proposed.** Add `pyproject.toml` (metadata, Python floor, tool config), a generated lock, and a `Makefile` with `setup`, `check`, `test`, `docs`, `demo`, `clean`. Tag the campaign baseline.
**Benefit.** Reproducible onboarding for a second operator or agent. **Cost.** 1–2 days. **Risk.** Editable-install assumptions; keep `python -m` working. **Validation.** Clean clone reaches `make check` on Windows and Linux.

### REC-ARCH-8 — Licence decision and release tags (P1, owner act)

**Current.** No `LICENSE`; 0 tags; README says public visibility grants no redistribution rights.
**Proposed.** The owner chooses a licence and tags the baseline. FAIR R1.1 requires a clear licence, and an untagged commit cannot be cited reliably.
**Benefit.** Legal clarity and citability. **Cost.** Hours. **Risk.** This is an owner legal decision; assistants must not choose a licence. **Validation.** `LICENSE` exists and is linked; `git tag` lists the baseline.

### REC-ARCH-9 — One structured run log (P1)

**Current.** 0 logging modules, 279 prints, per-run formats.
**Proposed.** The dispatcher appends one JSONL record per command: timestamp, command, argument hash, run id, exit, duration, artefact hashes. No secrets.
**Benefit.** Observability and cost accounting without OpenTelemetry. **Cost.** 2 days. **Risk.** Sensitive paths; reuse the private-path refusal. **Validation.** Every command emits one record; a scan finds no key material.

### REC-ARCH-10 — Property-based tests for core invariants (P2)

**Current.** 1,597 example-based tests.
**Proposed.** Add Hypothesis as a dev-only dependency for `canonical`, `write_once`, `read_json` and the PBO matrix validator. Add a scheduled, scoped mutmut run on `artifact_v1`.
**Benefit.** Finds edge cases in the code that protects every hash. **Cost.** 2–3 days. **Risk.** Slow tests; keep them in the dev suite. **Validation.** Mutation score above an agreed floor; no runtime dependency added.

### REC-ARCH-11 — Complexity budget for eight files (P2)

**Current.** Eight files over 600 lines, largest 1,348.
**Proposed.** Measure the eight once with `radon` or a cognitive-complexity linter. Set a ratchet: no new file over 600 lines and no new function over 80 lines without a recorded reason. Do not add a SonarQube gate.
**Benefit.** Stops the next `pilot.py`. **Cost.** Half a day. **Risk.** Metric theatre; the 2023 JSS study shows weak predictive power. Use it as a conversation aid. **Validation.** Report checked in CI as information only.

### REC-ARCH-12 — Record the decision not to adopt orchestration tools (P3)

**Proposed.** Record trigger conditions: more than one operator, more than one host, parallel campaigns, or scheduled runs. Until then keep the hand-rolled conductor and file-and-hash store.
**Benefit.** Avoids a second authority. **Cost.** None. **Risk.** Revisiting too late; the triggers handle it. **Validation.** A decision record with triggers and a review date.

## 8. Target layout

```text
src/research/
  core/        # artifact_v1, hashing, canonical JSON, locks, ids, errors, status
  stages/      # crucible, whetstone, temper (+ pbo)
  memory/      # armoury, battle, graph, discovery
  scout/       # generation, critic, evaluation, quarantine
  sources/     # retrieval, custody, quarry
  campaigns/   # one conductor: FIXED | PIPELINE | ADAPTIVE
  archive/     # frozen exp002–EXP007 code, read-only
  cli/         # one dispatcher, lazy imports
```

This is a move, not a rewrite. Contracts stay. Only the front door and the shared primitives change.

## 9. Before the first campaign

**P0:** one dispatcher (REC-ARCH-1); finish `artifact_v1` adoption (REC-ARCH-2).
**P1:** one conductor with modes (REC-ARCH-3); one status model and portfolio index (REC-ARCH-4); configuration scaffolding (REC-ARCH-5); quarantine historical code (REC-ARCH-6); packaging, lock and tag (REC-ARCH-7); licence decision (REC-ARCH-8); structured run log (REC-ARCH-9).

**Do not delete** frozen campaign modules, hash-bound documents, the Operator, the legacy experiment CLI or the Nexus adapter. Quarantine or leave them. Deleting frozen evidence code is not an optimisation.

**Do not add** Dagster, Prefect, Temporal, DVC, MLflow, SonarQube or a second database authority. None solves a problem the system has today.

## 10. The one interface

The owner should use five verbs for a campaign: `run`, `status`, `status --all`, `report`, `doctor`. `run` consumes the one approval hash. `status` is read-only. `status --all` is the portfolio view. `report` regenerates the human summary. `doctor` checks Python, dependencies, private paths, locks and the index.

Everything else is a power-user path. The design target is five commands for the owner and one artefact owner for the system.

## 11. Uncertainties

- I did not run the full suite; 5.8 s is one module. Total runtime is unknown.
- I did not compute cognitive complexity or coverage. The live/dead split among the 67 campaign modules comes from names and docs, not import analysis.
- The concurrent agent may change the stage runners after this snapshot. Recheck `git status` before acting on F1.
- Licence, tag and packaging choices are owner decisions.
- The 17 approval schemas are a lower bound from quoted schema names.
- The “80% shared preflight” claim is inspection-based, not a measured diff.
