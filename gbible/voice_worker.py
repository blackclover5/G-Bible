"""Read-aloud worker, run by the voice's own Python (not by the app bundle).

A packaged Windows exe cannot import the ONNX runtime from an external venv
reliably: PyInstaller's importer gets in the way of modules those packages load
dynamically.  Running the model in a plain Python interpreter avoids that
entirely.  The app bundles this helper as data and starts it with the venv's
own python.exe, passing a small JSON config and a WAV output path.
"""

from __future__ import annotations

import argparse
import json
import wave
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))

    # numpy is imported by kittentts anyway; keep the PCM conversion local.
    import numpy as np
    from kittentts import KittenTTS

    if cfg.get("check"):
        return 0

    model = KittenTTS(cfg["model"])
    audio = model.generate(cfg["text"], voice=cfg["voice"],
                           speed=cfg["speed"], clean_text=True)
    pcm = np.clip(np.asarray(audio, dtype=np.float32), -1.0, 1.0)
    pcm = (pcm * 32767.0).astype("<i2")
    with wave.open(cfg["out"], "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(cfg["sample_rate"]))
        w.writeframes(pcm.tobytes())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
