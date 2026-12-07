from .common import *

# ------------------------------------------------------------------ NT/OT use
@endpoint("ntuseot/modules")
def _ntuseot_modules(parts, q):
    return {"ok": True, **ntuseot.capable_modules()}


def _both_ends(nt: str, ot: str) -> dict | None:
    """Refuse a pair where one side has no Old Testament, and say why."""
    if nt and ot:
        cap = ntuseot.capable_modules()
        known = {m["id"]: m for m in cap["modules"]}
        a, b = known.get(nt), known.get(ot)
        for mod, role in ((a, "the New Testament side"),
                          (b, "the Old Testament side")):
            if mod is None or mod["both"]:
                continue
            # Name the testament that is actually absent, not the one the
            # picker was standing in.  Saying the Basque New Testament "has no
            # New Testament text" is nonsense -- it is missing the other half.
            missing = ("Old Testament" if mod["nt_verses"] else "New Testament")
            usable = [m["name"] for m in cap["both"]][:6]
            return {"ok": False,
                    "error": f"{mod['name']} has no {missing} text, so it cannot "
                    f"be used as {role}. Choose one with both, such as: "
                    + ", ".join(usable)}
    return None


@endpoint("ntuseot/list")
def _ntuseot_list(parts, q):
    """The standard list, each entry re-checked against the installed text."""
    nt = q.get("nt", "")
    ot = q.get("ot", "")
    if not nt or not ot:
        cap = ntuseot.capable_modules()
        if cap["both"]:
            d = cap["both"][0]
            return ntuseot.classify(d["id"], d["id"],
                                    size=int(q.get("size") or ntuseot.WINDOW))
        return {"ok": False, "error": "install a Bible with both testaments first"}
    bad = _both_ends(nt, ot)
    if bad:
        return bad
    return ntuseot.classify(nt, ot, size=int(q.get("size") or ntuseot.WINDOW))


@endpoint("ntuseot/find")
def _ntuseot_find(parts, q):
    """Unlisted matches: verses sharing wording the standard list does not have."""
    nt = q.get("nt", "")
    ot = q.get("ot", "")
    if not nt or not ot:
        return {"ok": False, "error": "choose a New Testament and an Old Testament resource"}
    try:
        offset = max(0, int(q.get("offset") or 0))
    except (TypeError, ValueError):
        offset = 0
    return ntuseot.find(nt, ot, min_hits=int(q.get("min_hits") or 2),
                        limit=int(q.get("limit") or 300), offset=offset)


@endpoint("ntuseot/verse")
def _ntuseot_verse(parts, q):
    return ntuseot.for_verse(q.get("nt", ""), q.get("ref", ""), q.get("ot", ""))


# ---------------------------------------------------------------- concordance
@endpoint("concordance")
def _concordance(parts, q):
    """Every word in a chapter, or every use of one word in it."""
    return concordance.build(q.get("id", ""), q.get("ref", ""),
                             word=q.get("word", ""),
                             tagged_only=q.get("tagged_only") in (True, "1", "true"))


# --------------------------------------------------------------------- merge
@endpoint("study/merge")
def _study_merge(parts, q):
    """Merge a passage across translations, marking where they disagree."""
    return merge.merge(q.get("ref", ""), _id_list(q.get("modules")),
                       spine=int(q.get("spine") or 0))


@endpoint("study/crossrefs")
def _study_crossrefs(parts, q):
    """Cross-references for a reference, both directions, as a panel."""
    return study.crossref_panel(q.get("ref", ""),
                                module_ids=_id_list(q.get("modules")) or None)


@endpoint("audio/cues")
def _audio_cues(parts, q):
    """Verse timings for a recording, so the text can follow it."""
    mid = q.get("id", "")
    if not mid:
        return {"ok": False, "error": "which recording?"}
    return audio.cues_for(mid, q.get("ref", ""))


@endpoint("compare/diff")
def _compare_diff(parts, q):
    """The same verse, with the differing runs marked in every column.

    Same alignment the merge view uses, reported per version.  See `merge.diff`
    for why this is not a second algorithm.
    """
    return merge.diff(q.get("ref", ""), _id_list(q.get("modules")))


def _id_list(v) -> list:
    """Module ids from a query value that may be a list, a JSON list, or a string.

    The front end's api() helper JSON-stringifies an array into the query
    string, so "modules" arrives as '["a","b"]' -- not as words.  Splitting on
    whitespace gave back '["a"' and '"b"]', which match no module, and the
    merge reported that you had not installed two translations.
    """
    if v is None or v == "":
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v if str(x)]
    s = str(v).strip()
    if s.startswith("["):
        try:
            out = json.loads(s)
            if isinstance(out, list):
                return [str(x) for x in out if str(x)]
        except (json.JSONDecodeError, TypeError):
            pass
    return [x for x in s.replace(",", " ").split() if x]


