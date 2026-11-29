"""Type a transliteration, pick the original Greek or Hebrew word.

There is no keyboard bundled here.  Instead the inverse index is built from
the original-language words the reader's own library actually contains, using
the same transliterator as the Pronounce tool.  So `agape` finds `ἀγάπη` when
a tagged lexicon or New Testament is installed, and `shlvm` finds `שָׁלוֹם`
when a Hebrew resource is installed — without shipping a word list of our own.
"""

from __future__ import annotations

from . import canon, db


_CACHE: dict[tuple, dict[str, list[str]]] = {}


def _index(conn=None) -> dict[str, list[str]]:
    """Latin transliteration -> original spellings, from indexed lemmas."""
    conn = conn or db.connect()
    key = (db.GENERATION, str(db.db_path()))
    got = _CACHE.get(key)
    if got is None:
        got = {}
        seen = set()
        words: list[str] = []
        words += [r[0] for r in conn.execute(
            "SELECT DISTINCT value FROM marker WHERE kind='lemma'").fetchall()]
        # Tagged Hebrew Bibles store Strong's numbers as their lemma values,
        # so the Hebrew words themselves live in the unit text instead.
        words += [w for r in conn.execute(
            "SELECT text FROM unit WHERE module_id IN "
            "(SELECT id FROM module WHERE lang IN ('hbo','he','heb','grc') "
            "AND installed_at>0) LIMIT 30000").fetchall()
                  for w, _a, _b in db.words(r[0] or "")]
        for word in words:
            word = (word or "").strip()
            if not word or word in seen:
                continue
            seen.add(word)
            tr = canon.transliterate(word)
            if not tr.get("ok"):
                continue
            latin = db.fold(tr["transliteration"])
            if latin:
                got.setdefault(latin, []).append(word)
        for words in got.values():
            words.sort(key=lambda w: (len(w), w))
        if len(_CACHE) > 4:
            _CACHE.clear()
        _CACHE[key] = got
    return got


def suggest(q: str, *, limit: int = 12) -> dict:
    raw = (q or "").strip()
    if len(raw) < 2:
        return {"ok": True, "query": raw, "matches": []}
    # A query already in Greek or Hebrew needs no inverse lookup, but the
    # forward transliteration is still useful as a label.
    direct = canon.transliterate(raw)
    if direct.get("ok"):
        return {"ok": True, "query": raw, "script": direct["script"],
                "matches": [{"word": raw, "transliteration":
                             direct["transliteration"],
                             "script": direct["script"]}]}
    needle = db.fold(raw).replace("ʿ", "").replace("‛", "")
    index = _index()
    exact = [(k, v) for k, v in index.items() if k == needle]
    starts = [(k, v) for k, v in index.items() if k != needle and k.startswith(needle)]
    inside = [(k, v) for k, v in index.items()
              if k != needle and not k.startswith(needle) and needle in k]
    pairs = exact + starts + inside
    if not pairs:
        # Hebrew pointing is dropped by the transliterator, so `elohim` does
        # not spell the indexed `elhim`.  A devowelled fallback is a last
        # resort only; it never overrides an ordinary spelling match.
        bare = "".join(c for c in needle if c not in "aeiouy")
        if bare and bare != needle:
            pairs = [(k, v) for k, v in index.items()
                     if bare in "".join(c for c in k if c not in "aeiouy")]
    out = []
    for _key, words in pairs:
        for word in words:
            tr = canon.transliterate(word)
            out.append({"word": word, "transliteration": tr.get("transliteration", ""),
                        "script": tr.get("script", "")})
            if len(out) >= limit:
                return {"ok": True, "query": raw, "matches": out}
    return {"ok": True, "query": raw, "matches": out}
