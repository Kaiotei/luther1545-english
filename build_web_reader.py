#!/usr/bin/env python3
"""Build a self-contained static bilingual web reader for 1333covenant.com.

Side-by-side 1545 German (source/) and Modern English (output/) with:
  - Smart instant reference lookup + lazy-cached full-text search
  - Hoverable & clickable Luther marginal study notes (English + 1545 German)
  - Cross-references (XREFs)
  - Direct links to each verse's Hans Lufft 1545 Wittenberg Archive.org scan
  - Zero external CDN dependencies, zero build step (pure HTML/CSS/JS)

Uses only the Python standard library.

Output:
  web_reader/index.html
  web_reader/styles.css
  web_reader/app.js
  web_reader/data/manifest.json
  web_reader/data/books/{folder}.json (76 files)
  web_reader/README.md
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
from pathlib import Path
from typing import Any

import check
import kit_common as kit

ARCHIVE_ITEM = "bibliagermanica10000vari"
ARCHIVE_FIRST_LEAF = 22
ARCHIVE_LAST_LEAF = 1537

# Luther's 1545 Wittenberg folio order (matching bibliagermanica10000vari).
# Apocrypha sits between Malachi (39) and Matthew (40);
# 1-2 Peter & 1-3 John precede Hebrews, James, Jude, Revelation.
LUTHER_1545_BOOK_ORDER = (
    list(range(1, 40))       # OT: Genesis .. Malachi
    + list(range(67, 77))    # Apocrypha: Judith .. Prayer of Manasseh
    + list(range(40, 58))    # Gospels, Acts, Paul: Matthew .. Philemon
    + [60, 61, 62, 63, 64]   # 1 Peter, 2 Peter, 1 John, 2 John, 3 John
    + [58, 59, 65, 66]       # Hebrews, James, Jude, Revelation
)


def clean_xref(raw: str) -> str:
    return re.sub(r"^XREF:\s*", "", raw.strip(), flags=re.IGNORECASE).strip()


def clean_note(raw: str) -> str:
    return re.sub(r"^NOTE:\s*", "", raw.strip(), flags=re.IGNORECASE).strip()


def load_audit_pipeline() -> Any:
    script_path = kit.ROOT / ".agents" / "skills" / "luther1545-accuracy-audit" / "scripts" / "audit_pipeline.py"
    spec = importlib.util.spec_from_file_location("audit_pipeline", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {script_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_all_leaf_maps(books: list[dict[str, Any]]) -> dict[str, dict[int, list[int]]]:
    """Build [min_leaf, max_leaf, verified_flag] for all 76 books / 1,338 chapters.

    Uses exact anchors from print_corrections.json + logs/chunk-001-resources.txt
    via audit_pipeline.build_book_page_map(), then interpolates remaining books
    and chapters by word-count proportion in Luther's 1545 Wittenberg folio order.
    """
    ap = load_audit_pipeline()
    by_num = {b["number"]: b for b in books}

    # Build linear chapter sequence in Luther's 1545 folio order with cumulative word weights.
    seq: list[dict[str, Any]] = []
    cum_words = 0
    for num in LUTHER_1545_BOOK_ORDER:
        b = by_num[num]
        pmap = ap.build_book_page_map(b)
        for ch in b["chapter_numbers"]:
            src_path = kit.source_chapter_path(b, ch)
            w = max(40, len(src_path.read_text(encoding="utf-8").split()))
            entry = pmap[ch]
            is_verified = 1 if entry["source"] == "anchored" else 0
            has_mapped = entry["min_page"] is not None and entry["max_page"] is not None
            start_w = cum_words
            end_w = cum_words + w
            cum_words = end_w
            seq.append({
                "folder": b["folder"],
                "chapter": ch,
                "start_w": start_w,
                "end_w": end_w,
                "mid_w": (start_w + end_w) / 2.0,
                "min_leaf": entry["min_page"] if has_mapped else None,
                "max_leaf": entry["max_page"] if has_mapped else None,
                "verified": is_verified,
            })

    # Collect strictly monotone anchor points (use verified chapters first, fall back to mapped book bounds).
    raw_anchors: list[tuple[float, float]] = [(0.0, float(ARCHIVE_FIRST_LEAF))]
    for item in seq:
        if item["verified"] and item["min_leaf"] is not None:
            raw_anchors.append((item["mid_w"], (item["min_leaf"] + item["max_leaf"]) / 2.0))
    raw_anchors.append((float(cum_words), float(ARCHIVE_LAST_LEAF)))

    # Keep anchors monotone so interpolated leaf numbers never jump backwards across unverified gaps.
    anchors: list[tuple[float, float]] = [raw_anchors[0]]
    for w, leaf in raw_anchors[1:]:
        if leaf >= anchors[-1][1]:
            anchors.append((w, leaf))

    def interp_leaf(w: float) -> int:
        for i in range(1, len(anchors)):
            w1, l1 = anchors[i]
            if w <= w1:
                w0, l0 = anchors[i - 1]
                if w1 == w0:
                    return int(round(l1))
                frac = (w - w0) / (w1 - w0)
                return max(1, int(round(l0 + frac * (l1 - l0))))
        return ARCHIVE_LAST_LEAF

    result: dict[str, dict[int, list[int]]] = {}
    for item in seq:
        folder = item["folder"]
        ch = item["chapter"]
        if item["verified"] and item["min_leaf"] is not None:
            span = [int(item["min_leaf"]), int(item["max_leaf"]), 1]
        elif item["min_leaf"] is not None and item["max_leaf"] is not None:
            span = [int(item["min_leaf"]), int(item["max_leaf"]), 0]
        else:
            lo = interp_leaf(item["start_w"])
            hi = max(lo, interp_leaf(item["end_w"]))
            span = [lo, hi, 0]
        result.setdefault(folder, {})[ch] = span

    return result


INDEX_HTML = """<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Luther 1545 (Letzte Hand) — Bilingual Reader | 1333 Covenant</title>
  <meta name="description" content="Interactive side-by-side 1545 German and modern English reader for Martin Luther's Biblia Deudsch (Letzte Hand), with hoverable Luther marginal notes and direct Archive.org Hans Lufft 1545 scan links." />
  <link rel="stylesheet" href="styles.css" />
