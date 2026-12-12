# Research lifecycle V001: canonical architecture and operating guide

**2026-12-10. Branch `development/operational-v1`. Offline synthetic evidence only.**

This is the single reference for how Research OS fits together and how to operate
it. Architecture and operating steps are in one document on purpose: a second
document would drift from this one.

Nothing here authorises trading, capital, an order, a paid provider call or a
scientific conclusion. Every record this system writes carries `authorises: []`.

## 1. What the system is

An offline research laboratory. It turns a research objective into a declared,
reproducible investigation, executes that investigation on a bound dataset,
counts every trial it spent, and records what happened so that later research can
use it.

The lifecycle:

```
owner objective
  -> Scout: lanes, three critics, one refinement, validated handoff   (intelligence_v1)
  -> Lab campaign manifest from that handoff                          (lab_v1.consumer)
  -> owner confirms one plan sha256                                    (lab_v1.campaign)
  -> Crucible -> Whetstone -> Temper, per declared experiment          (lab_v1.driver)
  -> selection accounting, PBO, deflation, one confirmation            (lab_v1.campaign)
  -> Jev diagnosis of the recorded result                              (intelligence_v1.jev)
  -> Armoury memory; the next generation reads it                      (lab_v1.memory)
  -> bounded adaptive child, one changed dimension                     (intelligence_v1.adaptation)
  -> Battle V002 strategy state, forecast, observation, monitoring     (lab_v1.battle_lifecycle)
  -> research feedback and execution boundary (grants nothing)         (battle_v1.feedback)
```

`lab_v1` is the conductor. No other module starts a stage, approves a plan or
writes a campaign result.

## 2. Components and their one job

| Component | Module | One job |
| --- | --- | --- |
| Lab | `src/research/lab_v1/` | The only campaign conductor: dataset, plan, budget, ledger, accounting, confirmation, index, recovery. |
| Campaign consumer | `lab_v1/consumer.py` | Copy a validated Scout handoff into a `LAB_CAMPAIGN_V002` manifest without changing one experiment field. |
| Scout (operational) | `intelligence_v1/operational.py` | Objective, lane prompts, three critics, one refinement, validated handoff. |
| Provider pathway | `intelligence_v1/provider_transport.py` | One authorised, budgeted, audited, replayable transport. No vendor SDK, no socket. |
| Jev | `intelligence_v1/jev.py` | Interpret one recorded stage result; abstain when evidence is thin. |
| Memory | `lab_v1/memory.py`, `intelligence_v1/knowledge.py` | Read-only index over recorded outcomes and Armoury rows. |
| Adaptation | `intelligence_v1/adaptation.py` | Propose a hash-frozen child with one changed dimension and a bounded budget. |
| Evidence | `lab_v1/pit.py`, `quality.py`, `eligibility.py`, `investigation.py`, `evidence_plan.py` | Point-in-time panel, fifteen quality gates, eligibility grade, review tier, investigation handoff. |
| Search stages | `crucible_v1/`, `whetstone_v1/`, `temper_v1/` | One association, one walk-forward predictive evaluation, one cost-aware backtest. |
| PBO | `temper_v1/pbo.py`, `lab_v1/campaign.py` | CSCV over a declared comparison family. A single backtest has no PBO. |
| Battle | `battle_v1/`, `lab_v1/battle_bridge.py`, `lab_v1/battle_lifecycle.py` | Freeze one strategy state from a confirmation, score it forward once, monitor, feed back. |
| Operations | `lab_v1/ops.py`, `repro.py`, `study_readiness_v1/tiers.py` | Locks, recovery, reproducibility comparison, review tiers. |

## 3. Operating the canonical path

Every command is offline and needs no network. Use `python -m ...` from the
repository root. `<tmp>` is any directory outside the repository.

### 3.1 Declare and generate (Scout)

```
python -m src.research.intelligence_v1 providers --role GENERATION
python -m src.research.intelligence_v1 protocol --arms GENERATION_LANES --batches 8
python -m src.research.intelligence_v1 compare --protocol GENERATION_LANES
```

`operational.objective(...)` binds the question, the campaign family, the budget,
the source catalogue with its access states, the feasibility list and the source
stops. A route recorded as `STOPPED` can never also be declared `ACCESSIBLE`.

