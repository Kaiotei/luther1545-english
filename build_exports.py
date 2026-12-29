#!/usr/bin/env python3
"""Export Martin Luther's 1545 Bible into open Bible-software data formats.

Uses only the Python standard library.

Outputs under exports/:
  json/Luther1545_English_scrollmapper.json   66-book scrollmapper/bible_databases schema
  json/Luther1545_English_full.json           76-book bilingual + annotated JSON
  csv/Luther1545_English_scrollmapper.csv     66-book Book,Chapter,Verse,Text CSV
  csv/Luther1545_English_verses.csv           76-book bilingual + notes/xrefs CSV
  csv/Luther1545_English_notes.csv            3,671 Luther margin notes (EN + DE) CSV
  sqlite/Luther1545_English.sqlite            SQLite DB with external-content FTS5 search
  osis/Luther1545_English.osis.xml            OSIS 2.1.1 XML (76 books, milestoned)
  usfm/01_GEN.usfm .. 76_MAN.usfm             USFM 3.0 per-book files
  sword/mods.d/luther1545en.conf              CrossWire SWORD module config
  sword/build_sword_module.sh                 Reproducible osis2mod build script
  README.md                                   Format documentation & install instructions
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import check
import kit_common as kit

# Standard OSIS 2.1.1 and USFM 3.0 book codes mapped by books.json "number" (1..76).
BOOK_CODES: dict[int, tuple[str, str]] = {
    1: ("Gen", "GEN"),
    2: ("Exod", "EXO"),
    3: ("Lev", "LEV"),
    4: ("Num", "NUM"),
    5: ("Deut", "DEU"),
    6: ("Josh", "JOS"),
    7: ("Judg", "JDG"),
    8: ("Ruth", "RUT"),
    9: ("1Sam", "1SA"),
    10: ("2Sam", "2SA"),
    11: ("1Kgs", "1KI"),
    12: ("2Kgs", "2KI"),
    13: ("1Chr", "1CH"),
    14: ("2Chr", "2CH"),
    15: ("Ezra", "EZR"),
    16: ("Neh", "NEH"),
    17: ("Esth", "EST"),
    18: ("Job", "JOB"),
    19: ("Ps", "PSA"),
    20: ("Prov", "PRO"),
    21: ("Eccl", "ECC"),
    22: ("Song", "SNG"),
    23: ("Isa", "ISA"),
    24: ("Jer", "JER"),
    25: ("Lam", "LAM"),
    26: ("Ezek", "EZK"),
    27: ("Dan", "DAN"),
    28: ("Hos", "HOS"),
    29: ("Joel", "JOL"),
    30: ("Amos", "AMO"),
    31: ("Obad", "OBA"),
    32: ("Jonah", "JON"),
    33: ("Mic", "MIC"),
    34: ("Nah", "NAM"),
    35: ("Hab", "HAB"),
    36: ("Zeph", "ZEP"),
    37: ("Hag", "HAG"),
    38: ("Zech", "ZEC"),
    39: ("Mal", "MAL"),
    40: ("Matt", "MAT"),
    41: ("Mark", "MRK"),
    42: ("Luke", "LUK"),
    43: ("John", "JHN"),
    44: ("Acts", "ACT"),
    45: ("Rom", "ROM"),
    46: ("1Cor", "1CO"),
    47: ("2Cor", "2CO"),
    48: ("Gal", "GAL"),
    49: ("Eph", "EPH"),
    50: ("Phil", "PHP"),
    51: ("Col", "COL"),
    52: ("1Thess", "1TH"),
    53: ("2Thess", "2TH"),
    54: ("1Tim", "1TI"),
    55: ("2Tim", "2TI"),
    56: ("Titus", "TIT"),
    57: ("Phlm", "PHM"),
    58: ("Heb", "HEB"),
    59: ("Jas", "JAS"),
    60: ("1Pet", "1PE"),
    61: ("2Pet", "2PE"),
    62: ("1John", "1JN"),
    63: ("2John", "2JN"),
    64: ("3John", "3JN"),
    65: ("Jude", "JUD"),
    66: ("Rev", "REV"),
    # Apocrypha
    67: ("Jdt", "JDT"),
    68: ("Wis", "WIS"),
    69: ("Tob", "TOB"),
    70: ("Sir", "SIR"),
    71: ("Bar", "BAR"),
    72: ("1Macc", "1MA"),
    73: ("2Macc", "2MA"),
    74: ("AddDan", "DAG"),
    75: ("AddEsth", "ESG"),
    76: ("PrMan", "MAN"),
}

SECTION_ORDER = ("Old Testament", "Apocrypha", "New Testament")


def esc(text: str) -> str:
    return xml_escape(text, {'"': "&quot;"})


def clean_xref(raw: str) -> str:
    return re.sub(r"^XREF:\s*", "", raw.strip(), flags=re.IGNORECASE).strip()


def clean_note(raw: str) -> str:
    return re.sub(r"^NOTE:\s*", "", raw.strip(), flags=re.IGNORECASE).strip()


def load_corpus() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Load all 76 books paired 1-to-1 (source 1545 German + output English)."""
    books_meta = kit.load_json(kit.BOOKS_PATH)
    totals = books_meta["totals"]
    corpus: list[dict[str, Any]] = []

    for b in books_meta["books"]:
        osis_id, usfm_id = BOOK_CODES[b["number"]]
        chapters: list[dict[str, Any]] = []
        for ch in b["chapter_numbers"]:
            src_path = kit.source_chapter_path(b, ch)
            out_path = kit.output_chapter_path(b, ch)
            src_err, src_blocks = check.parse_chapter(src_path.read_text(encoding="utf-8"))
            out_err, out_blocks = check.parse_chapter(out_path.read_text(encoding="utf-8"))
            if src_err or out_err:
                raise ValueError(f"Parse error in {b['folder']} ch{ch:03d}: {src_err or out_err}")
            if len(src_blocks) != len(out_blocks):
                raise ValueError(f"Verse count mismatch in {b['folder']} ch{ch:03d}")

            verses: list[dict[str, Any]] = []
            for sb, ob in zip(src_blocks, out_blocks):
                if sb.key != ob.key:
                    raise ValueError(f"Verse key mismatch in {b['folder']} ch{ch:03d}: {sb.key} != {ob.key}")
                notes: list[dict[str, str]] = []
                for idx in range(max(len(ob.notes), len(sb.notes))):
                    en_n = clean_note(ob.notes[idx]) if idx < len(ob.notes) else ""
                    de_n = clean_note(sb.notes[idx]) if idx < len(sb.notes) else ""
                    notes.append({"english": en_n, "german": de_n})
                xrefs = [clean_xref(x) for x in ob.xrefs if clean_xref(x)]
                verses.append({
                    "verse": ob.verse,
                    "english": ob.text,
                    "german": sb.text,
                    "notes": notes,
                    "xrefs": xrefs,
                })
            chapters.append({"chapter": ch, "verses": verses})

        corpus.append({
            "number": b["number"],
            "folder": b["folder"],
            "english": b["english"],
            "german": b["german"],
            "short": b["short"],
            "section": b["section"],
            "osis_id": osis_id,
            "usfm_id": usfm_id,
            "chapters_count": len(chapters),
            "verses_count": sum(len(c["verses"]) for c in chapters),
            "chapters": chapters,
        })
    return totals, corpus


