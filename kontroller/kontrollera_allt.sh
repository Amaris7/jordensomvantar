#!/bin/sh
# Kör allt lokalt innan du lägger upp: bygg, validera, testa.
set -e
cd "$(dirname "$0")/.."
PY="${PY:-../Verktyg/.venv/bin/python}"
$PY bygg.py
$PY kontroller/validera.py "$@"
CHROMIUM_PATH="${CHROMIUM_PATH:-$(ls -d ~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell 2>/dev/null | tail -1)}" \
  $PY -m pytest tester/ -q
