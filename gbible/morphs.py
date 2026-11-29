"""Authoritative morphology tag schemas, decoded into one shared vocabulary.

G-Bible does not ship Logos's tagged resources, but it can speak Logos's
grammatical vocabulary.  This module is the single place where a raw tag is
turned into grammatical features.  Every table below comes from a published
schema, not from guessing at letter positions:

* **OSHB Hebrew** — Open Scriptures' published "Hebrew Morphology Codes":
  https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html
* **MACULA Greek** — derived from the `morph` column of the MACULA SBLGNT TSV
  cross-checked against its explicit `tense`/`voice`/`mood`/`person`/`number`/
  `gender`/`case` columns (1,055 distinct codes in the shipped table).
* **Robinson Greek** — the prefixed KJV tags, same positional family as MACULA.
* **Logos Greek Morphology** — Faithlife's published positional scheme, so a
  resource tagged in that scheme decodes correctly if a reader brings one in.
* **strongMorph** — Strong's numeric morphology codes; the schema is numeric
  and opaque, so the number is preserved rather than mis-parsed as Hebrew.

The canonical feature values deliberately match Logos's spelling (nominative,
aorist, middle/passive, future-perfect, ...), with the Hebrew categories
(state, conjugation/stem) added.  That is what lets `morph:` search ask one
grammatical question across every tagged resource in the library.
"""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

# ---------------------------------------------------------------- vocabulary

#: Canonical feature values.  These are the vocabulary the UI, search and
#: grammar views share; scheme-specific letters are translated into them once,
#: here, instead of once per feature.
CANONICAL = {
    "pos": {
        "noun": "noun", "verb": "verb", "adjective": "adjective",
        "adverb": "adverb", "article": "article", "pronoun": "pronoun",
        "conjunction": "conjunction", "preposition": "preposition",
        "particle": "particle", "interjection": "interjection",
        "indeclinable": "indeclinable", "numeral": "numeral",
        "suffix": "suffix",
    },
    "case": {
        "nominative": "nominative", "genitive": "genitive",
        "dative": "dative", "accusative": "accusative", "vocative": "vocative",
    },
    "number": {
        "singular": "singular", "plural": "plural", "dual": "dual",
    },
    "gender": {
        "masculine": "masculine", "feminine": "feminine", "neuter": "neuter",
        "common": "common", "both": "both",
    },
    "degree": {
        "positive": "positive", "comparative": "comparative",
        "superlative": "superlative", "other": "other",
    },
    "state": {
        "absolute": "absolute", "construct": "construct",
        "determined": "determined", "emphatic": "determined",
    },
    "tense": {
        "perfect": "perfect", "sequential perfect": "sequential perfect",
        "imperfect": "imperfect", "sequential imperfect": "sequential imperfect",
        "wayyiqtol": "sequential imperfect", "cohortative": "cohortative",
        "jussive": "jussive", "imperative": "imperative",
        "participle": "participle", "infinitive": "infinitive",
        "infinitive absolute": "infinitive absolute",
        "infinitive construct": "infinitive construct",
        "present": "present", "future": "future",
        "future perfect": "future perfect", "aorist": "aorist",
        "pluperfect": "pluperfect",
    },
    "voice": {
        "active": "active", "middle": "middle", "passive": "passive",
        "middle/passive": "middle/passive",
    },
    "mood": {
        "indicative": "indicative", "imperative": "imperative",
        "subjunctive": "subjunctive", "optative": "optative",
        "infinitive": "infinitive", "participle": "participle",
    },
    "person": {
        "first": "first", "second": "second", "third": "third",
    },
}

#: Keys a reader may filter on.  `raw` is kept for display but is not a stable
#: grammatical feature, so it is deliberately absent; `stem` is included because
#: the derived stem (Qal, Piel, Hiphil, …) is a meaningful search key.
FILTER_KEYS = (
    "pos", "gender", "number", "case", "degree", "state", "conjugation",
    "conjugation_type", "tense", "voice", "mood", "person", "participle",
    "pronoun_type", "conjunction_type", "particle_type", "indeclinable_type",
    "pos_particle", "scheme", "stem",
)

