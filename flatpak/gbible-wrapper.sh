#!/bin/sh
# Flatpak launcher: always opens the GTK4 window, never a system browser.
set -eu

APP_ID="${FLATPAK_ID:-io.github.blackclover5.G-Bible}"
BASE="/app/share/g-bible"
DATA_ROOT="${XDG_DATA_HOME:-$HOME/.var/app/$APP_ID/data}"
export GBIBLE_HOME="${GBIBLE_HOME:-$DATA_ROOT/g-bible}"
mkdir -p "$GBIBLE_HOME"
# Keep the voice model cache in one place for the installer and the running app.
export HF_HOME="${HF_HOME:-$DATA_ROOT/huggingface}"

VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
export PYTHONPATH="/app/lib/python$VER/site-packages${PYTHONPATH:+:$PYTHONPATH}"

# /app is read-only.  An in-app update is staged into GBIBLE_HOME/app; run the
# newer of the bundled tree and that staged tree.  gbible-source.py picks it.
SRC="$(python3 "$BASE/gbible-source.py")"
export GBIBLE_SOURCE="$SRC"
cd "$SRC"

# The shell and CLI tools may change in an update, so prefer staged copies but
# fall back to the bundle if an older release did not ship one of them.
SHELL_PY="$SRC/flatpak/gbible-gtk.py"
[ -f "$SHELL_PY" ] || SHELL_PY="$BASE/gbible-gtk.py"
RUN_PY="$SRC/run.py"
[ -f "$RUN_PY" ] || RUN_PY="$BASE/run.py"
VOICE_PY="$SRC/tools/install_voice.py"
[ -f "$VOICE_PY" ] || VOICE_PY="$BASE/tools/install_voice.py"

# Diagnostics and the optional voice installer still run as command-line modes.
for arg in "$@"; do
    case "$arg" in
        --install-voice)
            exec python3 "$VOICE_PY"
            ;;
        --check|--rust-status|--sync)
            exec python3 "$RUN_PY" "$@"
            ;;
    esac
done

exec python3 "$SHELL_PY" "$@"
