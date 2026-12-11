# S15: Product architecture and usability

**2026-12-10. Commit `a9422d0`. Read-only audit. Specialist S15. Readiness R-15, input to R-12.**

## 0. Summary

**Verdict.** The middle of the owner journey works well and is cheap. A 10-experiment synthetic campaign ran in 29 s, `status` re-verified it in 0.6 s, and `report`, `index`, `resources` and `doctor` answer (`VERIFIED-RUN`). The two ends do not work without writing Python, and the repository does not tell a newcomer where the front door is. R-15 stays `PARTIAL`; R-12 stays `PARTIAL`.

**Top findings.**
- S15-F01 (HIGH): objective, Scout, Jev-to-memory write and adaptation are library calls with no file-driven command. `docs/research_lifecycle_v001.md` section 3.1 instructs the owner to call `operational.run(...)`.
- S15-F02 (HIGH): the owner hand-writes one manifest plus three dataset-bound specs per experiment (30 for the pilot), with literal fold dates. The only generator is private to the demo.
- S15-F03/F04 (MEDIUM): README never routes to `lab_v1`; `python -m src.research` is the legacy 20-command Nexus-era CLI; `AGENTS.md` is 144 KB, about 71% historical.
- S15-F05 (MEDIUM): the run index is a state classifier, not an operator view.
- S15-F06 (MEDIUM): the campaign `review_tier` (`STANDARD`/`HIGH`) changes nothing yet shares a name with the real review tiers.

**Single most important recommendation.** Keep `lab_v1` as the only front door and add file-driven verbs to it (`init`, `scout`, `interpret`, `adapt`, `index --brief`, `next`). Do not build a new dispatcher, do not move modules, and accept a journey test that passes without Python authoring (S15-WP01 to WP03).

## 1. Purpose, current implementation, consumers

**Purpose.** One owner turns an objective into approved, executed, interpreted research with the fewest hand-built artifacts and the fewest approvals, and can see what happened across many runs.

**What exists** (`VERIFIED-CODE`/`VERIFIED-RUN` unless stated):

| Measure | Value | Method |
| --- | ---: | --- |
| `__main__.py` entry points under `src/` | 34 | `find` (prior review: 32) |
| Top-level modules in `src/research/` | 96 | `ls` (prior: 96, unchanged) |
| `lab_v1` verbs | 35 `add_parser` calls | `grep` of `lab_v1/__main__.py` |
| Distinct quoted `*_Vnnn` schema strings in `src` | 93 (81 in the live packages) | `grep -rhoE` (prior counted at least 32 with another method; not comparable) |
| `AGENTS.md` | 144,293 bytes, 625 lines, 85 `##` sections | section parse |
| `AGENTS.md` live-stack sections | 20 sections, 41,396 bytes (29%) | regex over titles |
| Documents in `docs/` | 299 Markdown; 44 top-level files, 28 of which are live-stack | `find`, name match |
| `docs/INDEX.md` | 466 lines | `wc` |
| Packaging | no `pyproject.toml`, lock, licence, tag; 4 requirements files; 416 commits | `ls`, `git tag` |

**Consumers.** `lab_v1` is imported outside itself only by `intelligence_v1` (`lifecycle.py`, `operational.py`, `__init__.py`); `lab_v1` imports `intelligence_v1` once, lazily (`lab_v1/consumer.py:68`). `campaign.py:877` imports `driver` lazily and `driver.py:26` imports `campaign` at top level; there is no import-time cycle (`VERIFIED-CODE`). Both items are the coupling the principal mapped; they are tolerable (S15-F08).

**Conductor shape.** `lab_v1` is the campaign conductor in code and documentation (`docs/research_lifecycle_v001.md` section 1). `search_v1`, `pipeline_v1` and `loop_v1` remain executable and are labelled historical. I confirm there is one live conductor. S12 owns its mechanics.

## 2. Prior research and its implementation

