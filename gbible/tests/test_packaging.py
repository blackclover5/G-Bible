"""Packaging contracts for the Windows and macOS desktop installers."""

import os
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class PackagedModeTests(unittest.TestCase):
    def test_update_is_disabled_in_packaged_build(self):
        from gbible import appupdate
        old = os.environ.get("GBIBLE_PACKAGED")
        try:
            os.environ["GBIBLE_PACKAGED"] = "1"
            self.assertTrue(appupdate.packaged())
            r = appupdate.check()
            self.assertTrue(r.get("packaged"))
            self.assertFalse(r.get("available"))
            self.assertIn("installer", r.get("note", ""))
            self.assertFalse(appupdate.prepare("v1.0.0").get("ok"))
            self.assertFalse(appupdate.apply("v1.0.0", confirm="APPLY").get("ok"))
        finally:
            if old is None:
                os.environ.pop("GBIBLE_PACKAGED", None)
            else:
                os.environ["GBIBLE_PACKAGED"] = old

    def test_data_dir_per_platform(self):
        # desktop_main is a script, not a package: read its source rather than
        # importing it (it would re-exec run.main on import).
        src = (ROOT / "packaging" / "desktop_main.py").read_text(encoding="utf-8")
        self.assertIn('LOCALAPPDATA', src)
        self.assertIn('Application Support', src)
        self.assertIn('GBIBLE_HOME', src)
        self.assertIn('GBIBLE_PACKAGED', src)


class BuildFileTests(unittest.TestCase):
    def test_spec_bundles_every_asset_directory(self):
        spec = (ROOT / "packaging" / "g-bible.spec").read_text(encoding="utf-8")
        for item in ("gbible/web", "gbible/data", "gbible/store/data", "tools"):
            self.assertIn(item, spec, f"{item} missing from the bundle")
        self.assertIn("desktop_main.py", spec)

    def test_both_platforms_build(self):
        win = (ROOT / "packaging" / "build_windows.ps1").read_text(encoding="utf-8")
        mac = (ROOT / "packaging" / "build_macos.sh").read_text(encoding="utf-8")
        self.assertIn("pyinstaller", win.lower())
        self.assertIn("pyinstaller", mac.lower())
        self.assertIn("G-Bible-Windows.zip", win)
        self.assertIn("G-Bible-macOS.dmg", mac)

    def test_ci_builds_on_both_oses(self):
        flow = (ROOT / ".github" / "workflows" / "build-desktop.yml").read_text(
            encoding="utf-8")
        self.assertIn("windows-latest", flow)
        self.assertIn("macos-latest", flow)
        self.assertIn("upload-artifact", flow)


if __name__ == "__main__":
    unittest.main()
