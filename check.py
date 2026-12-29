#!/usr/bin/env python3
"""Check English chapter files against the Luther 1545 German source.

A chapter counts as done only when this checker passes. File presence is not
enough. No API key is used.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Callable

import kit_common as kit


VERSE_RE = re.compile(r"^(\d+):(\d+)(?:\s+(.*))?$")
ALONE_SRC_RE = re.compile(
    r"(?i)(?:\b(?:alleine|alleyn|allein)\b|\bal[\s-]+lein\b)"
)
ALONE_OUT_RE = re.compile(r"\balone\b", re.IGNORECASE)
ARCHAIC_RE = re.compile(
    r"\b(thee|thou|thy|thine|ye|hath|doth|saith)\b",
    re.IGNORECASE,
)
EMPTY_MARK = "[empty in source]"

# HERR / HERRN / HERRE / HERREN / HERr mark the divine name; HErr / Herr do not.
# HERRRN is a printer's slip in the 1545 print (1 Sam 23:21, 24:22), kept as printed.
DIVINE_SRC_RE = re.compile(r"\bHER(?:R|RN|RE|REN|r|rn|RRN)\b")
DIVINE_OUT_RE = re.compile(r"\bLORD(?:'s)?\b")
# User decision 2026-11-29: printed HERRN that plainly means a human master, rendered "lord".
# 2 Kgs 6:22 (the Syrian soldiers' king). The phrase is removed before the divine-name test.
# Isa 36:8 (Rabshakeh's "my lord the king of Assyria"; the parallel 2 Kgs 18:23 prints "Herrn"),
# same principle, applied 2026-11-30.
HUMAN_HERRN_PHRASES = ("las sie zu jrem HERRN ziehen", "mit meinem HERRN dem könige zu Assyrien")

# Early New High German forms that should never survive into the English.
# Personal names are the exception: they stay as printed (Jhesus, Dauid).
RESIDUE_RE = re.compile(
    r"\b(vnd|vnnd|jr|jm|jn|jre|nicht|sey|auff|vnser|ewer|euch|sondern|denn|"
    r"Gott|Gottes|HErr|HErrn|HERR|HERRN)\b"
)

# Soft signal only: English/German word ratio outside this band may mean an
# omission or an addition. Band set from the 7,256 verses translated by
# 2026-11-24 (observed 0.79-1.56, median 1.06).
RATIO_MIN, RATIO_MAX, RATIO_MIN_WORDS = 0.75, 1.6, 8

RULES_PATH = kit.ROOT / "rules.json"


@dataclass
class Rule:
    id: str
    message: str
    if_source: re.Pattern | None
    unless_source: re.Pattern | None
    forbid_english: re.Pattern | None
    require_english: re.Pattern | None


def load_rules(path=RULES_PATH) -> list[Rule]:
    if not path.is_file():
        return []
    data = kit.load_json(path)
    rules = []
    for raw in data.get("rules", []):
        flags = 0 if raw.get("case_sensitive") else re.IGNORECASE

        def rx(key: str) -> re.Pattern | None:
            value = raw.get(key)
            return re.compile(value, flags) if value else None

        rules.append(
            Rule(
                id=raw["id"],
                message=raw.get("message", raw["id"]),
                if_source=rx("if_source"),
                unless_source=rx("unless_source"),
                forbid_english=rx("forbid_english"),
                require_english=rx("require_english"),
            )
        )
    return rules


_RULES: list[Rule] | None = None


def rules() -> list[Rule]:
    global _RULES
    if _RULES is None:
        _RULES = load_rules()
    return _RULES


@dataclass
class VerseBlock:
    chapter: int
    verse: int
    text: str
    notes: list[str] = field(default_factory=list)
    xrefs: list[str] = field(default_factory=list)

    @property
    def key(self) -> tuple[int, int]:
        return (self.chapter, self.verse)


def parse_chapter(text: str) -> tuple[list[str], list[VerseBlock]]:
    """Split a chapter into verse blocks. Stray prose is preamble or closing."""
    reasons: list[str] = []
    blocks: list[VerseBlock] = []
    current: VerseBlock | None = None
    started = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("NOTE:"):
            if current is None:
                reasons.append(f"line {lineno}: NOTE before any verse")
                continue
            current.notes.append(line.split(":", 1)[1].strip())
            continue
        if line.startswith("XREF:"):
            if current is None:
                reasons.append(f"line {lineno}: XREF before any verse")
                continue
            current.xrefs.append(line)
            continue
        match = VERSE_RE.match(line)
        if match:
            started = True
            body = match.group(3) or ""
            current = VerseBlock(int(match.group(1)), int(match.group(2)), body.strip())
            blocks.append(current)
            continue
        kind = "preamble" if not started else "closing"
        reasons.append(f"line {lineno}: {kind}: {line}")
    return reasons, blocks


def _index(blocks: list[VerseBlock]) -> tuple[list[str], dict[tuple[int, int], VerseBlock]]:
    reasons: list[str] = []
    found: dict[tuple[int, int], VerseBlock] = {}
    for block in blocks:
        if block.key in found:
            reasons.append(f"duplicate verse {block.chapter}:{block.verse}")
            continue
        found[block.key] = block
    return reasons, found


def _archaic_hits(text: str) -> list[str]:
    return sorted({match.group(1).lower() for match in ARCHAIC_RE.finditer(text)})


def check_texts(source_text: str, output_text: str) -> list[str]:
    """Return mechanical failure reasons. An empty list means the chapter passes."""
    source_text = source_text.lstrip("\ufeff")
    output_text = output_text.lstrip("\ufeff")
    src_parse, src_blocks = parse_chapter(source_text)
    out_parse, out_blocks = parse_chapter(output_text)
    reasons = [f"source {item}" for item in src_parse]
    reasons.extend(out_parse)
    src_dupes, src = _index(src_blocks)
    out_dupes, out = _index(out_blocks)
    reasons.extend(src_dupes)
    reasons.extend(out_dupes)

    src_keys = [block.key for block in src_blocks]
    out_keys = [block.key for block in out_blocks]
    for key in src_keys:
        if key not in out:
            reasons.append(f"missing verse {key[0]}:{key[1]}")
    for key in out_keys:
        if key not in src:
            reasons.append(f"extra verse {key[0]}:{key[1]}")

    for key, src_block in src.items():
        out_block = out.get(key)
        if out_block is None:
            continue
        label = f"{key[0]}:{key[1]}"
        if src_block.text == EMPTY_MARK:
            if out_block.text != EMPTY_MARK:
                reasons.append(f"{label}: expected {EMPTY_MARK}")
        elif not out_block.text:
            reasons.append(f"{label}: empty verse text")
        elif out_block.text == src_block.text:
            reasons.append(f"{label}: verse still identical to the German")
        if out_block.xrefs != src_block.xrefs:
            reasons.append(f"{label}: XREF mismatch")
        if len(out_block.notes) != len(src_block.notes):
            reasons.append(
                f"{label}: NOTE count {len(out_block.notes)} != {len(src_block.notes)}"
            )
        for index, note in enumerate(out_block.notes):
            if not note:
                reasons.append(f"{label}: empty NOTE")
                continue
            # Margin captions that are only names ("Duma.", "Rezin. Pekah.") stay as printed (2026-11-30).
            names_only = all(w[:1].isupper() for w in re.findall(r"[^\W\d_]+", note))
            if index < len(src_block.notes) and note == src_block.notes[index] and not names_only:
                reasons.append(f"{label}: NOTE still identical to the German")
        source_alone = ALONE_SRC_RE.search(src_block.text) or any(
            ALONE_SRC_RE.search(note) for note in src_block.notes
        )
        if source_alone:
            english = "\n".join([out_block.text, *out_block.notes])
            if not ALONE_OUT_RE.search(english):
                reasons.append(f'{label}: source has allein/alleine/alleyn but English has no "alone"')
        archaic = _archaic_hits("\n".join([out_block.text, *out_block.notes]))
        if archaic:
            rendered = ", ".join(archaic)
            reasons.append(f"{label}: archaic word {rendered}")
        if src_block.text != EMPTY_MARK:
            reasons.extend(_meaning_reasons(label, src_block, out_block))
    return reasons


def _meaning_reasons(label: str, src: VerseBlock, out: VerseBlock) -> list[str]:
    """USER_LAW checks on wording: divine name, German residue, glossary rules."""
    reasons: list[str] = []
    german = "\n".join([src.text, *src.notes])
    english = "\n".join([out.text, *out.notes])

    german_divine = german
    for phrase in HUMAN_HERRN_PHRASES:
        german_divine = german_divine.replace(phrase, "")
    has_divine = bool(DIVINE_SRC_RE.search(german_divine))
    has_lord = bool(DIVINE_OUT_RE.search(english))
    if has_divine and not has_lord:
        reasons.append(f"{label}: source has HERR (divine name) but English has no LORD")
    elif has_lord and not has_divine:
        reasons.append(f"{label}: English has LORD but source has no HERR (HErr = Lord)")

    residue = sorted({m.group(1) for m in RESIDUE_RE.finditer(english)})
    if residue:
        reasons.append(f"{label}: German left in English: {', '.join(residue)}")

    for rule in rules():
        if rule.if_source and not rule.if_source.search(german):
            continue
        if rule.unless_source and rule.unless_source.search(german):
            continue
        if rule.forbid_english and rule.forbid_english.search(english):
            reasons.append(f"{label}: rule {rule.id}: {rule.message}")
        if rule.require_english and not rule.require_english.search(english):
            reasons.append(f"{label}: rule {rule.id}: {rule.message}")
    return reasons


def _word_count(text: str) -> int:
    return len([w for w in re.split(r"[\s/]+", text) if re.search(r"\w", w)])


def check_warnings(source_text: str, output_text: str) -> list[str]:
    """Soft signals that do not fail a chapter: possible omission or addition."""
    _, src_blocks = parse_chapter(source_text.lstrip("﻿"))
    _, out_blocks = parse_chapter(output_text.lstrip("﻿"))
    out = {block.key: block for block in out_blocks}
    warnings: list[str] = []
    for src in src_blocks:
        dst = out.get(src.key)
        if dst is None or src.text == EMPTY_MARK:
            continue
        german = _word_count(src.text)
        if german < RATIO_MIN_WORDS:
            continue
        ratio = _word_count(dst.text) / german
        if ratio < RATIO_MIN or ratio > RATIO_MAX:
            warnings.append(
                f"{src.chapter}:{src.verse}: English/German word ratio {ratio:.2f} "
                f"(possible omission or addition)"
            )
    return warnings


def output_label(book: dict[str, Any], chapter: int) -> str:
    path = kit.output_chapter_path(book, chapter)
    try:
        return path.relative_to(kit.ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def chapter_reasons(book: dict[str, Any], chapter: int) -> list[str]:
    path = kit.output_chapter_path(book, chapter)
    label = output_label(book, chapter)
    if not path.is_file():
        return [f"{label}: missing"]
    source_path = kit.source_chapter_path(book, chapter)
    source_text = source_path.read_text(encoding="utf-8")
    output_text = path.read_text(encoding="utf-8")
    return [f"{label}: {reason}" for reason in check_texts(source_text, output_text)]


def chapter_warnings(book: dict[str, Any], chapter: int) -> list[str]:
    path = kit.output_chapter_path(book, chapter)
    if not path.is_file():
        return []
    label = output_label(book, chapter)
    source_text = kit.source_chapter_path(book, chapter).read_text(encoding="utf-8")
    output_text = path.read_text(encoding="utf-8")
    return [f"warn {label}: {w}" for w in check_warnings(source_text, output_text)]


def work_books(books: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Genesis, then the New Testament, then the rest of the Old Testament, then the Apocrypha."""
    if not books or "section" not in books[0]:
        return books
    genesis = [book for book in books if book.get("folder") == "01_Genesis"]
    new_testament = [book for book in books if book.get("section") == "New Testament"]
    old_rest = [
        book
        for book in books
        if book.get("section") == "Old Testament" and book.get("folder") != "01_Genesis"
    ]
    apocrypha = [book for book in books if book.get("section") == "Apocrypha"]
    placed = {id(book) for book in genesis + new_testament + old_rest + apocrypha}
    leftover = [book for book in books if id(book) not in placed]
    return genesis + new_testament + old_rest + apocrypha + leftover


