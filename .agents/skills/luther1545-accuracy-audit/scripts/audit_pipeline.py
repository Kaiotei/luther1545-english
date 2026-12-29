#!/usr/bin/env python3
"""Read-only three-way accuracy audit pipeline for Luther 1545 (Letzte Hand).

Compares:
  1. Archive.org 1545 Wittenberg JPEG scans (bibliagermanica10000vari / 1545-biblia-wittenberg)
  2. Plain-text German source (source/<book>/chNNN.txt)
  3. English translation (output/<book>/chNNN.txt)

Strictly read-only with respect to the translation kit workspace: never writes
to source/, output/, compiled/, logs/, or root kit files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

KIT_ROOT = Path(__file__).resolve().parents[4]
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

import check  # noqa: E402
import kit_common as kit  # noqa: E402


ARCHIVE_PRIMARY = "bibliagermanica10000vari"
ARCHIVE_CROSS = "1545-biblia-wittenberg"
USER_AGENT = "luther1545-audit-pipeline/1.0"
JPEG_MAGIC = b"\xff\xd8\xff"
MIN_JPEG_BYTES = 10 * 1024

PRINT_CORRECTIONS_PATH = KIT_ROOT / "source" / "_original" / "print_corrections.json"
LOG_CHUNK_PATH = KIT_ROOT / "logs" / "chunk-001-resources.txt"

# --- Heuristic tables -------------------------------------------------------

FALSE_FRIEND_RULES: list[tuple[str, re.Pattern[str], re.Pattern[str], re.Pattern[str] | None, str]] = [
    (
        "erwürgen -> strangle",
        re.compile(r"\berwürg\w*", re.IGNORECASE),
        re.compile(r"\bstrangl\w*", re.IGNORECASE),
        None,
        "ENHG 'erwürgen' means slay / put to death (even by sword, cf. Gen 34:25), not strangle.",
    ),
    (
        "Geschichten -> stories",
        re.compile(r"\bgeschicht(?:e|en)?\b", re.IGNORECASE),
        re.compile(r"\bstor(?:y|ies)\b", re.IGNORECASE),
        None,
        "ENHG 'Geschichte(n)' means events / happenings / things done, not fictional 'stories'.",
    ),
    (
        "anbeten -> pray",
        re.compile(r"\b(?:anbet\w*|angebet\w*|betet\w*\s+an)\b", re.IGNORECASE),
        re.compile(r"\bpray\w*", re.IGNORECASE),
        re.compile(r"\bworship\w*", re.IGNORECASE),
        "ENHG 'anbeten' means worship / bow in worship, distinct from 'beten' (pray).",
    ),
    (
        "fast -> almost",
        re.compile(r"\bfast\b", re.IGNORECASE),
        re.compile(r"\balmost\b", re.IGNORECASE),
        None,
        "ENHG 'fast' usually means very / greatly / exceedingly, not 'almost'.",
    ),
    (
        "schlecht -> bad/evil",
        re.compile(r"\bschlecht\w*\b", re.IGNORECASE),
        re.compile(r"\b(?:bad|evil|wicked)\b", re.IGNORECASE),
        None,
        "ENHG 'schlecht' means plain / simple / straight, not 'bad' or 'evil'.",
    ),
]

ENHG_PRETERITE_DE_RE = re.compile(
    r"\b(?:machet|scheidet|nennet|schwebet|setzet|setzt|heiliget|pflantzet|"
    r"bawet|saget|keret|wonet|redet|antwortet|recket|fasset|opffert|zeuget|segnet)\b",
    re.IGNORECASE,
)
EN_PRESENT_3SG_RE = re.compile(
    r"\b(?:makes|separates|names|hovers|sets|sanctifies|plants|builds|says|"
    r"turns|dwells|lives|speaks|answers|stretches|grasps|offers|begets|blesses)\b"
)
EN_PAST_VERB_RE = re.compile(
    r"\b(?:was|were|had|did|said|saw|came|made|created|took|laid|bound|"
    r"brought|went|answered|gave|called|lived|blessed|rested|finished|"
    r"sent|drove|stood|put|planted|built|named|separated|turned|hovered)\b"
)

XML_GLUED_DIGIT_RE = re.compile(
    r"(?<!\S)(?:\d+[A-Za-zÄÖÜäöüß]{2,}|[A-Za-zÄÖÜäöüß]{2,}\d+)(?!\S)"
)
XML_KNOWN_TYPOS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bdei\b"), "Suspicious token 'dei' (check scan for 'der' or 'die')."),
    (re.compile(r"\bmir\s+jr\b", re.IGNORECASE), "Suspicious 'mir jr' (check scan for 'mit jr')."),
    (re.compile(r"\bvng\b", re.IGNORECASE), "Suspicious 'vng' (check scan for 'vnd')."),
    (re.compile(r"\b3ott\b"), "Digit-for-letter OCR slip '3ott' (check scan for 'Gott')."),
    (re.compile(r"\bfertigkeit\b", re.IGNORECASE), "Check scan for 'fertigkeit' vs 'fettigkeit' (r/t slip)."),
    (re.compile(r"\bschaffen\b", re.IGNORECASE), "Check scan for 'schaffen' vs 'schlaffen' (in rest/sleep context)."),
    (re.compile(r"\bblieb\s+hatte\b", re.IGNORECASE), "Suspicious 'blieb hatte' (check scan for 'lieb hatte')."),
    (re.compile(r"\bsit\s+plus\b", re.IGNORECASE), "Suspicious Latin 'sit plus' (check scan for 'sit pius')."),
]

LATIN_MARKER_RE = re.compile(
    r"\b(?:dicunt|quod|etiamsi|sensus|ille|valde|hoc|loco|id\s+est|jd\s+est|"
    r"vt\s+supra|ut\s+supra|non\s+est|ebrei|rabini|grammatici|hieronymum|"
    r"dominus|deus|verbum|eius|quia|enim|autem|ergo|sed\s+nos|aceruus|"
    r"testimonij|reuerentia|cultus|secuti|negligimus|punctis|apparet|docetur)\b",
    re.IGNORECASE,
)

# German words preceded by English articles/determiners or unmistakable German demonym/noun forms
EN_ARTICLE_TOKEN_RE = re.compile(
    r"\b(?:the|a|an|some|many|all)\s+([A-ZÄÖÜ][a-zäöüß]{2,}|[a-zäöüß]{4,})\b"
)
GERMAN_SUFFIX_RE = re.compile(r"(?:er|en|ung|heit|keit|schafft|lich)$")

# Core noun stem->lemma maps for Verse-vs-NOTE alignment checks
NOTE_STEM_MAP: dict[str, tuple[re.Pattern[str], dict[str, str]]] = {
    "Kraut": (re.compile(r"\bkraut\b", re.IGNORECASE), {"herb": "herb", "herbs": "herb", "plant": "plant", "plants": "plant"}),
    "Vieh": (re.compile(r"\bvieh\b", re.IGNORECASE), {"cattle": "cattle", "livestock": "livestock"}),
    "Gewürm": (re.compile(r"\bgewürm\b", re.IGNORECASE), {"vermin": "vermin", "creeping": "creeping", "worm": "worm", "worms": "worm"}),
    "Thier": (re.compile(r"\bthier\w*\b", re.IGNORECASE), {"animal": "animal", "animals": "animal", "beast": "beast", "beasts": "beast"}),
    "Feste": (re.compile(r"\bfeste\b", re.IGNORECASE), {"firm structure": "firm_structure", "firmament": "firmament", "vault": "vault"}),
    "Gras": (re.compile(r"\bgras\b", re.IGNORECASE), {"grass": "grass"}),
    "Bewme": (re.compile(r"\bb[ae]wme?\b|\bb[äa]ume?\b", re.IGNORECASE), {"tree": "tree", "trees": "tree"}),
    "Himmel": (re.compile(r"\bhim+el\b", re.IGNORECASE), {"heaven": "heaven", "heavens": "heaven", "sky": "sky"}),
    "Erde": (re.compile(r"\berde[n]?\b", re.IGNORECASE), {"earth": "earth", "land": "land", "ground": "ground"}),
    "Meer": (re.compile(r"\bmeer\b", re.IGNORECASE), {"sea": "sea", "seas": "sea"}),
    "Liecht": (re.compile(r"\bliecht\w*\b", re.IGNORECASE), {"light": "light", "lights": "light"}),
    "Vogel": (re.compile(r"\bvogel|geuogel\b", re.IGNORECASE), {"bird": "bird", "birds": "bird", "fowl": "fowl"}),
    "Fisch": (re.compile(r"\bfisch\w*\b", re.IGNORECASE), {"fish": "fish", "fishes": "fish"}),
}

PLURAL_MENSCHEN_RE = re.compile(
    r"(?<!\bden\s)(?<!\bdem\s)(?<!\bdes\s)(?<!\beinen\s)(?<!\beinem\s)(?<!\beines\s)"
    r"\bMenschen\b(?=.*\b(?:Die|die|sie|alle)\b)"
)
SINGULAR_MAN_OUT_RE = re.compile(r"\bman\b", re.IGNORECASE)
PLURAL_HUMAN_OUT_RE = re.compile(r"\b(?:humans|people|men|mankind)\b", re.IGNORECASE)


# --- Hashing & Snapshot Helpers --------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot_scope_files(book: dict[str, Any]) -> dict[str, list[Path]]:
    """Collect the exact file groups monitored for read-only integrity."""
    folder = book["folder"]
    groups: dict[str, list[Path]] = {
        "source_book": sorted((KIT_ROOT / "source" / folder).glob("*.txt"))
        if (KIT_ROOT / "source" / folder).is_dir()
        else [],
        "output_book": sorted((KIT_ROOT / "output" / folder).glob("*.txt"))
        if (KIT_ROOT / "output" / folder).is_dir()
        else [],
        "source_original": sorted((KIT_ROOT / "source" / "_original").glob("*"))
        if (KIT_ROOT / "source" / "_original").is_dir()
        else [],
        "compiled_books": sorted((KIT_ROOT / "compiled" / "books").glob(f"{folder}*"))
        if (KIT_ROOT / "compiled" / "books").is_dir()
        else [],
        "logs": sorted((KIT_ROOT / "logs").glob("*.txt"))
        if (KIT_ROOT / "logs").is_dir()
        else [],
    }
    return {k: [p for p in v if p.is_file()] for k, v in groups.items()}


def inspect_compiled_status(book: dict[str, Any]) -> dict[str, Any]:
    """Check whether compiled/books/<folder>.txt exists and matches output/."""
    folder = book["folder"]
    compiled_txt = KIT_ROOT / "compiled" / "books" / f"{folder}.txt"
    out_files = sorted((KIT_ROOT / "output" / folder).glob("ch*.txt"))
    newest_out_mtime = max((p.stat().st_mtime for p in out_files), default=0.0)

    if not compiled_txt.is_file():
        return {"status": "missing", "path": str(compiled_txt), "detail": "Compiled book file not found."}

    text = compiled_txt.read_text(encoding="utf-8")
    untranslated = re.findall(r"\[Chapter (\d+) not yet (?:translated|checked)\]", text)
    compiled_mtime = compiled_txt.stat().st_mtime
    if untranslated:
        return {
            "status": "stale_partial",
            "path": str(compiled_txt),
            "missing_chapters_in_compiled": len(untranslated),
            "output_chapters": len(out_files),
            "detail": (
                f"compiled/books/{folder}.txt omits {len(untranslated)} chapter(s) "
                f"while output/{folder}/ has {len(out_files)} chapters."
            ),
        }
    if compiled_mtime < newest_out_mtime:
        return {
            "status": "stale_older",
            "path": str(compiled_txt),
            "output_chapters": len(out_files),
            "detail": f"compiled/books/{folder}.txt is older than newest output/{folder}/ chapter.",
        }
    return {"status": "current", "path": str(compiled_txt), "output_chapters": len(out_files)}


def cmd_snapshot(args: argparse.Namespace) -> int:
    books = kit.load_books()
    book = kit.resolve_book(args.book, books)
    chapters = kit.parse_range(args.range_, book["chapter_numbers"])
    groups = _snapshot_scope_files(book)

    files_record: dict[str, dict[str, Any]] = {}
    for group_files in groups.values():
        for path in group_files:
            rel = path.relative_to(KIT_ROOT).as_posix()
            st = path.stat()
            files_record[rel] = {
                "sha256": sha256_file(path),
                "size": st.st_size,
                "mtime": st.st_mtime,
            }

    payload = {
        "kit_root": str(KIT_ROOT),
        "book_folder": book["folder"],
        "book_english": book["english"],
        "chapters": chapters,
        "compiled_status": inspect_compiled_status(book),
        "file_count": len(files_record),
        "files": files_record,
    }
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Snapshot saved: {out_path}")
    print(f"Monitored files: {len(files_record)} (book={book['folder']}, chapters={chapters[0]}-{chapters[-1]})")
    print(f"Compiled status: {payload['compiled_status']['status']} — {payload['compiled_status'].get('detail', '')}")
    return 0


def cmd_verify_readonly(args: argparse.Namespace) -> int:
    snap_path = Path(args.snapshot).resolve()
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    books = kit.load_books()
    book = kit.resolve_book(snap["book_folder"], books)
    groups = _snapshot_scope_files(book)

    current_paths: dict[str, Path] = {}
    for group_files in groups.values():
        for path in group_files:
            current_paths[path.relative_to(KIT_ROOT).as_posix()] = path

    recorded: dict[str, dict[str, Any]] = snap["files"]
    added = sorted(set(current_paths) - set(recorded))
    deleted = sorted(set(recorded) - set(current_paths))
    modified = [
        rel
        for rel in sorted(set(current_paths) & set(recorded))
        if sha256_file(current_paths[rel]) != recorded[rel]["sha256"]
    ]

    if not added and not deleted and not modified:
        print(f"READ-ONLY VERIFIED: {len(recorded)} files unchanged.")
        return 0

    print("READ-ONLY VIOLATION DETECTED:", file=sys.stderr)
    for rel in added:
        print(f"  ADDED:    {rel}", file=sys.stderr)
    for rel in deleted:
        print(f"  DELETED:  {rel}", file=sys.stderr)
    for rel in modified:
        print(f"  MODIFIED: {rel}", file=sys.stderr)
    return 1


# --- Archive.org Page Mapping -----------------------------------------------

def _parse_log_book_bounds() -> dict[str, tuple[int, int]]:
    """Extract fallback (min_page, max_page) bounds per book from logs/chunk-001-resources.txt."""
    if not LOG_CHUNK_PATH.is_file():
        return {}
    books = kit.load_books()
    name_to_folder: dict[str, str] = {}
    for b in books:
        name_to_folder[b["english"].upper()] = b["folder"]
        name_to_folder[b["german"].upper()] = b["folder"]

    bounds: dict[str, tuple[int, int]] = {}
    pat = re.compile(
        r"^([1-3]?\s*[A-Z ]+?)\s*(?:\d+-\d+\s*)?[—-]\s*MARGIN AUDIT\s*\([^)]*?n(\d+)[–-]n?(\d+)",
        re.IGNORECASE | re.MULTILINE,
    )
    text = LOG_CHUNK_PATH.read_text(encoding="utf-8")
    for m in pat.finditer(text):
        raw_name = re.sub(r"\s+", " ", m.group(1).strip().upper())
        folder = name_to_folder.get(raw_name)
        if folder:
            bounds[folder] = (int(m.group(2)), int(m.group(3)))
    return bounds


def build_book_page_map(book: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Map every chapter in `book` to Archive.org bibliagermanica10000vari scan pages."""
    folder = book["folder"]
    chapters = book["chapter_numbers"]
    anchored: dict[int, set[int]] = {}

    if PRINT_CORRECTIONS_PATH.is_file():
        data = kit.load_json(PRINT_CORRECTIONS_PATH)
        for entry in data.get("corrections", []):
            if entry.get("folder") != folder:
                continue
            ch = entry.get("chapter")
            if ch not in chapters:
                continue
            pages = [int(n) for n in re.findall(r"\bn(\d+)\b", entry.get("evidence", ""))]
            if pages:
                anchored.setdefault(int(ch), set()).update(pages)

    book_bounds = _parse_log_book_bounds().get(folder)
    anchor_list = sorted(anchored)

    result: dict[int, dict[str, Any]] = {}
    for ch in chapters:
        if ch in anchored:
            ps = sorted(anchored[ch])
            result[ch] = {
                "chapter": ch,
                "pages": ps,
                "min_page": ps[0],
                "max_page": ps[-1],
                "source": "anchored",
            }
            continue

        # Interpolate from nearest anchors or book bounds
        prev_chs = [a for a in anchor_list if a < ch]
        next_chs = [a for a in anchor_list if a > ch]
        if prev_chs and next_chs:
            c0, c1 = prev_chs[-1], next_chs[0]
            p0, p1 = max(anchored[c0]), min(anchored[c1])
            frac = (ch - c0) / (c1 - c0)
            est = round(p0 + frac * (p1 - p0))
            lo, hi = min(p0, est), max(p0, min(p1, est + 1))
        elif next_chs:
            c1 = next_chs[0]
            p1 = min(anchored[c1])
            p0 = book_bounds[0] if book_bounds else max(1, p1 - 2)
            lo, hi = min(p0, p1), max(p0, p1)
        elif prev_chs:
            c0 = prev_chs[-1]
            p0 = max(anchored[c0])
            p1 = book_bounds[1] if book_bounds else p0 + 2
            lo, hi = min(p0, p1), max(p0, p1)
        elif book_bounds:
            p0, p1 = book_bounds
            frac_lo = (ch - chapters[0]) / max(1, len(chapters) - 1)
            est = round(p0 + frac_lo * (p1 - p0))
            lo, hi = max(p0, est - 1), min(p1, est + 1)
        else:
            lo, hi = 0, 0

        ps = list(range(lo, hi + 1)) if lo and hi else []
        result[ch] = {
            "chapter": ch,
            "pages": ps,
            "min_page": lo if ps else None,
            "max_page": hi if ps else None,
            "source": "interpolated" if ps else "unmapped",
        }
    return result