| Prior item | Recommendation | Status at `a9422d0` | My assessment |
| --- | --- | --- | --- |
| REC-ARCH-1 / D-37 | One dispatcher over groups `run`, `status`, `report`, `doctor`, `scout`, `source`, `memory`, `experiment` | Not built as written. `lab_v1` has `check`, `run`, `status`, `report`, `doctor`, `index`, `locks`, `recover` | **Challenge.** A dispatcher over 34 entry points adds a 35th surface and a lazy-import maintenance burden. The owner needs one campaign front door, and `lab_v1` already is one. Extend it; do not wrap everything. |
| REC-ARCH-2 / D-35 | Finish `artifact_v1` adoption in stage runners | Out of S15 scope (S14, S06 to S08) | Not re-audited. |
| REC-ARCH-3 / D-36 | One conductor with three modes | Effectively done by declaring `lab_v1` the only conductor; historical conductors kept | **Faithful and cheaper than proposed.** Do not merge Pipeline and Loop; they are historical and hash-bound. |
| REC-ARCH-4 | Read-only run index and `status --all` | `lab_v1 index` exists (`ops.py:122`), re-verifies Lab runs | **Partial.** See F05. |
| REC-ARCH-5 | Scaffold configuration | Not implemented; no template or generator in `lab_v1` | **Missing**, now the largest usability gap (F02). |
| REC-ARCH-6 / D-38 | Move 67 historical modules to `archive/` | Not done | **Challenge.** Graph closures hash implementation files by path and bytes (`AGENTS.md` Graph R4 V2 snapshots), and frozen reports cite paths. A move is a hash-break risk. Use a registry plus page instead (F03). |
| REC-ARCH-7 / D-40 | `pyproject`, lock, `Makefile`, tag | Not done | Reduce to `requirements-lab.txt` and `pyproject` metadata (F07). |
| REC-ARCH-8 | Licence decision | Owner act, open | `EXTERNALLY_BLOCKED`. |
| REC-ARCH-9 / D-39 | One JSONL run log per command | Not done | Replace with a progress sidecar per run (WP03). A global command log would also need a path policy; the value is low before the pilot. |
| Prior R-15 gate | `status --all` on a synthetic 100-run campaign | `index` over one root exists | The gate text mixes "100 runs" and "100 experiments". The acceptance record covers a 100-experiment single run (`RECORDED`), not 100 run roots. Define it precisely before closing. |

## 3. Independent research

I used no web research. The brief allows it but the question is local: the sources in the prior chapter (Sculley 2014 and 2015, Wilson 2017, Sandve 2013, FAIR 2016) already establish the principles I rely on, and none changes a decision. I did not re-verify them (`RECORDED`, class `ESTABLISHED-THEORY` for the principles, `ENGINEERING-JUDGEMENT` for how they apply here).

Questions I settled by measurement instead:

1. **Is there a live conductor and one front door?** Yes for the campaign; no for the whole journey (section 4, journey).
2. **Would moving historical modules help?** Not enough to justify the hash risk. The "what is live" problem is an information problem; a checked registry solves it with no byte changes.
3. **Is an orchestration tool warranted at 100 runs?** No. `index` on one run took 0.68 s including a full re-verification; the bottleneck is missing fields, not throughput. Prefect, Dagster and a database would create a second authority (prior review verdict stands).
4. **Is the approval burden excessive?** For the campaign, no: one typed `plan_sha256` per campaign. The approvals that hurt are the separate owner acts (data, licence, spend, provider activation), which are intended and external.

## 4. Findings

Full machine-readable detail is in `S15_findings.json`. Each block below keeps the required fields.

### Owner journey walk-through (evidence for F01, F02, F05)

Offline fixtures, 10 experiments, outputs in scratch. "Hand-written" means the owner or agent must author it.

