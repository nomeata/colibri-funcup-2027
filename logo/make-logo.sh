#!/usr/bin/env bash

# Renders logo/logo.html to templates/static/icon-2027.png, using headless
# Chromium (needs network access for the fonts).

set -e
cd "$(dirname "$0")"
out=../templates/static/icon-2027.png
chromium --headless --disable-gpu --no-sandbox --hide-scrollbars \
  --default-background-color=00000000 --virtual-time-budget=5000 \
  --window-size=500,500 --screenshot="$PWD/$out" "file://$PWD/logo.html"
echo "Wrote $out"
