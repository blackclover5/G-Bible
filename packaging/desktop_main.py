"""Entry point for packaged Windows and macOS builds.

A packaged install has a read-only application tree.  All library data,
modules, backups and the optional voice environment go in a per-user folder,
and in-place source updates are disabled (a new build is a new installer).
The window itself is the same `--desktop` mode the source launcher already
uses: pywebview when available, the default browser otherwise.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def data_dir() -> Path:
    override = os.environ.get("GBIBLE_HOME")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA")
                    or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home() / ".local" / "share"
    return base / "G-Bible"


def main() -> int:
    data = data_dir()
    data.mkdir(parents=True, exist_ok=True)
    os.environ["GBIBLE_HOME"] = str(data)
    os.environ["GBIBLE_PACKAGED"] = "1"

    # A windowed build has no console: keep a log beside the database so a
    # startup failure is diagnosable rather than an app that silently dies.
    if os.environ.get("GBIBLE_WINDOWED", "1").lower() in ("1", "true", "yes"):
        try:
            log = open(data / "gbible.log", "a", encoding="utf-8", buffering=1)
            sys.stdout = sys.stderr = log
        except OSError:
            pass

    root = Path(getattr(sys, "_MEIPASS",
                        Path(__file__).resolve().parent.parent))
    sys.path.insert(0, str(root))

    args = [a for a in sys.argv[1:] if a != "--desktop"]
    if "--check" not in args and "--sync" not in args:
        args.append("--desktop")
    sys.argv = [sys.argv[0], *args]

    from run import main as run_main
    return run_main()


if __name__ == "__main__":
    raise SystemExit(main())