def write_json_exports(out_dir: Path, totals: dict[str, Any], corpus: list[dict[str, Any]]) -> None:
    json_dir = out_dir / "json"
    json_dir.mkdir(parents=True, exist_ok=True)

    # 1) scrollmapper/bible_databases schema (66-book Protestant canon)
    sm_books = []
    for b in corpus:
        if b["section"] == "Apocrypha":
            continue
        sm_books.append({
            "name": b["english"],
            "chapters": [
                {
                    "chapter": c["chapter"],
                    "verses": [{"verse": v["verse"], "text": v["english"]} for v in c["verses"]],
                }
                for c in b["chapters"]
            ],
        })
    sm_payload = {
        "translation": "Luther 1545 (Letzte Hand) — English (1333 Covenant)",
        "books": sm_books,
    }
    (json_dir / "Luther1545_English_scrollmapper.json").write_text(
        json.dumps(sm_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # 2) Full 76-book bilingual + annotated JSON (compact separators to keep file size lean)
    full_payload = {
        "metadata": {
            "title": "Martin Luther's 1545 Bible (Letzte Hand) — Direct English Translation",
            "publisher": "1333 Covenant (https://1333covenant.com)",
            "repository": "https://github.com/Kaiotei/luther1545-english",
            "license": "MIT (English translation & tooling); Public Domain (1545 German source LUT.1545.LH)",
            "disclaimer": (
                "This is an ongoing project and I am inviting English speakers and German speakers "
                "of many backgrounds to run independent audits, as well as religious leaders and "
                "organizations, as to keep improving to an acceptable end result at some point in "
                "the future. Soli Deo gloria."
            ),
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "totals": totals,
        },
        "books": [
            {
                "number": b["number"],
                "folder": b["folder"],
                "english": b["english"],
                "german": b["german"],
                "short": b["short"],
                "section": b["section"],
                "osis_id": b["osis_id"],
                "usfm_id": b["usfm_id"],
                "chapters": b["chapters"],
            }
            for b in corpus
        ],
    }
    (json_dir / "Luther1545_English_full.json").write_text(
        json.dumps(full_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )


def write_csv_exports(out_dir: Path, corpus: list[dict[str, Any]]) -> None:
    csv_dir = out_dir / "csv"
    csv_dir.mkdir(parents=True, exist_ok=True)

    with (csv_dir / "Luther1545_English_scrollmapper.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Book", "Chapter", "Verse", "Text"])
        for b in corpus:
            if b["section"] == "Apocrypha":
                continue
            for c in b["chapters"]:
                for v in c["verses"]:
                    w.writerow([b["english"], c["chapter"], v["verse"], v["english"]])

    with (csv_dir / "Luther1545_English_verses.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "book_number", "book", "german_book", "section", "chapter", "verse",
            "english_text", "german_text", "notes", "xrefs",
        ])
        for b in corpus:
            for c in b["chapters"]:
                for v in c["verses"]:
                    notes_str = " | ".join(n["english"] for n in v["notes"] if n["english"])
                    xrefs_str = "; ".join(v["xrefs"])
                    w.writerow([
                        b["number"], b["english"], b["german"], b["section"],
                        c["chapter"], v["verse"], v["english"], v["german"],
                        notes_str, xrefs_str,
                    ])

    with (csv_dir / "Luther1545_English_notes.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "book_number", "book", "section", "chapter", "verse", "note_index",
            "english_note", "german_note",
        ])
        for b in corpus:
            for c in b["chapters"]:
                for v in c["verses"]:
                    for idx, n in enumerate(v["notes"], 1):
                        w.writerow([
                            b["number"], b["english"], b["section"],
                            c["chapter"], v["verse"], idx, n["english"], n["german"],
                        ])


