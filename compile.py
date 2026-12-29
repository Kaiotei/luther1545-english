#!/usr/bin/env python3
"""Compile translated chapters into book files and a whole-Bible file.

Writes plain text and Markdown by default, and a simple .docx when possible
(using only the Python standard library).
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import check
import kit_common as kit


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Compile translated Luther 1545 chapters.")
    p.add_argument("--book", help="Compile one book (name, folder, short name, or number).")
    p.add_argument("--all", action="store_true", help="Compile every book that has at least one translated chapter, plus a whole-Bible file.")
    p.add_argument("--canon-only", action="store_true", help="Skip the Apocrypha in the whole-Bible file.")
    p.add_argument("--format", default="txt,md,docx", help="Comma-separated: txt, md, docx. Default: txt,md,docx")
    p.add_argument("--out-dir", default=None, help="Output directory. Default: compiled/")
    p.add_argument(
        "--include-unchecked",
        action="store_true",
        help="Also compile chapters that fail check.py. By default they are left out.",
    )
    p.add_argument(
        "--no-notes",
        action="store_true",
        help="Reading edition: leave out Luther's NOTE lines and XREF lines.",
    )
    return p.parse_args(argv)


def chapter_lines(path: Path, notes: bool = True) -> list[str]:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        if not notes and (line.startswith("NOTE:") or line.startswith("XREF:")):
            continue
        if line.strip() == "":
            # Keep a single blank only between verse blocks if already present.
            if lines and lines[-1] != "":
                lines.append("")
            continue
        lines.append(line.rstrip())
    # Drop trailing blanks.
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def collect_book(
    book: dict[str, Any],
    checked_only: bool = True,
    notes: bool = True,
    skipped: list[str] | None = None,
) -> tuple[list[tuple[int, list[str]]], list[int], int]:
    """Gather a book's chapters. With checked_only, a chapter that fails
    check.py is left out and reported in `skipped` instead of being compiled."""
    chapters = []
    missing = []
    found = 0
    for n in book["chapter_numbers"]:
        path = kit.output_chapter_path(book, n)
        if not path.is_file():
            missing.append(n)
            chapters.append((n, [f"[Chapter {n} not yet translated]"]))
            continue
        if checked_only:
            reasons = check.check_texts(
                kit.source_chapter_path(book, n).read_text(encoding="utf-8"),
                path.read_text(encoding="utf-8"),
            )
            if reasons:
                missing.append(n)
                chapters.append((n, [f"[Chapter {n} not yet checked]"]))
                if skipped is not None:
                    skipped.append(f"{book['folder']} {n}: {reasons[0]}"
                                   + (f" (+{len(reasons) - 1} more)" if len(reasons) > 1 else ""))
                continue
        chapters.append((n, chapter_lines(path, notes=notes)))
        found += 1
    return chapters, missing, found


def book_plaintext(book: dict[str, Any], chapters: list[tuple[int, list[str]]]) -> str:
    parts = [
        "Luther 1545 (Letzte Hand) — English translation",
        f"{book['english']}  ({book['german']})",
        f"Section: {book['section']}",
        "",
    ]
    for n, lines in chapters:
        parts.append(f"{book['english']} {n}")
        parts.append("")
        parts.extend(lines)
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def book_markdown(book: dict[str, Any], chapters: list[tuple[int, list[str]]]) -> str:
    parts = [
        f"# {book['english']}",
        "",
        f"*{book['german']}*  ·  {book['section']}  ·  Luther 1545 (Letzte Hand), English translation",
        "",
    ]
    for n, lines in chapters:
        parts.append(f"## {book['english']} {n}")
        parts.append("")
        for line in lines:
            if line == "":
                parts.append("")
                continue
            parts.append(line)
            parts.append("")
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def bible_plaintext(books_data: list[tuple[dict[str, Any], list[tuple[int, list[str]]]]], canon_only: bool) -> str:
    parts = [
        "The Holy Bible",
        "Martin Luther, Biblia Deudsch, 1545 (Letzte Hand)",
        "English translation from Luther's German",
        "",
    ]
    current = None
    for book, chapters in books_data:
        if book["section"] != current:
            current = book["section"]
            if canon_only and current == "Apocrypha":
                continue
            parts.append("=" * 60)
            parts.append(current)
            parts.append("=" * 60)
            parts.append("")
        if canon_only and book["section"] == "Apocrypha":
            continue
        parts.append(book_plaintext(book, chapters).rstrip())
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def bible_markdown(books_data: list[tuple[dict[str, Any], list[tuple[int, list[str]]]]], canon_only: bool) -> str:
    parts = [
        "# The Holy Bible",
        "",
        "Martin Luther, *Biblia Deudsch*, 1545 (Letzte Hand).",
        "English translation from Luther's German.",
        "",
        "## Contents",
        "",
    ]
    current = None
    for book, chapters in books_data:
        if canon_only and book["section"] == "Apocrypha":
            continue
        if book["section"] != current:
            current = book["section"]
            parts.append(f"### {current}")
            parts.append("")
        parts.append(f"- {book['english']}")
    parts.append("")
    current = None
    for book, chapters in books_data:
        if canon_only and book["section"] == "Apocrypha":
            continue
        if book["section"] != current:
            current = book["section"]
            parts.append(f"# {current}")
            parts.append("")
        parts.append(book_markdown(book, chapters))
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


# --- Minimal DOCX (Office Open XML), standard library only -------------------

def _docx_document_xml(paragraphs: list[tuple[str, str]]) -> bytes:
    """paragraphs: list of (style, text) where style is 'Title', 'Heading1', 'Heading2', or 'Normal'."""
    body_parts = []
    style_map = {
        "Title": "Title",
        "Heading1": "Heading1",
        "Heading2": "Heading2",
        "Normal": "Normal",
    }
    for style, text in paragraphs:
        style_id = style_map.get(style, "Normal")
        # Split on newlines so notes stay as their own paragraphs.
        chunks = text.split("\n") if text else [""]
        for chunk in chunks:
            body_parts.append(
                "<w:p>"
                f'<w:pPr><w:pStyle w:val="{style_id}"/></w:pPr>'
                f'<w:r><w:t xml:space="preserve">{xml_escape(chunk)}</w:t></w:r>'
                "</w:p>"
            )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<w:body>{"".join(body_parts)}'
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/>'
        "</w:sectPr></w:body></w:document>"
    )
    return document.encode("utf-8")


def _docx_bytes(paragraphs: list[tuple[str, str]]) -> bytes:
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>
"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""
    doc_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""
    styles = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:styleId="Normal" w:default="1"><w:name w:val="Normal"/>
    <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/>
    <w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="240"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="44"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="0"/><w:spacing w:before="360" w:after="160"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="32"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="1"/><w:spacing w:before="280" w:after="120"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="28"/></w:rPr>
  </w:style>
</w:styles>
"""
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/styles.xml", styles)
        zf.writestr("word/document.xml", _docx_document_xml(paragraphs))
    return buf.getvalue()


