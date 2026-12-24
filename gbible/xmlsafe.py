"""Parse XML from module files without letting the file declare entities.

Bible modules are downloaded files, not trusted input. Python's ElementTree
does not resolve external entities, but a DOCTYPE with internal entity
expansion can still be used as an amplification attack. Refuse it outright and
cap the size before handing anything to the parser.
"""

from __future__ import annotations

from xml.etree import ElementTree  # nosec B405
from xml.parsers import expat

MAX_XML_BYTES = 32 * 1024 * 1024


def _refuse_declarations(raw: bytes) -> None:
    """Refuse DOCTYPE/ENTITY declarations anywhere in the prolog.

    A fixed slice of the first bytes was easy to evade: enough leading
    whitespace or a long comment pushed the declaration past it, and the
    check saw nothing.  Let expat read the whole document instead.  It
    understands XML encodings (including UTF-16) and ignores comments the way
    a parser does, so a declaration cannot hide behind either.  Parse errors
    are left to ElementTree below, which reports a more useful message; this
    pass only decides whether the document is allowed to contain declarations.
    """
    parser = expat.ParserCreate()

    def deny(*_args):
        raise ValueError("DOCTYPE and ENTITY declarations are not allowed")

    parser.StartDoctypeDeclHandler = deny
    parser.EntityDeclHandler = deny
    parser.UnparsedEntityDeclHandler = deny
    parser.ExternalEntityRefHandler = deny
    try:
        parser.Parse(raw, True)
    except expat.ExpatError:
        pass


def parse_xml(data: bytes | str):
    """Return an ElementTree root, or raise ValueError for unsafe input."""
    if isinstance(data, str):
        raw = data.encode("utf-8", "replace")
    else:
        raw = bytes(data or b"")
    if not raw:
        raise ValueError("empty XML")
    if len(raw) > MAX_XML_BYTES:
        raise ValueError("XML is too large")
    _refuse_declarations(raw)
    return ElementTree.fromstring(raw)  # nosec B314
