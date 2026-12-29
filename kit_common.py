#!/usr/bin/env python3
"""Shared helpers for the Luther 1545 translation kit."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
BOOKS_PATH = ROOT / "books.json"
CONFIG_PATH = ROOT / "config.json"
SOURCE_DIR = ROOT / "source"
OUTPUT_DIR = ROOT / "output"
COMPILED_DIR = ROOT / "compiled"
LOG_DIR = ROOT / "logs"
INSTRUCTION_PATH = ROOT / "MASTER_INSTRUCTION.txt"
GLOSSARY_PATH = ROOT / "GLOSSARY.txt"


def configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_config() -> dict[str, Any]:
    cfg = load_json(CONFIG_PATH)
    return cfg


def load_books() -> list[dict[str, Any]]:
    data = load_json(BOOKS_PATH)
    return data["books"]


def normalize_key(value: str) -> str:
    value = value.strip().lower()
    value = value.replace("ä", "a").replace("ö", "o").replace("ü", "u").replace("ß", "ss")
    value = value.replace("-", "_").replace(" ", "_")
    value = re.sub(r"_+", "_", value)
    return value


def resolve_book(query: str, books: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Resolve a book from a folder name, English name, German name, short name, or number."""
    if books is None:
        books = load_books()
    raw = query.strip()
    q = normalize_key(raw)

    exact_checks = []
    for book in books:
        aliases = {
            normalize_key(book["folder"]),
            normalize_key(book["english"]),
            normalize_key(book["german"]),
            normalize_key(book["short"]),
            normalize_key(str(book["number"])),
            normalize_key(f"{book['number']:02d}"),
            normalize_key(f"{book['number']:03d}"),
        }
        # 1_Samuel also matches 1samuel / 1 samuel
        aliases.add(normalize_key(book["english"].replace(" ", "")))
        exact_checks.append((book, aliases))
        if q in aliases:
            return book

    # Allow "01_Genesis" style already covered; also trailing English after number.
    numbered = re.match(r"^0*(\d+)(?:_|$)", q)
    if numbered:
        num = int(numbered.group(1))
        for book in books:
            if book["number"] == num:
                return book

    matches = []
    for book, aliases in exact_checks:
        if any(q in alias or alias in q for alias in aliases if len(q) >= 3):
            matches.append(book)
    # Prefer exact English unique starts, but refuse ambiguous "John"
    unique = []
    for book in books:
        eng = normalize_key(book["english"])
        if eng == q or eng.startswith(q + "_") or q == normalize_key(book["english"].split()[-1]) and not book["english"][0].isdigit():
            if normalize_key(book["english"]) == q:
                return book
            unique.append(book)
    # If query is 'john', return the Gospel only, not 1-3 John.
    if q == "john":
        for book in books:
            if book["folder"] == "43_John":
                return book
    if len(unique) == 1:
        return unique[0]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ", ".join(b["folder"] for b in matches[:8])
        raise ValueError(f"Ambiguous book {query!r}. Try a folder name such as: {names}")
    raise ValueError(
        f"Unknown book {query!r}. Use --list-books to see names such as Genesis, 45_Romans, or Röm."
    )


def parse_range(spec: str | None, chapter_numbers: list[int]) -> list[int]:
    if not spec or spec.strip().lower() in {"all", "*"}:
        return list(chapter_numbers)
    wanted: list[int] = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "-" in chunk:
            start_s, end_s = chunk.split("-", 1)
            start, end = int(start_s), int(end_s)
            if end < start:
                start, end = end, start
            wanted.extend(range(start, end + 1))
        else:
            wanted.append(int(chunk))
    available = set(chapter_numbers)
    missing = [n for n in wanted if n not in available]
    if missing:
        raise ValueError(f"Chapter(s) not in this book: {missing}")
    # Preserve order, drop duplicates.
    seen = set()
    out = []
    for n in wanted:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def source_chapter_path(book: dict[str, Any], chapter: int) -> Path:
    return SOURCE_DIR / book["folder"] / f"ch{chapter:03d}.txt"


def output_chapter_path(book: dict[str, Any], chapter: int) -> Path:
    return OUTPUT_DIR / book["folder"] / f"ch{chapter:03d}.txt"


def estimate_tokens(text: str) -> int:
    """Rough token estimate. Unusual 1545 spelling can tokenize less efficiently
    than modern English, so this takes the higher of two simple heuristics."""
    if not text:
        return 0
    by_chars = max(1, (len(text) + 3) // 4)
    by_words = int(len(re.findall(r"\S+", text)) * 1.5) + 1
    return max(by_chars, by_words)


def pricing_for(cfg: dict[str, Any], model: str) -> dict[str, float] | None:
    return (cfg.get("pricing") or {}).get(model)


def estimate_cost_usd(
    cfg: dict[str, Any],
    model: str,
    input_tokens: int,
    output_tokens: int,
    cached_tokens: int = 0,
) -> float | None:
    table = pricing_for(cfg, model)
    if not table:
        return None
    threshold = int(table.get("long_context_threshold") or 0)
    # Long-context rates apply to the whole request once the prompt reaches the threshold.
    long_context = bool(threshold and input_tokens >= threshold)
    if long_context:
        in_rate = table["long_input_per_million"]
        cached_rate = table["long_cached_input_per_million"]
        out_rate = table["long_output_per_million"]
    else:
        in_rate = table["input_per_million"]
        cached_rate = table["cached_input_per_million"]
        out_rate = table["output_per_million"]
    uncached = max(0, input_tokens - cached_tokens)
    cached = min(cached_tokens, input_tokens)
    return (
        (uncached / 1_000_000.0) * in_rate
        + (cached / 1_000_000.0) * cached_rate
        + (output_tokens / 1_000_000.0) * out_rate
    )


def load_instruction(register: str) -> str:
    text = INSTRUCTION_PATH.read_text(encoding="utf-8")
    text = re.sub(
        r"^REGISTER:\s*\w+",
        f"REGISTER: {register}",
        text,
        count=1,
        flags=re.MULTILINE,
    )
    return text


def load_glossary() -> str:
    return GLOSSARY_PATH.read_text(encoding="utf-8")


def build_system_prompt(register: str) -> str:
    return load_instruction(register).rstrip() + "\n\n" + load_glossary().rstrip() + "\n"


def chapter_body_for_translation(source_text: str, include_notes: bool) -> str:
    if include_notes:
        return source_text
    lines = []
    for line in source_text.splitlines():
        if line.startswith("NOTE:"):
            continue
        lines.append(line)
    return "\n".join(lines) + "\n"


def list_status(books: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for book in books:
        done = 0
        for n in book["chapter_numbers"]:
            if output_chapter_path(book, n).is_file():
                done += 1
        rows.append(
            {
                "folder": book["folder"],
                "english": book["english"],
                "section": book["section"],
                "chapters": book["chapters"],
                "done": done,
            }
        )
    return rows
