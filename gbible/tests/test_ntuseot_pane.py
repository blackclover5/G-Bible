"""NT Use of the Old Testament lives in the Workspace as a pane, like any
other study resource, rather than in its own full-screen view.

A pane can sit beside a Bible so a quotation and the passage that uses it are
on screen together.  The renderer is scoped by element class rather than a
single global id, so more than one such pane can be open at once.
"""

import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"


class NtuSeOtPaneTests(unittest.TestCase):
    def test_no_standalone_view(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="v-ntuseot"', html)
        self.assertIn('id="g-ntuseot"', html)
        self.assertIn('data-palette="Study tools"', html)

    def test_pane_is_wired_into_the_workspace(self):
        study = (WEB / "study.js").read_text(encoding="utf-8")
        app = (WEB / "app-core.js").read_text(encoding="utf-8")
        binds = (WEB / "tools-bind.js").read_text(encoding="utf-8")
        ws = (WEB / "workspace.js").read_text(encoding="utf-8")
        self.assertIn("async openNtuSeOtPane(", study)
        self.assertIn("ntuPane(tools, body, p)", study)
        self.assertIn("view: 'ntuseot'", ws)
        self.assertIn("if (p.view === 'ntuseot') { Study.ntuPane(tools, body, p); return; }", app)
        self.assertIn("if (p.view === 'ntuseot') return 'NT Use of OT';", app)
        self.assertIn("Study.openNtuSeOtPane()", binds)

    def test_no_orphaned_standalone_controls(self):
        src = "\n".join(p.read_text(encoding="utf-8")
                        for p in WEB.glob("*.js"))
        for stale in ("loadNtuSeOt", "Study.unlisted(", "Study.borrowed(",
                      "_ouWantRef", "_ouWantModule"):
            self.assertNotIn(stale, src)
        self.assertFalse(re.search(r"\$\(['\"]#ou-(?:nt|ot|vref|results|head)['\"]\)", src))

    def test_long_passages_are_verse_lines_and_collapsible(self):
        study = (WEB / "study.js").read_text(encoding="utf-8")
        self.assertIn("ntuPassage(verses, label, shared, total)", study)
        self.assertIn("ou-extra", study)
        self.assertIn("ou-more", study)
        self.assertIn("<mark>", study)


if __name__ == "__main__":
    unittest.main()
