"""One sync model: scheduled sync and shared folders use the same engine."""

import os
import shutil
import tempfile
import unittest
from unittest import mock


class SyncEngineTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="gbible-sync-one-")
        self.addCleanup(shutil.rmtree, self.home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = self.home
        self.addCleanup(lambda: (os.environ.pop("GBIBLE_HOME", None)
                                 if old is None else
                                 os.environ.__setitem__("GBIBLE_HOME", old)))
        from gbible import db
        db.init()

    def test_synchronize_pulls_merges_then_pushes(self):
        from gbible import sync
        target = mock.Mock()
        target.exists.return_value = True
        target.read.return_value = b"archive"
        with mock.patch("gbible.gbz.is_encrypted", return_value=False), \
             mock.patch("gbible.gbz.restore_gbz", return_value={
                 "ok": True, "applied": 1, "merged": 2, "conflict": 0}), \
             mock.patch("gbible.gbz.create_gbz", return_value={
                 "data": b"new", "counts": {"note": 3}, "size": 9}):
            result = sync.synchronize(target)
        self.assertTrue(result["ok"])
        self.assertEqual(result["applied"], 1)
        self.assertEqual(result["merged"], 2)
        target.read.assert_called_once()
        target.write.assert_called_once()

    def test_synchronize_creates_first_archive_without_pull(self):
        from gbible import sync
        target = mock.Mock()
        target.exists.return_value = False
        with mock.patch("gbible.gbz.create_gbz", return_value={
                "data": b"new", "counts": {"note": 1}, "size": 4}):
            result = sync.synchronize(target)
        self.assertEqual(result["incoming"], False)
        target.read.assert_not_called()
        target.write.assert_called_once()

    def test_shared_folder_delegates_to_same_engine(self):
        from gbible import collab, sync
        with mock.patch.object(sync, "synchronize", return_value={"ok": True}) as s:
            with mock.patch.object(collab, "status", return_value={
                    "enabled": True, "folder": self.home}):
                with mock.patch.object(collab.synctargets, "FilesystemTarget",
                                       return_value=mock.Mock()):
                    out = collab.sync_now()
        self.assertTrue(out["ok"])
        s.assert_called_once()


if __name__ == "__main__":
    unittest.main()