def book_docx_paragraphs(book: dict[str, Any], chapters: list[tuple[int, list[str]]]) -> list[tuple[str, str]]:
    paras: list[tuple[str, str]] = [
        ("Title", book["english"]),
        ("Normal", f"{book['german']}  ·  {book['section']}  ·  Luther 1545 (Letzte Hand), English translation"),
    ]
    for n, lines in chapters:
        paras.append(("Heading1", f"{book['english']} {n}"))
        for line in lines:
            paras.append(("Normal", line))
    return paras


def bible_docx_paragraphs(
    books_data: list[tuple[dict[str, Any], list[tuple[int, list[str]]]]], canon_only: bool
) -> list[tuple[str, str]]:
    paras: list[tuple[str, str]] = [
        ("Title", "The Holy Bible"),
        ("Normal", "Martin Luther, Biblia Deudsch, 1545 (Letzte Hand). English translation from Luther's German."),
    ]
    current = None
    for book, chapters in books_data:
        if canon_only and book["section"] == "Apocrypha":
            continue
        if book["section"] != current:
            current = book["section"]
            paras.append(("Heading1", current))
        paras.extend(book_docx_paragraphs(book, chapters))
    return paras


def write_docx(path: Path, paragraphs: list[tuple[str, str]]) -> None:
    path.write_bytes(_docx_bytes(paragraphs))