`operational.run(session, lane, provider, out, specs=...)` calls only an injected
fixture, or an authorised provider when the caller passes `authorised=True` and
the provider carries a verified authorisation record. It writes
`<out>/session.json`, whose `handoff` member is the validated
`SCOUT_TO_LAB_HANDOFF_V001` value.

A card that keeps an unaddressed `HARD` criticism, repeats a batch fingerprint or
repeats a supported prior result is **deferred with a named reason**, never
silently dropped.

### 3.2 Bind the campaign (consumer)

```
python -m src.research.lab_v1 campaign-from-handoff \
  --handoff <scout>/session.json --out <campaign> \
  --campaign-id LAB-001 --question "..." \
  --dataset <panel>/manifest.json --dataset-sha256 <sha256> \
  --specs specs.json --rules rules.json
```

`specs.json` maps each accepted experiment id to its three dataset-bound spec
paths. `rules.json` is the declared budget. The consumer re-derives the handoff
hash, validates it against the Lab contract, copies every experiment field
unchanged, writes `campaign.json` and `source_binding.json` once, then runs
`check`. It does not approve the plan and it does not run the campaign.

### 3.3 Approve and run (Lab)

```
python -m src.research.lab_v1 check   --manifest <campaign>/campaign.json
python -m src.research.lab_v1 run     --manifest <campaign>/campaign.json \
  --out <campaign>/run --owner <name> --confirm <plan_sha256>
python -m src.research.lab_v1 status  --out <campaign>/run
python -m src.research.lab_v1 report  --out <campaign>/run
```

`check` prices the plan before any run: stage runs, model fits, tuning
configurations and cost-stress runs, each against an owner-declared ceiling.
`run` refuses a changed dataset, a changed spec, a different plan hash or an
existing result. Every executed stage run, including an error or a repeat, is
appended to the hash-chained trial ledger. The ledger is the multiple-testing
count.

### 3.4 Interpret and remember

```
python -m src.research.intelligence_v1 diagnose --record <record>.json --knowledge <memory-root>
python -m src.research.intelligence_v1 brief    --knowledge <memory-root> --question "..."
python -m src.research.armoury_v1 ...           # read-only retrieval, AGENT_SUMMARY rows only
```

Jev reads the recorded stage result, its hash and its design fields. It abstains
when the record is thin; it never changes a scientific classification. A memory
brief is an index over recorded rows; it cannot change one.

### 3.5 Adapt, confirm, go forward

```
python -m src.research.intelligence_v1 taxonomy        # failure classes and blockers
python -m src.research.lab_v1 adaptive-compile         # declare one changed dimension
python -m src.research.lab_v1 adaptive-execute         # run it through the conductor
python -m src.research.lab_v1 battle-strategy          # freeze one strategy state
python -m src.research.lab_v1 battle-strategy-verify   # re-derive it from artifacts
python -m src.research.lab_v1 battle-lifecycle         # freeze, value, observe, score, feedback
python -m src.research.lab_v1 battle-demo --out <tmp>  # synthetic end-to-end
```

An adaptive child has a stable parent, one changed dimension, an evidence-linked
justification and a bounded budget. Cost-only chains are restricted, and a
confirmatory parent is never adapted. Confirmation data never enters exploratory
adaptation. All eight dimensions compile: MODEL, MEASUREMENT, COST, PORTFOLIO,
HORIZON, POWER, POPULATION and REPLICATION. A sample-dependent child needs a
verified child dataset. A longer horizon needs a rebuilt target and regenerated
folds; a field-only relabel is refused. A replication needs zero observation
overlap with the parent. No child acquires data.

## 4. Canonical modes

| Mode | How it is expressed | What stays fixed |
| --- | --- | --- |
| Fixed predeclared campaign | `selection.policy: FIXED`, one `plan_sha256` | Declaration order, one confirmation |
| Bounded adaptive exploration | `selection.policy: ADAPTIVE_UCB1` | Only the order of declared experiments may change, from ledger pass/fail history |
| Independent confirmation | one create-once confirmation dataset after the selection range | The candidate set and its procedure, fixed before results |
| Prospective research | `battle-lifecycle` on a forward panel | The frozen strategy state and the declared monitoring design |
| Intelligence evaluation | `intelligence_v1 compare` / `protocol` | Arms, batches and the blind human rating protocol |
| Synthetic rehearsal | `lab_v1 demo --experiments N` | Fixture data only, labelled `SYNTHETIC` |
| Real-data research | the same commands on a licensed, verified `LAB_DATASET_V002` | Owner authority, custody record, licence |