</head>
<body>
  <header class="topbar">
    <div class="brand-group">
      <a class="brand-title" href="#/01_Genesis/1" title="Luther 1545 Bilingual Reader">
        <span class="brand-mark">1545</span>
        <span>Luther <em>Letzte Hand</em></span>
      </a>
      <a class="brand-sub" href="https://1333covenant.com" target="_blank" rel="noopener">1333 Covenant</a>
    </div>

    <div class="search-wrap">
      <input id="searchInput" type="search" placeholder="Jump (Rom 3:28) or search EN / 1545 DE / notes…" aria-label="Reference lookup or full-text search" autocomplete="off" />
      <button id="searchBtn" type="button" class="btn-primary" title="Go to reference or search">Go</button>
    </div>

    <div class="toolbar-actions">
      <button id="themeBtn" type="button" class="btn-ghost" title="Cycle theme (Light / Sepia / Dark)">Sepia</button>
      <button id="aboutBtn" type="button" class="btn-ghost" title="About &amp; Disclaimer">About</button>
    </div>
  </header>

  <nav class="controlbar" aria-label="Chapter navigation">
    <div class="nav-selectors">
      <button id="prevChBtn" type="button" class="btn-icon" title="Previous chapter" aria-label="Previous chapter">‹</button>
      <select id="bookSelect" aria-label="Select book"></select>
      <select id="chapterSelect" aria-label="Select chapter"></select>
      <button id="nextChBtn" type="button" class="btn-icon" title="Next chapter" aria-label="Next chapter">›</button>
    </div>

    <div class="mode-group" role="group" aria-label="Reading mode">
      <button type="button" class="mode-btn active" data-mode="bilingual">Bilingual</button>
      <button type="button" class="mode-btn" data-mode="en">English</button>
      <button type="button" class="mode-btn" data-mode="de">1545 German</button>
      <label class="inline-notes-toggle" title="Expand all Luther notes inline">
        <input id="notesToggle" type="checkbox" />
        <span>Notes Inline</span>
      </label>
    </div>

    <div class="scan-chapter-wrap">
      <a id="chapterScanLink" class="btn-scan" href="https://archive.org/details/bibliagermanica10000vari" target="_blank" rel="noopener">1545 Scan</a>
    </div>
  </nav>

  <main class="container">
    <section id="searchResultsPanel" class="search-panel hidden" aria-live="polite">
      <div class="search-panel-header">
        <div>
          <strong id="searchResultsTitle">Search Results</strong>
          <span id="searchProgress" class="search-progress"></span>
        </div>
        <div class="search-filters">
          <select id="searchScope" aria-label="Search testament filter">
            <option value="all">All 76 Books</option>
            <option value="Old Testament">Old Testament</option>
            <option value="Apocrypha">Apocrypha</option>
            <option value="New Testament">New Testament</option>
          </select>
          <button id="closeSearchBtn" type="button" class="btn-ghost">Close</button>
        </div>
      </div>
      <div id="searchProgressBar" class="progress-bar hidden"><div class="progress-fill"></div></div>
      <ul id="searchResultsList" class="search-results-list"></ul>
    </section>

    <article id="readerArticle" class="reader-article">
      <header class="chapter-header">
        <div>
          <div id="chapterKicker" class="chapter-kicker">Loading…</div>
          <h1 id="chapterHeading" class="chapter-heading">Luther 1545</h1>
          <div id="chapterGermanSub" class="chapter-german-sub"></div>
        </div>
        <div id="chapterMetaBadge" class="chapter-meta-badge"></div>
      </header>

      <div id="colHeaders" class="col-headers">
        <div>1545 German (<em>Biblia Deudsch</em>)</div>
        <div>Modern English (Direct Translation)</div>
      </div>

      <div id="versesContainer" class="verses-container">
        <p class="loading-msg">Loading text…</p>
      </div>

      <footer class="chapter-footer-nav">
        <button id="prevChBtnBottom" type="button" class="btn-ghost">‹ Previous Chapter</button>
        <a id="chapterScanLinkBottom" class="btn-scan-subtle" href="https://archive.org/details/bibliagermanica10000vari" target="_blank" rel="noopener">Open 1545 Wittenberg Scan</a>
        <button id="nextChBtnBottom" type="button" class="btn-ghost">Next Chapter ›</button>
      </footer>
    </article>
  </main>

  <footer class="site-footer">
    <p>
      Published with <a href="https://1333covenant.com" target="_blank" rel="noopener"><strong>1333 Covenant</strong></a>
      · <a href="https://github.com/Kaiotei/luther1545-english" target="_blank" rel="noopener">GitHub Repository</a>
      · MIT License (1545 German source: Public Domain)
    </p>
    <p class="footer-disclaimer">
      Ongoing project inviting independent audits by English and German speakers, leaders, and organizations. <em>Soli Deo gloria.</em>
    </p>
  </footer>

  <!-- Hoverable Tooltip for Luther Notes & XREFs -->
  <div id="noteTooltip" class="note-tooltip hidden" role="tooltip"></div>

  <!-- About Modal -->
  <div id="aboutModal" class="modal-backdrop hidden" role="dialog" aria-modal="true" aria-labelledby="aboutTitle">
    <div class="modal-card">
      <div class="modal-head">
        <h2 id="aboutTitle">About This Edition</h2>
        <button id="closeAboutBtn" type="button" class="btn-icon" aria-label="Close">×</button>
      </div>
      <div class="modal-body">
        <p><strong>Martin Luther’s 1545 Bible (<em>Letzte Hand</em>)</strong> — direct modern-English translation paired verse-by-verse with the printed 1545 Early New High German source, all 76 books (39 OT, 10 Apocrypha, 27 NT), 3,671 translated Luther marginal study notes, and 2,335 cross-references.</p>
        <p><strong>Core Rule:</strong> No English Bible is a source, check, model, or target. Luther’s printed 1545 German decides each line.</p>
        <p><strong>Hans Lufft 1545 Scan Links:</strong> Every chapter and verse links directly to Archive.org’s digitized 1545 Wittenberg Bible (<code>bibliagermanica10000vari</code>). Leaves marked <em>Verified</em> are anchored directly from 1545 print audit citations; leaves marked <em>Estimated</em> are interpolated proportionally by word count in Luther’s 1545 folio order.</p>
        <p class="modal-disclaimer">“This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future.”</p>
        <p class="modal-motto">Soli Deo gloria.</p>
        <p class="modal-links">
          <a href="https://1333covenant.com" target="_blank" rel="noopener">1333 Covenant</a> ·
          <a href="https://github.com/Kaiotei/luther1545-english" target="_blank" rel="noopener">GitHub Source &amp; Downloads</a>
        </p>
      </div>
    </div>
  </div>

  <script src="app.js"></script>
</body>
</html>
"""

STYLES_CSS = """/* Luther 1545 Bilingual Web Reader — 1333 Covenant */
:root {
  --bg: #FAF8F3;
  --surface: #FFFFFF;
  --surface-alt: #F3EEE3;
  --ink: #1E242B;
  --muted: #5C6470;
  --border: #DDD4C0;
  --crimson: #7A1F2B;
  --crimson-soft: rgba(122, 31, 43, 0.09);
  --gold: #9C7424;
  --gold-soft: rgba(156, 116, 36, 0.12);
  --highlight: #FFF0BE;
  --shadow: 0 10px 30px rgba(30, 36, 43, 0.12);
  --font-serif: Georgia, "Palatino Linotype", "Book Antiqua", Palatino, serif;
  --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

[data-theme="sepia"] {
  --bg: #F2E8D5;
  --surface: #F7EFE0;
  --surface-alt: #EAE0CA;
  --ink: #2E2418;
  --muted: #6A5942;
  --border: #D2C3A5;
  --crimson: #6E1C26;
  --highlight: #EAD28D;
}

[data-theme="dark"] {
  --bg: #15171A;
  --surface: #1D2024;
  --surface-alt: #25292E;
  --ink: #E8E3DA;
  --muted: #9AA0A8;
  --border: #343940;
  --crimson: #E07A86;
  --crimson-soft: rgba(224, 122, 134, 0.14);
  --gold: #D3A84E;
  --gold-soft: rgba(211, 168, 78, 0.14);
  --highlight: rgba(211, 168, 78, 0.25);
  --shadow: 0 12px 34px rgba(0, 0, 0, 0.48);
}

* { box-sizing: border-box; }

html, body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  line-height: 1.45;
}