def wanted_formats(spec: str) -> set[str]:
    items = {part.strip().lower() for part in spec.split(",") if part.strip()}
    unknown = items - {"txt", "md", "docx"}
    if unknown:
        raise ValueError(f"Unknown format(s): {', '.join(sorted(unknown))}. Use txt, md, docx.")
    return items


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    args = parse_args(argv)
    try:
        formats = wanted_formats(args.format)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir) if args.out_dir else kit.COMPILED_DIR
    books_dir = out_dir / "books"
    books_dir.mkdir(parents=True, exist_ok=True)
    books = kit.load_books()

    if args.book and not args.all:
        try:
            chosen = [kit.resolve_book(args.book, books)]
        except ValueError as exc:
            print(exc, file=sys.stderr)
            return 2
        compile_bible = False
    else:
        if not args.all and not args.book:
            print("Pass --book NAME or --all.", file=sys.stderr)
            return 2
        chosen = books
        compile_bible = True

    suffix = "_reading" if args.no_notes else ""
    compiled_any = 0
    skipped: list[str] = []
    books_data: list[tuple[dict[str, Any], list[tuple[int, list[str]]]]] = []
    for book in chosen:
        chapters, missing, found = collect_book(
            book,
            checked_only=not args.include_unchecked,
            notes=not args.no_notes,
            skipped=skipped,
        )
        books_data.append((book, chapters))
        if found == 0 and not compile_bible:
            print(f"No checked chapters found for {book['folder']} under output/.", file=sys.stderr)
            for line in skipped:
                print(f"skipped {line}", file=sys.stderr)
            return 1
        if found == 0:
            continue
        compiled_any += 1
        stem = books_dir / (book["folder"] + suffix)
        if "txt" in formats:
            (stem.with_suffix(".txt")).write_text(book_plaintext(book, chapters), encoding="utf-8", newline="\n")
        if "md" in formats:
            (stem.with_suffix(".md")).write_text(book_markdown(book, chapters), encoding="utf-8", newline="\n")
        if "docx" in formats:
            write_docx(stem.with_suffix(".docx"), book_docx_paragraphs(book, chapters))
        miss = f", {len(missing)} chapter(s) still missing" if missing else ""
        print(f"Wrote {book['folder']}  ({found}/{book['chapters']} chapters{miss})")

    if compile_bible:
        if compiled_any == 0:
            print("No checked chapters found under output/.", file=sys.stderr)
            return 1
        stem = out_dir / (("Luther_1545_English_Canon" if args.canon_only else "Luther_1545_English") + suffix)
        if "txt" in formats:
            stem.with_suffix(".txt").write_text(
                bible_plaintext(books_data, args.canon_only), encoding="utf-8", newline="\n"
            )
        if "md" in formats:
            stem.with_suffix(".md").write_text(
                bible_markdown(books_data, args.canon_only), encoding="utf-8", newline="\n"
            )
        if "docx" in formats:
            write_docx(stem.with_suffix(".docx"), bible_docx_paragraphs(books_data, args.canon_only))
        print(f"Wrote whole-Bible files at {stem} (.txt / .md / .docx as requested)")
        print("Untranslated chapters appear as: [Chapter N not yet translated]")

    if skipped:
        print(f"Left out {len(skipped)} chapter(s) that fail check.py (use --include-unchecked to keep them):")
        for line in skipped:
            print(f"  {line}")
    print(f"Output directory: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
