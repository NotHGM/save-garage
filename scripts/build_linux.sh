#!/bin/bash
# Builds build_out/dist/SaveGarage (a folder with the SaveGarage executable) and SaveGarage-linux.tar.gz.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PY="${PYTHON:-python3}"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt pyinstaller

.venv/bin/python -m PyInstaller "$ROOT/engine/main.py" --name SaveGarage --onedir --noconfirm --clean \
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
tar -C build_out/dist -czf build_out/dist/SaveGarage-linux.tar.gz SaveGarage
echo "Built build_out/dist/SaveGarage"
