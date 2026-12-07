"""Install the read-aloud voice into .venv, and check it works.

    python3 tools/install_voice.py

The voice is the only thing in this project that is not the standard library, so
it is installed into `.venv/` beside the app rather than vendored into it --
`run.py` re-executes into that venv when it finds one.  See
[Read aloud](../README.md#read-aloud).

Why this is a script and not one line of pip
-------------------------------------------

`pip install onnxruntime kittentts` is the obvious thing and it does not work on
a current Python.  KittenTTS 0.8.1 requires `misaki>=0.9.4`, misaki's own
metadata caps it at `<3.13`, and so on Python 3.13 pip resolves to misaki 0.7.2
and then fails with "no matching distribution".  Two more failures sit behind
it:

* Asking for the whole set at once makes pip fall back to building spacy from
  source, because `--ignore-requires-python` also ignores which wheels exist.
  spacy has 3.13 wheels; blis, its build dependency, does not compile here.
* misaki and phonemizer-fork are pure Python and run perfectly on 3.13.  Only
  their version metadata is stale, so they are installed with
  `--ignore-requires-python` and their dependencies named explicitly instead of
  being resolved.

So: the wheels that do publish 3.13 builds are installed normally, the three
that do not are installed without dependency resolution, and the result is
verified by importing it and asking for the voice's status.  A partially
installed voice fails loudly here rather than as a silent fallback later.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _venv_path() -> Path:
    """Where the optional voice environment lives.

    A source install keeps it beside the app, which is what `run.py` looks for.
    A packaged install has a read-only app tree, so the launcher sets
    `GBIBLE_HOME` to a writable data folder and the venv goes there instead.
    `GBIBLE_VENV` overrides both, for support and tests.
    """
    override = os.environ.get("GBIBLE_VENV")
    if override:
        return Path(override)
    home = os.environ.get("GBIBLE_HOME")
    if home:
        return Path(home) / ".venv"
    return ROOT / ".venv"


VENV = _venv_path()
# Windows virtualenvs use Scripts\\python.exe; POSIX ones use bin/python.
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

KITTEN_WHEEL = ("https://github.com/KittenML/KittenTTS/releases/download/"
                "0.8.1/kittentts-0.8.1-py3-none-any.whl")

#: Installed normally: each of these publishes a wheel for 3.11 through 3.13.
# onnxruntime 1.32.x crashes with an access violation on import on some Windows
# machines (the installer's self-check dies with no message).  1.20.1 is stable
# with the kitten-tts-nano ONNX model and is what the voice was tested with.
WHEELS = ["numpy", "onnxruntime==1.20.1", "huggingface_hub", "soundfile", "num2words",
          "spacy>=3.8.7", "espeakng_loader", "joblib", "dlinfo", "attrs",
          "segments", "regex", "addict", "Unidecode", "certifi"]

#: Installed without dependency resolution, because their metadata still caps
#: them below 3.13 although the code runs there.  Each one's dependencies are
#: already named in WHEELS above or come with it.
UNPINNED = ["misaki", "phonemizer-fork"]

#: The last three are pure-Python wheels from a URL, not from an index.
FROM_URL = [KITTEN_WHEEL]


def run(args: list[str], **kw) -> None:
    print("  $", " ".join(args))
    subprocess.run(args, check=True, **kw)


def main() -> int:
    if not PY.is_file():
        print(f"Creating {VENV}")
        venv.EnvBuilder(with_pip=True, clear=False).create(str(VENV))

    print("Installing the voice. This is ~300 MB of wheels; it takes a while.")
    run([str(PY), "-m", "pip", "install", "--upgrade", "pip"], stdout=subprocess.DEVNULL)
    run([str(PY), "-m", "pip", "install", *WHEELS])
    run([str(PY), "-m", "pip", "install", "--ignore-requires-python",
         "--no-deps", *UNPINNED])
    run([str(PY), "-m", "pip", "install", "--ignore-requires-python",
         "--no-deps", *FROM_URL])

    # Kittentts fetches the model on first use, but gbible.tts deliberately
    # refuses to start without a local cache so a status poll cannot hang on a
    # slow download. Fetch it here, while the installer is explicitly allowed
    # to spend the time and the user is watching progress.
    print("\nDownloading the voice model (~56 MB) into the local cache...")
    model_code = textwrap.dedent("""
        from huggingface_hub import snapshot_download
        snapshot_download("KittenML/kitten-tts-nano-0.8-fp32")
    """)
    run([str(PY), "-c", model_code])

    print("\nChecking it can actually speak...")
    # Asked of the venv's own interpreter, not this one: that is the
    # difference the whole installation exists to make.  The project root comes
    # in as argv rather than being interpolated into the source, so there is one
    # less layer of quoting between here and `from gbible import tts`.
    code = textwrap.dedent("""
        import sys
        sys.path.insert(0, sys.argv[1])
        from gbible import tts
        st = tts.status()
        print("voice:", st["voice"], "| available:", st["available"], "|",
              st["reason"] or "ready")
        raw = tts.synthesise("In the beginning was the Word.")
        print("synthesised", len(raw), "bytes of WAV")
        sys.exit(0 if st["available"] else 1)
    """)
    # faulthandler makes a native crash (e.g. an onnxruntime DLL that dies on
    # import) print where it happened instead of exiting with no explanation.
    r = subprocess.run([str(PY), "-X", "faulthandler", "-c", code, str(ROOT)],
                       capture_output=True, text=True, errors="replace")
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode != 0:
        print("\nThe voice did not come up. The app will fall back to the "
              "browser's speech engine; run this again to try once more.")
        return 1

    print("\nDone. Start the app with:  python3 run.py")
    print("The voice model is cached and ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