#: Values accepted in addition to the canonical spelling (search aliases).
ALIASES = {
    "person": {"1": "first", "2": "second", "3": "third"},
    "number": {"s": "singular", "p": "plural", "d": "dual"},
    "gender": {"m": "masculine", "f": "feminine", "n": "neuter",
               "b": "both", "c": "common"},
    "case": {"n": "nominative", "g": "genitive", "d": "dative",
             "a": "accusative", "v": "vocative"},
    "voice": {"a": "active", "m": "middle", "p": "passive",
              "e": "middle/passive", "u": "middle/passive"},
    "mood": {"i": "indicative", "s": "subjunctive", "o": "optative",
             "m": "imperative", "n": "infinitive", "p": "participle"},
    "pos": {"n": "noun", "v": "verb", "a": "adjective", "c": "conjunction",
            "d": "adverb", "p": "preposition", "t": "article",
            "adj": "adjective", "adv": "adverb", "det": "article"},
    "tense": {"p": "present", "i": "imperfect", "f": "future", "a": "aorist",
              "r": "perfect", "l": "pluperfect", "t": "future perfect",
              "x": "perfect", "y": "pluperfect"},
    "state": {"a": "absolute", "c": "construct", "d": "determined",
              "e": "determined"},
    "degree": {"c": "comparative", "s": "superlative", "o": "other"},
    "scheme": {
        "osbh": "oshb", "open scriptures": "oshb",
        "robinson greek": "robinson", "strongs": "strongmorph",
        "strongs morphology": "strongmorph", "macula greek": "macula",
        "proiel greek": "proiel", "logos greek": "logos",
        "logos greek morphology": "logos",
    },
}

SCHEME_LABELS = {
    "oshb": "OSHB (Open Scriptures Hebrew)",
    "robinson": "Robinson Greek",
    "strongmorph": "strongMorph (Strong's)",
    "macula": "MACULA Greek",
    "proiel": "PROIEL Greek",
    "logos": "Logos Greek Morphology",
}


def scheme_label(scheme: str) -> str:
    """A readable name for a scheme id, used by every UI surface."""
    return SCHEME_LABELS.get((scheme or "").lower(), scheme or "Unknown")


def normalise(key: str, value) -> str:
    """Fold a filter value to its canonical spelling."""
    text = str(value).strip()
    low = text.lower()
    low = low.replace("_", " ").replace("-", " ")
    low = ALIASES.get(key, {}).get(low, low)
    table = CANONICAL.get(key)
    if table:
        if low in table:
            return table[low]
        for canon in table:
            if low == canon.lower():
                return canon
    return text


# -------------------------------------------------------------- OSHB tables
# From https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html

OSHB_POS = {
    "A": "adjective", "C": "conjunction", "D": "adverb", "N": "noun",
    "P": "pronoun", "R": "preposition", "S": "suffix", "T": "particle",
    "V": "verb",
}

OSHB_HEBREW_STEM = {
    "q": "qal", "N": "niphal", "p": "piel", "P": "pual", "h": "hiphil",
    "H": "hophal", "t": "hithpael", "o": "polel", "O": "polal",
    "r": "hithpolel", "m": "poel", "M": "poal", "k": "palel", "K": "pulal",
    "Q": "qal passive", "l": "pilpel", "L": "polpal", "f": "hithpalpel",
    "D": "nithpael", "j": "pealal", "i": "pilel", "u": "hothpaal",
    "c": "tiphil", "v": "hishtaphel", "w": "nithpalel", "y": "nithpoel",
    "z": "hithpoel",
}
OSHB_ARAMAIC_STEM = {
    "q": "peal", "Q": "peil", "u": "hithpeel", "p": "pael", "P": "ithpaal",
    "M": "hithpaal", "a": "aphel", "h": "haphel", "s": "saphel",
    "e": "shaphel", "H": "hophal", "i": "ithpeel", "t": "hishtaphel",
    "v": "ishtaphel", "w": "hithaphel", "o": "polel", "z": "ithpoel",
    "r": "hithpolel", "f": "hithpalpel", "b": "hephal", "c": "tiphel",
    "m": "poel", "l": "palpel", "L": "ithpalpel", "O": "ithpolel",
    "G": "ittaphal",
}
#: Verb *conjugation type* (the letter after the stem), not the tense in the
#: Greek sense.  Expanded to canonical tense/mood so the two languages can be
#: searched with the same feature names.
OSHB_VERB_TYPE = {
    "p": ("perfect", None), "q": ("sequential perfect", None),
    "i": ("imperfect", None), "w": ("sequential imperfect", None),
    "h": ("cohortative", None), "j": ("jussive", None),
    "v": ("imperative", "imperative"), "r": ("participle", "participle"),
    "s": ("participle", "participle"), "a": ("infinitive absolute", "infinitive"),
    "c": ("infinitive construct", "infinitive"),
}
OSHB_NOUN_TYPE = {"c": "common", "g": "gentilic", "p": "proper name"}
OSHB_ADJ_TYPE = {"a": "adjective", "c": "cardinal number",
                 "g": "gentilic", "o": "ordinal number"}
