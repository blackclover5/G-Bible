"""Study tools are Workspace panes, not separate screens or modals.

A reader can put a Bible, a concordance, an information tool and NT Use of OT
side by side in one layout and read them together.
"""

import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"


def src():
    return "\n".join(p.read_text(encoding="utf-8") for p in WEB.glob("*.js"))


class StudyToolPaneTests(unittest.TestCase):
    def test_no_standalone_tool_views_remain(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="v-concordance"', html)
        self.assertNotIn('id="v-ntuseot"', html)
        s = src()
        for stale in ("loadConcordance", "openChapterConcordance",
                      "openReferenceScanner", "openSenseSearch",
                      "$('#cg-mod')", "$('#cg-ref')", "$('#cg-word')",
                      "$('#ou-nt')"):
            self.assertNotIn(stale, s)

    def test_all_six_tools_have_pane_renderers(self):
        study = (WEB / "study.js").read_text(encoding="utf-8")
        for tool in ("concordance", "infotool", "insights",
                     "refscan", "sensesearch", "popularquotes"):
            self.assertIn(tool + ":", study)
            self.assertIn("toolPane_" + tool + "(tools, body, p)", study)

    def test_workspace_wires_studytool_and_ntuseot_views(self):
        app = (WEB / "app-core.js").read_text(encoding="utf-8")
        ws = (WEB / "workspace.js").read_text(encoding="utf-8")
        self.assertIn("if (p.view === 'studytool') { Study.toolPane(tools, body, p); return; }", app)
        self.assertIn("if (p.view === 'ntuseot') { Study.ntuPane(tools, body, p); return; }", app)
        self.assertIn("studyPaneChoices()", ws)
        self.assertIn("async openStudyPane(tile, view, cursor)", ws)
        self.assertIn("data-pane=", ws)
        self.assertIn("this.openStudyPane(tile, c.view, c.cursor || {})", ws)

    def test_menu_entries_open_panes(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        binds = (WEB / "tools-bind.js").read_text(encoding="utf-8")
        for btn in ("g-ntuseot", "g-concordance", "tc-info-tool", "tc-insights",
                    "g-refscan", "g-sensesearch", "tc-popular-quotes",
                    "g-guide-pane", "g-wordstudy-pane", "g-factbook-pane", "g-ai-pane"):
            self.assertIn('id="' + btn + '"', html)
        for tool in ("concordance", "infotool", "insights",
                     "refscan", "sensesearch", "popularquotes"):
            self.assertIn("Study.openStudyToolPane('" + tool + "'", binds)
        for view in ("'guide'", "'wordstudy'", "'factbook'", "'ai'"):
            self.assertIn("Workspace.openStudyPane(null, " + view, binds)

    def test_long_passages_are_verse_lines_and_collapsible(self):
        study = (WEB / "study.js").read_text(encoding="utf-8")
        self.assertIn("ntuPassage(verses, label, shared, total)", study)
        self.assertIn("ou-extra", study)
        self.assertIn("ou-more", study)
        self.assertIn("<mark>", study)


if __name__ == "__main__":
    unittest.main()