| Step | Command available? | Artifacts the owner writes | Python needed? | Approval |
| --- | --- | --- | --- | --- |
| 1. Supply an objective | No. `operational.objective(...)` only | question, campaign family, budget, source catalogue with access states, feasibility list, stops | **Yes** | none |
| 2. Choose a mode | Partly. `selection.policy` is a manifest field; modes are described in doc section 4 | one field | no | none |
| 3. Configure providers | Library only: `provider_transport.authorisation(...)`, `AuthorisedProvider`, caller-supplied transport | authorisation record, env var | **Yes** | provider activation (owner, external) |
| 4. Configure data | `pit-build`, `pit-verify`, `dataset-custody`, `evidence-plan`, `investigation` exist | five CSVs, a panel spec, a request JSON, a custody record | no | licence (external) |
| 5. Generate hypotheses | No CLI. `operational.run(session, lane, provider, out, specs=...)` | session, specs mapping | **Yes** | provider spend |
| 6. Bind campaign | `campaign-from-handoff` | `specs.json`, `rules.json`, and, per experiment, 3 specs | no | none |
| 7. Approve a budget | `check` prices the plan; `run --confirm <plan_sha256>` | none | no | **1 typed hash** |
| 8. Run | `run` | none | no | none; prints nothing until it finishes (10 experiments: 29 s) |
| 9. Inspect progress | `status`, `index` | none | no | none; no live progress, no per-experiment counts |
| 10. Understand outcomes | `report` prints per-experiment stage classifications and PBO | none | no | none; no Jev interpretation in the report |
| 11. Review decisions | `tiers`, `investigation-verify`; review records are human acts | review records (never drafted by software) | no | named human |
| 12. Continue | `intelligence_v1 diagnose` (one record by hand), memory write and adaptation are library calls | proposal inputs | **Yes** | none |

Four of twelve steps need Python today, and the specs in step 6 are the largest hand-writing burden. I ran steps 7 to 10 and 4's `doctor` on the synthetic demo.

### S15-F01: Objective, Scout, interpretation, memory write and adaptation need Python (HIGH, CONFIRMED, P0)

**Locations.** `lab_v1/__main__.py:381` (`main`), `intelligence_v1/operational.py:154` (`objective`), `:563` (`run`), `intelligence_v1/lifecycle.py:145` (`interpretation`), `:193` (`record_memory`).
**Current behaviour.** No verb starts a Scout, builds an objective, writes interpretation into memory or proposes a child. `intelligence_v1` has `taxonomy`, `diagnose`, `brief`, `protocol`, `providers`, `demo`, `compare`, `loop-demo`, `check` and no generator. `lab_v1 report` contains no Jev content (`VERIFIED-RUN`).
**Evidence.** `VERIFIED-CODE`: neither `__main__` imports `operational`. The lifecycle test builds the chain in Python (`tests/test_research_lifecycle_v1.py:150`).
**Root cause.** The integration was proved by a test, then documented, but never exposed as commands.
**Recommended solution.** S15-WP02: `objective.json` with a strict schema mirroring `objective()`; `lab_v1 scout --objective --lane --transport {fixture,replay,authorised}`; `lab_v1 interpret --run` (Jev over every record, `--write-memory` required to write); `lab_v1 adapt --run --parent`. Each verb calls the existing validated function and nothing else. A live transport is accepted only with the S02 authorisation file.
**Alternatives.** A new dispatcher (adds a surface); keep Python and document it (fails the journey test).
**Benefit.** The owner completes the journey from objective to memory with commands and JSON.
**Scientific risk.** A wrapper must not relax guards: `consumers.guard`, the `authorised=True` rule and the single-role provider check must apply unchanged.
**Effort** M. **Dependencies** S01A, S02, S11. **Verification** `tests/test_owner_journey_v1.py` (WP02). **Disposition** EXTEND. **Criteria** R-12, R-15.

### S15-F02: Specs, folds and rules are hand-written (HIGH, CONFIRMED, P0)

