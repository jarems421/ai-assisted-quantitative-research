"""Review tiers: three checks for an exploratory study, eight for a confirmatory one."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.research.study_readiness_v1 import approval, gate


class FakePacket:
    mode = "EXPLORATORY"

    def __init__(self, path):
        self.root = Path(path).resolve().parent
        self.p = {"design": {"mode": self.mode}, "evidence": [{"id": "E1"}]}

    def check(self):
        return {"fixture": "SYNTHETIC", "design_sha256": "a" * 64, "owner_scope_sha256": "b" * 64,
                "reviews": {key: {"status": "PENDING"} for key in gate.CHECKS}}


class TierTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "packet").mkdir()
        self.packet = self.root / "packet" / "manifest.json"
        self.packet.write_text("{}", encoding="utf-8")
        self.signers = self.root / "signers"
        self.signers.write_text("owner ssh-ed25519 AAAA\n", encoding="utf-8")
        self.trust = self.root / "trust.json"
        self.trust.write_text(json.dumps({
            "schema": "LEVEL_A_OWNER_TRUST_V001", "principal": "owner", "fixture": "SYNTHETIC",
            "allowed_signers": str(self.signers),
            "allowed_signers_sha256": gate.sha(self.signers.read_bytes())}), encoding="utf-8")
        self.signature = self.root / "review.sig"
        self.signature.write_text("sig", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def approval(self, mode, checks, name="approval.json"):
        value = dict(self._expected(mode))
        value.pop("reviews")
        value["owner_principal"] = "owner"
        value["reviews"] = {key: {"status": "VERIFIED", "evidence_ids": ["E1"], "note": "checked"}
                            for key in checks}
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def _expected(self, mode):
        with mock.patch.object(approval, "Packet", _packet(mode)):
            return approval.Packet(self.packet).check()

    def verify(self, mode, checks, tier=None, name="approval.json"):
        path = self.approval(mode, checks, name)
        with mock.patch.object(approval, "Packet", _packet(mode)), \
                mock.patch.object(approval, "verify_signature", lambda *a, **k: None):
            return approval.verify(self.packet, path, self.signature,
                                   trust_path=self.trust, mode=tier)

    def test_exploratory_tier_needs_three_checks(self):
        checks = gate.required_checks("EXPLORATORY")
        result = self.verify("EXPLORATORY", checks, tier="EXPLORATORY")
        self.assertEqual(result["status"], "SYNTHETIC_READY", result)
        self.assertTrue(result["ready"])

    def test_exploratory_packet_refuses_the_full_eight(self):
        result = self.verify("EXPLORATORY", gate.CHECKS, tier="EXPLORATORY")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("INDEPENDENT_REVIEW_INCOMPLETE", result["blocker"])

    def test_confirmatory_tier_keeps_eight(self):
        checks = gate.required_checks("CONFIRMATORY")
        result = self.verify("CONFIRMATORY", checks, tier="CONFIRMATORY")
        self.assertEqual(result["status"], "SYNTHETIC_READY", result)
        short = self.verify("CONFIRMATORY", gate.REVIEW_TIERS["EXPLORATORY"],
                            tier="CONFIRMATORY", name="short.json")
        self.assertEqual(short["status"], "BLOCKED")

    def test_default_profile_is_unchanged(self):
        result = self.verify("CONFIRMATORY", gate.CHECKS)
        self.assertTrue(result["ready"])

    def test_mode_must_match_the_packet(self):
        result = self.verify("EXPLORATORY", gate.CHECKS, tier="CONFIRMATORY")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("REVIEW_MODE_MISMATCH", result["blocker"])

    def test_unknown_mode_is_refused(self):
        with self.assertRaisesRegex(ValueError, "STUDY_MODE_REQUIRED"):
            gate.required_checks("SCREENING")


def _packet(mode):
    class Bound(FakePacket):
        pass
    Bound.mode = mode
    return Bound


if __name__ == "__main__":
    unittest.main()