# --------------------------------------------------------------------- audio
@endpoint("audio/register")
def _audio_register(parts, q):
    """Register a folder of audio you already have.  Nothing is downloaded."""
    return _ok(**audio.register(q.get("folder", ""), q.get("name", ""),
                                q.get("license", ""), q.get("author", "")))


@endpoint("audio/remove")
def _audio_remove(parts, q):
    return _ok(**audio.remove(q.get("id", "")))


@endpoint("library/integrity")
def _library_integrity(parts, q):
    """Which installed Bibles are missing the end of their chapters.

    A truncated Bible is silent about it: the pane stops at the last verse that
    is there and looks complete.  The Library asks for this so it can warn.
    """
    if q.get("id"):
        return {"ok": True, **concordance.completeness(q["id"])}
    conn = db.connect()
    truncated, abridged = [], []
    for r in conn.execute("SELECT id FROM module WHERE type='Bible' "
                          "AND installed_at>0"):
        c = concordance.completeness(r["id"])
        if not c.get("ok"):
            continue
        if c["truncated"]:
            truncated.append(c)
        elif c["abridged"] and c["warning"]:
            abridged.append(c)
    return {"ok": True, "truncated": truncated, "abridged": abridged}


@endpoint("audio/scan")
def _audio_scan(parts, q):
    folder = q.get("folder", "")
    if not folder:
        return _ok(files=[])
    try:
        return _ok(files=audio.scan(folder))
    except OSError as exc:
        return _ok(files=[], error=str(exc))


@endpoint("audio/serve")
def _audio_serve(parts, q):
    """Stream one registered file.

    The path is taken from the *stored* unit, never from the request, so this
    cannot be used to read arbitrary files: a caller can only reach what was
    registered for that module.
    """
    import os as _os
    mid = q.get("id", "")
    key = q.get("key", "")
    conn = db.connect()
    row = conn.execute("SELECT extra FROM unit WHERE module_id=? AND key=?",
                       (mid, key)).fetchone()
    if row is None:
        return _ok(error="no such recording")
    try:
        ex = json.loads(row["extra"] or "{}")
    except (json.JSONDecodeError, TypeError):
        ex = {}
    path = ex.get("file", "")
    if not path or not _os.path.isfile(path):
        return _ok(error="the audio file is not where it was registered")
    # The handler serves this one directly: a recorded file is binary, and the
    # dispatcher JSON-encodes everything else.
    return {"ok": True, "file": path,
            "mime": mimetypes.guess_type(path)[0] or "audio/mpeg"}


@endpoint("audio/transcript/set")
def _audio_transcript_set(parts, q):
    """Attach or edit a user's transcript for one recording.

    Only the transcript fields are written; the stored file/URL is never
    accepted from the request. The module must be installed, the unit must
    exist and look like a recording, and all values are bound parameters.
    """
    from ... import audio_remote
    mid = str(q.get("id") or "").strip()
    key = str(q.get("key") or "").strip()
    if not mid or not key:
        return _ok(ok=False, error="No recording was selected.")
    m = library.get_installed(mid)
    if m is None or (getattr(m, "type", "") != "Audio"
                     and getattr(m, "reader", "") != "audio"):
        return _ok(ok=False, error="Not an installed audio resource.")
    transcript = q.get("transcript", "")
    if not isinstance(transcript, str) or len(transcript) > audio_remote.MAX_TRANSCRIPT:
        return _ok(ok=False, error=f"Transcript must be text under {audio_remote.MAX_TRANSCRIPT:,} characters.")
    raw_cues = q.get("transcript_cues")
    cues = [] if raw_cues is None else audio_remote.clean_transcript_cues(raw_cues)
    if cues is None:
        return _ok(ok=False, error="Could not read the caption timings.")
    conn = db.connect()
    row = conn.execute("SELECT extra FROM unit WHERE module_id=? AND key=?",
                       (mid, key)).fetchone()
    if row is None:
        return _ok(ok=False, error="No such recording.")
    try:
        ex = json.loads(row["extra"] or "{}")
    except (json.JSONDecodeError, TypeError):
        ex = {}
    if not isinstance(ex, dict) or not ex.get("file"):
        return _ok(ok=False, error="That unit is not a recording.")
    ex["transcript"] = transcript
    ex["transcript_cues"] = cues
    conn.execute("UPDATE unit SET extra=? WHERE module_id=? AND key=?",
                 (json.dumps(ex, ensure_ascii=False), mid, key))
    conn.commit()
    db.bump_generation()
    return _ok(id=mid, key=key, transcript=transcript, transcript_cues=cues)


