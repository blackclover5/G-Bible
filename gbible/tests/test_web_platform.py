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
        for kept in ("id=\"g-concordance\"", "id=\"g-ntuseot\"",
                     "vf-visual-filters", "g-sensesearch", "g-refscan",
                     "id=\"g-guide-pane\"", "id=\"g-wordstudy-pane\""):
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


class HighlightFlowTests(unittest.TestCase):
    """A highlight that is saved but never painted reads as "nothing happened".

    WebKitGTK (the Flatpak shell) can collapse a selection when the context
    menu opens, so every entry point must fall back to the selection recorded
    on `selectionchange`, and all of them must repaint after saving -- marks
    are only applied while a pane renders.
    """

    @classmethod
    def setUpClass(cls):
        cls.reader = (WEB / "reader.js").read_text(encoding="utf-8")
        cls.panes = (WEB / "panes.js").read_text(encoding="utf-8")
        cls.selcard = (WEB / "tools-selcard.js").read_text(encoding="utf-8")
        cls.study = (WEB / "study.js").read_text(encoding="utf-8")

    def _block(self, src: str, start: str, end: str) -> str:
        return src.split(start, 1)[1].split(end, 1)[0]

    def test_verse_context_menu_keeps_the_last_selection(self):
        block = self._block(self.reader, "  wordMenu(e, sp, m, it) {",
                            "    const targetEl =")
        self.assertIn("S.lastSelection", block)

    def test_paint_caches_load_before_the_workspace_is_rendered(self):
        core = (WEB / "app-core.js").read_text(encoding="utf-8")
        boot = core.split("if (!await this.loadLibrary())", 1)[1]
        boot = boot.split("this.fillSelectors();", 1)[0]
        workspace = boot.index("await this.loadWorkspace()")
        for name in ("await Highlights.load()", "await Tags.load()",
                     "await ClickSearch.load()"):
            self.assertLess(boot.index(name), workspace, name)

    def test_verse_context_menu_can_highlight_the_whole_verse(self):
        # The verse-span handler stops propagation before the pane-body
        # handler (which has this fallback) can run, so it must carry it too.
        self.assertIn("const highlightText = selectedText || (it && it.text) || '';",
                      self.reader)

    def test_highlight_add_falls_back_and_marks_in_place(self):
        block = self._block(self.panes, "  async add(moduleId, unitKey, ref, color, forced, label) {",
                            "  async remove(hid) {")
        self.assertIn("S.lastSelection", block)
        self.assertIn("this.refresh(moduleId, unitKey)", block)
        self.assertNotIn("Reader.repaint()", block)
        self.assertIn("if (sel) sel.removeAllRanges()", block)

    def test_highlight_menu_has_an_immediate_remove_button(self):
        block = self._block(self.study, "label: 'Highlight selection',",
                            "items.push({ label: 'Note on this verse'")
        self.assertIn("Highlights.removeAt(m.id, unitKey, selText)", block)
        self.assertNotIn("confirm(", block)
        menu = self._block(self.study, "if (it.remove) {", "m.appendChild(row);")
        self.assertIn("el('button', 'btn tiny danger', 'Remove')", menu)

    def test_remove_at_deletes_and_refreshes_without_a_prompt(self):
        block = self._block(self.panes, "  async removeAt(moduleId, unitKey, quote) {",
                            "  /* Repaint the marks on one verse")
        self.assertIn("api('highlights', { action: 'delete'", block)
        self.assertIn("this.refresh(moduleId, unitKey)", block)
        self.assertNotIn("confirm(", block)

    def test_highlight_changes_do_not_rebuild_the_panes(self):
        removal = self._block(self.panes, "  async remove(hid) {",
                              "  /* Repaint the marks on one verse")
        self.assertIn("this.refresh(row.module_id, row.unit_key)", removal)
        self.assertNotIn("Reader.repaint()", removal)
        refresh = self._block(self.panes, "  refresh(moduleId, unitKey) {",
                              "  /* Undo the marks this object inserted")
        self.assertIn("this._unmark(sp)", refresh)
        self.assertIn("this.mark(sp, mid, unitKey,", refresh)

    def test_selection_card_saves_through_the_same_path(self):
        self.assertEqual(self.selcard.count("Highlights.add("), 2)
        # Repainting inside add() covers both entry points; the context menu
        # must not do it a second time.
        block = self._block(self.study, "label: 'Highlight selection',",
                            "items.push({ label: 'Note on this verse'")
        self.assertNotIn("Reader.repaint()", block)


