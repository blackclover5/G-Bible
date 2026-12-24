"""Search regressions from the Search audit."""

import os
import shutil
import tempfile
import unittest


class SearchEngineTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.mkdtemp(prefix="gbible-search-")
        self.addCleanup(shutil.rmtree, home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = home

        def restore():
            if old is None:
                os.environ.pop("GBIBLE_HOME", None)
            else:
                os.environ["GBIBLE_HOME"] = old
        self.addCleanup(restore)
        from gbible import db, indexer, library, search
        db.init()
        self.search = search
        self.library = library
        conn = db.connect()
        library.register(conn, id="fz", name="fz", type="Bible", v11n="KJV")
        idx = indexer.Indexer("fz")
        for key, text in [
            ("TST.1.1", "God heard the prayer of his people."),
            ("TST.1.2", "They kept the faith and were faithful."),
            ("TST.1.3", "The people rejoiced and were glad."),
        ]:
            from gbible import markup
            idx.add(indexer.UnitIn(
                key=key, label=key,
                segs=[markup.Seg("text", text)],
                book="TST", chapter=1, verse=int(key.rsplit(".", 1)[1])))
        idx.finalise()

    def test_set_operators_do_not_raise(self):
        for query in ("faith IN lord", "faith INTERSECTS lord",
                      "faith NOT IN lord", "faith NOT INTERSECTS lord"):
            r = self.search.search(query,
                                   self.search.SearchOpts(modules=["fz"], limit=5))
            self.assertTrue(r.get("ok"), (query, r.get("error")))

    def test_limit_and_offset_are_honoured(self):
        opts = self.search.SearchOpts(modules=["fz"], limit=2, offset=0)
        first = self.search.search("people", opts)
        self.assertLessEqual(len(first["hits"]), 2)
        opts2 = self.search.SearchOpts(modules=["fz"], limit=2, offset=2)
        second = self.search.search("people", opts2)
        self.assertTrue(second.get("ok"))


class MatchCaseTests(unittest.TestCase):
    """Match case must actually distinguish capitalisation in the exact pass."""

    def setUp(self):
        home = tempfile.mkdtemp(prefix="gbible-case-")
        self.addCleanup(shutil.rmtree, home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = home

        def restore():
            if old is None:
                os.environ.pop("GBIBLE_HOME", None)
            else:
                os.environ["GBIBLE_HOME"] = old
        self.addCleanup(restore)
        from gbible import db, indexer, library, markup, search
        db.init()
        conn = db.connect()
        library.register(conn, id="bib", name="bib", type="Bible", v11n="KJV")
        conn.execute("UPDATE module SET installed_at=1 WHERE id='bib'")
        idx = indexer.Indexer("bib")
        for key, text in [
            ("TST.1.1", "God is love."),
            ("TST.1.2", "god is lowercase here."),
            ("TST.1.3", "GOD is shouting."),
        ]:
            idx.add(indexer.UnitIn(key=key, label=key,
                                   segs=[markup.Seg("text", text)],
                                   book="TST", chapter=1,
                                   verse=int(key.rsplit(".", 1)[1])))
        idx.finalise()
        self.search = search

    def _keys(self, q, match_case):
        r = self.search.search(
            q, self.search.SearchOpts(modules=["bib"], match_case=match_case))
        self.assertTrue(r["ok"], r.get("error"))
        return [h["key"] for h in r["hits"]]

    def test_case_insensitive_matches_every_capitalisation(self):
        self.assertEqual(len(self._keys("god", False)), 3)

    def test_case_sensitive_matches_only_the_exact_capitalisation(self):
        self.assertEqual(self._keys("God", True), ["TST.1.1"])
        self.assertEqual(self._keys("god", True), ["TST.1.2"])
        self.assertEqual(self._keys("GOD", True), ["TST.1.3"])


class WildcardTests(unittest.TestCase):
    """* and ? must survive tokenisation and reach both the FTS and exact passes."""

    def setUp(self):
        home = tempfile.mkdtemp(prefix="gbible-wild-")
        self.addCleanup(shutil.rmtree, home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = home

        def restore():
            if old is None:
                os.environ.pop("GBIBLE_HOME", None)
            else:
                os.environ["GBIBLE_HOME"] = old
        self.addCleanup(restore)
        from gbible import db, indexer, library, markup, search
        db.init()
        conn = db.connect()
        library.register(conn, id="bib", name="bib", type="Bible", v11n="KJV")
        conn.execute("UPDATE module SET installed_at=1 WHERE id='bib'")
        idx = indexer.Indexer("bib")
        for key, text in [
            ("TST.1.1", "We love the Lord."),
            ("TST.1.2", "He loved the people."),
            ("TST.1.3", "The lovely land."),
            ("TST.1.4", "Above all, have charity."),
        ]:
            idx.add(indexer.UnitIn(key=key, label=key,
                                   segs=[markup.Seg("text", text)],
                                   book="TST", chapter=1,
                                   verse=int(key.rsplit(".", 1)[1])))
        idx.finalise()
        self.search = search

    def _keys(self, q):
        r = self.search.search(q, self.search.SearchOpts(modules=["bib"]))
        self.assertTrue(r["ok"], r.get("error"))
        return [h["key"] for h in r["hits"]]

    def test_suffix_wildcard(self):
        self.assertEqual(set(self._keys("love*")),
                         {"TST.1.1", "TST.1.2", "TST.1.3"})

    def test_single_character_wildcard(self):
        self.assertEqual(self._keys("lov?"), ["TST.1.1"])

    def test_internal_wildcard(self):
        self.assertEqual(self._keys("lo*e"), ["TST.1.1"])

    def test_leading_wildcard_says_why_it_cannot_be_answered(self):
        r = self.search.search("*ove", self.search.SearchOpts(modules=["bib"]))
        self.assertTrue(r["ok"])
        self.assertTrue(any("leading" in w.lower()
                            for w in r.get("warnings") or []), r.get("warnings"))


class TitleMatchTests(unittest.TestCase):
    """A title-only hit over an empty body must not crash the ranking pass."""

    def setUp(self):
        home = tempfile.mkdtemp(prefix="gbible-title-")
        self.addCleanup(shutil.rmtree, home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = home

        def restore():
            if old is None:
                os.environ.pop("GBIBLE_HOME", None)
            else:
                os.environ["GBIBLE_HOME"] = old
        self.addCleanup(restore)
        from gbible import db, indexer, library, markup, search
        db.init()
        conn = db.connect()
        library.register(conn, id="bib", name="bib", type="Bible", v11n="KJV")
        conn.execute("UPDATE module SET installed_at=1 WHERE id='bib'")
        idx = indexer.Indexer("bib")
        idx.add(indexer.UnitIn(key="TST.1.1", label="TST 1:1",
                               segs=[markup.Seg("text", "")], book="TST",
                               chapter=1, verse=1, extra={"title": "THE BOOK OF MOSES"},
                               title="THE BOOK OF MOSES"))
        idx.add(indexer.UnitIn(key="TST.1.2", label="TST 1:2",
                               segs=[markup.Seg("text", "Moses spoke.")], book="TST",
                               chapter=1, verse=2))
        idx.finalise()
        self.search = search

    def test_empty_body_with_title_hit(self):
        r = self.search.search("Moses", self.search.SearchOpts(modules=["bib"]))
        self.assertTrue(r["ok"])
        self.assertIn("TST.1.1", [h["key"] for h in r["hits"]])


class ReferenceWordTests(unittest.TestCase):
    """A bare book name is a word to find; a book + verse is a reference."""

    def setUp(self):
        home = tempfile.mkdtemp(prefix="gbible-refword-")
        self.addCleanup(shutil.rmtree, home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = home

        def restore():
            if old is None:
                os.environ.pop("GBIBLE_HOME", None)
            else:
                os.environ["GBIBLE_HOME"] = old
        self.addCleanup(restore)
        from gbible import db, indexer, library, markup, search
        db.init()
        conn = db.connect()
        library.register(conn, id="bib", name="bib", type="Bible", v11n="KJV")
        conn.execute("UPDATE module SET installed_at=1 WHERE id='bib'")
        idx = indexer.Indexer("bib")
        for bk, ch, vs, text in [
            ("Josh", 1, 1, "After the death of Moses."),
            ("Josh", 2, 1, "Joshua sent two men to spy."),
            ("1John", 4, 8, "God is love."),
        ]:
            label = "1 John 4:8" if bk == "1John" else f"{bk} {ch}:{vs}"
            idx.add(indexer.UnitIn(key=f"{bk}.{ch}.{vs}",
                                   label=label,
                                   segs=[markup.Seg("text", text)], book=bk,
                                   chapter=ch, verse=vs))
        idx.finalise()
        self.search = search

    def _hits(self, q):
        return self.search.search(q, self.search.SearchOpts(modules=["bib"]))["hits"]

    def test_bare_book_name_searches_for_the_word(self):
        self.assertEqual([h["label"] for h in self._hits("Joshua")], ["Josh 2:1"])
        self.assertEqual([h["label"] for h in self._hits("Moses")], ["Josh 1:1"])

    def test_book_and_verse_is_one_reference(self):
        self.assertEqual([h["label"] for h in self._hits("Josh 2:1")], ["Josh 2:1"])
        self.assertEqual([h["label"] for h in self._hits("Joshua 2:1")], ["Josh 2:1"])
        self.assertEqual([h["label"] for h in self._hits("1 John 4:8")], ["1 John 4:8"])


class SearchRouteTests(unittest.TestCase):
    def test_query_string_booleans_are_parsed(self):
        from gbible.server.routes.common import _flag, _bounded_int
        self.assertFalse(_flag("false"))
        self.assertFalse(_flag("0"))
        self.assertTrue(_flag("true"))
        self.assertEqual(_bounded_int("abc", 200), 200)
        self.assertEqual(_bounded_int("-5", 200, low=1), 1)


if __name__ == "__main__":
    unittest.main()
