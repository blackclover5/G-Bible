"""Regression tests for the seven additions to the study app."""

import os
import shutil
import tempfile
import unittest
from unittest import mock


class ScratchHome(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="gbible-new-")
        self.addCleanup(shutil.rmtree, self.home, True)
        old = os.environ.get("GBIBLE_HOME")
        os.environ["GBIBLE_HOME"] = self.home
        self.addCleanup(lambda: (os.environ.pop("GBIBLE_HOME", None)
                                 if old is None else os.environ.__setitem__("GBIBLE_HOME", old)))
        from gbible import db
        db.init()


class ReminderTests(ScratchHome):
    def test_due_reports_memorisation(self):
        from gbible import db, reminders, srs
        conn = db.connect()
        conn.execute(
            "INSERT OR REPLACE INTO srs_card(id,ref,module_id,unit_key,due,ease,"
            "interval_days,reps,lapses,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("c1", "Gen 1:1", "KJV", "Gen.1.1", "2000-01-01", 2.5, 0, 0, 0, 1))
        conn.commit()
        got = reminders.due()
        self.assertTrue(got["ok"])
        self.assertTrue(any(x["kind"] == "memorization" for x in got["items"]))


class OriginalWordTests(ScratchHome):
    def test_transliteration_index_finds_library_word(self):
        from gbible import db, original
        conn = db.connect()
        conn.execute(
            "INSERT INTO marker(module_id,kind,value,unit_key,pos,surface) "
            "VALUES('lex','lemma','ἀγάπη','1',1,'ἀγάπη')")
        conn.commit()
        got = original.suggest("agape")
        self.assertTrue(any(m["word"] == "ἀγάπη" for m in got["matches"]))

    def test_direct_script_input(self):
        from gbible import original
        got = original.suggest("λόγος")
        self.assertEqual(got["matches"][0]["word"], "λόγος")


class I18nTests(unittest.TestCase):
    def test_strings_fall_back_to_english(self):
        from gbible import i18n
        self.assertEqual(i18n.strings("en")["strings"], {})
        self.assertEqual(i18n.strings("es")["strings"]["Search"], "Buscar")
        self.assertEqual(i18n.strings("zz")["lang"], "en")
        self.assertIn("fr", i18n.LANGUAGES)


def library_get(mid):
    from gbible import db, library
    return library.get_installed(mid)


class RemoteAudioTests(ScratchHome):
    def test_entries_accept_both_shapes_and_reject_non_https(self):
        from gbible import audio_remote
        # URL validation is tested separately; here only the shape matters.
        with mock.patch.object(audio_remote, "public_https",
                               side_effect=lambda u: str(u).startswith("https://")):
            data = {"name": "Audio", "license": "Public domain",
                    "entries": [{"ref": "John 3:16", "url": "https://x/y.mp3",
                                 "transcript": "For God so loved the world."},
                                {"ref": "Bad", "url": "http://x/y.mp3"}]}
            got = audio_remote._entries(data)
            self.assertEqual(len(got), 1)
            self.assertEqual(got[0]["transcript"], "For God so loved the world.")
            flat = {"John 3:16": "https://x/y.mp3"}
            got = audio_remote._entries(flat)
            self.assertEqual(len(got), 1)
            self.assertEqual(got[0]["transcript"], "")

    def test_register_has_no_stale_names(self):
        from gbible import audio_remote
        with mock.patch.object(audio_remote, "public_https", return_value=True):
            r = audio_remote._register(
                [{"ref": "John 3:16", "url": "https://example.org/a.mp3",
                  "name": "Clip", "transcript": "A caption line."}],
                "Test audio", "Personal copy", "",
                "https://example.org/manifest.json")
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["manifest"], "https://example.org/manifest.json")
        import json
        from gbible import db
        row = db.connect().execute(
            "SELECT extra FROM unit WHERE module_id=? AND key=?",
            (r["id"], "John 3:16")).fetchone()
        self.assertEqual(json.loads(row["extra"])["transcript"], "A caption line.")
        from gbible import audio
        content = audio.read(r["id"])
        self.assertEqual(content.items[0].extra["transcript"], "A caption line.")

    def test_timed_cues_are_validated_and_stored(self):
        from gbible import audio_remote, audio
        raw = [{"time": "4.25", "text": "second line"},
               {"time": -1, "text": "rejected"},
               {"time": 0, "text": "first line"},
               {"time": 1, "text": ""}]
        cues = audio_remote.clean_transcript_cues(raw)
        self.assertEqual([c["time"] for c in cues], [0.0, 4.25])
        with mock.patch.object(audio_remote, "public_https", return_value=True):
            r = audio_remote._register(
                [{"ref": "John 3:16", "url": "https://example.org/a.mp3",
                  "name": "Clip", "transcript": "plain text",
                  "transcript_cues": cues}],
                "Timed audio", "Personal copy", "", "https://example.org/m.json")
        self.assertTrue(r["ok"], r)
        content = audio.read(r["id"])
        self.assertEqual([c["time"] for c in content.items[0].extra["transcript_cues"]],
                         [0.0, 4.25])

    def test_user_can_edit_a_transcript_through_the_route(self):
        from gbible import audio_remote, audio, db
        from gbible.server.routes.study import _audio_transcript_set
        with mock.patch.object(audio_remote, "public_https", return_value=True):
            r = audio_remote._register(
                [{"ref": "John 3:16", "url": "https://example.org/a.mp3",
                  "name": "Clip"}], "Editable audio", "Personal copy", "",
                "https://example.org/m.json")
        got = _audio_transcript_set(None, {
            "id": r["id"], "key": "John 3:16", "transcript": "my own words",
            "transcript_cues": [{"time": 2, "text": "at two seconds"}]})
        self.assertTrue(got["ok"], got)
        ex = db.connect().execute(
            "SELECT extra FROM unit WHERE module_id=? AND key=?",
            (r["id"], "John 3:16")).fetchone()
        import json
        stored = json.loads(ex["extra"])
        self.assertEqual(stored["transcript"], "my own words")
        self.assertTrue(stored["file"].startswith("https://"))
        self.assertEqual(audio.read(r["id"]).items[0].extra["transcript"],
                         "my own words")
        # A plain transcript without cue data is a normal case, not an error.
        plain = _audio_transcript_set(
            None, {"id": r["id"], "key": "John 3:16", "transcript": "plain"})
        self.assertTrue(plain["ok"], plain)
        self.assertEqual(plain["transcript_cues"], [])

        from pathlib import Path
        reader = (Path(__file__).resolve().parents[1] / "web" / "reader.js")
        src = reader.read_text(encoding="utf-8")
        self.assertIn("el('details', 'transcript')", src)
        self.assertIn("esc(ex.transcript)", src)
        self.assertNotIn("<br>' + ex.transcript", src)

    def test_remove_clears_store_items_without_sql_error(self):
        from gbible import audio_remote, db
        with mock.patch.object(audio_remote, "public_https", return_value=True):
            r = audio_remote._register(
                [{"ref": "John 3:16", "url": "https://example.org/a.mp3",
                  "name": "Clip"}], "Removable audio", "Personal copy", "",
                "https://example.org/m.json")
        db.connect().execute(
            "INSERT OR REPLACE INTO store_item(repo_id,item_id,title,type,module_id) "
            "VALUES('local',?,?,?,?)",
            (r["id"], "Clip", "Audio", r["id"]))
        db.connect().commit()
        got = audio_remote.remove(r["id"])
        self.assertTrue(got["ok"], got)
        self.assertEqual(db.connect().execute(
            "SELECT COUNT(*) FROM store_item WHERE module_id=?",
            (r["id"],)).fetchone()[0], 0)

    def test_registration_does_not_overwrite_a_similar_title(self):
        from gbible import audio_remote, db, audio
        with mock.patch.object(audio_remote, "public_https", return_value=True):
            first = audio_remote._register(
                [{"ref": "John 3:16", "url": "https://example.org/a.mp3",
                  "name": "Clip", "transcript": "keep me"}],
                "Same title", "Personal copy", "", "https://example.org/1.json")
            second = audio_remote._register(
                [{"ref": "John 3:16", "url": "https://example.org/b.mp3",
                  "name": "Clip"}],
                "Same title", "Personal copy", "", "https://example.org/2.json")
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(audio.read(first["id"]).items[0].extra["transcript"],
                         "keep me")
        self.assertIsNotNone(library_get(first["id"]))

    def test_local_remove_refuses_remote_or_other_modules(self):
        from gbible import audio, audio_remote
        with mock.patch.object(audio_remote, "public_https", return_value=True):
            r = audio_remote._register(
                [{"ref": "John 3:16", "url": "https://example.org/a.mp3",
                  "name": "Clip"}], "Guarded audio", "Personal copy", "",
                "https://example.org/m.json")
        got = audio.remove(r["id"])
        self.assertFalse(got["ok"], got)

    def test_cue_list_is_bounded_before_work(self):
        from gbible import audio_remote
        huge = [{"time": 1, "text": "x"}] * (audio_remote.MAX_TRANSCRIPT_CUES + 1)
        self.assertIsNone(audio_remote.clean_transcript_cues(huge))

    def test_manifest_errors_do_not_echo_exception_details(self):
        from gbible import audio_remote
        with mock.patch.object(audio_remote, "public_https", return_value=True), \
             mock.patch("urllib.request.build_opener",
                        side_effect=OSError("secret internal detail")):
            got = audio_remote.fetch_manifest("https://example.org/m.json")
        self.assertFalse(got["ok"])
        self.assertNotIn("secret", got["error"])

    def test_manifest_must_be_https(self):
        from gbible import audio_remote
        got = audio_remote.fetch_manifest("file:///etc/passwd")
        self.assertFalse(got["ok"])