**Locations.** `lab_v1/__main__.py:79` (`demo`, the only generator, private), `lab_v1/consumer.py:37`, `docs/pilot_10_experiment_v001.md` section 3.
**Current behaviour.** `campaign-from-handoff` needs `specs.json` and `rules.json` and, per experiment, a Crucible, a Whetstone and a Temper spec. In the demo, one Whetstone spec is 1.8 KB and lists four folds as literal dates; every spec carries a placeholder dataset path and a zero hash that the campaign binds later. The demo shares specs across experiments (13 files for 10 experiments); a real pilot with ten distinct hypotheses needs 30.
**Evidence.** `VERIFIED-RUN` (spec sizes and contents); `VERIFIED-CODE` (no scaffold or fold-generation function in `lab_v1` or `whetstone_v1`; the only `template` hits are the Temper template inside the hand-off builder).
**Root cause.** Contracts demand explicit values; generation lives in test/demo code.
**Recommended solution.** S15-WP01. Define `LAB_INIT_PLAN_V001`: families with their declared comparison policy, model grids, a fold rule (`EXPANDING`, test length in dates, embargo = horizon), cost multipliers and ceilings. `lab_v1 init --dataset manifest.json --plan plan.json --out dir` computes dates from the manifest, writes specs and `campaign.json` create-once, runs `check` and prints the plan hash. Every default is a plan field covered by the hash. It refuses a fold rule that reaches into the confirmation dataset range.
**Alternatives.** Document by example (does not remove the work); infer at run time (weakens the plan-hash binding that makes accounting auditable).
**Benefit.** Clone to `check` in minutes; removes the most likely class of malformed-spec failure.
**Scientific risk.** A generator creates silent degrees of freedom. The rule is: no default outside the plan hash, and the generator never reads a result.
**Effort** M. **Dependencies** S07, S08, S09 (fold and horizon rules). **Disposition** EXTEND. **Criteria** R-12, R-15.

### S15-F03: No entry document; README omits `lab_v1`; 34 entry points (MEDIUM, CONFIRMED, P1)

**Locations.** `README.md:132`, `src/research/__main__.py`, `src/research/cli.py`.
**Current behaviour.** `python -m src.research --help` lists `propose`, `authorize-test`, `authorize-paper`, `paper`, `ingest-surface`: the Nexus-era controls (`VERIFIED-RUN`). The README "Running the project" block lists public checks and `demo EXP999`. The `lab_v1` path appears only in a lifecycle paragraph (`README.md:57`). A first-time reader would run the historical CLI.
**Recommended solution.** S15-WP05. Registry `docs/live_surface_registry.json` classifies every `__main__.py` and top-level module family as `LIVE`, `HISTORICAL` or `FROZEN`, with a doc link and the reproduction command; `docs/LIVE_SURFACE.md` is generated from it; a test fails on an unclassified entry. README "Running the project" leads with five commands: `doctor`, `init`, `check`, `run`, `status`/`report`. Do not move modules.
**Why not move.** Graph V2 snapshots pin the content of a computed import closure that includes files under `src/research`; reports cite paths; a move needs a new pin and a new receipt per frozen artifact (`RECORDED`, `AGENTS.md`). The gain is cosmetic.
**Effort** S. **Disposition** OPTIMISE. **Criteria** R-12, R-15.

### S15-F04: `AGENTS.md` load (MEDIUM, CONFIRMED, P1)

**Evidence.** 144,293 bytes, 85 sections. Live-stack sections (Lab, Scientific, Evidence, Intelligence, Battle, Verification, stages) are 41 KB; the other roughly 100 KB records closed campaigns. Newest sections come first, so the live rules are read early, but every session pays for the rest. A 36k-token cost is my estimate at four characters per token.
**Recommended solution.** S15-WP04. The core stays under 25 KB: the live invariants and one paragraph per closed campaign family (its stop and prohibition). Historical sections move byte-verbatim into `docs/agents/history_NN.md`; a test reconstructs the original from core plus history by a stored sha256. Nothing is reworded, which respects "rewrite no history". Run `docs_index build`.
**Risk.** A moved prohibition could be skipped. Keep the one-paragraph stop in core for each closed family (for example "no further source dispatch under the persisted stop").
**Effort** S. **Disposition** CONSOLIDATE. **Criteria** R-15.