class SpeechSelectionTests(unittest.TestCase):
    """The read-aloud verse marker is a selection, not just an animation."""

    @classmethod
    def setUpClass(cls):
        cls.speech = (WEB / "speech.js").read_text(encoding="utf-8")

    def test_spoken_verse_becomes_the_current_selection(self):
        block = self.speech.split("  _markVerse(i) {", 1)[1].split("  stop() {", 1)[0]
        self.assertIn("classList.add('speaking', 'selected')", block)
        self.assertIn("S.lastSelection =", block)
        self.assertIn("this._pane.selectedVerse = { key: item.key, label: item.label };",
                      block)

    def test_stopping_keeps_the_verse_selected(self):
        self.assertIn("this._clearMarks(true);", self.speech)
        clear = self.speech.split("  _clearMarks(keepSelection = false) {", 1)[1]
        self.assertIn("if (!keepSelection) {", clear)
        self.assertIn("$$('.sentence.selected')", clear)


class SpeechEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (WEB / "speech.js").read_text(encoding="utf-8")

    def test_speak_asks_for_the_installed_voice_before_gating(self):
        speak = self.js.split("  async speak(pane, btn) {", 1)[1]
        speak = speak.split("  /* ---------------------------------------------------------------- server", 1)[0]
        self.assertNotIn("if (!this.supported())", speak)
        self.assertIn("await this._ask()", speak)

    def test_auto_counts_as_supported_without_a_browser_engine(self):
        self.assertIn("if (s.engine === 'server' || s.engine === 'auto') return true;",
                      self.js)

    def test_book_sections_are_read_one_sentence_at_a_time(self):
        self.assertIn("  _chunks(text, limit = 50) {", self.js)
        self.assertIn(r"String(text || '').split(/\n\s*\n+/)", self.js)
        self.assertIn("if (wordCount(sentence) <= limit) { out.push(sentence); return; }",
                      self.js)
        self.assertIn("sentence.split(/[;,]\\s+/)", self.js)
        self.assertNotIn("count + n > limit", self.js)
        self.assertIn("const abbr = new Set(['st', 'dr', 'mr'", self.js)
        self.assertIn("if (!abbr.has(token) && !initial && !/^\\d+$/.test(token))",
                      self.js)
        speak = self.js.split("  async speak(pane, btn) {", 1)[1]
        speak = speak.split("  /* ---------------------------------------------------------------- server", 1)[0]
        self.assertIn("const verseReader = !!m.is_bible", speak)
        self.assertIn("this._chunks(text)", speak)
        self.assertIn("key: it.key + '#' + i", speak)
        self.assertIn("u.key.indexOf(key + '#') === 0", speak)

    def test_voice_marker_moves_per_sentence_in_commentaries(self):
        self.assertIn("'.sentence[data-k], .verse[data-k]'", self.js)
        mark = self.js.split("  _markVerse(i) {", 1)[1].split("  stop() {", 1)[0]
        self.assertIn("spans.find(v => v.dataset.k === item.key)", mark)
        self.assertIn("verse.classList.add('reading-here')", self.js)
        self.assertIn("$$('.verse.selected', this._paneEl)", self.js)
        css = (WEB / "style.css").read_text(encoding="utf-8")
        self.assertIn(".pane.reading .verse.reading-here { opacity: 1; }", css)
        self.assertIn(".sentence.speaking {", css)
        reader = (WEB / "reader.js").read_text(encoding="utf-8")
        self.assertIn("  markSentences(root, key, pieces) {", reader)
        self.assertIn("if (!m.is_bible && typeof Speech !== 'undefined'"
                      " && Speech._chunks)", reader)

    def test_install_switches_auto_to_the_installed_voice(self):
        block = self.js.split("if (job.state === 'done') {", 1)[1]
        block = block.split("if (job.state === 'error'", 1)[0]
        self.assertIn("now.engine = 'server'", block)
        self.assertIn("this.applySettings(now)", block)
        self.assertIn("Voice installed and selected", block)


class OrganiseMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")

    def _options(self, select_id):
        return self.html.split('id="' + select_id + '"', 1)[1].split("</select>", 1)[0]

    def test_removed_sections_are_gone(self):
        organise = self._options("o-tab")
        for gone in ("quotations", "sermon-starter", "community-tags",
                     "draw-on-screen", "courses"):
            self.assertNotIn('value="' + gone + '"', organise)
        self.assertNotIn("tc-community-tags", self.html)
        self.assertNotIn("tc-draw-on-screen", self.html)

    def test_kept_sections_and_sermon_starter_home(self):
        organise = self._options("o-tab")
        for kept in ("collections", "lists", "notebooks", "templates",
                     "charts", "qa", "sense-lexicon"):
            self.assertIn('value="' + kept + '"', organise)
        self.assertIn('value="sermon-starter"', self._options("sm-tab"))
        sermon = (WEB / "tools-sermon.js").read_text(encoding="utf-8")
        self.assertIn("if (tab === 'sermon-starter') return Organise.sermonStarterView(body);",
                      sermon)

    def test_removed_endpoints_are_gone_but_sermon_starter_stays(self):
        routes = Path(__file__).resolve().parents[1] / "server" / "routes"
        src = "".join(p.read_text(encoding="utf-8") for p in routes.glob("*.py"))
        for name in ("quotations", "community-tags", "courses", "draw-on-screen"):
            self.assertNotIn('@endpoint("' + name + '")', src)
        self.assertIn('@endpoint("sermon-starter")', src)


