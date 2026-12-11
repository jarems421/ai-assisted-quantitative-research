# Architecture assessment

**The question is not whether the architecture is sophisticated. It is whether each part changes a decision, has a consumer, and can be operated by the owner.**

## 1. The shape as built

- 399 Python files under `src/`; 299 Markdown files under `docs/`; 34 `__main__.py` entry points.
- One live conductor (`lab_v1`) and one live intelligence layer (`intelligence_v1`).
- A historical surface: `search_v1`, `pipeline_v1`, `loop_v1`, `campaign_v1`, `campaign_connected_v1`, `campaign_evidence_v1`, most of `opportunity_scout/`, `graph/`, `jev_navigation_v1/`, `jev_navigation_integration_v1/`, `operator/`, and Nexus-era code.
- A document-custody path (`source_v1` → `source_custody_v1` → `quarry_v1`) with no research-engine consumer.
- A typed-memory ambition (`knowledge.py`, `armoury_v1/`, `graph/`) with three retrieval implementations.

This is not one system. It is a live core, a large historical archive and several components that were built before their consumer existed.

## 2. Purpose and consumer per component

| Component | Purpose | Consumer | Verdict |
| --- | --- | --- | --- |
| `lab_v1` | Conductor: campaign, ledger, selection, confirmation, report | Owner, Battle, memory | KEEP, extend |
| `crucible_v1` | Association study | Lab | KEEP |
| `whetstone_v1` | Walk-forward prediction | Lab, Temper | KEEP, repair |
| `temper_v1` | Cost-aware portfolio and PBO | Lab, Battle | KEEP, extend |
| `battle_v1` | Frozen strategy, score, paper, monitor, export | Lab, memory | KEEP, repair |
| `intelligence_v1` | Scout, Jev, evaluation, providers | Owner, Lab | KEEP, repair |
| `armoury_v1`, `knowledge.py` | Append-only memory | Scout, Lab | KEEP, type |
| `graph/` | Relationship catalogue and operators | None live | DEFER; do not expand |
| `source_v1`, `quarry_v1`, `source_custody_v1` | Document custody | None in the engine | KEEP; do not build discovery |
| `discovery/` | Claim ledger and M review | None in `lab_v1` | DEFER or bridge |
| `study_readiness_v1` | Level A packet and tiers | Investigation handoff | KEEP, wire |
| `search_v1`, `pipeline_v1`, `loop_v1` | Historical chains | None current | ARCHIVE, label |
| `campaign_v1`, `campaign_connected_v1`, `campaign_evidence_v1` | Historical rehearsals | None current | ARCHIVE, label |
| `operator/` | Offline coordinator for the historical profile | Historical | ARCHIVE |
| `jev_navigation_v1`, `jev_navigation_integration_v1` | Historical Jev navigation and TypeSafe | Historical | DEMOTE; one key path |
| `opportunity_scout/` | Historical FORGE, critic, automation | Historical | KEEP for replay; not live |
| `nexus`-era code | Legacy | None | ARCHIVE |

**The test of purpose.** A component is live if a current command reaches it and its output changes a later decision. By that test, `graph`, `source_v1`, `quarry_v1`, `discovery` and the four historical campaign packages are not live. That is not a reason to delete them; it is a reason to label them and stop extending them.

## 3. Duplication

| Duplication | Count | Decision |
| --- | --- | --- |
| Retrieval implementations | 3 (`knowledge.py`, `memory.py`, a third in the demo path) | CONSOLIDATE into one |
| Conductors | 1 live, 4 historical | Keep one; archive four |
| Provider adapters | 3 families (shared layer, automation, exploratory) | CONSOLIDATE in the shared layer; reuse the hardened request code |
| Tier vocabularies | 3 (`HIGH`/`STANDARD`, `EXPLORATORY_PANEL`/`DOCUMENTARY`/`CONFIRMATORY`, `TIER_LABEL_ONLY`) | CONSOLIDATE on the derived three-tier model |
| Evidence-state records | 5 schemas with fragments | CONSOLIDATE into one evidence state |
| Schema registries | none | ADD one (WP-00) |
| Entry points | 34 | CLASSIFY, do not move |
| Jev key paths | 2 | ONE |

## 4. Unnecessary complexity