### S15-F05: Operator view (MEDIUM, CONFIRMED, P1)

**Locations.** `ops.py:62` (`describe`), `:122` (`index`), `:213` (`resources`).
**Current behaviour.** One row per run root with state, files, bytes, locks, campaign id, plan hash and the entire confirmation record (106 output lines for one run; about 10,000 for 100). No experiment count, candidate count, errors, reserved versus used, duration or pending forecast. `resources.durations` is `[]` because no `wall_seconds` is ever written. `run` is silent until completion. Index scans direct children of one root only; the demo's nested layout happens to work because the root is the campaign directory.
**What works.** `describe` re-verifies each Lab run through `campaign.status`, so the index cannot certify a changed artifact (`ops.py:100`); a locked or unreadable run never raises. I keep both.
**Recommended solution.** S15-WP03. (a) `index --brief`: one line per run: id, state, experiments, candidates, errors, `used/reserved` stage runs, confirmation state, Battle state, minutes. (b) A progress sidecar `progress.jsonl` written next to, never inside, hashed files. (c) Derive cost-in-time from it. (d) `next --out` prints the single next command for the run state, never a mutating one without the owner's `--confirm`. All rebuildable.
**Measured cost at scale.** Index on one 10-experiment run: 0.68 s. `UNVERIFIED` for 100 runs or a 100-experiment run; what would verify it is `index` over a 20-run synthetic root, which WP03's test builds.
**Effort** M. **Disposition** EXTEND. **Criteria** R-15.

### S15-F06: `review_tier` is an inert label (MEDIUM, CONFIRMED, P1)

`campaign.py:38` defines `TIERS = {"STANDARD", "HIGH"}`. The value is validated (`:153`), recorded (`:249`), printed (`:625`) and counted (`driver.py:546`). No branch changes execution. `study_readiness_v1/tiers.py:34` defines the real tiers `EXPLORATORY_PANEL`, `DOCUMENTARY`, `CONFIRMATORY`. `docs/research_lifecycle_v001.md:183` says "`HIGH` routes a confirmatory claim to a Level A packet", and `docs/pilot_10_experiment_v001.md` section 2 says "`HIGH` for any hypothesis with a material economic claim". In the demo, three `HIGH` experiments run to completion and one becomes the candidate that is confirmed (`VERIFIED-RUN`). An owner reading the doc would believe a `HIGH` label triggers a review that does not occur. The refusal that does route is `HANDOFF_REVIEW_ROUTE_NOT_LAB` (`campaign.py:132`), driven by the handoff, not by this label.
**Fix.** Correct the two documents and print the label as "declared priority label (no routing effect)". A schema rename waits for `LAB_CAMPAIGN_V003`; V002 manifests stay valid.
**Effort** S. **Disposition** OPTIMISE.

### S15-F07: Packaging (MEDIUM, CONFIRMED, P1)

Four requirements files. `requirements-offline-ci.txt` pins exactly; `requirements-research.txt` uses `jsonschema>=4.23,<5` and also installs `nexustrade`, a vendor SDK the Lab path does not need (`doctor` checks only numpy, scipy, sklearn, statsmodels). No `pyproject.toml`, no lock, no `LICENSE`, no tag. The owner chooses the licence and the tag; the implementation can supply `requirements-lab.txt` (exact pins from CI) and a `pyproject.toml` that declares the Python floor and test configuration without changing `python -m` invocation. Acceptance: a clean venv from `requirements-lab.txt` passes `doctor` and `demo --experiments 3`.
**Effort** S. **Criteria** R-15.

### S15-F08: Package coupling (LOW, CONFIRMED, P3, DEFER)

Edges are listed in section 1. The one lazy `lab_v1` to `intelligence_v1` edge is acceptable; a test that fixes the allowed set prevents a second. Moving `scout.py` or `memory.py` renames hash-bound paths and fixes nothing the owner sees.

