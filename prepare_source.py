#!/usr/bin/env python3
"""Split the Luther 1545 (Letzte Hand) Zefania XML into one plain-text file per chapter.

Run from the toolkit root:

    python prepare_source.py

By default this reads the bundled original XML under source/_original/.
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_XML_CANDIDATES = [
    ROOT / "source" / "_original" / "LUT.1545.LH.xml",
    ROOT / "_downloads" / "luther1545_lh_2012" / "SF_2012-08-14_DEUTSCH_LUT_1545_LH_(LUTHER 1545 (LETZTE HAND)).xml",
]

# German Luther / Zefania names -> English folder names (Protestant canon + Apocrypha).
BOOKS = [
    # n, german, short, english, folder, section
    (1, "1 Mose", "1Mo", "Genesis", "01_Genesis", "Old Testament"),
    (2, "2 Mose", "2Mo", "Exodus", "02_Exodus", "Old Testament"),
    (3, "3 Mose", "3Mo", "Leviticus", "03_Leviticus", "Old Testament"),
    (4, "4 Mose", "4Mo", "Numbers", "04_Numbers", "Old Testament"),
    (5, "5 Mose", "5Mo", "Deuteronomy", "05_Deuteronomy", "Old Testament"),
    (6, "Josua", "Jos", "Joshua", "06_Joshua", "Old Testament"),
    (7, "Richter", "Ri", "Judges", "07_Judges", "Old Testament"),
    (8, "Rut", "Rt", "Ruth", "08_Ruth", "Old Testament"),
    (9, "1 Samuel", "1Sam", "1 Samuel", "09_1_Samuel", "Old Testament"),
    (10, "2 Samuel", "2Sam", "2 Samuel", "10_2_Samuel", "Old Testament"),
    (11, "1 Könige", "1Kö", "1 Kings", "11_1_Kings", "Old Testament"),
    (12, "2 Könige", "2Kö", "2 Kings", "12_2_Kings", "Old Testament"),
    (13, "1 Chronik", "1Chr", "1 Chronicles", "13_1_Chronicles", "Old Testament"),
    (14, "2 Chronik", "2Chr", "2 Chronicles", "14_2_Chronicles", "Old Testament"),
    (15, "Esra", "Esr", "Ezra", "15_Ezra", "Old Testament"),
    (16, "Nehemia", "Neh", "Nehemiah", "16_Nehemiah", "Old Testament"),
    (17, "Ester", "Est", "Esther", "17_Esther", "Old Testament"),
    (18, "Hiob", "Hi", "Job", "18_Job", "Old Testament"),
    (19, "Psalm", "Ps", "Psalms", "19_Psalms", "Old Testament"),
    (20, "Sprüche", "Spr", "Proverbs", "20_Proverbs", "Old Testament"),
    (21, "Prediger", "Pred", "Ecclesiastes", "21_Ecclesiastes", "Old Testament"),
    (22, "Hohelied", "Hl", "Song of Songs", "22_Song_of_Songs", "Old Testament"),
    (23, "Jesaja", "Jes", "Isaiah", "23_Isaiah", "Old Testament"),
    (24, "Jeremia", "Jer", "Jeremiah", "24_Jeremiah", "Old Testament"),
    (25, "Klagelieder", "Kla", "Lamentations", "25_Lamentations", "Old Testament"),
    (26, "Hesekiel", "Hes", "Ezekiel", "26_Ezekiel", "Old Testament"),
    (27, "Daniel", "Dan", "Daniel", "27_Daniel", "Old Testament"),
    (28, "Hosea", "Hos", "Hosea", "28_Hosea", "Old Testament"),
    (29, "Joel", "Joe", "Joel", "29_Joel", "Old Testament"),
    (30, "Amos", "Am", "Amos", "30_Amos", "Old Testament"),
    (31, "Obadja", "Ob", "Obadiah", "31_Obadiah", "Old Testament"),
    (32, "Jona", "Jon", "Jonah", "32_Jonah", "Old Testament"),
    (33, "Micha", "Mi", "Micah", "33_Micah", "Old Testament"),
    (34, "Nahum", "Na", "Nahum", "34_Nahum", "Old Testament"),
    (35, "Habakuk", "Hab", "Habakkuk", "35_Habakkuk", "Old Testament"),
    (36, "Zephanja", "Zeph", "Zephaniah", "36_Zephaniah", "Old Testament"),
    (37, "Haggai", "Hagg", "Haggai", "37_Haggai", "Old Testament"),
    (38, "Sacharja", "Sach", "Zechariah", "38_Zechariah", "Old Testament"),
    (39, "Maleachi", "Mal", "Malachi", "39_Malachi", "Old Testament"),
    (40, "Matthäus", "Mt", "Matthew", "40_Matthew", "New Testament"),
    (41, "Markus", "Mk", "Mark", "41_Mark", "New Testament"),
    (42, "Lukas", "Lk", "Luke", "42_Luke", "New Testament"),
    (43, "Johannes", "Joh", "John", "43_John", "New Testament"),
    (44, "Apostelgeschichte", "Apg", "Acts", "44_Acts", "New Testament"),
    (45, "Römer", "Röm", "Romans", "45_Romans", "New Testament"),
    (46, "1 Korinther", "1Kor", "1 Corinthians", "46_1_Corinthians", "New Testament"),
    (47, "2 Korinther", "2Kor", "2 Corinthians", "47_2_Corinthians", "New Testament"),
    (48, "Galater", "Gal", "Galatians", "48_Galatians", "New Testament"),
    (49, "Epheser", "Eph", "Ephesians", "49_Ephesians", "New Testament"),
    (50, "Philipper", "Phil", "Philippians", "50_Philippians", "New Testament"),
    (51, "Kolosser", "Kol", "Colossians", "51_Colossians", "New Testament"),
    (52, "1 Thessalonicher", "1Thes", "1 Thessalonians", "52_1_Thessalonians", "New Testament"),
    (53, "2 Thessalonicher", "2Thes", "2 Thessalonians", "53_2_Thessalonians", "New Testament"),
    (54, "1 Timotheus", "1Tim", "1 Timothy", "54_1_Timothy", "New Testament"),
    (55, "2 Timotheus", "2Tim", "2 Timothy", "55_2_Timothy", "New Testament"),
    (56, "Titus", "Tit", "Titus", "56_Titus", "New Testament"),
    (57, "Philemon", "Phim", "Philemon", "57_Philemon", "New Testament"),
    (58, "Hebräer", "Heb", "Hebrews", "58_Hebrews", "New Testament"),
    (59, "Jakobus", "Jak", "James", "59_James", "New Testament"),
    (60, "1 Petrus", "1Petr", "1 Peter", "60_1_Peter", "New Testament"),
    (61, "2 Petrus", "2Petr", "2 Peter", "61_2_Peter", "New Testament"),
    (62, "1 Johannes", "1Jo", "1 John", "62_1_John", "New Testament"),
    (63, "2 Johannes", "2Jo", "2 John", "63_2_John", "New Testament"),
    (64, "3 Johannes", "3Jo", "3 John", "64_3_John", "New Testament"),
    (65, "Judas", "Jud", "Jude", "65_Jude", "New Testament"),
    (66, "Offenbarung", "Offb", "Revelation", "66_Revelation", "New Testament"),
    (67, "Judit", "Jdt", "Judith", "67_Judith", "Apocrypha"),
    (68, "Weisheit", "Weish", "Wisdom", "68_Wisdom", "Apocrypha"),
    (69, "Tobia", "Tob", "Tobit", "69_Tobit", "Apocrypha"),
    (70, "Sirach", "Sir", "Sirach", "70_Sirach", "Apocrypha"),
    (71, "Baruch", "Bar", "Baruch", "71_Baruch", "Apocrypha"),
    (72, "1 Makkabäer", "1Makk", "1 Maccabees", "72_1_Maccabees", "Apocrypha"),
    (73, "2 Makkabäer", "2Makk", "2 Maccabees", "73_2_Maccabees", "Apocrypha"),
    (74, "xDaniel", "xDan", "Additions to Daniel", "74_Additions_to_Daniel", "Apocrypha"),
    (75, "xEster", "xEst", "Additions to Esther", "75_Additions_to_Esther", "Apocrypha"),
    (76, "Manasse", "Man", "Prayer of Manasseh", "76_Prayer_of_Manasseh", "Apocrypha"),
]

BOOKS_BY_NUMBER = {row[0]: row for row in BOOKS}

# Cross-reference notes are almost entirely book abbreviations and numbers.
XREF_RE = re.compile(
    r"^[\s]*"
    r"(?:[A-Za-zÄÖÜäöüß]{1,12}\.?\s*"
    r"\d+[a-z]?"
    r"(?:\s*[,;:\-–.]\s*\d+[a-z]?)*"
    r"(?:\s*[,;.\-–]\s*)*)+"
    r"[\s.]*$"
)


def is_cross_reference(note: str) -> bool:
    text = note.strip()
    if not text:
        return False
    if XREF_RE.match(text):
        return True
    # Fallback: has digits, no long "real" words (5+ letters).
    if re.search(r"\d", text) and not re.search(r"[A-Za-zÄÖÜäöüß]{5,}", text):
        return True
    return False


def extract_verse(vers_el: ET.Element) -> tuple[str, list[str], list[str]]:
    """Return (verse_text, study_notes, cross_references).

    Notes in the XML are often inserted mid-verse (even between 'Geist' and
    'Gottes'). The running text is reconstructed, and a missing space is
    inserted when a note split a word boundary.
    """
    parts: list[str] = []
    notes: list[str] = []
    xrefs: list[str] = []

    def append_run(run: str | None) -> None:
        if not run:
            return
        if parts:
            prev = parts[-1]
            if prev and run and prev[-1].isalpha() and run[0].isalpha():
                parts.append(" ")
        parts.append(run)

    append_run(vers_el.text)
    for child in list(vers_el):
        if child.tag == "NOTE":
            note = "".join(child.itertext())
            note = re.sub(r"[ \t]+", " ", note).strip()
            if note:
                if is_cross_reference(note):
                    xrefs.append(note)
                else:
                    notes.append(note)
        else:
            append_run("".join(child.itertext()))
        append_run(child.tail)

    text = "".join(parts)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" +\n", "\n", text).strip()
    # Keep a space before a virgule only if the source had one; collapse doubles.
    text = re.sub(r"\s+/", " /", text)
    text = re.sub(r"/\s+", "/ ", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text, notes, xrefs


def _load_print_corrections() -> dict[tuple[str, int, int], list[dict]]:
    """Corrections verified against the 1545 print: source/_original/print_corrections.json."""
    path = Path(__file__).resolve().parent / "source" / "_original" / "print_corrections.json"
    table: dict[tuple[str, int, int], list[dict]] = {}
    if path.is_file():
        import json

        for c in json.loads(path.read_text(encoding="utf-8")).get("corrections", []):
            table.setdefault((c["folder"], int(c["chapter"]), int(c["verse"])), []).append(c)
    return table


_PRINT_CORRECTIONS = _load_print_corrections()


def apply_print_correction(
    folder: str, chapter: int, verse: int, text: str, notes: list[str] | None = None,
    xrefs: list[str] | None = None,
) -> tuple[str, list[str], list[str]]:
    """Apply corrections to the verse text, or to a NOTE when the entry has "note": N (1-based).
    An entry with "add_note": TEXT inserts a NOTE missing from the XML, at position "at" (1-based,
    default: after the existing notes). An entry with "drop_xref": TEXT removes that XREF line
    (a bare note number the XML left in place of the note itself)."""
    notes = list(notes or [])
    xrefs = list(xrefs or [])
    for c in _PRINT_CORRECTIONS.get((folder, chapter, verse), []):
        where = f"{folder} {chapter}:{verse}"
        if c.get("drop_xref"):
            if c["drop_xref"] not in xrefs:
                raise SystemExit(f"print_corrections.json: XREF '{c['drop_xref']}' not found in {where}")
            xrefs.remove(c["drop_xref"])
        elif c.get("add_xref"):
            xrefs.append(c["add_xref"])
        elif c.get("add_note"):
            at = int(c.get("at", len(notes) + 1)) - 1
            notes.insert(min(max(at, 0), len(notes)), c["add_note"])
        elif c.get("note"):
            i = int(c["note"]) - 1
            if i >= len(notes) or c["find"] not in notes[i]:
                raise SystemExit(f"print_corrections.json: '{c['find']}' not found in {where} note {i + 1}")
            notes[i] = notes[i].replace(c["find"], c["replace"])
        else:
            if c["find"] not in text:
                raise SystemExit(f"print_corrections.json: '{c['find']}' not found in {where}")
            text = text.replace(c["find"], c["replace"])
    return text, notes, xrefs


def find_xml() -> Path:
    for path in DEFAULT_XML_CANDIDATES:
        if path.is_file():
            return path
    raise SystemExit(
        "Could not find the Luther 1545 XML. Place LUT.1545.LH.xml under "
        "source/_original/ and run this script again."
    )


def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def main() -> int:
    xml_path = find_xml()
    original_dir = ROOT / "source" / "_original"
    original_dir.mkdir(parents=True, exist_ok=True)
    bundled = original_dir / "LUT.1545.LH.xml"
    if xml_path.resolve() != bundled.resolve():
        bundled.write_bytes(xml_path.read_bytes())
        xml_path = bundled

    tree = ET.parse(xml_path)
    root = tree.getroot()

    info = {child.tag.lower(): (child.text or "").strip() for child in (root.find("INFORMATION") if root.find("INFORMATION") is not None else [])}

    source_dir = ROOT / "source"
    # Remove previously generated chapter folders, keep _original.
    if source_dir.is_dir():
        for child in source_dir.iterdir():
            if child.name.startswith("_"):
                continue
            if child.is_dir():
                for f in child.glob("ch*.txt"):
                    f.unlink()
                try:
                    child.rmdir()
                except OSError:
                    pass

    books_out = []
    totals = Counter()
    samples = {}

    xml_books = {int(b.attrib["bnumber"]): b for b in root.findall("BIBLEBOOK")}
    if set(xml_books) != set(BOOKS_BY_NUMBER):
        missing = set(BOOKS_BY_NUMBER) - set(xml_books)
        extra = set(xml_books) - set(BOOKS_BY_NUMBER)
        raise SystemExit(f"Book number mismatch. Missing={missing} extra={extra}")

    for number, german, short, english, folder, section in BOOKS:
        el = xml_books[number]
        book_dir = source_dir / folder
        book_dir.mkdir(parents=True, exist_ok=True)
        chapters_meta = []
        book_verse_words = 0
        book_note_words = 0
        book_verses = 0
        book_notes = 0
        book_xrefs = 0

        for chap in el.findall("CHAPTER"):
            cnum = int(chap.attrib["cnumber"])
            lines = [
                f"# Luther 1545 (Letzte Hand) — {english} ({german}) {cnum}",
                f"# German short name: {short}",
                f"# Folder: {folder}",
                f"# Section: {section}",
                "# Format: one verse per line, 'chapter:verse' then the German text.",
                "# NOTE: a study note by Luther that belongs to the preceding verse.",
                "# XREF: a scripture cross-reference from Luther's margin, left as-is.",
                "",
            ]
            verse_count = 0
            chap_verse_words = 0
            chap_note_words = 0
            for vers in chap.findall("VERS"):
                vnum = vers.attrib["vnumber"]
                text, notes, xrefs = extract_verse(vers)
                text, notes, xrefs = apply_print_correction(folder, cnum, int(vnum), text, notes, xrefs)
                if not text:
                    # Keep a placeholder so versification stays complete.
                    text = "[empty in source]"
                lines.append(f"{cnum}:{vnum} {text}")
                for note in notes:
                    lines.append(f"NOTE: {note}")
                for xref in xrefs:
                    lines.append(f"XREF: {xref}")
                verse_count += 1
                book_verses += 1
                w = word_count(text)
                chap_verse_words += w
                book_verse_words += w
                book_notes += len(notes)
                book_xrefs += len(xrefs)
                for note in notes:
                    nw = word_count(note)
                    chap_note_words += nw
                    book_note_words += nw

                key = (short, cnum, str(vnum))
                if key in {("1Mo", 1, "1"), ("1Mo", 1, "2"), ("Joh", 1, "1"), ("Joh", 1, "14"), ("Röm", 3, "28"), ("1Jo", 5, "7"), ("1Jo", 5, "8")}:
                    samples[f"{short} {cnum}:{vnum}"] = {
                        "text": text,
                        "notes": notes,
                        "xrefs": xrefs,
                    }

            path = book_dir / f"ch{cnum:03d}.txt"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            chapters_meta.append(
                {
                    "chapter": cnum,
                    "file": f"source/{folder}/ch{cnum:03d}.txt",
                    "verses": verse_count,
                    "verse_words": chap_verse_words,
                    "note_words": chap_note_words,
                }
            )

        rec = {
            "number": number,
            "folder": folder,
            "english": english,
            "german": german,
            "short": short,
            "section": section,
            "chapters": len(chapters_meta),
            "verses": book_verses,
            "verse_words": book_verse_words,
            "note_words": book_note_words,
            "notes": book_notes,
            "xrefs": book_xrefs,
            "chapter_files": chapters_meta,
        }
        books_out.append(rec)
        totals["books"] += 1
        totals["chapters"] += len(chapters_meta)
        totals["verses"] += book_verses
        totals["verse_words"] += book_verse_words
        totals["note_words"] += book_note_words
        totals["notes"] += book_notes
        totals["xrefs"] += book_xrefs
        if section == "Apocrypha":
            totals["apocrypha_books"] += 1
            totals["apocrypha_chapters"] += len(chapters_meta)
            totals["apocrypha_verses"] += book_verses
            totals["apocrypha_verse_words"] += book_verse_words
            totals["apocrypha_note_words"] += book_note_words
        else:
            totals["canon_books"] += 1
            totals["canon_chapters"] += len(chapters_meta)
            totals["canon_verses"] += book_verses
            totals["canon_verse_words"] += book_verse_words
            totals["canon_note_words"] += book_note_words

    index = {
        "title": "Luther 1545 (Letzte Hand) / Biblia Deudsch",
        "identifier": info.get("identifier", "LUT.1545.LH"),
        "xml_title": info.get("title", ""),
        "xml_source": info.get("source", ""),
        "xml_publisher": info.get("publisher", ""),
        "xml_creator": info.get("creator", ""),
        "xml_date": info.get("date", ""),
        "xml_rights": info.get("rights", ""),
        "bundled_xml": "source/_original/LUT.1545.LH.xml",
        "download": "https://sourceforge.net/projects/zefania-sharp/files/Bibles/GER/Lutherbibel/Luther%201545%20(Letzte%20Hand)/",
        "crosswire_module": "GerLut1545lh",
        "license": "Public domain",
        "totals": dict(totals),
        "verification_samples": samples,
        "books": [
            {k: v for k, v in rec.items() if k != "chapter_files"} | {
                "chapter_count": rec["chapters"],
            }
            for rec in books_out
        ],
    }
    # Keep a slim books.json for the translation scripts (with chapter lists).
    slim = {
        "license": "Public domain",
        "source": "Zefania XML LUT.1545.LH (lutherbibel.net / GerLut1545lh)",
        "totals": dict(totals),
        "books": [
            {
                "number": rec["number"],
                "folder": rec["folder"],
                "english": rec["english"],
                "german": rec["german"],
                "short": rec["short"],
                "section": rec["section"],
                "chapters": rec["chapters"],
                "verses": rec["verses"],
                "verse_words": rec["verse_words"],
                "note_words": rec["note_words"],
                "chapter_numbers": [c["chapter"] for c in rec["chapter_files"]],
            }
            for rec in books_out
        ],
    }
    (ROOT / "books.json").write_text(
        json.dumps(slim, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (source_dir / "_original" / "source_index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(f"XML: {xml_path}")
    print(f"Books: {totals['books']}  Chapters: {totals['chapters']}  Verses: {totals['verses']}")
    print(f"Verse words: {totals['verse_words']:,}")
    print(f"Note words:  {totals['note_words']:,}")
    print(
        f"Canon (66): {totals['canon_books']} books, {totals['canon_verse_words']:,} verse words"
    )
    print(
        f"Apocrypha:  {totals['apocrypha_books']} books, {totals['apocrypha_verse_words']:,} verse words"
    )
    print("Verification samples:")
    for key, val in samples.items():
        print(f"  {key}: {val['text']}")
        for n in val["notes"]:
            print(f"    NOTE: {n}")
        for x in val["xrefs"]:
            print(f"    XREF: {x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
