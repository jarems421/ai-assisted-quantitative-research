"""Synthetic Armoury memory tests. No human judgment or live evidence."""
import json
import tempfile
import unittest
from pathlib import Path

from src.research.armoury_v1 import memory as M


def result(classification="NOT_SUPPORTED", sha="a" * 64):
    return {"schema": "CRUCIBLE_INVESTIGATION_RESULT_V001", "investigation_id": "INV-TEST-001",
            "classification": classification, "result_sha256": sha}


class ArmouryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "memory.jsonl"

    def test_record_query_and_brief(self):
        memory = M.Memory(self.path)
        first = memory.append(M.from_result(result(), lesson="The association was not supported.", tags=["rates"]))
        memory.append(M.from_result(result("SUPPORTED_ASSOCIATION", "b" * 64), lesson="Supported association.", tags=["rates"]))
        self.assertEqual(memory.load()[0]["hash"], first["hash"])
        rows = memory.query(tags=["rates"], text_terms=["association"])
        self.assertEqual(len(rows), 2)
        brief = memory.brief("HYP-001", tags=["rates"])
        self.assertEqual(brief["count"], 1)
        self.assertEqual(brief["authorises"], [])
        self.assertEqual(memory.query(stage="CRUCIBLE")[0]["classification"], "SUPPORTED_ASSOCIATION")

    def test_tamper_and_bad_actor_are_refused(self):
        memory = M.Memory(self.path)
        memory.append(M.from_result(result(), lesson="A synthetic refusal.", tags=[]))
        raw = self.path.read_bytes()
        self.path.write_bytes(raw.replace(b"A synthetic refusal.", b"A changed refusal."))
        with self.assertRaisesRegex(M.ArmouryError, "TAMPERED"):
            memory.load()
        self.path.write_bytes(raw)
        with self.assertRaisesRegex(M.ArmouryError, "ACTOR_CLASS"):
            memory.append({"hypothesis_id": "HYP-1", "stage": "CRUCIBLE", "classification": "NOT_SUPPORTED",
                           "result_sha256": "c" * 64, "lesson": "x", "tags": [], "actor_class": "HUMAN"})

    def test_duplicate_result_hash_is_not_a_second_finding(self):
        memory = M.Memory(self.path)
        memory.append(M.from_result(result(), lesson="First record.", tags=[]))
        self.assertEqual(len(memory.load()), 1)
        self.assertEqual(memory.query(text_terms=["First"])[0]["result_sha256"], "a" * 64)


if __name__ == "__main__":
    unittest.main()
