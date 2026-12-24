"""Study panes follow the active verse, and a passage opens as a study split."""

import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"


def src(name):
    return (WEB / name).read_text(encoding="utf-8")


class StudyFollowTests(unittest.TestCase):
    def test_follow_mechanism_is_wired(self):
        study = src("study.js")
        self.assertIn("followControl(p)", study)
        self.assertIn("async followPanes(ref, sourceId)", study)
        self.assertIn("async syncPanesToVerse(ref, sourcePane)", study)
        self.assertIn("tools.appendChild(this.followControl(p))", study)
        self.assertIn("Study.followPanes(ref, p.id)", src("workspace.js"))
        self.assertIn("Study.followPanes(it.label, p.id)", src("reader.js"))
        self.assertIn("if (p.view === 'guide')", study)
        self.assertIn("Study.followControl(p)", src("app-core.js"))

    def test_one_click_study_split(self):
        study = src("study.js")
        self.assertIn("async openStudySplit(ref, moduleId)", study)
        self.assertIn("App.splitTile(first.tree, first.newId, 'column')", study)
        self.assertIn("{ ref, guide: 'passage' }", study)
        self.assertIn("'ntuseot'", study)
        self.assertIn("'infotool'", study)
        self.assertIn("'Study this passage in panes'", study)
        self.assertIn("'Sync panes to this verse'", study)

    def test_selection_card_opens_study_tools(self):
        card = src("tools-selcard.js")
        for btn in ("sc-info", "sc-insights", "sc-conc", "sc-wordstudy"):
            self.assertIn('id="' + btn + '"', card)
            self.assertIn("on('" + btn + "'", card)
        self.assertIn("Study.openStudyToolPane('infotool'", card)
        self.assertIn("Study.openStudyToolPane('insights'", card)
        self.assertIn("Study.openStudyToolPane('concordance'", card)
        self.assertIn("Reader.openWordStudyPane", card)

    def test_notes_pane_for_one_verse(self):
        study = src("study.js")
        binds = src("tools-bind.js")
        html = src("index.html")
        self.assertIn("notesverse: 'Notes on this verse'", study)
        self.assertIn("toolPane_notesverse(tools, body, p)", study)
        self.assertIn("api('notes/at'", study)
        self.assertIn("api('highlights'", study)
        self.assertIn('id="g-notes-pane"', html)
        self.assertIn("Study.openStudyToolPane('notesverse'", binds)


if __name__ == "__main__":
    unittest.main()
