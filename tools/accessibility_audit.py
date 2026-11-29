"""Repeatable accessibility pass over every main view, using axe-core.

Run this after any UI change, before committing:

    .venv/bin/python tools/accessibility_audit.py

It boots the real app against a tiny local fixture, walks the main views and
runs axe, checks the Chromium accessibility tree for unnamed controls, then
checks colour contrast in every theme. It exits non-zero on any violation. The browser Lighthouse pass should
stay at 1.00 for every view (Workspace reports 0.97 for an inline cross-reference
link, which axe correctly treats as an inline-text exception).
"""

from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.browser_smoke import (  # noqa: E402  (path set above)
    _free_port, _install_fixture, _wait_for_server,
)

AXE = Path(__file__).resolve().parent / "vendor" / "axe.min.js"
VIEWS = ["today", "workspace", "search", "guides", "library", "sync",
         "notes", "plans"]

# Known, justified exceptions.  A new entry here is a regression unless the
# matching documentation change lands in the same commit.
ALLOWED = {
    # Lighthouse/axe flag the small cross-reference link inside a verse as a
    # target-size issue.  Inline links in running text are exempt under WCAG
    # 2.5.8; the verse number and surrounding controls remain fully sized.
    "target-size": "Workspace inline cross-reference links (WCAG inline exception)",
}


def main() -> int:
    problems: list[str] = []
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="gbible-a11y-") as home:
        os.environ["GBIBLE_HOME"] = home
        _install_fixture()
        from gbible.server.app import serve

        port = _free_port()
        server = serve("127.0.0.1", port)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            _wait_for_server(port)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page()
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                response = page.goto(f"http://127.0.0.1:{port}/",
                                     wait_until="load")
                assert response and response.status == 200
                page.locator("#status").wait_for()
                page.get_by_role("button", name="Skip tour", exact=True).click()
                recommended = page.get_by_role(
                    "dialog", name="Install recommended modules?"
                )
                recommended.get_by_role("button", name="Skip", exact=True).click()
                page.locator("#modal-bg").wait_for(state="hidden")
                page.add_script_tag(path=str(AXE))
                # The Chromium accessibility tree is what a screen reader sees.
                # axe checks semantics; this checks that every interactive node
                # actually has an accessible name.
                cdp = page.context.new_cdp_session(page)
                cdp.send("Accessibility.enable")
                named_roles = {"button", "link", "combobox", "textbox",
                               "checkbox", "radio", "tab", "menuitem", "heading"}

                for view in VIEWS:
                    page.evaluate("v => App.show(v)", view)
                    page.locator(f"#v-{view}.on").wait_for(state="visible")
                    page.wait_for_timeout(250)
                    found = page.evaluate("""async () => {
                      const r = await axe.run(document, {runOnly: {type: 'tag',
                        values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa',
                                 'best-practice']}});
                      return r.violations.map(v => ({id: v.id, impact: v.impact,
                        help: v.help, nodes: v.nodes.map(n => ({
                          target: n.target, summary: n.failureSummary}))}));
                    }""")
                    ax = cdp.send("Accessibility.getFullAXTree")["nodes"]
                    unnamed = [n for n in ax if not n.get("ignored")
                               and n.get("role", {}).get("value") in named_roles
                               and not (n.get("name", {}).get("value") or "").strip()]
                    if unnamed:
                        line = (f"{view:10} screen reader: "
                                f"{len(unnamed)} unnamed control(s)")
                        print(line + "  <-- VIOLATION")
                        problems.append(line)
                        for n in unnamed[:5]:
                            problems.append("           " + n["role"]["value"])
                    structural = page.evaluate("""() => {
                      const bad = [];
                      document.querySelectorAll('[role="tab"][aria-controls]').forEach(tab => {
                        if (!document.getElementById(tab.getAttribute('aria-controls')))
                          bad.push('tab points to a missing tabpanel');
                      });
                      document.querySelectorAll('[role="tabpanel"]').forEach(panel => {
                        const lab = panel.getAttribute('aria-labelledby');
                        if (!lab || !document.getElementById(lab))
                          bad.push('tabpanel without a labelling tab');
                      });
                      document.querySelectorAll('[aria-hidden="true"]').forEach(node => {
                        const focusable = node.tabIndex >= 0
                          || /^(A|BUTTON|INPUT|SELECT|TEXTAREA)$/.test(node.tagName)
                             && !node.hasAttribute('tabindex');
                        if (focusable) bad.push('aria-hidden focusable control');
                      });
                      if (document.querySelectorAll('th:not([scope])').length)
                        bad.push('table header without scope');
                      return [...new Set(bad)];
                    }""")
                    for issue in structural:
                        line = f"{view:10} screen reader: {issue}"
                        print(line + "  <-- VIOLATION")
                        problems.append(line)
                    if not found:
                        print(f"{view:10} axe clean")
                        continue
                    for v in found:
                        note = ALLOWED.get(v["id"])
                        line = (f"{view:10} {v['impact']:8} {v['id']}: "
                                f"{v['help']} ({len(v['nodes'])} node(s))")
                        print(line + ("  [allowed: " + note + "]"
                                      if note else "  <-- VIOLATION"))
                        if not note:
                            problems.append(line)
                            for n in v["nodes"][:3]:
                                problems.append(f"           {n['target']}")
                # The full pass above runs in the default theme. Colours are
                # theme-specific, so run the contrast rule in every theme too.
                # Appearance.init() may leave dark-palette overrides inline;
                # remove them so the theme tokens under test actually apply.
                theme_problems = 0
                for theme in ("light", "sepia", "contrast"):
                    page.evaluate("""name => {
                      document.documentElement.dataset.theme = name;
                      document.documentElement.style.removeProperty('--fg');
                      document.documentElement.style.removeProperty('--accent-2');
                    }""", theme)
                    # Buttons transition `color` over 150ms; axe must not
                    # measure a half-finished palette change.
                    page.wait_for_timeout(300)
                    for view in VIEWS:
                        page.evaluate("v => App.show(v)", view)
                        page.locator(f"#v-{view}.on").wait_for(state="visible")
                        found = page.evaluate("""async () => {
                          const r = await axe.run(document, {runOnly: {
                            type: 'rule', values: ['color-contrast']}});
                          return r.violations.map(v => ({id: v.id, impact: v.impact,
                            help: v.help, nodes: v.nodes.map(n => ({target: n.target,
                              summary: n.failureSummary}))}));
                        }""")
                        for v in found:
                            line = (f"{theme}/{view} {v['id']}: {v['help']} "
                                    f"({len(v['nodes'])} node(s))")
                            print(line + "  <-- VIOLATION")
                            problems.append(line)
                            theme_problems += 1
                            for node in v["nodes"][:3]:
                                problems.append(f"           {node['target']}")
                                problems.append("             " + ' | '.join((node['summary'] or '').splitlines()))
                print(f"contrast: {'clean' if not theme_problems else str(theme_problems) + ' violation(s)'} across all themes")
                if errors:
                    problems.append("browser errors: " + "; ".join(errors))
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    if problems:
        print("\nAccessibility pass FAILED:")
        for p in problems:
            print("  " + p)
        return 1
    print("\nAccessibility pass clean across all views.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
