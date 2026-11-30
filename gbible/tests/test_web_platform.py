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
    def test_translations_fall_back_to_english_on_failure(self):
        js = (WEB / "i18n.js").read_text(encoding="utf-8")
        self.assertIn("this.lang = 'en';", js)
        self.assertIn("'aria-label', 'title', 'placeholder'", js)

    def test_error_text_never_shows_object_event(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("function messageText(", core)
        self.assertIn("'Browser event: ' + value.type", core)
        self.assertIn("esc(messageText(msg))", core)

    def test_sync_preview_route_does_not_pass_settings_flag(self):
        routes = (Path(__file__).resolve().parents[1] / "server" / "routes"
                  / "sync.py").read_text(encoding="utf-8")
        block = routes.split('@endpoint("sync/preview")', 1)[1].split("@endpoint", 1)[0]
        self.assertIn("gbz.preview_gbz(", block)
        self.assertNotIn("include_settings", block)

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


class MenuOrganisationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")
        cls.binds = (WEB / "tools-bind.js").read_text(encoding="utf-8")

    def _menu(self, mid):
        block = self.html.split('id="' + mid + '"', 1)[1]
        # Stop at the next menu panel or the end of the nav bar.
        stops = [block.find('<div class="nav-menu">'), block.find("</nav>")]
        stops = [x for x in stops if x > 0]
        return block[:min(stops)] if stops else block

    def test_maps_is_a_top_level_view_and_timeline_is_reachable(self):
        nav = self.html.split('<nav class="tabs" id="nav"', 1)[1].split("</nav>", 1)[0]
        self.assertIn('data-view="maps"', nav)
        self.assertIn('id="maps-timeline"', self.html)
        tools = self._menu("menu-tools")
        self.assertNotIn('data-view="maps"', tools)

    def test_study_tools_holds_study_operations_only(self):
        tools = self._menu("menu-tools")
        for gone in ("tc-bibliography", "tc-sermon-import", "tc-sermon-documents",
                     "tc-books-search", "tc-search-synopsis", "tc-audio-sources",
                     "tc-confessional-docs", "tc-catholic-readings",
                     "tc-text-comparison", "tc-copy-bible-verses",
                     "tc-visual-copy", "data-view=\"wordlists\"",
                     "data-view=\"memorization\""):
            self.assertNotIn(gone, tools)
        for kept in ("data-view=\"concordance\"", "vf-visual-filters",
                     "g-sensesearch", "g-refscan"):
            self.assertIn(kept, tools)

    def test_moved_tools_are_reachable_from_their_new_homes(self):
        homes = {
            "tc-text-comparison": "v-workspace",
            "tc-books-search": "v-search",
            "tc-confessional-docs": "v-guides",
            "menu-passage-guide": "v-guides",
            "tc-sermon-import": "v-sermon-manager",
            "n-prayer": "v-notes",
            "pl-devotions": "v-plans",
            "l-charts": "v-library",
            "tc-copy-bible-verses": "export-actions",
            "tc-visual-copy": "export-actions",
        }
        for control, home in homes.items():
            section = self.html.split('id="' + home + '"', 1)[1][:12000]
            self.assertIn(control, section, f"{control} is not in {home}")

    def test_settings_has_no_study_action(self):
        settings = self._menu("menu-settings")
        for gone in ("menu-passage-guide", "data-view=\"logs\""):
            self.assertNotIn(gone, settings)
        self.assertIn("tc-audio-sources", settings)
        self.assertIn("Audio", settings)
        self.assertIn("AI provider settings", settings)

    def test_command_palette_includes_relocated_controls(self):
        self.assertIn("$$('[data-palette]')", self.binds)
        self.assertGreaterEqual(self.html.count("data-palette="), 10)


class DataScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (WEB / "tools-sync.js").read_text(encoding="utf-8")
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")

    def test_one_data_screen_with_four_tabs(self):
        for tab in ("backup", "restore", "sync", "import"):
            self.assertIn("'" + tab + "'", self.js)
        self.assertNotIn("'export', 'Export'", self.js)
        self.assertIn("'dtab-' + key", self.js)
        self.assertIn("sync-tabs", self.js)
        self.assertIn('data-view="sync"', self.html)
        self.assertIn(">Data<", self.html)

    def test_watch_folder_and_settings_gate(self):
        self.assertIn("sync-watch", self.js)
        self.assertIn("bk-restore-settings", self.js)
        self.assertIn("include_settings", self.js)
        gbz = (Path(__file__).resolve().parents[1] / "gbz.py").read_text(encoding="utf-8")
        self.assertIn("include_settings: bool = False", gbz)

    def test_collab_service_is_gone(self):
        self.assertFalse((WEB / "collab.js").exists())
        self.assertNotIn("SharedFolder", self.js)
        routes = (Path(__file__).resolve().parents[1] / "server"
                  / "routes" / "sync.py").read_text(encoding="utf-8")
        self.assertNotIn('@endpoint("collab/', routes)
        self.assertFalse((Path(__file__).resolve().parents[1] / "collab.py").exists())


class ToolProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = (WEB / "app-core.js").read_text(encoding="utf-8")
        cls.speech = (WEB / "speech.js").read_text(encoding="utf-8")

    def test_pane_tools_are_profiled_by_reader(self):
        self.assertIn("const passagePane = kind === 'verse' || kind === 'date';",
                      self.core)
        self.assertIn("if (passagePane) {\n      const ls = el('select', '');", self.core)
        self.assertIn("if (passagePane) {\n      const mem", self.core)
        self.assertIn("if (kind !== 'audio')", self.core)
        self.assertIn("say.setAttribute('aria-label', 'Read this aloud')", self.core)

    def test_read_aloud_falls_back_cleanly(self):
        self.assertIn("parts.slice(i)", self.speech)
        self.assertIn("_browserFallback(", self.speech)
        self.assertIn("if (!blob) blob = await this._fetch(parts[at]", self.speech)
        self.assertIn("browser if it fails", self.speech)


class NamedControlTests(unittest.TestCase):
    def test_generated_controls_have_accessible_names(self):
        expected = {
            "ai.js": ["aria-label', (p.key_name || 'API key') + ' for ' + p.name"],
            "library.js": ["aria-label', (a.key_name || 'API key') + ' for ' + a.name"],
            "community-packs.js": ['id="cp-name" aria-label=', 'id="cp-json" aria-label='],
            "tools-sync.js": ["fs.setAttribute('aria-label', 'Sync folder')",
                              'id="ai-exp-pw" aria-label='],
            "personal-import.js": ['id="pi-data" aria-label='],
            "audio-sources.js": ['id="as-stream"', 'id="as-local"'],
        }
        for name, needles in expected.items():
            src = (WEB / name).read_text(encoding="utf-8")
            for needle in needles:
                self.assertIn(needle, src, name)


class PromptDataTests(unittest.TestCase):
    def test_unselected_actions_do_not_claim_library_sources(self):
        src = (Path(__file__).resolve().parents[1] / "ai.py").read_text(encoding="utf-8")
        self.assertIn('else "Text the reader selected:"', src)


class FirstRunCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tour = (WEB / "tour.js").read_text(encoding="utf-8")
        cls.rec = (WEB / "app-core.js").read_text(encoding="utf-8")

    def test_tour_matches_current_menus(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn("pane tab", self.tour)
        self.assertIn('data-view="maps"', html)
        self.assertIn('id="maps-timeline"', html)
        self.assertIn("Data (backup, restore, sync and import)", self.tour)
        self.assertIn("AI provider settings", self.tour)
        self.assertNotIn("topic guide", self.tour.lower())
        self.assertNotIn("sync is still settling", self.tour)
        self.assertNotIn("Settings → AI Assistant", self.tour)

    def test_recommendation_slides_match_current_menus(self):
        self.assertIn("Maps from the top bar", self.rec)
        self.assertIn("Settings → AI provider settings", self.rec)
        self.assertNotIn("enable the optional AI assistant in Settings",
                         self.rec)


if __name__ == "__main__":
    unittest.main()
