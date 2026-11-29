#!/usr/bin/env bash
# Build the macOS .app and a .dmg. Run from the repository root on macOS.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

python3 -m pip install --upgrade pyinstaller pywebview

# iconutil needs a .iconset; the Flatpak PNG is the single source of truth.
PNG="$ROOT/flatpak/io.github.blackclover5.G-Bible.png"
ICON=""
if [ -f "$PNG" ] && command -v iconutil >/dev/null 2>&1; then
  SET="$(mktemp -d)/gbible.iconset"
  mkdir -p "$SET"
  for n in 16 32 128 256 512; do
    sips -z "$n" "$n" "$PNG" --out "$SET/icon_${n}x${n}.png" >/dev/null 2>&1 || true
    d=$((n * 2))
    sips -z "$d" "$d" "$PNG" --out "$SET/icon_${n}x${n}@2x.png" >/dev/null 2>&1 || true
  done
  ICON="$(dirname "$SET")/gbible.icns"
  iconutil -c icns "$SET" -o "$ICON"
  export GBIBLE_ICON="$ICON"
fi

export GBIBLE_WINDOWED=1
python3 -m PyInstaller --noconfirm --clean \
  --distpath "$ROOT/dist-desktop" --workpath "$ROOT/build-desktop" \
  "$ROOT/packaging/g-bible.spec"

DMG="$ROOT/G-Bible-macOS.dmg"
rm -f "$DMG"
hdiutil create -volname G-Bible -srcfolder "$ROOT/dist-desktop/G-Bible.app" \
  -ov -format UDZO "$DMG"
echo "Built $DMG"
