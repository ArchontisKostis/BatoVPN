#!/bin/bash
# package.sh: build the release zip.
#
# The zip mirrors the Batocera share, so installing is: unzip it into
# \\BATOCERA\share (or /userdata) and merge folders.
#
#   system/batovpn/{bin,lib,app,common,VERSION}
#   system/services/batovpn
#   roms/ports/BatoVPN.sh
#
# Usage: scripts/package.sh [OUT_DIR]   (default: dist/)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/dist}"
VERSION="$(tr -d '[:space:]' <"$ROOT/VERSION")"
NAME="batovpn-$VERSION"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

app_dir="$STAGE/system/batovpn"
mkdir -p "$app_dir" "$STAGE/system/services" "$STAGE/roms/ports" "$OUT"
OUT="$(cd "$OUT" && pwd)"  # zip runs from $STAGE, so a relative OUT would land there

cp -r "$ROOT/backend/bin" "$ROOT/backend/lib" "$app_dir/"
cp -r "$ROOT/app" "$app_dir/app"
cp -r "$ROOT/common" "$app_dir/common"
cp "$ROOT/VERSION" "$app_dir/VERSION"
cp "$ROOT/scripts/install.sh" "$app_dir/install.sh"
cp "$ROOT/integration/services/batovpn" "$STAGE/system/services/batovpn"
cp "$ROOT/integration/ports/BatoVPN.sh" "$STAGE/roms/ports/BatoVPN.sh"

find "$STAGE" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$STAGE" -name '*.pyc' -delete
chmod +x "$app_dir/bin/batovpn" "$app_dir/install.sh" "$STAGE/system/services/batovpn" "$STAGE/roms/ports/BatoVPN.sh"

rm -f "$OUT/$NAME.zip"
(cd "$STAGE" && zip -qr -X "$OUT/$NAME.zip" system roms)
echo "$OUT/$NAME.zip"