# ----------------------------------------------------------------------- tts
@endpoint("tts/status")
def _tts_status(parts, q):
    """Is there a voice to read with, and which ones?

    Asked before anything is offered, not after: on a machine where the model is
    not installed the front end has to fall back to the browser's own speech
    engine instead of playing a button that quietly does nothing.
    """
    return _ok(**tts.status())


@endpoint("tts/install")
def _tts_install(parts, q):
    """Install the read-aloud voice (Kitten TTS) into .venv.

    Runs tools/install_voice.py in the background; the front end polls
    store/job for progress.  Only meaningful when tts/status reports the
    voice as unavailable.
    """
    import os
    import threading
    import subprocess
    import sys
    import uuid
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    script = root / "tools" / "install_voice.py"

    def voice_python() -> list[str]:
        """A real interpreter to build the voice venv with.

        A frozen Windows exe *is* an executable, not a Python interpreter, so
        `[sys.executable, script]` silently starts a second copy of G-Bible
        and installs nothing.  Find the Python that built the app instead.
        """
        if not getattr(sys, "frozen", False):
            return [sys.executable]
        override = os.environ.get("GBIBLE_VOICE_PYTHON", "").strip()
        if override:
            return [override]
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData/Local")
        candidates: list[Path] = []
        for base in (Path(local) / "Programs" / "Python", Path("C:/Program Files")):
            if base.is_dir():
                candidates.extend(p / "python.exe" for p in base.glob("Python3*")
                                  if (p / "python.exe").is_file())
        if candidates:
            import re
            return [str(max(candidates, key=lambda p: tuple(
                int(n) for n in re.findall(r"\d+", p.parent.name)) or (0,)))]
        launcher = Path(os.environ.get("WINDIR", "C:/Windows")) / "py.exe"
        if launcher.is_file():
            return [str(launcher), "-3"]
        raise RuntimeError("Python 3.10+ is needed to install the voice")

    jid = "job_" + uuid.uuid4().hex[:16]
    _remember_job(jid, {"state": "running", "message": "starting",
                        "done": 0, "total": 1, "failures": []})

    def work():
        state = "done"
        msg = "Voice installed."
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            proc = subprocess.run(
                [*voice_python(), str(script)],
                cwd=str(root), capture_output=True, text=True,
                errors="replace", timeout=1800, creationflags=flags)
            if proc.returncode != 0:
                state = "error"
                tail = (proc.stderr or proc.stdout or "").strip()
                msg = (tail[-500:] if tail else "install failed")
            else:
                # Startup's warm-up recorded "not installed"; let the running
                # app see the new voice without requiring a restart.
                tts.reset()
        except Exception as exc:  # noqa: BLE001
            state = "error"
            msg = f"{type(exc).__name__}: {exc}"
        with _job_lock:
            if jid in _jobs:
                _jobs[jid].update(state=state, message=msg, done=1)

    threading.Thread(target=work, daemon=True).start()
    return _ok(job=jid)


# ------------------------------------------- collections, lists, favourites
@endpoint("favorites")
def _favorites(parts, q):
    if q.get("action") == "set":
        return _ok(**organise.set_favourite(q.get("id", ""),
                                            q.get("value", "1") not in ("0", "false")))
    return _ok(favorites=organise.favourites())


@endpoint("collection")
def _collection(parts, q):
    if q.get("action") == "delete":
        return _ok(**organise.delete_collection(q.get("id", "")))
    if q.get("action") == "add":
        return _ok(**organise.add_to_collection(q.get("id", ""), q.get("module", "")))
    if q.get("action") == "save":
        mods = q.get("modules") or []
        if isinstance(mods, str):
            mods = [m for m in mods.split(",") if m]
        return _ok(**organise.save_collection(
            q.get("name", ""), q.get("note", ""), mods, q.get("id", "")))
    if q.get("action") == "rule":
        import json as _j
        plus = q.get("plus", [])
        minus = q.get("minus", [])
        if isinstance(plus, str):
            try:
                plus = _j.loads(plus)
            except Exception:  # noqa: BLE001
                plus = [m for m in plus.split(",") if m]
        if isinstance(minus, str):
            try:
                minus = _j.loads(minus)
            except Exception:  # noqa: BLE001
                minus = [m for m in minus.split(",") if m]
        return _ok(**organise.set_collection_rule(
            q.get("id", ""), q.get("rule", ""), plus, minus))
    if q.get("id"):
        return _ok(id=q["id"], rule=organise.collection_rule(q["id"]),
                   members=organise.collection_members(q["id"]))
    return _ok(collections=organise.collections())


@endpoint("library/query")
def _library_query(parts, q):
    return _ok(results=organise.library_query(q.get("q", "")))


@endpoint("library/tags")
def _library_tags(parts, q):
    if q.get("action") == "set":
        import json as _j
        tags = q.get("tags", [])
        if isinstance(tags, str):
            try:
                tags = _j.loads(tags)
            except Exception:  # noqa: BLE001
                tags = [t for t in tags.split(",") if t]
        return _ok(**organise.set_module_tags(q.get("id", ""), tags))
    return _ok(tags=organise.module_tags())