a { color: var(--crimson); }

.hidden { display: none !important; }

/* Top Header */
.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 14px;
  padding: 10px 18px;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}

.brand-group {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.brand-title {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  text-decoration: none;
  color: var(--ink);
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: 1.05rem;
}

.brand-mark {
  background: var(--crimson);
  color: #fff;
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  padding: 2px 6px;
  border-radius: 3px;
}

[data-theme="dark"] .brand-mark { color: #15171A; }

.brand-sub {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--gold);
  text-decoration: none;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.search-wrap {
  flex: 1 1 280px;
  display: flex;
  max-width: 520px;
  gap: 6px;
}

.search-wrap input {
  flex: 1;
  min-width: 140px;
  padding: 7px 11px;
  border: 1px solid var(--border);
  border-radius: 5px;
  background: var(--bg);
  color: var(--ink);
  font-size: 0.9rem;
}

.search-wrap input:focus {
  outline: 2px solid var(--crimson);
  outline-offset: -1px;
}

.toolbar-actions {
  display: flex;
  gap: 6px;
  margin-left: auto;
}

/* Control Bar */
.controlbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 14px;
  padding: 8px 18px;
  background: var(--surface-alt);
  border-bottom: 1px solid var(--border);
}

.nav-selectors {
  display: flex;
  align-items: center;
  gap: 6px;
}

.nav-selectors select {
  padding: 5px 8px;
  border: 1px solid var(--border);
  border-radius: 4px;
  background: var(--surface);
  color: var(--ink);
  font-size: 0.88rem;
  font-weight: 600;
}

.mode-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
}

.mode-btn {
  padding: 5px 10px;
  font-size: 0.8rem;
  font-weight: 600;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  border-radius: 4px;
  cursor: pointer;
}

.mode-btn.active {
  background: var(--crimson);
  border-color: var(--crimson);
  color: #fff;
}

[data-theme="dark"] .mode-btn.active { color: #15171A; }

.inline-notes-toggle {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-left: 8px;
  font-size: 0.8rem;
  color: var(--ink);
  cursor: pointer;
  user-select: none;
}

.scan-chapter-wrap { margin-left: auto; }

/* Buttons */
button { font-family: var(--font-sans); cursor: pointer; }

.btn-primary {
  padding: 7px 14px;
  background: var(--crimson);
  color: #fff;
  border: 0;
  border-radius: 5px;
  font-weight: 600;
  font-size: 0.86rem;
}

[data-theme="dark"] .btn-primary { color: #15171A; }

.btn-ghost {
  padding: 6px 10px;
  background: transparent;
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 5px;
  font-size: 0.82rem;
  font-weight: 600;
}

.btn-ghost:hover { background: var(--crimson-soft); border-color: var(--crimson); }

.btn-icon {
  width: 30px;
  height: 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 4px;
  font-size: 1.15rem;
  line-height: 1;
}

.btn-icon:disabled { opacity: 0.4; cursor: not-allowed; }

.btn-scan {
  display: inline-block;
  padding: 5px 10px;
  border: 1px solid var(--gold);
  background: var(--gold-soft);
  color: var(--ink);
  text-decoration: none;
  border-radius: 4px;
  font-size: 0.78rem;
  font-weight: 600;
}

.btn-scan:hover { background: var(--gold); color: #fff; }

.btn-scan-subtle {
  font-size: 0.82rem;
  color: var(--gold);
  text-decoration: none;
  font-weight: 600;
}

/* Main Container */
.container {
  max-width: 1180px;
  margin: 0 auto;
  padding: 20px 18px 40px;
}

/* Search Panel */
.search-panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 14px 16px;
  margin-bottom: 18px;
  box-shadow: var(--shadow);
}

.search-panel-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.search-progress {
  margin-left: 8px;
  font-size: 0.82rem;
  color: var(--muted);
}

.search-filters {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search-filters select {
  padding: 5px 8px;
  border: 1px solid var(--border);
  border-radius: 4px;
  background: var(--bg);
  color: var(--ink);
  font-size: 0.82rem;
}

.progress-bar {
  height: 4px;
  background: var(--surface-alt);
  border-radius: 2px;
  overflow: hidden;
  margin-bottom: 10px;
}

.progress-fill {
  height: 100%;
  width: 0;
  background: var(--crimson);
  transition: width 0.15s ease;
}

.search-results-list {
  list-style: none;
  padding: 0;
  margin: 0;
  max-height: 360px;
  overflow-y: auto;
}

.search-results-list li {
  border-top: 1px solid var(--border);
  padding: 8px 4px;
}

.search-results-list li:first-child { border-top: 0; }

.sr-link {
  display: block;
  text-decoration: none;
  color: inherit;
}

.sr-link:hover { background: var(--crimson-soft); }

.sr-ref {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--crimson);
  margin-right: 8px;
}

.sr-badge {
  font-size: 0.68rem;
  text-transform: uppercase;
  padding: 1px 5px;
  border-radius: 3px;
  background: var(--surface-alt);
  color: var(--muted);
  font-weight: 600;
}

.sr-text {
  display: block;
  font-family: var(--font-serif);
  font-size: 0.92rem;
  margin-top: 2px;
}

.sr-text mark {
  background: var(--highlight);
  color: inherit;
  padding: 0 2px;
  border-radius: 2px;
}

/* Reader Card */
.reader-article {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 24px 26px;
}

.chapter-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 10px;
  padding-bottom: 14px;
  border-bottom: 2px solid var(--gold);
  margin-bottom: 14px;
}

.chapter-kicker {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--crimson);
}

.chapter-heading {
  font-family: var(--font-serif);
  font-size: 1.9rem;
  margin: 2px 0;
  line-height: 1.15;
}

.chapter-german-sub {
  font-family: var(--font-serif);
  font-style: italic;
  font-size: 0.95rem;
  color: var(--muted);
}

.chapter-meta-badge {
  font-size: 0.78rem;
  color: var(--muted);
  text-align: right;
}

