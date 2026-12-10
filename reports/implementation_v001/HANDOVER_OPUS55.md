# Handover: independent review package

**2026-12-10. Branch `development/operational-v1`. Offline synthetic evidence only.**

This package is for an independent reviewer. It states the exact state, where the evidence is, what has already been checked, and which claims must not be repeated without new evidence. It is written so that every consequential assumption can be challenged and every result reproduced. It is not written to persuade.

## 1. Exact state

- Repository: `https://github.com/jarems421/ai-assisted-quantitative-research`.
- Base of the completion work: `b993142` (`development/operational-v1` before integration).
- Integrated branch: `development/operational-v1`, draft PR #50, **not merged to `main`**.
- Integration branch in the working copy: `integration/pre-opus`, merged into `development/operational-v1` for this handover.
- Accepted source state and its exact hash: `reports/implementation_v001/INTEGRATION_ACCEPTANCE_2026-12-10.md`. Any commit after that record changes documentation only, and the record says so.
- Reviewed inventory: 136 test modules, `python -m src.research.offline_checks --inventory`.
- Canonical architecture and operating guide: `docs/research_lifecycle_v001.md` (one document, deliberately).
- Readiness: `reports/implementation_v001/READINESS.md` (10 PASS, 7 PARTIAL, 0 FAIL, 1 EXTERNALLY BLOCKED).
- Scientific completion detail: `reports/implementation_v001/SCIENTIFIC_COMPLETION_V001.md`.
- Intelligence completion detail: `reports/implementation_v001/INTELLIGENCE_LOOP_COMPLETION.md`.
- Evidence and operations detail: `reports/completion_evidence_operations_v001.md`.
- Battle completion detail: `reports/battle_v002/COMPLETION_V001.md`.
- Pilot protocol: `docs/pilot_10_experiment_v001.md`.
- Data access and owner actions: `docs/data_access_v002.md`.

## 2. What changed in this integration pass

Four completion branches were merged into one history and then corrected. The corrections are real defects found by running the branches together, not style:

| Defect | Effect | Correction |
| --- | --- | --- |
| `LAB_CAMPAIGN_V002` (scientific branch) against V001 fixtures (evidence branch) | Three point-in-time tests asserted against a schema the campaign no longer accepted | Fixtures migrated to V002; the eligibility test now builds a schema-faithful campaign and replaces only the dataset binding |
| `comparison_family` missing from the Scout experiment field set | A Scout handoff could not be pasted into a V002 campaign | Field added to the declaration, the handoff validator and the operational field set; the test that derives the set from the Lab source now passes |
| No campaign consumer for the Scout handoff | The intelligence layer produced a validated handoff that nothing read | `lab_v1/consumer.py` and `lab_v1 campaign-from-handoff`; the integrated lifecycle test runs the resulting campaign |
| No provider path for the operational Scout | Only an injected fixture could run | `intelligence_v1/provider_transport.py`: authorisation record, credential from a named variable, call/token/money ceilings, bounded retries, structured replies, audit metadata, recorded replay; the Scout still refuses it without `authorised=True` |
| Review inventory conflict in four branches | The reviewed list of test modules could not be trusted | Rebuilt from the final test code with each side's review notes retained |

## 3. The canonical lifecycle

`docs/research_lifecycle_v001.md` is the reference: component map, operating commands, modes, authority model, provider activation steps, legacy surfaces and limits.

The chain that is now demonstrated by code, end to end, in
`tests/test_research_lifecycle_v1.py`:

1. `operational.objective` binds question, family, budget, sources, feasibility and stops.
2. `operational.run` calls an injected provider, applies three anchored critics, one refinement, duplicate control and writes a validated `SCOUT_TO_LAB_HANDOFF_V001`.
3. `consumer.build` reads that handoff, re-derives its hash, copies every experiment field and writes a `LAB_CAMPAIGN_V002` manifest plus a source binding.
4. `campaign.check` prices the plan; `campaign.run` executes the real Crucible, Whetstone and Temper engines on the Lab synthetic dataset and writes the ledger, PBO, deflation and confirmation.
5. `jev.diagnose` interprets the recorded stage result; the evidence hash is the stage result hash, and nothing is changed.
6. The recorded outcome becomes a memory row; `knowledge.Index` ranks it; the second generation's own prompt contains it, and the first generation's context provably did not.

Battle V002 is bound to the confirmation, not to a scalar forecast: `lab_v1 battle-strategy`, `battle-strategy-verify`, `battle-lifecycle`, `battle-demo` in `src/research/lab_v1/battle_lifecycle.py`.

## 4. Where to start

1. Read `docs/research_lifecycle_v001.md` and this file.
2. Read `AGENTS.md` sections "Scientific completion", "Intelligence loop", "Evidence and operations", "Battle", "Research lifecycle integration".
3. Run `python -m src.research.lab_v1 doctor`.
4. Run `python -m src.research.offline_checks --inventory`.
5. Run `python -m unittest tests.test_research_lifecycle_v1`.
6. Run the rehearsals and compare with `reports/implementation_v001/INTEGRATION_ACCEPTANCE_2026-12-10.md`.
7. Read the demo `summary.json` and `confirmation.json`, then `git log --oneline b993142..HEAD`.

## 5. Highest-value review targets

These are the places where a defect would change a scientific conclusion.

