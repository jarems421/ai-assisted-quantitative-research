# First-run evidence V001

**Projection only. No new registry, no provider call, no authority.**

`src/research/intelligence_v1/evidence_v1.py` turns the artifacts a first research campaign already produces into one append-once `COHORT_EVIDENCE_V001` record. It is the machine-readable companion to Astra's [first-run worksheet](https://github.com/jarems421/ai-assisted-quantitative-research/blob/research/empirical-programme/docs/empirical/first_run.md), not a replacement for it. The source artifacts stay canonical.

The projection is deliberately narrow:

- it reads session, comparison, campaign, programme, memory, adaptive and operator records supplied by the caller;
- it stores a path and SHA-256 for every file source;
- it keeps all proposals, including rejected, deferred, dropped and missing deliveries;
- it reconciles each stage as `entered = advanced + stopped_on_evidence + blocked_or_failed + pending`;
- it never computes a rate from delivered items alone.

It does not call a model, acquire data, rate a card, approve an experiment or create a scientific endpoint.

## Inputs

`capture(...)` accepts paths (preferred) or already-loaded objects.

| Input | Existing artifact | What is projected |
| --- | --- | --- |
| `sessions` | `INTELLIGENCE_OPERATIONAL_SCOUT_V001` session JSON | objective hash, lane, batch, status, prompt hashes and lengths, usage marks, original/final card hashes, critique counts, refinement, handoff dispositions. The adjacent `batch/batch.json` supplies every stage-one idea, including ideas rejected before a card existed. |
| `executions` | `INTELLIGENCE_COMPARISON_V001_EXECUTION` | assigned batches by arm, delivered cards, failures, pending batches, endpoint state |
| `campaigns` | campaign directory with `campaign.json`, `plan.json`, `trials.jsonl`, `confirmation.json` | declared experiments, freeze state, ledger outcomes, confirmation state |
| `programme` | programme journal JSON | run identifiers and terminal/pending status |
| `memory` | `armoury.jsonl` or typed memory records | record identifiers and kinds |
| `adaptive` | adaptive journal | child identifiers, status and reason |
| `operator_events` | caller-supplied list, written once as a sidecar source | action, role, time and minutes when present |
| `assigned_slots` | caller-supplied intake list | slot identifier and first disposition |

A single objective can produce several cards. A card can produce several investigations. The projection keeps explicit source and proposal IDs; it does not join on display titles. Operator events supplied in memory are written to `<artifact>.operator-events.json` so every input has a re-hashable source path.

## Output

One file, normally `cohort-evidence.json`, with:

- `sources`: role, path, SHA-256, bytes and whether the source is re-hashable;
- `sessions`, `executions`, `campaigns`: structured projections, not copies of prompts or raw data;
- `proposals`: every observed card, deferred card, missing delivery and frozen experiment;
- `stages`: the four-way reconciliation for `INTAKE`, `GENERATION`, `HANDOFF`, `FREEZE`, `EXECUTION`, `CONFIRMATION`, `ADAPTATION`, `MEMORY`, `OPERATOR` and `PROGRAMME`;
- `denominators` and `rates`: assigned counts and explicit `NOT_COMPUTABLE` when a denominator is absent;
- `worksheet_map`: which worksheet fields are automatic, derivable, partial or genuinely missing;
- `limitations`: the evidential limits of the projection;
- `artifact_sha256`: the self-hash of the body.

A missing input produces `status: NOT_RECORDED` and a reason. It is not zero. A missing delivery produces a proposal with `status: MISSING_DELIVERY`; it stays in the assigned denominator. A split human vote is not converted into readiness here; this module does not score human ratings.

## Use

```python
from src.research.intelligence_v1 import evidence_v1 as E

record = E.capture(
    cohort_id="PILOT-001",
    out="reports/first_run/cohort-evidence.json",
    assigned_slots=[{"slot_id": "S-01", "status": "DELIVERED"}],
    sessions=["runs/B-001/session.json"],
    executions=["runs/comparison/execution.json"],
    campaigns=["pilot/run"],
    programme="pilot/programme/state.json",
    memory="pilot/memory/armoury.jsonl",
    adaptive="pilot/adaptive/records.jsonl",
    operator_events=[{"event_id": "OP-01", "action": "REVIEWED_PLAN",
                      "minutes": 20}],
    configuration={"commit": "<sha>", "policy": "FIXED"},
)

E.verify("reports/first_run/cohort-evidence.json")
```

`capture` writes with exclusive create. `verify` re-hashes the artifact and every file source. A changed or deleted source refuses with `EVIDENCE_SOURCE_CHANGED` or `EVIDENCE_SOURCE_MISSING`. An inline object is marked `INLINE_NOT_REHASHABLE`; use a path when the evidence matters.