.badge-verified {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 3px;
  background: rgba(31, 110, 67, 0.12);
  color: #1F6E43;
  font-weight: 700;
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

[data-theme="dark"] .badge-verified { color: #67D196; background: rgba(103, 209, 150, 0.15); }

.badge-estimated {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 3px;
  background: var(--gold-soft);
  color: var(--gold);
  font-weight: 700;
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.col-headers {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--muted);
  padding: 6px 8px 8px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 4px;
}

body.mode-en .col-headers,
body.mode-de .col-headers { display: none; }

/* Verse Rows */
.verse-row {
  padding: 9px 8px;
  border-bottom: 1px solid color-mix(in srgb, var(--border) 55%, transparent);
  border-radius: 4px;
  transition: background-color 0.2s ease;
}

.verse-row:hover { background: var(--surface-alt); }
.verse-row.targeted { background: var(--highlight); }

.verse-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  align-items: start;
}

body.mode-en .verse-grid,
body.mode-de .verse-grid {
  grid-template-columns: 1fr;
}

body.mode-en .col-de { display: none; }
body.mode-de .col-en { display: none; }

.col-de, .col-en {
  font-family: var(--font-serif);
  font-size: 1.02rem;
  line-height: 1.62;
}

.col-de { color: color-mix(in srgb, var(--ink) 88%, var(--muted)); }

.vnum {
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--crimson);
  vertical-align: super;
  margin-right: 5px;
  line-height: 0;
}

.verse-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 5px;
}

.pill {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 7px;
  border-radius: 999px;
  font-family: var(--font-sans);
  font-size: 0.68rem;
  font-weight: 700;
  text-decoration: none;
  border: 1px solid transparent;
  cursor: pointer;
}

.pill-note {
  background: var(--crimson-soft);
  color: var(--crimson);
  border-color: color-mix(in srgb, var(--crimson) 30%, transparent);
}

.pill-xref {
  background: var(--gold-soft);
  color: var(--gold);
  border-color: color-mix(in srgb, var(--gold) 30%, transparent);
}

.pill-scan {
  background: transparent;
  color: var(--muted);
  border-color: var(--border);
  margin-left: auto;
}

.pill-scan:hover { color: var(--crimson); border-color: var(--crimson); }

.inline-notes-box {
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--surface-alt);
  border-left: 3px solid var(--crimson);
  border-radius: 0 4px 4px 0;
  font-size: 0.87rem;
  line-height: 1.48;
}

.inline-note-item + .inline-note-item {
  margin-top: 7px;
  padding-top: 7px;
  border-top: 1px solid var(--border);
}

.inline-note-label {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--crimson);
  margin-right: 6px;
}

.inline-note-de {
  display: block;
  margin-top: 3px;
  font-style: italic;
  color: var(--muted);
  font-size: 0.83rem;
}

.inline-xref-item {
  margin-top: 6px;
  color: var(--muted);
  font-style: italic;
  font-size: 0.82rem;
}

.inline-xref-item strong {
  font-style: normal;
  color: var(--gold);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-right: 5px;
}

.chapter-footer-nav {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.loading-msg {
  text-align: center;
  color: var(--muted);
  padding: 40px 0;
  font-style: italic;
}

/* Floating Tooltip */
.note-tooltip {
  position: fixed;
  z-index: 60;
  max-width: 380px;
  padding: 10px 13px;
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--crimson);
  border-radius: 6px;
  box-shadow: var(--shadow);
  font-size: 0.85rem;
  line-height: 1.45;
  pointer-events: none;
}

.note-tooltip .tt-title {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--crimson);
  margin-bottom: 4px;
}

.note-tooltip .tt-de {
  margin-top: 5px;
  padding-top: 5px;
  border-top: 1px solid var(--border);
  font-style: italic;
  color: var(--muted);
  font-size: 0.8rem;
}

/* Modal */
.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 80;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}

.modal-card {
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 8px;
  max-width: 560px;
  width: 100%;
  box-shadow: var(--shadow);
}

.modal-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 18px;
  border-bottom: 1px solid var(--border);
}

.modal-head h2 {
  font-family: var(--font-serif);
  font-size: 1.25rem;
  margin: 0;
}

.modal-body { padding: 16px 18px; font-size: 0.92rem; line-height: 1.55; }
.modal-disclaimer { font-style: italic; color: var(--muted); border-left: 3px solid var(--gold); padding-left: 10px; }
.modal-motto { font-family: var(--font-serif); font-weight: 700; font-style: italic; color: var(--crimson); text-align: center; }
.modal-links { text-align: center; font-weight: 600; }

/* Footer */
.site-footer {
  text-align: center;
  font-size: 0.8rem;
  color: var(--muted);
  padding: 18px 16px 32px;
  border-top: 1px solid var(--border);
}

.footer-disclaimer { font-size: 0.76rem; margin-top: 4px; }

