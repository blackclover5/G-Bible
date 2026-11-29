"""Regressions for passage back/forward history and recent references.

The UI code is plain browser JavaScript, so these tests check the source for
the wiring and run the two dependency-free helpers under Node when it is
available.  Nothing here touches study data or the server.
"""

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
WORKSPACE_JS = (WEB / "workspace.js").read_text(encoding="utf-8")
BIND_JS = (WEB / "tools-bind.js").read_text(encoding="utf-8")
CORE_JS = (WEB / "core.js").read_text(encoding="utf-8")

NODE = shutil.which("node")


class NavHistorySourceTests(unittest.TestCase):
    def test_stack_records_ref_and_module_from_navigation_helpers(self):
        self.assertIn("const NavHistory = {", WORKSPACE_JS)
        self.assertIn("navStackPush(this.stack, this.index,",
                      WORKSPACE_JS)
        self.assertIn("{ ref: r, module_id: mid }", WORKSPACE_JS)
        # The three routes that actually move a reader: ref box/steps, verse
        # and search hits, and results that need a brand new pane.
        for hook in ("Reader.reload = async function",
                     "Reader.focusRef = async function",
                     "Workspace.openModule = async function"):
            self.assertIn(hook, WORKSPACE_JS, hook)
        self.assertIn("NavHistory.note(ref, m.id)", WORKSPACE_JS)
        self.assertIn("NavHistory.note(cursor && cursor.ref, moduleId)",
                      WORKSPACE_JS)

    def test_recent_refs_are_device_local_and_capped(self):
        self.assertIn("key: 'gbible:recent-refs'", WORKSPACE_JS)
        self.assertIn("recentLimit: 20", WORKSPACE_JS)
        self.assertIn("localStorage.getItem(this.key)", WORKSPACE_JS)
        self.assertIn("localStorage.setItem(this.key,", WORKSPACE_JS)
        # A re-render of the same passage must not add a second history entry.
        self.assertIn("if (!next.added) return;", WORKSPACE_JS)
        # History-driven opens must not rewrite the stack they came from.
        self.assertIn("if (this.depth) return;", WORKSPACE_JS)

    def test_nav_history_open_reuses_pane_and_restores_module(self):
        self.assertIn("async open(entry)", WORKSPACE_JS)
        self.assertIn("x.module_id === m.id && x.is_focus", WORKSPACE_JS)
        self.assertIn("Workspace.openModule(m.id, { ref: entry.ref",
                      WORKSPACE_JS)

    def test_alt_arrows_are_wired_without_clobbering_other_keys(self):
        self.assertIn("e.altKey && !e.ctrlKey && !e.metaKey", BIND_JS)
        self.assertIn("e.key === 'ArrowLeft'", BIND_JS)
        self.assertIn("e.key === 'ArrowRight'", BIND_JS)
        self.assertIn("NavHistory.step(e.key === 'ArrowLeft' ? -1 : 1)",
                      BIND_JS)
        for shortcut in ("e.key === 'k' || e.key === 'K'",
                         "e.key === 'f' || e.key === 'F'",
                         "e.key === 'Escape'", "e.key === '?'"):
            self.assertIn(shortcut, BIND_JS, shortcut)

    def test_palette_has_recent_group_and_go_to_reference(self):
        self.assertIn("label: 'Go to reference…'", BIND_JS)
        self.assertIn("api('reference', { ref: text })", BIND_JS)
        self.assertIn("NavHistory.open({ ref: r.ref || text, module_id: '' })",
                      BIND_JS)
        self.assertIn("group: 'Recent references'", BIND_JS)
        self.assertIn("NavHistory.recent().forEach(row =>", BIND_JS)
        self.assertIn("NavHistory.open({ ref: row.ref, module_id: row.module_id })",
                      BIND_JS)
        # Existing palette filter/keyboard behaviour must still be present.
        self.assertIn("$('#cmd-q').oninput = paint;", BIND_JS)
        self.assertIn("e.key === 'ArrowDown'", BIND_JS)
        self.assertIn("e.key === 'Enter'", BIND_JS)

    def test_shortcuts_modal_documents_both_arrows(self):
        self.assertIn("<kbd>Alt</kbd>+<kbd>←</kbd>", CORE_JS)
        self.assertIn("Back to the previous passage", CORE_JS)
        self.assertIn("<kbd>Alt</kbd>+<kbd>→</kbd>", CORE_JS)
        self.assertIn("Forward to the next passage", CORE_JS)
        self.assertIn("Alt+Left / Alt+Right", CORE_JS)


