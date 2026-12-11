"""WP-00: the frozen contract registry refuses an unknown or missing field."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.research.lab_v1 import contracts_v003 as K


def _programme(**over):
    value = {"schema": "RESEARCH_PROGRAMME_V001", "programme_id": "PROG-001",
             "owner": "OWNER", "created_at": "2026-12-11T00:00:00+00:00",
             "question": "Does it work?", "claim_grade": "EXPLORATORY",
             "datasets": [], "adaptation_authority": None, "authorises": []}
    value.update(over)
    return value


class SchemaTests(unittest.TestCase):
    def test_unknown_field_is_refused(self):
        with self.assertRaisesRegex(K.ContractError, "SCHEMA_FIELD_UNKNOWN"):
            K.validate("RESEARCH_PROGRAMME_V001", _programme(extra=1))

    def test_missing_field_is_refused(self):
        value = _programme()
        value.pop("owner")
        with self.assertRaisesRegex(K.ContractError, "SCHEMA_FIELD_MISSING"):
            K.validate("RESEARCH_PROGRAMME_V001", value)

    def test_enum_is_refused(self):
        with self.assertRaisesRegex(K.ContractError, "SCHEMA_ENUM"):
            K.validate("RESEARCH_PROGRAMME_V001", _programme(claim_grade="MAYBE"))

    def test_unknown_schema_is_refused(self):
        with self.assertRaisesRegex(K.ContractError, "SCHEMA_UNKNOWN"):
            K.validate("NOT_A_SCHEMA_V001", {})

    def test_canonical_hash_ignores_insertion_order(self):
        first = {"b": 2, "a": 1}
        second = {"a": 1, "b": 2}
        self.assertEqual(K.content_sha256(first), K.content_sha256(second))
        self.assertEqual(K.canonical_bytes(first), K.canonical_bytes(second))

    def test_nan_is_refused(self):
        with self.assertRaisesRegex(K.ContractError, "SCHEMA_NOT_CANONICAL"):
            K.content_sha256({"a": float("nan")})

    def test_a_v003_summary_uses_the_v003_tiers(self):
        from src.research.lab_v1 import campaign as C
        self.assertIn("EXPLORATORY_PANEL",
                      C._summary_tiers({"schema": "LAB_CAMPAIGN_SUMMARY_V003"}))
        self.assertNotIn("EXPLORATORY_PANEL",
                         C._summary_tiers({"schema": "LAB_CAMPAIGN_SUMMARY_V002"}))

    def test_a_confirmation_accepts_its_written_status_and_error_control(self):
        schema = K.SCHEMAS["LAB_CONFIRMATION_V003"]
        body = {key: {"str": "x", "int": 1, "bool": True, "dict": {},
                      "list": [], "any": None}[kind]
                for key, kind in schema.required.items()}
        body.update({"schema": "LAB_CONFIRMATION_V003", "status": "EXPLORATORY_CONFIRMED",
                     "claim_grade": "EXPLORATORY", "error_control": {"m": 2}})
        K.validate("LAB_CONFIRMATION_V003", body)

    def test_new_modules_register_every_schema(self):
        root = Path(__file__).resolve().parents[1] / "src" / "research" / "lab_v1"
        intelligence = root.parent / "intelligence_v1"
        found = K.unregistered_schemas([root / "programme.py", root / "adaptive.py",
                                        root / "anchor.py", root / "contracts_v003.py",
                                        root / "init.py", intelligence / "disclosure.py",
                                        intelligence / "operational.py",
                                        intelligence / "jev.py"])
        self.assertEqual(found, {})


class PathTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parent_traversal_is_refused(self):
        with self.assertRaisesRegex(K.ContractError, "PATH_ESCAPE"):
            K.safe_relative(self.root, "../outside.txt")

    def test_absolute_and_drive_paths_are_refused(self):
        for value in ("/etc/passwd", "C:/Windows/system.ini"):
            with self.assertRaisesRegex(K.ContractError, "PATH_ABSOLUTE"):
                K.safe_relative(self.root, value)

    def test_relative_path_resolves_inside(self):
        (self.root / "inside").mkdir()
        self.assertEqual(K.safe_relative(self.root, "inside"), (self.root / "inside").resolve())


class WriteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_create_once(self):
        path = self.root / "record.json"
        self.assertTrue(K.atomic_write_once(path, b"one\n"))
        self.assertFalse(K.atomic_write_once(path, b"one\n"))
        with self.assertRaisesRegex(K.ContractError, "WRITE_EXISTS"):
            K.atomic_write_once(path, b"two\n")
        self.assertEqual(path.read_bytes(), b"one\n")

    def test_missing_parent_leaves_no_file(self):
        path = self.root / "absent" / "record.json"
        with self.assertRaisesRegex(K.ContractError, "WRITE_PARENT"):
            K.atomic_write_once(path, b"one\n")
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