def cmd_page_map(args: argparse.Namespace) -> int:
    books = kit.load_books()
    book = kit.resolve_book(args.book, books)
    chapters = kit.parse_range(args.range_, book["chapter_numbers"])
    pmap = build_book_page_map(book)
    selected = [pmap[ch] for ch in chapters]
    all_pages = sorted({p for row in selected for p in row["pages"]})

    payload = {
        "book_folder": book["folder"],
        "archive_item": ARCHIVE_PRIMARY,
        "url_template": f"https://archive.org/download/{ARCHIVE_PRIMARY}/page/n{{N}}_w1800.jpg",
        "range_min_page": all_pages[0] if all_pages else None,
        "range_max_page": all_pages[-1] if all_pages else None,
        "chapters": selected,
    }
    if args.json:
        out_path = Path(args.json).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    span = f"n{all_pages[0]}-n{all_pages[-1]}" if all_pages else "unmapped"
    print(f"Page map for {book['folder']} chapters {chapters[0]}-{chapters[-1]} ({ARCHIVE_PRIMARY}): {span}")
    for row in selected:
        pstr = f"n{row['min_page']}-n{row['max_page']}" if row["pages"] else "none"
        print(f"  ch{row['chapter']:03d}: {pstr:<11} [{row['source']}]")
    return 0