@endpoint("library/availability")
def _availability(parts, q):
    return _ok(availability=organise.availability())


@endpoint("library/print")
def _library_print(parts, q):
    act = q.get("action")
    if act == "save":
        return _ok(**organise.save_print_book(
            q.get("title", ""), q.get("author", ""), q.get("isbn", ""),
            q.get("publisher", ""), q.get("year", ""), q.get("note", ""),
            q.get("id", "")))
    if act == "delete":
        return _ok(**organise.delete_print_book(q.get("id", "")))
    if act == "check":
        return _ok(**organise.validate_isbn(q.get("isbn", "")))
    if act == "lookup":
        return _ok(**organise.lookup_isbn(q.get("isbn", "")))
    return _ok(books=organise.print_books())


@endpoint("community/pack")
def _community_pack(parts, q):
    act = q.get("action", "export")
    if act == "export":
        r = community.export_pack(
            note_ids=[x for x in (q.get("ids") or "").split(",") if x],
            name=q.get("name", ""))
        # Return the pack as JSON text so the client can save it as a file.
        import json as _j
        return _ok(pack=r["pack"], filename=r["filename"],
                   counts=r["counts"], text=_j.dumps(r["pack"], ensure_ascii=False))
    if act == "import":
        payload = q.get("pack")
        if isinstance(payload, str):
            try:
                import json as _j
                payload = _j.loads(payload)
            except Exception:  # noqa: BLE001
                payload = None
        if not isinstance(payload, dict):
            return _ok(ok=False, error="no pack provided")
        return _ok(**community.import_pack(payload))
    return _ok(ok=False, error="unknown action")


@endpoint("notebook")
def _notebook(parts, q):
    if q.get("action") == "save":
        return _ok(**organise.save_notebook(
            q.get("name", ""), q.get("kind", ""), q.get("tag", ""),
            q.get("query", ""), q.get("id", "")))
    if q.get("action") == "delete":
        return _ok(**organise.delete_notebook(q.get("id", "")))
    if q.get("id"):
        return _ok(id=q["id"], notes=organise.notebook_notes(q["id"]))
    return _ok(notebooks=organise.notebooks())


@endpoint("passagelist")
def _passagelist(parts, q):
    act = q.get("action")
    if act == "delete":
        return _ok(**organise.delete_passage_list(q.get("id", "")))
    if act == "add":
        return _ok(**organise.add_passage(q.get("id", ""), q.get("key", ""),
                                          q.get("ref", ""), q.get("module", "")))
    if act == "remove":
        return _ok(**organise.remove_passage(q.get("item", "")))
    if act == "move":
        try:
            d = int(q.get("delta") or 1)
        except ValueError:
            d = 1
        return _ok(**organise.move_passage(q.get("item", ""), d))
    if act == "save":
        return _ok(**organise.save_passage_list(q.get("name", ""),
                                                q.get("note", ""), q.get("id", "")))
    if q.get("id"):
        return _ok(id=q["id"], items=organise.passage_items(q["id"]))
    return _ok(lists=organise.passage_lists())


@endpoint("search/template")
def _search_template(parts, q):
    if q.get("action") == "delete":
        return _ok(**organise.delete_template(q.get("id", "")))
    if q.get("action") == "save":
        return _ok(**organise.save_template(q.get("name", ""), q.get("query", ""),
                                            _obj(q.get("options"), {})))
    if q.get("action") == "gallery":
        return _ok(**organise.template_gallery())
    return _ok(templates=organise.templates())


@endpoint("charts")
def _charts(parts, q):
    return _ok(**organise.charts(q.get("kind", "type"), q.get("arg", "")))


@endpoint("search/browser")
def _search_browser(parts, q):
    return _ok(**organise.browser_query(_obj(q.get("spec"), {}) or {}))


# ------------------------------------------------------------------ genealogy
@endpoint("bible/chapter")
def _bible_chapter(parts, q):
    """Verses of one chapter of one module, in order, for copying/export."""
    mid = q.get("id") or ""
    book = q.get("book") or ""
    chapter = _bounded_int(q.get("chapter"), 0, low=1, high=150)
    if not mid or not book or not chapter:
        return {"ok": False, "error": "need id, book, chapter"}
    if library.get_installed(mid) is None:
        return {"ok": False, "error": "not installed"}
    if book not in canon.BOOK_BY_OSIS:
        return {"ok": False, "error": f"unknown book {book!r}"}
    rows = db.connect().execute(
        "SELECT verse, ref_label, text FROM unit "
        "WHERE module_id=? AND book=? AND chapter=? "
        "ORDER BY verse", (mid, book, chapter)).fetchall()
    verses = [{"verse": r["verse"], "ref": r["ref_label"], "text": (r["text"] or "").strip()}
              for r in rows]
    return {"ok": True, "module_id": mid, "book": book, "chapter": chapter,
            "verses": verses, "count": len(verses)}


