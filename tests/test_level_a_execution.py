"""Fixture-only Level A execution. Synthetic keys are not human approval."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

from src.research.spec import canonical
from src.research.study_readiness_v1 import approval as A, execution as X, gate as G
from test_study_readiness import make_packet


class LevelAExecutionTests(unittest.TestCase):
    def setUp(self):
        executable = shutil.which("ssh-keygen")
        if executable is None:
            self.skipTest("OpenSSH ssh-keygen unavailable")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.packet, self.p, _ = make_packet(self.root / "packet")
        payload = G.Packet(self.packet).check()
        payload["owner_principal"] = "SYNTHETIC_OWNER"
        for review in payload["reviews"].values():
            review.update(status="VERIFIED", evidence_ids=["E1"],
                          note="SYNTHETIC key and review only; not a human decision.")
        self.key = self.root / "synthetic-key"
        subprocess.run([executable, "-q", "-t", "ed25519", "-N", "", "-C", "SYNTHETIC_ONLY",
                        "-f", str(self.key)], capture_output=True, check=True, timeout=10)
        self.signers = self.root / "allowed_signers"
        self.signers.write_text("SYNTHETIC_OWNER " + self.key.with_suffix(".pub").read_text(),
                                encoding="utf-8")
        self.trust = self.root / "trust.json"
        self.trust.write_bytes(canonical({
            "schema": "LEVEL_A_OWNER_TRUST_V001", "fixture": "SYNTHETIC",
            "principal": "SYNTHETIC_OWNER", "allowed_signers": str(self.signers),
            "allowed_signers_sha256": G.sha(self.signers.read_bytes())}))
        self.review = self.root / "review.json"
        self.review.write_bytes(canonical(payload))
        subprocess.run([executable, "-Y", "sign", "-f", str(self.key),
                        "-n", A.NAMESPACE, str(self.review)],
                       capture_output=True, check=True, timeout=10)
        self.signature = self.root / "review.json.sig"

    def test_verified_packet_is_consumed_by_the_local_execution_path(self):
        out = self.root / "result.json"
        result = X.run(self.packet, self.review, self.signature, out,
                       trust_path=self.trust)
        self.assertEqual(result["status"], "EXECUTED")
        self.assertEqual(result["authorises"], [])
        self.assertEqual(result["predictor"]["value"], 6)
        self.assertEqual(result["outcome"]["value"], 61)
        written = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(written["schema"], X.SCHEMA)
        self.assertEqual(written["resources"], {"network_requests": 0, "model_calls": 0,
                                                "spend": 0, "acquisition": False})
        self.assertFalse(written["analysis"]["causal_claim"])
        self.assertFalse(written["analysis"]["actionable_claim"])

    def test_execution_refuses_without_a_valid_signature(self):
        self.signature.write_text("not a signature", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "APPROVAL_BLOCKED"):
            X.run(self.packet, self.review, self.signature, self.root / "result.json",
                  trust_path=self.trust)

    def test_execution_refuses_an_output_inside_the_packet(self):
        with self.assertRaisesRegex(ValueError, "OUTPUT: must be outside packet"):
            X.run(self.packet, self.review, self.signature,
                  self.packet.parent / "result.json", trust_path=self.trust)


if __name__ == "__main__":
    unittest.main()
