"""Reading-navigation regressions: a verse-level picker and opt-in scroll sync.

The browser pieces are checked both statically (the route must exist, the
picker must ask for it, the toggle must be created in JS rather than in the
markup) and, where the logic is pure, by running the helper directly.  The
endpoint is exercised against a throwaway GBIBLE_HOME like the other storage
tests, so the real library is never touched.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
CORE_ROUTE = ROOT / "server" / "routes" / "core.py"
APP_JS = WEB / "app-core.js"
READER_JS = WEB / "reader.js"
INDEX_HTML = WEB / "index.html"


class StaticContractTests(unittest.TestCase):
    def test_verses_route_is_registered_and_read_only(self):
        src = CORE_ROUTE.read_text(encoding="utf-8")
        self.assertIn('@endpoint("bible/verses")', src)
        start = src.index('@endpoint("bible/verses")')
        end = src.find("\n# ---", start)
        body = src[start:end if end != -1 else None]
        self.assertIn("SELECT DISTINCT verse FROM unit", body)
        self.assertIn("library.get_installed", body)
        self.assertIn("_bounded_int", body)
        for verb in ("INSERT INTO", "UPDATE ", "DELETE FROM"):
            self.assertNotIn(verb, body)
        # The same name must be used by the client, or the picker is dead.
        self.assertIn("api('bible/verses'", APP_JS.read_text(encoding="utf-8"))

    def test_picker_keeps_book_chapter_and_adds_verses(self):
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn('ref-picker-books', js)
        self.assertIn('ref-picker-chapters', js)
        self.assertIn('ref-picker-verses', js)
        self.assertIn("Verse</div>", js)
        # Chapter clicks still open the chapter; a verse click opens book
        # chapter:verse and asks for that one verse rather than the whole span.
        self.assertIn("activeBook.name + ' ' + chapter", js)
        self.assertIn("activeBook.name + ' ' + pickerChapter + ':' + verse", js)
        self.assertIn("{ span: 'verse' }", js)
        self.assertIn("{ span: 'chapter' }", js)

    def test_sync_toggle_is_added_in_js_not_in_the_page(self):
        html = INDEX_HTML.read_text(encoding="utf-8")
        self.assertNotIn("ws-syncscroll", html)
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("document.getElementById('workspace-bar')", js)
        self.assertIn("btn.id = 'ws-syncscroll'", js)
        self.assertIn("aria-pressed", js)
        self.assertIn("gbible:sync-scroll", js)
        self.assertIn("initSyncScrollToggle()", js)
        self.assertIn("ScrollSync.set(", js)

    def test_sync_reader_uses_unit_keys_and_guards_feedback(self):
        js = READER_JS.read_text(encoding="utf-8")
        self.assertIn("v.dataset.k", js)
        self.assertIn("addEventListener('scroll'", js)
        self.assertIn("Date.now()", js)          # throttled
        self.assertIn("this.applying", js)       # own writes do not echo back
        self.assertIn("S.layout.panes", js)
        self.assertIn("link_set", js)
        # The design note is part of the contract: the next reader needs to
        # know why the guard and the single capturing listener are there.
        self.assertIn("Design: opt-in", js)


class PureHelperTests(unittest.TestCase):
    def test_verse_numbers_normalises_unit_rows(self):
        from gbible.server.routes.core import verse_numbers
        rows = [{"verse": 4}, {"verse": 1}, {"verse": "2"},
                {"verse": 4}, {"verse": None}, {"verse": 0},
                {"verse": "n/a"}, {}]
        self.assertEqual(verse_numbers(rows), [1, 2, 4])
        self.assertEqual(verse_numbers([]), [])

    def test_verse_at_edge_chooses_last_verse_above_the_edge(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        verses = [
            {"key": "John.3.1", "top": 0},
            {"key": "John.3.2", "top": 40},
            {"key": "John.3.3", "top": 80},
        ]
        script = (
            "const fs=require('fs'),vm=require('vm');"
            "const ctx={console};vm.createContext(ctx);"
            "vm.runInContext(fs.readFileSync(%s,'utf8')"
            "+'\\n;globalThis.__verseAtEdge=verseAtEdge;',ctx);"
            "const f=ctx.__verseAtEdge;"
            "const v=%s;"
            "console.log(JSON.stringify([f([],8),f(v,8),f(v,50),"
            "f(v,200),f([{top:0},{key:'A',top:10}],8)]));"
        ) % (json.dumps(str(READER_JS)), json.dumps(verses))
        proc = subprocess.run([node, "-e", script], capture_output=True,
                              text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout.strip()),
                         ["", "John.3.1", "John.3.2", "John.3.3", "A"])


class VerseEndpointTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.mkdtemp(prefix="gbible-reading-nav-")
        self.addCleanup(shutil.rmtree, home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = home

        def _restore():
            if old is None:
                os.environ.pop("GBIBLE_HOME", None)
            else:
                os.environ["GBIBLE_HOME"] = old
        self.addCleanup(_restore)

        from gbible import db, library
        db.init()
        conn = db.connect()
        library.register(conn, id="navbible", name="Nav Bible", type="Bible",
                         v11n="KJV", lang="eng", installed_at=1)
        for verse in (1, 2, 4, 4, None):
            conn.execute(
                "INSERT OR REPLACE INTO unit(module_id,key,ord,book,chapter,verse,"
                "ref_label,text) VALUES(?,?,?,?,?,?,?,?)",
                ("navbible", "John.3." + str(verse or 0), verse or 0,
                 "John", 3, verse, "John 3:" + str(verse), "text"))
        conn.commit()
        from gbible.server.routes import common
        self.route = common.route

    def test_only_verses_present_in_the_module_are_returned(self):
        before = self._unit_rows()
        r = self.route("bible/verses", {"id": "navbible", "book": "John",
                                        "chapter": "3"})
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["verses"], [1, 2, 4])
        self.assertEqual(r["count"], 3)
        self.assertEqual(self._unit_rows(), before)   # read-only

    def test_bad_requests_are_refused_without_an_exception(self):
        for args in ({}, {"id": "navbible", "book": "John"},
                     {"id": "navbible", "book": "Nope", "chapter": 3},
                     {"id": "missing", "book": "John", "chapter": 3}):
            r = self.route("bible/verses", args)
            self.assertFalse(r["ok"], args)
            self.assertTrue(r.get("error"), args)

    def _unit_rows(self):
        from gbible import db
        return db.connect().execute(
            "SELECT module_id,key,verse FROM unit ORDER BY key").fetchall()


if __name__ == "__main__":
    unittest.main()