@endpoint("bible/books")
def _bible_books(parts, q):
    """Which installed Bibles contain which books.

    Following a reference needs this.  Opening "Genesis 11:26" in the first Bible
    the catalogue happened to offer can land in a New Testament, which has no
    Genesis -- the reader then shows an empty pane and the link looks broken.
    """
    rows = db.connect().execute(
        "SELECT DISTINCT u.module_id, u.book FROM unit u JOIN module m"
        " ON m.id=u.module_id WHERE m.installed_at>0 AND m.type='Bible'"
        " AND u.book<>''").fetchall()
    books: dict = {}
    for r in rows:
        books.setdefault(r["module_id"], []).append(r["book"])
    for k in books:
        books[k].sort()
    return _ok(books=books)


# ------------------------------------------------------- original language
@endpoint("morph/facets")
def _morph_facets(parts, q):
    return _ok(**{"facets": morphq.facets(q.get("module_id", ""))})


@endpoint("morph/suggest")
def _morph_suggest(parts, q):
    return _ok(**morphq.suggest_lemmas(q.get("module_id", ""), q.get("q", "")))


@endpoint("morph/fields")
def _morph_fields(parts, q):
    return _ok(**morphq.search_fields(q.get("module_id", "")))


@endpoint("morph/decode")
def _morph_decode(parts, q):
    """One morphology code as a readable description."""
    return _ok(**morphq.morph_decode(q.get("code", "")))


@endpoint("morph/wordforms")
def _morph_wordforms(parts, q):
    """Every morphology code carried by one word (lemma or surface) in a module.

    Feeds the "word then @" morphology picker: type a lemma or
    surface form, press @, and pick the grammatical form you want to search.
    """
    try:
        limit = int(q.get("limit") or 20)
    except ValueError:
        limit = 20
    return _ok(**morphq.wordforms(q.get("module_id", ""), q.get("word", ""),
                                  limit=limit, ref=q.get("ref", "")))


@endpoint("morph/saved")
def _morph_saved(parts, q):
    """Library-backed named Morph Query documents."""
    import uuid
    conn = db.connect()
    action = q.get("action", "list")
    if action == "save":
        name = (q.get("name") or "").strip()[:120]
        try:
            query = json.loads(q.get("query") or "{}")
        except (TypeError, ValueError):
            return {"ok": False, "error": "That saved query is not valid JSON."}
        if not name or not isinstance(query, dict) or not isinstance(query.get("groups"), list):
            return {"ok": False, "error": "Give the query a name and include at least one word pattern."}
        if len(json.dumps(query, ensure_ascii=False)) > 100_000:
            return {"ok": False, "error": "That query is too large to save."}
        now = time.time()
        conn.execute(
            "INSERT INTO saved_morph_query(id,name,query_json,created_at,updated_at) "
            "VALUES(?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET "
            "query_json=excluded.query_json,updated_at=excluded.updated_at",
            (str(uuid.uuid4()), name, json.dumps(query, ensure_ascii=False), now, now))
        conn.commit()
        row = conn.execute("SELECT id,name,query_json,created_at,updated_at FROM saved_morph_query WHERE name=?", (name,)).fetchone()
        return _ok(saved=dict(row))
    if action == "delete":
        rid = q.get("id", "")
        conn.execute("DELETE FROM saved_morph_query WHERE id=?", (rid,))
        conn.commit()
        sync.tombstone(rid, "morph-query")
        return _ok()
    rows = conn.execute(
        "SELECT id,name,query_json,created_at,updated_at FROM saved_morph_query "
        "ORDER BY updated_at DESC,name COLLATE NOCASE").fetchall()
    return _ok(saved=[dict(r) for r in rows])


@endpoint("morph/pattern")
def _morph_pattern(parts, q):
    import json
    try:
        terms = json.loads(q.get("terms") or "[]")
        limit, offset = int(q.get("limit") or 100), int(q.get("offset") or 0)
    except (ValueError, TypeError):
        return {"ok": False, "error": "The morphology query could not be read."}
    return morphq.pattern(q.get("module_id", ""), terms, ref=q.get("ref", ""),
                          max_gap=q.get("max_gap", 0), boundary=q.get("boundary", "verse"),
                          search_field=q.get("search_field", ""),
                          limit=limit, offset=offset)


