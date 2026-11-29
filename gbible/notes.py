"""Notes, journal entries, prayer lists and sermon preparation.

These are one object with four intents, so they live in one table.  What differs
between them is not the storage but the shape a reader expects:

  note     -- anchored to a verse, short, usually with a quote
  journal  -- dated, free, belongs to a day rather than a passage
  prayer   -- dated, with a list of items that can be marked off
  sermon   -- a text, an outline, and the passages gathered for it

Keeping them together means a passage you highlighted while preaching can be
promoted into the sermon note, and the prayer list is a note you can tick.
"""

from __future__ import annotations

import json
import time
import uuid

from . import db, library

KINDS = ("note", "journal", "sermon", "prayer")


def _row_to_note(r) -> dict:
    def loads(v, default):
        try:
            return json.loads(v) if v else default
        except (json.JSONDecodeError, TypeError):
            return default
    return {
        "id": r["id"], "kind": r["kind"], "title": r["title"] or "",
        "body": r["body"] or "", "module_id": r["module_id"] or "",
        "unit_key": r["unit_key"] or "", "ref_label": r["ref_label"] or "",
        "tags": loads(r["tags"], []), "meta": loads(r["meta"], {}),
        "created_at": r["created_at"], "updated_at": r["updated_at"],
    }


def save(data: dict) -> dict:
    """Create or update one note.  `id` absent means create.

    `created_at` and `updated_at` are taken from the record when it carries
    them.  A note restored from sync was written on another machine, and
    stamping it with *this* machine's clock would rewrite the date the reader
    wrote it -- a journal entry from last month would arrive dated today.  It
    also breaks sync itself, because the record's content would differ from the
    version that was sent, and no two devices could agree on anything.
    """
    conn = db.connect()
    now = time.time()
    created = float(data.get("created_at") or now)
    updated = float(data.get("updated_at") or now)
    nid = (data.get("id") or "").strip() or uuid.uuid4().hex[:12]
    kind = (data.get("kind") or "").strip()
    if kind and kind not in KINDS:
        kind = ""
    row = conn.execute("SELECT * FROM note WHERE id=?", (nid,)).fetchone()
    # A partial update -- one that carries only `meta`, say, the way the sermon
    # outline and builder save their fields -- must not silently re-file the
    # note.  Defaulting an absent kind to "note" meant saving a sermon's
    # outline demoted it to a plain note, so it then vanished from the sermon
    # manager and from the list it had always appeared in.  An update with no
    # kind keeps the stored one.
    if row is not None and not kind:
        kind = row["kind"]
    kind = kind or "note"
    if row is None:
        conn.execute(
            "INSERT INTO note(id,kind,title,body,module_id,unit_key,ref_label,"
            "tags,meta,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (nid, kind, data.get("title") or "", data.get("body") or "",
             data.get("module_id") or "", data.get("unit_key") or "",
             data.get("ref_label") or "",
             json.dumps(data.get("tags") or []),
             json.dumps(data.get("meta") or {}), created, updated))
    else:
        old = _row_to_note(row)
        # The values that will be written, before they are written.  A revision
        # is a snapshot of the row being replaced, so it has to be taken here --
        # after the UPDATE there is nothing left to take it from.
        fields = {
            "kind": kind,
            "title": data.get("title") if data.get("title") is not None else old["title"],
            "body": data.get("body") if data.get("body") is not None else old["body"],
            "module_id": data.get("module_id", old["module_id"]) or "",
            "unit_key": data.get("unit_key", old["unit_key"]) or "",
            "ref_label": data.get("ref_label", old["ref_label"]) or "",
            "tags": data.get("tags") if data.get("tags") is not None else old["tags"],
            "meta": data.get("meta") if data.get("meta") is not None else old["meta"],
        }
        # Only a content change is worth an undo step.  A save that echoes the
        # loaded note back with a fresh `updated_at` -- which is what the editor
        # does on every click -- must not fill history with identical versions.
        changed = any(fields[f] != old[f] for f in (
            "kind", "title", "body", "module_id", "unit_key", "ref_label",
            "tags", "meta"))
        if changed:
            conn.execute(
                "INSERT INTO note_revision(note_id,title,body,kind,ref,"
                "module_id,saved_at,snapshot) VALUES(?,?,?,?,?,?,?,?)",
                (nid, old["title"], old["body"], old["kind"], old["ref_label"],
                 old["module_id"], now, json.dumps(old)))
        conn.execute(
            "UPDATE note SET kind=?,title=?,body=?,module_id=?,unit_key=?,"
            "ref_label=?,tags=?,meta=?,updated_at=? WHERE id=?",
            (fields["kind"], fields["title"], fields["body"],
             fields["module_id"], fields["unit_key"], fields["ref_label"],
             json.dumps(fields["tags"]), json.dumps(fields["meta"]),
             updated, nid))
    conn.commit()
    return _row_to_note(conn.execute("SELECT * FROM note WHERE id=?", (nid,)).fetchone())


