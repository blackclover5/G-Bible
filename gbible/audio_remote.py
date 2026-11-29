"""Streaming audio Bibles from an HTTPS manifest.

G-Bible bundles no recordings and makes no claim to any publisher's audio.
A reader points it at a JSON manifest they trust, and the URLs in that manifest
become playable through the same reader and verse-following UI as local audio.
An optional `transcript` string per entry is shown beside the player, so a
recording can be read as well as heard. For time-synced captions, add a
`transcript_cues` array of `{"time": seconds, "text": "line"}` objects; the
active line is highlighted as the recording plays.

Manifest shape (either form is accepted)::

    {"name": "KJV audio", "license": "Public domain", "author": "...",
     "entries": [{"ref": "John 3:16", "url": "https://.../john-3-16.mp3",
                   "name": "KJV recording", "transcript": "For God so loved..."}, ...]}

or a flat ``{"John 3:16": "https://...", ...}`` object with name/license passed
to the register call.
"""

from __future__ import annotations

import json
import math
import re
import time
import urllib.parse
import urllib.request

from . import canon, db, taxonomy, webresearch

MAX_MANIFEST = 4 * 1024 * 1024


def public_https(url: str) -> bool:
    """Only a standard-port https URL on a public host is acceptable.

    A local-first app must not become a proxy for internal services, so
    private, loopback and link-local addresses and credentials in URLs are
    refused.
    """
    try:
        u = urllib.parse.urlsplit(str(url or ""))
        port = u.port
    except ValueError:
        return False
    if u.scheme.lower() != "https" or u.username or u.password:
        return False
    if port not in (None, 443):
        return False
    host = (u.hostname or "").lower().rstrip(".")
    return bool(host and webresearch._public_ips(host))


def _fetch_public(url: str, max_bytes: int) -> bytes:
    host = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
    if not webresearch._public_ips(host):
        raise ValueError("that address is not a public website")
    # No proxy and no redirects: neither may move the request to an internal host.
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), webresearch._NoRedirect())
    req = urllib.request.Request(url, headers={"User-Agent": "G-Bible/1.0"})
    with opener.open(req, timeout=25) as resp:
        if (urllib.parse.urlsplit(resp.geturl()).hostname or "").lower().rstrip(".") != host:
            raise ValueError("the source redirected elsewhere")
        return resp.read(max_bytes + 1)


def fetch_manifest(url: str) -> dict:
    if not public_https(url):
        return {"ok": False, "error": "The manifest must be a public https:// URL."}
    try:
        raw = _fetch_public(url, MAX_MANIFEST)
    except Exception as e:                                # noqa: BLE001
        return {"ok": False, "error": f"Could not read the manifest: {e}"}
    if len(raw) > MAX_MANIFEST:
        return {"ok": False, "error": "The manifest is too large."}
    try:
        data = json.loads(raw.decode("utf-8-sig", "replace"))
    except (ValueError, TypeError):
        return {"ok": False, "error": "The manifest is not valid JSON."}
    if not isinstance(data, dict):
        return {"ok": False, "error": "The manifest must be a JSON object."}
    return {"ok": True, "data": data}


MAX_TRANSCRIPT = 20_000
MAX_TRANSCRIPT_CUES = 1_000


def clean_transcript_cues(raw) -> list[dict] | None:
    """Validate timestamped caption lines; return None for absent/bad input."""
    if raw is None:
        return None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (ValueError, TypeError):
            return None
    if not isinstance(raw, list):
        return None
    out = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        try:
            when = float(row.get("time", row.get("t", 0)))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(when) or when < 0 or when > 86_400:
            continue
        text = str(row.get("text") or row.get("line") or "")[:2_000]
        if not text.strip():
            continue
        out.append({"time": round(when, 3), "text": text})
    out.sort(key=lambda r: r["time"])
    return out[:MAX_TRANSCRIPT_CUES]


def _entries(data: dict) -> list[dict]:
    raw = data.get("entries")
    if isinstance(raw, list):
        rows = raw
    elif isinstance(raw, dict):
        rows = [{"ref": k, "url": v} for k, v in raw.items()]
    else:
        rows = [{"ref": k, "url": v} for k, v in data.items()
                if isinstance(v, str) and public_https(v)]
    out = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        ref = str(r.get("ref") or r.get("reference") or "").strip()
        url = str(r.get("url") or r.get("file") or "").strip()
        if not ref or not public_https(url):
            continue
        out.append({"ref": ref, "url": url, "name": str(r.get("name") or ref),
                    "transcript": str(r.get("transcript") or "")[:MAX_TRANSCRIPT],
                    "transcript_cues": clean_transcript_cues(
                        r.get("transcript_cues")) or []})
    return out


