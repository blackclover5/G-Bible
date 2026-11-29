"""Contracts for interface translations and platform behaviour."""

from pathlib import Path
import unittest

WEB = Path(__file__).resolve().parents[1] / "web"


class TranslationTests(unittest.TestCase):
    def test_chrome_is_translated_in_both_languages(self):
        from gbible import i18n
        for lang in ("es", "fr"):
            table = i18n.strings(lang)["strings"]
            self.assertGreater(len(table), 100, lang)
            for key in ("Search", "Settings", "Notes", "Places", "Close"):
                self.assertIn(key, table, f"{lang}: {key}")

    def test_page_marks_translatable_controls(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertGreater(html.count("data-i18n="), 100)


class PlatformBehaviourTests(unittest.TestCase):
    def test_collaboration_polls_quickly(self):
        js = (WEB / "collab.js").read_text(encoding="utf-8")
        self.assertIn("setInterval(() => this.poll(), 10000)", js)
        self.assertIn("visibilitychange", js)

    def test_audio_catalogue_is_wired(self):
        routes = (Path(__file__).resolve().parents[1] / "server" / "routes"
                  / "study.py").read_text(encoding="utf-8")
        self.assertIn('@endpoint("audio/catalogue")', routes)
        self.assertIn('@endpoint("audio/stream/add")', routes)
        js = (WEB / "streaming-audio.js").read_text(encoding="utf-8")
        self.assertIn("audio/catalogue", js)
        self.assertIn("audio/stream/add", js)

if __name__ == "__main__":
    unittest.main()
