"""Browser smoke test: startup, search, passage, and keyboard-first navigation."""

from __future__ import annotations

import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_server(port: int) -> None:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                return
        except OSError:
            time.sleep(0.05)
    raise RuntimeError("local server did not start")


def _install_fixture() -> None:
    from gbible import db, workspace

    conn = db.init()
    conn.execute(
        "INSERT INTO module(id,name,type,lang,lang_name,installed_at,chapters,"
        "verses,index_types) VALUES(?,?,?,?,?,?,?,?,?)",
        ("browser-smoke-bible", "Browser Smoke Bible", "Bible", "eng",
         "English", 1, 1, 1, '["bibleVerse"]'),
    )
    conn.execute(
        "INSERT INTO unit(module_id,key,ord,book,chapter,verse,ref_label,text) "
        "VALUES(?,?,?,?,?,?,?,?)",
        ("browser-smoke-bible", "Gen.1.1", 1, "Gen", 1, 1, "Gen 1:1",
         "Browserfixture creation passage."),
    )
    conn.execute(
        "INSERT INTO unit_fts(module_id,unit_key,title,text) VALUES(?,?,?,?)",
        ("browser-smoke-bible", "Gen.1.1", "Gen 1:1",
         "Browserfixture creation passage."),
    )
    conn.commit()
    workspace.bootstrap()


