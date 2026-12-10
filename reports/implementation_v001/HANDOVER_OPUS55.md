# Handover: independent review package

**2026-12-10. Branch `development/operational-v1`. Offline synthetic evidence only.**

This package is for an independent reviewer. It states the exact state, where the evidence is, what has already been checked, and which claims must not be repeated without new evidence.

## 1. Exact state

- Repository: `https://github.com/jarems421/ai-assisted-quantitative-research`.
- Base: `accc25d`.
- Branch: `development/operational-v1`, not merged to `main`.
- Worktree: `C:/Users/runni/quant-operational-v1`.
- Reviewed inventory: 126 test entries, 1,799 declared tests.
- Docs index: 290 documents.
- Full verification record: `reports/implementation_v001/VERIFICATION.md`.
- Integration record: `reports/implementation_v001/INTEGRATION_VERIFICATION.md`.
- Readiness: `reports/implementation_v001/READINESS.md`.
- Operating reference: `docs/operational_integration_v001.md`.
- Pilot protocol: `docs/pilot_10_experiment_v001.md`.
- Data access: `docs/data_access_v001.md`.

## 2. Where to start

1. Read `AGENTS.md` sections Lab, evidence, intelligence and operational integration.
2. Run `python -s -m src.research.lab_v1 doctor`.
3. Run `python -s -m src.research.offline_checks --inventory`.
4. Run the demo: `python -s -m src.research.lab_v1 demo --out <temp>`.
5. Read the demo `summary.json` and `confirmation.json`, then `git log --oneline accc25d..HEAD`.

## 3. Highest-value review targets

These are the places where a defect would change a scientific conclusion.

| Area | File | Question |
| --- | --- | --- |
| Trial count and dispersion | `src/research/lab_v1/driver.py`, `campaign.py` | Does the final DSR use the complete selection family and a defensible dispersion? Can a candidate be eligible through the null approximation? |
| PBO grouping | `campaign.py` `_build_pbo`, `_pbo_screen` | Does every comparable completed configuration enter the right group? Can one group's pass qualify another group's candidate? |
| Target-horizon purge | `src/research/whetstone_v1/tuning.py`, `src/research/whetstone_v1/evaluation.py` | Can any inner or outer training row's target reach its test start? |
| Confirmation | `driver.py` confirmation path | Is the confirmation period fixed before results? Can any confirmation outcome select a parameter or a candidate? |
| Dataset identity | `src/research/lab_v1/pit.py`, `investigation.py` | Can a panel be relabelled, re-sourced or re-dated without refusal? Is the ingestion clock enforced? |
| Handoff binding | `campaign.py`, `investigation.py` | Is the exact handoff hash bound in the plan, and re-verified before the run? |
| Memory loop | `campaign.py` `_prior`, `intelligence_v1/knowledge.py` | Can a forged brief or a mismatched taxonomy change a later experiment? |
| Battle link | `lab_v1/__main__.py` demo, `battle_v1/forecast.py` | Is the freeze ordering correct, and can a Battle fault alter a confirmation? |
| Offline guard | `src/research/offline_checks.py` | Was anything weakened to get green? The guard diff should be empty relative to `accc25d`. |

## 4. Known open findings

The reviewer should re-check these, not assume they are fixed:

- Battle quantile CRPS treats quantile values as an equal-weighted sample.
- Battle PBO group key omits the quantile-level set.
- Battle monitoring, paper and board state-hash bindings are weaker than the contract standard.
- Battle export omits pending forecasts.
- Legacy V001 dataset manifests do not bind source metadata. The V001 builder is retained for the demo; V002 binds identity.
- Quality `NOT_COMPUTED` and restatement gates are not pilot-grade for real data.
- No automatic consumer exists for Scout generation, Jev advice or Battle V002 strategy states.
- A 100-experiment campaign is not demonstrated. The reviewed cap is 300 stage runs; 100 experiments need 300 before tuning and cost variants.

## 5. Claims that are not supported

Do not repeat these without new evidence:

- any real-market association, edge, forecast or calibrated probability;
- any human rating or measurement-plan quality result;
- any licence, institutional access or vendor permission;
- any prospective validation, paper result or live paper accounting;
- any claim that the intelligence layer improves research over a control;
- any claim that the 10-experiment pilot has run. It has a protocol only.

## 6. Reproduction commands

```sh
python -s -m src.research.offline_checks --inventory
python -s -m src.research.offline_checks
python -s -m src.research.public_checks
python -s -m src.research.lab_v1 demo --out /tmp/lab-demo
python -s -m src.research.lab_v1 demo --out /tmp/lab-50 --experiments 50 --max-stage-runs 300
python -s -m src.research.lab_v1 pit-demo --out /tmp/evidence-demo
python -s -m src.research.intelligence_v1 demo --out /tmp/intel-demo
python -s -m src.research.battle_v1 validate --strategy <strategy.json>
```

`python -s` is required on a Windows host with a user-site `glcontext`. The guard is unchanged.

## 7. Decision the reviewer must make

Either (a) accept the branch as an offline research method with the stated limitations, or (b) name the defect and the reproducible test that changes the conclusion. A style preference is not a blocker. A missing scientific guard is.
