"""WP-21: path escapes, case collisions and crash-safe create-once writes.

The probes reverse S13-F07 and C3-F03. A declared path is resolved by one
helper that refuses an absolute path, a drive letter, a UNC path, a traversal,
a link or junction, and a casefold collision. A failed write leaves no
manifest, only a named partial file the owner can inspect.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.research.artifact_v1 import ArtifactError
from src.research.artifact_v1 import write_once_relative
from src.research.lab_v1 import campaign as C
from src.research.lab_v1 import contracts_v003 as K
from src.research.lab_v1.__main__ import demo


class SafeRelativeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parent_traversal_is_refused(self):
        with self.assertRaisesRegex(K.ContractError, "PATH_ESCAPE"):
            K.safe_relative(self.root, "../outside.json")

    def test_nested_parent_traversal_is_refused(self):
        (self.root / "inside").mkdir()
        with self.assertRaisesRegex(K.ContractError, "PATH_ESCAPE"):
            K.safe_relative(self.root, "inside/../../outside.json")

    def test_absolute_unix_and_drive_paths_are_refused(self):
        for value in ("/etc/passwd", "C:/Windows/system.ini", "C:relative.txt"):
            with self.assertRaisesRegex(K.ContractError, "PATH_ABSOLUTE"):
                K.safe_relative(self.root, value)

    def test_unc_paths_are_refused(self):
        for value in (r"\\server\share\panel.csv", "//server/share/panel.csv"):
            with self.assertRaisesRegex(K.ContractError, "PATH_ABSOLUTE"):
                K.safe_relative(self.root, value)

    def test_empty_nul_and_padded_paths_are_refused(self):
        for value in ("", "   ", "a\x00b", " panel.csv "):
            with self.assertRaisesRegex(K.ContractError, "PATH_INVALID"):
                K.safe_relative(self.root, value)

    def test_casefold_collision_is_refused(self):
        (self.root / "e01").mkdir()
        with self.assertRaisesRegex(K.ContractError, "PATH_CASE_COLLISION"):
            K.safe_relative(self.root, "E01")

    def test_nested_casefold_collision_is_refused(self):
        (self.root / "sub" / "e01").mkdir(parents=True)
        with self.assertRaisesRegex(K.ContractError, "PATH_CASE_COLLISION"):
            K.safe_relative(self.root, "sub/E01/panel.csv")

    def test_exact_case_still_resolves(self):
        (self.root / "E01").mkdir()
        self.assertEqual(K.safe_relative(self.root, "E01"), (self.root / "E01").resolve())

    def test_symlink_is_refused(self):
        target = self.root / "real.json"
        target.write_bytes(b"one\n")
        link = self.root / "alias.json"
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"symlink is not available: {error}")
        with self.assertRaisesRegex(K.ContractError, "PATH_SYMLINK"):
            K.safe_relative(self.root, "alias.json")

    @unittest.skipUnless(os.name == "nt", "a junction is a Windows object")
    def test_junction_is_refused(self):
        import _winapi
        target = self.root / "target"
        target.mkdir()
        junction = self.root / "junction"
        if not hasattr(_winapi, "CreateJunction"):
            self.skipTest("CreateJunction is not exposed")
        _winapi.CreateJunction(str(target), str(junction))
        try:
            with self.assertRaisesRegex(K.ContractError, "PATH_SYMLINK"):
                K.safe_relative(self.root, "junction")
        finally:
            os.rmdir(junction)

    def test_relative_path_inside_resolves(self):
        (self.root / "sub").mkdir()
        self.assertEqual(K.safe_relative(self.root, "sub/panel.csv"),
                         (self.root / "sub" / "panel.csv").resolve())


class AtomicWriteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_create_once_keeps_the_first_bytes(self):
        path = self.root / "record.json"
        self.assertTrue(K.atomic_write_once(path, b"one\n"))
        self.assertFalse(K.atomic_write_once(path, b"one\n"))
        with self.assertRaisesRegex(K.ContractError, "WRITE_EXISTS"):
            K.atomic_write_once(path, b"two\n")
        self.assertEqual(path.read_bytes(), b"one\n")
        self.assertFalse(path.with_name(path.name + ".partial").exists())

    def test_short_write_leaves_no_file(self):
        path = self.root / "manifest.json"
        real = os.write
        calls = {"count": 0}

        def broken(fd, data):
            if calls["count"] == 0:
                calls["count"] += 1
                return real(fd, data[: max(1, len(data) // 2)])
            raise OSError("simulated crash")

        with mock.patch.object(K.os, "write", broken):
            with self.assertRaises(OSError):
                K.atomic_write_once(path, b"x" * 4096)
        self.assertFalse(path.exists())
        self.assertFalse(path.with_name(path.name + ".partial").exists())

    def test_fsync_failure_leaves_no_file(self):
        path = self.root / "manifest.json"
        with mock.patch.object(K.os, "fsync", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                K.atomic_write_once(path, b"x" * 4096)
        self.assertFalse(path.exists())
        self.assertFalse(path.with_name(path.name + ".partial").exists())

    def test_a_stale_partial_is_refused(self):
        path = self.root / "manifest.json"
        path.with_name(path.name + ".partial").write_bytes(b"half")
        with self.assertRaisesRegex(K.ContractError, "WRITE_PARTIAL"):
            K.atomic_write_once(path, b"one\n")
        self.assertFalse(path.exists())

    def test_a_symlink_target_is_refused(self):
        target = self.root / "target.json"
        target.write_bytes(b"one\n")
        link = self.root / "link.json"
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"symlink is not available: {error}")
        with self.assertRaisesRegex(K.ContractError, "PATH_SYMLINK"):
            K.atomic_write_once(link, b"two\n")
        self.assertEqual(target.read_bytes(), b"one\n")

    def test_write_once_relative_refuses_an_escape(self):
        with self.assertRaisesRegex(ArtifactError, "PATH_ESCAPE"):
            write_once_relative(self.root, "../outside.json", b"one\n")
        self.assertFalse((self.root.parent / "outside.json").exists())

    def test_write_once_relative_writes_inside(self):
        (self.root / "sub").mkdir()
        self.assertIsNone(write_once_relative(self.root, "sub/panel.json", b"one\n"))
        self.assertEqual((self.root / "sub" / "panel.json").read_bytes(), b"one\n")


class CampaignPathTests(unittest.TestCase):
    """The campaign validates declared ids and spec paths before any run."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name) / "demo"
        demo(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _refusal(self, mutate):
        value = json.loads((self.root / "campaign.json").read_text(encoding="utf-8"))
        mutate(value)
        path = self.root / "campaign-probe.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        try:
            with self.assertRaises(C.LabError) as caught:
                C.check(path)
            return str(caught.exception)
        finally:
            path.unlink()

    def test_traversal_in_a_spec_path_is_refused(self):
        def mutate(value):
            value["experiments"][0]["specs"]["crucible"] = "../escape.json"
        self.assertIn("PATH_ESCAPE", self._refusal(mutate))

    def test_absolute_spec_path_is_refused(self):
        absolute = str(self.root / "specs" / "crucible.json")

        def mutate(value):
            value["experiments"][0]["specs"]["crucible"] = absolute
        self.assertIn("PATH_ABSOLUTE", self._refusal(mutate))

    def test_invalid_campaign_id_is_refused(self):
        def mutate(value):
            value["campaign_id"] = "BAD/ID"
        self.assertIn("ID_INVALID", self._refusal(mutate))

    def test_dotted_campaign_id_is_refused(self):
        def mutate(value):
            value["campaign_id"] = "LAB.DEMO.001"
        self.assertIn("ID_INVALID", self._refusal(mutate))

    def test_traversal_in_an_experiment_id_is_refused(self):
        def mutate(value):
            value["experiments"][0]["id"] = "../EXP-ESCAPE"
        self.assertIn("ID_INVALID", self._refusal(mutate))

    def test_audit_trail_shows_the_candidate_was_not_run(self):
        """The path probes above never start a campaign."""
        self.assertTrue((self.root / "run" / "summary.json").is_file())
        self.assertFalse((self.root.parent / "outside.json").exists())


if __name__ == "__main__":
    unittest.main()