The campaign input may be a directory, a manifest or an explicit bundle:
`{"manifest": "build/campaign.json", "plan": "run/plan.json",
"ledger": "run/trials.jsonl", "confirmation": "run/confirmation.json"}`.
The bundle lets a Forge Hall build and its separate run directory project as one
campaign without copying either artifact.

CLI:

```sh
python -m src.research.intelligence_v1 evidence-capture \
  --cohort-id PILOT-001 --out reports/first_run/cohort-evidence.json \
  --session runs/B-001/session.json --campaign pilot/run \
  --programme pilot/programme/programme.json \
  --memory pilot/run/armoury.jsonl \
  --configuration configuration.json
python -m src.research.intelligence_v1 evidence-verify \
  --artifact reports/first_run/cohort-evidence.json
```

Forge Hall exposes the same projection at `/api/builds/<build_id>/evidence`. A
GET returns the compact view or `NOT_CAPTURED`; a POST writes one
`evidence.json` beside the build and returns its verified summary. Capture runs
automatically when `summary.json` appears, including after a restart. The
ordinary manual path refuses an unfinished run with `EVIDENCE_RUN_INCOMPLETE`;
only an explicit `allow_partial=True` may freeze an incomplete cohort, and the
record keeps its missing denominators. The screen
shows delivered batches, execution progress, calls and spend, not the raw
proposal text.

## Worksheet map

| Worksheet section | Automatic from artifacts | Derivable or partial | Genuinely missing |
| --- | --- | --- | --- |
| A. Decision and scope | objective hash, configuration | intake slots, exclusion reasons when supplied | owner, cohort reason, intended population |
| A. Baseline | commit/environment, active policy, plan hash | comparator and resource ceilings from campaign rules | human responsibilities, decision deadline |
| A. Information boundary | declared knowledge cutoff, retrieval hash | prior exposure when separately recorded | reserved assessments, custodian |
| A. Resource contract | declared campaign ceilings, observed calls/tokens | estimated spend when usage carries it | settled dollars, analyst minutes, shared-cost allocation |
| A. Independent review | none | rater count only if a rating artifact is supplied | two independent human reviewers and conflicts |
| A. Analysis lock | none | unit and planned contrast when declared | error family, stopping rule, named decision-maker |
| B. Pilot preconditions | campaign and dataset hashes, plan hash | custody/eligibility references when supplied | legal rights, independent reconstruction of vintages and clocks |
| C. Objective or slot | session, batch, lane, assigned batches | intake eligibility, difficulty, prior exposure when supplied | objectives that produced no artifact |
| C. Call and revision | calls, token estimates, prompt hashes, original/final card hashes | requested versus returned model, latency, retries, manual edits | settled provider invoice |
| C. Card before/after review | handoff accepted/deferred/dropped reasons, duplicate report | human mechanism cluster and nearest antecedent | independent labels, confidence, blind guess |
| C. Measurement | proposed source, field, join, population, window and N | coverage and reconstruction time from dataset artifacts | independent feasibility reconstruction |
| C. Campaign and trial | manifest, plan, ledger, confirmation | manual overrides and wait time when logged | externally attempted alternatives |
| C. Selection and confirmation | PBO and confirmation records | eligibility losses and unresolved limits from reports | absent attempt has no success rate |
| C. Learning and follow-up | memory records, adaptive decisions | Jev advice and owner rationale when supplied | prospective prediction, maturity, withdrawal |
| C. Operator session | supplied operator events | active minutes by role | comprehension check and wrong-action attempts |
| D. Close the cohort | all observed slots and four-way reconciliation | effort totals when usage and operator events carry them | verified defensible human decisions |

## Evidential limits

- **AI is not a human rater.** Multiple AI contexts can support a controlled AI-assisted study, but they are not independent human ratings. An endpoint that needs human evidence stays unverified.
- **A manifest hash is not a point-in-time certificate.** It proves which artifact was consumed, not that vintages, clocks, identity and exits are correct.
- **A missing observation is unknown.** `NOT_RECORDED` and `MISSING_DELIVERY` are not zero, and no rate is computed from survivors.
- **Costs are estimates** unless a settled field is present. Token counts are not invoices.
- **Prompt text and licensed raw data are not copied.** Only prompt hashes and lengths, card hashes, structured measurement fields and source references are retained.
- **This is not a scientific report.** It records process evidence and denominators; it makes no market, model or architecture claim.

## Tests

`python -m unittest tests.test_evidence_v1` covers a complete synthetic cohort, a missing delivery that remains in the denominator, retained rejection and deferral reasons, source-change refusal and successful verification.
