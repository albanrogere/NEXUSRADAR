#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
.venv/bin/python scripts/make_icon.py
mkdir -p build/nexus.iconset
for size in 16 32 128 256 512; do
  double=$((size * 2))
  sips -z "$size" "$size" assets/nexus.png --out "build/nexus.iconset/icon_${size}x${size}.png" >/dev/null
  sips -z "$double" "$double" assets/nexus.png --out "build/nexus.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns build/nexus.iconset -o build/nexus.icns
.venv/bin/python -m PyInstaller --noconfirm --clean --windowed --name "NEXUS RADAR" --icon build/nexus.icns --add-data "assets:assets" main.py