- **The graph pilot.** No live consumer; the operator links are trivial. Keep the catalogue for a future query, do not extend the operators. `DEFER`.
- **The document-retrieval stack for V1.** It is careful and honest, but the first 100 experiments use a panel, not documents. Do not build a discovery client. `DEFER`.
- **The historical campaign packages.** They are executable and can look like current research. Label them `HISTORICAL`, refuse them as a current route, and keep them for reproduction. Do not delete: hash-bound closures and citations depend on the bytes.
- **The 144 KB `AGENTS.md`.** It is an operating document that no agent can read in one pass. Split it into a short live file and a dated history. Delete no rule.
- **The 299-document set.** Many documents describe a superseded design. The generated index helps, but the live path needs one entry document. Add `docs/LIVE_SURFACE.md`; do not rewrite history.

## 5. Missing abstractions

1. **Programme.** There is no record of a research programme across campaigns. Add one (WP-01).
2. **Anchor.** There is no tamper evidence. Add one (WP-02).
3. **Claim binding.** There is no object that says "this experiment is this reviewed card". Add one (WP-05).
4. **Contract registry.** There is no single schema registry. Add one (WP-00).
5. **Front door.** The owner cannot start a Scout or interpret a result without Python. Add verbs, not a new dispatcher (WP-20).
6. **Claim grade.** There is no distinction between exploratory and confirmatory output. Add one (WP-04).
7. **Disclosure.** There is no data-classification gate. Add one (WP-22).

These are not new subsystems. They are the missing connections between existing ones.

## 6. The owner journey

Today:

1. Write an objective: Python (`operational.objective`).
2. Run Scout: Python (`operational.run`).
3. Extract the handoff: Python or a file.
4. Write the specs: by hand, 30 files for 10 experiments.
5. Build the campaign: `campaign-from-handoff`, with caller-supplied specs.
6. Check and approve: CLI.
7. Run: CLI.
8. Status: CLI.
9. Interpret: Python.
10. Memory: Python.
11. Adapt: Python, and the child cannot run.

After WP-20:

1. `lab_v1 objective objective.json`
2. `lab_v1 scout --objective ... --out ...` (fixture/replay; live only with a route)
3. `lab_v1 init --dataset ... --plan plan.json --out ...`
4. `lab_v1 check campaign.json`
5. Approve the plan hash.
6. `lab_v1 run --confirm ...`
7. `lab_v1 status`, `lab_v1 report`
8. `lab_v1 interpret --run ... --write-memory`
9. `lab_v1 progress`, `lab_v1 next`
10. `lab_v1 programme status`

The owner still reviews the cards, the confirmation and the report. That review is the point, not friction.

## 7. Simplification decisions

| Decision | Why |
| --- | --- |
| Keep `lab_v1` as the only front door | A new dispatcher adds a second surface without a decision |
| Add `init`, `scout`, `interpret`, `progress`, `next`, `programme` verbs | The owner needs commands; the logic already exists |
| Archive, do not delete, the historical paths | Reproduction and hash-bound closures |
| Label every entry point LIVE/HISTORICAL/FROZEN | A newcomer must see one path |
| One retrieval implementation | Three is a correctness risk |
| One provider layer | Three adapter families duplicate controls |
| One tier vocabulary | Three labels confuse a route with a review |
| Defer graph and document discovery | No live consumer before the first experiment |
| Split `AGENTS.md` | An unreadable rule is not a rule |

## 8. Is the architecture necessary?

The middle is necessary and good: one conductor, one dataset plane, three scientific stages, one selection accounting, one confirmation, one Battle. That is a coherent research system.

The ends are over-built relative to their use: a graph with no live query, a document-custody path with no consumer, a historical campaign layer with four conductors, and a prompt/evaluation stack that has never run a live card. The audit does not recommend removing them; it recommends **not extending them** until a decision depends on them.

The missing parts are not more capability. They are custody, binding, anchoring and a front door. That is the product lesson: Research OS does not need a bigger engine. It needs a chain of custody from an idea to a result, and a way for the owner to walk it.

## 9. What success looks like for the owner

- One page tells them which path is live.
- Seven commands take an objective to a report.
- Every result states which card and which review it ran under.
- Every run states `ANCHORED` or `UNANCHORED`.
- A failed attempt cannot disappear.
- A confirmation cannot be reused.
- A memory record names the mechanism.
- A provider swap is a config change.
- A human review is a named act, not a label.

That is a research operating system. The current code is most of the way there; the connections are the work.