def _register(entries: list[dict], title: str, lic: str, author: str,
              source: str) -> dict:
    """Shared writer for a manifest registration and a catalogue pick."""
    if not entries:
        return {"ok": False, "error": "No playable entries were supplied."}
    if not all(public_https(e.get("url", "")) for e in entries):
        return {"ok": False, "error": "Every recording must be a public https:// URL."}
    title = (title or "Streaming audio").strip()
    lic = (lic or "").strip()
    personal = lic.lower() in ("personal", "own", "private", "personal copy")
    stored_lic = "Personal copy" if personal else (taxonomy.normalise_license(lic) or lic)
    if not personal:
        ok, why = taxonomy.redistributable({"license": lic})
        if not ok:
            return {"ok": False, "error":
                    f"“{lic}” is not freely redistributable: {why}. "
                    "If this is your own recording, say “Personal copy”."}
    author = (author or "").strip()

    mid = "remote-audio-" + re.sub(r"[^a-z0-9]+", "-",
                                   title.lower()).strip("-")[:24]
    conn = db.connect()
    now = time.time()
    conn.execute(
        "INSERT OR REPLACE INTO module(id,name,abbrev,type,subject,lang,"
        "license,rights,author,description,format,folder,path,installed_at,"
        "size_bytes,entries,has_notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0)",
        (mid, title, title[:4], "Audio", "Audio", "eng", stored_lic,
         stored_lic, author, "Streaming audio from " + source,
         "remote-audio", "remote", source, now, 0, len(entries)))
    conn.execute("DELETE FROM unit WHERE module_id=?", (mid,))
    db.bump_generation()
    for i, e in enumerate(entries):
        rr = canon.parse_ref(e["ref"])
        first = next(iter(rr.refs()), None) if rr else None
        book = first.book if first else ""
        chapter = first.chapter if first else 0
        verse = first.verse if first else 0
        conn.execute(
            "INSERT OR REPLACE INTO unit(module_id,key,ord,ref_label,book,"
            "chapter,verse,text,extra) VALUES(?,?,?,?,?,?,?,?,?)",
            (mid, e["ref"], i, e["ref"], book, chapter, verse, "",
             json.dumps({"file": e["url"], "bytes": 0, "name": e["name"],
                         "transcript": e.get("transcript", ""),
                         "transcript_cues": e.get("transcript_cues", [])})))
    conn.commit()
    return {"ok": True, "id": mid, "name": title, "entries": len(entries),
            "license": stored_lic, "manifest": source,
            "note": "Recordings stream from the source you supplied; G-Bible "
                    "copies nothing and hosts nothing."}


def remove(module_id: str) -> dict:
    conn = db.connect()
    row = conn.execute("SELECT folder FROM module WHERE id=?", (module_id,)).fetchone()
    if row is None or row["folder"] != "remote":
        return {"ok": False, "error": "not a registered streaming audio module"}
    conn.execute("DELETE FROM unit WHERE module_id=?", (module_id,))
    conn.execute("DELETE FROM pane WHERE module_id=?", (module_id,))
    conn.execute("DELETE FROM module WHERE id=?", (module_id,))
    conn.execute("DELETE FROM store_item WHERE id=?", (module_id,))
    conn.commit()
    db.bump_generation()
    return {"ok": True, "removed": module_id}


def register(manifest_url: str, name: str = "", license_: str = "",
             author: str = "") -> dict:
    got = fetch_manifest(manifest_url)
    if not got.get("ok"):
        return got
    data = got["data"]
    entries = _entries(data)
    lic = (license_ or data.get("license") or data.get("rights") or "").strip()
    if not lic:
        return {"ok": False, "error":
                "A licence is required. State it in the manifest or in the form."}
    return _register(entries, name or data.get("name") or "Streaming audio",
                     lic, author or data.get("author") or "", manifest_url)


_COMMONS = "https://commons.wikimedia.org/w/api.php"


def catalogue(q: str, *, limit: int = 20) -> dict:
    """Freely licensed audio from Wikimedia Commons.

    This is a catalogue, not a bundled source: every item keeps the licence
    Wikimedia declares, and nothing is copied into the app or the library.
    """
    query = (q or "").strip()
    if len(query) < 2:
        return {"ok": True, "items": []}
    params = urllib.parse.urlencode({
        "action": "query", "generator": "search",
        "gsrsearch": "filetype:audio " + query,
        "gsrnamespace": 6, "gsrlimit": max(1, min(40, limit)),
        "prop": "imageinfo", "iiprop": "url|extmetadata", "format": "json",
    })
    try:
        req = urllib.request.Request(_COMMONS + "?" + params,
                                     headers={"User-Agent": "G-Bible/1.0 (local study app)"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read(MAX_MANIFEST).decode("utf-8", "replace"))
    except Exception as e:                            # noqa: BLE001
        return {"ok": False, "error": f"Could not read the audio catalogue: {e}"}
    items = []
    for page in (data.get("query", {}).get("pages", {}) or {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        url = str(info.get("url") or "")
        if not public_https(url):
            continue
        license_ = str(meta.get("LicenseShortName", {}).get("value") or "").strip()
        if not license_:
            continue
        low = license_.lower()
        if not any(x in low for x in ("public domain", "cc0", "pd-", "cc by")):
            continue
        title = str(page.get("title") or "").replace("File:", "")
        author = re.sub(r"<[^>]+>", "", str(
            meta.get("Artist", {}).get("value") or "")).strip()[:120]
        # Guess a passage from the filename so the recording has a place in
        # the reader.  A book-level ref is honest: a whole-book recording has
        # no verse timings unless the file carries a cue sheet.
        ref = ""
        for word in re.findall(r"[A-Za-z1-3]+", title):
            b = canon.lookup_book(word)
            if b:
                ref = b.name
                break
        items.append({"title": title, "url": url, "license": license_,
                      "author": author, "ref": ref or query})
    return {"ok": True, "items": items[:limit], "source": "Wikimedia Commons"}