### S15-F09: Positives (INFO)

The demo runs and verifies fast; `status` returned `VERIFIED` with 59 configurations and 55 records; `index` flags changed artifacts; `doctor` reports a dependency set. I preserve these.

## 5. Readiness criteria assessment

### R-15 Operability at 100 runs: `PARTIAL`

| Dimension | Assessment |
| --- | --- |
| Engineering capability | Run index, lock listing, recovery refusal, resource sizing and doctor exist. No progress view, brief view, failure triage field, cost or duration, or next-action guidance. |
| Internal mathematical verification | Not applicable. |
| Synthetic operational evidence | One 10-experiment run: `index` 0.68 s, `status` 0.6 s. The 10/50/100-experiment rehearsals are `RECORDED` in the acceptance record; I did not re-run 50 or 100. No 100-run-root evidence exists. |
| External empirical evidence | None possible until a real pilot shows operator burden. |
| Internally resolvable | `index --brief`, progress sidecar, `next`, duration capture, a 20-run triage fixture. |
| Required changes | S15-WP03; S15-WP04 and WP05 reduce the cognitive load that the prior criterion also implied. |
| Internal acceptance evidence | A 20-run synthetic root with a planted failed, locked, changed and incomplete run: `index --brief` names each correctly in one screen; deleting the sidecar changes no hash. |
| Legitimate closure | Internal evidence above, then confirmation from the pilot that the view answers the owner's questions. Do not mark `PASS` on synthetic scale alone. |

I recommend the criterion wording be tightened: "100 runs" and "100 experiments" are different quantities.

### R-12 One campaign entry point (input only): `PARTIAL`

`lab_v1` is the only campaign conductor and runs from commands alone for dataset, plan, run, report and recovery. Objective, Scout and memory steps are Python-only. Closure needs WP01, WP02 and WP05 and a journey test (S12 owns the conductor).

## 6. Proposed work packages

Decisions: extend `lab_v1`, add no package, add no conductor, move no frozen module, and write nothing that touches a hashed artifact. All new files are create-once and carry `authorises: []`.

### S15-WP01: `lab_v1 init`, deterministic campaign scaffold (P0, M)

- **Objective.** Generate `campaign.json`, specs and rules from a verified dataset and a short declared plan.
- **Resolves.** F02.
- **Files.** New `src/research/lab_v1/scaffold.py`; verb in `lab_v1/__main__.py`; `tests/test_lab_scaffold_v1.py` (add to `tests/offline_inventory.json` with a real reason).
- **Input contract.** `LAB_INIT_PLAN_V001`: `campaign_id`, `question`, `families[]` (name, `comparison_family`, hypothesis ids, feature lists, model grid, portfolio, cost policy), `folds` (`rule: EXPANDING`, `test_days`, `step_days`, `embargo_days`), `cost_multipliers`, `ceilings` (as printed by `check`), `confirmation` (manifest path).
- **Output.** `LAB_CAMPAIGN_V002` manifest, one Crucible, Whetstone and Temper spec per experiment, rules. `check` is run and its plan hash is printed. Nothing is approved.
- **Algorithm.** Fold `k` has `train = [t0, s_k - embargo - 1]`, `test = [s_k, s_k + test_days - 1]`, with `s_k = s_0 + k*step_days` over trading dates from the dataset manifest; `embargo_days` is at least the declared target horizon (S06 and S07 own the minimum). The last test date must precede the confirmation start.
- **Refusals.** Unknown field; fold that touches the confirmation range; missing `comparison_family`; `hold_mode` other than `DRIFT`; ceiling below the reservation.
- **Compatibility.** Outputs are ordinary V002 artifacts; no schema change.
- **Tests.** Golden bytes versus the demo's hand-built specs for an equal plan; negative control for a fold into confirmation; a determinism test (two runs, equal bytes); a test that every default appears in the plan hash.
- **Acceptance.** For the 10-experiment fixture: `init` then `check` passes with no hand edit.
- **Non-goals.** Generating hypotheses; tuning folds; choosing grids.

