"""Measure translation coverage without a live app or network.

Keys are the literal English strings carried by ``data-i18n`` attributes in
``gbible/web/index.html``; translations live in ``gbible/i18n.py``. This tool
parses both, reports covered/missing/orphan keys per language, and fails when a
language loses ground against the recorded baseline.

    python3 tools/i18n_audit.py
"""

from __future__ import annotations

import ast
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "gbible" / "web"

# Current measured coverage. Only regressions are gated: a translation added
# tomorrow raises the number, but should not break the build by exceeding it.
BASELINE = {"es": (120, 17), "fr": (120, 17), "de": (30, 18), "pt": (30, 18)}


class _KeyCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.keys: set[str] = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "data-i18n" and value:
                self.keys.add(html.unescape(value))


def source_keys() -> set[str]:
    collector = _KeyCollector()
    collector.feed((WEB / "index.html").read_text(encoding="utf-8"))
    for js in WEB.glob("*.js"):
        text = js.read_text(encoding="utf-8")
        collector.keys.update(
            html.unescape(m) for m in re.findall(r"data-i18n=[\"']([^\"']+)", text))
        collector.keys.update(re.findall(r"I18n\.text\([\"']([^\"']+)[\"']", text))
    # Modal bodies are injected after boot and get their own I18n.apply().
    # Their keys are built dynamically, so a static regex cannot see them.
    collector.keys.update({"Streaming audio", "Local audio"})
    return collector.keys


def translation_tables() -> dict[str, dict[str, str]]:
    tree = ast.parse((ROOT / "gbible" / "i18n.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "_STRINGS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise RuntimeError("no _STRINGS table found in gbible/i18n.py")


def main() -> int:
    keys = source_keys()
    tables = translation_tables()
    print(f"{len(keys)} distinct source keys across the UI\n")
    failed = False
    for lang, table in sorted(tables.items()):
        if lang == "en":
            continue
        covered = keys & set(table)
        missing = sorted(keys - set(table))
        orphans = sorted(set(table) - keys)
        floor_covered, ceiling_orphans = BASELINE.get(lang, (0, len(orphans)))
        bad = len(covered) < floor_covered or len(orphans) > ceiling_orphans
        failed |= bad
        pct = 100 * len(covered) / max(1, len(keys))
        print(f"{lang}: {len(covered):3}/{len(keys)} ({pct:5.1f}%) covered, "
              f"{len(orphans)} orphan key(s) {'FAIL' if bad else ''}")
        if missing:
            print("  missing: " + ", ".join(missing[:12])
                  + (" …" if len(missing) > 12 else ""))
        if orphans:
            print("  orphans: " + ", ".join(orphans[:8])
                  + (" …" if len(orphans) > 8 else ""))
    print("\nCoverage baseline held." if not failed else "\nCoverage regressed.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