@endpoint("morph/query")
def _morph_query(parts, q):
    try:
        limit = int(q.get("limit") or 60)
        offset = int(q.get("offset") or 0)
    except ValueError:
        limit, offset = 60, 0
    allowed = ("pos", "gender", "number", "case", "degree", "state", "conjugation", "tense",
               "voice", "mood", "person", "participle", "scheme", "pos_particle")
    filters = {k: q[k] for k in allowed if q.get(k) and q.get(k) != "any"}
    return _ok(**morphq.query(limit=limit, offset=offset,
                              order=q.get("order") or "count", **filters))


@endpoint("morph/reverse")
def _morph_reverse(parts, q):
    try:
        limit = int(q.get("limit") or 40)
        offset = int(q.get("offset") or 0)
    except ValueError:
        limit, offset = 40, 0
    return _ok(**morphq.reverse_interlinear(
        q.get("num", ""), limit=limit, offset=offset,
        order=q.get("order") or "canonical", script=q.get("script") or "auto"))


@endpoint("morph/concordance")
def _morph_concordance(parts, q):
    try:
        limit = int(q.get("limit") or 60)
        offset = int(q.get("offset") or 0)
    except ValueError:
        limit, offset = 60, 0
    return _ok(**morphq.concordance(
        q.get("num", ""), limit=limit, offset=offset,
        module_id=q.get("module", ""),
        include_context=q.get("context", "1") not in ("0", "false")))


@endpoint("timeline/linked")
def _timeline_linked(parts, q):
    return _ok(**timeline.linked())


@endpoint("genealogy/summary")
def _genealogy_summary(parts, q):
    return _ok(**genealogy.summary())


@endpoint("genealogy/person")
def _genealogy_person(parts, q):
    return _ok(**genealogy.person(q.get("name", "")))


@endpoint("genealogy/ancestry")
def _genealogy_ancestry(parts, q):
    try:
        d = int(q.get("depth") or 16)
    except ValueError:
        d = 16
    return _ok(**genealogy.ancestry(q.get("name", ""), min(d, 40)))


@endpoint("genealogy/subtree")
def _genealogy_subtree(parts, q):
    try:
        d = int(q.get("depth") or 3)
    except ValueError:
        d = 3
    return _ok(**genealogy.subtree(q.get("name", ""), min(d, 6)))


@endpoint("guides/timeline")
def _guides_timeline(parts, q):
    return _ok(**timeline.timeline(kind=q.get("kind", ""),
                                  period=q.get("period", "")))


@endpoint("guides/biblefacts")
def _guides_biblefacts(parts, q):
    from gbible import biblefacts
    return _ok(**biblefacts.bible_facts())


@endpoint("guides/canon")
def _guides_canon(parts, q):
    return guides.canon_table(q.get("tradition", "66"),
                              q.get("v11n", "KJV"))


@endpoint("guides/canons")
def _guides_canons(parts, q):
    return _ok(charts=guides.canon_charts())


@endpoint("guides/harmony")
def _guides_harmony(parts, q):
    return _ok(**guides.harmony())


@endpoint("guides/parallels")
def _guides_parallels(parts, q):
    return _ok(**guides.ot_parallels())


@endpoint("guides/chapter")
def _guides_chapter(parts, q):
    return guides.chapter_guide(q.get("ref", ""))


@endpoint("guide/sections")
def _guide_sections(parts, q):
    return _ok(sections=guides.guide_sections(),
               defaults={k: v for k, v in guides.DEFAULT_GUIDES.items()})


@endpoint("guide/config")
def _guide_config(parts, q):
    import json as _j
    guide = q.get("guide", "passage")
    if q.get("action") == "set":
        secs = q.get("sections", [])
        if isinstance(secs, str):
            try:
                secs = _j.loads(secs)
            except Exception:  # noqa: BLE001
                secs = []
        return _ok(**guides.set_config(guide, secs))
    return _ok(guide=guide, sections=guides.get_config(guide))


@endpoint("guide/section")
def _guide_section(parts, q):
    import json as _j
    opts = q.get("opts", {})
    if isinstance(opts, str):
        try:
            opts = _j.loads(opts)
        except Exception:  # noqa: BLE001
            opts = {}
    opts = dict(opts or {})
    for k in ("limit", "offset", "sort", "collection"):
        if k in q:
            opts[k] = q[k]
    return _ok(**guides.run_section(q.get("section", ""), q.get("key", ""),
                                   opts))


@endpoint("guide/run")
def _guide_run(parts, q):
    return _ok(**guides.run_guide(q.get("guide", "passage"), q.get("key", "")))


@endpoint("guide/list")
def _guide_list(parts, q):
    return _ok(guides=guides.guide_list())


@endpoint("guide/create")
def _guide_create(parts, q):
    import json as _j
    name = q.get("name", "")
    secs = q.get("sections", [])
    if isinstance(secs, str):
        try:
            secs = _j.loads(secs)
        except Exception:  # noqa: BLE001
            secs = []
    return _ok(**guides.guide_create(name, secs))