OSHB_PRONOUN_TYPE = {"d": "demonstrative", "f": "indefinite",
                     "i": "interrogative", "p": "personal", "r": "relative"}
OSHB_PARTICLE_TYPE = {
    "a": "affirmation", "d": "definite article", "e": "exhortation",
    "i": "interrogative", "j": "interjection", "m": "demonstrative",
    "n": "negative", "o": "direct object marker", "r": "relative",
}
OSHB_SUFFIX_TYPE = {"d": "directional he", "h": "paragogic he",
                    "n": "paragogic nun", "p": "pronominal"}
OSHB_GENDER = {"b": "both", "c": "common", "f": "feminine", "m": "masculine"}
OSHB_NUMBER = {"d": "dual", "p": "plural", "s": "singular"}
OSHB_STATE = {"a": "absolute", "c": "construct", "d": "determined"}
OSHB_PERSON = {"1": "first", "2": "second", "3": "third"}

# ------------------------------------------------------------ Greek tables
# MACULA: derived from the TSV's own feature columns.  Letter conflicts in
# that data (E/D/N all occur as "middle") are resolved to the majority value.
GREEK_CASE = {"N": "nominative", "G": "genitive", "D": "dative",
              "A": "accusative", "V": "vocative"}
GREEK_NUMBER = {"S": "singular", "P": "plural", "D": "dual"}
GREEK_GENDER = {"M": "masculine", "F": "feminine", "N": "neuter"}
GREEK_DEGREE = {"C": "comparative", "S": "superlative", "O": "other"}

MACULA_POS = {
    "A": "adjective", "ADV": "adverb", "C": "pronoun", "COND": "conjunction",
    "CONJ": "conjunction", "D": "pronoun", "F": "pronoun", "HEB": "particle",
    "ARAM": "particle", "I": "pronoun", "INJ": "interjection", "K": "pronoun",
    "N": "noun", "P": "pronoun", "PREP": "preposition", "PRT": "particle",
    "Q": "pronoun", "R": "pronoun", "S": "adjective", "T": "article",
    "V": "verb", "X": "pronoun",
}
MACULA_PRONOUN_TYPE = {
    "D": "demonstrative", "F": "personal", "I": "interrogative",
    "K": "relative", "P": "personal", "Q": "interrogative",
    "R": "relative", "S": "possessive", "X": "indefinite",
}
MACULA_TENSE = {
    "A": "aorist", "F": "future", "I": "imperfect", "L": "pluperfect",
    "P": "present", "R": "perfect",
}
MACULA_VOICE = {
    "A": "active", "D": "middle", "E": "middle", "M": "middle",
    "N": "middle", "O": "passive", "P": "passive",
}
MACULA_MOOD = {
    "I": "indicative", "M": "imperative", "N": "infinitive",
    "O": "optative", "P": "participle", "S": "subjunctive",
}
MACULA_SUBTYPE = {"I": "indefinite", "N": "negative"}
MACULA_IRREGULAR = {
    "PRI": "proper name (indeclinable)", "OI": "indeclinable",
}