# --- Scan Downloader --------------------------------------------------------

def parse_page_spec(spec: str) -> list[int]:
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip().lstrip("nN")
        if not part:
            continue
        if "-" in part:
            a_s, b_s = part.split("-", 1)
            a, b = int(a_s.lstrip("nN")), int(b_s.lstrip("nN"))
            if b < a:
                a, b = b, a
            pages.extend(range(a, b + 1))
        else:
            pages.append(int(part))
    seen: set[int] = set()
    ordered: list[int] = []
    for p in pages:
        if p not in seen:
            seen.add(p)
            ordered.append(p)
    return ordered


def _download_bytes(url: str, timeout: int, retries: int) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(1.5 * (2**attempt))
    raise RuntimeError(f"Failed to download {url}: {last_err}")


def _resolve_djvu_filename(source_item: str, timeout: int, retries: int) -> str:
    if source_item == ARCHIVE_PRIMARY:
        return f"{ARCHIVE_PRIMARY}_djvu.txt"
    meta_url = f"https://archive.org/metadata/{source_item}/files"
    raw = _download_bytes(meta_url, timeout=timeout, retries=retries)
    files = json.loads(raw.decode("utf-8")).get("result", [])
    for entry in files:
        name = entry.get("name", "")
        if name.endswith("_djvu.txt"):
            return name
    return f"{source_item}_djvu.txt"


