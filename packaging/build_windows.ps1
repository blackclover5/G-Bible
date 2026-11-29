# Build the Windows desktop bundle. Run from the repository root on Windows.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root

python -m pip install --upgrade pyinstaller pywebview pillow

# The Flatpak PNG is the single source of truth for the icon.
$png = Join-Path $root 'flatpak/io.github.blackclover5.G-Bible.png'
$ico = Join-Path $PSScriptRoot 'gbible.ico'
if (Test-Path $png) {
  python -c "from PIL import Image; import sys; im=Image.open(sys.argv[1]); im.save(sys.argv[2], sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])" $png $ico
  $env:GBIBLE_ICON = $ico
}

$env:GBIBLE_WINDOWED = '1'
python -m PyInstaller --noconfirm --clean --distpath "$root/dist-desktop" --workpath "$root/build-desktop" "$PSScriptRoot/g-bible.spec"

$zip = Join-Path $root 'G-Bible-Windows.zip'
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path (Join-Path $root 'dist-desktop/G-Bible') -DestinationPath $zip
Write-Host "Built $zip"