@unittest.skipUnless(NODE, "Node.js is needed to execute the pure JS helpers")
class NavHistoryHelperTests(unittest.TestCase):
    @staticmethod
    def call(name, *args):
        match = re.search(
            r"^function " + re.escape(name) + r"\([^)]*\) \{[\s\S]*?^\}",
            WORKSPACE_JS, re.MULTILINE)
        assert match, name
        script = (
            "const src = " + json.dumps(match.group(0)) + ";\n"
            "const fn = new Function('return (' + src + ')')();\n"
            "const args = JSON.parse(process.argv[1]);\n"
            "process.stdout.write(JSON.stringify(fn(...args)));\n"
        )
        proc = subprocess.run(
            [NODE, "-e", script, json.dumps(list(args))],
            capture_output=True, text=True, check=True)
        return json.loads(proc.stdout)

    def test_stack_dedupes_rerenders(self):
        first = self.call("navStackPush", [], -1,
                          {"ref": "John 1:1", "module_id": "kjv"}, 100)
        self.assertTrue(first["added"])
        self.assertEqual(first["index"], 0)
        again = self.call("navStackPush", first["stack"], first["index"],
                          {"ref": "John 1:1", "module_id": "kjv"}, 100)
        self.assertFalse(again["added"])
        self.assertEqual(again["stack"], first["stack"])
        self.assertEqual(again["index"], 0)

    def test_stack_drops_forward_entries_on_new_navigation(self):
        stack = [{"ref": a, "module_id": "kjv"} for a in ("A", "B", "C")]
        out = self.call("navStackPush", stack, 0,
                        {"ref": "D", "module_id": "kjv"}, 100)
        self.assertTrue(out["added"])
        self.assertEqual([e["ref"] for e in out["stack"]], ["A", "D"])
        self.assertEqual(out["index"], 1)

    def test_stack_is_capped(self):
        stack, index = [], -1
        for n in range(5):
            out = self.call("navStackPush", stack, index,
                            {"ref": "John " + str(n + 1), "module_id": "kjv"}, 3)
            stack, index = out["stack"], out["index"]
        self.assertEqual(len(stack), 3)
        self.assertEqual(index, 2)
        self.assertEqual(stack[-1]["ref"], "John 5")

    def test_recent_refs_are_newest_first_deduped_and_capped(self):
        rows = [
            {"ref": "Genesis 1:1", "module_id": "kjv", "at": 1},
            {"ref": "John 1:1", "module_id": "kjv", "at": 2},
            {"ref": "John 1:1", "module_id": "esv", "at": 3},
            {"ref": "Psalm 1", "module_id": "kjv", "at": 4},
        ]
        out = self.call("recentRefsPush", rows, "John 1:1", "kjv", 9, 3)
        self.assertEqual([(r["ref"], r["module_id"]) for r in out], [
            ("John 1:1", "kjv"),
            ("Genesis 1:1", "kjv"),
            ("John 1:1", "esv"),
        ])
        self.assertEqual(out[0]["at"], 9)
        self.assertEqual(len(out), 3)

    def test_recent_refs_ignore_blank_entries(self):
        self.assertEqual(self.call("recentRefsPush", None, "  ", "kjv", 9, 20), [])
        self.assertEqual(self.call("recentRefsPush", None, "John 3:16", "", 9, 20), [])


if __name__ == "__main__":
    unittest.main()
