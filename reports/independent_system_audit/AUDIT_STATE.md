# Audit log

Baseline on main, 12 December 2026, f07d142ad756fbedf74d1403b5e1e60d9b650a57 plus 16 pre-existing working files identified by raw SHA-256 in [overlay](evidence/overlay.sha256). Audit the effective tree. No owner files staged. The hashes identify versions, they cannot reconstruct an unavailable patch.

Phase 1 prior recorded in VISION_AND_PRINCIPLES. Programme register, instructions, owner trajectory and empirical plan read. Next map the conductor, then intake and clocks, engines, selection, operations, integrated challenge and calibration review. Cross-cutting questions are false negatives, new evidence, claim identity and cost. Literature anchors in the prior.

## Checkpoint across 12–13 December

Other work committed dd9160c then ec33ce8d84d9d6d205e091edb89cb2316b30e770 on main. The latter is the **final audited source** for this pass. The first audit commit 4e99f85 added only this directory. Compared all 16 initial fingerprints to ec33ce8 and inspected the 24-file cumulative change from 4e99f85. Initial overlay matches final claims, driver, engine_v2, demo, calibrate_campaign and four of the original five modified test files. Differences in campaign, feasibility, features, test_feasibility and three documents supersede initial observations. Additional changes concern test fixtures and inventory.

- The original zero-date preflight reproduction is obsolete at ec33ce8. The new fold union and all-method primary floor work. The paired floor mismatch remains (20–21).
- Legacy feature verification now returns a distinct non-replay status after hash checks (08,33). New outcomes, joint control, training, temporal and accounting probes were rechecked against the committed state.
- The initial moving-tree suite showed errors and failures before its session ended. No complete original count or attribution is available. Treat that attempt as inconclusive. A fresh fixed-source suite is recorded separately.

Phases 1–5 reviewed. [Register](FINDINGS_REGISTER.md) has 39 decisions and [research](RESEARCH_REFERENCES.md) has 14 source groups. [Diagnostics](evidence/checks.py) and two demo paths executed on ec33ce8. Next consolidate cross-stage traces, compare alternatives, report tests and calculate calibration precision. Core dependency chain is measured population → valid clock → testable endpoint → controlled promotion → faithful memory. Open empirical questions concern loss of simple and nonlinear opportunities, independent generalisation and learning per owner hour.

## Closeout on 13 December

All six phases completed. [Read first](FINAL_AUDIT.md) · [architecture and traces](ARCHITECTURE_REVIEW.md) · [calibration](CALIBRATION_REVIEW.md). Added finding 40 after checking the panel test's actual ranks and 41 after comparing the scaffold to the Battle contract. The final register has 41 entries. No remaining audit phase. Remaining real-data and causal questions require evidence outside this review. The next justified engineering task, if authorised, is the bounded decision-record and truth checks in the final report.

### Verification

Windows, Python 3.13.15, NumPy 2.2.6, SciPy 1.15.3, statsmodels 0.14.6, scikit-learn 1.9.1. From the repo root on ec33ce8, 31 modules, **516 tests passed in 725.343 seconds**. No full discovery, live actions, historical regeneration or Phase B sweep. The first moving-tree attempt was superseded, not counted. The command for the completed run uses the following modules.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$modules = @(
  "adaptive_dimensions_v1","adaptive_v1","battle_integrity_v3","battle_lab_bridge",
  "battle_v2","claim_grade_v1","crucible_v1","feasibility_v1","features_population_v1",
  "inference_v2","integration_acceptance_v1","lab_v1","memory_record_v2","pit_dataset_v1",
  "pit_eligibility_v1","pit_provenance_v2","programme_v1","provider_budget_v2",
  "provider_registry_v2","selection_v3","temper_v1","temper_v2","whetstone_v1",
  "whetstone_v2","run_anchor_v1","status_rederivation_v1","scout_handoff_v2",
  "measurement_plan_v2","jev_live_v1","critique_refinement_v2","evaluation_v2"
) | ForEach-Object { "tests.test_$_" }
python -m unittest @modules
python -Bu reports/independent_system_audit/evidence/checks.py
```

checks.py is a measurement script. Its exit status alone is not a scientific pass. Compare printed observations with the register. Its synthetic helper imports intentionally pin it to this repository generation. No real panels are read. The suite's inference tests reported raw two-sided size .065 at T=36 under AR(1) .6 and .072 on each 250-replication panel fixture. Their assertions allow .10 and .11 respectively. These are different criteria from Phase B. See finding 40.

Two additional full demo controls used the following equivalent reproduction in Python.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from src.research.lab_v1.__main__ import demo
from src.research.lab_v1 import campaign
import json

for incremental in (False, True):
    with TemporaryDirectory() as temp:
        root = Path(temp) / "EXP999"
        demo(root, incremental=incremental)
        summary = json.loads((root / "run/summary.json").read_text())
        print(incremental, campaign.status(root / "run")["status"])
        print([(r["id"], r.get("stop_reason")) for r in summary["experiments"]])
        print((summary.get("confirmation") or {}).get("status"))
```

Browser review used a temporary workstation Store and loopback make_server, synthetic draft, headless Edge via Playwright with local GETs only. No browser mutation of the real store. Limitations and observed views are in the architecture review.
