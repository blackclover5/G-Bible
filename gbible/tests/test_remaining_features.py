"""Contracts for the remaining study-app additions."""

import os
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "gbible" / "web"


class PreferencesTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="gbible-prefs-")
        self.addCleanup(shutil.rmtree, self.home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = self.home
        self.addCleanup(lambda: (os.environ.pop("GBIBLE_HOME", None)
                                 if old is None else
                                 os.environ.__setitem__("GBIBLE_HOME", old)))
        from gbible import db
        db.init()

    def test_defaults_and_unknown_keys(self):
        from gbible import preferences
        got = preferences.get()
        self.assertEqual(got["values"]["start_view"], "today")
        saved = preferences.set({"start_view": "search", "bogus": 1})["values"]
        self.assertEqual(saved["start_view"], "search")
        self.assertNotIn("bogus", saved)
        self.assertEqual(preferences.get()["values"]["start_view"], "search")


class InterfaceWiringTests(unittest.TestCase):
    def test_five_ui_languages(self):
        from gbible import i18n
        self.assertGreaterEqual(len(i18n.LANGUAGES), 5)
        for lang in ("es", "fr", "de", "pt"):
            self.assertGreater(len(i18n.strings(lang)["strings"]), 40)

    def test_new_tools_are_reachable(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        binds = (WEB / "tools-bind.js").read_text(encoding="utf-8")
        for needle, script in (
            ("menu-preferences", "Preferences.show"),
            ("menu-a11y", "AccessibilityAudit.run"),
            ("tc-audio-sources", "AudioSources.open"),
        ):
            self.assertIn(needle, html)
            self.assertIn(script, binds)
        for script in ("audio-sources.js", "streaming-audio.js", "local-audio.js"):
            self.assertIn(script, html)
        # Shared folder, study pack and personal import live in Sync now,
        # not as extra menu items.
        for gone in ("nav-collab", "tc-community-pack", "tc-import-personal"):
            self.assertNotIn(gone, html)
            self.assertNotIn(gone, binds)
        sync = (WEB / "tools-sync.js").read_text(encoding="utf-8")
        for mod in ("SharedFolder.panel", "CommunityPacks.panel", "PersonalImport.panel"):
            self.assertIn(mod, sync)
        for script in ("preferences.js", "a11y.js", "local-audio.js",
                       "community-packs.js", "personal-import.js"):
            self.assertTrue((WEB / script).is_file(), script)

    def test_endpoints_for_import_audio_and_packs(self):
        personal = (ROOT / "gbible/server/routes/personal.py").read_text(
            encoding="utf-8")
        study = (ROOT / "gbible/server/routes/study.py").read_text(
            encoding="utf-8")
        for name in ("personal/import", "preferences/get", "preferences/set"):
            self.assertIn('@endpoint("' + name + '")', personal)
        for name in ("audio/local/list", "community/pack"):
            self.assertIn('@endpoint("' + name + '")', study)

    def test_accessibility_audit_checks_the_right_things(self):
        src = (WEB / "a11y.js").read_text(encoding="utf-8")
        for needle in ("aria-label", "duplicate-id", "image-alt", "no-keyboard",
                       "aria-reference", "aria-state", "structure", "live-region",
                       "focus", "target-size", "contrast",
                       "runAll", "Copy report", "Check all views"):
            self.assertIn(needle, src)


if __name__ == "__main__":
    unittest.main()
