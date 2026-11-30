#!/usr/bin/env python3
"""Native GTK4 shell for G-Bible.

The study UI is G-Bible's own local web UI, but this launcher owns the window:
there is no system browser.  A WebKitGTK 6.0 view is embedded in a libadwaita
window, and the local HTTP server runs in a background thread inside the same
Flatpak sandbox.  Closing the window stops the server and exits the app.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import traceback
from pathlib import Path

APP_ID = "io.github.blackclover5.G-Bible"
# The launcher selects the bundled tree or a staged in-app update.  Falling back
# to /app keeps a direct `python3 gbible-gtk.py` invocation working too.
SOURCE = Path(os.environ.get("GBIBLE_SOURCE", "/app/share/g-bible"))
sys.path.insert(0, str(SOURCE))

# Flatpak gives each app a private, writable XDG_DATA_HOME.  G-Bible honours
# GBIBLE_HOME, so keep its database, modules, backups and optional voice venv
# there -- the /app tree holding the source is read-only.
_data_root = os.environ.get("XDG_DATA_HOME") or str(
    Path.home() / ".var" / "app" / APP_ID / "data")
os.environ.setdefault("GBIBLE_HOME", str(Path(_data_root) / "g-bible"))
Path(os.environ["GBIBLE_HOME"]).mkdir(parents=True, exist_ok=True)
# The WebKit view uses the same cache for the voice model download.
os.environ.setdefault("HF_HOME", str(Path(_data_root) / "huggingface"))

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("WebKit", "6.0")
from gi.repository import Adw, Gio, GLib, Gtk, WebKit  # noqa: E402

from gbible import __version__, db, library, store, workspace  # noqa: E402
from gbible.api import registry as apireg  # noqa: E402
from gbible.server.app import serve  # noqa: E402


def _message_json(result) -> str:
    """Read a WebKit script message as JSON across WebKitGTK versions."""
    getter = getattr(result, "get_json", None)
    if getter:
        try:
            text = getter()
            if text:
                return text
        except Exception:                                  # noqa: BLE001
            pass
    try:
        value = result.get_js_value()
        for name in ("to_json", "to_string"):
            fn = getattr(value, name, None)
            if fn:
                return fn()
    except Exception:                                      # noqa: BLE001
        pass
    return ""


def prepare() -> tuple[str, object]:
    """Start G-Bible's server on a free loopback port and return its URL."""
    db.init()
    apireg.sync()
    if not any(r["item_count"] for r in store.repos()):
        store.sync_all()
    try:
        rep = library.repair_paths()
        if rep.get("changed"):
            print(f"Library moved: repointed {rep['changed']} module path(s)")
    except Exception as exc:                       # never block startup
        print(f"Module path repair skipped: {exc}")
    workspace.bootstrap()

    # Port 0 lets the OS choose a free port, so several instances never clash
    # and no fixed port ever has to be opened on the host.
    httpd = serve("127.0.0.1", 0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    host, port = httpd.server_address[:2]
    return f"http://{host}:{port}/", httpd


class GBibleApp(Adw.Application):
    def __init__(self, url: str, httpd: object):
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.url = url
        self.httpd = httpd
        self.web = None

        # The web UI raises reminders through a script message; this shell
        # turns them into real desktop notifications via GApplication, which
        # works in a Flatpak sandbox where WebKit's web Notification API may
        # not exist at all.
        focus = Gio.SimpleAction.new("focus", None)
        focus.connect("activate", lambda *_: (
            self.get_active_window().present() if self.get_active_window() else None))
        self.add_action(focus)
        open_view = Gio.SimpleAction.new("open-view", GLib.VariantType.new("s"))
        open_view.connect("activate", self._open_view)
        self.add_action(open_view)

    def do_activate(self) -> None:
        if self.get_active_window():
            self.get_active_window().present()
            return

        win = Adw.ApplicationWindow(application=self, title="G-Bible",
                                    default_width=1280, default_height=860)
        win.set_icon_name(APP_ID)

        header = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append("About G-Bible", "app.about")
        menu.append("Quit", "app.quit")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic",
                                       menu_model=menu,
                                       tooltip_text="Main menu"))

        view = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        view.append(header)

        web = WebKit.WebView(hexpand=True, vexpand=True)
        self.web = web
        manager = web.get_user_content_manager()
        manager.register_script_message_handler("gbibleNative")
        manager.connect("script-message-received::gbibleNative",
                        self._on_native_message)
        settings = WebKit.Settings()
        settings.set_enable_developer_extras(False)
        web.set_settings(settings)
        web.connect("notify::title", lambda w, _: win.set_title(
            w.get_title() or "G-Bible"))
        view.append(web)
        win.set_content(view)

        about = Gio.SimpleAction.new("about", None)
        about.connect("activate", self._on_about)
        self.add_action(about)
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)

        win.connect("close-request", self._on_close)
        win.present()
        web.load_uri(self.url)

    def _on_native_message(self, _manager, result) -> None:
        raw = _message_json(result)
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return
        if not isinstance(data, dict) or data.get("type") != "notify":
            return
        title = str(data.get("title") or "G-Bible reminder")[:120]
        body = str(data.get("body") or "")[:300]
        view = str(data.get("view") or "")
        safe_view = "".join(c for c in view if c.isalnum() or c in "-_")[:32]
        tag = "".join(c for c in str(data.get("tag") or "reminder")
                      if c.isalnum() or c in "-_")[:40] or "reminder"
        notice = Gio.Notification.new(title)
        if body:
            notice.set_body(body)
        notice.set_default_action(
            "app.open-view('" + safe_view + "')" if safe_view else "app.focus")
        self.send_notification(tag, notice)

    def _open_view(self, _action, param) -> None:
        view = param.get_string() if param is not None else ""
        safe_view = "".join(c for c in view if c.isalnum() or c in "-_")[:32]
        if safe_view and self.web is not None:
            try:
                self.web.run_javascript(
                    "if (typeof App !== 'undefined') App.show('"
                    + safe_view + "');", None, None, None)
            except Exception:                              # noqa: BLE001
                pass                       # raising the window is enough
        win = self.get_active_window()
        if win:
            win.present()

    def _on_about(self, *_args) -> None:
        dialog = Adw.AboutWindow(
            application=self,
            transient_for=self.get_active_window(),
            modal=True,
            application_name="G-Bible",
            application_icon=APP_ID,
            version=__version__,
            comments="Your Bible. Your library. Your study. On your computer.",
            license_type=Gtk.License.MIT_X11,
            website="https://github.com/blackclover5/G-Bible",
        )
        dialog.present()

    def _on_close(self, *_args) -> bool:
        self.quit()
        return False

    def do_shutdown(self) -> None:
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass
        Adw.Application.do_shutdown(self)


def main() -> int:
    try:
        url, httpd = prepare()
    except Exception:
        traceback.print_exc()
        return 1
    Adw.init()
    # The app's own palette is dark by default; make the GTK chrome (header
    # bar, menus, popovers) follow it instead of rendering a light GNOME theme
    # around a dark document.
    Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
    return GBibleApp(url, httpd).run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
