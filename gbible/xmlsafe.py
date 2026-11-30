"""Parse XML from module files without letting the file declare entities.

Bible modules are downloaded files, not trusted input. Python's ElementTree
does not resolve external entities, but a DOCTYPE with internal entity
expansion can still be used as an amplification attack. Refuse it outright and
cap the size before handing anything to the parser.
"""

from __future__ import annotations

from xml.etree import ElementTree  # nosec B405

MAX_XML_BYTES = 32 * 1024 * 1024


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
    head = raw[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in head:
        raise ValueError("DOCTYPE and ENTITY declarations are not allowed")
    return ElementTree.fromstring(raw)  # nosec B314