class ThreeWayMergeTests(unittest.TestCase):
    def test_each_side_edits_a_different_field(self):
        from gbible import gbz
        base = {"name": "first", "count": 1, "nested": {"a": 1, "b": 2}}
        mine = {"name": "mine", "count": 1, "nested": {"a": 1, "b": 2}}
        theirs = {"name": "first", "count": 2, "nested": {"a": 1, "b": 2}}
        merged, conflict = gbz.merge_payload(base, mine, theirs)
        self.assertFalse(conflict)
        self.assertEqual(merged["name"], "mine")
        self.assertEqual(merged["count"], 2)

    def test_nested_fields_merge_too(self):
        from gbible import gbz
        base = {"nested": {"a": 1, "b": 2}}
        mine = {"nested": {"a": 9, "b": 2}}
        theirs = {"nested": {"a": 1, "b": 7}}
        merged, conflict = gbz.merge_payload(base, mine, theirs)
        self.assertFalse(conflict)
        self.assertEqual(merged["nested"], {"a": 9, "b": 7})

    def test_both_sides_edit_the_same_field_is_a_conflict(self):
        from gbible import gbz
        base = {"name": "first"}
        merged, conflict = gbz.merge_payload(
            base, {"name": "mine"}, {"name": "theirs"})
        self.assertTrue(conflict)
        self.assertEqual(merged["name"], "mine")


class SharedFolderTests(ScratchHome):
    def test_status_and_folder_validation(self):
        from gbible import collab
        self.assertFalse(collab.status()["enabled"])
        bad = collab.configure("relative/path")
        self.assertFalse(bad["ok"])
        got = collab.configure(self.home)
        self.assertTrue(got["enabled"])
        self.assertEqual(got["folder"], self.home)


if __name__ == "__main__":
    unittest.main()