def iter_jobs(books: list[dict[str, Any]]) -> list[tuple[dict[str, Any], int]]:
    jobs = []
    for book in work_books(books):
        for number in book["chapter_numbers"]:
            jobs.append((book, number))
    return jobs


def first_incomplete(
    books: list[dict[str, Any]],
    reasons_for: Callable[[dict[str, Any], int], list[str]],
) -> tuple[dict[str, Any], int, list[str]] | None:
    for book, number in iter_jobs(books):
        reasons = reasons_for(book, number)
        if reasons:
            return book, number, reasons
    return None


def selected_jobs(
    args: argparse.Namespace, books: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], int]]:
    if args.next or args.all:
        return iter_jobs(books)
    if not args.book:
        raise ValueError("Pass --book (and optional --range), or --all, or --next.")
    book = kit.resolve_book(args.book, books)
    chapters = kit.parse_range(args.range_, book["chapter_numbers"])
    return [(book, number) for number in chapters]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check Luther 1545 English chapters against the German source."
    )
    parser.add_argument("--book", help="Book name, folder, short name, or number.")
    parser.add_argument("--range", dest="range_", help="Chapters to check, e.g. 1 or 1-3.")
    parser.add_argument("--all", action="store_true", help="Check every chapter.")
    parser.add_argument(
        "--next",
        action="store_true",
        help="Print the next chapter in working order: Genesis, then the New Testament, then the rest of the Old Testament, then the Apocrypha.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Do not print warn lines (word-ratio signals). Failures still print.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    args = parse_args(argv)
    books = kit.load_books()
    try:
        jobs = selected_jobs(args, books)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2

    if args.next:
        found = first_incomplete(books, chapter_reasons)
        if found is None:
            print("All chapters pass.")
            return 0
        book, number, reasons = found
        print(f"{book['folder']} {number}")
        for reason in reasons:
            print(reason)
        return 1

    failed = 0
    for book, number in jobs:
        reasons = chapter_reasons(book, number)
        if reasons:
            failed += 1
            for reason in reasons:
                print(reason)
        else:
            print(f"ok {output_label(book, number)}")
        if not args.quiet:
            for warning in chapter_warnings(book, number):
                print(warning)
    if failed:
        print(f"{failed} chapter(s) failed.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