`docs/pilot_10_experiment_v001.md` is the real-data protocol. It needs a licence
and an owner spend decision; nothing in the repository substitutes for them.

## 5. Resource accounting

One place: `lab_v1/accounting.py`. A plan reserves

- stage runs (Crucible + Whetstone + Temper cost variants, plus handoff rows),
- model fits,
- tuning configurations,
- cost-stress runs,

each with an owner ceiling in the plan hash. `max_stage_runs` may be up to 2000.
A reservation is exact for the declared specs; a different baseline or tuning mix
reserves a different number. The trial count for the deflated Sharpe is the count
of **distinct base Temper configurations**, and its dispersion comes from the
same strategies. Tuning candidates, cost stress and stage runs are reported
separately, with a sensitivity at the declared experiment count.

## 6. Authority model

- One owner confirmation of the exact `plan_sha256` covers one campaign.
- A typed hash is an **attestation**, not authentication and not a signature.
- Additional owner acts are required for: new data access, licence acceptance,
  paid provider activation or spend, a material scope change, and any human
  scientific review or M/H decision.
- Assistants never author or complete an owner record, an M review, a stop
  attestation or a scope claim.
- A review tier changes the review evidence and the execution route, never the
  result. `HIGH` routes a confirmatory claim to a Level A packet; a Lab campaign
  refuses it as `HANDOFF_REVIEW_ROUTE_NOT_LAB` instead of pretending to review it.

## 7. Provider activation

Activation is configuration, not new code:

1. Choose the model and adapter from the recorded registry
   (`python -m src.research.intelligence_v1 providers`). Prices are list prices
   with a verification date; a stale entry refuses.
2. Write one authorisation record with `provider_transport.authorisation(...)`:
   owner, adapter, model, role, call ceiling, token ceiling, money ceiling, retry
   ceiling, timeout and the credential variable name. The record is bound by hash.
3. Put the credential in that environment variable for the process only.
4. Pass an injected transport to `AuthorisedProvider`, and pass
   `authorised=True` to the Scout.
5. Keep the audit file and any recorded replies. `record_reply` and
   `ReplayTransport` make the run reproducible without a second live call.

A failed call is classified, counted and recorded. There is no fallback model, no
fallback provider and no release of the worst-case money reservation.

## 8. Legacy surfaces and their status

| Surface | Status | Meaning |
| --- | --- | --- |
| `pipeline_v1`, `loop_v1`, `search_v1` | Historical, kept for reproducibility | They orchestrate the same stages with earlier schemas. Do not start new work there. |
| `lab_v1 demo` | Current | Synthetic acceptance and scale rehearsal. |
| `opportunity_scout/` (V004, N1, critic, providers, scan) | Frozen, offline | Research-card archive and its gates. Not in the campaign path. |
| `quarry_v1`, `source_v1`, `source_custody_v1` | Offline interfaces | Custody and retrieval records. A real retrieval needs an owner scope and stop attestation. |
| `graph/` | Offline projection | Read-only over ledgers. R4 is `NOT_RUN`. |

## 9. Known limits

- Every result in this repository is synthetic or retrospective. No market claim
  is established, and no live provider or licensed dataset has been used.
- Rank-IC inference is anti-conservative under about 120 periods; HAC at 60
  dependent periods still rejects a true null about 14% of the time. Short IC
  series stay `UNRESOLVED_INSUFFICIENT_PERIODS`.
- Battle monitoring under an AR(1) process with `phi = 0.6` crosses a nominal 5%
  boundary about 23% of the time. Treat a crossing as an alert, not a test.
- Capacity, borrow and execution are `UNKNOWN`. Prices are close-to-close and
  costs are simple.
- No human has rated any Scout output, so no measurement-ready rate exists.

## 10. Reproduce the evidence

```
python -m src.research.lab_v1 doctor
python -m src.research.offline_checks --inventory
python -m src.research.offline_checks                     # guarded additional suite
python -m unittest tests.test_research_lifecycle_v1       # the integrated chain
python -m src.research.lab_v1 demo --out <tmp>/lab10 --experiments 10
python -m src.research.lab_v1 battle-demo --out <tmp>/battle
python -m src.research.docs_index build
```

`reports/implementation_v001/INTEGRATION_ACCEPTANCE_2026-12-10.md` records the
results of exactly these commands against the committed source.
