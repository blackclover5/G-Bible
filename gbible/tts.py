"""Read aloud: Kitten TTS Nano v0.8, on the CPU, on this machine.

This is the one part of the app that needs something installed.  Everywhere else
is the standard library and nothing else, and it is worth saying why that line
was worth moving: reading a Bible aloud out loud is not a convenience, and the
browser's own speech engine is a poor substitute for it.  On Linux it is
whatever speech-dispatcher happens to have, which on a bare system is often
nothing at all, and where it exists it is a robotic voice with no idea what a
verse number is supposed to sound like.  So this speaks the text itself, with a
neural voice, offline, with no API key and no per-character bill.

* Model: `KittenML/kitten-tts-nano-0.8-fp32` -- 15M parameters, ~56 MB, fetched
  once from the Hugging Face hub into the ordinary hub cache
  (`~/.cache/huggingface`) and read from there on every later run.
* Licence: Apache-2.0, for the code and the weights alike, so it can be shipped
  in something you give away.  See ATTRIBUTIONS.md.
* Voice: Bruno, one of eight.  `VOICES` below.

Everything about it is optional.  If `onnxruntime` and `kittentts` are not
installed -- or the model cannot be fetched -- `available()` is False and the
front end quietly falls back to the browser's speech engine, which is what this
used to do and still works.  Nothing here is imported at module scope, so
importing this file on a machine with none of it installed costs nothing.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path
import importlib

#: The hub repository holding the weights.  fp32 rather than int8: the int8
#: build is a quarter of the download, but Kitten's own README notes reports of
#: it misbehaving, and a voice that drops out in the middle of a verse is worse
#: than six megabytes of disk.
MODEL = "KittenML/kitten-tts-nano-0.8-fp32"

#: Bruno, the voice this app reads with.
VOICE = "Bruno"

#: All eight voices in the model.  Reported by status() so a caller never has
#: to hard-code the list to change the default.
VOICES = ["Bella", "Jasper", "Luna", "Bruno", "Rosie", "Hugo", "Kiki", "Leo"]

#: The model emits 24 kHz mono; a WAV header has to agree with the samples.
SAMPLE_RATE = 24000

#: Longest single utterance.  The front end sends one verse at a time, so this
#: is a guard rather than a limit on reading -- but a whole chapter arriving as
#: one request would be a few hundred times the work, on one thread, holding a
#: lock, with nothing to show for it until it finished.
MAX_CHARS = 4000

_model = None
_load_lock = threading.Lock()
_gen_lock = threading.Lock()

#: Set once a load has been tried and failed, so a broken install reports one
#: clear reason instead of re-raising a stack trace on every verse.
_error = ""
_frozen_ok: bool | None = None


def _frozen() -> bool:
    """A packaged exe imports the voice packages in a separate process."""
    return bool(getattr(sys, "frozen", False))


def _voice_python() -> Path | None:
    """The interpreter of the optional voice venv, if it exists."""
    override = os.environ.get("GBIBLE_VOICE_PYTHON", "").strip()
    if override:
        candidate = Path(override)
        return candidate if candidate.is_file() else None
    roots: list[Path] = []
    home = os.environ.get("GBIBLE_HOME")
    if home:
        roots.append(Path(home) / ".venv")
    roots.append(Path(__file__).resolve().parents[1] / ".venv")
    for root in roots:
        for name in ("Scripts/python.exe", "bin/python"):
            candidate = root / name
            if candidate.is_file():
                return candidate
    return None


def _worker() -> Path | None:
    helper = Path(__file__).resolve().parent / "voice_worker.py"
    return helper if helper.is_file() else None


def _model_cached() -> bool:
    hf_home = os.environ.get("HF_HOME")
    hub = Path(hf_home) if hf_home else (
        Path(os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache"))
        / "huggingface")
    return (hub / "hub" / ("models--" + MODEL.replace("/", "--"))).is_dir()


def _run_worker(cfg: dict, *, timeout: int = 240) -> bytes:
    """Ask the voice's own Python to speak; return WAV bytes."""
    py, worker = _voice_python(), _worker()
    if py is None or worker is None:
        raise Unavailable("the voice is not installed -- use Read aloud settings → Install voice model")
    with tempfile.TemporaryDirectory(prefix="gbible-tts-") as tmp:
        cfg_path = Path(tmp) / "job.json"
        wav_path = Path(tmp) / "speech.wav"
        cfg_path.write_text(json.dumps(dict(cfg, out=str(wav_path))),
                            encoding="utf-8")
        env = dict(os.environ, HF_HUB_OFFLINE="1")
        # python.exe is a console program: without CREATE_NO_WINDOW Windows
        # flashes a black terminal for every verse the app reads aloud.  The
        # pipes still work, so progress and errors remain captured.
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        try:
            proc = subprocess.run(
                [str(py), str(worker), str(cfg_path)],
                capture_output=True, text=True, errors="replace",
                timeout=timeout, env=env, creationflags=flags)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Unavailable(f"the voice could not run: {type(exc).__name__}: {exc}") from exc
        if proc.returncode != 0 or (not cfg.get("check") and not wav_path.is_file()):
            detail = (proc.stderr or proc.stdout or "").strip()[-400:]
            raise Unavailable(f"the voice could not be used: {detail or 'worker failed'}")
        return b"" if cfg.get("check") else wav_path.read_bytes()


