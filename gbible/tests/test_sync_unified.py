"""One sync model: scheduled sync and shared folders use the same engine."""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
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

    def test_preview_is_read_only_and_reports_field_changes(self):
        from gbible import db, gbz, sync
        key = sorted(sync.SETTINGS_ALLOWLIST)[0]
        db.set_setting(key, "on this machine")
        archive = gbz.create_gbz()["data"]
        db.set_setting(key, "edited since the backup")
        meta_before = db.connect().execute(
            "SELECT COUNT(*) FROM sync_meta").fetchone()[0]
        out = gbz.preview_gbz(archive)
        self.assertTrue(out["ok"], out)
        self.assertGreater(out["total"], 0)
        changes = [c for c in out["changes"]
                   if c["kind"] == "setting" and c["action"] in ("updated", "conflict")]
        self.assertTrue(changes, out["changes"][:5])
        self.assertIn("field", changes[0]["fields"][0])
        self.assertEqual(db.connect().execute(
            "SELECT COUNT(*) FROM sync_meta").fetchone()[0], meta_before)
        self.assertEqual(db.get_setting(key), "edited since the backup")

    def test_sync_never_restores_settings_from_a_peer(self):
        from gbible import sync
        src = Path(sync.__file__).read_text(encoding="utf-8")
        block = src.split("def synchronize(", 1)[1].split("def run(", 1)[0]
        self.assertIn("include_settings=False", block)

    def test_sync_preview_route_calls_preview_cleanly(self):
        from gbible.server.routes.sync import _sync_preview
        with mock.patch("gbible.sync.config", return_value={"kind": "filesystem"}), \
             mock.patch("gbible.synctargets.from_config") as target, \
             mock.patch("gbible.gbz.is_encrypted", return_value=False), \
             mock.patch("gbible.gbz.preview_gbz",
                        return_value={"ok": True, "changes": []}) as preview:
            target.return_value.read.return_value = b"archive"
            out = _sync_preview(None, {})
        self.assertTrue(out["ok"], out)
        preview.assert_called_once_with(b"archive", passphrase="",
                                        apply_deletes=False)

    def test_watch_flag_is_saved_and_reported(self):
        from gbible import sync
        from gbible.server.routes.sync import _sync_configure
        cfg = _sync_configure(None, {"kind": "filesystem", "path": self.home,
                                     "watch": 1, "interval": 0})
        self.assertNotIn("error", cfg)
        self.assertTrue(sync.status()["watch"])


if __name__ == "__main__":
    unittest.main()
