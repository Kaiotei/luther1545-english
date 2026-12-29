#!/usr/bin/env bash
set -euo pipefail

# Build a ready-to-install CrossWire SWORD module ZIP from the OSIS XML.
# Requires `osis2mod` from the CrossWire SWORD library (`libsword-utils` on Debian/Ubuntu,
# `brew install sword` on macOS, or CrossWire Windows CLI binaries) and `python3`.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OSIS_FILE="$SCRIPT_DIR/../osis/Luther1545_English.osis.xml"
MOD_DIR="$SCRIPT_DIR/modules/texts/ztext/luther1545en"
OUT_ZIP="$SCRIPT_DIR/Luther1545En.zip"
TMP_OSIS="$(mktemp /tmp/luther1545_sword.XXXXXX.xml)"
trap 'rm -f "$TMP_OSIS"' EXIT

# Fold Apocrypha verses beyond CrossWire's `Luther` v11n bounds into the last valid
# verse of each book (preserving 100% of text, notes, and xrefs inline) to avoid
# CrossWire MODTOOLS-108 infinite loop in older distro `osis2mod` builds.
python3 - "$OSIS_FILE" "$TMP_OSIS" << 'PY'
import re, sys

src, dst = sys.argv[1], sys.argv[2]
xml = open(src, encoding="utf-8").read()

# Replace unnecessary &quot; in text nodes (keep attributes untouched)
xml = re.sub(r">([^<]*)<", lambda m: ">" + m.group(1).replace("&quot;", '"') + "<", xml)

def fold_book(xml_text: str, book_id: str, keep_ch: int, keep_v: int) -> str:
    pat = re.compile(
        rf'(<div type="book" osisID="{re.escape(book_id)}"[^>]*>)(.*?)(</div>)',
        re.S,
    )
    m = pat.search(xml_text)
    if not m:
        return xml_text
    head, body, tail = m.group(1), m.group(2), m.group(3)
    target_id = f"{book_id}.{keep_ch}.{keep_v}"
    v_pat = re.compile(r'<verse osisID="([^"]+)" sID="[^"]+"/>(.*?)<verse eID="\1"/>', re.S)
    kept_parts = []
    extra_parts = []
    in_extra = False
    for line in body.splitlines(keepends=True):
        cm = re.search(r'<chapter osisID="[^"]+\.(\d+)" sID=', line)
        if cm and int(cm.group(1)) > keep_ch:
            in_extra = True
            continue
        if re.search(r'<chapter eID="[^"]+\.(\d+)"/>', line):
            cnum = int(re.search(r'<chapter eID="[^"]+\.(\d+)"/>', line).group(1))
            if cnum > keep_ch:
                continue
        vm = v_pat.search(line)
        if vm:
            vid, content = vm.group(1), vm.group(2)
            parts = vid.split(".")
            cnum, vnum = int(parts[1]), int(parts[2])
            if in_extra or cnum > keep_ch or (cnum == keep_ch and vnum > keep_v):
                extra_parts.append(f" [{cnum}:{vnum}] {content}")
                continue
        kept_parts.append(line)

    new_body = "".join(kept_parts)
    if extra_parts:
        marker = f'<verse eID="{target_id}"/>'
        assert marker in new_body, f"Missing target verse {target_id}"
        new_body = new_body.replace(marker, "".join(extra_parts) + marker, 1)
    # Close keep_ch if extra chapters had removed its end tag
    if f'<chapter eID="{book_id}.{keep_ch}"/>' not in new_body:
        new_body = new_body.rstrip() + f'\n        <chapter eID="{book_id}.{keep_ch}"/>\n      '
    return xml_text[:m.start()] + head + new_body + tail + xml_text[m.end():]

# Luther v11n limits verified against Ubuntu libsword-utils osis2mod:
#   AddDan: ch 1..3 (ch 3 max 26 in our source, folds ch 4 inline into AddDan.3.26)
#   AddEsth: ch 1..4 (max v 12, folds 4.13 and ch 5..7 inline into AddEsth.4.12)
#   PrMan: ch 1 (max v 15, folds 1.16 inline into PrMan.1.15)
xml = fold_book(xml, "AddDan", 3, 26)
xml = fold_book(xml, "AddEsth", 4, 12)
xml = fold_book(xml, "PrMan", 1, 15)

open(dst, "w", encoding="utf-8", newline="\n").write(xml)
print(f"Prepared SWORD-compatible OSIS at {dst} ({len(xml)} chars)")
PY

mkdir -p "$MOD_DIR"
rm -f "$MOD_DIR"/* "$OUT_ZIP"

timeout 120 osis2mod "$MOD_DIR" "$TMP_OSIS" -z -b 3 -v Luther -N < /dev/null
ls -lh "$MOD_DIR"
test -s "$MOD_DIR/nt.czz" -o -s "$MOD_DIR/ot.czz"

(cd "$SCRIPT_DIR" && zip -r "$OUT_ZIP" mods.d/luther1545en.conf modules/texts/ztext/luther1545en/)

echo "Built $OUT_ZIP"
echo "Install by unzipping into ~/.sword (Linux/macOS), %APPDATA%\\Sword (Windows),"
echo "or importing Luther1545En.zip directly in AndBible / Xiphos / BibleTime / PocketSword."