def write_sqlite_export(out_dir: Path, totals: dict[str, Any], corpus: list[dict[str, Any]]) -> None:
    db_dir = out_dir / "sqlite"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = db_dir / "Luther1545_English.sqlite"
    if db_path.exists():
        db_path.unlink()

    con = sqlite3.connect(str(db_path))
    try:
        cur = con.cursor()
        cur.executescript("""
            CREATE TABLE metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE books (
                id INTEGER PRIMARY KEY,
                folder TEXT NOT NULL UNIQUE,
                english TEXT NOT NULL,
                german TEXT NOT NULL,
                short TEXT NOT NULL,
                section TEXT NOT NULL,
                osis_id TEXT NOT NULL,
                usfm_id TEXT NOT NULL,
                chapters INTEGER NOT NULL,
                verses INTEGER NOT NULL
            );
            CREATE TABLE verses (
                id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL REFERENCES books(id),
                chapter INTEGER NOT NULL,
                verse INTEGER NOT NULL,
                english_text TEXT NOT NULL,
                german_text TEXT NOT NULL
            );
            CREATE INDEX idx_verses_ref ON verses(book_id, chapter, verse);
            CREATE TABLE notes (
                id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL REFERENCES books(id),
                chapter INTEGER NOT NULL,
                verse INTEGER NOT NULL,
                note_index INTEGER NOT NULL,
                english_note TEXT NOT NULL,
                german_note TEXT NOT NULL
            );
            CREATE INDEX idx_notes_ref ON notes(book_id, chapter, verse);
            CREATE TABLE xrefs (
                id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL REFERENCES books(id),
                chapter INTEGER NOT NULL,
                verse INTEGER NOT NULL,
                xref_text TEXT NOT NULL
            );
            CREATE INDEX idx_xrefs_ref ON xrefs(book_id, chapter, verse);
            CREATE VIRTUAL TABLE verses_fts USING fts5(
                english_text,
                german_text,
                content='verses',
                content_rowid='id'
            );
        """)

        meta_rows = [
            ("title", "Martin Luther's 1545 Bible (Letzte Hand) — English Translation"),
            ("publisher", "1333 Covenant (https://1333covenant.com)"),
            ("repository", "https://github.com/Kaiotei/luther1545-english"),
            ("license", "MIT (English translation & tooling); Public Domain (1545 German source LUT.1545.LH)"),
            ("generated_utc", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
            ("books", str(totals["books"])),
            ("chapters", str(totals["chapters"])),
            ("verses", str(totals["verses"])),
            ("notes", str(totals["notes"])),
            ("xrefs", str(totals["xrefs"])),
        ]
        cur.executemany("INSERT INTO metadata(key, value) VALUES (?, ?)", meta_rows)

        book_rows = []
        verse_rows = []
        note_rows = []
        xref_rows = []
        vid = 0
        nid = 0
        xid = 0
        for b in corpus:
            book_rows.append((
                b["number"], b["folder"], b["english"], b["german"], b["short"],
                b["section"], b["osis_id"], b["usfm_id"], b["chapters_count"], b["verses_count"],
            ))
            for c in b["chapters"]:
                ch = c["chapter"]
                for v in c["verses"]:
                    vid += 1
                    verse_rows.append((vid, b["number"], ch, v["verse"], v["english"], v["german"]))
                    for idx, n in enumerate(v["notes"], 1):
                        nid += 1
                        note_rows.append((nid, b["number"], ch, v["verse"], idx, n["english"], n["german"]))
                    for x in v["xrefs"]:
                        xid += 1
                        xref_rows.append((xid, b["number"], ch, v["verse"], x))

        cur.executemany(
            "INSERT INTO books(id, folder, english, german, short, section, osis_id, usfm_id, chapters, verses) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            book_rows,
        )
        cur.executemany(
            "INSERT INTO verses(id, book_id, chapter, verse, english_text, german_text) VALUES (?, ?, ?, ?, ?, ?)",
            verse_rows,
        )
        cur.executemany(
            "INSERT INTO notes(id, book_id, chapter, verse, note_index, english_note, german_note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            note_rows,
        )
        cur.executemany(
            "INSERT INTO xrefs(id, book_id, chapter, verse, xref_text) VALUES (?, ?, ?, ?, ?)",
            xref_rows,
        )
        cur.execute("INSERT INTO verses_fts(verses_fts) VALUES('rebuild')")
        con.commit()
        cur.execute("VACUUM")
    finally:
        con.close()


def write_osis_export(out_dir: Path, corpus: list[dict[str, Any]]) -> None:
    osis_dir = out_dir / "osis"
    osis_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    by_sec: dict[str, list[dict[str, Any]]] = {s: [] for s in SECTION_ORDER}
    for b in corpus:
        by_sec[b["section"]].append(b)

    lines: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace"',
        '      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
        '      xsi:schemaLocation="http://www.bibletechnologies.net/2003/OSIS/namespace '
        'http://www.bibletechnologies.net/osisCore.2.1.1.xsd">',
        '  <osisText osisIDWork="Luther1545En" osisRefWork="Bible" xml:lang="en" canonical="true">',
        '    <header>',
        f'      <revisionDesc><date>{today}</date><p>Direct English translation of Luther 1545 (Letzte Hand), post-audit public release.</p></revisionDesc>',
        '      <work osisWork="Luther1545En">',
        '        <title>Martin Luther’s 1545 Bible (Letzte Hand) — English Translation</title>',
        '        <creator role="aut">Martin Luther</creator>',
        '        <contributor role="trl">Kaiotei / 1333 Covenant (https://1333covenant.com)</contributor>',
        f'        <date>{today}</date>',
        '        <description>Direct modern-English translation of Martin Luther’s 1545 German Bible (Biblia Deudsch / Letzte Hand), including the Apocrypha, 3,671 marginal study notes, and 2,335 cross-references.</description>',
        '        <publisher>1333 Covenant</publisher>',
        '        <type type="OSIS">Bible</type>',
        '        <identifier type="OSIS">Bible.en.Luther1545En.2026</identifier>',
        '        <source>Zefania XML LUT.1545.LH / CrossWire GerLut1545lh (Public Domain), verified against 1545 Wittenberg scans</source>',
        '        <language type="IETF">en</language>',
        '        <rights type="x-license">MIT License (Copyright (c) 2026 Kaiotei); 1545 German source is Public Domain.</rights>',
        '        <refSystem>Bible.Luther</refSystem>',
        '      </work>',
        '    </header>',
    ]

    for sec in SECTION_ORDER:
        lines.append(f'    <div type="bookGroup">')
        lines.append(f'      <title>{esc(sec)}</title>')
        for b in sorted(by_sec[sec], key=lambda x: x["number"]):
            oid = b["osis_id"]
            lines.append(f'      <div type="book" osisID="{oid}" canonical="{"true" if sec != "Apocrypha" else "false"}">')
            lines.append(f'        <title type="main">{esc(b["english"])}</title>')
            for c in b["chapters"]:
                ch = c["chapter"]
                ch_id = f"{oid}.{ch}"
                lines.append(f'        <chapter osisID="{ch_id}" sID="{ch_id}"/>')
                for v in c["verses"]:
                    vs = v["verse"]
                    v_id = f"{oid}.{ch}.{vs}"
                    notes_xml = "".join(
                        f'<note type="study" osisRef="{v_id}" n="{idx}">{esc(n["english"])}</note>'
                        for idx, n in enumerate(v["notes"], 1)
                        if n["english"]
                    )
                    xrefs_xml = "".join(
                        f'<note type="crossReference" osisRef="{v_id}">{esc(x)}</note>'
                        for x in v["xrefs"]
                    )
                    lines.append(
                        f'        <verse osisID="{v_id}" sID="{v_id}"/>'
                        f'{esc(v["english"])}{notes_xml}{xrefs_xml}'
                        f'<verse eID="{v_id}"/>'
                    )
                lines.append(f'        <chapter eID="{ch_id}"/>')
            lines.append('      </div>')
        lines.append('    </div>')

    lines.extend([
        '  </osisText>',
        '</osis>',
        '',
    ])
    (osis_dir / "Luther1545_English.osis.xml").write_text("\n".join(lines), encoding="utf-8")


