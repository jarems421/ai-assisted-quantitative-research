"""WP-20: the owner front door, its scaffold and its surface classification."""
from __future__ import annotations

import json
import re
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from datetime import date, timedelta
from pathlib import Path

from src.research.lab_v1 import LabError
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import init as I
from src.research.lab_v1 import programme as PR
from src.research.lab_v1.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
COMMAND = re.compile(r'sub\.add_parser\("([^"]+)"')


def _json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _dataset(base):
    """A small synthetic panel: 2 entities, 30 dates, 60 rows."""
    start = date(2021, 1, 4)
    rows = ["date,entity,price"]
    for offset in range(30):
        when = (start + timedelta(days=offset)).isoformat()
        for entity in ("E01", "E02"):
            price = 100.0 + offset + (0.5 if entity == "E02" else 0.0)
            rows.append(f"{when},{entity},{price:.4f}")
    raw = base / "raw.csv"
    raw.write_text("\n".join(rows) + "\n", encoding="utf-8")
    meta = {
        "schema": "LAB_DATASET_META_V001", "dataset_id": "SYN-OWNER-001",
        "version": "001", "fixture": "SYNTHETIC",
        "source": {"kind": "SYNTHETIC_FIXTURE", "name": "owner journey fixture",
                   "licence": "SYNTHETIC_FIXTURE_ONLY", "received_at": "2026-12-11"},
        "columns": {"date": "date", "entity": "entity", "price": "price"},
        "universe": {"description": "2 synthetic entities", "survivorship": "UNKNOWN"},
        "known_defects": ["Synthetic fixture. No market claim."],
    }
    meta_path = base / "meta.json"
    _json(meta_path, meta)
    manifest, manifest_path = D.build(raw, meta_path, base / "dataset")
    return manifest, manifest_path


def _plan(base, manifest, manifest_path):
    folds = [
        {"train_start": "2021-01-04", "train_end": "2021-01-10",
         "test_start": "2021-01-15", "test_end": "2021-01-20"},
        {"train_start": "2021-01-04", "train_end": "2021-01-20",
         "test_start": "2021-01-25", "test_end": "2021-01-30"},
    ]
    value = {
        "schema": I.PLAN_SCHEMA, "campaign_id": "OWNER-001",
        "question": "Does the owner scaffold produce one checked plan?",
        "fixture": "SYNTHETIC",
        "dataset": {"manifest": manifest_path.relative_to(base).as_posix(),
                    "sha256": manifest["sha256"]},
        "programme": {"root": "programme", "programme_id": "PROG-OWNER-1"},
        "selection": {"policy": "FIXED"},
        "folds": folds,
        "experiments": [{
            "id": "EXP-001", "hypothesis_id": "HYP-001", "family": "TREND",
            "comparison_family": "EW-Q20", "features": ["x1"], "predictor": "x1",
            "signal": "x1", "review_tier": "STANDARD", "tags": ["synthetic"],
            "model": {"primary": "RIDGE", "params": {"alpha": 1.0}},
            "baseline": "TRAIN_MEAN",
        }, {
            "id": "EXP-002", "hypothesis_id": "HYP-002", "family": "TREND",
            "comparison_family": "EW-Q20", "features": ["x1"], "predictor": "x1",
            "signal": "x1", "review_tier": "STANDARD", "tags": ["synthetic"],
            "model": {"primary": "OLS", "params": {}},
            "baseline": "LINEAR",
        }],
        "rules": {"max_stage_runs": 40, "cost_multipliers": [1.0],
                  "maximum_pbo": 0.5, "max_signal_age_days": 5},
    }
    path = base / "plan.json"
    _json(path, value)
    return path, value


class OwnerJourneyTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="owner-journey-"))

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def _setup(self):
        manifest, manifest_path = _dataset(self.temp)
        out = self.temp / "run"
        out.mkdir()
        PR.create(out / "programme", programme_id="PROG-OWNER-1", owner="owner",
                  question="Does the owner scaffold produce one checked plan?",
                  claim_grade="EXPLORATORY")
        plan_path, plan = _plan(self.temp, manifest, manifest_path)
        return out, plan_path, plan

    def test_scaffold_is_deterministic_and_programme_bound(self):
        out, plan_path, _plan_value = self._setup()
        first = main(["init", "--plan", str(plan_path), "--out", str(out)])
        self.assertEqual(first, 0)
        campaign = json.loads((out / "campaign.json").read_text(encoding="utf-8"))
        self.assertEqual(campaign["programme"]["programme_id"], "PROG-OWNER-1")
        self.assertEqual(campaign["rules"]["max_experiments"], 2)
        checked = C.check(out / "campaign.json")
        self.assertEqual(checked["status"], "READY")
        second_dir = self.temp / "run-two"
        second_dir.mkdir()
        PR.create(second_dir / "programme", programme_id="PROG-OWNER-1", owner="owner",
                  question="Does the owner scaffold produce one checked plan?",
                  claim_grade="EXPLORATORY")
        second = main(["init", "--plan", str(plan_path), "--out", str(second_dir)])
        self.assertEqual(second, 0)
        again = C.check(second_dir / "campaign.json")
        self.assertEqual(checked["plan_sha256"], again["plan_sha256"])

    def test_refused_scaffold_writes_no_campaign(self):
        out, plan_path, plan = self._setup()
        plan["experiments"][0].pop("features")
        _json(plan_path, plan)
        self.assertEqual(main(["init", "--plan", str(plan_path), "--out", str(out)]), 2)
        self.assertFalse((out / "campaign.json").exists())

    def test_live_scout_without_authorisation_is_refused(self):
        batch = self.temp / "batch.json"
        _json(batch, {"batch_id": "B-1", "question": "q",
                      "catalogue": [{"source": "synthetic"}], "ideas": []})
        reply = self.temp / "reply.json"
        _json(reply, {"cards": []})
        result = main(["scout", "--batch", str(batch), "--reply", str(reply),
                       "--out", str(self.temp / "scout"), "--live"])
        self.assertEqual(result, 2)

    def test_offline_scout_lane_records_supplied_output(self):
        cards = []
        for index in range(2):
            cards.append({
                "title": f"card {index}", "mechanism": "synthetic mechanism",
                "predictor": "x1", "outcome": "target", "units": "return",
                "falsifier": "coefficient is zero", "source_route": "fixture",
                "uncertainty": "synthetic",
                "measurement": {"source": "fixture", "field": "x1", "join_key": "date",
                                "population": "synthetic entities", "window": "30 dates",
                                "expected_n": 20, "cheapest_weakening_check": "lag the signal",
                                "analyst_hours": 1.0},
            })
        batch = self.temp / "batch.json"
        _json(batch, {"batch_id": "B-1", "question": "q",
                      "catalogue": [{"source": "synthetic"}], "ideas": []})
        reply = self.temp / "reply.json"
        _json(reply, {"cards": cards})
        result = main(["scout", "--batch", str(batch), "--reply", str(reply),
                       "--out", str(self.temp / "scout")])
        self.assertEqual(result, 0)
        self.assertTrue((self.temp / "scout" / "batch.json").is_file())

    def test_progress_and_next_read_one_programme(self):
        out, _plan_path, _value = self._setup()
        result = main(["progress", "--programme", str(out / "programme")])
        self.assertEqual(result, 0)
        result = main(["next", "--programme", str(out / "programme")])
        self.assertEqual(result, 0)

    def test_interpret_refuses_a_run_that_is_not_verified(self):
        empty = self.temp / "not-a-run"
        empty.mkdir()
        with self.assertRaises(LabError) as caught:
            I.interpret_run(empty)
        self.assertIn("INTERPRET_NOT_VERIFIED", str(caught.exception))

    def test_objective_schema_is_strict(self):
        path = self.temp / "objective.json"
        _json(path, {"schema": I.OBJECTIVE_SCHEMA, "objective_id": "OBJ-1",
                     "question": "q", "motivation": "m", "claim_grade": "EXPLORATORY",
                     "lane": "FORGE_MEASURE",
                     "datasets": [{"sha256": "0" * 64, "fixture": "SYNTHETIC",
                                   "licence_ref": "SYNTHETIC_FIXTURE_ONLY"}],
                     "constraints": {"max_experiments": 1, "max_stage_runs": 20},
                     "authorises": []})
        self.assertEqual(main(["objective", "--path", str(path)]), 0)
        value = json.loads(path.read_text(encoding="utf-8"))
        value["unexpected"] = True
        _json(path, value)
        self.assertEqual(main(["objective", "--path", str(path)]), 2)

    def test_every_module_entry_point_is_classified(self):
        surface = (ROOT / "docs" / "LIVE_SURFACE.md").read_text(encoding="utf-8")
        modules = {path.relative_to(ROOT).as_posix()
                   for path in ROOT.glob("src/research/**/__main__.py")}
        rows = set(re.findall(r"^\| `(src/research/(?:[^`]+/)?__main__\.py)`", surface,
                              flags=re.MULTILINE))
        # Set equality catches an unclassified module, a stale row for a
        # deleted module, and a duplicated surface entry.
        self.assertEqual(modules, rows)

    def test_every_lab_command_is_classified(self):
        surface = (ROOT / "docs" / "LIVE_SURFACE.md").read_text(encoding="utf-8")
        source = (ROOT / "src/research/lab_v1/__main__.py").read_text(encoding="utf-8")
        commands = sorted(set(COMMAND.findall(source)))
        self.assertGreaterEqual(len(commands), 40)
        for command in commands:
            self.assertIn(f"`{command}`", surface, command)

    def test_cli_workflow_reaches_status_and_an_adaptive_child(self):
        root = self.temp / "owner-workflow"
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["demo", "--out", str(root), "--experiments", "3"]), 0)
            self.assertEqual(main(["status", "--out", str(root / "run")]), 0)
            self.assertEqual(main(["progress", "--programme", str(root / "programme")]), 0)
            self.assertEqual(main(["next", "--programme", str(root / "programme")]), 0)
        state = PR.load(root / "programme")
        run_id = next(iter(state["runs"]))
        campaign = json.loads((root / "campaign.json").read_text(encoding="utf-8"))
        experiment = next(row for row in campaign["experiments"] if row["id"] == "EXP-C")
        whetstone = json.loads((root / experiment["specs"]["whetstone"])
                               .read_text(encoding="utf-8"))
        primary = whetstone["model"]["primary"]
        stream = StringIO()
        with redirect_stdout(stream):
            code = main(["adaptive-compile", "--programme", str(root / "programme"),
                         "--run", run_id, "--experiment", "EXP-C", "--child", "E2E-CHILD",
                         "--dimension", "MODEL",
                         "--change", json.dumps({"from": primary, "to": "RIDGE",
                                                 "params": {"alpha": 1.0}}),
                         "--justification", "The declared model did not reach its skill gate."])
        self.assertEqual(code, 0)
        compiled = json.loads(stream.getvalue())
        self.assertEqual(compiled["checked"]["status"], "READY")
        self.assertEqual(compiled["card"]["failure_class"], "MODEL_FAILURE")
        self.assertEqual(compiled["card"]["dimension"], "MODEL")

    def test_readme_starts_with_the_seven_command_path(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## Owner path: seven commands", readme)
        for command in ("programme --root", "objective --path", "scout --batch",
                        "init --plan", "check --manifest", "run --manifest", "status --out"):
            self.assertIn(command, readme.split("## At a glance")[0])


if __name__ == "__main__":
    unittest.main()