def _frozen_status() -> dict:
    global _frozen_ok, _error
    if _frozen_ok is not None:
        if _frozen_ok:
            return {"available": True, "voice": VOICE, "voices": VOICES,
                    "model": MODEL, "sample_rate": SAMPLE_RATE, "reason": ""}
        return {"available": False, "reason": _error, "voice": VOICE,
                "voices": VOICES, "model": MODEL}
    if _voice_python() is None:
        _error = "the voice is not installed -- use Read aloud settings → Install voice model"
    elif not _model_cached():
        _error = ("the voice model is not downloaded yet -- use "
                  "Read aloud settings → Install voice model "
                  "(needs an internet connection)")
    else:
        try:
            _run_worker({"check": True, "model": MODEL}, timeout=180)
            _frozen_ok = True
            return {"available": True, "voice": VOICE, "voices": VOICES,
                    "model": MODEL, "sample_rate": SAMPLE_RATE, "reason": ""}
        except Unavailable as exc:
            _error = str(exc)
    _frozen_ok = False
    return {"available": False, "reason": _error, "voice": VOICE,
            "voices": VOICES, "model": MODEL}


class Unavailable(Exception):
    """The voice is not installed, or the model could not be loaded."""


@contextlib.contextmanager
def _quiet():
    """Swallow the library's own "Generating audio for text: ..." line.

    It prints once per utterance, which for a chapter read aloud is a couple of
    thousand lines of the whole verse into a server log that is otherwise a
    handful of lines at startup.  There is no logger to turn it off, so stdout
    is pointed at a buffer for the duration.

    The window is process-wide, so a line another thread happens to print during
    it goes the same way.  That is a deliberate trade: it can lose one line of
    unrelated startup output once, where the alternative is permanently losing
    the ability to read the log.
    """
    buf = io.StringIO()
    out = sys.stdout
    sys.stdout = buf
    try:
        yield
    finally:
        sys.stdout = out


def status() -> dict:
    """What the front end asks before it offers to read anything.

    `available` is deliberately not a fast answer: it is the difference between
    promising a voice and then not producing one, and the check is cheap once
    the model is warm.  `reason` is what the user is shown, so it is a sentence
    with the fix in it rather than a module name.
    """
    if _frozen():
        return _frozen_status()
    try:
        load()
    except Unavailable as exc:
        return {"available": False, "reason": str(exc), "voice": VOICE,
                "voices": VOICES, "model": MODEL}
    return {"available": True, "voice": VOICE, "voices": VOICES,
            "model": MODEL, "sample_rate": SAMPLE_RATE, "reason": ""}


def reset() -> None:
    """Forget a failed (or loaded) voice so an install takes effect at once.

    Startup warms the voice and records "not installed" in `_error`.  Without
    this, a successful install would still report unavailable until restart.
    """
    global _model, _error, _frozen_ok
    with _load_lock:
        _model = None
        _error = ""
        _frozen_ok = None


def warm() -> None:
    """Load the model in the background so the first ▶ is not a 4-second wait.

    Failure is recorded, not raised: the point is that it happens off the
    request path, and `status()` will explain it if it did not work.
    """
    if _frozen():
        status()
        return
    try:
        load()
    except Unavailable:
        pass


