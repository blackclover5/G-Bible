# Desktop installers (Windows and macOS)

G-Bible runs from source on any platform, but a packaged build gives people a
single `.exe` or `.app` with no Python install to manage.

## Build on the target platform

PyInstaller cannot cross-compile. Use the matching script on the matching OS:

| Platform | Command | Result |
|---|---|---|
| Windows | `pwsh packaging/build_windows.ps1` | `G-Bible-Windows.zip` |
| macOS | `bash packaging/build_macos.sh` | `G-Bible-macOS.dmg` |

Both need Python 3.10+ and install `pyinstaller`, `pywebview` and (on Windows)
`pillow` for the icon. The `.github/workflows/build-desktop.yml` workflow does
the same on tagged releases and uploads the installers as artifacts.

## What is in the bundle

- the Python interpreter, the standard library and `cryptography`
- `gbible/web`, `gbible/data`, `gbible/store/data` and `tools`
- `pywebview` for a native window, with the default browser as a fallback

## Where data goes

The application tree is read-only. `desktop_main.py` points `GBIBLE_HOME` at:

- Windows: `%LOCALAPPDATA%\G-Bible`
- macOS: `~/Library/Application Support/G-Bible`

Set `GBIBLE_HOME` yourself to move it. Startup errors are written to
`gbible.log` beside the database because the windowed build has no console.

## Updates

The in-app source updater is disabled in packaged builds — it would try to
overwrite a read-only app tree. **About → Check for updates** opens the
releases page instead. Download the new installer and keep the same
`GBIBLE_HOME` to retain your library and notes.

## Testing a bundle

Run the `.exe` or the `.app`, confirm it opens a window, install a Bible from
the Store, run a search, and check that a `.gbz` backup can be exported from
the per-user data folder. The command-line modes still work from a terminal
with `python3 run.py --check`, which is useful before packaging.
