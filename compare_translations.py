#!/usr/bin/env python3
"""Post-hoc textual similarity benchmark between Bible translations (standard library only).

Compares the Luther 1545 English translation (output/, 66 canonical books) against any
external translation in either:
  - scrollmapper/bible_databases JSON format (--json path/to/KJV.json --name KJV)
  - Plain-text line format "Book C:V Text"     (--txt  path/to/NKJV.txt --name NKJV)

Can also compare two external files directly with --pair (e.g., KJV vs BBE baseline).

NOTE: Under USER_LAW.txt, this tool is strictly POST-HOC and analytical. No English
Bible was ever consulted during translation or editing.

Examples:
  py compare_translations.py --json KJV.json --name KJV
  py compare_translations.py --json BBE.json --name BBE --json-out bbe_vs_luther.json
  py compare_translations.py --txt my_nkjv.txt --name NKJV
  py compare_translations.py --pair KJV.json KJV BBE.json BBE
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import check
import kit_common as kit

# Normalize common external book names to books.json English names (1..66)
BOOK_ALIASES: dict[str, str] = {
    "song of solomon": "Song of Songs",
    "canticles": "Song of Songs",
    "canticle of canticles": "Song of Songs",
    "psalm": "Psalms",
    "ecclesiasticus": "Sirach",
    "1 sam": "1 Samuel",
    "2 sam": "2 Samuel",
    "1 kgs": "1 Kings",
    "2 kgs": "2 Kings",
    "1 chr": "1 Chronicles",
    "2 chr": "2 Chronicles",
    "1 cor": "1 Corinthians",
    "2 cor": "2 Corinthians",
    "1 thess": "1 Thessalonians",
    "2 thess": "2 Thessalonians",
    "1 tim": "1 Timothy",
    "2 tim": "2 Timothy",
    "1 pet": "1 Peter",
    "2 pet": "2 Peter",
    "1 jn": "1 John",
    "2 jn": "2 John",
    "3 jn": "3 John",
    "revelation of john": "Revelation",
    "apocalypse": "Revelation",
    "i samuel": "1 Samuel",
    "ii samuel": "2 Samuel",
    "i kings": "1 Kings",
    "ii kings": "2 Kings",
    "i chronicles": "1 Chronicles",
    "ii chronicles": "2 Chronicles",
    "i corinthians": "1 Corinthians",
    "ii corinthians": "2 Corinthians",
    "i thessalonians": "1 Thessalonians",
    "ii thessalonians": "2 Thessalonians",
    "i timothy": "1 Timothy",
    "ii timothy": "2 Timothy",
    "i peter": "1 Peter",
    "ii peter": "2 Peter",
    "i john": "1 John",
    "ii john": "2 John",
    "iii john": "3 John",
    "the revelation": "Revelation",
}

SECTIONS: list[tuple[str, range]] = [
    ("Pentateuch (Gen–Deut)", range(1, 6)),
    ("History (Josh–Esth)", range(6, 18)),
    ("Wisdom & Poetry (Job–Song)", range(18, 23)),
    ("Major Prophets (Isa–Dan)", range(23, 28)),
    ("Minor Prophets (Hos–Mal)", range(28, 40)),
    ("Gospels & Acts (Matt–Acts)", range(40, 45)),
    ("Epistles & Revelation (Rom–Rev)", range(45, 67)),
]

NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
WS_RE = re.compile(r"\s+")
TXT_LINE_RE = re.compile(r"^([1-3]?\s*[A-Za-z][A-Za-z\s]+?)\s+(\d+):(\d+)\s+(.+)$")


def normalize_text(text: str) -> str:
    t = text.lower().replace("\u2019", "'").replace("\u2018", "'")
    t = t.replace("\u201c", " ").replace("\u201d", " ")
    t = t.replace("-", " ").replace("\u2014", " ").replace("\u2013", " ")
    t = NON_ALNUM_RE.sub("", t)
    return WS_RE.sub(" ", t).strip()


def section_for(book_num: int) -> str:
    for label, rng in SECTIONS:
        if book_num in rng:
            return label
    return "Apocrypha"


def build_book_lookup(books: list[dict[str, Any]]) -> dict[str, int]:
    lookup: dict[str, int] = {}
    for b in books:
        if b["number"] > 66:
            continue
        lookup[b["english"].lower()] = b["number"]
        lookup[b["short"].lower()] = b["number"]
        lookup[b["folder"].lower()] = b["number"]
    for alias, canon in BOOK_ALIASES.items():
        if canon.lower() in lookup:
            lookup[alias.lower()] = lookup[canon.lower()]
    return lookup


def load_luther_canon(books: list[dict[str, Any]]) -> dict[tuple[int, int, int], str]:
    verses: dict[tuple[int, int, int], str] = {}
    for b in books:
        if b["number"] > 66:
            continue
        for ch in b["chapter_numbers"]:
            p = kit.output_chapter_path(b, ch)
            if not p.is_file():
                continue
            _, blocks = check.parse_chapter(p.read_text(encoding="utf-8").lstrip("\ufeff"))
            for blk in blocks:
                verses[(b["number"], blk.chapter, blk.verse)] = blk.text.strip()
    return verses


def load_external_json(path: Path, lookup: dict[str, int]) -> dict[tuple[int, int, int], str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    verses: dict[tuple[int, int, int], str] = {}
    skipped_books: set[str] = set()
    for b_obj in data.get("books", []):
        name = b_obj.get("name", "").strip()
        num = lookup.get(name.lower())
        if num is None:
            # Handle numeric-roman prefixes or trailing spaces
            skipped_books.add(name)
            continue
        for ch_obj in b_obj.get("chapters", []):
            ch_num = int(ch_obj["chapter"])
            for v_obj in ch_obj.get("verses", []):
                v_num = int(v_obj["verse"])
                txt = str(v_obj.get("text", "")).strip()
                if txt:
                    verses[(num, ch_num, v_num)] = txt
    if skipped_books:
        print(f"Note: skipped unrecognized/non-canonical books in {path.name}: {sorted(skipped_books)}", file=sys.stderr)
    return verses


def load_external_txt(path: Path, lookup: dict[str, int]) -> dict[tuple[int, int, int], str]:
    verses: dict[tuple[int, int, int], str] = {}
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        m = TXT_LINE_RE.match(line)
        if not m:
            continue
        bname = WS_RE.sub(" ", m.group(1)).strip().lower()
        num = lookup.get(bname)
        if num is None:
            continue
        verses[(num, int(m.group(2)), int(m.group(3)))] = m.group(4).strip()
    return verses


def load_external(path: Path, lookup: dict[str, int], force_fmt: str | None = None) -> dict[tuple[int, int, int], str]:
    fmt = force_fmt or ("json" if path.suffix.lower() == ".json" else "txt")
    if fmt == "json":
        return load_external_json(path, lookup)
    return load_external_txt(path, lookup)


def score_verse(text_a: str, text_b: str) -> tuple[float, float, float, float]:
    norm_a = normalize_text(text_a)
    norm_b = normalize_text(text_b)
    if not norm_a and not norm_b:
        return 1.0, 1.0, 1.0, 1.0
    exact = 1.0 if norm_a == norm_b else 0.0
    words_a = norm_a.split()
    words_b = norm_b.split()
    set_a = set(words_a)
    set_b = set(words_b)
    jaccard = len(set_a & set_b) / len(set_a | set_b) if (set_a | set_b) else 1.0
    word_seq = difflib.SequenceMatcher(None, words_a, words_b, autojunk=False).ratio()
    char_seq = difflib.SequenceMatcher(None, norm_a, norm_b, autojunk=False).ratio()
    return exact, jaccard, word_seq, char_seq


def summarize_bucket(rows: list[tuple[float, float, float, float]]) -> dict[str, float]:
    n = len(rows)
    if n == 0:
        return {"verses": 0, "exact_pct": 0.0, "jaccard_pct": 0.0, "word_seq_pct": 0.0, "char_seq_pct": 0.0, "composite_pct": 0.0}
    exact = sum(r[0] for r in rows) / n * 100.0
    jacc = sum(r[1] for r in rows) / n * 100.0
    wseq = sum(r[2] for r in rows) / n * 100.0
    cseq = sum(r[3] for r in rows) / n * 100.0
    comp = (jacc + wseq) / 2.0
    return {
        "verses": n,
        "exact_pct": round(exact, 2),
        "jaccard_pct": round(jacc, 2),
        "word_seq_pct": round(wseq, 2),
        "char_seq_pct": round(cseq, 2),
        "composite_pct": round(comp, 2),
    }


def compare_corpora(
    name_a: str,
    corp_a: dict[tuple[int, int, int], str],
    name_b: str,
    corp_b: dict[tuple[int, int, int], str],
    books: list[dict[str, Any]],
) -> dict[str, Any]:
    book_names = {b["number"]: b["english"] for b in books if b["number"] <= 66}
    keys_a = set(corp_a.keys())
    keys_b = set(corp_b.keys())
    common = sorted(keys_a & keys_b)

    all_rows: list[tuple[float, float, float, float]] = []
    by_section: dict[str, list[tuple[float, float, float, float]]] = defaultdict(list)
    by_book: dict[int, list[tuple[float, float, float, float]]] = defaultdict(list)

    for k in common:
        scores = score_verse(corp_a[k], corp_b[k])
        all_rows.append(scores)
        by_section[section_for(k[0])].append(scores)
        by_book[k[0]].append(scores)

    overall = summarize_bucket(all_rows)
    sections_summary = {}
    for label, _ in SECTIONS:
        sections_summary[label] = summarize_bucket(by_section[label])

    books_summary = []
    for num in sorted(by_book.keys()):
        st = summarize_bucket(by_book[num])
        st["book_num"] = num
        st["book"] = book_names.get(num, str(num))
        books_summary.append(st)

    by_comp = sorted(books_summary, key=lambda x: x["composite_pct"], reverse=True)
    return {
        "pair": f"{name_a} vs {name_b}",
        "name_a": name_a,
        "name_b": name_b,
        "verses_a": len(keys_a),
        "verses_b": len(keys_b),
        "aligned_verses": len(common),
        "only_in_a": len(keys_a - keys_b),
        "only_in_b": len(keys_b - keys_a),
        "alignment_pct_of_a": round(len(common) / len(keys_a) * 100.0, 2) if keys_a else 0.0,
        "overall": overall,
        "sections": sections_summary,
        "most_similar_books": by_comp[:5],
        "most_divergent_books": list(reversed(by_comp[-5:])),
        "books": books_summary,
    }


def print_report(res: dict[str, Any]) -> None:
    ov = res["overall"]
    print(f"\n=== {res['pair']} ===")
    print(
        f"Aligned verses: {res['aligned_verses']:,} "
        f"(A={res['verses_a']:,}, B={res['verses_b']:,}, "
        f"only A={res['only_in_a']:,}, only B={res['only_in_b']:,}, "
        f"coverage={res['alignment_pct_of_a']:.2f}%)"
    )
    print(f"  Exact Normalized Match: {ov['exact_pct']:.2f}%")
    print(f"  Token Jaccard Overlap:  {ov['jaccard_pct']:.2f}%")
    print(f"  Word-Order Sequence:    {ov['word_seq_pct']:.2f}%")
    print(f"  Character Sequence:     {ov['char_seq_pct']:.2f}%")
    print(f"  Composite Similarity:   {ov['composite_pct']:.2f}%  (mean of Jaccard + Word-Order)")
    print("By section:")
    for sec, st in res["sections"].items():
        print(f"  {sec:32s}  n={st['verses']:5d}  exact={st['exact_pct']:5.2f}%  jacc={st['jaccard_pct']:5.2f}%  wseq={st['word_seq_pct']:5.2f}%  comp={st['composite_pct']:5.2f}%")
    print("Most similar books:", ", ".join(f"{b['book']} ({b['composite_pct']:.1f}%)" for b in res["most_similar_books"]))
    print("Most divergent books:", ", ".join(f"{b['book']} ({b['composite_pct']:.1f}%)" for b in res["most_divergent_books"]))


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    ap = argparse.ArgumentParser(description="Post-hoc textual similarity benchmark across Bible translations.")
    ap.add_argument("--json", help="External translation in scrollmapper JSON format.")
    ap.add_argument("--txt", help="External translation in 'Book C:V Text' plain-text format.")
    ap.add_argument("--name", default="External", help="Display name for the external translation.")
    ap.add_argument("--pair", nargs=4, metavar=("FILE_A", "NAME_A", "FILE_B", "NAME_B"), help="Compare two external translations directly.")
    ap.add_argument("--json-out", help="Write full JSON results to this path.")
    args = ap.parse_args(argv)

    books = kit.load_books()
    lookup = build_book_lookup(books)

    if args.pair:
        fa, na, fb, nb = args.pair
        ca = load_external(Path(fa), lookup)
        cb = load_external(Path(fb), lookup)
        res = compare_corpora(na, ca, nb, cb, books)
    elif args.json or args.txt:
        luther = load_luther_canon(books)
        ext = load_external_json(Path(args.json), lookup) if args.json else load_external_txt(Path(args.txt), lookup)
        res = compare_corpora("Luther 1545 English", luther, args.name, ext, books)
    else:
        ap.error("Provide --json FILE, --txt FILE, or --pair FILE_A NAME_A FILE_B NAME_B.")
        return 2

    print_report(res)
    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote JSON: {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
