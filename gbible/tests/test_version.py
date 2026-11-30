"""The version must agree everywhere it is declared or displayed."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
VERSION = "1.0.5"


class VersionTests(unittest.TestCase):
    def test_authoritative_version(self):
        from gbible import __version__
        self.assertEqual(__version__, VERSION)

    def test_every_declaration_matches(self):
        for name in ("pyproject.toml", "README.md",
                     "docs/GETTING_STARTED.md", "SECURITY.md",
                     "RELEASE_NOTES.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn(VERSION, text, name)
            self.assertNotIn("1.0.3", text, name)

    def test_flatpak_files_follow_the_version(self):
        gtk = (ROOT / "flatpak" / "gbible-gtk.py").read_text(encoding="utf-8")
        self.assertIn("version=__version__", gtk)
        self.assertNotIn('version="1.0.3"', gtk)
        meta = (ROOT / "flatpak" /
                "io.github.blackclover5.G-Bible.metainfo.xml").read_text(
                    encoding="utf-8")
        first = meta.split("<release", 1)[1].split("/>", 1)[0]
        self.assertIn(f'version="{VERSION}"', first)


if __name__ == "__main__":
    unittest.main()