class OrganiseQualityTests(unittest.TestCase):
    def test_plain_questions_are_turned_into_search_terms(self):
        from gbible import study
        self.assertEqual(study._qa_topic("What does baptism mean?"), "baptism")
        self.assertEqual(study._qa_topic("What is the meaning of baptism?"),
                         "baptism")
        self.assertEqual(study._qa_topic("faith"), "faith")

    def test_qa_and_sense_lexicon_explain_empty_results(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("quotes what they say — it does not make up an answer", core)
        self.assertIn("No lexicon entry for this word", core)
        self.assertIn("No tagged occurrences found", core)

    def test_collections_explains_what_it_is(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("named set of resources you study together", core)


class SermonManagerTests(unittest.TestCase):
    def test_sermon_starter_tab_is_not_reset_by_app_show(self):
        core = (WEB / "app-core.js").read_text(encoding="utf-8")
        self.assertIn("'sermon-starter'].includes(smTab.value)", core)
        bind = (WEB / "tools-bind.js").read_text(encoding="utf-8")
        self.assertIn("tab.value = 'sermon-starter'", bind)

    def test_starter_uses_real_references_and_creates_a_sermon(self):
        from gbible import study
        src = (Path(__file__).resolve().parents[1] / "study.py").read_text(
            encoding="utf-8")
        self.assertIn('r.get("label") or r.get("title") or r.get("key")', src)
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("Start a sermon from this", core)
        self.assertNotIn("Illustrations</div>", core.split("async sermonStarterView", 1)[1][:5000])

    def test_import_uses_an_in_app_dialog(self):
        src = (WEB / "tools-sermon.js").read_text(encoding="utf-8")
        block = src.split("  wireImport(body) {", 1)[1].split("\n  },\n", 1)[0]
        self.assertNotIn("= prompt(", block)
        self.assertIn("modal('Import a sermon'", block)


class WordListTests(unittest.TestCase):
    def test_naming_and_deleting_use_in_app_dialogs(self):
        src = (WEB / "tools-wordlists.js").read_text(encoding="utf-8")
        self.assertNotIn("= prompt(", src)
        self.assertNotIn("if (!confirm(", src)
        for marker in ("modal('Keep as a word list'", "modal('New word list'",
                       "modal('Rename word list'", "modal('Delete word list'"):
            self.assertIn(marker, src)

    def test_word_list_round_trip(self):
        from gbible.server.routes.common import route
        made = route('wordlist', {'action': 'from-results', 'name': 'RoundTrip',
            'hits': [{'term': 'faith', 'key': 'Gen.1.1',
                      'module_id': 'crosswire-asv', 'label': 'Gen 1:1',
                      'text': 'test'}]})
        self.assertTrue(made.get('ok'), made)
        wid = made['list']['id']
        try:
            r = route('wordlist/occurrences', {'id': wid})
            self.assertTrue(r.get('ok'), r)
            self.assertTrue(r.get('pinned'))
            self.assertEqual(r['pinned'][0]['ref_label'], 'Gen 1:1')
        finally:
            route('wordlist', {'action': 'delete', 'id': wid})


class PersonalNotesTests(unittest.TestCase):
    def test_notes_and_clippings_round_trip(self):
        from gbible.server.routes.common import route
        made = route('notes/save', {'kind': 'note', 'title': 'Audit note',
                                    'body': 'text', 'ref_label': 'John 3:16'})
        nid = made['note']['id']
        try:
            self.assertEqual(route('notes/get', {'id': nid})['note']['title'],
                             'Audit note')
            self.assertTrue(route('notes/at', {'ref': 'John 3:16'})['notes'])
        finally:
            route('notes/delete', {'id': nid})
        cl = route('clipping', {'action': 'save', 'heading': 'Audit clip'})
        cid = cl['clipping']['id']
        try:
            route('clipping', {'action': 'add', 'id': cid,
                               'quote': 'For God so loved',
                               'module': 'crosswire-asv', 'ref': 'John 3:16',
                               'key': 'John.3.16'})
            rows = route('clipping', {})['clippings']
            self.assertTrue(any(c['id'] == cid and c['items'] for c in rows))
        finally:
            route('clipping', {'action': 'delete', 'id': cid})

    def test_clippings_use_in_app_dialogs(self):
        src = (WEB / "tools-clippings.js").read_text(encoding="utf-8")
        self.assertNotIn("= prompt(", src)
        self.assertNotIn("if (!confirm(", src)
        self.assertIn("modal('Delete clip'", src)
        bind = (WEB / "tools-bind.js").read_text(encoding="utf-8")
        block = bind.split("const clNew = $('#cl-new')", 1)[1].split("\n  };", 1)[0]
        self.assertIn("modal('New clip'", block)
        self.assertNotIn("prompt(", block)

    def test_note_and_highlight_delete_have_no_browser_prompt(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        note = core.split("$('#ne-del').onclick", 1)[1].split("\n    };", 1)[0]
        self.assertIn("modal('Delete note'", note)
        self.assertNotIn("confirm(", note)
        hl = core.split("const del = e.target.closest('a[data-hid]');", 1)[1]
        hl = hl.split("return;\n      }", 1)[0]
        self.assertNotIn("confirm(", hl)
        panes = (WEB / "panes.js").read_text(encoding="utf-8")
        add = panes.split("  async add(moduleId, unitKey, ref, color, forced, label) {",
                          1)[1].split("  async remove(hid) {", 1)[0]
        self.assertNotIn("prompt(", add)


if __name__ == "__main__":
    unittest.main()
