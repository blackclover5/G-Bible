"""Menu organisation: every entry visibly says what it does, and nothing is
orphaned or duplicated between the top tabs and the dropdowns."""

import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"


class MenuOrganisationTests(unittest.TestCase):
    def setUp(self):
        self.html = (WEB / "index.html").read_text(encoding="utf-8")
        self.binds = (WEB / "tools-bind.js").read_text(encoding="utf-8")

    def test_study_tools_menu_is_honest_about_panes(self):
        tools = re.search(r'id="menu-tools"(.*?)\n      </div>',
                          self.html, re.S).group(1)
        labels = re.findall(r'class="menu-group-label">([^<]+)<', tools)
        self.assertEqual(labels,
                         ['Study panes — beside your Bible', 'Display'])
        self.assertNotIn('class="btn tiny"', tools)
        # Every main item in that menu opens a pane (Visual filters is the
        # only dialog, under Display).
        pane_items = re.findall(r'<button id="([^"]+)"', tools)
        self.assertIn('g-ntuseot', pane_items)
        self.assertIn('g-concordance', pane_items)
        self.assertIn('g-search-pane', pane_items)
        self.assertIn('vf-visual-filters', pane_items)

    def test_menu_buttons_are_wired_or_navigate(self):
        nav = re.search(r'<nav class="tabs" id="nav".*?</nav>',
                        self.html, re.S).group(0)
        for bid in re.findall(r'<button[^>]*\bid="([^"]+)"', nav):
            self.assertTrue(
                re.search(r"['\"]#" + re.escape(bid) + r"['\"]", self.binds)
                or re.search(r'\b' + re.escape(bid) + r'\b',
                             "\n".join(p.read_text(encoding="utf-8")
                                       for p in WEB.glob("*.js"))),
                "unwired menu button: " + bid)

    def test_no_duplicate_labels_between_tabs_and_menu(self):
        nav = re.search(r'<nav class="tabs" id="nav".*?</nav>',
                        self.html, re.S).group(0)
        tabs = nav.split('<div class="nav-menu">')[0]
        top = re.findall(r'<button data-view="[^"]+"[^>]*>([^<]+)</button>', tabs)
        menu = re.findall(
            r'<button(?![^>]*data-view)[^>]*>([^<]+)</button>', nav)
        self.assertFalse(set(top) & set(menu),
                         "duplicate labels: " + str(set(top) & set(menu)))


if __name__ == "__main__":
    unittest.main()
