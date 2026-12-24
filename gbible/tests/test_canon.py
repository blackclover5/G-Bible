"""Canonical navigation: stepping back a verse must land at a real verse."""

import os
import tempfile
import unittest
from unittest import mock

from gbible import canon, db


class CanonNavigationTests(unittest.TestCase):
    def test_prev_verse_uses_the_previous_chapters_verse_count(self):
        # Genesis 1 has 31 verses, Genesis 50 has 26.  Using the book's last
        # chapter here used to land on Gen 1:26 when stepping back from 2:1.
        self.assertEqual(canon.prev_ref(canon.Ref("Gen", 2, 1)),
                         canon.Ref("Gen", 1, 31))
        self.assertEqual(canon.prev_ref(canon.Ref("Rev", 2, 1)),
                         canon.Ref("Rev", 1, 20))
        self.assertEqual(canon.prev_ref(canon.Ref("John", 3, 1)),
                         canon.Ref("John", 2, 25))

    def test_prev_verse_inside_a_chapter(self):
        self.assertEqual(canon.prev_ref(canon.Ref("Gen", 1, 3)),
                         canon.Ref("Gen", 1, 2))

    def test_prev_verse_crosses_a_book_boundary(self):
        self.assertEqual(canon.prev_ref(canon.Ref("Exod", 1, 1)),
                         canon.Ref("Gen", 50, 26))

    def test_next_verse_stays_inside_the_chapter(self):
        self.assertEqual(canon.next_ref(canon.Ref("Gen", 1, 31)),
                         canon.Ref("Gen", 2, 1))


class HistoryCapTests(unittest.TestCase):
    def test_history_is_bounded(self):
        with tempfile.TemporaryDirectory() as home, \
                mock.patch.dict(os.environ, {"GBIBLE_HOME": home}), \
                mock.patch.object(db, "MAX_HISTORY", 5):
            for i in range(12):
                db.log_history("test", f"entry {i}")
            rows = db.connect().execute(
                "SELECT text FROM history ORDER BY id").fetchall()
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[-1]["text"], "entry 11")


if __name__ == "__main__":
    unittest.main()