def load():
    """The loaded model, or raise Unavailable.

    Loading is a one-off 4-5 seconds and every reader would otherwise pay it:
    the front end fetches one verse at a time, so without this the first click
    would sit silent through a model load and look broken.
    """
    global _model, _error
    if _model is not None:
        return _model
    with _load_lock:
        if _model is not None:
            return _model
        if _error:
            raise Unavailable(_error)
        try:
            # The installer runs after the app is already running.  In that
            # case this process is still using the system interpreter, while
            # the optional voice packages live in the app-local .venv.  Add
            # that environment's matching site-packages path on demand; the
            # installer creates it with this same Python version.  Core app
            # imports remain independent of the voice packages.
            roots: list[Path] = []
            override = os.environ.get("GBIBLE_VENV")
            if override:
                roots.append(Path(override))
            home = os.environ.get("GBIBLE_HOME")
            if home:
                roots.append(Path(home) / ".venv")
            roots.append(Path(__file__).resolve().parents[1] / ".venv")
            for venv in roots:
                if not venv.is_dir():
                    continue
                candidates = list((venv / "lib").glob("python*/site-packages"))
                candidates.extend((venv / "Lib" / "site-packages",))
                for candidate in candidates:
                    if candidate.is_dir() and str(candidate) not in sys.path:
                        sys.path.insert(0, str(candidate))
            importlib.invalidate_caches()
            import numpy  # noqa: F401  (fails here rather than at synthesis)
            from kittentts import KittenTTS
        except ImportError as exc:
            _error = ("the voice is not installed -- "
                      f"pip install onnxruntime kittentts ({exc.name} is missing)")
            raise Unavailable(_error) from exc
        # The model is fetched from Hugging Face on first use. Offline that
        # fetch has no timeout and can hang the status request for a long time,
        # then poison the status for the rest of the process. Check the local
        # hub cache first and say plainly when it has not been downloaded.
        hf_home = os.environ.get("HF_HOME")
        if hf_home:
            hub = Path(hf_home)
        else:
            cache_root = (os.environ.get("XDG_CACHE_HOME")
                          or str(Path.home() / ".cache"))
            hub = Path(cache_root) / "huggingface"
        cached = hub / "hub" / ("models--" + MODEL.replace("/", "--"))
        if not cached.is_dir():
            _error = ("the voice model is not downloaded yet -- use "
                      "Read aloud settings → Install voice model "
                      "(needs an internet connection)")
            raise Unavailable(_error)
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        try:
            with _quiet():
                _model = KittenTTS(MODEL)
        except Exception as exc:
            _error = (f"the voice could not be loaded: {type(exc).__name__}: {exc}")
            raise Unavailable(_error) from exc
        return _model


def synthesise(text: str, voice: str = VOICE, speed: float = 1.0) -> bytes:
    """Speak `text`, return a WAV.

    Not soundfile and not scipy: the model hands back a float array and turning
    that into a 16-bit PCM file is about ten lines of the standard library, so
    neither of those has to be installed to read a Bible out loud.
    """
    text = " ".join(str(text or "").split())
    if not text:
        # Not Unavailable: the voice is fine, there was simply nothing to say,
        # and the two are answered differently so the front end knows to fall
        # back to the browser only for the second one.
        raise ValueError("there is nothing to read")
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]
    if voice not in VOICES:
        voice = VOICE
    try:
        speed = float(speed)
    except (TypeError, ValueError):
        speed = 1.0
    speed = min(2.0, max(0.5, speed))

    # A packaged exe runs the model in the voice's own interpreter; importing
    # the ONNX packages into a PyInstaller process gets in the importer's way.
    if _frozen():
        return _run_worker({"model": MODEL, "text": text, "voice": voice,
                            "speed": speed, "sample_rate": SAMPLE_RATE})

    # load() before numpy: it is what turns "not installed" into Unavailable,
    # and an import error raised past this point would reach the caller as
    # ModuleNotFoundError instead, which reads as a crash rather than as a
    # machine with no voice on it.
    m = load()
    import numpy as np

    # One model, one lock.  The front end already asks for a verse at a time, so
    # this is close to uncontended -- but it is a shared ONNX session and a
    # second caller must not end up inside it at the same time.
    with _gen_lock:
        with _quiet():
            audio = m.generate(text, voice=voice, speed=speed, clean_text=True)

    pcm = np.clip(np.asarray(audio, dtype=np.float32), -1.0, 1.0)
    pcm = (pcm * 32767.0).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()