def get(note_id: str) -> dict | None:
    r = db.connect().execute("SELECT * FROM note WHERE id=?", (note_id,)).fetchone()
    return _row_to_note(r) if r else None


def _revision_to_restore(r) -> dict:
    """One history entry: when it was saved, and the complete earlier note."""
    try:
        snapshot = json.loads(r["snapshot"]) if r["snapshot"] else {}
    except (json.JSONDecodeError, TypeError):
        snapshot = {}
    return {
        "id": r["id"], "note_id": r["note_id"], "title": r["title"] or "",
        "body": r["body"] or "", "kind": r["kind"] or "",
        "ref": r["ref"] or "", "module_id": r["module_id"] or "",
        "saved_at": r["saved_at"], "snapshot": snapshot,
    }


def history(note_id: str, limit: int = 100) -> list[dict]:
    """Earlier versions of one note, newest first.  This only reads."""
    if not note_id:
        return []
    rows = db.connect().execute(
        "SELECT * FROM note_revision WHERE note_id=? "
        "ORDER BY saved_at DESC, id DESC LIMIT ?", (note_id, limit)).fetchall()
    return [_revision_to_restore(r) for r in rows]


def restore(note_id: str, revision_id) -> dict | None:
    """Bring back one saved version, keeping the current one in history.

    The write goes through save(), so replacing today's text with an older
    snapshot creates a revision of today's text on the way.  Undoing an undo is
    therefore always possible, including after the note was deleted.
    """
    if not note_id:
        return None
    try:
        rid = int(revision_id)
    except (TypeError, ValueError):
        return None
    r = db.connect().execute(
        "SELECT * FROM note_revision WHERE note_id=? AND id=?",
        (note_id, rid)).fetchone()
    if r is None:
        return None
    snapshot = _revision_to_restore(r)["snapshot"]
    if not snapshot:
        return None
    snapshot["id"] = note_id
    return save(snapshot)


def remove(note_id: str) -> bool:
    conn = db.connect()
    cur = conn.execute("DELETE FROM note WHERE id=?", (note_id,))
    conn.commit()
    if cur.rowcount:
        _tombstone(note_id, "note")
    return cur.rowcount > 0


def clear(kind: str = "") -> dict:
    """Delete notes, optionally only one kind. The count is reported, and an
    empty library afterwards is the success state — not an error."""
    conn = db.connect()
    if kind:
        kinds = [k for k in kind.split(",") if k in KINDS]
        if not kinds:
            return {"ok": False, "error": f"Unknown kind {kind!r}"}
        gone = [r["id"] for r in conn.execute(
            "SELECT id FROM note WHERE kind IN "
            f"({','.join('?' * len(kinds))})", kinds)]
        cur = conn.execute(
            f"DELETE FROM note WHERE kind IN ({','.join('?' * len(kinds))})",
            kinds)
    else:
        gone = [r["id"] for r in conn.execute("SELECT id FROM note")]
        cur = conn.execute("DELETE FROM note")
    conn.commit()
    for nid in gone:
        _tombstone(nid, "note")
    return {"ok": True, "removed": cur.rowcount,
            "scope": kind or "everything"}


