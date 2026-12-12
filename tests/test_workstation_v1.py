"""Forgehall workstation: declaration, synthetic build, sealed run, read models.

The campaign is the real Lab demo fixture. It runs the real conductor in a
temporary workspace. No provider, real market data, credential or capital.
"""
import http.client
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from src.research.workstation import WorkstationError, desktop
from src.research.workstation.server import make_server
from src.research.workstation.store import Store

REPO = Path(__file__).resolve().parents[1]


class WorkstationTests(unittest.TestCase):

    def test_edge_launch_uses_app_mode_without_fixed_bounds(self):
        from unittest.mock import patch

        with patch.object(desktop, "edge_paths", return_value=[Path(__file__)]):
            command = desktop.app_command()
        self.assertIn(f"--app={desktop.URL}", command)
        self.assertIn("--start-maximized", command)
        self.assertFalse(any(arg.startswith("--window-") for arg in command))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "hall"
        self.store = Store(root=self.root, repo=REPO)

    def _declare(self, question="Does a declared synthetic signal survive the full lab chain?",
                 owner="TEST_OWNER"):
        return self.store.create_objective(question, owner)

    def _wait(self, build_id, limit=180):
        deadline = time.time() + limit
        while time.time() < deadline:
            state = self.store.run_state(build_id)
            if state["state"] in {"COMPLETE", "FAILED", "INTERRUPTED"}:
                return state
            time.sleep(0.25)
        self.fail("run did not finish in time")

    def test_declare_build_and_refuse_a_wrong_seal(self):
        objective = self._declare()
        self.assertEqual(objective["status"], "DRAFT")
        build = self.store.create_build(objective["objective_id"])
        self.assertEqual(build["run"]["state"], "NOT_RUN")
        self.assertEqual(build["check"]["status"], "READY")
        self.assertEqual(len(build["plan_sha256"]), 64)
        self.assertEqual(build["question"], objective["question"])
        self.assertEqual(build["fixture"], "SYNTHETIC")
        self.assertEqual(len(build["experiments"]), 3)
        campaign = json.loads((self.root / "builds" / build["build_id"] / "campaign.json")
                              .read_text(encoding="utf-8"))
        self.assertEqual(campaign["programme"]["programme_id"], objective["objective_id"])
        declaration = json.loads((self.root / "builds" / build["build_id"] / "programme"
                                  / "programme.json").read_text(encoding="utf-8"))
        self.assertEqual(declaration["owner"], "TEST_OWNER")
        with self.assertRaises(WorkstationError):
            self.store.seal_build(build["build_id"], "TEST_OWNER", "0" * 64)
        with self.assertRaises(WorkstationError):
            self.store.seal_build(build["build_id"], "SOMEONE_ELSE", build["plan_sha256"])
        self.assertEqual(self.store.run_state(build["build_id"])["state"], "NOT_RUN")
        with self.assertRaises(WorkstationError):
            self.store.create_build(objective["objective_id"])

    def test_scout_rehearsal_compiles_reviewed_cards_and_runs(self):
        result = self.store.create_objective("Does noise attenuate prediction?", "James",
                                             scout_request={"focus": "weak", "limit": 10})
        review = result["scout"]
        self.assertEqual(review["calls"], ["GENERATION", "MEASUREMENT", "CRITIC",
                                           "CRITIC", "CRITIC", "REFINEMENT"])
        self.assertEqual(review["receipt"]["totals"]["attempts"], 10)
        self.assertEqual(review["comparison"]["score"], "NOT_RUN")
        self.assertEqual(len(review["findings"]), 1)
        self.assertEqual(review["cards"][0]["falsifier"], "Nonpositive coefficient.")
        ident = result["objective_id"]
        sheet = self.store.blind_sheet(ident)
        self.assertEqual(len(sheet["items"]), 6)
        self.assertFalse({"seed", "key", "arms"} & set(sheet))
        self.assertNotIn("FORGE_CONTROL", json.dumps(sheet))
        blind_path = self.root / "scout" / ident / "blind.json"
        blind_path.write_text("{}")
        with self.assertRaisesRegex(WorkstationError, "BLIND_SHEET_CHANGED"):
            self.store.blind_sheet(ident)
        built = self.store.create_build(ident)
        folder = self.root / "builds" / built["build_id"]
        plan = json.loads((folder / "campaign.json").read_text())
        handoff = json.loads((folder / "handoff.json").read_text())
        self.assertEqual(plan["schema"], "LAB_CAMPAIGN_V003")
        self.assertEqual(handoff["counts"], {"entered": 6, "cards": 2, "deferred": 0, "dropped": 4})
        self.assertEqual(plan["handoff_sha256"], handoff["handoff_sha256"])
        self.assertEqual([row["hypothesis"]["predictor"] for row in plan["experiments"]],
                         ["x1", "x1_weak"])
        for row in plan["experiments"]:
            specs = {key: json.loads((folder / path).read_text())
                     for key, path in row["specs"].items()}
            feature = row["hypothesis"]["predictor"]
            self.assertEqual(specs["crucible"]["variables"]["primary"], feature)
            self.assertEqual(specs["whetstone"]["variables"]["features"], [feature])
            self.assertEqual(specs["temper"]["variables"]["signal"], feature)
        self.assertEqual(built["run"]["state"], "NOT_RUN")
        self.store.seal_build(built["build_id"], "James", built["plan_sha256"])
        self.assertEqual(self._wait(built["build_id"])["state"], "COMPLETE")
        self.assertEqual(len(self.store.run_detail(built["build_id"])["experiments"]), 2)
        self.assertGreater(self.store.memory()["count"], 0)
        follow = self.store.create_objective(
            "Does synthetic noise change the signal?", "James",
            scout_request={"focus": "proxy", "limit": 6, "prior": built["build_id"]})
        self.assertEqual(follow["scout"]["lane"], "FORGE_M")
        self.assertGreater(follow["scout"]["memory"]["records"], 0)

    def test_scout_rejects_changed_review_and_untrusted_options(self):
        for options in ({"focus": "proxy", "limit": 6, "fixture": False},
                        {"focus": "invalid", "limit": 6}, {"focus": "proxy", "limit": 5}):
            with self.assertRaises(WorkstationError):
                self.store.create_objective("A synthetic question", "James", scout_request=options)
        objective = self.store.create_objective("A synthetic question", "James",
                                                scout_request={"focus": "proxy", "limit": 6})
        ident = objective["objective_id"]
        path = self.root / "scout" / ident / "review.json"
        content = json.loads(path.read_text())
        content["cards"][0]["predictor"] = "target"
        path.write_text(json.dumps(content))
        with self.assertRaisesRegex(WorkstationError, "SCOUT_REVIEW_CHANGED"):
            self.store.create_build(ident)
        self.assertFalse(list(self.root.glob("builds/*/campaign.json")))
        self.assertEqual(self.store.objectives_list()["count"], 1)

    def test_scout_requires_all_routes_before_spending(self):
        from src.research.intelligence_v1 import IntelligenceError
        from src.research.workstation import scout

        provider = scout.fixture_provider(self.root, {"objective_id": "OBJ-TEST", "owner": "James"},
                                          scout.responses("proxy"), 6)
        del provider.routing["routes"]["REFINEMENT"]
        with self.assertRaisesRegex(IntelligenceError, "PROVIDER_ROLES_MISSING.*REFINEMENT"):
            scout.op.run({"schema": scout.op.OBJECTIVE_SCHEMA}, "FORGE_MEASURE",
                         provider, self.root / "generation")
        self.assertEqual(provider.records, [])
        self.assertFalse((self.root / "spend.jsonl").exists())

    def test_sealed_run_completes_and_reads_verified_artifacts(self):
        objective = self._declare()
        build = self.store.create_build(objective["objective_id"])
        sealed = self.store.seal_build(build["build_id"], "TEST_OWNER", build["plan_sha256"])
        self.assertIn(sealed["state"], {"RUNNING", "COMPLETE"})
        state = self._wait(build["build_id"])
        self.assertEqual(state["state"], "COMPLETE", state)
        detail = self.store.run_detail(build["build_id"])
        self.assertEqual(detail["status"], "COMPLETE")
        self.assertEqual(detail["verify"]["status"], "VERIFIED",
                         detail["verify"].get("reason"))
        self.assertEqual(detail["confirmation"]["status"], "EXPLORATORY_CONFIRMED")
        self.assertEqual(detail["pbo"]["screen"], "PASS")
        self.assertEqual(detail["anchor"]["status"], "UNANCHORED")
        self.assertEqual(len(detail["experiments"]), 3)
        self.assertGreaterEqual(len(detail["candidates"]), 1)
        self.assertTrue(detail["equity"]["levels"])
        self.assertGreater(detail["equity"]["levels"][-1], 0)
        self.assertTrue(detail["equity"]["first_date"])
        self.assertEqual(detail["stages"][0]["state"], "DONE")
        experiment = self.store.experiment_detail(build["build_id"], "EXP-A")
        self.assertEqual(experiment["crucible"]["classification"], "SUPPORTED_ASSOCIATION")
        self.assertTrue(experiment["whetstone"]["series"])
        self.assertTrue(experiment["temper"]["levels"])
        self.assertEqual(experiment["confirmation"]["status"], "EXPLORATORY_CONFIRMED")
        memory = self.store.memory()
        self.assertGreaterEqual(memory["count"], 1)
        self.assertTrue(memory["facets"])
        self.assertTrue(self.store.memory(text=memory["items"][0]["predictor"])["items"])
        overview = self.store.overview()
        self.assertEqual(overview["counts"]["complete"], 1)
        self.assertEqual(overview["counts"]["confirmations"], 1)
        self.assertIn("SYNTHETIC", [row["key"] for row in overview["boundaries"]])
        complete_runs = self.store.complete_runs()
        self.assertEqual(complete_runs[0]["build_id"], build["build_id"])
        self.assertTrue(complete_runs[0]["question"])
        with self.assertRaises(WorkstationError):
            self.store.compare(build["build_id"], build["build_id"])
        findings = self.store.findings()
        self.assertEqual(findings["experiment_id"], "EXP001_SPY_AI_SELECTION")
        self.assertEqual(len(findings["periods"]), 4)
        self.assertEqual(len(findings["sha256"]), 64)
        # A changed result must never keep a cached VERIFIED verdict.
        run_dir = self.root / "builds" / build["build_id"] / "run"
        target = next((run_dir / "work").rglob("result.json"))
        target.write_bytes(target.read_bytes() + b"\n")
        tampered = self.store.run_detail(build["build_id"])
        self.assertNotEqual(tampered["verify"]["status"], "VERIFIED")

    def test_http_surface_serves_assets_and_declares(self):
        server = make_server(self.store, port=0)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1})
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.shutdown)
        port = server.server_address[1]
        self.assertTrue(desktop.healthy(
            timeout=2, url=f"http://127.0.0.1:{port}/api/health"))
        second = None
        try:
            second = make_server(self.store, port=port)
        except OSError:
            pass
        else:
            second.server_close()
            self.fail("a second engine bound the active loopback port")

        def call(method, path, body=None, headers=None):
            client = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            payload = json.dumps(body).encode() if body is not None else None
            client.request(method, path, body=payload,
                           headers={"Content-Type": "application/json", **(headers or {})})
            response = client.getresponse()
            raw = response.read()
            client.close()
            return response.status, raw

        status, raw = call("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"FORGEHALL", raw)
        self.assertIn(b"manifest.webmanifest", raw)
        self.assertIn(b'hearth.png', raw)
        status, raw = call("GET", "/hearth.png")
        self.assertEqual(status, 200)
        self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))
        status, raw = call("GET", "/manifest.webmanifest")
        self.assertEqual(status, 200)
        manifest = json.loads(raw)
        self.assertEqual(manifest["short_name"], "FORGEHALL")
        self.assertEqual(manifest["display"], "standalone")
        status, raw = call("GET", "/forgehall.ico")
        self.assertEqual(status, 200)
        self.assertTrue(raw.startswith(b"\x00\x00\x01\x00"))
        status, raw = call("GET", "/api/overview")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["counts"]["objectives"], 0)
        status, _ = call("GET", "/../README.md")
        self.assertEqual(status, 404)
        status, _ = call("GET", "/api/health", headers={"Host": "evil.example"})
        self.assertEqual(status, 403)
        status, _ = call("POST", "/api/objectives",
                         {"question": "Does a foreign page write here?", "owner": "EVIL"},
                         headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        status, _ = call("POST", "/api/objectives",
                         {"question": "Does a form post write here?", "owner": "FORM"},
                         headers={"Content-Type": "text/plain"})
        self.assertEqual(status, 415)
        status, raw = call("POST", "/api/objectives",
                           {"question": "Does a declared synthetic signal survive the chain?",
                            "owner": "HTTP_OWNER"},
                           headers={"Origin": f"http://127.0.0.1:{port}"})
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(raw)["owner"], "HTTP_OWNER")
        status, raw = call("POST", "/api/objectives", {"question": "short", "owner": "X"})
        self.assertEqual(status, 400)
        status, _ = call("GET", "/api/unknown")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