# Logos Greek Morphology — Faithlife's published positional scheme.
LOGOS_POS = {
    "A": "adjective", "J": "adjective", "N": "noun", "D": "article",
    "R": "pronoun", "V": "verb", "C": "conjunction", "B": "adverb",
    "T": "particle", "P": "preposition", "I": "interjection", "X": "indeclinable",
}
LOGOS_TENSE = {
    "P": "present", "I": "imperfect", "F": "future", "T": "future perfect",
    "A": "aorist", "R": "perfect", "L": "pluperfect",
}
LOGOS_VOICE = {
    "A": "active", "M": "middle", "P": "passive", "U": "middle/passive",
}
LOGOS_MOOD = {
    "I": "indicative", "M": "imperative", "S": "subjunctive",
    "O": "optative", "N": "infinitive", "P": "participle",
}
LOGOS_PRONOUN_TYPE = {
    "R": "relative", "C": "reciprocal", "D": "demonstrative",
    "K": "correlative", "I": "interrogative", "X": "indefinite",
    "F": "reflexive", "S": "possessive", "P": "personal",
}
LOGOS_CONJUNCTION_TYPE = {"L": "logical", "A": "adverbial", "S": "substantival"}
LOGOS_PARTICLE_TYPE = {
    "C": "conditional", "K": "correlative", "E": "emphatic",
    "X": "indefinite", "I": "interrogative", "N": "negative",
    "P": "place", "S": "superlative",
}
LOGOS_INDECLINABLE_TYPE = {
    "L": "letter", "P": "proper noun", "N": "numeral",
    "F": "foreign word", "O": "other",
}

# Robinson tags in the KJV use the same positional family as MACULA but with
# spelled-out tokens as well as letters.  Unify the two where they agree.
ROBINSON_POS = dict(MACULA_POS)
ROBINSON_POS.update({
    "ART": "article", "DEF": "article", "ADJ": "adjective", "ADV": "adverb",
    "NUM": "numeral", "PRON": "pronoun", "N-P": "noun", "NPR": "noun",
    "INTJ": "interjection", "PART": "particle",
})
ROBINSON_TENSE = dict(MACULA_TENSE)
ROBINSON_TENSE.update({"X": "perfect", "Y": "pluperfect", "T": "future perfect"})
ROBINSON_VOICE = dict(MACULA_VOICE)
ROBINSON_VOICE.update({"E": "middle/passive", "U": "middle/passive"})
ROBINSON_MOOD = dict(MACULA_MOOD)


# ------------------------------------------------------------ scheme detection

_PREFIXES = (
    ("robinson:", "robinson"), ("strongmorph:", "strongmorph"),
    ("macula:", "macula"), ("proiel:", "proiel"), ("logos:", "logos"),
)
_GREEK_SHAPE = re.compile(r"^[A-Z]{1,4}(?:-[A-Z0-9-]+)*$")
_HEBREW_SHAPE = re.compile(r"^[HA][A-Z]")
#: Spelled-out MACULA tokens that begin with A/H but are not OSHB language
#: prefixes (``A`` = Aramaic, ``H`` = Hebrew in OSHB).
_GREEK_WORDS = {
    "ADV", "CONJ", "COND", "PREP", "PRT", "INJ", "ARAM", "HEB",
    "ADJ", "ART", "NUM", "PRON", "DEF", "INTJ", "PART",
}


def detect_scheme(code: str) -> str:
    """Name the tagging scheme a raw code belongs to.

    Prefixes are authoritative.  Bare codes are classified by shape: OSHB is a
    contiguous letter string with a leading language letter and ``/`` parts;
    Greek is a POS token followed by hyphens.  A bare Greek code is treated as
    MACULA (the scheme our resources actually use) unless it carries a marker
    that only Logos's own scheme has.
    """
    raw = (code or "").strip()
    low = raw.lower()
    for prefix, name in _PREFIXES:
        if low.startswith(prefix):
            return name
    if not raw:
        return ""
    # OSHB uses ``/`` between components, never a hyphen; a hyphen therefore
    # marks a Greek tag even when it begins with A (``ADV-I``, ``A-NSF-S``).
    if _GREEK_SHAPE.match(raw) and ("-" in raw or raw.upper() in _GREEK_WORDS):
        if raw.upper().startswith("J-") or re.search(r"-U", raw) \
                or re.match(r"^RP-", raw) or re.match(r"^C[LAS]", raw):
            return "logos"
        return "macula"
    if _HEBREW_SHAPE.match(raw):
        return "oshb"
    if _GREEK_SHAPE.match(raw):
        return "macula"
    # Strong's numeric tags without the documented prefix.
    if re.match(r"^[TG]\d{3,5}$", raw, re.I):
        return "strongmorph"
    return ""