@endpoint("guide/delete")
def _guide_delete(parts, q):
    return _ok(**guides.guide_delete(q.get("name", "")))


# ------------------------------------------------------------------ word study
# Bible Word Study: everything known about one word, from installed resources.
@endpoint("word-study")
def _word_study(parts, q):
    return _ok(**study.bible_word_study(
        num=q.get("num", ""), word=q.get("word", ""),
        module_id=q.get("module_id", ""),
        limit=int(q.get("limit") or 30)))


# ------------------------------------------------------------------ exegesis
# Exegetical Guide: detailed exegesis of a passage from installed resources.
@endpoint("exegetical-guide")
def _exegetical_guide(parts, q):
    return _ok(**study.exegetical_guide(
        q.get("ref", ""), span=int(q.get("span") or 3)))


# ------------------------------------------------------------------ factbook
# Factbook: everything known about a person, place, thing, or topic.
@endpoint("factbook")
def _factbook(parts, q):
    return _ok(**study.fact_guide(
        q.get("q", ""), per_section=int(q.get("per_section") or 8),
        lens=q.get("lens", "")))


# ------------------------------------------------------------------ sermon starter
# Sermon Starter Guide: sermon ideas, outlines, illustrations for a passage/topic.
@endpoint("sermon-starter")
def _sermon_starter(parts, q):
    return _ok(**study.sermon_starter(
        q.get("q", ""), limit=int(q.get("limit") or 10)))


# ------------------------------------------------------------------ Q&A
# Questions & Answers: community-curated Q&A about Bible passages/topics.
@endpoint("qa")
def _qa(parts, q):
    return _ok(**study.qa(
        q.get("q", ""), limit=int(q.get("limit") or 20)))


# ------------------------------------------------------------------ Bible Sense Lexicon
# Word sense disambiguation: which sense of a word is used in this passage.
@endpoint("sense-lexicon")
def _sense_lexicon(parts, q):
    return _ok(**study.sense_lexicon(
        q.get("q", ""), module_id=q.get("module_id", ""),
        limit=int(q.get("limit") or 10)))


# ------------------------------------------------------------------ Community Tags
# Community-sourced tags that can be shared across users.
@endpoint("community-tags")
def _community_tags(parts, q):
    return _ok(**study.community_tags(
        action=q.get("action", "list"),
        tag=q.get("tag", ""),
        module_id=q.get("module_id", ""),
        ref=q.get("ref", "")))


# ------------------------------------------------------------------ Personal Books
# Import user's own books (PDF, EPUB, text) as personal modules.
@endpoint("personal-books")
def _personal_books(parts, q):
    return _ok(**study.personal_books(
        action=q.get("action", "list"),
        path=q.get("path", ""),
        book_id=q.get("book_id", "")))


# ------------------------------------------------------------------ Courses
# Video/audio course player and course library.
@endpoint("courses")
def _courses(parts, q):
    return _ok(**study.courses(
        action=q.get("action", "list"),
        course_id=q.get("course_id", ""),
        lesson_id=q.get("lesson_id", ""),
        title=q.get("title", ""),
        description=q.get("description", ""),
        author=q.get("author", ""),
        lesson_title=q.get("lesson_title", ""),
        content=q.get("content", ""),
        video_url=q.get("video_url", ""),
        audio_url=q.get("audio_url", ""),
        completed=q.get("completed", "1")))


# ------------------------------------------------------------------ Draw on Screen
# Drawing annotation overlay on Bible text.
@endpoint("draw-on-screen")
def _draw_on_screen(parts, q):
    return _ok(**study.draw_on_screen(
        action=q.get("action", "list"),
        drawing_id=q.get("drawing_id", ""),
        title=q.get("title", ""),
        data=q.get("data", "")))


# ------------------------------------------------------------------ Print/Export
# Full print and export for passages, guides, searches.
@endpoint("print-export")
def _print_export(parts, q):
    return _ok(**study.print_export(
        action=q.get("action", "list"),
        content_type=q.get("content_type", ""),
        content_id=q.get("content_id", ""),
        format=q.get("format", "pdf")))


# ------------------------------------------------------------------ Info Tool
# Info tool: everything known about a passage/person/place.
@endpoint("info-tool")
def _info_tool(parts, q):
    return _ok(**study.info_tool(
        ref=q.get("ref", ""),
        module_id=q.get("module_id", "")))


# ------------------------------------------------------------------ Bibliography
# Bibliography generator: formatted citations for passages/modules.
@endpoint("bibliography")
def _bibliography(parts, q):
    return _ok(**study.bibliography(
        module_ids=_id_list(q.get("module_ids")),
        style=q.get("style", "sbl")))


