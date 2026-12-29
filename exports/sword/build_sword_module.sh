#!/usr/bin/env bash
set -euo pipefail

# Build a ready-to-install CrossWire SWORD module ZIP from the OSIS XML.
# Requires `osis2mod` from the CrossWire SWORD library (`libsword-utils` on Debian/Ubuntu,
# `brew install sword` on macOS, or CrossWire Windows CLI binaries).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OSIS_FILE="$SCRIPT_DIR/../osis/Luther1545_English.osis.xml"
MOD_DIR="$SCRIPT_DIR/modules/texts/ztext/luther1545en"
OUT_ZIP="$SCRIPT_DIR/Luther1545En.zip"

mkdir -p "$MOD_DIR"
rm -f "$MOD_DIR"/* "$OUT_ZIP"

timeout 180 osis2mod "$MOD_DIR" "$OSIS_FILE" -z -b 3 -v Luther -N < /dev/null
ls -lh "$MOD_DIR"
test -s "$MOD_DIR/nt.czz" -o -s "$MOD_DIR/ot.czz"

(cd "$SCRIPT_DIR" && zip -r "$OUT_ZIP" mods.d/luther1545en.conf modules/texts/ztext/luther1545en/)

echo "Built $OUT_ZIP"
echo "Install by unzipping into ~/.sword (Linux/macOS), %APPDATA%\\Sword (Windows),"
echo "or importing Luther1545En.zip directly in AndBible / Xiphos / BibleTime / PocketSword."
