"""In-place app updates: check, stage, apply, protect user data."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

from gbible import appupdate


def _native_environment():
    """Clear host Flatpak markers so these tests see a plain source install.

    A test runner may itself be a Flatpak (FLATPAK_ID set by the harness).  The
    updater then writes to the data folder instead of the test's app root, and
    the apply/rollback assertions fail for a reason that has nothing to do with
    the code under test.  PackagedInstallTests sets its own markers deliberately
    and does not use this helper.
    """
    return mock.patch.dict(os.environ, {
        "FLATPAK_ID": "", "FLATPAK_SANDBOX": "", "GBIBLE_PACKAGED": ""})


class UpdateCheckTests(unittest.TestCase):
    def setUp(self):
        env = _native_environment()
        env.start()
        self.addCleanup(env.stop)

    def test_newer_release_is_detected(self):
        payload = json.dumps({
            "tag_name": "v9.9.9", "html_url": "https://example.test/release",
            "zipball_url": "https://example.test/source.zip",
            "published_at": "2026-11-24T00:00:00Z", "body": "notes",
        }).encode()
        appupdate._CACHE.clear()
        with mock.patch.object(appupdate, "_get", return_value=payload):
            r = appupdate.check(force=True)
        self.assertTrue(r["ok"])
        self.assertTrue(r["available"])
        self.assertEqual(r["latest"], "9.9.9")

    def test_same_version_is_not_an_update(self):
        appupdate._CACHE.clear()
        payload = json.dumps({
            "tag_name": "v" + appupdate.current_version(),
            "zipball_url": "https://example.test/source.zip",
        }).encode()
        with mock.patch.object(appupdate, "_get", return_value=payload):
            r = appupdate.check(force=True)
        self.assertFalse(r["available"])


class UpdateApplyTests(unittest.TestCase):
    def setUp(self):
        env = _native_environment()
        env.start()
        self.addCleanup(env.stop)
        self.home = tempfile.mkdtemp(prefix="gbible-upd-")
        self.root = Path(self.home) / "app"
        self.root.mkdir()
        (self.root / "gbible").mkdir()
        (self.root / "gbible" / "__init__.py").write_text("v1")
        (self.root / "run.py").write_text("old runner")
        (self.root / "data").mkdir()
        (self.root / "data" / "gbible.db").write_bytes(b"USER DATA")
        (self.root / ".venv").mkdir()
        (self.root / ".venv" / "marker").write_text("keep")
        self.stage = self.root / "data" / "update-staging" / "v9.9.9" / "src"
        (self.stage / "gbible").mkdir(parents=True)
        (self.stage / "gbible" / "__init__.py").write_text("v2")
        (self.stage / "run.py").write_text("new runner")
        (self.stage / "data").mkdir()
        (self.stage / "data" / "gbible.db").write_bytes(b"OVERWRITE")
        (self.stage / ".venv").mkdir()
        (self.stage / ".venv" / "marker").write_text("OVERWRITE")
        self.addCleanup(shutil.rmtree, self.home, True)
        self.addCleanup(self._restore)

    def _restore(self):
        appupdate._ROOT = Path(__file__).resolve().parent.parent.parent
        appupdate._STAGE = Path(__file__).resolve().parent.parent.parent / "data" / "update-staging"
        os.environ.pop("GBIBLE_NO_RESTART", None)

    def test_apply_replaces_source_but_protects_data_and_venv(self):
        from gbible import db
        old_env = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = str(self.root / "data")
        self.addCleanup(lambda: (os.environ.pop("GBIBLE_HOME", None)
                                 if old_env is None
                                 else os.environ.__setitem__("GBIBLE_HOME", old_env)))
        appupdate._ROOT = self.root
        appupdate._STAGE = self.root / "data" / "update-staging"
        os.environ["GBIBLE_NO_RESTART"] = "1"
        appupdate._CACHE["release"] = {"at": 1e12, "data": {
            "ok": True, "tag": "v9.9.9", "latest": "9.9.9",
            "available": True}}
        r = appupdate.apply("v9.9.9", confirm="APPLY")
        self.assertTrue(r["ok"], r)
        self.assertEqual((self.root / "run.py").read_text(), "new runner")
        self.assertEqual((self.root / "gbible" / "__init__.py").read_text(), "v2")
        self.assertEqual((self.root / "data" / "gbible.db").read_bytes(), b"USER DATA")
        self.assertEqual((self.root / ".venv" / "marker").read_text(), "keep")
        backups = sorted((self.root / "data" / "backups").glob("app-update-*"))
        self.assertTrue(backups)
        manifest = json.loads((backups[-1] / "manifest.json").read_text())
        self.assertIn("run.py", manifest["replaced"])
        self.assertIn("data/gbible.db", manifest["protected"])

    def test_retry_delay_accepts_seconds_and_http_date(self):
        self.assertEqual(appupdate._retry_delay("2", 9.0), 2.0)
        self.assertEqual(appupdate._retry_delay("not a date", 9.0), 9.0)
        import email.utils
        future = email.utils.formatdate(time.time() + 8, usegmt=True)
        self.assertGreaterEqual(appupdate._retry_delay(future, 0.0), 7.0)

    def test_apply_requires_confirmation(self):
        r = appupdate.apply("v9.9.9")
        self.assertFalse(r["ok"])

    def test_rollback_removes_files_the_update_added(self):
        from gbible import db
        old_env = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = str(self.root / "data")
        self.addCleanup(lambda: (os.environ.pop("GBIBLE_HOME", None)
                                 if old_env is None
                                 else os.environ.__setitem__("GBIBLE_HOME", old_env)))
        appupdate._ROOT = self.root
        appupdate._STAGE = self.root / "data" / "update-staging"
        os.environ["GBIBLE_NO_RESTART"] = "1"
        appupdate._CACHE["release"] = {"at": 1e12, "data": {
            "ok": True, "tag": "v9.9.9", "latest": "9.9.9",
            "available": True}}
        (self.stage / "brand-new.py").write_text("introduced by the update")
        applied = appupdate.apply("v9.9.9", confirm="APPLY")
        self.assertTrue(applied["ok"], applied)
        self.assertTrue((self.root / "brand-new.py").is_file())
        back = appupdate.rollback("v9.9.9")
        self.assertTrue(back["ok"], back)
        self.assertEqual(back["removed_new"], 1)
        self.assertFalse((self.root / "brand-new.py").exists())
        self.assertEqual((self.root / "run.py").read_text(), "old runner")

    def test_rollback_honours_the_requested_tag(self):
        from gbible import db
        old_env = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = str(self.root / "data")
        self.addCleanup(lambda: (os.environ.pop("GBIBLE_HOME", None)
                                 if old_env is None
                                 else os.environ.__setitem__("GBIBLE_HOME", old_env)))
        r = appupdate.rollback("v0.0.1")
        self.assertFalse(r["ok"])
        self.assertIn("backup", r["error"])


class PackagedInstallTests(unittest.TestCase):
    """A Flatpak self-updates into its data dir; a read-only tree cannot."""

    def setUp(self):
        appupdate._CACHE.clear()
        self.addCleanup(appupdate._CACHE.clear)

    def test_flatpak_is_packaged_but_can_self_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"FLATPAK_ID": "com.example.GBible", "GBIBLE_HOME": tmp}
            payload = json.dumps({
                "tag_name": "v9.9.9", "zipball_url": "https://example.test/src.zip",
            }).encode()
            with mock.patch.dict(os.environ, env):
                self.assertTrue(appupdate.packaged())
                self.assertTrue(appupdate.self_update())
                appupdate._CACHE.clear()
                with mock.patch.object(appupdate, "_get", return_value=payload):
                    r = appupdate.check(force=True)
            self.assertTrue(r["ok"])
            self.assertTrue(r["flatpak"])
            self.assertTrue(r["self_update"])
            self.assertTrue(r["available"])
            self.assertNotIn("note", r)

    def test_flatpak_info_file_marks_the_install_as_packaged(self):
        env = {"FLATPAK_ID": "", "FLATPAK_SANDBOX": ""}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(appupdate.Path, "is_file", return_value=True):
            self.assertTrue(appupdate._flatpak())
            self.assertTrue(appupdate.packaged())

    def test_read_only_tree_marks_the_install_as_packaged(self):
        env = {"FLATPAK_ID": "", "FLATPAK_SANDBOX": "",
               "GBIBLE_PACKAGED": ""}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(appupdate.os, "access", return_value=False):
            self.assertTrue(appupdate.packaged())
            self.assertFalse(appupdate.self_update())
            r = appupdate.check(force=True)
            self.assertTrue(r["packaged"])
            self.assertFalse(r["flatpak"])

    def test_flatpak_update_link_when_self_update_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"FLATPAK_ID": "com.example.GBible",
                   "GBIBLE_HOME": str(Path(tmp) / "missing"),
                   "GBIBLE_FLATPAK_UPDATE_URL": "https://example.org/bundle"}
            with mock.patch.dict(os.environ, env):
                r = appupdate.check(force=True)
            self.assertTrue(r["packaged"])
            self.assertFalse(r["self_update"])
            self.assertEqual(r["update_url"], "https://example.org/bundle")

    def test_packaged_install_refuses_to_apply(self):
        env = {"FLATPAK_ID": "", "GBIBLE_PACKAGED": "1"}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(appupdate.os, "access", return_value=False):
            r = appupdate.apply("v9.9.9", confirm="APPLY")
        self.assertFalse(r["ok"])
        self.assertIn("packaged", r["error"])

    def test_flatpak_apply_writes_to_data_dir_not_to_bundle(self):
        home = Path(tempfile.mkdtemp(prefix="gbible-flatpak-"))
        self.addCleanup(shutil.rmtree, home, True)
        data = home / "data"
        data.mkdir()
        base = home / "base"                     # stands in for /app/share/g-bible
        (base / "gbible").mkdir(parents=True)
        (base / "run.py").write_text("bundled runner")
        (base / "gbible" / "__init__.py").write_text("__version__ = '1.0.3'")
        stage = home / "update-staging" / "v9.9.9" / "src"
        (stage / "gbible").mkdir(parents=True)
        (stage / "gbible" / "__init__.py").write_text("__version__ = '9.9.9'")
        (stage / "run.py").write_text("new runner")
        old_root, old_stage = appupdate._ROOT, appupdate._STAGE
        self.addCleanup(setattr, appupdate, "_ROOT", old_root)
        self.addCleanup(setattr, appupdate, "_STAGE", old_stage)
        appupdate._ROOT = base
        appupdate._STAGE = home / "update-staging"
        env = {"FLATPAK_ID": "com.example.GBible", "GBIBLE_HOME": str(data),
               "GBIBLE_NO_RESTART": "1"}
        payload = json.dumps({
            "tag_name": "v9.9.9", "zipball_url": "https://example.test/src.zip",
        }).encode()
        with mock.patch.dict(os.environ, env):
            appupdate._CACHE.clear()
            with mock.patch.object(appupdate, "_get", return_value=payload):
                r = appupdate.apply("v9.9.9", confirm="APPLY")
        self.assertTrue(r["ok"], r)
        self.assertEqual((data / "app" / "run.py").read_text(), "new runner")
        self.assertEqual((base / "run.py").read_text(), "bundled runner")
        self.assertTrue(r["self_update"])
        self.assertFalse(r["restarting"])
        self.assertTrue(list((data / "backups").glob("app-update-*")))


class FlatpakLauncherTests(unittest.TestCase):
    """The launcher must run the newer of the bundled and staged trees."""

    def test_source_helper_prefers_higher_version(self):
        root = Path(__file__).resolve().parents[2]
        helper = root / "flatpak" / "gbible-source.py"
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            base, live = tmp / "base", tmp / "home" / "app"
            for tree in (base, live):
                (tree / "gbible" / "web").mkdir(parents=True)
                (tree / "run.py").write_text("x")
                (tree / "gbible" / "web" / "index.html").write_text("x")
            (base / "gbible" / "__init__.py").write_text("__version__ = '1.0.3'")
            (live / "gbible" / "__init__.py").write_text("__version__ = '1.0.5'")
            env = dict(os.environ, GBIBLE_BASE=str(base),
                       GBIBLE_HOME=str(tmp / "home"))
            out = subprocess.run([sys.executable, str(helper)], env=env,
                                 capture_output=True, text=True, check=True)
            self.assertEqual(out.stdout.strip(), str(live))
            (base / "gbible" / "__init__.py").write_text("__version__ = '2.0.0'")
            out = subprocess.run([sys.executable, str(helper)], env=env,
                                 capture_output=True, text=True, check=True)
            self.assertEqual(out.stdout.strip(), str(base))


if __name__ == "__main__":
    unittest.main()
