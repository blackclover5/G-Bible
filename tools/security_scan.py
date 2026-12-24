"""Run Bandit with the repository's exclusions.

Bandit does not auto-load a config file, and its --ini handling of exclusions
is unreliable. Pass the exclusions explicitly so a plain
`python3 tools/security_scan.py` always scans the shipped app rather than the
virtualenv and test scripts.

    python3 tools/security_scan.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

try:
    import bandit  # noqa: F401  -- present in CI and the dev venv
except ImportError:
    venv_python = ROOT / ".venv" / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python")
    if venv_python.exists():
        try:
            probe = subprocess.run([str(venv_python), "-c", "pass"],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=30)
        except (OSError, subprocess.SubprocessError):
            probe = None
        if probe is not None and probe.returncode == 0:
            os.execv(str(venv_python),
                     [str(venv_python), str(Path(__file__).resolve()), *sys.argv[1:]])
    raise SystemExit("Bandit is not installed; install requirements-test.txt.")

EXCLUDED = ",".join(str(ROOT / p) for p in (
    ".venv", "venv", "gbible/tests", "tools"))

# Reviewed skips are documented in bandit.yaml.
SKIPS = ",".join((
    "B101",  # asserts are invariants / the test scripts' assertion mechanism
    "B608",  # SQL uses bound placeholders or validated internal identifiers
    "B310",  # reader-configured endpoints; local-first, CSRF-protected server
    "B110", "B112",  # deliberate broad handling in file/import paths
    "B105", "B106", "B107",  # parameter names and fixtures, not secrets
    "B404", "B405", "B406", "B603", "B606", "B607",  # required imports; no shell
    "B311",  # random for display/sampling, never tokens
    "B108",  # relative temp path inside WebDAV, not the machine's /tmp
))


def main() -> int:
    cmd = [sys.executable, "-m", "bandit", "-r", str(ROOT),
           "-x", EXCLUDED, "-s", SKIPS, "-q"]
    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
