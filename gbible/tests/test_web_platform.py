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

    def test_translations_fall_back_to_english_on_failure(self):
        js = (WEB / "i18n.js").read_text(encoding="utf-8")
        self.assertIn("this.lang = 'en';", js)
        self.assertIn("'aria-label', 'title', 'placeholder'", js)

    def test_error_text_never_shows_object_event(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("function messageText(", core)
        self.assertIn("'Browser event: ' + value.type", core)
        self.assertIn("esc(messageText(msg))", core)

    def test_no_stale_url_helper(self):
        remote = (Path(__file__).resolve().parents[1] / "audio_remote.py")
        self.assertNotIn("not _https(", remote.read_text(encoding="utf-8"))

    def test_sync_preview_is_wired_end_to_end(self):
        routes = (Path(__file__).resolve().parents[1] / "server" / "routes"
                  / "sync.py").read_text(encoding="utf-8")
        js = (WEB / "tools-sync.js").read_text(encoding="utf-8")
        self.assertIn('@endpoint("sync/preview")', routes)
        self.assertIn("sync/preview", js)
        self.assertIn("showChanges()", js)

    def test_audio_sources_share_one_doorway(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        js = (WEB / "tools-bind.js").read_text(encoding="utf-8")
        self.assertIn('id="tc-audio-sources"', html)
        self.assertNotIn('id="tc-streaming-audio"', html)
        self.assertNotIn('id="tc-local-audio"', html)
        self.assertIn("AudioSources.open()", js)
        self.assertIn("audio-sources.js", html)
        chooser = (WEB / "audio-sources.js").read_text(encoding="utf-8")
        self.assertIn("StreamingAudio.open()", chooser)
        self.assertIn("LocalAudio.open()", chooser)
        for name in ("streaming-audio.js", "local-audio.js"):
            self.assertIn("All audio sources", (WEB / name).read_text(encoding="utf-8"))
        src = (WEB / "streaming-audio.js").read_text(encoding="utf-8")
        self.assertNotIn("Find freely licensed recordings", src)
        self.assertNotIn("audio/catalogue", src)
        routes = (Path(__file__).resolve().parents[1] / "server" / "routes"
                  / "study.py").read_text(encoding="utf-8")
        self.assertNotIn('@endpoint("audio/catalogue")', routes)
        self.assertNotIn('@endpoint("audio/stream/add")', routes)


if __name__ == "__main__":
    unittest.main()