def main() -> int:
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="gbible-browser-") as home:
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
                response = page.goto(f"http://127.0.0.1:{port}/", wait_until="load")
                assert response and response.status == 200
                page.locator("#status").wait_for()
                page.locator("#status").get_by_text(
                    "1 module", exact=False
                ).wait_for()
                page.get_by_role("button", name="Skip tour", exact=True).click()
                recommended = page.get_by_role(
                    "dialog", name="Install recommended modules?"
                )
                recommended.wait_for()
                recommended.get_by_role(
                    "button", name="Skip", exact=True
                ).click()
                page.locator("#modal-bg").wait_for(state="hidden")

                page.locator('#nav button[data-view="search"]').click()
                page.locator("#sq").fill("browserfixture")
                page.locator("#s-go").click()
                hit = page.locator("#search-results .hit")
                hit.wait_for()
                assert "Gen 1:1" in hit.inner_text()

                hit.click()
                passage = page.locator("#v-workspace.on .verse").filter(
                    has_text="Browserfixture creation passage."
                )
                try:
                    passage.wait_for(timeout=5000)
                except Exception:
                    state = page.evaluate("""async () => ({
                      workspace: await api('workspace'),
                      modules: (await api('library')).modules,
                      body: document.querySelector('#v-workspace').innerText
                    })""")
                    raise AssertionError(
                        f"passage did not open; browser errors={errors}; state={state}"
                    )
                # ---- keyboard-first navigation (the Ctrl-held selector) ----
                # Ctrl+Arrow moves a visual selector, never the typing focus.
                page.locator('#nav button[data-view="today"]').focus()
                page.keyboard.down("Control")
                page.keyboard.press("ArrowRight")
                moved = page.evaluate("""() => ({
                    held: Keyboard.held,
                    highlights: document.querySelectorAll('.kb-nav-focus').length,
                    selected: !!Keyboard.selected,
                    focusIsSeparate: document.activeElement !== Keyboard.selected,
                })""")
                assert moved == {"held": True, "highlights": 1, "selected": True,
                                 "focusIsSeparate": True}, moved
                page.keyboard.up("Control")
                released = page.evaluate("""() => ({
                    held: Keyboard.held,
                    highlights: document.querySelectorAll('.kb-nav-focus').length,
                    quiet: document.querySelectorAll('.kb-quiet-origin').length,
                })""")
                assert released == {"held": False, "highlights": 0, "quiet": 1}, released
                page.keyboard.press("Shift")  # any key restores normal focus rings
                assert page.evaluate(
                    "document.querySelectorAll('.kb-quiet-origin').length") == 0

                # Selecting a text box must not make it typable until Ctrl+Enter.
                page.locator('#nav button[data-view="search"]').click()
                box = page.locator("#sq")
                box.fill("marker")
                box.focus()
                page.keyboard.down("Control")
                selected = page.evaluate("""() => ({
                    blurred: document.activeElement !== document.querySelector('#sq'),
                    selected: Keyboard.selected === document.querySelector('#sq'),
                })""")
                assert selected == {"blurred": True, "selected": True}, selected
                page.keyboard.press("x")          # Ctrl+X must not cut the blurred field
                assert box.input_value() == "marker"
                page.keyboard.press("Enter")      # Ctrl+Enter activates the selection
                assert page.evaluate(
                    "document.activeElement === document.querySelector('#sq')")
                page.keyboard.up("Control")
                page.keyboard.type("!")
                assert box.input_value() == "marker!"

                # Ctrl+Alt is the real right-click menu.
                page.locator('#nav button[data-view="today"]').click()
                page.keyboard.press("Control+Alt")
                menu = page.locator("#ctxmenu")
                menu.wait_for(state="visible")
                assert "Keyboard shortcuts" in menu.inner_text()
                menu.get_by_role(
                    "button", name="Search your library"
                ).focus()
                page.keyboard.press("Enter")
                page.locator("#v-search.on").wait_for(state="visible")
                menu.wait_for(state="hidden")

                # Arrows navigate a verse menu even while Ctrl+Alt stay held.
                page.locator('#nav button[data-view="workspace"]').click()
                verse = page.locator('#v-workspace.on .verse').filter(
                    has_text="Browserfixture creation passage."
                ).first
                verse.wait_for()
                verse.focus()
                page.keyboard.press("Control+Alt")
                menu = page.locator("#ctxmenu")
                menu.wait_for(state="visible")
                assert "Cross-references" in menu.inner_text(), menu.inner_text()
                first = page.evaluate(
                    "document.activeElement && document.activeElement.textContent.trim()")
                page.keyboard.down("Control")
                page.keyboard.down("Alt")
                page.keyboard.press("ArrowDown")
                page.keyboard.up("Alt")
                page.keyboard.up("Control")
                second = page.evaluate(
                    "document.activeElement && document.activeElement.textContent.trim()")
                assert second != first, (first, second)
                page.keyboard.press("Escape")
                menu.wait_for(state="hidden")

                # Both audio sources sit behind one doorway, and neither
                # dialog offers the removed Commons catalogue any more.
                page.evaluate("AudioSources.open()")
                page.locator("#as-stream").wait_for(state="visible")
                assert page.locator("#as-local").is_visible()
                page.locator("#as-stream").click()
                page.locator("#sa-manifest").wait_for(state="visible")
                assert page.locator("#sa-catalogue-q").count() == 0
                page.get_by_role("button", name="All audio sources").click()
                page.locator("#as-local").wait_for(state="visible")
                page.locator("#as-local").click()
                page.locator("#la-folder").wait_for(state="visible")
                page.evaluate("closeModal()")

                # The Appearance colour pickers warn before saving unreadable
                # colours, on both themes and custom choices.
                page.locator('#nav button[data-view="today"]').focus()
                page.evaluate("Appearance.show()")
                page.wait_for_timeout(120)
                assert page.evaluate(
                    "document.querySelector('#modal-bg').contains(document.activeElement)")
                hint = page.locator("#app-contrast")
                hint.wait_for(state="visible")
                unnamed = page.evaluate("""() => AccessibilityAudit.collect(
                    document.querySelector('#modal-bg'))
                    .filter(p => p.kind === 'unnamed').map(p => p.target)""")
                assert not unnamed, f"unnamed Appearance controls: {unnamed}"
                assert "meet WCAG AA" in hint.inner_text(), hint.inner_text()
                page.locator("#app-body-color").fill("#0b0d12")
                page.locator("#app-body-color").dispatch_event("input")
                assert "below 4.5:1" in hint.inner_text(), hint.inner_text()
                page.keyboard.press("Escape")
                page.wait_for_timeout(120)
                assert page.evaluate(
                    "(document.activeElement.dataset.view || '') === 'today'"), \
                    "focus did not return to the control that opened the modal"

                # Events and other thrown values must never appear as
                # "[object Event]" in a toast.
                page.evaluate("toast(new Event('oops'))")
                toast_text = page.locator('.warn', has_text="Browser event: oops")
                toast_text.wait_for(state="visible")

                caption_text = ("WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello\n\n"
                                "00:00:04,000 --> 00:00:06,000\nWorld")
                parsed = page.evaluate("text => parseCaptionFile(text)", caption_text)
                assert len(parsed) == 2 and parsed[0]["time"] == 1, parsed

                # The watch-folder timer calls runNow with no button.
                page.evaluate("async () => { await Sync.runNow(); return true; }")

                labels = page.evaluate("CommandPalette.commands().map(c => c.label)")
                assert len(labels) == len(set(labels)), "duplicate command palette entry"

                inapp = page.evaluate("async () => await AccessibilityAudit.runAll()")
                assert not inapp, f"in-app accessibility problems: {inapp[:5]}"

                assert not errors, "browser uncaught errors: " + "; ".join(errors)
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    print("browser startup, search, open-passage, and keyboard smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