def _tombstone(note_id: str, kind: str) -> None:
    """Record a delete so sync does not bring the note back.

    Only recorded when the note had been synced: one written and deleted while
    sync was off was never anywhere else, and a tombstone for it would only
    grow the folder.
    """
    try:
        from . import sync
        sync.tombstone(note_id, kind)
    except Exception:
        pass


def listing(kind: str = "", *, q: str = "", tag: str = "",
            limit: int = 500, since: float = 0.0) -> list[dict]:
    """Notes, newest first, optionally filtered by kind, text and tag."""
    sql = "SELECT * FROM note WHERE 1=1"
    a: list = []
    if kind:
        kinds = [k for k in kind.split(",") if k in KINDS]
        if kinds:
            sql += f" AND kind IN ({','.join('?' * len(kinds))})"
            a += kinds
    if since:
        sql += " AND (created_at>=? OR updated_at>=?)"
        a += [since, since]
    if q:
        # The old code applied LIMIT first and filtered afterwards, so a
        # search for an older note returned nothing even though it existed.
        like = "%" + q.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        sql += (" AND (lower(COALESCE(title,'')) LIKE ? ESCAPE '\\' "
                "OR lower(COALESCE(body,'')) LIKE ? ESCAPE '\\' "
                "OR lower(COALESCE(ref_label,'')) LIKE ? ESCAPE '\\')")
        a += [like] * 3
    if tag:
        sql += " AND tags LIKE ? ESCAPE '\\'"
        a.append('%"' + tag.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + '"%')
    sql += " ORDER BY COALESCE(updated_at, created_at) DESC LIMIT ?"
    a.append(limit)
    return [_row_to_note(r) for r in db.connect().execute(sql, a)]


def _verse_place(module_id: str, unit_key: str):
    """The canonical place of a unit, if it is a verse.

    `unit_key` belongs to the module — the same verse is "Gen.1.1" in one
    translation and "1:1" in another — so the place is read from the unit
    table, the one thing that means the same everywhere. This is what lets a
    note follow its verse from one translation to another, and into a copied
    devotion.
    """
    if not module_id or not unit_key:
        return None
    r = db.connect().execute(
        "SELECT book, chapter, verse FROM unit WHERE module_id=? AND key=?",
        (module_id, unit_key)).fetchone()
    if r is None or not r["book"] or not r["chapter"] or not r["verse"]:
        return None
    return (r["book"], int(r["chapter"]), int(r["verse"]))


def notes_at(module_id: str, unit_key: str) -> list[dict]:
    """Notes anchored to this unit — and the same verse in any other module.

    The match is by the canonical book.chapter.verse, not by key, so a note
    written in one translation shows in every translation that has the verse,
    and in every devotion whose passages were copied from it.
    """
    conn = db.connect()
    rows = list(conn.execute(
        "SELECT * FROM note WHERE module_id=? AND unit_key=? "
        "ORDER BY updated_at DESC", (module_id, unit_key)))
    place = _verse_place(module_id, unit_key)
    if place:
        rows += list(conn.execute(
            "SELECT n.* FROM note n JOIN unit u "
            "  ON u.module_id = n.module_id AND u.key = n.unit_key "
            "WHERE u.book=? AND u.chapter=? AND u.verse=? "
            "  AND NOT (n.module_id=? AND n.unit_key=?) "
            "ORDER BY n.updated_at DESC",
            (place[0], place[1], place[2], module_id, unit_key)))
    seen, out = set(), []
    for r in rows:
        nid = r["id"]
        if nid in seen:
            continue
        seen.add(nid)
        out.append(_row_to_note(r))
    return out


