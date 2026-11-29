"""One place for the reader's defaults.

Appearance still lives in the browser for instant repaints; every other
preference is a setting row so it survives a browser change and is included in
backups. Unknown keys are ignored: an older install must not break on a newer
preferences file.
"""

from __future__ import annotations

from . import db, library

DEFAULTS = {
    "start_view": "today",
    "default_bible": "",
    "verse_numbers": True,
    "original_font": "serif",
    "sync_scroll": False,
    "daily_reminders": False,
}

_ALLOWED = set(DEFAULTS)


def get() -> dict:
    saved = db.get_setting("preferences", {}) or {}
    values = dict(DEFAULTS)
    if isinstance(saved, dict):
        values.update({k: v for k, v in saved.items() if k in _ALLOWED})
    return {"ok": True, "values": values, "defaults": DEFAULTS,
            "bibles": [{"id": m.id, "name": m.name}
                       for m in library.list_all(type_="Bible")]}


def set(values: dict) -> dict:
    if not isinstance(values, dict):
        return {"ok": False, "error": "values must be an object"}
    current = db.get_setting("preferences", {}) or {}
    if not isinstance(current, dict):
        current = {}
    current.update({k: v for k, v in values.items() if k in _ALLOWED})
    db.set_setting("preferences", current)
    return {"ok": True, "values": get()["values"]}
