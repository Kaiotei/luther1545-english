#!/usr/bin/env python3
"""Concordance: show how one German word has been rendered across the English.

Examples:
  py concord.py verkleret                 every verse/note containing the form
  py concord.py verkler --book Romans     prefix match, one book
  py concord.py "gerecht (werden|worden)" --regex
  py concord.py --english transfigure     reverse: where an English word is used

Matching is case-insensitive. A plain word matches as a prefix of a German
word, so "verkler" finds verkleret, verkleren, verkleret. Only chapters that
have an English file are shown.
"""

from __future__ import annotations

import argparse
import re
import sys
from typing import Any

import check
import kit_common as kit


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="German-to-English concordance over the translated chapters.")
    p.add_argument("word", nargs="?", help="German word or prefix (or a regex with --regex).")
    p.add_argument("--english", help="Search the English instead; show the German beside it.")
    p.add_argument("--book", help="Limit to one book (name, folder, short name, or number).")
    p.add_argument("--regex", action="store_true", help="Treat the search term as a regular expression.")
    p.add_argument("--limit", type=int, default=0, help="Stop after N hits (0 = no limit).")
    return p.parse_args(argv)


def pattern_for(term: str, regex: bool) -> re.Pattern:
    if regex:
        return re.compile(term, re.IGNORECASE)
    return re.compile(r"\b" + re.escape(term), re.IGNORECASE)


def pairs(book: dict[str, Any], chapter: int):
    """Yield (label, german, english) for each verse text and each NOTE."""
    out_path = kit.output_chapter_path(book, chapter)
    if not out_path.is_file():
        return
    _, src_blocks = check.parse_chapter(kit.source_chapter_path(book, chapter).read_text(encoding="utf-8"))
    _, out_blocks = check.parse_chapter(out_path.read_text(encoding="utf-8"))
    out = {b.key: b for b in out_blocks}
    for src in src_blocks:
        dst = out.get(src.key)
        if dst is None:
            continue
        ref = f"{book['short']} {src.chapter}:{src.verse}"
        yield ref, src.text, dst.text
        for i, note in enumerate(src.notes):
            english = dst.notes[i] if i < len(dst.notes) else ""
            yield f"{ref} note{i + 1}", note, english


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    args = parse_args(argv)
    term = args.english or args.word
    if not term:
        print("Give a German word, or --english WORD.", file=sys.stderr)
        return 2
    pat = pattern_for(term, args.regex)
    books = kit.load_books()
    if args.book:
        try:
            books = [kit.resolve_book(args.book, books)]
        except ValueError as exc:
            print(exc, file=sys.stderr)
            return 2

    hits = 0
    forms: dict[str, int] = {}
    for book in books:
        for chapter in book["chapter_numbers"]:
            for ref, german, english in pairs(book, chapter):
                haystack = english if args.english else german
                matches = list(pat.finditer(haystack))
                if not matches:
                    continue
                for m in matches:
                    whole = re.match(r"\w*", haystack[m.end():])
                    key = m.group(0) + (whole.group(0) if whole else "")
                    forms[key] = forms.get(key, 0) + 1
                hits += 1
                print(ref)
                print(f"  DE: {german}")
                print(f"  EN: {english}")
                if args.limit and hits >= args.limit:
                    break
            if args.limit and hits >= args.limit:
                break
        if args.limit and hits >= args.limit:
            break

    print(f"\n{hits} hit(s).", end="")
    if forms:
        summary = ", ".join(f"{k} x{v}" for k, v in sorted(forms.items(), key=lambda kv: -kv[1]))
        print(f" Forms: {summary}")
    else:
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