def write_usfm_exports(out_dir: Path, corpus: list[dict[str, Any]]) -> None:
    usfm_dir = out_dir / "usfm"
    usfm_dir.mkdir(parents=True, exist_ok=True)
    for b in corpus:
        uid = b["usfm_id"]
        lines = [
            f"\\id {uid} Luther 1545 (Letzte Hand) English — 1333 Covenant (MIT)",
            "\\ide UTF-8",
            f"\\h {b['english']}",
            f"\\toc1 {b['english']}",
            f"\\toc2 {b['english']}",
            f"\\toc3 {uid}",
            f"\\mt1 {b['english']}",
        ]
        for c in b["chapters"]:
            ch = c["chapter"]
            lines.append(f"\\c {ch}")
            lines.append("\\p")
            for v in c["verses"]:
                vs = v["verse"]
                extra = ""
                for n in v["notes"]:
                    if n["english"]:
                        extra += f" \\f + \\fr {ch}:{vs} \\ft {n['english']}\\f*"
                for x in v["xrefs"]:
                    extra += f" \\x + \\xo {ch}:{vs} \\xt {x}\\x*"
                lines.append(f"\\v {vs} {v['english']}{extra}")
        (usfm_dir / f"{b['number']:02d}_{uid}.usfm").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )


def write_sword_packaging(out_dir: Path) -> None:
    sword_dir = out_dir / "sword"
    mods_dir = sword_dir / "mods.d"
    mods_dir.mkdir(parents=True, exist_ok=True)
    (sword_dir / "modules" / "texts" / "ztext" / "luther1545en").mkdir(parents=True, exist_ok=True)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    conf = f"""[Luther1545En]
DataPath=./modules/texts/ztext/luther1545en/
ModDrv=zText
SourceType=OSIS
Encoding=UTF-8
CompressType=ZIP
BlockType=CHAPTER
Versification=Luther
OSISVersion=2.1.1
GlobalOptionFilter=OSISFootnotes
GlobalOptionFilter=OSISScripref
Lang=en
MinimumVersion=1.7.0
SwordVersionDate={today}
Version=1.0.0
History_1.0.0=Initial public release after multi-pass pre-publication audit ({today})
Description=Martin Luther's 1545 Bible (Letzte Hand) — Direct English Translation
About=Direct modern-English translation of Martin Luther's 1545 German Bible (Biblia Deudsch / Letzte Hand), covering all 76 books (39 OT, 27 NT, 10 Apocrypha), 3,671 translated marginal study notes, and 2,335 cross-references.\\par Published with 1333 Covenant (https://1333covenant.com).\\par Repository: https://github.com/Kaiotei/luther1545-english\\par Disclaimer: This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future. Soli Deo gloria.
TextSource=Zefania XML LUT.1545.LH / CrossWire GerLut1545lh (Public Domain), verified against 1545 Wittenberg scans
DistributionLicense=MIT
"""
    (mods_dir / "luther1545en.conf").write_text(conf, encoding="utf-8")

    build_sh = """#!/usr/bin/env bash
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
    v_pat = re.compile(r'<verse osisID="([^"]+)" sID="[^"]+"/>(.*?)<verse eID="\\1"/>', re.S)
    kept_parts = []
    extra_parts = []
    in_extra = False
    for line in body.splitlines(keepends=True):
        cm = re.search(r'<chapter osisID="[^"]+\\.(\\d+)" sID=', line)
        if cm and int(cm.group(1)) > keep_ch:
            in_extra = True
            continue
        if re.search(r'<chapter eID="[^"]+\\.(\\d+)"/>', line):
            cnum = int(re.search(r'<chapter eID="[^"]+\\.(\\d+)"/>', line).group(1))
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
        new_body = new_body.rstrip() + f'\\n        <chapter eID="{book_id}.{keep_ch}"/>\\n      '
    return xml_text[:m.start()] + head + new_body + tail + xml_text[m.end():]

# Luther v11n limits verified against Ubuntu libsword-utils osis2mod:
#   AddDan: ch 1..3 (ch 3 max 26 in our source, folds ch 4 inline into AddDan.3.26)
#   AddEsth: ch 1..4 (max v 12, folds 4.13 and ch 5..7 inline into AddEsth.4.12)
#   PrMan: ch 1 (max v 15, folds 1.16 inline into PrMan.1.15)
xml = fold_book(xml, "AddDan", 3, 26)
xml = fold_book(xml, "AddEsth", 4, 12)
xml = fold_book(xml, "PrMan", 1, 15)

open(dst, "w", encoding="utf-8", newline="\\n").write(xml)
print(f"Prepared SWORD-compatible OSIS at {dst} ({len(xml)} chars)")
PY

mkdir -p "$MOD_DIR"
rm -f "$MOD_DIR"/* "$OUT_ZIP"

timeout 120 osis2mod "$MOD_DIR" "$TMP_OSIS" -z -b 3 -v Luther -N < /dev/null
ls -lh "$MOD_DIR"
test -s "$MOD_DIR/nt.czz" -o -s "$MOD_DIR/ot.czz"

(cd "$SCRIPT_DIR" && zip -r "$OUT_ZIP" mods.d/luther1545en.conf modules/texts/ztext/luther1545en/)

echo "Built $OUT_ZIP"
echo "Install by unzipping into ~/.sword (Linux/macOS), %APPDATA%\\\\Sword (Windows),"
echo "or importing Luther1545En.zip directly in AndBible / Xiphos / BibleTime / PocketSword."
"""
    with (sword_dir / "build_sword_module.sh").open("w", encoding="utf-8", newline="\n") as f:
        f.write(build_sh)