def cmd_fetch_scans(args: argparse.Namespace) -> int:
    cache_dir = Path(args.cache_dir).resolve()
    scans_dir = cache_dir / "scans" / args.source
    scans_dir.mkdir(parents=True, exist_ok=True)
    pages = parse_page_spec(args.pages)
    if not pages:
        print("No valid page numbers supplied.", file=sys.stderr)
        return 2

    saved_paths: list[Path] = []
    for page in pages:
        dest = scans_dir / f"n{page}_w{args.width}.jpg"
        if dest.is_file() and dest.stat().st_size > MIN_JPEG_BYTES:
            with dest.open("rb") as fh:
                if fh.read(3) == JPEG_MAGIC:
                    print(f"cached: {dest}")
                    saved_paths.append(dest)
                    continue

        url = f"https://archive.org/download/{args.source}/page/n{page}_w{args.width}.jpg"
        data = _download_bytes(url, timeout=args.timeout, retries=args.retries)
        if not data.startswith(JPEG_MAGIC) or len(data) <= MIN_JPEG_BYTES:
            print(
                f"Invalid JPEG payload for n{page} ({len(data)} bytes, magic={data[:4]!r})",
                file=sys.stderr,
            )
            return 1
        tmp = dest.with_suffix(".jpg.tmp")
        tmp.write_bytes(data)
        tmp.replace(dest)
        print(f"fetched: {dest} ({len(data)} bytes)")
        saved_paths.append(dest)

    if args.fetch_ocr:
        ocr_dir = cache_dir / "ocr"
        ocr_dir.mkdir(parents=True, exist_ok=True)
        djvu_name = _resolve_djvu_filename(args.source, timeout=args.timeout, retries=args.retries)
        ocr_dest = ocr_dir / f"{args.source}_djvu.txt"
        if not ocr_dest.is_file() or ocr_dest.stat().st_size == 0:
            encoded_name = urllib.parse.quote(djvu_name)
            ocr_url = f"https://archive.org/download/{args.source}/{encoded_name}"
            ocr_bytes = _download_bytes(ocr_url, timeout=max(args.timeout, 60), retries=args.retries)
            tmp = ocr_dest.with_suffix(".txt.tmp")
            tmp.write_bytes(ocr_bytes)
            tmp.replace(ocr_dest)
            print(f"fetched ocr: {ocr_dest} ({len(ocr_bytes)} bytes)")
        else:
            print(f"cached ocr: {ocr_dest}")

    return 0


