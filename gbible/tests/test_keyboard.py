"""Keyboard-first navigation contract: arrows only, highlight clears on release."""

from pathlib import Path
import unittest

WEB = Path(__file__).resolve().parents[1] / "web"


class KeyboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = (WEB / "keys.js").read_text(encoding="utf-8")
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")
        cls.css = (WEB / "style.css").read_text(encoding="utf-8")

    def test_loaded_after_helpers(self):
        self.assertIn("keys.js", self.html)
        self.assertLess(self.html.index("a11y.js"), self.html.index("keys.js"))
        self.assertLess(self.html.index("keys.js"), self.html.index("tools-boot.js"))

    def test_no_letter_or_number_badges(self):
        self.assertNotIn("letters:", self.src)
        self.assertNotIn("kb-key", self.src + self.css)
        self.assertNotIn("A–I", (WEB / "core.js").read_text(encoding="utf-8"))

    def test_ctrl_arrows_move_focus(self):
        self.assertIn("Arrow(Up|Down|Left|Right)", self.src)
        self.assertIn("this.move(e.key)", self.src)
        for direction in ("ArrowRight", "ArrowLeft", "ArrowDown"):
            self.assertIn(direction, self.src)

    def test_selection_is_not_typing_focus(self):
        self.assertIn("selected: null", self.src)
        self.assertIn("_editable(n)) n.focus", self.src)
        self.assertIn("this.move(e.key)", self.src)
        self.assertNotIn("best.focus({ preventScroll: true })", self.src)
        self.assertIn("activate()", self.src)
        self.assertIn("n.focus({ preventScroll: true })", self.src)

    def test_highlight_clears_on_ctrl_release(self):
        self.assertIn("_clearHighlight()", self.src)
        self.assertIn("quietClass: 'kb-quiet-origin'", self.src)
        self.assertIn("_quietOrigin(this.origin)", self.src)
        self.assertIn(".kb-quiet-origin:focus-visible { outline: none !important; }",
                      self.css)
        self.assertNotIn("body.kb-quiet :focus", self.css)
        keyup = self.src.index("onKeyUp(e)")
        release = self.src.index("e.key !== 'Control'", keyup)
        clear = self.src.index("_clearHighlight()", release)
        self.assertLess(clear, release + 500)

    def test_editing_is_never_stolen(self):
        self.assertIn("if (this._editable(document.activeElement)) return;", self.src)
        self.assertIn("isContentEditable", self.src)

    def test_ctrl_alt_is_the_real_right_click_menu(self):
        self.assertIn("e.altKey && e.ctrlKey", self.src)
        self.assertIn("new MouseEvent('contextmenu'", self.src)
        self.assertIn("Study.menu(x, y", self.src)  # fallback for plain areas

    def test_context_menu_uses_arrows(self):
        study = (WEB / "study.js").read_text(encoding="utf-8")
        self.assertIn("e.key === 'ArrowDown' || e.key === 'ArrowUp'", study)


if __name__ == "__main__":
    unittest.main()
