"""Things waiting for the reader, gathered for desktop notifications.

The Home view already knows what is due; this is the same information without
requiring the app to be open.  It deliberately reports only counts and short
labels — the notification never contains scripture text or private note bodies.
"""

from __future__ import annotations

import time

from . import notes, readingplan, srs


def due() -> dict:
    """One short item per kind of thing that needs attention today."""
    out: list[dict] = []

    cards = srs.stats().get("due", 0)
    if cards:
        out.append({"kind": "memorization", "title": "Verses to review",
                    "body": f"{cards} verse card{'s' if cards != 1 else ''} due.",
                    "view": "memorization"})

    done = set(readingplan.progress().get("bible") or [])
    try:
        today = readingplan.day("bible", 0)
    except Exception:                                   # noqa: BLE001
        today = None
    if today and today.get("ok"):
        n = today.get("n")
        if n is not None and int(n) not in done:
            out.append({"kind": "reading", "title": "Today's reading",
                        "body": str(today.get("title") or today.get("ref") or "Open your plan"),
                        "view": "plans"})

    now = time.localtime()
    day = f"{now.tm_year:04d}-{now.tm_mon:02d}-{now.tm_mday:02d}"
    try:
        prayer = notes.prayer_day(day)
    except Exception:                                   # noqa: BLE001
        prayer = None
    if prayer and (prayer.get("body") or prayer.get("title")):
        out.append({"kind": "prayer", "title": "Prayer for today",
                    "body": str(prayer.get("title") or "Open your prayer list").strip()[:120],
                    "view": "prayer"})

    return {"ok": True, "items": out,
            "date": time.strftime("%Y-%m-%d", now)}
