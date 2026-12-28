#!/usr/bin/env bash
set -euo pipefail

# Build MyHub.app and package it into a drag-to-Applications MyHub-macOS.dmg
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "$ROOT_DIR"

if [ ! -d ".venv-mac" ]; then
  python3 -m venv .venv-mac
fi

.venv-mac/bin/pip install --upgrade pip
.venv-mac/bin/pip install -r macos/requirements-macos.txt

# Generate macOS .icns icon
.venv-mac/bin/python macos/make_icns.py
iconutil -c icns macos/MyHub.iconset -o macos/MyHub.icns

# Build standalone MyHub.app bundle (WKWebView)
.venv-mac/bin/pyinstaller \
  --noconfirm \
  --clean \
  --onedir \
  --windowed \
  --name "MyHub" \
  --icon "macos/MyHub.icns" \
  --osx-bundle-identifier "com.valhallatechrecovery.myhub" \
  --paths "backend" \
  --add-data "backend/web:web" \
  --add-data "backend/fortunes.py:backend" \
  --add-data "backend/moon.py:backend" \
  --add-data "backend/server.py:backend" \
  macos/myhub_mac.py

# Package MyHub.app into a compressed drag-to-Applications .dmg
rm -rf dist/dmg-staging dist/MyHub-macOS.dmg
mkdir -p dist/dmg-staging
cp -R dist/MyHub.app dist/dmg-staging/
ln -s /Applications dist/dmg-staging/Applications

hdiutil create \
  -volname "MyHub" \
  -srcfolder dist/dmg-staging \
  -ov \
  -format UDZO \
  dist/MyHub-macOS.dmg

rm -rf dist/dmg-staging macos/MyHub.iconset

echo ""
echo "Build complete: dist/MyHub-macOS.dmg"