def strip_scheme(code: str) -> tuple[str, str]:
    """Return ``(scheme, body)`` with any scheme prefix removed."""
    raw = (code or "").strip()
    low = raw.lower()
    for prefix, name in _PREFIXES:
        if low.startswith(prefix):
            return name, raw[len(prefix):].strip()
    return "", raw


# ------------------------------------------------------------------ decoders

def _blank(code: str, scheme: str) -> dict:
    """One feature record.  Every key is always present so callers can compare."""
    return {
        "raw": code, "scheme": scheme, "pos": None, "pos_label": "",
        "gender": None, "number": None, "case": None, "degree": None,
        "state": None, "conjugation": None, "conjugation_type": None,
        "tense": None, "voice": None, "mood": None, "person": None,
        "participle": None, "particles": [], "pronoun_type": None,
        "conjunction_type": None, "particle_type": None,
        "indeclinable_type": None, "stem": None, "language": None,
    }


def _cn(key: str, value) -> str | None:
    """Canonise a decoded value, returning None when it is not a real feature."""
    if not value:
        return None
    return normalise(key, value)


def _decode_oshb(f: dict, body: str) -> dict:
    """Decode an OSHB / Andersen-Forbes style tag from its published schema."""
    lang = body[:1]
    if lang in ("H", "A"):
        f["language"] = "Hebrew" if lang == "H" else "Aramaic"
        body = body[1:]
    parts = [p for p in body.split("/") if p]
    if not parts:
        return f
    stems = OSHB_HEBREW_STEM if lang != "A" else OSHB_ARAMAIC_STEM

    # Head = the component carrying the inflection (noun, verb, adjective or
    # pronoun).  Earlier components are attached prefixes; a trailing S... is
    # a pronominal suffix.  Particle-only tags have no head and use the last.
    head_at = next((i for i, p in enumerate(parts)
                    if p[:1] in ("N", "V", "A", "P")), None)
    if head_at is None:
        head_at = len(parts) - 1
    head = parts[head_at]

    for p in parts[:head_at]:
        kind = p[:1]
        pos = OSHB_POS.get(kind)
        if not pos:
            continue
        detail = ""
        if kind == "T" and len(p) > 1:
            detail = OSHB_PARTICLE_TYPE.get(p[1], "")
        elif kind == "R" and len(p) > 1:
            detail = OSHB_NOUN_TYPE.get(p[1], "")
        elif kind in ("C", "D"):
            detail = p[1:] or ""
        f["particles"].append(detail or pos)
    for p in parts[head_at + 1:]:
        if p[:1] == "S":
            # A pronominal suffix on the head: `Sp3ms` is "his ...".  Keep its
            # person/gender/number rather than inventing a participle (the
            # old letter-position decoder read the p as a piel participle).
            rest = p[1:]
            if rest[:1] in OSHB_SUFFIX_TYPE:
                f["particle_type"] = OSHB_SUFFIX_TYPE[rest[0]]
                rest = rest[1:]
            if rest[:1] in OSHB_PERSON:
                # Only person is promoted: gender/number belong to the head,
                # and a suffix that disagrees must not overwrite them.
                f["person"] = _cn("person", OSHB_PERSON[rest[0]])
            f["particles"].append(f["particle_type"] or "pronominal suffix")
        elif p[:1] in OSHB_POS:
            f["particles"].append(OSHB_POS[p[:1]])

    kind = head[:1]
    pos = OSHB_POS.get(kind)
    if not pos:
        f["stem"] = head or None
        return f
    f["pos"] = pos
    f["pos_label"] = pos
    rest = head[1:]

    if kind == "N":
        if rest[:1] in OSHB_NOUN_TYPE:
            f["stem"] = OSHB_NOUN_TYPE[rest[0]]
            rest = rest[1:]
        if rest[:1] in OSHB_GENDER:
            f["gender"] = _cn("gender", OSHB_GENDER[rest[0]]); rest = rest[1:]
        if rest[:1] in OSHB_NUMBER:
            f["number"] = _cn("number", OSHB_NUMBER[rest[0]]); rest = rest[1:]
        if rest[:1] in OSHB_STATE:
            f["state"] = _cn("state", OSHB_STATE[rest[0]]); rest = rest[1:]
    elif kind == "A":
        if rest[:1] in OSHB_ADJ_TYPE:
            f["stem"] = OSHB_ADJ_TYPE[rest[0]]
            rest = rest[1:]
        if rest[:1] in OSHB_GENDER:
            f["gender"] = _cn("gender", OSHB_GENDER[rest[0]]); rest = rest[1:]
        if rest[:1] in OSHB_NUMBER:
            f["number"] = _cn("number", OSHB_NUMBER[rest[0]]); rest = rest[1:]
        if rest[:1] in OSHB_STATE:
            f["state"] = _cn("state", OSHB_STATE[rest[0]]); rest = rest[1:]
    elif kind == "V":
        if rest[:1] in stems:
            f["conjugation"] = stems[rest[0]]
            rest = rest[1:]
        if rest[:1] in OSHB_VERB_TYPE:
            verb_type = rest[0]
            tense, mood = OSHB_VERB_TYPE[verb_type]
            f["conjugation_type"] = tense
            f["tense"] = _cn("tense", tense)
            f["mood"] = _cn("mood", mood)
            if mood == "participle":
                f["participle"] = ("active participle" if verb_type == "r"
                                   else "passive participle")
            rest = rest[1:]
        if rest[:1] in OSHB_PERSON:
            f["person"] = _cn("person", OSHB_PERSON[rest[0]])
            rest = rest[1:]
        if rest[:1] in OSHB_GENDER:
            f["gender"] = _cn("gender", OSHB_GENDER[rest[0]]); rest = rest[1:]
        if rest[:1] in OSHB_NUMBER:
            f["number"] = _cn("number", OSHB_NUMBER[rest[0]]); rest = rest[1:]
        if rest[:1] in OSHB_STATE:
            f["state"] = _cn("state", OSHB_STATE[rest[0]]); rest = rest[1:]
    elif kind == "P":
        if rest[:1] in OSHB_PRONOUN_TYPE:
            f["pronoun_type"] = OSHB_PRONOUN_TYPE[rest[0]]
            rest = rest[1:]
        if rest[:1] in OSHB_PERSON:
            f["person"] = _cn("person", OSHB_PERSON[rest[0]])
            rest = rest[1:]
        if rest[:1] in OSHB_GENDER:
            f["gender"] = _cn("gender", OSHB_GENDER[rest[0]]); rest = rest[1:]
        if rest[:1] in OSHB_NUMBER:
            f["number"] = _cn("number", OSHB_NUMBER[rest[0]]); rest = rest[1:]
    elif kind == "T":
        if rest[:1] in OSHB_PARTICLE_TYPE:
            f["particle_type"] = OSHB_PARTICLE_TYPE[rest[0]]
            rest = rest[1:]
    elif kind == "R":
        if rest[:1] in OSHB_NOUN_TYPE:
            f["particle_type"] = OSHB_NOUN_TYPE[rest[0]]
            rest = rest[1:]
    elif kind == "S":
        if rest[:1] in OSHB_SUFFIX_TYPE:
            f["particle_type"] = OSHB_SUFFIX_TYPE[rest[0]]
            rest = rest[1:]
    if rest:
        f["stem"] = rest
    return f


