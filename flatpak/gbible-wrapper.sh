#!/bin/sh
# Flatpak launcher: always opens the GTK4 window, never a system browser.
set -eu

APP_ID="${FLATPAK_ID:-io.github.blackclover5.G-Bible}"
DATA_ROOT="${XDG_DATA_HOME:-$HOME/.var/app/$APP_ID/data}"
export GBIBLE_HOME="${GBIBLE_HOME:-$DATA_ROOT/g-bible}"
mkdir -p "$GBIBLE_HOME"
# Keep the voice model cache in one place for the installer and the running app.
export HF_HOME="${HF_HOME:-$DATA_ROOT/huggingface}"

VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
export PYTHONPATH="/app/lib/python$VER/site-packages${PYTHONPATH:+:$PYTHONPATH}"

cd /app/share/g-bible

# Diagnostics and the optional voice installer still run as command-line modes.
for arg in "$@"; do
    case "$arg" in
        --install-voice)
            exec python3 tools/install_voice.py
            ;;
        --check|--rust-status|--sync)
            exec python3 run.py "$@"
            ;;
    esac
done

exec python3 gbible-gtk.py "$@"
