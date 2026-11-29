"""Import personal study data from another Bible app.

A local-first app has no account to sign into, so the honest way to bring
notes and highlights across is a small interchange file the reader exports
from the old app (or writes by hand).  Both a documented JSON shape and a
plain CSV are accepted; nothing is guessed about formats we cannot verify.
"""

from __future__ import annotations

import csv
import io
import json
import time
import uuid

from . import canon, db, notes

KINDS = ("note", "highlight")


def _resolve(ref: str):
    """First installed verse unit for a reference, or (module_id, key, row)."""
    rr = canon.parse_ref(ref or "")
    first = rr.start if rr is not None else None
    if first is None:
        return None
    conn = db.connect()
    row = conn.execute(
        "SELECT u.module_id,u.key,u.book,u.chapter,u.verse FROM unit u "
        "JOIN module m ON m.id=u.module_id "
        "WHERE m.type IN ('Bible','OriginalLanguage') AND m.installed_at>0 "
        "AND u.book=? AND u.chapter=? AND (?=0 OR u.verse=?) "
        "ORDER BY m.priority DESC LIMIT 1",
        (first.book, first.chapter or 1, first.verse or 0, first.verse or 0)
    ).fetchone()
    if row is None:
        return None
    return row["module_id"], row["key"], row


def _rows(data: str) -> list[dict]:
    raw = (data or "").strip()
    if not raw:
        return []
    if raw.startswith("{"):
        doc = json.loads(raw)
        if str(doc.get("format") or "") not in ("", "gbible-personal/1"):
            raise ValueError("unsupported interchange format")
        items = doc.get("items") or []
        if not isinstance(items, list):
            raise ValueError("items must be a list")
        return [x for x in items if isinstance(x, dict)]
    reader = csv.DictReader(io.StringIO(raw))
    return [dict(r) for r in reader]


def import_data(data: str) -> dict:
    """Validate and apply every importable row; report the rest honestly."""
    if len(data or "") > 4 * 1024 * 1024:
        return {"ok": False, "error": "The interchange file is too large (4 MB cap)."}
    try:
        rows = _rows(data)
    except (ValueError, TypeError, RecursionError) as e:
        return {"ok": False, "error": f"Could not read the interchange file: {e}"}
    if not rows:
        return {"ok": False, "error": "No items in the interchange file."}
    imported = {"note": 0, "highlight": 0}
    skipped = []
    conn = db.connect()
    for i, row in enumerate(rows, 1):
        kind = str(row.get("kind") or "note").strip().lower()
        if kind not in KINDS:
            skipped.append({"row": i, "reason": f"unknown kind {kind!r}"})
            continue
        ref = str(row.get("ref") or "").strip()
        found = _resolve(ref)
        if found is None:
            skipped.append({"row": i, "reason": f"no installed verse for {ref!r}"})
            continue
        module_id, key, unit = found
        if kind == "note":
            got = notes.save({
                "kind": (row.get("note_kind") or "note"),
                "title": str(row.get("title") or ref),
                "body": str(row.get("body") or ""),
                "ref": ref, "module_id": module_id, "unit_key": key,
                "label": str(row.get("label") or ""),
            })
            if got.get("ok") is False:
                skipped.append({"row": i, "reason": got.get("error", "note failed")})
            else:
                imported["note"] += 1
        else:
            conn.execute(
                "INSERT OR REPLACE INTO highlight(id,module_id,unit_key,quote,"
                "color,note,label,created_at,book,chapter,verse) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (uuid.uuid4().hex[:12], module_id, key,
                 str(row.get("quote") or row.get("text") or ""),
                 str(row.get("color") or "yellow"),
                 str(row.get("note") or ""), str(row.get("label") or ""),
                 time.time(), unit["book"], unit["chapter"], unit["verse"]))
            imported["highlight"] += 1
    conn.commit()
    return {"ok": True, "imported": imported,
            "skipped": skipped[:50], "total_skipped": len(skipped),
            "note": "Personal data only. No resource files are imported."}