def _greek_shape(body: str):
    """Split a Greek tag into POS token and feature tail."""
    m = re.match(r"^([A-Z]{1,4})(?:-([A-Z0-9-]+))?$", body.upper())
    if not m:
        return None, ""
    return m.group(1), (m.group(2) or "")


def _decode_greek(f: dict, body: str, scheme: str) -> dict:
    """Decode MACULA, Robinson, PROIEL or Logos Greek Morphology tags."""
    pos_token, tail = _greek_shape(body)
    if pos_token is None:
        f["stem"] = body or None
        return f

    if scheme == "logos":
        pos_map, tense_map, voice_map, mood_map = (
            LOGOS_POS, LOGOS_TENSE, LOGOS_VOICE, LOGOS_MOOD)
    elif scheme == "robinson":
        pos_map, tense_map, voice_map, mood_map = (
            ROBINSON_POS, ROBINSON_TENSE, ROBINSON_VOICE, ROBINSON_MOOD)
    else:
        pos_map, tense_map, voice_map, mood_map = (
            MACULA_POS, MACULA_TENSE, MACULA_VOICE, MACULA_MOOD)

    pos = pos_map.get(pos_token)
    if not pos and pos_token.startswith("R") and len(pos_token) > 1:
        # Logos writes RA/RD/RI/RP/RR for the pronoun subtype in the POS token.
        pos = pos_map.get("R")
    if pos:
        f["pos"] = pos
        f["pos_label"] = pos

    if pos == "verb":
        codepart = tail.split("-")[0]
        offset = 1 if codepart.startswith("2") else 0
        if offset:
            f["stem"] = "second"
        codepart = codepart[offset:]
        f["tense"] = _cn("tense", tense_map.get(codepart[0:1]))
        f["voice"] = _cn("voice", voice_map.get(codepart[1:2]))
        mood = mood_map.get(codepart[2:3])
        f["mood"] = _cn("mood", mood)
        pieces = tail.split("-")
        ending = pieces[-1] if len(pieces) > 1 else ""
        if mood == "participle":
            if ending[:1] in GREEK_CASE:
                f["case"] = _cn("case", GREEK_CASE[ending[0]])
            if len(ending) > 1 and ending[1] in GREEK_NUMBER:
                f["number"] = _cn("number", GREEK_NUMBER[ending[1]])
            if len(ending) > 2 and ending[2] in GREEK_GENDER:
                f["gender"] = _cn("gender", GREEK_GENDER[ending[2]])
            f["participle"] = f["voice"] or "participle"
        elif ending[:1] in ("1", "2", "3") and len(ending) > 1:
            f["person"] = _cn("person", {"1": "first", "2": "second",
                                          "3": "third"}[ending[0]])
            f["number"] = _cn("number", GREEK_NUMBER.get(ending[1]))
        return f

    # Only inflected parts of speech carry Case-Number-Gender.  A spelled-out
    # particle such as `PRT-N` or `ADV-I` must not have its subtype letter N
    # read as "nominative".  `tail` keeps hyphens (e.g. `NSF-S` for a
    # superlative), so fold them away for positional parsing.
    inflected = pos in ("noun", "adjective", "article", "pronoun")
    tail_clean = tail.replace("-", "")
    pmap = LOGOS_PRONOUN_TYPE if scheme == "logos" else MACULA_PRONOUN_TYPE
    # Logos writes the pronoun type as a second letter (RP personal, RR
    # relative); MACULA usually writes it as the first tail letter.  Set it
    # before the inflections so a person-bearing pronoun keeps it too.
    pronoun_type = (pmap.get(pos_token)
                    or (pmap.get(pos_token[1])
                        if pos_token.startswith("R") and len(pos_token) > 1 else None)
                    or pmap.get(tail_clean[:1]))
    if pos == "pronoun" and pronoun_type:
        f["pronoun_type"] = pronoun_type
    if inflected and tail_clean and tail_clean[0] in GREEK_CASE:
        f["case"] = _cn("case", GREEK_CASE[tail_clean[0]])
        if len(tail_clean) > 1 and tail_clean[1] in GREEK_NUMBER:
            f["number"] = _cn("number", GREEK_NUMBER[tail_clean[1]])
        if len(tail_clean) > 2 and tail_clean[2] in GREEK_GENDER:
            f["gender"] = _cn("gender", GREEK_GENDER[tail_clean[2]])
        if len(tail_clean) > 3 and tail_clean[3] in GREEK_DEGREE:
            f["degree"] = _cn("degree", GREEK_DEGREE[tail_clean[3]])
    elif tail_clean and tail_clean[0] in ("1", "2", "3") and pos == "pronoun":
        f["person"] = _cn("person", {"1": "first", "2": "second",
                                      "3": "third"}[tail_clean[0]])
        if len(tail_clean) > 1 and tail_clean[1] in GREEK_CASE:
            f["case"] = _cn("case", GREEK_CASE[tail_clean[1]])
        if len(tail_clean) > 2 and tail_clean[2] in GREEK_NUMBER:
            f["number"] = _cn("number", GREEK_NUMBER[tail_clean[2]])
    elif pos == "noun" and tail in MACULA_IRREGULAR:
        f["stem"] = MACULA_IRREGULAR[tail]
    elif pos == "pronoun" and pronoun_type:
        f["pronoun_type"] = pronoun_type

    if scheme == "logos":
        if pos == "pronoun" and pos_token == "R" and tail[:1] in LOGOS_PRONOUN_TYPE:
            f["pronoun_type"] = LOGOS_PRONOUN_TYPE[tail[0]]
        elif pos == "conjunction" and tail[:1] in LOGOS_CONJUNCTION_TYPE:
            f["conjunction_type"] = LOGOS_CONJUNCTION_TYPE[tail[0]]
        elif pos in ("adverb", "particle") and tail[:1] in LOGOS_PARTICLE_TYPE:
            f["particle_type"] = LOGOS_PARTICLE_TYPE[tail[0]]
        elif pos == "indeclinable" and tail[:1] in LOGOS_INDECLINABLE_TYPE:
            f["indeclinable_type"] = LOGOS_INDECLINABLE_TYPE[tail[0]]
    else:
        # MACULA spelled-out tokens (ADV-N, PRT-N, CONJ, PREP, INJ, ...).
        if pos_token in ("ADV", "PRT", "COND", "CONJ", "PREP", "INJ",
                         "HEB", "ARAM"):
            f["particle_type"] = MACULA_SUBTYPE.get(tail[:1], "")
            f["stem"] = pos_token.lower() if not tail else None
        if scheme == "robinson" and pos_token in (
                "ART", "DEF", "ADJ", "ADV", "NUM", "PRON", "INTJ", "PART"):
            f["stem"] = pos_token.lower()
    return f


