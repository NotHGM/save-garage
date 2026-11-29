#!/bin/bash
# Builds build_out/dist/SaveGarage.app and build_out/dist/SaveGarage-macos.zip for the CPU of the Mac that runs it.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PY="${PYTHON:-python3}"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt pyinstaller

.venv/bin/python -m PyInstaller "$ROOT/engine/main.py" --name SaveGarage --windowed --onedir --noconfirm --clean \
  --icon "$ROOT/assets/icon.icns" --osx-bundle-identifier io.github.nothgm.savegarage \
  --distpath build_out/dist --workpath build_out/work --specpath build_out \
  --paths "$ROOT/engine" \
  --add-data "$ROOT/vendor:vendor" --add-data "$ROOT/ui:ui" --add-data "$ROOT/engine/workers:engine/workers" \
  --add-data "$ROOT/LICENSE:." --add-data "$ROOT/NOTICE:." --add-data "$ROOT/CREDITS.md:." --add-data "$ROOT/README.md:." \
  --hidden-import app --hidden-import money --hidden-import stash --hidden-import emptybank --hidden-import garlic \
  --hidden-import savedit --hidden-import ammo_add --hidden-import statnames --hidden-import meanings --hidden-import hashnames --hidden-import gamelabels --hidden-import textlabels \
  --hidden-import itemnames --hidden-import savekeys --hidden-import savebrowse --hidden-import copyedits \
  --hidden-import featurelib --hidden-import jsonedit --hidden-import world --hidden-import player --hidden-import levels \
  --hidden-import growth --hidden-import fog --hidden-import fogdata --hidden-import guns --hidden-import gundata \
  --hidden-import vehicle_blocks --hidden-import vehicledata --hidden-import vehicle_editor \
  --hidden-import completiondata --hidden-import compendium --hidden-import discovery --hidden-import challenges --hidden-import cheatdata --hidden-import gyms \
  --hidden-import activities --hidden-import checklist --hidden-import tasks --hidden-import missions --hidden-import missiondata --hidden-import gangs --hidden-import robberies \
  --hidden-import fencing --hidden-import activities2 --hidden-import hoops --hidden-import vehicles_compendium --hidden-import collectibles2 \
  --hidden-import bootstrap --hidden-import updater --hidden-import ed25519 --hidden-import tarfile --hidden-import secrets \
  --hidden-import sqlite3 --hidden-import ipaddress --hidden-import select --hidden-import uuid --hidden-import hashlib \
  --hidden-import tempfile --hidden-import argparse --hidden-import contextlib --hidden-import stat --hidden-import zipfile \
  --hidden-import runpy --hidden-import urllib.parse \
  --collect-all cryptography --collect-all psutil

APP=build_out/dist/SaveGarage.app
PLIST="$APP/Contents/Info.plist"
# The UI lives in the browser, so no Dock icon; macOS asks before the app reaches the PS5 on the local network.
plutil -replace LSUIElement -bool true "$PLIST"
plutil -replace NSLocalNetworkUsageDescription -string "Finds your PS5 and moves your save over your home network." "$PLIST"
codesign --force --deep --sign - "$APP"
rm -f build_out/dist/SaveGarage-macos.zip
ditto -c -k --keepParent "$APP" build_out/dist/SaveGarage-macos.zip
echo "Built $APP"