# --- Heuristic Pre-Scanner --------------------------------------------------

def _collect_allowlist_names(src_blocks: list[check.VerseBlock]) -> set[str]:
    """Tokens printed verbatim as capitalized names in source/notes stay as printed."""
    names: set[str] = set()
    for b in src_blocks:
        for text in [b.text, *b.notes]:
            for w in re.findall(r"\b[A-ZÄÖÜ][A-Za-zÄÖÜäöüß]{2,}\b", text):
                names.add(w)
    return names


def _scan_block_heuristics(
    book: dict[str, Any],
    src: check.VerseBlock,
    dst: check.VerseBlock | None,
    chapter_pages: list[int],
    flags: list[dict[str, Any]],
) -> dict[str, int]:
    """Run all heuristic detectors on one verse block and return summary counts."""
    ch, v = src.chapter, src.verse
    drift_counts = {"mensch_man": 0}

    def add_flag(
        code: str,
        category: str,
        note_idx: int | None,
        german: str,
        english: str,
        detail: str,
    ) -> None:
        flags.append(
            {
                "chapter": ch,
                "verse": v,
                "note": note_idx,
                "code": code,
                "suggested_category": category,
                "german": german,
                "english": english,
                "detail": detail,
                "scan_pages": chapter_pages,
            }
        )

    # 1. XML source suspects on verse + NOTEs
    for idx, german in [(None, src.text), *((i + 1, n) for i, n in enumerate(src.notes))]:
        en = (dst.text if idx is None else (dst.notes[idx - 1] if idx - 1 < len(dst.notes) else "")) if dst else ""
        for m in XML_GLUED_DIGIT_RE.finditer(german):
            tok = m.group(0)
            if re.fullmatch(r"\d+(?:er|en|ten|st|nd|rd|th)", tok, re.IGNORECASE):
                continue
            add_flag("XML_SOURCE_SUSPECT", "P1", idx, german, en, f"Glued digit/letters token '{tok}'.")
        for pat, msg in XML_KNOWN_TYPOS:
            if pat.search(german):
                add_flag("XML_SOURCE_SUSPECT", "P1", idx, german, en, msg)

        # 2. Latin NOTE flag
        if idx is not None:
            latin_hits = LATIN_MARKER_RE.findall(german)
            if len(latin_hits) >= 2:
                add_flag(
                    "LATIN_NOTE",
                    "T1",
                    idx,
                    german,
                    en,
                    f"Latin NOTE ({len(latin_hits)} Latin markers); verify scan & Latin translation.",
                )

    if dst is None:
        return drift_counts

    # 3. False friends on verse + NOTEs
    for idx, german, en in [
        (None, src.text, dst.text),
        *((i + 1, n, dst.notes[i] if i < len(dst.notes) else "") for i, n in enumerate(src.notes)),
    ]:
        for name, de_pat, en_pat, unless_en_pat, reason in FALSE_FRIEND_RULES:
            if de_pat.search(german) and en_pat.search(en):
                if unless_en_pat and unless_en_pat.search(en):
                    continue
                add_flag("ENHG_FALSE_FRIEND", "T1", idx, german, en, f"{name}: {reason}")

    # 4. Mixed ENHG apocopated preterite
    if ENHG_PRETERITE_DE_RE.search(src.text) and EN_PRESENT_3SG_RE.search(dst.text):
        has_past = bool(EN_PAST_VERB_RE.search(dst.text))
        detail = (
            "Mixed past and present tense in narrative verse with ENHG apocopated preterite."
            if has_past
            else "ENHG apocopated preterite rendered in present tense."
        )
        add_flag("MIXED_ENHG_PRETERITE", "T3", None, src.text, dst.text, detail)

    # 5. Untranslated German tokens (e.g., "the Syrer")
    src_tokens = set(re.findall(r"\b[A-Za-zÄÖÜäöüß]{3,}\b", src.text))
    for m in EN_ARTICLE_TOKEN_RE.finditer(dst.text):
        tok = m.group(1)
        if tok in src_tokens and GERMAN_SUFFIX_RE.search(tok):
            # Exclude English-identical loanwords or known plural biblical tribes ending in -en/-er if same in English
            if tok.lower() in {"linen", "water", "father", "mother", "brother", "sister", "silver", "order", "number", "garden", "children"}:
                continue
            add_flag(
                "UNTRANSLATED_GERMAN_TOKEN",
                "T2",
                None,
                src.text,
                dst.text,
                f"Possible untranslated German noun/demonym '{tok}' after article in English output.",
            )

    # 6. Verse-vs-NOTE lexical mismatch
    for i, note_de in enumerate(src.notes):
        if len(note_de.split()) > 10 or i >= len(dst.notes):
            continue
        note_en = dst.notes[i]
        for label, (de_pat, stem_lemmas) in NOTE_STEM_MAP.items():
            if de_pat.search(src.text) and de_pat.search(note_de):
                v_lemmas = {lemma for s, lemma in stem_lemmas.items() if re.search(rf"\b{re.escape(s)}\b", dst.text, re.IGNORECASE)}
                n_lemmas = {lemma for s, lemma in stem_lemmas.items() if re.search(rf"\b{re.escape(s)}\b", note_en, re.IGNORECASE)}
                if v_lemmas and n_lemmas and not (v_lemmas & n_lemmas):
                    add_flag(
                        "VERSE_NOTE_LEXICAL_MISMATCH",
                        "T2",
                        i + 1,
                        f"VERSE: {src.text} | NOTE: {note_de}",
                        f"VERSE: {dst.text} | NOTE: {note_en}",
                        f"German '{label}' rendered {sorted(v_lemmas)} in verse vs {sorted(n_lemmas)} in NOTE.",
                    )

    # 7. Convention drift (plural Menschen -> singular man; Mose -> Moses; Mensch -> man aggregate)
    if PLURAL_MENSCHEN_RE.search(src.text) and SINGULAR_MAN_OUT_RE.search(dst.text) and not PLURAL_HUMAN_OUT_RE.search(dst.text):
        add_flag(
            "CONVENTION_DRIFT",
            "T2",
            None,
            src.text,
            dst.text,
            "Plural German 'Menschen' rendered singular 'man'.",
        )
    if re.search(r"\bMose\b", src.text) and not re.search(r"\bMoses\b", src.text) and re.search(r"\bMoses\b", dst.text):
        add_flag(
            "CONVENTION_DRIFT",
            "T4",
            None,
            src.text,
            dst.text,
            "Printed name 'Mose' rendered as 'Moses'.",
        )
    if re.search(r"\bMensch(?:en)?\b", src.text) and re.search(r"\bman\b", dst.text, re.IGNORECASE):
        drift_counts["mensch_man"] += 1

    return drift_counts