def write_exports_readme(out_dir: Path) -> None:
    readme = """# Open Bible-Software Data Formats

Generated directly from the audited `source/` (1545 German) and `output/` (English) files using `py build_exports.py` (Python standard library only).

| Format | Path | Scope | Notes |
| :--- | :--- | :--- | :--- |
| **JSON (`scrollmapper` schema)** | `json/Luther1545_English_scrollmapper.json` | 66-book canon | Exact `scrollmapper/bible_databases` structure for direct PR submission |
| **JSON (Full Bilingual)** | `json/Luther1545_English_full.json` | 76 books + Apocrypha | Paired English & 1545 German, 3,671 bilingual `NOTE`s, 2,335 `XREF`s |
| **CSV (`scrollmapper` schema)** | `csv/Luther1545_English_scrollmapper.csv` | 66-book canon | `Book,Chapter,Verse,Text` |
| **CSV (Full Bilingual Verses)** | `csv/Luther1545_English_verses.csv` | 76 books + Apocrypha | English, 1545 German, notes, and xrefs |
| **CSV (Luther Notes Only)** | `csv/Luther1545_English_notes.csv` | 3,671 notes | Paired English & 1545 German marginal notes |
| **SQLite + FTS5** | `sqlite/Luther1545_English.sqlite` | 76 books + Apocrypha | Indexed relational DB with external-content FTS5 search (`verses_fts`) |
| **OSIS 2.1.1 XML** | `osis/Luther1545_English.osis.xml` | 76 books + Apocrypha | Milestoned `<chapter>` & `<verse>`, `<note type="study">` & `crossReference` |
| **USFM 3.0** | `usfm/01_GEN.usfm` .. `76_MAN.usfm` | 76 books + Apocrypha | Standard Paratext / USFM markers with inline `\\f` and `\\x` |
| **CrossWire SWORD** | `sword/` | 76 books + Apocrypha | `mods.d/luther1545en.conf` + reproducible `build_sword_module.sh` (`osis2mod`) |

## SQLite Quick Queries

```sql
-- Look up Romans 3:28
SELECT b.english, v.chapter, v.verse, v.english_text, v.german_text
FROM verses v JOIN books b ON b.id = v.book_id
WHERE b.english = 'Romans' AND v.chapter = 3 AND v.verse = 28;

-- Full-text search across English and 1545 German using FTS5
SELECT b.english, v.chapter, v.verse, v.english_text
FROM verses_fts f
JOIN verses v ON v.id = f.rowid
JOIN books b ON b.id = v.book_id
WHERE verses_fts MATCH '"through faith alone"'
LIMIT 20;
```

## Submitting to `scrollmapper/bible_databases`

Use `json/Luther1545_English_scrollmapper.json` and `csv/Luther1545_English_scrollmapper.csv` — both match the upstream 66-book schema (`translation`/`books`/`chapters`/`verses` and `Book,Chapter,Verse,Text`).

## Building the CrossWire SWORD Module (Xiphos, AndBible, PocketSword, BibleTime)

With CrossWire SWORD tools (`osis2mod`) installed:

```bash
cd exports/sword
bash build_sword_module.sh
```

This outputs `Luther1545En.zip` using `Versification=Luther` (`-v Luther -z -b 3 -N`), which preserves both Luther's marginal study notes (`OSISFootnotes`) and cross-references (`OSISScripref`).

## License

- **English translation & export files:** MIT License — Copyright (c) 2026 Kaiotei ([1333 Covenant](https://1333covenant.com)).
- **1545 German source (`LUT.1545.LH`):** Public Domain.
"""
    (out_dir / "README.md").write_text(readme, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    p = argparse.ArgumentParser(description="Export Luther 1545 English to open Bible formats.")
    p.add_argument("--out-dir", default=str(kit.ROOT / "exports"), help="Output directory. Default: exports/")
    args = p.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    totals, corpus = load_corpus()

    print("Writing JSON exports...")
    write_json_exports(out_dir, totals, corpus)
    print("Writing CSV exports...")
    write_csv_exports(out_dir, corpus)
    print("Writing SQLite + FTS5 export...")
    write_sqlite_export(out_dir, totals, corpus)
    print("Writing OSIS 2.1.1 XML export...")
    write_osis_export(out_dir, corpus)
    print("Writing USFM 3.0 exports (76 files)...")
    write_usfm_exports(out_dir, corpus)
    print("Writing CrossWire SWORD packaging...")
    write_sword_packaging(out_dir)
    write_exports_readme(out_dir)

    print(f"Done. Exported to {out_dir}")
    for path in sorted(out_dir.rglob("*")):
        if path.is_file() and path.parent.name != "usfm":
            print(f"  {path.relative_to(out_dir)}: {path.stat().st_size / (1024 * 1024):.2f} MB")
    usfm_files = list((out_dir / "usfm").glob("*.usfm"))
    usfm_total = sum(p.stat().st_size for p in usfm_files) / (1024 * 1024)
    print(f"  usfm/*.usfm ({len(usfm_files)} files): {usfm_total:.2f} MB total")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