### S15-WP02: File-driven `scout`, `interpret`, `adapt` (P0, M)

- **Objective.** Close the journey ends without Python.
- **Resolves.** F01.
- **Files.** `lab_v1/__main__.py`; new `lab_v1/journey.py` (argument loading only); `tests/test_owner_journey_v1.py`.
- **Contracts.** `OBJECTIVE_FILE_V001` mirrors `operational.objective(...)` keywords exactly and is validated by that function. `scout` writes `session.json`. `interpret` writes `interpretation.json` (the existing Jev outputs per record, each through `consumers.guard`). `--write-memory` must be present to call `record_memory`. `adapt` prints the declared child proposal and writes it create-once.
- **Security.** `--transport authorised` requires an authorisation file whose hash is printed; there is no environment-variable fallback, no default model and no live call in tests. The wrapper never reads a credential itself; it hands the S02 transport factory the variable name.
- **Tests.** The journey test (below); `interpret` without `--write-memory` leaves memory bytes equal; `scout` refuses a non-fixture provider without authorisation.
- **Non-goals.** New provider logic; new Jev logic; any live call.
- **Depends on.** S01A, S02, S11 designs.

### S15-WP03: Operator view (P1, M)

As in F05: `index --brief`, `progress.jsonl` sidecar written by `driver.py` outside hashed files, durations from it, `next`. Also record `wall_seconds` in the sidecar, not in `summary.json` (adding it there would change a hashed record).
- **Tests.** Sidecar absent leaves `status` and `index` verdicts unchanged; a 20-run root lists a failed, locked, interrupted and changed run correctly; `next` output for each state contains no mutating command without `--confirm`.
- **Acceptance.** One screen, 20 runs, correct classification; no hash in any existing artifact changes.
- **Non-goals.** Scheduler, parallelism, database.

### S15-WP04: `AGENTS.md` split (P1, S)

As in F04. Test: `sha256(core + moved sections in original order) == sha256(2026-12-10 AGENTS.md)` and core under 25 KB. Non-goal: reword any rule.

### S15-WP05: Live surface registry and vocabulary (P1, S)

As in F03, F06, F08. Test names: unclassified `__main__` fails; every `LIVE` entry has a document link that `docs_index` resolves; allowed `lab_v1`/`intelligence_v1` import edges equal the recorded set; lifecycle text contains "no routing effect" for the campaign label.

### S15-WP06: Minimal packaging (P1, S)

`requirements-lab.txt` (exact CI pins for numpy, scipy, statsmodels, scikit-learn, joblib, threadpoolctl, tzdata), `pyproject.toml` with `requires-python` and tool configuration only. CI job: clean venv, `doctor`, `demo --experiments 3`. Licence and tag listed as owner actions.

### The owner-journey acceptance test (applies to WP01 to WP03)

`tests/test_owner_journey_v1.py`, in process (the offline guard denies subprocess; call `main(argv)` and capture stdout). It must pass without the test or the owner authoring any file other than `objective.json` and `plan.json`:

1. `doctor` returns `OK`.
2. `pit-demo` (or a fixture panel) then `pit-verify`.
3. `init --dataset ... --plan plan.json` then `check`; the printed plan hash is read from the output.
4. `scout --objective objective.json --transport fixture` writes a session; `campaign-from-handoff` binds it.
5. `run --confirm <hash>`; `status` returns `VERIFIED`.
6. `interpret --write-memory`; the memory brief for the next objective contains the first outcome (parallel to `test_scout_handoff_runs_a_real_campaign_and_feeds_jev_and_memory`).
7. `index --brief` lists the run as complete.
8. Negative controls: a wrong `--confirm` refuses; `scout --transport authorised` without an authorisation file refuses; deleting the sidecar changes no verdict.

No test calls `operational`, `lifecycle` or `provider_transport` directly.

## 7. External dependencies

