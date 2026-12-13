"""Status re-derivation tests: a summary is a derived record, not evidence.

C3-F01 found that status could accept a manipulated outcome because it compared
counts and hashes of inputs, not the scientific content the summary claimed.
Each test changes one recorded artifact, keeps every hash chain self-consistent
where it can, and requires status to refuse the summary.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import anchor as A
from src.research.lab_v1 import campaign as C
from src.research.lab_v1.__main__ import demo
from src.research.spec import canonical


class StatusRederivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        demo(cls.root / "demo", incremental=True)
        cls.base = cls.root / "demo" / "run"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _copy(self, name):
        target = self.root / name / "run"
        shutil.copytree(self.base, target)
        return target

    def _rewrite(self, path, value):
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def _refused(self, out, code):
        value = C.status(out)
        self.assertEqual(value["status"], "ARTIFACT_CHANGED", value)
        self.assertIn(code, value["reason"], value)

    def test_clean_status_is_verified(self):
        self.assertEqual(C.status(self.base)["status"], "VERIFIED")

    def test_changed_classification_is_refused(self):
        out = self._copy("classification")
        path = out / "summary.json"
        summary = json.loads(path.read_text(encoding="utf-8"))
        stage = summary["experiments"][0]["stages"]["crucible"]
        stage["classification"] = "NOT_SUPPORTED"
        self._rewrite(path, summary)
        self._refused(out, "SUMMARY_OUTCOME_CHANGED")

    def test_changed_candidate_flag_is_refused(self):
        out = self._copy("candidate")
        path = out / "summary.json"
        summary = json.loads(path.read_text(encoding="utf-8"))
        record = next((row for row in summary["experiments"] if row["candidate"]),
                      summary["experiments"][0])
        record["candidate"] = not record["candidate"]
        self._rewrite(path, summary)
        self._refused(out, "SUMMARY_OUTCOME_CHANGED")

    def test_changed_result_body_is_refused(self):
        out = self._copy("result")
        path = out / "work" / "EXP-A" / "whetstone" / "result.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["analysis"]["tampered"] = True
        self._rewrite(path, value)
        self._refused(out, "STAGE_RESULT_CHANGED")

    def test_changed_ledger_record_is_refused(self):
        out = self._copy("ledger")
        path = out / "trials.jsonl"
        rows = [json.loads(line) for line in
                path.read_text(encoding="utf-8").splitlines() if line.strip()]
        target = next(row for row in rows if row["record"]["stage"] == "CRUCIBLE")
        target["record"]["status"] = "FAIL"
        previous = "0" * 64
        for number, row in enumerate(rows, 1):
            row["seq"] = number
            row["prev"] = previous
            row["hash"] = hashlib.sha256(canonical({
                "schema": row["schema"], "seq": number, "prev": previous,
                "record": row["record"], "at": row["at"]})).hexdigest()
            previous = row["hash"]
        path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n",
                        encoding="utf-8")
        self._refused(out, "LEDGER_CONTENT_CHANGED")

    def test_changed_confirmation_basis_is_refused(self):
        out = self._copy("confirmation")
        path = out / "confirmation.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsInstance(value.get("handoff_rows"), int)
        value["handoff_rows"] = 999
        self._rewrite(path, value)
        self._refused(out, "CONFIRMATION_BASIS_CHANGED")

    def test_signed_anchor_is_anchored_and_a_deleted_signed_anchor_is_refused(self):
        signed = self.root / "signed"
        shutil.copytree(self.root / "demo", signed)
        secrets = Path(tempfile.mkdtemp(prefix="status-anchor-keys-"))
        self.addCleanup(shutil.rmtree, secrets, True)
        key = secrets / "owner.key"
        key.write_bytes(os.urandom(32))
        trust = secrets / "trust.json"
        trust.write_text(json.dumps({
            "schema": A.TRUST_SCHEMA,
            "keys": {A.fingerprint(key.read_bytes()): {"owner": "Test Owner"}},
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        campaign = json.loads((signed / "campaign.json").read_text(encoding="utf-8"))
        campaign["campaign_id"] = "LAB-SIGNED-001"
        campaign.pop("programme", None)
        campaign["rules"]["anchor"] = {
            "key_path": str(key), "trust_path": str(trust),
            "checkout_root": str(self.root),
        }
        (signed / "campaign.json").write_text(json.dumps(campaign), encoding="utf-8")
        checked = C.check(signed / "campaign.json")
        out = signed / "signed-run"
        C.run(signed / "campaign.json", out, "TEST", checked["plan_sha256"])
        self.assertEqual(C.status(out)["anchor"], "ANCHORED")
        shutil.rmtree(out.parent / f"{out.name}-anchor")
        value = C.status(out)
        self.assertEqual(value["status"], "ARTIFACT_CHANGED", value)
        self.assertIn("ANCHOR_MISSING", value["reason"], value)

    def test_changed_pbo_membership_is_refused(self):
        out = self._copy("pbo")
        path = out / "summary.json"
        summary = json.loads(path.read_text(encoding="utf-8"))
        group = next((item for item in summary["pbo"]["groups"]
                      if item.get("status") == "COMPUTED"), None)
        if group is None:
            self.skipTest("the demo panel has no computed group to edit")
        group["experiments"] = [*group["experiments"], "GHOST"]
        self._rewrite(path, summary)
        self._refused(out, "PBO_MEMBERSHIP_CHANGED")


    def _budget_mutation(self, name, field, value):
        out = self._copy(name)
        path = out / "summary.json"
        summary = json.loads(path.read_text(encoding="utf-8"))
        summary["budget"]["used"][field] = value
        self._rewrite(path, summary)
        self._refused(out, "BUDGET_ACCOUNTING_CHANGED")

    def test_changed_stage_run_count_is_refused(self):
        self._budget_mutation("budget-stage", "stage_runs", 0)

    def test_changed_final_evaluation_count_is_refused(self):
        self._budget_mutation("budget-final", "final_evaluations", 0)

    def test_changed_cost_stress_count_is_refused(self):
        self._budget_mutation("budget-stress", "cost_stress_runs", 0)

    def test_changed_model_fit_count_is_refused(self):
        self._budget_mutation("budget-fits", "model_fits", 0)


if __name__ == "__main__":
    unittest.main()
