"""WP-02 run anchor: one signed root manifest over a campaign output.

The tests use a synthetic run tree and fixture keys in a temporary folder.
No key, credential, provider or real artifact is touched.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import anchor as A
from src.research.lab_v1.anchor import AnchorError

PLAN = "a" * 64


class AnchorTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.run = self.base / "run"
        self.anchors = self.base / "anchors"
        self.keys = self.base / "keys"
        self.checkout = self.base / "checkout"
        for folder in (self.run / "work" / "EXP-A", self.run / "work" / "EXP-B",
                       self.anchors, self.keys, self.checkout):
            folder.mkdir(parents=True, exist_ok=True)
        (self.run / "plan.json").write_text(
            json.dumps({"campaign_id": "C-1", "experiments": ["EXP-A", "EXP-B"]},
                       sort_keys=True) + "\n", encoding="utf-8")
        (self.run / "summary.json").write_text(
            json.dumps({"campaign_id": "C-1", "status": "COMPLETE"},
                       sort_keys=True) + "\n", encoding="utf-8")
        (self.run / "trials.jsonl").write_text(
            '{"seq":1,"record":"A"}\n{"seq":2,"record":"B"}\n', encoding="utf-8")
        (self.run / "work" / "EXP-A" / "result.json").write_text(
            json.dumps({"classification": "SUPPORTED_ASSOCIATION"}) + "\n",
            encoding="utf-8")
        (self.run / "work" / "EXP-B" / "result.json").write_text(
            json.dumps({"classification": "MECHANISM_FALSIFIED"}) + "\n",
            encoding="utf-8")
        self.key = self.keys / "owner.key"
        self.key.write_bytes(os.urandom(32))
        self.other_key = self.keys / "other.key"
        self.other_key.write_bytes(os.urandom(32))
        self.trust = self.keys / "trust.json"
        self.trust.write_text(json.dumps({
            "schema": A.TRUST_SCHEMA,
            "keys": {A.fingerprint(self.key.read_bytes()): {"owner": "Test Owner"},
                     A.fingerprint(self.other_key.read_bytes()): {"owner": "Other"}},
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def seal(self, *, out=None, key="default", trust="default", **extra):
        key_path = self.key if key == "default" else key
        trust_path = self.trust if trust == "default" else trust
        return A.seal(self.run, out or self.anchors, run_id="RUN-1",
                      plan_sha256=PLAN, key_path=key_path, trust_path=trust_path,
                      checkout_root=self.checkout, **extra)

    def verify(self, *, out=None, key="default", trust="default", **extra):
        out = out or self.anchors
        key_path = self.key if key == "default" else key
        trust_path = self.trust if trust == "default" else trust
        return A.verify_anchor(out / A.MANIFEST_FILE, out / A.ANCHOR_FILE,
                               key_path=key_path, trust_path=trust_path,
                               checkout_root=self.checkout, **extra)

    def test_unanchored_run_is_not_authentic(self):
        result = A.seal(self.run, self.anchors, run_id="RUN-1", plan_sha256=PLAN,
                        programme_id="PRG-1", attempts=2)
        self.assertEqual(result["status"], A.UNANCHORED)
        verdict = A.verify_anchor(self.anchors / A.MANIFEST_FILE,
                                  self.anchors / A.ANCHOR_FILE)
        self.assertEqual(verdict["status"], A.UNANCHORED)
        self.assertTrue(verdict["content_matches"])
        self.assertTrue(verdict["chain_consistent"])
        self.assertFalse(verdict["authentic"])
        self.assertNotEqual(verdict["status"], "VERIFIED")
        self.assertEqual(verdict["authorises"], [])
        anchor = json.loads((self.anchors / A.ANCHOR_FILE).read_text(encoding="utf-8"))
        self.assertEqual(anchor["programme_id"], "PRG-1")
        self.assertEqual(anchor["attempts"], 2)

    def test_anchored_run_verifies(self):
        result = self.seal()
        self.assertEqual(result["status"], A.ANCHORED)
        verdict = self.verify()
        self.assertEqual(verdict["status"], A.ANCHORED)
        self.assertTrue(verdict["content_matches"])
        self.assertTrue(verdict["chain_consistent"])
        self.assertTrue(verdict["authentic"])
        self.assertEqual(verdict["reason"], "Test Owner")

    def test_manifest_lists_every_file_sorted(self):
        result = self.seal()
        paths = [item["path"] for item in result["manifest"]["artifacts"]]
        self.assertEqual(paths, sorted(paths))
        self.assertEqual(paths, ["plan.json", "summary.json", "trials.jsonl",
                                 "work/EXP-A/result.json", "work/EXP-B/result.json"])
        kinds = {item["path"]: item["kind"] for item in result["manifest"]["artifacts"]}
        self.assertEqual(kinds["plan.json"], "PLAN")
        self.assertEqual(kinds["trials.jsonl"], "LEDGER")
        self.assertEqual(kinds["work/EXP-A/result.json"], "RESULT")
        self.assertEqual(result["manifest"]["authorises"], [])

    def test_edited_result_is_content_changed(self):
        self.seal()
        (self.run / "work" / "EXP-A" / "result.json").write_text(
            json.dumps({"classification": "MECHANISM_FALSIFIED"}) + "\n",
            encoding="utf-8")
        verdict = self.verify()
        self.assertEqual(verdict["status"], A.CONTENT_CHANGED)
        self.assertFalse(verdict["content_matches"])
        self.assertFalse(verdict["authentic"])
        self.assertIn("work/EXP-A/result.json", verdict["reason"])

    def test_rehashed_chain_does_not_hide_a_changed_result(self):
        self.seal()
        (self.run / "trials.jsonl").write_text(
            '{"seq":1,"record":"A","rewritten":true}\n{"seq":2,"record":"B"}\n',
            encoding="utf-8")
        (self.run / "work" / "EXP-A" / "result.json").write_text(
            json.dumps({"classification": "MECHANISM_FALSIFIED"}) + "\n",
            encoding="utf-8")
        verdict = self.verify()
        self.assertEqual(verdict["status"], A.CONTENT_CHANGED)
        self.assertIn("trials.jsonl", verdict["reason"])

    def test_extra_file_is_content_changed(self):
        self.seal()
        (self.run / "late.txt").write_text("added after the seal\n", encoding="utf-8")
        verdict = self.verify()
        self.assertEqual(verdict["status"], A.CONTENT_CHANGED)
        self.assertIn("late.txt", verdict["reason"])

    def test_wrong_key_is_signature_invalid(self):
        self.seal()
        verdict = self.verify(key=self.other_key)
        self.assertEqual(verdict["status"], A.SIGNATURE_INVALID)
        self.assertFalse(verdict["authentic"])

    def test_missing_trust_is_unanchored(self):
        self.seal()
        verdict = self.verify(trust=self.keys / "absent.json")
        self.assertEqual(verdict["status"], A.UNANCHORED)
        self.assertEqual(verdict["reason"], "ANCHOR_TRUST_MISSING")

    def test_key_without_trust_is_refused(self):
        with self.assertRaisesRegex(AnchorError, "ANCHOR_TRUST_MISSING"):
            self.seal(trust=None)

    def test_trust_without_key_is_refused(self):
        with self.assertRaisesRegex(AnchorError, "ANCHOR_KEY_MISSING"):
            self.seal(key=None)

    def test_missing_key_file_is_refused(self):
        with self.assertRaisesRegex(AnchorError, "ANCHOR_KEY_MISSING"):
            self.seal(key=self.keys / "absent.key")

    def test_anchor_inside_the_run_root_is_refused(self):
        with self.assertRaisesRegex(AnchorError, "ANCHOR_INSIDE_ROOT"):
            A.seal(self.run, self.run / "anchors", run_id="RUN-1",
                   plan_sha256=PLAN)

    def test_key_inside_the_run_root_is_refused(self):
        inside = self.run / "owner.key"
        inside.write_bytes(os.urandom(32))
        trust = self.keys / "inside-trust.json"
        trust.write_text(json.dumps({
            "schema": A.TRUST_SCHEMA,
            "keys": {A.fingerprint(inside.read_bytes()): {"owner": "Owner"}},
        }), encoding="utf-8")
        with self.assertRaisesRegex(AnchorError, "ANCHOR_INSIDE_ROOT"):
            A.seal(self.run, self.anchors, run_id="RUN-1", plan_sha256=PLAN,
                   key_path=inside, trust_path=trust)

    def test_changed_anchor_root_is_detected(self):
        self.seal()
        anchor = json.loads((self.anchors / A.ANCHOR_FILE).read_text(encoding="utf-8"))
        anchor["root_sha256"] = "b" * 64
        (self.anchors / A.ANCHOR_FILE).write_text(
            json.dumps(anchor, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        verdict = self.verify()
        self.assertEqual(verdict["status"], A.ROOT_CHANGED)
        self.assertFalse(verdict["chain_consistent"])

    def test_replay_for_another_plan_or_run_is_refused(self):
        self.seal()
        self.assertEqual(self.verify(expected_plan_sha256="b" * 64)["status"], A.MISMATCH)
        self.assertEqual(self.verify(expected_run_id="RUN-2")["status"], A.MISMATCH)
        self.assertEqual(self.verify(expected_programme_id="PRG-9")["status"], A.MISMATCH)

    def test_manifest_path_escape_is_refused(self):
        result = self.seal()
        manifest = dict(result["manifest"])
        manifest["artifacts"] = [{"path": "../outside.txt", "sha256": "0" * 64,
                                  "kind": "OTHER"}]
        (self.anchors / "escape.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(AnchorError, "ANCHOR_PATH_ESCAPE"):
            A.verify_anchor(self.anchors / "escape.json", self.anchors / A.ANCHOR_FILE)

    def test_duplicate_casefold_path_is_refused(self):
        manifest = {"schema": A.MANIFEST_SCHEMA, "run_id": "RUN-1",
                    "plan_sha256": PLAN,
                    "artifacts": [{"path": "A.json", "sha256": "0" * 64, "kind": "OTHER"},
                                  {"path": "a.json", "sha256": "1" * 64, "kind": "OTHER"}],
                    "created_at": "2026-12-11T00:00:00+00:00"}
        with self.assertRaisesRegex(AnchorError, "ANCHOR_PATH_ESCAPE"):
            A.manifest_root(manifest)

    def test_unanchored_run_still_detects_a_change(self):
        A.seal(self.run, self.anchors, run_id="RUN-1", plan_sha256=PLAN)
        (self.run / "summary.json").write_text("{}\n", encoding="utf-8")
        verdict = A.verify_anchor(self.anchors / A.MANIFEST_FILE,
                                  self.anchors / A.ANCHOR_FILE)
        self.assertEqual(verdict["status"], A.CONTENT_CHANGED)


    def test_a_substituted_trust_file_is_refused_when_pinned(self):
        self.seal()
        trust_sha = hashlib.sha256(self.trust.read_bytes()).hexdigest()
        attacker_trust = self.keys / "attacker-trust.json"
        attacker_trust.write_text(json.dumps({
            "schema": A.TRUST_SCHEMA,
            "keys": {A.fingerprint(self.key.read_bytes()): {"owner": "Mallory"}},
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        verdict = self.verify(trust=attacker_trust, expected_trust_sha256=trust_sha)
        self.assertEqual(verdict["status"], A.SIGNATURE_INVALID)
        self.assertIn("trust file changed", verdict["reason"])

    def test_an_owner_pin_is_enforced(self):
        self.seal()
        verdict = self.verify(expected_owner="Other")
        self.assertEqual(verdict["status"], A.SIGNATURE_INVALID)
        self.assertIn("owner mismatch", verdict["reason"])


if __name__ == "__main__":
    unittest.main()
