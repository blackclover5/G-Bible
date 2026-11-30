#!/usr/bin/env python3
"""Print the source tree the Flatpak launcher should run.

The bundle's own tree at /app/share/g-bible is immutable.  G-Bible's in-app
updater stages a newer source release into GBIBLE_HOME/app, so this helper
picks whichever tree carries the higher version.  A newer Flatpak bundle
installed later therefore wins over an older staged copy.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

BASE = Path(os.environ.get("GBIBLE_BASE", "/app/share/g-bible"))
_VERSION = re.compile(r"__version__\s*=\s*[\"']([^\"']+)[\"']")


def usable(root: Path) -> bool:
    """A staged tree is only usable when the minimal app files are present."""
    return all((root / p).is_file() for p in (
        "run.py", "gbible/__init__.py", "gbible/web/index.html"))


def version(root: Path) -> tuple:
    init = root / "gbible" / "__init__.py"
    if not usable(root):
        return (0, 0, 0)
    match = _VERSION.search(init.read_text(encoding="utf-8", errors="replace"))
    if not match:
        return (0, 0, 0)
    out = []
    for part in re.split(r"[.\-+]", match.group(1))[:3]:
        out.append(int(part) if part.isdigit() else 0)
    while len(out) < 3:
        out.append(0)
    return tuple(out)


def main() -> None:
    candidates = [BASE]
    home = os.environ.get("GBIBLE_HOME", "").strip()
    if home:
        live = Path(home) / "app"
        if usable(live):
            candidates.append(live)
    print(max(candidates, key=version))


if __name__ == "__main__":
    main()