_MACULA_FEATURES: dict | None = None


def macula_features() -> dict[str, dict]:
    """Exact features for MACULA codes, read from the source TSV's own columns.

    The positional rules above reproduce almost all of it, but a few codes are
    irregular (``N-PRI``, ``N-OI``, ``ADV-S``) or have a feature column that
    disagrees with the code letters.  Rather than guess, we ship the 1,055
    distinct codes as a small gzipped table (~5 KB), resolved by majority vote
    because the source itself tags a few codes inconsistently across rows.
    Codes outside it still decode through the published rules.
    """
    global _MACULA_FEATURES
    if _MACULA_FEATURES is None:
        path = Path(__file__).resolve().parent / "data" / "macula_morph_features.json.gz"
        try:
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                _MACULA_FEATURES = json.load(fh)
        except (OSError, ValueError):
            _MACULA_FEATURES = {}
    return _MACULA_FEATURES


def decode(code: str) -> dict:
    """Decode one raw morphology code into canonical grammatical features.

    Unknown schemes return an empty feature set rather than a guess; the raw
    code is always preserved so the UI can still show it.
    """
    original = (code or "").strip()
    declared, body = strip_scheme(original)
    scheme = declared or detect_scheme(original)
    f = _blank(original, scheme)
    if not body:
        return f
    if scheme == "oshb":
        return _decode_oshb(f, body)
    if scheme == "strongmorph":
        # Strong's numeric morphology is a closed numeric code, not a letter
        # string.  Preserve it; do not let it masquerade as a Hebrew article.
        f["stem"] = body
        # THxxxx = Hebrew, TGxxxx = Greek (the leading T means "tense code").
        f["language"] = "Hebrew" if body[1:2].upper() == "H" else "Greek"
        return f
    if scheme in ("macula", "robinson", "proiel", "logos"):
        f = _decode_greek(f, body, scheme)
        if scheme == "macula":
            # The resource states its own features.  Use them verbatim when
            # present; the positional rules remain the fallback for codes the
            # table has never seen.
            exact = macula_features().get(original) or macula_features().get(body)
            if exact:
                for key, value in exact.items():
                    if key in f:
                        f[key] = normalise(key, value)
        return f
    f["stem"] = body
    return f


# Backwards-compatible names used elsewhere in the application.
parse_code = decode
PARTS_OF_SPEECH = dict(OSHB_POS)
PARTS_OF_SPEECH.update({"K": "relative particle", "Z": "relative particle",
                        "Y": "relative particle", "L": "relative particle",
                        "W": "relative particle", "O": "direct object marker",
                        "Q": "relative particle", "B": "conjunction"})
