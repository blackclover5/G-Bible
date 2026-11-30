"""The version must agree everywhere it is declared or displayed."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
VERSION = "1.0.4"


class VersionTests(unittest.TestCase):
    def test_authoritative_version(self):
        from gbible import __version__
        self.assertEqual(__version__, VERSION)

    def test_every_declaration_matches(self):
        for name in ("pyproject.toml", "flatpak/gbible-gtk.py",
                     "packaging/g-bible.spec", "docs/GETTING_STARTED.md",
                     "SECURITY.md", "RELEASE_NOTES.md",
                     "flatpak/io.github.blackclover5.G-Bible.metainfo.xml"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(VERSION, text, name)
            self.assertNotIn("1.0.3", text, name)


if __name__ == "__main__":
    unittest.main()