- Licence choice and release tag: owner acts.
- Operator burden at real scale: only a real pilot can show it.
- Provider activation for `scout --transport authorised`: S02 and the owner's authorisation record.

## 8. Preserve

- One conductor, one plan hash, create-once writes, hash-chained ledger, re-verifying `index`.
- Refusal behaviour of `recover` and `locks`: they never delete or resume in place.
- Hash-bound frozen modules and their paths.
- `authorises: []` on every output; `doctor`, `status`, `index` are read-only.
- Plain `python -m` execution and `argparse`.

## 9. Cross-component notes for the principal

- S12: the new verbs must call `campaign.check` and `campaign.run` unchanged; the sidecar must be written by `driver.py`, which S12 owns. Please sequence WP03 with S12's driver changes.
- S02 and S01A: the `scout` verb is a client of their authorisation design; if S02 keeps "one declared role per authorised provider" the Scout needs one authorisation per role, and the objective file must say so.
- S04: the `HIGH`/`STANDARD` label and `tiers.assess` should be reconciled when `LAB_CAMPAIGN_V003` exists.
- S14: WP04 and WP05 add tests that need entries in `tests/offline_inventory.json`; `AGENTS.md` is not part of the reviewed test set, but the docs index and link check will change.
- The principal's note that campaign and driver import each other is accurate but at-rest harmless; I rate it LOW.
- `AGENTS.md` carries a typo ("reheactions") in the scientific-completion section; trivial, but the WP04 move must keep bytes verbatim, so fix it only in a separate, labelled edit.

## Appendix A: diagnostics performed

Scratch directory: `C:\Users\runni\AppData\Local\Temp\claude\c--Users-runni-quant\56f52e0b-e366-4dfb-a533-398f689b47ea\scratchpad\S15\`.

| Command | Result |
| --- | --- |
| `python -s -m src.research.lab_v1 demo --out <scratch>\lab10 --experiments 10` | real 29.2 s; 10 experiments COMPLETE; confirmation CONFIRMED; configurations 59; PBO PASS; tiers HIGH 3 / STANDARD 7; 279 files, 16 MB |
| `lab_v1 status --out <run>` | VERIFIED, 59 configurations, 55 records; 0.6 s |
| `lab_v1 report --out <run>` | Markdown per experiment; no Jev content |
| `lab_v1 index --root <lab10>` | 1 run, COMPLETE, 106 output lines, 0.68 s |
| `lab_v1 resources --root <lab10>` | 279 files, 15.6 MB; `durations: []` |
| `lab_v1 doctor` | OK (numpy 2.2.6, scipy 1.15.3, sklearn 1.9.1, statsmodels 0.14.6) |
| `python -s -m src.research --help` | legacy 20-command CLI |
| `find src -name __main__.py` | 34; `ls src/research/*.py` 96; `AGENTS.md` section parse 85 / 144,216 bytes |
| `grep` of `lab_v1` and `intelligence_v1` `__main__.py` and imports | evidence for F01, F08 |

No temporary diagnostic code was written to the repository; the section-size parse ran as an inline script. No provider, network or credential path was touched.

## Appendix B: references

Cited from the prior chapter without re-verification (`RECORDED`): Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015; Sculley et al., "Machine Learning: The High-Interest Credit Card of Technical Debt", 2014; Sandve et al., "Ten Simple Rules for Reproducible Computational Research", PLOS Comput Biol 2013; Wilson et al., "Good Enough Practices in Scientific Computing", PLOS Comput Biol 2017; Wilkinson et al., "The FAIR Guiding Principles", Sci Data 2016. Repository records: `reports/research_review_2026-12-09/06_architecture_usability.md`, `09_disposition_register.md` (D-34 to D-40), `13_initial_campaign_readiness.md`, `reports/implementation_v001/READINESS.md`, `docs/research_lifecycle_v001.md`, `docs/pilot_10_experiment_v001.md`. Access date for all: 2026-12-10 (local files).