def _attach_ocr_context(flags: list[dict[str, Any]], ocr_path: Path) -> None:
    if not ocr_path.is_file():
        return
    ocr_lines = ocr_path.read_text(encoding="utf-8", errors="replace").splitlines()
    for flag in flags:
        if flag["code"] != "XML_SOURCE_SUSPECT":
            continue
        words = [w for w in re.findall(r"[A-Za-zÄÖÜäöüß]{5,}", flag["german"]) if w.lower() not in {"aber", "oder", "denn"}]
        if not words:
            continue
        needle = words[0][:5].lower()
        hits = [line.strip() for line in ocr_lines if needle in line.lower()][:2]
        if hits:
            flag["ocr_hints"] = hits


def cmd_prescan(args: argparse.Namespace) -> int:
    books = kit.load_books()
    book = kit.resolve_book(args.book, books)
    chapters = kit.parse_range(args.range_, book["chapter_numbers"])
    pmap = build_book_page_map(book)
    compiled_info = inspect_compiled_status(book)

    all_flags: list[dict[str, Any]] = []
    check_failures: list[str] = []
    check_warnings: list[str] = []
    chapter_stats: list[dict[str, Any]] = []

    for ch in chapters:
        src_path = kit.source_chapter_path(book, ch)
        out_path = kit.output_chapter_path(book, ch)
        src_text = src_path.read_text(encoding="utf-8")
        _, src_blocks = check.parse_chapter(src_text.lstrip("\ufeff"))
        out_blocks: list[check.VerseBlock] = []
        if out_path.is_file():
            out_text = out_path.read_text(encoding="utf-8")
            _, out_blocks = check.parse_chapter(out_text.lstrip("\ufeff"))
            fails = check.check_texts(src_text, out_text)
            warns = check.check_warnings(src_text, out_text)
            check_failures.extend(f"ch{ch:03d}: {r}" for r in fails)
            check_warnings.extend(f"ch{ch:03d}: {w}" for w in warns)
        else:
            check_failures.append(f"ch{ch:03d}: output file missing")

        out_map = {b.key: b for b in out_blocks}
        ch_pages = pmap[ch]["pages"]
        ch_mensch_man = 0
        ch_flags_before = len(all_flags)
        for src_b in src_blocks:
            counts = _scan_block_heuristics(book, src_b, out_map.get(src_b.key), ch_pages, all_flags)
            ch_mensch_man += counts["mensch_man"]

        chapter_stats.append(
            {
                "chapter": ch,
                "verses": len(src_blocks),
                "notes": sum(len(b.notes) for b in src_blocks),
                "xrefs": sum(len(b.xrefs) for b in src_blocks),
                "scan_pages": ch_pages,
                "heuristic_flags": len(all_flags) - ch_flags_before,
                "mensch_as_man_verses": ch_mensch_man,
            }
        )

    if args.with_ocr and args.cache_dir:
        ocr_file = Path(args.cache_dir).resolve() / "ocr" / f"{ARCHIVE_PRIMARY}_djvu.txt"
        _attach_ocr_context(all_flags, ocr_file)

    all_pages = sorted({p for row in chapter_stats for p in row["scan_pages"]})
    payload = {
        "book_folder": book["folder"],
        "chapters": chapters,
        "scan_page_span": [all_pages[0], all_pages[-1]] if all_pages else None,
        "compiled_status": compiled_info,
        "check_failures": check_failures,
        "check_warnings": check_warnings,
        "chapter_stats": chapter_stats,
        "flags": all_flags,
    }

    if args.json:
        out_json = Path(args.json).resolve()
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    span_str = f"n{all_pages[0]}-n{all_pages[-1]}" if all_pages else "unmapped"
    print(f"Prescan: {book['folder']} chapters {chapters[0]}-{chapters[-1]} (scans {span_str})")
    print(f"  Compiled status: {compiled_info['status']} ({compiled_info.get('detail', '')})")
    print(f"  check.py failures: {len(check_failures)} | warnings: {len(check_warnings)}")
    print(f"  Heuristic flags:   {len(all_flags)}")
    by_code: dict[str, int] = {}
    for f in all_flags:
        by_code[f["code"]] = by_code.get(f["code"], 0) + 1
    for code, cnt in sorted(by_code.items()):
        print(f"    - {code}: {cnt}")
    for f in all_flags:
        loc = f"{f['chapter']}:{f['verse']}" + (f" NOTE#{f['note']}" if f["note"] else "")
        print(f"  [{f['suggested_category']}] {loc} ({f['code']}): {f['detail']}")
    return 0


