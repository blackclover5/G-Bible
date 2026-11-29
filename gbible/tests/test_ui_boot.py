"""Regressions that made the whole UI dead or its buttons unclickable."""

import re
from pathlib import Path
import unittest

WEB = Path(__file__).resolve().parents[1] / "web"


class BootTests(unittest.TestCase):
    def test_one_i18n_declaration(self):
        found = []
        for path in WEB.glob("*.js"):
            for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if re.match(r"(?:const|let|var)\s+I18n\s*=", line):
                    found.append((path.name, i))
        self.assertEqual(len(found), 1, f"duplicate I18n: {found}")

    def test_dialog_is_outside_the_inert_app_shell(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        modal = html.index('id="modal-bg"')
        app_close = html.index("\n</div>\n", html.index('<div id="app">'))
        self.assertGreater(modal, app_close,
                           "the dialog is inside #app and gets inerted by the focus trap")
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("_modalInert", core)

    def test_dialog_footer_stays_in_view(self):
        css = (WEB / "style.css").read_text(encoding="utf-8")
        self.assertIn("max-height: 88vh; display: flex; flex-direction: column;", css)
        self.assertIn("overflow-y: auto; min-height: 0; flex: 1;", css)
        self.assertIn("flex: 0 0 auto; background: var(--bg-2);", css)

    def test_study_layout_toast_is_not_worded_as_an_error(self):
        js = (WEB / "tools-bind.js").read_text(encoding="utf-8")
        self.assertIn("Study layout ready:", js)
        self.assertNotIn("toast('Layout: Bible", js)


if __name__ == "__main__":
    unittest.main()