def word_marks(module_id: str, keys: list[str]) -> dict:
    """Notes anchored to an original-language word, by unit key.

    A note stores its anchor in `meta.anchor_strongs`.  Matching is by the
    canonical verse, so a note written on G2316 in one Bible appears on that
    word in every tagged Bible that has the verse.  The note's own module and
    key are kept in the returned rows so a click can open the right note.
    """
    conn = db.connect()
    keys = [str(k) for k in (keys or []) if str(k)][:60]
    places = {k: _verse_place(module_id, k) for k in keys}
    places = {k: v for k, v in places.items() if v}
    if not places:
        return {}
    wanted = set(places.values())
    out: dict[str, list[dict]] = {}
    for r in conn.execute(
            "SELECT * FROM note WHERE meta LIKE '%anchor_strongs%'"):
        note = _row_to_note(r)
        anchor = note.get("meta", {}).get("anchor_strongs") or ""
        if not anchor:
            continue
        place = _verse_place(note["module_id"], note["unit_key"])
        if place not in wanted:
            continue
        for key, kplace in places.items():
            if kplace != place:
                continue
            out.setdefault(key, []).append({
                "id": note["id"], "title": note["title"], "body": note["body"],
                "strongs": anchor, "word_pos": note["meta"].get("word_pos"),
                "module_id": note["module_id"],
                "unit_key": note["unit_key"], "ref_label": note["ref_label"],
            })
    return out


def stats() -> dict:
    conn = db.connect()
    out = {}
    for r in conn.execute("SELECT kind, count(*) c FROM note GROUP BY kind"):
        out[r["kind"]] = r["c"]
    words = conn.execute(
        "SELECT count(*) c FROM (SELECT 1 FROM note WHERE body<>'')").fetchone()[0]
    return {"by_kind": out, "total": sum(out.values()), "with_body": words}


# ------------------------------------------------------------------ prayer

def prayer_day(day: str | None = None) -> dict | None:
    """The prayer list for a day, or for today.

    Every prayers the UI creates went out with `ref_label=''`, so a prayer you
    actually made would never answer this question and the Home card would sit
    on its "Nothing for today" placeholder forever.  When nothing is dated for
    today the most recently edited prayer is shown instead — undated prayers
    are the common case, not an error.
    """
    conn = db.connect()
    row = None
    dated = False
    if day:
        row = conn.execute(
            "SELECT * FROM note WHERE kind='prayer' AND ref_label=? LIMIT 1",
            (day,)).fetchone()
        dated = row is not None
    if row is None:
        today = time.localtime()
        day = f"{today.tm_year:04d}-{today.tm_mon:02d}-{today.tm_mday:02d}"
        row = conn.execute(
            "SELECT * FROM note WHERE kind='prayer' AND ref_label=? LIMIT 1",
            (day,)).fetchone()
        dated = row is not None
    if row is None:
        row = conn.execute(
            "SELECT * FROM note WHERE kind='prayer' "
            "ORDER BY updated_at DESC LIMIT 1").fetchone()
        dated = False
    result = _row_to_note(row) if row else None
    if result is not None:
        # The Home card uses this to avoid calling an old list "today's".
        result["dated"] = dated
        result["for_date"] = day or ""
    return result


# ------------------------------------------------------------- export

def export_markdown(kind: str = "") -> str:
    """Every note as one Markdown file -- the format a person keeps forever.

    Notebook, Obsidian and plain git all read Markdown, and a local app that
    keeps your writing in a SQLite table the user cannot reach is a worse place
    to keep it than a file.
    """
    out: list[str] = ["# Notes", ""]
    for kind_name in ([kind] if kind else list(KINDS)):
        items = listing(kind_name, limit=100000)
        if not items:
            continue
        out.append(f"## {kind_name.title()}")
        out.append("")
        for n in items:
            when = time.strftime("%Y-%m-%d", time.localtime(n["updated_at"] or 0))
            head = f"### {n['title'] or '(untitled)'}"
            bits = [when]
            if n["ref_label"]:
                bits.append(n["ref_label"])
            if n["tags"]:
                bits.append(", ".join(n["tags"]))
            out.append(f"{head} — {' · '.join(bits)}")
            if n["body"]:
                out.append("")
                out.append(n["body"])
            if n["kind"] == "sermon" and n["meta"].get("passages"):
                out.append("")
                out.append("**Passages**")
                for p in n["meta"]["passages"]:
                    out.append(f"- {p}")
            out.append("")
    return "\n".join(out)