# --- In-Memory Fix Validation -----------------------------------------------

def _apply_fixes_in_memory(output_text: str, fixes_for_ch: list[dict[str, Any]]) -> str:
    """Substitute proposed verses or NOTEs in memory without touching disk."""
    by_verse: dict[int, str] = {}
    by_note: dict[tuple[int, int], str] = {}
    for fx in fixes_for_ch:
        v = int(fx["verse"])
        if fx.get("note") is None:
            by_verse[v] = fx["proposed_english"].strip()
        else:
            by_note[(v, int(fx["note"]))] = fx["proposed_english"].strip()

    lines_out: list[str] = []
    cur_verse: int | None = None
    note_counter = 0
    for raw in output_text.splitlines():
        stripped = raw.strip()
        m = check.VERSE_RE.match(stripped)
        if m:
            ch_num = int(m.group(1))
            cur_verse = int(m.group(2))
            note_counter = 0
            if cur_verse in by_verse:
                lines_out.append(f"{ch_num}:{cur_verse} {by_verse[cur_verse]}")
            else:
                lines_out.append(raw)
            continue
        if stripped.startswith("NOTE:") and cur_verse is not None:
            note_counter += 1
            if (cur_verse, note_counter) in by_note:
                lines_out.append(f"NOTE: {by_note[(cur_verse, note_counter)]}")
            else:
                lines_out.append(raw)
            continue
        lines_out.append(raw)
    return "\n".join(lines_out) + ("\n" if output_text.endswith("\n") else "")