/* Responsive */
@media (max-width: 780px) {
  .reader-article { padding: 16px 14px; }
  .col-headers { display: none; }
  .verse-grid { grid-template-columns: 1fr; gap: 6px; }
  .col-de { font-size: 0.94rem; }
  .scan-chapter-wrap { margin-left: 0; }
}
"""

APP_JS = r"""(function () {
  "use strict";

  const ARCHIVE_BASE = "https://archive.org/details/bibliagermanica10000vari/page/n";
  const ARCHIVE_IMG = "https://archive.org/download/bibliagermanica10000vari/page/n";
  const THEMES = ["light", "sepia", "dark"];
  const BOOK_ALIASES = {
    gen: "01_Genesis", gn: "01_Genesis", ge: "01_Genesis", "1mo": "01_Genesis", "1mose": "01_Genesis",
    ex: "02_Exodus", exo: "02_Exodus", exod: "02_Exodus", "2mo": "02_Exodus", "2mose": "02_Exodus",
    lev: "03_Leviticus", lv: "03_Leviticus", "3mo": "03_Leviticus", "3mose": "03_Leviticus",
    num: "04_Numbers", nu: "04_Numbers", nm: "04_Numbers", "4mo": "04_Numbers", "4mose": "04_Numbers",
    deut: "05_Deuteronomy", deu: "05_Deuteronomy", dt: "05_Deuteronomy", "5mo": "05_Deuteronomy", "5mose": "05_Deuteronomy",
    josh: "06_Joshua", jos: "06_Joshua",
    judg: "07_Judges", jdg: "07_Judges",
    ruth: "08_Ruth", ru: "08_Ruth",
    "1sam": "09_1_Samuel", "1sa": "09_1_Samuel", "2sam": "10_2_Samuel", "2sa": "10_2_Samuel",
    "1kgs": "11_1_Kings", "1ki": "11_1_Kings", "1kg": "11_1_Kings", "2kgs": "12_2_Kings", "2ki": "12_2_Kings", "2kg": "12_2_Kings",
    "1chr": "13_1_Chronicles", "1ch": "13_1_Chronicles", "2chr": "14_2_Chronicles", "2ch": "14_2_Chronicles",
    ezra: "15_Ezra", ezr: "15_Ezra", neh: "16_Nehemiah", est: "17_Esther", esth: "17_Esther",
    job: "18_Job", hiob: "18_Job", ps: "19_Psalms", psa: "19_Psalms", psalm: "19_Psalms", psalms: "19_Psalms",
    prov: "20_Proverbs", pro: "20_Proverbs", pr: "20_Proverbs",
    eccl: "21_Ecclesiastes", ecc: "21_Ecclesiastes", qoh: "21_Ecclesiastes",
    song: "22_Song_of_Songs", sos: "22_Song_of_Songs", sng: "22_Song_of_Songs",
    isa: "23_Isaiah", is: "23_Isaiah", jer: "24_Jeremiah", lam: "25_Lamentations",
    ezek: "26_Ezekiel", eze: "26_Ezekiel", ezk: "26_Ezekiel", dan: "27_Daniel", da: "27_Daniel",
    hos: "28_Hosea", joel: "29_Joel", jol: "29_Joel", amos: "30_Amos", amo: "30_Amos",
    obad: "31_Obadiah", oba: "31_Obadiah", jonah: "32_Jonah", jon: "32_Jonah",
    mic: "33_Micah", nah: "34_Nahum", nam: "34_Nahum", hab: "35_Habakkuk",
    zeph: "36_Zephaniah", zep: "36_Zephaniah", hag: "37_Haggai", zech: "38_Zechariah", zec: "38_Zechariah", mal: "39_Malachi",
    matt: "40_Matthew", mat: "40_Matthew", mt: "40_Matthew",
    mark: "41_Mark", mrk: "41_Mark", mk: "41_Mark",
    luke: "42_Luke", luk: "42_Luke", lk: "42_Luke",
    john: "43_John", jhn: "43_John", jn: "43_John", joh: "43_John",
    acts: "44_Acts", act: "44_Acts", rom: "45_Romans", rm: "45_Romans", ro: "45_Romans",
    "1cor": "46_1_Corinthians", "1co": "46_1_Corinthians", "2cor": "47_2_Corinthians", "2co": "47_2_Corinthians",
    gal: "48_Galatians", eph: "49_Ephesians", phil: "50_Philippians", php: "50_Philippians",
    col: "51_Colossians",
    "1thess": "52_1_Thessalonians", "1th": "52_1_Thessalonians", "2thess": "53_2_Thessalonians", "2th": "53_2_Thessalonians",
    "1tim": "54_1_Timothy", "1ti": "54_1_Timothy", "2tim": "55_2_Timothy", "2ti": "55_2_Timothy",
    titus: "56_Titus", tit: "56_Titus", phlm: "57_Philemon", phm: "57_Philemon",
    heb: "58_Hebrews", ebre: "58_Hebrews", jas: "59_James", jam: "59_James",
    "1pet": "60_1_Peter", "1pe": "60_1_Peter", "2pet": "61_2_Peter", "2pe": "61_2_Peter",
    "1john": "62_1_John", "1jn": "62_1_John", "2john": "63_2_John", "2jn": "63_2_John", "3john": "64_3_John", "3jn": "64_3_John",
    jude: "65_Jude", jud: "65_Jude", rev: "66_Revelation", apoc: "66_Revelation",
    jdt: "67_Judith", judith: "67_Judith", wis: "68_Wisdom", tob: "69_Tobit",
    sir: "70_Sirach", bar: "71_Baruch",
    "1macc": "72_1_Maccabees", "1ma": "72_1_Maccabees", "2macc": "73_2_Maccabees", "2ma": "73_2_Maccabees",
    adddan: "74_Additions_to_Daniel", addesth: "75_Additions_to_Esther", prman: "76_Prayer_of_Manasseh",
  };

  const state = {
    manifest: null,
    booksByFolder: {},
    bookCache: new Map(),
    orderedFolders: [],
    currentFolder: "01_Genesis",
    currentChapter: 1,
    targetVerse: null,
    mode: "bilingual",
    notesInline: false,
    searchToken: 0,
  };

  const el = (id) => document.getElementById(id);

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function normKey(s) {
    return String(s || "").toLowerCase().replace(/ä/g, "a").replace(/ö/g, "o").replace(/ü/g, "u").replace(/ß/g, "ss").replace(/[^a-z0-9]/g, "");
  }

  function applyTheme(theme) {
    const idx = THEMES.indexOf(theme);
    const chosen = idx >= 0 ? theme : "light";
    document.documentElement.setAttribute("data-theme", chosen);
    try { localStorage.setItem("l1545_theme", chosen); } catch (_) {}
    const next = THEMES[(THEMES.indexOf(chosen) + 1) % THEMES.length];
    el("themeBtn").textContent = next.charAt(0).toUpperCase() + next.slice(1);
  }

  function setMode(mode) {
    state.mode = mode;
    document.body.classList.remove("mode-bilingual", "mode-en", "mode-de");
    document.body.classList.add("mode-" + mode);
    document.querySelectorAll(".mode-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.mode === mode);
    });
    try { localStorage.setItem("l1545_mode", mode); } catch (_) {}
  }

  async function loadBook(folder) {
    if (state.bookCache.has(folder)) return state.bookCache.get(folder);
    const res = await fetch(`data/books/${encodeURIComponent(folder)}.json`);
    if (!res.ok) throw new Error(`Failed to load ${folder}`);
    const data = await res.json();
    state.bookCache.set(folder, data);
    return data;
  }

  function populateBookSelect() {
    const sel = el("bookSelect");
    sel.innerHTML = "";
    const order = ["Old Testament", "Apocrypha", "New Testament"];
    for (const sec of order) {
      const grp = document.createElement("optgroup");
      grp.label = sec;
      state.manifest.books.filter((b) => b.section === sec).forEach((b) => {
        const opt = document.createElement("option");
        opt.value = b.folder;
        opt.textContent = b.english;
        grp.appendChild(opt);
      });
      sel.appendChild(grp);
    }
  }

  function populateChapterSelect(meta, activeCh) {
    const sel = el("chapterSelect");
    sel.innerHTML = "";
    for (const c of meta.chapter_numbers) {
      const opt = document.createElement("option");
      opt.value = String(c);
      opt.textContent = `Ch. ${c}`;
      if (c === activeCh) opt.selected = true;
      sel.appendChild(opt);
    }
  }

  function parseRef(query) {
    const q = query.trim();
    const m = q.match(/^([1-3]?\s*[A-Za-zÄÖÜäöüß]+(?:\s+of\s+[A-Za-z]+)?)\s+(\d+)(?:[:.](\d+))?$/i);
    if (!m) return null;
    const rawBook = normKey(m[1]);
    const chapter = parseInt(m[2], 10);
    const verse = m[3] ? parseInt(m[3], 10) : null;

    let folder = BOOK_ALIASES[rawBook];
    if (!folder) {
      const found = state.manifest.books.find((b) => {
        return normKey(b.english) === rawBook || normKey(b.german) === rawBook || normKey(b.short) === rawBook || normKey(b.english).startsWith(rawBook);
      });
      if (found) folder = found.folder;
    }
    if (!folder) return null;
    const meta = state.booksByFolder[folder];
    if (!meta || !meta.chapter_numbers.includes(chapter)) return null;
    return { folder, chapter, verse };
  }

  function scanUrl(leaf) {
    return `${ARCHIVE_BASE}${leaf}/mode/2up`;
  }

  function scanImgUrl(leaf) {
    return `${ARCHIVE_IMG}${leaf}_w1800.jpg`;
  }

  function showTooltip(target, title, enHtml, deText) {
    const tt = el("noteTooltip");
    tt.innerHTML = `<div class="tt-title">${escapeHtml(title)}</div><div>${enHtml}</div>` +
      (deText ? `<div class="tt-de">${escapeHtml(deText)}</div>` : "");
    tt.classList.remove("hidden");
    const rect = target.getBoundingClientRect();
    const tw = tt.offsetWidth;
    const th = tt.offsetHeight;
    let left = Math.min(window.innerWidth - tw - 12, Math.max(12, rect.left));
    let top = rect.bottom + 8;
    if (top + th > window.innerHeight - 12) top = Math.max(12, rect.top - th - 8);
    tt.style.left = `${left}px`;
    tt.style.top = `${top}px`;
  }

  function hideTooltip() {
    el("noteTooltip").classList.add("hidden");
  }

  function buildNotesBoxHtml(v) {
    const parts = [];
    if (v.n && v.n.length) {
      v.n.forEach((pair, idx) => {
        const label = v.n.length > 1 ? `Note ${idx + 1}` : "Luther Note";
        parts.push(
          `<div class="inline-note-item"><span class="inline-note-label">${label}</span>${escapeHtml(pair[0])}` +
          (pair[1] ? `<span class="inline-note-de">1545 DE: ${escapeHtml(pair[1])}</span>` : "") +
          `</div>`
        );
      });
    }
    if (v.x && v.x.length) {
      parts.push(`<div class="inline-xref-item"><strong>Cross-ref</strong>${escapeHtml(v.x.join("; "))}</div>`);
    }
    return parts.length ? `<div class="inline-notes-box">${parts.join("")}</div>` : "";
  }

  function renderChapter(bookData, chapter, targetVerse) {
    const meta = state.booksByFolder[bookData.folder];
    const chObj = bookData.chapters[String(chapter)];
    if (!chObj) return;

    state.currentFolder = bookData.folder;
    state.currentChapter = chapter;
    state.targetVerse = targetVerse || null;

    el("bookSelect").value = bookData.folder;
    populateChapterSelect(meta, chapter);

    const [loLeaf, hiLeaf, verified] = chObj.leaf;
    const leafText = loLeaf === hiLeaf ? `n${loLeaf}` : `n${loLeaf}–n${hiLeaf}`;
    const scanHref = scanUrl(loLeaf);
    el("chapterScanLink").href = scanHref;
    el("chapterScanLink").textContent = `1545 Scan · p. ${leafText}`;
    el("chapterScanLinkBottom").href = scanHref;
    el("chapterScanLinkBottom").textContent = `Open 1545 Wittenberg Scan (${leafText})`;

    el("chapterKicker").textContent = meta.section;
    el("chapterHeading").textContent = `${meta.english} ${chapter}`;
    el("chapterGermanSub").textContent = `${meta.german} · ${chObj.verses.length} verses`;
    el("chapterMetaBadge").innerHTML = verified
      ? `<span class="badge-verified" title="Page numbers anchored from 1545 print audit citations">Verified Scan Leaf</span><div>${leafText}</div>`
      : `<span class="badge-estimated" title="Estimated proportionally in Luther's 1545 folio order">Estimated Scan Leaf</span><div>${leafText}</div>`;

    document.title = `${meta.english} ${chapter} — Luther 1545 Bilingual Reader`;

    const container = el("versesContainer");
    container.innerHTML = "";
    const vCount = chObj.verses.length;

    chObj.verses.forEach((v, idx) => {
      const estLeaf = vCount > 1 ? loLeaf + Math.round((idx / (vCount - 1)) * (hiLeaf - loLeaf)) : loLeaf;
      const row = document.createElement("div");
      row.className = "verse-row" + (targetVerse === v.v ? " targeted" : "");
      row.id = `v-${v.v}`;

      const grid = document.createElement("div");
      grid.className = "verse-grid";
      grid.innerHTML =
        `<div class="col-de"><span class="vnum">${v.v}</span>${escapeHtml(v.de)}</div>` +
        `<div class="col-en"><span class="vnum">${v.v}</span>${escapeHtml(v.en)}</div>`;
      row.appendChild(grid);

      const tools = document.createElement("div");
      tools.className = "verse-tools";

      let notesBox = null;
      const hasNotesOrXrefs = (v.n && v.n.length) || (v.x && v.x.length);
      if (hasNotesOrXrefs) {
        notesBox = document.createElement("div");
        notesBox.innerHTML = buildNotesBoxHtml(v);
        if (!state.notesInline) notesBox.classList.add("hidden");
      }

      if (v.n && v.n.length) {
        const pill = document.createElement("button");
        pill.type = "button";
        pill.className = "pill pill-note";
        pill.textContent = v.n.length === 1 ? "Note" : `${v.n.length} Notes`;
        pill.addEventListener("mouseenter", () => {
          const enHtml = v.n.map((p) => `<div>${escapeHtml(p[0])}</div>`).join("");
          const deText = v.n.map((p) => p[1]).filter(Boolean).join(" / ");
          showTooltip(pill, `Luther Note · ${meta.english} ${chapter}:${v.v}`, enHtml, deText);
        });
        pill.addEventListener("mouseleave", hideTooltip);
        pill.addEventListener("click", () => notesBox.classList.toggle("hidden"));
        tools.appendChild(pill);
      }

      if (v.x && v.x.length) {
        const xpill = document.createElement("button");
        xpill.type = "button";
        xpill.className = "pill pill-xref";
        xpill.textContent = "Xref";
        xpill.addEventListener("mouseenter", () => {
          showTooltip(xpill, `Cross-reference · ${meta.english} ${chapter}:${v.v}`, escapeHtml(v.x.join("; ")), "");
        });
        xpill.addEventListener("mouseleave", hideTooltip);
        xpill.addEventListener("click", () => notesBox.classList.toggle("hidden"));
        tools.appendChild(xpill);
      }

      const scanA = document.createElement("a");
      scanA.className = "pill pill-scan";
      scanA.href = scanUrl(estLeaf);
      scanA.target = "_blank";
      scanA.rel = "noopener";
      scanA.textContent = `1545 n${estLeaf} ↗`;
      scanA.title = `Open 1545 Hans Lufft scan (${verified ? "verified" : "estimated"} leaf n${estLeaf}) — full JPEG: ${scanImgUrl(estLeaf)}`;
      tools.appendChild(scanA);

      row.appendChild(tools);
      if (notesBox) row.appendChild(notesBox);
      container.appendChild(row);
    });

    updatePrevNextState();

    if (targetVerse) {
      const targetEl = el(`v-${targetVerse}`);
      if (targetEl) requestAnimationFrame(() => targetEl.scrollIntoView({ behavior: "smooth", block: "center" }));
    } else {
      window.scrollTo({ top: 0, behavior: "instant" });
    }
  }

  function adjacentChapter(delta) {
    const meta = state.booksByFolder[state.currentFolder];
    const idx = meta.chapter_numbers.indexOf(state.currentChapter);
    if (idx + delta >= 0 && idx + delta < meta.chapter_numbers.length) {
      return { folder: state.currentFolder, chapter: meta.chapter_numbers[idx + delta] };
    }
    const bIdx = state.orderedFolders.indexOf(state.currentFolder);
    const nextBIdx = bIdx + delta;
    if (nextBIdx < 0 || nextBIdx >= state.orderedFolders.length) return null;
    const nextMeta = state.booksByFolder[state.orderedFolders[nextBIdx]];
    const chList = nextMeta.chapter_numbers;
    return { folder: nextMeta.folder, chapter: delta > 0 ? chList[0] : chList[chList.length - 1] };
  }

  function updatePrevNextState() {
    const prev = adjacentChapter(-1);
    const next = adjacentChapter(1);
    el("prevChBtn").disabled = !prev;
    el("prevChBtnBottom").disabled = !prev;
    el("nextChBtn").disabled = !next;
    el("nextChBtnBottom").disabled = !next;
  }

  function navigate(folder, chapter, verse) {
    const hash = verse ? `#/${folder}/${chapter}/${verse}` : `#/${folder}/${chapter}`;
    if (window.location.hash !== hash) {
      window.location.hash = hash;
    } else {
      handleHash();
    }
  }

  async function handleHash() {
    const raw = (window.location.hash || "#/01_Genesis/1").replace(/^#\/?/, "");
    const parts = raw.split("/");
    let folder = parts[0] && state.booksByFolder[parts[0]] ? parts[0] : "01_Genesis";
    const meta = state.booksByFolder[folder];
    let chapter = parts[1] ? parseInt(parts[1], 10) : meta.chapter_numbers[0];
    if (!meta.chapter_numbers.includes(chapter)) chapter = meta.chapter_numbers[0];
    const verse = parts[2] ? parseInt(parts[2], 10) : null;

    try {
      const bookData = await loadBook(folder);
      renderChapter(bookData, chapter, verse);
    } catch (err) {
      el("versesContainer").innerHTML = `<p class="loading-msg">${escapeHtml(err.message)}</p>`;
    }
  }

  function highlightSnippet(text, needle) {
    const safe = escapeHtml(text);
    const escNeedle = needle.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return safe.replace(new RegExp(escNeedle, "gi"), (m) => `<mark>${m}</mark>`);
  }

  async function runSearch(query) {
    const q = query.trim();
    if (!q) return;

    const ref = parseRef(q);
    if (ref) {
      el("searchResultsPanel").classList.add("hidden");
      navigate(ref.folder, ref.chapter, ref.verse);
      return;
    }

    const token = ++state.searchToken;
    const scope = el("searchScope").value;
    const books = state.manifest.books.filter((b) => scope === "all" || b.section === scope);
    const panel = el("searchResultsPanel");
    const list = el("searchResultsList");
    const title = el("searchResultsTitle");
    const prog = el("searchProgress");
    const bar = el("searchProgressBar");
    const fill = bar.querySelector(".progress-fill");

    panel.classList.remove("hidden");
    bar.classList.remove("hidden");
    list.innerHTML = "";
    title.textContent = `Searching “${q}”…`;
    const needle = q.toLowerCase();
    let hits = 0;
    const MAX_HITS = 100;

    for (let i = 0; i < books.length; i++) {
      if (token !== state.searchToken) return;
      const meta = books[i];
      prog.textContent = `(${i + 1}/${books.length} books · ${hits} matches)`;
      fill.style.width = `${Math.round(((i + 1) / books.length) * 100)}%`;

      const bookData = await loadBook(meta.folder);
      for (const chStr of Object.keys(bookData.chapters)) {
        const ch = parseInt(chStr, 10);
        for (const v of bookData.chapters[chStr].verses) {
          let matchType = null;
          let snippet = "";
          if (v.en.toLowerCase().includes(needle)) {
            matchType = "EN";
            snippet = v.en;
          } else if (v.de.toLowerCase().includes(needle)) {
            matchType = "1545 DE";
            snippet = v.de;
          } else if (v.n && v.n.some((p) => p[0].toLowerCase().includes(needle) || p[1].toLowerCase().includes(needle))) {
            matchType = "Note";
            const found = v.n.find((p) => p[0].toLowerCase().includes(needle) || p[1].toLowerCase().includes(needle));
            snippet = found[0].toLowerCase().includes(needle) ? found[0] : found[1];
          }
          if (matchType) {
            hits++;
            const li = document.createElement("li");
            li.innerHTML =
              `<a class="sr-link" href="#/${meta.folder}/${ch}/${v.v}">` +
              `<span class="sr-ref">${escapeHtml(meta.english)} ${ch}:${v.v}</span>` +
              `<span class="sr-badge">${matchType}</span>` +
              `<span class="sr-text">${highlightSnippet(snippet, q)}</span>` +
              `</a>`;
            li.querySelector("a").addEventListener("click", () => {
              panel.classList.add("hidden");
            });
            list.appendChild(li);
            if (hits >= MAX_HITS) break;
          }
        }
        if (hits >= MAX_HITS) break;
      }
      if (hits >= MAX_HITS) break;
    }

    bar.classList.add("hidden");
    title.textContent = hits >= MAX_HITS ? `First ${MAX_HITS} matches for “${q}”` : `${hits} match${hits === 1 ? "" : "es"} for “${q}”`;
    prog.textContent = "";
    if (hits === 0) {
      list.innerHTML = `<li><span class="sr-text">No matches found in the selected scope.</span></li>`;
    }
  }

  async function init() {
    try {
      const savedTheme = localStorage.getItem("l1545_theme");
      if (savedTheme) applyTheme(savedTheme);
      else applyTheme("light");
      const savedMode = localStorage.getItem("l1545_mode");
      setMode(savedMode || "bilingual");
    } catch (_) {
      applyTheme("light");
      setMode("bilingual");
    }

    const res = await fetch("data/manifest.json");
    state.manifest = await res.json();
    const order = ["Old Testament", "Apocrypha", "New Testament"];
    state.orderedFolders = [];
    for (const sec of order) {
      state.manifest.books.filter((b) => b.section === sec).forEach((b) => {
        state.booksByFolder[b.folder] = b;
        state.orderedFolders.push(b.folder);
      });
    }
    populateBookSelect();

    el("bookSelect").addEventListener("change", (e) => {
      const meta = state.booksByFolder[e.target.value];
      navigate(meta.folder, meta.chapter_numbers[0]);
    });
    el("chapterSelect").addEventListener("change", (e) => {
      navigate(state.currentFolder, parseInt(e.target.value, 10));
    });
    ["prevChBtn", "prevChBtnBottom"].forEach((id) =>
      el(id).addEventListener("click", () => {
        const adj = adjacentChapter(-1);
        if (adj) navigate(adj.folder, adj.chapter);
      })
    );
    ["nextChBtn", "nextChBtnBottom"].forEach((id) =>
      el(id).addEventListener("click", () => {
        const adj = adjacentChapter(1);
        if (adj) navigate(adj.folder, adj.chapter);
      })
    );

    document.querySelectorAll(".mode-btn").forEach((b) => {
      b.addEventListener("click", () => setMode(b.dataset.mode));
    });
    el("notesToggle").addEventListener("change", (e) => {
      state.notesInline = e.target.checked;
      document.querySelectorAll(".inline-notes-box").forEach((box) => {
        box.parentElement.classList.toggle("hidden", !state.notesInline);
      });
    });

    el("themeBtn").addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme") || "light";
      applyTheme(THEMES[(THEMES.indexOf(cur) + 1) % THEMES.length]);
    });

    el("searchBtn").addEventListener("click", () => runSearch(el("searchInput").value));
    el("searchInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") runSearch(el("searchInput").value);
    });
    el("searchScope").addEventListener("change", () => {
      if (el("searchInput").value.trim()) runSearch(el("searchInput").value);
    });
    el("closeSearchBtn").addEventListener("click", () => {
      state.searchToken++;
      el("searchResultsPanel").classList.add("hidden");
    });

    el("aboutBtn").addEventListener("click", () => el("aboutModal").classList.remove("hidden"));
    el("closeAboutBtn").addEventListener("click", () => el("aboutModal").classList.add("hidden"));
    el("aboutModal").addEventListener("click", (e) => {
      if (e.target === el("aboutModal")) el("aboutModal").classList.add("hidden");
    });

    window.addEventListener("hashchange", handleHash);
    window.addEventListener("scroll", hideTooltip, { passive: true });
    await handleHash();
  }

  init();
})();
"""

WEB_READER_README = """# Interactive Bilingual Web Reader (`1333covenant.com`)