# ------------------------------------------------------------------ Books Search
# Search inside books/modules.
@endpoint("books-search")
def _books_search(parts, q):
    return _ok(**study.books_search(
        q=q.get("q", ""),
        module_ids=_id_list(q.get("module_ids")),
        limit=int(q.get("limit") or 20) if str(q.get("limit") or "20").lstrip("-").isdigit() else 20,
        kind=q.get("type", "")))


# ------------------------------------------------------------------ Search Synopsis
# Search synopsis: overview of where results fall across books.
@endpoint("search-synopsis")
def _search_synopsis(parts, q):
    return _ok(**study.search_synopsis(
        q=q.get("q", ""),
        module_ids=_id_list(q.get("module_ids"))))


# ------------------------------------------------------------------ factbook search
# Factbook search: search the fact books by heading, for the Topics lens.
@endpoint("factbook-search")
def _factbook_search(parts, q):
    return _ok(**study.factbook_search(
        q=q.get("q", ""),
        module_ids=_id_list(q.get("module_ids")),
        limit=int(q.get("limit") or 30)))


# ------------------------------------------------------------------ Insights
# Insights: AI-style insights about a passage.
@endpoint("insights")
def _insights(parts, q):
    return _ok(**study.insights(
        ref=q.get("ref", ""),
        module_id=q.get("module_id", "")))


# ------------------------------------------------------------------ Sermon Import
# Import a sermon from text.
@endpoint("sermon-import")
def _sermon_import(parts, q):
    return _ok(**study.sermon_import(
        text=q.get("text", ""),
        title=q.get("title", ""),
        series=q.get("series", "")))


# ------------------------------------------------------------------ Sermon Documents
# View/manage sermon documents.
@endpoint("sermon-documents")
def _sermon_documents(parts, q):
    return _ok(**study.sermon_documents(
        sermon_id=q.get("sermon_id", "")))


# ------------------------------------------------------------------ Visual Copy
# Copy verse as an image.
@endpoint("visual-copy")
def _visual_copy(parts, q):
    return _ok(**study.visual_copy(
        ref=q.get("ref", ""),
        module_id=q.get("module_id", ""),
        style=q.get("style", "default")))


# ------------------------------------------------------------------ Confessional Documents
# Confessional documents: creeds, confessions, catechisms.
@endpoint("confessional-documents")
def _confessional_documents(parts, q):
    return _ok(**study.confessional_documents(
        doc_type=q.get("doc_type", ""),
        limit=_bounded_int(q.get("limit"), 20, low=1, high=200)))


# ------------------------------------------------------------------ Catholic Daily Readings / Topical Index
# Catholic daily readings / topical index.
@endpoint("catholic-daily-readings")
def _catholic_daily_readings(parts, q):
    return _ok(**study.catholic_daily_readings(
        date=q.get("date", ""),
        liturgical_season=q.get("liturgical_season", "")))


# ------------------------------------------------------------------ Popular Quotes
# Popular quotes: most-quoted Bible verses.
@endpoint("popular-quotes")
def _popular_quotes(parts, q):
    return _ok(**study.popular_quotes(
        limit=_bounded_int(q.get("limit"), 20, low=1, high=200),
        module_ids=_id_list(q.get("module_ids"))))




# ------------------------------------------------- streaming audio sources
@endpoint("audio/stream/preview")
def _audio_stream_preview(parts, q):
    from ... import audio_remote as _ar
    got = _ar.fetch_manifest(q.get("manifest", ""))
    if not got.get("ok"):
        return _ok(**got)
    data = got["data"]
    entries = _ar._entries(data)
    return _ok(ok=True, name=data.get("name", ""),
               license=data.get("license", data.get("rights", "")),
               author=data.get("author", ""), entries=len(entries),
               sample=[e["ref"] for e in entries[:8]])


@endpoint("audio/stream/register")
def _audio_stream_register(parts, q):
    from ... import audio_remote as _ar
    return _ok(**_ar.register(q.get("manifest", ""), q.get("name", ""),
                              q.get("license", ""), q.get("author", "")))


@endpoint("audio/stream/remove")
def _audio_stream_remove(parts, q):
    from ... import audio_remote as _ar
    return _ok(**_ar.remove(q.get("id", "")))


@endpoint("audio/local/list")
def _audio_local_list(parts, q):
    """Locally registered audio folders."""
    rows = db.connect().execute(
        "SELECT id,name,license,author,path,entries FROM module "
        "WHERE folder='local' ORDER BY name").fetchall()
    return _ok(items=[dict(r) for r in rows])


@endpoint("audio/stream/list")
def _audio_stream_list(parts, q):
    rows = db.connect().execute(
        "SELECT id,name,license,author,path,entries FROM module "
        "WHERE folder='remote' ORDER BY name").fetchall()
    return _ok(items=[dict(r) for r in rows])


