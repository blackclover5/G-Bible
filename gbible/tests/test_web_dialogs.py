"""Destructive and naming actions use in-app dialogs, not native ones.

Embedded WebKit views (the Flatpak shell) cannot be relied on for window.prompt
and window.confirm: a native call that never opens leaves the button looking
dead.  core.js now provides Promise-based replacements, and every call site
must use them.
"""

import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"


def _without_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


class WebDialogTests(unittest.TestCase):
    def test_helpers_are_defined(self):
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("function askYes(", core)
        self.assertIn("function askText(", core)
        self.assertIn("_modalCleanup = () => done(false)", core)
        self.assertIn("_modalCleanup = () => done(null)", core)

    def test_no_native_dialog_calls_remain(self):
        for path in sorted(WEB.glob("*.js")):
            js = _without_comments(path.read_text(encoding="utf-8"))
            self.assertFalse(re.search(r"\b(?:prompt|confirm)\s*\(", js),
                             f"native dialog still called in {path.name}")

    def test_helper_content_is_escaped(self):
        # Text from notes, module titles and reader-selected quotes reaches
        # these dialogs; it must go through the same esc() as every other
        # innerHTML sink in the front end.
        core = (WEB / "core.js").read_text(encoding="utf-8")
        self.assertIn("text.split('\\n').map(esc).join('<br>')", core)
        self.assertIn("+ esc(text)", core)
        self.assertIn("+ esc(value == null ? '' : String(value))", core)

    def test_async_modal_buttons_that_open_a_dialog_stay_open(self):
        # modal() calls b.fn() and then closeModal() without awaiting a
        # returned Promise.  An async button whose body awaits askYes/askText
        # therefore closes the confirmation before the reader sees it unless
        # it declares close: false.
        for path in sorted(WEB.glob("*.js")):
            js = _without_comments(path.read_text(encoding="utf-8"))
            for m in re.finditer(r"fn:\s*async\s*\(", js):
                tail = js[m.end():m.end() + 3000]
                next_button = tail.find("{ label:")
                if next_button >= 0:
                    tail = tail[:next_button]
                if not re.search(r"await ask(?:Yes|Text)\(", tail):
                    continue
                start = js.rfind("{ label:", 0, m.start())
                obj = js[start:m.end()] if start >= 0 else ""
                self.assertIn("close: false", obj,
                              f"{path.name}: async dialog button closes early")

    def test_web_consent_always_settles(self):
        # A failed consent POST used to leave ask() pending forever after the
        # dialog closed, so the assistant neither answered nor said why.
        js = _without_comments((WEB / "webresearch.js").read_text(encoding="utf-8"))
        self.assertIn("webresearch/consent", js)
        self.assertIn(".catch(() => resolve(false))", js)

    def test_streaming_request_carries_web_approval(self):
        # Without this the server cannot add its "no page qualified, do not
        # imply websites were used" instruction to the prompt.
        js = _without_comments((WEB / "ai.js").read_text(encoding="utf-8"))
        self.assertIn("web_approved: !!req.web_approved", js)

    def test_call_sites_use_the_helpers(self):
        used = set()
        for path in sorted(WEB.glob("*.js")):
            js = _without_comments(path.read_text(encoding="utf-8"))
            if re.search(r"\bawait ask(?:Yes|Text)\(", js):
                used.add(path.name)
        # A regression that removed every call site would pass the previous
        # test trivially; require the helpers to actually be in use.
        self.assertGreaterEqual(len(used), 15, sorted(used))


if __name__ == "__main__":
    unittest.main()