Self-contained static HTML/CSS/JS side-by-side reader for **Martin Luther's 1545 Bible (*Letzte Hand*)** — zero build step, zero external CDN dependencies.

## Features

- **Side-by-side bilingual text:** 1545 Early New High German (`source/`) paired verse-by-verse with modern English (`output/`).
- **Reading modes:** Bilingual, English only, 1545 German only, plus an **Notes Inline** toggle.
- **Instant reference lookup & full-text search:** Jump directly to references (`Rom 3:28`, `Gen 1:2`, `Ps 23`, `1Mo 1:1`, etc.) or search across English, 1545 German, and Luther's margin notes.
- **Hoverable & clickable Luther margin notes:** Hover for a tooltip showing both English and 1545 German note text; click to toggle an inline note card.
- **Hans Lufft 1545 Archive.org scan links:** Every chapter and verse links directly to `bibliagermanica10000vari`, badged **Verified** (anchored from audit citations) or **Estimated** (word-count interpolated in Luther's 1545 folio order).
- **Light / Sepia / Dark themes** persisted in `localStorage`.
- **Direct verse sharing via URL hash:** e.g. `index.html#/45_Romans/3/28`.

## Local Preview

```powershell
py -m http.server 8000 -d web_reader
```

Then open `http://localhost:8000`.

## Deploying to `1333covenant.com`

Upload the entire `web_reader/` folder to any static host (e.g., `1333covenant.com/luther1545/`, Netlify, Cloudflare Pages, or GitHub Pages). No server-side runtime is required.

## Rebuilding

```powershell
py build_web_reader.py
```
"""


def build_web_reader(out_dir: Path) -> dict[str, int]:
    books_meta = kit.load_json(kit.BOOKS_PATH)
    books = books_meta["books"]
    leaf_maps = build_all_leaf_maps(books)

    data_books_dir = out_dir / "data" / "books"
    data_books_dir.mkdir(parents=True, exist_ok=True)

    manifest_books = []
    verified_ch = 0
    total_ch = 0
    total_notes = 0
    total_bytes = 0

    for b in books:
        folder = b["folder"]
        b_notes = 0
        chapters_out: dict[str, Any] = {}
        for ch in b["chapter_numbers"]:
            src_err, src_blocks = check.parse_chapter(kit.source_chapter_path(b, ch).read_text(encoding="utf-8"))
            out_err, out_blocks = check.parse_chapter(kit.output_chapter_path(b, ch).read_text(encoding="utf-8"))
            if src_err or out_err:
                raise ValueError(f"Parse error in {folder} ch{ch:03d}: {src_err or out_err}")

            verses_out = []
            for sb, ob in zip(src_blocks, out_blocks):
                v_obj: dict[str, Any] = {
                    "v": ob.verse,
                    "en": ob.text,
                    "de": sb.text,
                }
                if ob.notes or sb.notes:
                    pairs = []
                    for idx in range(max(len(ob.notes), len(sb.notes))):
                        en_n = clean_note(ob.notes[idx]) if idx < len(ob.notes) else ""
                        de_n = clean_note(sb.notes[idx]) if idx < len(sb.notes) else ""
                        pairs.append([en_n, de_n])
                    v_obj["n"] = pairs
                    b_notes += len(pairs)
                if ob.xrefs:
                    xrefs = [clean_xref(x) for x in ob.xrefs if clean_xref(x)]
                    if xrefs:
                        v_obj["x"] = xrefs
                verses_out.append(v_obj)

            leaf_span = leaf_maps[folder][ch]
            total_ch += 1
            if leaf_span[2] == 1:
                verified_ch += 1
            chapters_out[str(ch)] = {
                "leaf": leaf_span,
                "verses": verses_out,
            }

        book_payload = {
            "number": b["number"],
            "folder": folder,
            "english": b["english"],
            "german": b["german"],
            "short": b["short"],
            "section": b["section"],
            "archive_item": ARCHIVE_ITEM,
            "chapters": chapters_out,
        }
        raw = json.dumps(book_payload, ensure_ascii=False, separators=(",", ":"))
        (data_books_dir / f"{folder}.json").write_text(raw, encoding="utf-8")
        total_bytes += len(raw.encode("utf-8"))
        total_notes += b_notes

        manifest_books.append({
            "number": b["number"],
            "folder": folder,
            "english": b["english"],
            "german": b["german"],
            "short": b["short"],
            "section": b["section"],
            "chapters": b["chapters"],
            "chapter_numbers": b["chapter_numbers"],
            "verses": b["verses"],
            "notes_count": b_notes,
            "archive_item": ARCHIVE_ITEM,
        })

    manifest = {
        "title": "Martin Luther's 1545 Bible (Letzte Hand) — Bilingual Reader",
        "publisher": "1333 Covenant (https://1333covenant.com)",
        "archive_item": ARCHIVE_ITEM,
        "totals": books_meta["totals"],
        "verified_chapters": verified_ch,
        "books": manifest_books,
    }
    (out_dir / "data" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    (out_dir / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (out_dir / "styles.css").write_text(STYLES_CSS, encoding="utf-8")
    (out_dir / "app.js").write_text(APP_JS, encoding="utf-8")
    (out_dir / "README.md").write_text(WEB_READER_README, encoding="utf-8")

    return {
        "books": len(books),
        "chapters": total_ch,
        "verified_chapters": verified_ch,
        "notes": total_notes,
        "book_json_mb": int(total_bytes),
    }


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    p = argparse.ArgumentParser(description="Build the static bilingual web reader for 1333covenant.com.")
    p.add_argument("--out-dir", default=str(kit.ROOT / "web_reader"), help="Output directory. Default: web_reader/")
    args = p.parse_args(argv)

    out_dir = Path(args.out_dir)
    stats = build_web_reader(out_dir)
    print(
        f"Built {out_dir}: {stats['books']} books, {stats['chapters']} chapters "
        f"({stats['verified_chapters']} verified scan-anchored), {stats['notes']} notes, "
        f"book JSON total {stats['book_json_mb'] / (1024 * 1024):.2f} MB"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
