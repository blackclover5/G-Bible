"""Static accessibility checks for the bundled web UI.

These are cheap contract tests: they catch a control losing its accessible
name, a live region being removed, or focus styling being turned off again.
They do not replace a screen-reader pass, but they stop the common regressions.
"""

import re
from pathlib import Path
import unittest

WEB = Path(__file__).resolve().parents[1] / "web"


class MarkupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (WEB / "index.html").read_text(encoding="utf-8")

    def test_main_landmark_and_skip_target(self):
        self.assertIn('<main id="main" tabindex="-1">', self.html)
        self.assertIn('href="#main"', self.html)

    def test_no_duplicate_ids(self):
        ids = re.findall(r'\bid="([^"]+)"', self.html)
        dupes = {i for i in ids if ids.count(i) > 1}
        self.assertEqual(dupes, set(), f"duplicate ids: {sorted(dupes)}")

    def test_no_duplicate_modal_announcement_or_dead_live_region(self):
        self.assertNotIn('id="modal-title" aria-live', self.html)
        self.assertNotIn('id="ws-status"', self.html)

    def test_tabs_declare_a_tabpanel(self):
        js = (WEB / "app-core.js").read_text(encoding="utf-8")
        self.assertIn("'aria-controls', 'pane-'", js)
        self.assertIn("setAttribute('role', 'tabpanel')", js)

    def test_named_form_controls(self):
        labelled = set(re.findall(r'<label[^>]*\bfor="([^"]+)"', self.html))
        nameless = []
        for tag in re.findall(r'<(?:input|select|textarea)\b[^>]*>', self.html):
            if "aria-label=" in tag or "aria-labelledby=" in tag:
                continue
            if re.search(r'type=["\']hidden', tag):
                continue
            idm = re.search(r'\bid="([^"]+)"', tag)
            if idm and idm.group(1) in labelled:
                continue
            nameless.append(tag[:90])
        self.assertEqual(nameless, [], f"controls without a name: {nameless}")

    def test_live_regions_on_status_nodes(self):
        for node in ("status", "search-hint", "mp-count",
                     "md-count", "ai-note"):
            match = re.search(r'<[^>]*\bid="' + node + r'"[^>]*>', self.html)
            self.assertIsNotNone(match, node)
            self.assertIn("aria-live", match.group(0), node)

    def test_dialog_is_labelled(self):
        self.assertIn('role="dialog"', self.html)
        self.assertIn('aria-modal="true"', self.html)
        self.assertIn('aria-labelledby="modal-title"', self.html)


class StyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (WEB / "style.css").read_text(encoding="utf-8")

    def test_focus_outline_is_not_suppressed(self):
        # The only outline suppression is the scoped pre-navigation focus
        # stop; every other control must keep a visible ring.
        suppressed = [line for line in self.css.splitlines()
                      if "outline" in line and "none" in line
                      and "kb-quiet-origin" not in line]
        self.assertEqual(suppressed, [])
        self.assertIn(":focus-visible", self.css)

    def test_on_accent_token_in_every_theme(self):
        self.assertEqual(self.css.count("--on-accent:"), 4)

    def test_muted_text_uses_readable_token(self):
        self.assertIn(".muted { color: var(--fg-2); }", self.css)


class ScriptTests(unittest.TestCase):
    def test_modal_traps_and_restores_focus(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("_modalTrigger", core)
        self.assertIn("_modalTrap", core)
        self.assertIn("_modalInert", core)
        self.assertIn("aria-live", core)          # toasts

    def test_generated_controls_get_names(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("function a11yNames", core)
        self.assertIn("function a11yWireFolds", core)

    def test_verse_and_pane_tabs_are_keyboard_reachable(self):
        reader = (WEB / "reader.js").read_text(encoding="utf-8")
        # One keyboard target per verse: the number is pointer-only, and
        # Ctrl/Cmd+Enter on the verse opens the reference popup.
        # A span with no tabindex is not even programmatically focusable.
        self.assertIn("'<span class=\"vnum\" data-k=\"'", reader)
        block = reader.split("'<span class=\"vnum\" data-k=\"'", 1)[1][:240]
        self.assertIn("</span>' + it.html", block)
        self.assertNotIn("</a>' + it.html", block)
        self.assertIn('aria-hidden="true"', reader)
        self.assertIn("e.key === 'Enter' && (e.ctrlKey || e.metaKey)", reader)
        self.assertIn("sp.tabIndex = 0", reader)
        core = (WEB / "app-core.js").read_text(encoding="utf-8")
        self.assertIn("setAttribute('role', 'tab')", core)
        self.assertIn("Add a pane", core)

    def test_search_hits_are_buttons(self):
        workspace = (WEB / "workspace.js").read_text(encoding="utf-8")
        self.assertIn("n.setAttribute('role', 'button')", workspace)
        self.assertIn("n.onkeydown", workspace)


class AppearanceContractTests(unittest.TestCase):
    def test_appearance_controls_are_labelled(self):
        js = (WEB / "appearance.js").read_text(encoding="utf-8")
        for control in ("app-theme", "app-body-font", "app-body-size",
                        "app-body-color", "app-head-font", "app-head-size",
                        "app-head-color"):
            self.assertIn('for="' + control + '"', js)

    def test_colour_pickers_guard_contrast(self):
        js = (WEB / "appearance.js").read_text(encoding="utf-8")
        for needle in ("_contrast(", "showContrast()", "app-contrast",
                       "aria-live=\"polite\"", "4.5:1", "confirm("):
            self.assertIn(needle, js)


class ThemeContrastTests(unittest.TestCase):
    """Every theme token used as text must clear WCAG AA on every surface.

    The browser axe pass runs in the default theme, so light/sepia contrast
    regressions used to slip through. This cheap check covers all four themes.
    """

    @classmethod
    def setUpClass(cls):
        css = (WEB / "style.css").read_text(encoding="utf-8")
        cls.themes = {}
        for name in ("dark", "light", "sepia", "contrast"):
            marker = ":root {" if name == "dark" else f'html[data-theme="{name}"] {{'
            block = css.split(marker, 1)[1].split("\n}\n", 1)[0]
            cls.themes[name] = dict(
                re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", block))

    @staticmethod
    def _luminance(hex_colour):
        channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        channels = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
                    for c in channels]
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    @classmethod
    def _ratio(cls, a, b):
        la, lb = cls._luminance(a), cls._luminance(b)
        return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

    def test_all_themes_meet_aa_on_all_surfaces(self):
        text_tokens = ("fg", "fg-1", "fg-2", "fg-3", "dim", "link",
                       "accent-2", "success", "warning", "error")
        surfaces = ("bg", "bg-1", "bg-2", "bg-3", "bg-4")
        for name, tokens in self.themes.items():
            for token in text_tokens:
                worst = min(self._ratio(tokens[token], tokens[s])
                            for s in surfaces)
                self.assertGreaterEqual(
                    worst, 4.5,
                    f"{name}: --{token} falls to {worst:.2f}:1")


if __name__ == "__main__":
    unittest.main()