def cmd_validate_fixes(args: argparse.Namespace) -> int:
    books = kit.load_books()
    book = kit.resolve_book(args.book, books)
    fixes = json.loads(Path(args.fixes).resolve().read_text(encoding="utf-8"))

    by_ch: dict[int, list[dict[str, Any]]] = {}
    for fx in fixes:
        by_ch.setdefault(int(fx["chapter"]), []).append(fx)

    failed = 0
    for ch in sorted(by_ch):
        src_text = kit.source_chapter_path(book, ch).read_text(encoding="utf-8")
        out_text = kit.output_chapter_path(book, ch).read_text(encoding="utf-8")
        patched = _apply_fixes_in_memory(out_text, by_ch[ch])
        reasons = check.check_texts(src_text, patched)
        warns = check.check_warnings(src_text, patched)
        if reasons:
            failed += 1
            for r in reasons:
                print(f"FAIL ch{ch:03d}: {r}", file=sys.stderr)
        else:
            print(f"ok ch{ch:03d} ({len(by_ch[ch])} proposed fix(es) validated)")
        for w in warns:
            print(f"  warn ch{ch:03d}: {w}")

    return 1 if failed else 0


# --- CLI Entrypoint ---------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Read-only Luther 1545 three-way accuracy audit pipeline.")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp_snap = sub.add_parser("snapshot", help="Record SHA-256 baseline snapshot outside the repo.")
    sp_snap.add_argument("--book", required=True)
    sp_snap.add_argument("--range", dest="range_", default=None)
    sp_snap.add_argument("--out", required=True)
    sp_snap.set_defaults(func=cmd_snapshot)

    sp_ver = sub.add_parser("verify-readonly", help="Verify zero workspace files changed since snapshot.")
    sp_ver.add_argument("--snapshot", required=True)
    sp_ver.set_defaults(func=cmd_verify_readonly)

    sp_pm = sub.add_parser("page-map", help="Map book chapters to Archive.org 1545 JPEG scan pages.")
    sp_pm.add_argument("--book", required=True)
    sp_pm.add_argument("--range", dest="range_", default=None)
    sp_pm.add_argument("--json", default=None)
    sp_pm.set_defaults(func=cmd_page_map)

    sp_fetch = sub.add_parser("fetch-scans", help="Download and validate Archive.org 1545 JPEG scans.")
    sp_fetch.add_argument("--pages", required=True, help="e.g. 22-25 or 22,25,49")
    sp_fetch.add_argument("--cache-dir", required=True)
    sp_fetch.add_argument("--source", default=ARCHIVE_PRIMARY, choices=[ARCHIVE_PRIMARY, ARCHIVE_CROSS])
    sp_fetch.add_argument("--width", type=int, default=1800)
    sp_fetch.add_argument("--fetch-ocr", action="store_true")
    sp_fetch.add_argument("--timeout", type=int, default=30)
    sp_fetch.add_argument("--retries", type=int, default=3)
    sp_fetch.set_defaults(func=cmd_fetch_scans)

    sp_pre = sub.add_parser("prescan", help="Run baseline check.py + heuristic ENHG/XML/NOTE prescan.")
    sp_pre.add_argument("--book", required=True)
    sp_pre.add_argument("--range", dest="range_", default=None)
    sp_pre.add_argument("--cache-dir", default=None)
    sp_pre.add_argument("--with-ocr", action="store_true")
    sp_pre.add_argument("--json", default=None)
    sp_pre.set_defaults(func=cmd_prescan)

    sp_val = sub.add_parser("validate-fixes", help="Validate proposed English replacements in memory via check.py.")
    sp_val.add_argument("--book", required=True)
    sp_val.add_argument("--fixes", required=True)
    sp_val.set_defaults(func=cmd_validate_fixes)

    return p


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
