"""Note version history: a snapshot per real edit, a read-only history route,
and an undo that keeps the version it replaced.

Like the rest of the database tests, every case runs against a throwaway
GBIBLE_HOME and never touches the real library.
"""

import json
import os
import shutil
import sqlite3
import tempfile
import unittest


def _scratch_home(test_case):
    home = tempfile.mkdtemp(prefix="gbible-note-history-")
    test_case.addCleanup(shutil.rmtree, home, True)
    old = os.environ.get("GBIBLE_HOME")
    os.environ["GBIBLE_HOME"] = home

    def _restore():
        if old is None:
            os.environ.pop("GBIBLE_HOME", None)
        else:
            os.environ["GBIBLE_HOME"] = old

    test_case.addCleanup(_restore)
    return home


class NoteHistoryTests(unittest.TestCase):
    def setUp(self):
        self.home = _scratch_home(self)
        from gbible import db, notes
        self.db, self.notes = db, notes
        db.bump_generation()
        self.nid = "history-note"
        self.saved = notes.save({
            "id": self.nid, "kind": "note", "title": "First",
            "body": "the first text", "ref_label": "John 3:16",
            "tags": ["grace"], "meta": {},
        })

    def _rows(self):
        return self.db.connect().execute(
            "SELECT * FROM note_revision WHERE note_id=? "
            "ORDER BY saved_at, id", (self.nid,)).fetchall()

    def test_save_snapshots_the_current_row_before_overwriting_it(self):
        self.assertEqual(self._rows(), [], "creating a note made a revision")
        self.notes.save({"id": self.nid, "body": "the second text"})
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        old = json.loads(rows[0]["snapshot"])
        self.assertEqual(old["title"], "First")
        self.assertEqual(old["body"], "the first text")
        self.assertEqual(old["id"], self.nid)
        self.assertEqual(old["ref_label"], "John 3:16")
        self.assertEqual(rows[0]["body"], "the first text")
        self.assertEqual(rows[0]["kind"], "note")
        self.assertEqual(rows[0]["ref"], "John 3:16")
        self.assertTrue(rows[0]["saved_at"] > 0)
        # The new row won through: the snapshot is not the stored value.
        self.assertEqual(self.notes.get(self.nid)["body"], "the second text")

    def test_unchanged_save_does_not_add_a_revision(self):
        self.notes.save({"id": self.nid, "body": "the second text"})
        before = len(self._rows())
        # The editor re-posts the loaded note with a fresh updated_at each time.
        self.notes.save(dict(self.saved, body="the second text",
                             updated_at=999999.0))
        self.notes.save({"id": self.nid, "body": "the second text"})
        self.assertEqual(len(self._rows()), before)

    def test_history_endpoint_returns_revisions_newest_first(self):
        from gbible.server.routes import common
        self.notes.save({"id": self.nid, "body": "second"})
        self.notes.save({"id": self.nid, "body": "third"})
        r = common.route("notes/history", {"id": self.nid})
        self.assertTrue(r["ok"])
        revs = r["revisions"]
        self.assertEqual(len(revs), 2)
        self.assertEqual([v["snapshot"]["body"] for v in revs],
                         ["second", "the first text"])
        self.assertEqual([v["body"] for v in revs],
                         ["second", "the first text"])
        self.assertGreaterEqual(revs[0]["saved_at"], revs[1]["saved_at"])
        self.assertGreater(revs[0]["id"], revs[1]["id"])

    def test_restore_endpoint_restores_through_save_and_keeps_current(self):
        from gbible.server.routes import common
        self.notes.save({"id": self.nid, "body": "second"})
        self.notes.save({"id": self.nid, "body": "third"})
        revs = common.route("notes/history", {"id": self.nid})["revisions"]
        oldest = revs[-1]
        r = common.route("notes/restore", {
            "id": self.nid, "revision_id": str(oldest["id"])})
        self.assertTrue(r["ok"])
        self.assertTrue(r["restored"])
        self.assertEqual(r["note"]["id"], self.nid)
        self.assertEqual(r["note"]["body"], "the first text")
        self.assertEqual(self.notes.get(self.nid)["title"], "First")
        # Nothing was lost: restoring replaced "third", so it is now in history.
        after = common.route("notes/history", {"id": self.nid})["revisions"]
        self.assertEqual(len(after), 3)
        self.assertEqual(after[0]["snapshot"]["body"], "third")
        self.assertEqual(after[-1]["snapshot"]["body"], "the first text")

    def test_history_and_restore_are_ok_without_a_usable_id(self):
        from gbible.server.routes import common
        self.assertEqual(common.route("notes/history", {}),
                         {"ok": True, "revisions": []})
        self.assertEqual(common.route("notes/history", {"id": "missing"}),
                         {"ok": True, "revisions": []})
        r = common.route("notes/restore", {})
        self.assertTrue(r["ok"])
        self.assertFalse(r["restored"])
        self.assertIsNone(r["note"])
        r = common.route("notes/restore", {
            "id": self.nid, "revision_id": "not-a-number"})
        self.assertTrue(r["ok"])
        self.assertFalse(r["restored"])


class NoteHistoryMigrationTests(unittest.TestCase):
    """An established database gets the new table without losing its notes."""

    def test_v8_database_gains_note_revision_table(self):
        home = _scratch_home(self)
        path = os.path.join(home, "gbible.db")
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute("INSERT INTO meta VALUES('schema_version','8')")
        conn.execute("""CREATE TABLE note (
            id TEXT PRIMARY KEY, kind TEXT DEFAULT 'note', title TEXT,
            body TEXT, module_id TEXT, unit_key TEXT, ref_label TEXT,
            tags TEXT, meta TEXT, created_at REAL, updated_at REAL)""")
        conn.execute("INSERT INTO note(id,title,body) VALUES('old','Kept','text')")
        conn.commit()
        conn.close()

        from gbible import db, notes
        db.bump_generation()
        conn = db.connect()
        cols = {r["name"] for r in conn.execute(
            "PRAGMA table_info(note_revision)")}
        self.assertTrue({"id", "note_id", "title", "body", "kind", "ref",
                         "module_id", "saved_at", "snapshot"} <= cols)
        ver = conn.execute(
            "SELECT value FROM meta WHERE key='schema_version'").fetchone()[0]
        self.assertEqual(int(ver), db.SCHEMA_VERSION)
        self.assertEqual(notes.get("old")["title"], "Kept")


if __name__ == "__main__":
    unittest.main()
