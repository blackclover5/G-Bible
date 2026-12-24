"""Full Study layout preset and a search pane beside the Bible."""

import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"


class FullStudyLayoutTests(unittest.TestCase):
    def test_full_study_quickstart_builds_five_linked_panes(self):
        import os
        import shutil
        import tempfile
        from unittest import mock
        from gbible import db, library, workspace
        home = tempfile.mkdtemp(prefix='gbible-fullstudy-')
        self.addCleanup(lambda: shutil.rmtree(home, True))
        with mock.patch.dict(os.environ, {'GBIBLE_HOME': home}):
            db.init()
            library.register(db.connect(), id='test-bible',
                             name='Test Bible', type='Bible', v11n='KJV',
                             installed_at=1)
            names = [q['name'] for q in workspace.quickstarts()]
            self.assertIn('Full Study', names)
            lay = workspace.build_quickstart('Full Study')
        panes = lay.get('panes') or []
        self.assertEqual(len(panes), 5)
        views = [p['view'] for p in panes]
        self.assertEqual(views.count('normal'), 1)
        self.assertEqual(views.count('guide'), 1)
        self.assertEqual(views.count('ntuseot'), 1)
        self.assertEqual(views.count('studytool'), 2)
        self.assertTrue(all(p['link_set'] == 'A' for p in panes))
        tools = [p['cursor'].get('tool') for p in panes if p['view'] == 'studytool']
        self.assertEqual(set(tools), {'infotool', 'notesverse'})
        self.assertTrue(all(p['cursor'].get('follow')
                            for p in panes if p['view'] != 'normal'))


class SearchPaneTests(unittest.TestCase):
    def test_search_can_live_beside_the_bible(self):
        study = (WEB / 'study.js').read_text(encoding='utf-8')
        binds = (WEB / 'tools-bind.js').read_text(encoding='utf-8')
        html = (WEB / 'index.html').read_text(encoding='utf-8')
        self.assertIn("search: 'Search beside the Bible'", study)
        self.assertIn('toolPane_search(tools, body, p)', study)
        self.assertIn("api('search'", study)
        self.assertIn('id="g-search-pane"', html)
        self.assertIn('id="s-in-pane"', html)
        self.assertIn("Study.openStudyToolPane('search'", binds)
        self.assertIn('Search in a pane:', study)


if __name__ == '__main__':
    unittest.main()
