"""Verse cues in audio files: captions name a verse and then quote it."""

import tempfile
import unittest
from pathlib import Path

from gbible import audio


class CueRefTests(unittest.TestCase):
    def test_bare_reference(self):
        self.assertEqual(audio._cue_ref("John 3:16"), "John.3.16")

    def test_reference_followed_by_the_verse_text(self):
        # A caption is usually "John 3:16 For God so loved...".  Requiring the
        # whole line to be a reference silently dropped these cues.
        self.assertEqual(
            audio._cue_ref("John 3:16 For God so loved the world"),
            "John.3.16")
        self.assertEqual(
            audio._cue_ref("Genesis 1:1 In the beginning"), "Gen.1.1")

    def test_text_without_a_reference_is_not_guessed(self):
        self.assertEqual(audio._cue_ref("For God so loved the world"), "")


class CueFileTests(unittest.TestCase):
    def test_vtt_blocks_with_reference_and_text(self):
        vtt = ("WEBVTT\n\n"
               "00:00:01.000 --> 00:00:04.000\n"
               "John 3:16 For God so loved the world\n\n"
               "00:00:05.000 --> 00:00:08.000\n"
               "John 3:17 For God sent not his Son\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "john3.vtt"
            path.write_text(vtt, encoding="utf-8")
            got = audio.parse_cues(str(path))
        self.assertEqual(got["format"], "vtt")
        self.assertEqual(got["cues"], {
            "John.3.16": [1.0, 4.0], "John.3.17": [5.0, 8.0]})
        self.assertEqual(got["skipped"], 0)


if __name__ == "__main__":
    unittest.main()
