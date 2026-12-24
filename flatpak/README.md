# GTK4 Flatpak packaging for G-Bible

This build gives G-Bible its own native GTK4/libadwaita window on the GNOME
desktop. It does **not** open a system browser: the app's existing UI is shown
in an embedded WebKitGTK 6.0 view, served by G-Bible's own local HTTP server
inside the sandbox. Closing the window shuts the server down and exits.

## Build and install

You need `flatpak`, `org.flatpak.Builder`, and the GNOME 49 platform/SDK from
Flathub. Keep build, repo and state directories together under your home
directory (a private `/tmp` mount breaks `flatpak-builder`):

```bash
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user flathub org.flatpak.Builder org.gnome.Platform//49 org.gnome.Sdk//49
cd G-Bible
BUILD="$HOME/g-bible-flatpak"
flatpak run --user org.flatpak.Builder --disable-rofiles-fuse \
    --state-dir="$BUILD/state" --force-clean \
    --repo="$BUILD/repo" "$BUILD/build" \
    flatpak/io.github.blackclover5.G-Bible.yaml
flatpak install --user "$BUILD/repo" io.github.blackclover5.G-Bible
# Rebuilds:
flatpak update --user io.github.blackclover5.G-Bible
```

A distributable bundle:

```bash
flatpak build-bundle "$HOME/g-bible-flatpak/repo" \
    G-Bible.flatpak io.github.blackclover5.G-Bible
flatpak install --user ./G-Bible.flatpak
```

Launch from the GNOME app grid or with
`flatpak run --user io.github.blackclover5.G-Bible`.

## Updating to a new release

`About → Check for Updates` works in this Flatpak too. Flatpak mounts the
bundle's files read-only at `/app/share/g-bible`, so an update is never copied
there: G-Bible downloads the source release into `GBIBLE_HOME/app`, and
`flatpak/gbible-source.py` makes the launcher run the newer of that tree and
the bundled one. **Quit and reopen G-Bible** to use the new version. Your
database, modules, notes and voice model stay put because they live outside
`/app`.

If the data folder is not writable, the app falls back to explaining the update
path instead of failing with a read-only-filesystem error. If you publish
bundles at a stable HTTPS URL, add `--env=GBIBLE_FLATPAK_UPDATE_URL=<url>` to
the manifest's `finish-args` and that fallback offers a "Get the latest Flatpak
build" link.

To ship a version yourself:

1. Bump `gbible/__version__`, `pyproject.toml`, the user docs and
   `RELEASE_NOTES.md` (the unit suite checks that they agree). The About dialog
   reads `gbible.__version__` directly, so it follows automatically.
2. Add a `<release version="…"/>` entry at the top of
   `flatpak/io.github.blackclover5.G-Bible.metainfo.xml` so GNOME Software can
   offer the update.
3. Rebuild with the commands above, reinstall the bundle (or publish it to your
   remote), then `flatpak update --user io.github.blackclover5.G-Bible`.

A newer Flatpak bundle always wins over an older staged copy, so the two update
paths cannot leave you running stale code.

The wheels in `flatpak/wheels` are vendored so the build itself needs no
network access. Refresh them for a different SDK Python version with:

```bash
python3 -m pip download --only-binary=:all: --python-version 3.13 \
    --implementation cp --abi cp313 --abi abi3 \
    --platform manylinux_2_34_x86_64 --platform manylinux2014_x86_64 \
    --platform manylinux_2_17_x86_64 \
    --dest flatpak/wheels "cryptography>=42"
```

## Read-aloud voice

The neural voice is **not bundled**, but it can be installed from inside the
Flatpak: **Read aloud settings → Install voice model**, or from a terminal with
`flatpak run --user io.github.blackclover5.G-Bible --install-voice`.

The installer cannot write beside the source because `/app` is read-only. It
uses `GBIBLE_HOME/.venv` instead — i.e.
`~/.var/app/io.github.blackclover5.G-Bible/data/g-bible/.venv` — and `tts.py`
and `run.py` look there too. The Hugging Face model cache is under
`~/.var/app/io.github.blackclover5.G-Bible/cache/huggingface`. Both locations
are writable and survive Flatpak updates. `--share=network` covers the wheel
and model downloads.

The **Computer / browser voice** engine is unreliable inside a Flatpak:
WebKitGTK's `speechSynthesis` talks to speech-dispatcher, which is often not
available in the sandbox. The manifest grants access to
`xdg-run/speech-dispatcher`, but the host still has to run speech-dispatcher
with a system voice installed. The bundled local voice runs entirely inside the
sandbox and is the reliable choice; **Auto** prefers it as soon as it is
installed, and the settings dialog switches to it after a successful install.

## Sandbox choices

* `--share=network` covers resource downloads, the AI assistant, the voice
  installer and the local server. The server binds an ephemeral loopback port
  chosen by the OS, and the embedded WebKit view connects to it.
* `--socket=wayland` and `--socket=fallback-x11` let GTK4 create the window on
  any GNOME session; `--device=dri` allows GPU rendering.
* `--socket=pulseaudio` exposes the session audio server (PipeWire's Pulse
  socket on current GNOME). Without it WebKit's GStreamer backend cannot reach
  a sink: read-aloud synthesis succeeds and the WAV is returned, but nothing is
  audible.
* `GBIBLE_HOME` points at `$XDG_DATA_HOME/g-bible`: database, modules, backups
  and the voice venv live there.
* The GTK chrome follows libadwaita's dark style while the app content declares
  `color-scheme: dark`, so WebKit draws native `<select>` popups, form fields
  and scrollbars in the same palette. Light/sepia themes switch the declaration
  to `light`; `color-mix()` colours have plain RGB fallbacks for older WebKit.
* `cryptography` (encrypted backups only) is installed into
  `/app/lib/python3.13/site-packages`.

## Known limits of this packaging

* **In-app updates are staged, not written to `/app`.** Quit and reopen the app
  to use a downloaded version. A newer Flatpak bundle still takes precedence.
* **The optional Rust search core is not bundled**; search uses the Python
  fallback.
* `--check`, `--rust-status`, `--sync` and `--install-voice` still run as
  command-line diagnostics; other arguments are ignored by the GTK launcher.

For a Flathub submission, replace the `dir` source with a `git` source pinned to
an upstream tag and build against the shared GNOME runtime.
