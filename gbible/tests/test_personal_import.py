"""Personal study-data interchange import."""

import os
import shutil
import tempfile
import unittest


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="gbible-import-")
        self.addCleanup(shutil.rmtree, self.home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = self.home
        self.addCleanup(lambda: (os.environ.pop("GBIBLE_HOME", None)
                                 if old is None else
                                 os.environ.__setitem__("GBIBLE_HOME", old)))
        from gbible import db, indexer, library, markup
        db.init()
        conn = db.connect()
        library.register(conn, id="KJV", name="KJV", type="Bible", v11n="KJV")
        conn.execute("UPDATE module SET installed_at=1 WHERE id='KJV'")
        idx = indexer.Indexer("KJV")
        idx.add(indexer.UnitIn(key="John.3.16", label="John 3:16",
                               segs=[markup.Seg("text", "For God so loved")],
                               book="John", chapter=3, verse=16))
        idx.finalise()

    def test_json_notes_and_highlights(self):
        from gbible import personalimport
        data = '{"format":"gbible-personal/1","items":[' \
               '{"kind":"note","ref":"John 3:16","title":"Love",' \
               '"body":"God loved the world"},' \
               '{"kind":"highlight","ref":"John 3:16","quote":"so loved",' \
               '"color":"yellow"}]}'
        r = personalimport.import_data(data)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["imported"], {"note": 1, "highlight": 1})
        self.assertEqual(r["total_skipped"], 0)

    def test_csv_and_unknown_ref_are_reported(self):
        from gbible import personalimport
        data = 'kind,ref,title,body\n' \
               'note,John 3:16,One,Text\n' \
               'note,Genesis 9:99,Bad,Text\n'
        r = personalimport.import_data(data)
        self.assertTrue(r["ok"])
        self.assertEqual(r["imported"]["note"], 1)
        self.assertEqual(r["total_skipped"], 1)

    def test_bad_format_refused(self):
        from gbible import personalimport
        self.assertFalse(personalimport.import_data(
            '{"format":"other/9","items":[]}')["ok"])


if __name__ == "__main__":
    unittest.main()
