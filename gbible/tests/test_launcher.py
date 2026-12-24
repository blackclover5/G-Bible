"""Launcher behaviour: a stale virtualenv must not take the app down."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import run as launcher


class VenvTests(unittest.TestCase):
    def test_broken_venv_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            fake = bindir / "python"
            fake.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            fake.chmod(0o755)
            env = {"GBIBLE_VENV": tmp, "GBIBLE_VENV_REEXEC": ""}
            with mock.patch.dict(os.environ, env), \
                 mock.patch.object(launcher.os, "execve") as ex:
                launcher._use_venv()
                ex.assert_not_called()


if __name__ == "__main__":
    unittest.main()