| Area | File | Question |
| --- | --- | --- |
| Trial count and dispersion | `lab_v1/driver.py`, `lab_v1/campaign.py` | Does the final DSR use the complete selection family and a defensible dispersion? Can a candidate be eligible through the null approximation? Is a distinct base Temper configuration the right selection unit, and are tuning candidates and cost stress correctly outside it? |
| PBO grouping | `campaign.py` `_build_pbo`, `_pbo_screen` | Does every comparable completed configuration enter the right group? Can one group's pass qualify another group's candidate? Can a family be split after results? |
| Inference calibration | `whetstone_v1/inference.py`, `lab_v1/accounting.py`, `tests/test_inference_calibration_v1.py` | Is the measured size (0.14 at 60 dependent periods) acceptable, and is the 24-period floor the right restriction? Would a block bootstrap be defensible where HAC is not? |
| Target-horizon purge | `whetstone_v1/tuning.py`, `whetstone_v1/evaluation.py` | Can any inner or outer training row's target reach its test start? |
| Confirmation | `driver.py` confirmation path | Is the confirmation period fixed before results? Can any confirmation outcome select a parameter or a candidate? |
| Dataset identity and eligibility | `lab_v1/pit.py`, `quality.py`, `eligibility.py`, `investigation.py` | Can a panel be relabelled, re-sourced or re-dated without refusal? Can a caller-controlled declaration overstate an eligibility grade? Can a `NOT_COMPUTED` quality state qualify a serious campaign? |
| Scout to campaign handoff | `intelligence_v1/operational.py`, `lab_v1/consumer.py` | Can any experiment field change between the handoff and the campaign? Can a deferred card disappear silently? |
| Provider pathway | `intelligence_v1/provider_transport.py` | Can a budget be exceeded, a credential leak into a record, a failure fall back to another model, or a replay accept a different request? |
| Memory loop | `campaign.py` `_prior`, `intelligence_v1/knowledge.py` | Can a forged brief or a mismatched taxonomy change a later experiment? Can an investigation see its own outcome? |
| Battle link | `lab_v1/battle_bridge.py`, `battle_lifecycle.py`, `battle_v1/forecast.py` | Is the freeze ordering correct, and can a Battle fault alter a confirmation? |
| Monitoring calibration | `battle_v1/monitoring.py` | The AR(1) `phi = 0.6` case crosses a nominal 5% boundary about 23% of the time. Is an alert-only reading enforced everywhere, and is the boundary honest about dependence? |
| Reproducibility | `lab_v1/repro.py` | Are the 63 "bindings-only" comparisons genuinely substantive? Can a normalisation hide a changed scientific value? |
| Offline guard | `src/research/offline_checks.py`, `tools/guarded_shards.py` | Was anything weakened to get green? Does the sharded run equal the sequential plan? |

## 6. Known open findings

The reviewer should re-check these, not assume they are fixed:

- Rank-IC inference is anti-conservative under about 120 periods; HAC at 60 dependent periods rejects a true null about 14% of the time. The 24-period floor restricts, it does not repair.
- Battle monitoring under AR(1) `phi = 0.6` crosses a nominal 5% boundary about 23% of the time. The decision is treated as an alert, and `STOP_ACCRUAL` is not a significance test. A dependence-aware boundary is not implemented.
- Short IC series and thin PBO groups stay `UNRESOLVED_INSUFFICIENT_PERIODS` and `NOT_COMPUTED`. That is honest, not solved.
- Capacity, borrow, execution, corporate-action economics and vendor completeness are `UNKNOWN`. Prices are close-to-close and costs are simple.
- Legacy V001 dataset manifests do not bind source metadata. They are retained for historical reproducibility.
- `pipeline_v1`, `loop_v1` and `search_v1` remain executable with older schemas. They are documented as historical and are not extended.
- No whole-campaign byte-for-byte re-derivation in a second clean checkout has been done on the final commit. Reproduction tooling and an adversarial test exist.
- No Scout output has a human rating, so no measurement-ready rate exists. The comparison infrastructure is executable; the human evidence is not.
- The provider pathway has been exercised only with an injected transport and a fictional credential. No live call is authorised.

## 7. Claims that are not supported

Do not repeat these without new evidence:

- any real-market association, edge, forecast or calibrated probability;
- any human rating or measurement-plan quality result;
- any licence, institutional access or vendor permission;
- any prospective validation, paper result or live accounting;
- any claim that the intelligence layer improves research over a control;
- any claim that the 10-experiment pilot has run. It has a protocol only;
- any claim that a unit test, a build or a synthetic rehearsal verifies scientific meaning.

## 8. Reproduction commands

```sh
python -m src.research.offline_checks --inventory
python -m src.research.offline_checks
python -m src.research.public_checks
python -m unittest tests.test_research_lifecycle_v1
python -m src.research.lab_v1 demo --out <tmp>/lab10 --experiments 10
python -m src.research.lab_v1 demo --out <tmp>/lab50 --experiments 50
python -m src.research.lab_v1 demo --out <tmp>/lab100 --experiments 100
python -m src.research.lab_v1 battle-demo --out <tmp>/battle
python -m src.research.lab_v1 pit-demo --out <tmp>/evidence-demo
python -m src.research.intelligence_v1 loop-demo --out <tmp>/intel-demo
python -m src.research.docs_index build
python tools/guarded_shards.py --help
```

`python -s` is required on a Windows host with a user-site `glcontext`. The guard is unchanged from the reviewed version.

## 9. Decision the reviewer must make

Either (a) accept the branch as an offline research method with the stated limitations, or (b) name the defect and the reproducible test that changes the conclusion. A style preference is not a blocker. A missing scientific guard is.
