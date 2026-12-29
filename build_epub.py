#!/usr/bin/env python3
"""Build a reflowable EPUB 3.0 (+ EPUB 2 NCX) edition of Martin Luther's 1545 Bible.

Uses only the Python standard library.

Output:
  compiled/Luther_1545_English.epub
"""

from __future__ import annotations

import argparse
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import check
import kit_common as kit

BOOK_UUID = "urn:uuid:1333c07e-1545-4e68-a76f-76b00b001333"
SECTION_ORDER = ("Old Testament", "Apocrypha", "New Testament")
SECTION_META = {
    "Old Testament": ("sec-ot", "Old Testament", "39 Books · Das Alte Testament"),
    "Apocrypha": ("sec-apoc", "Apocrypha", "10 Books · Apocrypha (good and useful to read)"),
    "New Testament": ("sec-nt", "New Testament", "27 Books · Das Neue Testament"),
}


def esc(text: str) -> str:
    return xml_escape(text, {'"': "&quot;"})


def clean_xref(raw: str) -> str:
    return re.sub(r"^XREF:\s*", "", raw.strip(), flags=re.IGNORECASE).strip()


def clean_note(raw: str) -> str:
    return re.sub(r"^NOTE:\s*", "", raw.strip(), flags=re.IGNORECASE).strip()


def order_books(books: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_sec: dict[str, list[dict[str, Any]]] = {s: [] for s in SECTION_ORDER}
    for b in books:
        by_sec.setdefault(b["section"], []).append(b)
    ordered: list[dict[str, Any]] = []
    for sec in SECTION_ORDER:
        ordered.extend(sorted(by_sec.get(sec, []), key=lambda x: x["number"]))
    return ordered


def build_css() -> str:
    return """/* Luther 1545 (Letzte Hand) — English EPUB 3 Stylesheet */
body {
  font-family: Georgia, "Palatino Linotype", "Book Antiqua", Palatino, serif;
  line-height: 1.55;
  margin: 0;
  padding: 0 0.6em;
  color: inherit;
}

h1, h2, h3, h4 {
  font-family: Georgia, "Times New Roman", serif;
  line-height: 1.25;
  page-break-after: avoid;
  break-after: avoid;
}

a {
  color: #7A1F2B;
  text-decoration: none;
}

a:hover, a:focus {
  text-decoration: underline;
}

/* Title page */
.title-page {
  text-align: center;
  margin-top: 2.2em;
  padding: 1.2em 0.8em;
}

.eyebrow {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.78em;
  font-weight: bold;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #7A1F2B;
  margin-bottom: 0.8em;
}

.title-page h1 {
  font-size: 2.1em;
  margin: 0.25em 0 0.15em;
}

.subtitle {
  font-style: italic;
  font-size: 1.08em;
  margin: 0.2em 0 1.4em;
  opacity: 0.85;
}

.rule-gold {
  border: 0;
  border-top: 1px solid #9C7424;
  width: 36%;
  margin: 1em auto;
}

.stats {
  font-size: 0.92em;
  margin: 1.2em 0;
}

.credit-block {
  font-size: 0.9em;
  margin: 1.5em auto;
  max-width: 30em;
}

.disclaimer {
  font-style: italic;
  font-size: 0.84em;
  line-height: 1.48;
  margin: 1.6em auto 1em;
  max-width: 32em;
  opacity: 0.88;
}

.motto {
  font-weight: bold;
  font-style: italic;
  color: #7A1F2B;
  font-size: 1.05em;
  margin-top: 0.8em;
}

.license-note {
  font-size: 0.78em;
  margin-top: 2em;
  opacity: 0.75;
}

/* Table of Contents (nav.xhtml) */
nav#toc h1 {
  font-size: 1.6em;
  text-align: center;
  margin: 0.8em 0 0.6em;
  border-bottom: 1px solid #C9BFA9;
  padding-bottom: 0.3em;
}

nav#toc > ol {
  list-style: none;
  padding-left: 0;
  margin: 0;
}

nav#toc > ol > li {
  margin-top: 1em;
}

nav#toc > ol > li > a,
nav#toc > ol > li > span.sec-label {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.88em;
  font-weight: bold;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #7A1F2B;
  display: block;
  margin-bottom: 0.35em;
}

nav#toc ol ol {
  list-style: none;
  padding-left: 0.8em;
  margin: 0;
}

nav#toc ol ol li {
  margin: 0.2em 0;
  font-size: 0.96em;
}

nav#toc .toc-german {
  font-style: italic;
  font-size: 0.86em;
  opacity: 0.72;
}

nav#landmarks {
  margin-top: 2em;
  padding-top: 0.8em;
  border-top: 1px solid #C9BFA9;
}

nav#landmarks h2 {
  font-size: 1em;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #7A1F2B;
}

/* Book Header & Chapter Jump Bar */
.book-header {
  text-align: center;
  margin: 1.2em 0 1em;
  padding-bottom: 0.6em;
  border-bottom: 1px solid #9C7424;
}

.book-kicker {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.74em;
  font-weight: bold;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #7A1F2B;
  margin: 0 0 0.25em;
}

.book-header h1 {
  font-size: 1.85em;
  margin: 0.1em 0;
}

.book-german {
  font-style: italic;
  font-size: 0.94em;
  margin: 0.2em 0 0;
  opacity: 0.78;
}

.ch-jump {
  text-align: center;
  margin: 0.6em 0 1.4em;
  line-height: 1.9;
}

.ch-jump a {
  display: inline-block;
  min-width: 1.75em;
  padding: 0.08em 0.34em;
  margin: 0.14em 0.12em;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.78em;
  border: 1px solid #C9BFA9;
  border-radius: 3px;
  color: #7A1F2B;
}

/* Chapter & Verses */
section.chapter {
  margin-top: 1.4em;
}

section.chapter > h2 {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 1.05em;
  font-weight: bold;
  letter-spacing: 0.04em;
  color: #7A1F2B;
  border-bottom: 1px solid #C9BFA9;
  padding-bottom: 0.18em;
  margin: 1.2em 0 0.65em;
}

p.verse {
  margin: 0 0 0.38em;
  text-indent: 0;
}

.vnum {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.78em;
  font-weight: bold;
  color: #7A1F2B;
  vertical-align: super;
  line-height: 0;
  margin-right: 0.25em;
}

a.noteref,
a.xrefref {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.68em;
  font-weight: bold;
  vertical-align: super;
  line-height: 0;
  margin-left: 0.18em;
  text-decoration: none;
}

a.noteref {
  color: #7A1F2B;
}

a.xrefref {
  color: #9C7424;
}

/* Chapter Footnotes (also used as pop-ups on Kindle/Apple Books/Kobo) */
section.footnotes {
  margin-top: 1.2em;
  padding-top: 0.6em;
  border-top: 1px solid #C9BFA9;
  font-size: 0.86em;
  line-height: 1.42;
}

section.footnotes h3 {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.76em;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #7A1F2B;
  margin: 0 0 0.45em;
}

aside.footnote,
aside.xrefnote {
  margin: 0.38em 0;
  padding: 0.25em 0.55em;
  border-left: 2px solid #C9BFA9;
}

aside.xrefnote {
  font-style: italic;
  border-left-color: #9C7424;
  opacity: 0.88;
}

aside.footnote p,
aside.xrefnote p {
  margin: 0;
}

.fn-ref {
  font-weight: bold;
  color: #7A1F2B;
}

.fn-label {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  font-size: 0.82em;
  font-weight: bold;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #7A1F2B;
  margin-right: 0.3em;
}

aside.xrefnote .fn-label {
  color: #9C7424;
}

a.backlink {
  margin-left: 0.4em;
  font-size: 0.9em;
  color: #7A1F2B;
  text-decoration: none;
}

.ch-top {
  text-align: right;
  font-size: 0.74em;
  margin: 0.6em 0 0;
  opacity: 0.75;
}
"""


def build_title_xhtml(totals: dict[str, Any]) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>Martin Luther’s 1545 Bible — English Translation</title>
  <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body epub:type="frontmatter">
  <section class="title-page" epub:type="titlepage">
    <p class="eyebrow">1333 Covenant · Letzte Hand Edition</p>
    <hr class="rule-gold"/>
    <h1>Martin Luther’s 1545 Bible</h1>
    <p class="subtitle">A Direct Modern-English Translation of the <em>Biblia Deudsch</em> (<em>Letzte Hand</em>)</p>
    <hr class="rule-gold"/>
    <p class="stats">
      <strong>{totals['books']} Books</strong> · 39 Old Testament · 10 Apocrypha · 27 New Testament<br/>
      {totals['chapters']:,} Chapters · {totals['verses']:,} Verses<br/>
      {totals['notes']:,} Translated Marginal Study Notes · {totals['xrefs']:,} Cross-References
    </p>
    <p class="credit-block">
      Published with <a href="https://1333covenant.com">1333 Covenant</a><br/>
      Source Repository: <a href="https://github.com/Kaiotei/luther1545-english">github.com/Kaiotei/luther1545-english</a>
    </p>
    <p class="disclaimer">
      “This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future.”
    </p>
    <p class="motto">Soli Deo gloria.</p>
    <p class="license-note">
      <strong>Core Rule:</strong> No English Bible is a source, check, model, or target; Luther’s printed 1545 German decides each line.<br/>
      Notes and cross-references appear as hyperlinked pop-up footnotes at the end of each chapter (click <code>[n]</code> or <code>[x]</code>).<br/>
      <strong>License:</strong> English translation and tooling under MIT License, Copyright (c) 2026 Kaiotei.<br/>
      1545 German source (<em>LUT.1545.LH</em> / <em>GerLut1545lh</em>): Public Domain.
    </p>
  </section>
</body>
</html>
"""


def build_book_xhtml(book: dict[str, Any]) -> tuple[str, dict[str, int]]:
    english = book["english"]
    german = book["german"]
    section = book["section"]
    ch_nums: list[int] = book["chapter_numbers"]

    counts = {"chapters": 0, "verses": 0, "notes": 0, "xrefs": 0}
    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<!DOCTYPE html>",
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">',
        "<head>",
        '  <meta charset="UTF-8"/>',
        f"  <title>{esc(english)} — Luther 1545 English</title>",
        '  <link rel="stylesheet" type="text/css" href="../styles.css"/>',
        "</head>",
        '<body epub:type="bodymatter">',
        f'  <section epub:type="chapter" id="book-top">',
        '    <header class="book-header">',
        f'      <p class="book-kicker">{esc(section)}</p>',
        f"      <h1>{esc(english)}</h1>",
        f'      <p class="book-german">{esc(german)}</p>',
        "    </header>",
    ]

    if len(ch_nums) > 1:
        jumps = " ".join(f'<a href="#ch-{c}">{c}</a>' for c in ch_nums)
        parts.append(f'    <nav class="ch-jump" aria-label="Chapters">{jumps}</nav>')

    for ch in ch_nums:
        out_path = kit.output_chapter_path(book, ch)
        out_text = out_path.read_text(encoding="utf-8")
        reasons, blocks = check.parse_chapter(out_text)
        if reasons:
            raise ValueError(f"Parse error in {out_path}: {reasons[0]}")

        counts["chapters"] += 1
        parts.append(f'    <section class="chapter" id="ch-{ch}">')
        if len(ch_nums) > 1:
            parts.append(f"      <h2>{esc(english)} {ch}</h2>")
        else:
            parts.append(f"      <h2>{esc(english)}</h2>")

        footnotes: list[str] = []
        for blk in blocks:
            counts["verses"] += 1
            v = blk.verse
            refs_html: list[str] = []

            for i, raw_note in enumerate(blk.notes, 1):
                note_text = clean_note(raw_note)
                counts["notes"] += 1
                ref_id = f"ref-{ch}-{v}-{i}"
                fn_id = f"fn-{ch}-{v}-{i}"
                label = f"[n]" if len(blk.notes) == 1 else f"[n{i}]"
                refs_html.append(
                    f'<a class="noteref" epub:type="noteref" role="doc-noteref" '
                    f'id="{ref_id}" href="#{fn_id}" title="Luther note on {ch}:{v}">{label}</a>'
                )
                footnotes.append(
                    f'        <aside class="footnote" id="{fn_id}" epub:type="footnote" role="doc-footnote">'
                    f'<p><span class="fn-ref">{ch}:{v}</span> <span class="fn-label">Note</span> '
                    f'{esc(note_text)}'
                    f'<a class="backlink" href="#{ref_id}" role="doc-backlink" aria-label="Back to verse {ch}:{v}">↩</a></p>'
                    f"</aside>"
                )

            if blk.xrefs:
                xref_texts = [clean_xref(x) for x in blk.xrefs if clean_xref(x)]
                counts["xrefs"] += len(xref_texts)
                if xref_texts:
                    xref_ref_id = f"xref-ref-{ch}-{v}"
                    xfn_id = f"xfn-{ch}-{v}"
                    refs_html.append(
                        f'<a class="xrefref" epub:type="noteref" role="doc-noteref" '
                        f'id="{xref_ref_id}" href="#{xfn_id}" title="Cross-reference on {ch}:{v}">[x]</a>'
                    )
                    joined_xrefs = "; ".join(esc(x) for x in xref_texts)
                    footnotes.append(
                        f'        <aside class="xrefnote" id="{xfn_id}" epub:type="footnote" role="doc-footnote">'
                        f'<p><span class="fn-ref">{ch}:{v}</span> <span class="fn-label">Cross-ref</span> '
                        f'{joined_xrefs}'
                        f'<a class="backlink" href="#{xref_ref_id}" role="doc-backlink" aria-label="Back to verse {ch}:{v}">↩</a></p>'
                        f"</aside>"
                    )

            parts.append(
                f'      <p class="verse" id="v-{ch}-{v}">'
                f'<span class="vnum">{v}</span>{esc(blk.text)}{"".join(refs_html)}</p>'
            )

        if footnotes:
            parts.append('      <section class="footnotes" epub:type="footnotes" role="doc-endnotes">')
            parts.append("        <h3>Notes &amp; Cross-References</h3>")
            parts.extend(footnotes)
            parts.append("      </section>")

        if len(ch_nums) > 1:
            parts.append('      <p class="ch-top"><a href="#book-top">↑ Chapters</a></p>')
        parts.append("    </section>")

    parts.extend([
        "  </section>",
        "</body>",
        "</html>",
        "",
    ])
    return "\n".join(parts), counts


def build_nav_xhtml(ordered_books: list[dict[str, Any]]) -> str:
    by_sec: dict[str, list[dict[str, Any]]] = {s: [] for s in SECTION_ORDER}
    for b in ordered_books:
        by_sec[b["section"]].append(b)

    toc_items: list[str] = [
        '      <li><a href="title.xhtml">Title &amp; Edition Notes</a></li>',
    ]
    landmarks: list[str] = [
        '      <li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>',
        '      <li><a epub:type="toc" href="nav.xhtml">Table of Contents</a></li>',
    ]

    for sec in SECTION_ORDER:
        books_in_sec = by_sec[sec]
        if not books_in_sec:
            continue
        first_href = f"books/{books_in_sec[0]['folder']}.xhtml"
        if sec == "Old Testament":
            landmarks.append(f'      <li><a epub:type="bodymatter" href="{first_href}">Start Reading (Genesis)</a></li>')
        else:
            landmarks.append(f'      <li><a epub:type="division" href="{first_href}">{esc(sec)}</a></li>')

        sub_items = [
            f'          <li><a href="books/{esc(b["folder"])}.xhtml">{esc(b["english"])} '
            f'<span class="toc-german">({esc(b["german"])})</span></a></li>'
            for b in books_in_sec
        ]
        toc_items.append(
            f'      <li>\n'
            f'        <a href="{esc(first_href)}">{esc(sec)} ({len(books_in_sec)})</a>\n'
            f'        <ol>\n' + "\n".join(sub_items) + "\n        </ol>\n"
            f'      </li>'
        )

    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<!DOCTYPE html>",
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">',
        "<head>",
        '  <meta charset="UTF-8"/>',
        "  <title>Table of Contents — Luther 1545 English</title>",
        '  <link rel="stylesheet" type="text/css" href="styles.css"/>',
        "</head>",
        '<body epub:type="frontmatter">',
        '  <nav epub:type="toc" id="toc" role="doc-toc">',
        "    <h1>Table of Contents</h1>",
        "    <ol>",
        *toc_items,
        "    </ol>",
        "  </nav>",
        '  <nav epub:type="landmarks" id="landmarks" hidden="hidden">',
        "    <h2>Landmarks</h2>",
        "    <ol>",
        *landmarks,
        "    </ol>",
        "  </nav>",
        "</body>",
        "</html>",
        "",
    ])


def build_toc_ncx(ordered_books: list[dict[str, Any]]) -> str:
    by_sec: dict[str, list[dict[str, Any]]] = {s: [] for s in SECTION_ORDER}
    for b in ordered_books:
        by_sec[b["section"]].append(b)

    play = 1
    nav_points: list[str] = [
        f'    <navPoint id="np-title" playOrder="{play}">',
        "      <navLabel><text>Title &amp; Edition Notes</text></navLabel>",
        '      <content src="title.xhtml"/>',
        "    </navPoint>",
    ]
    play += 1
    nav_points.extend([
        f'    <navPoint id="np-nav" playOrder="{play}">',
        "      <navLabel><text>Table of Contents</text></navLabel>",
        '      <content src="nav.xhtml"/>',
        "    </navPoint>",
    ])

    for sec in SECTION_ORDER:
        books_in_sec = by_sec[sec]
        if not books_in_sec:
            continue
        sec_id = SECTION_META[sec][0]
        play += 1
        first_href = f"books/{books_in_sec[0]['folder']}.xhtml"
        nav_points.append(f'    <navPoint id="np-{sec_id}" playOrder="{play}">')
        nav_points.append(f"      <navLabel><text>{esc(sec)}</text></navLabel>")
        nav_points.append(f'      <content src="{esc(first_href)}"/>')
        for b in books_in_sec:
            play += 1
            href = f"books/{b['folder']}.xhtml"
            nav_points.append(f'      <navPoint id="np-{esc(b["folder"])}" playOrder="{play}">')
            nav_points.append(f"        <navLabel><text>{esc(b['english'])}</text></navLabel>")
            nav_points.append(f'        <content src="{esc(href)}"/>')
            nav_points.append("      </navPoint>")
        nav_points.append("    </navPoint>")

    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">',
        "  <head>",
        f'    <meta name="dtb:uid" content="{BOOK_UUID}"/>',
        '    <meta name="dtb:depth" content="2"/>',
        '    <meta name="dtb:totalPageCount" content="0"/>',
        '    <meta name="dtb:maxPageNumber" content="0"/>',
        "  </head>",
        "  <docTitle><text>Martin Luther’s 1545 Bible — English Translation</text></docTitle>",
        "  <docAuthor><text>Martin Luther (trans. Kaiotei / 1333 Covenant)</text></docAuthor>",
        "  <navMap>",
        *nav_points,
        "  </navMap>",
        "</ncx>",
        "",
    ])


def build_content_opf(ordered_books: list[dict[str, Any]], modified: str) -> str:
    manifest_items = [
        '    <item id="css" href="styles.css" media-type="text/css"/>',
        '    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '    <item id="title" href="title.xhtml" media-type="application/xhtml+xml"/>',
    ]
    spine_items = [
        '    <itemref idref="title"/>',
        '    <itemref idref="nav"/>',
    ]
    for b in ordered_books:
        item_id = f"book-{b['number']:02d}"
        href = f"books/{b['folder']}.xhtml"
        manifest_items.append(
            f'    <item id="{item_id}" href="{esc(href)}" media-type="application/xhtml+xml"/>'
        )
        spine_items.append(f'    <itemref idref="{item_id}"/>')

    first_book_href = f"books/{ordered_books[0]['folder']}.xhtml"
    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">',
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">',
        f'    <dc:identifier id="bookid">{BOOK_UUID}</dc:identifier>',
        "    <dc:title>Martin Luther’s 1545 Bible (Letzte Hand) — English Translation</dc:title>",
        "    <dc:creator id=\"creator1\">Martin Luther</dc:creator>",
        '    <meta refines="#creator1" property="role" scheme="marc:relators">aut</meta>',
        "    <dc:contributor id=\"contrib1\">Kaiotei / 1333 Covenant</dc:contributor>",
        '    <meta refines="#contrib1" property="role" scheme="marc:relators">trl</meta>',
        "    <dc:language>en</dc:language>",
        "    <dc:publisher>1333 Covenant (https://1333covenant.com)</dc:publisher>",
        "    <dc:description>Direct modern-English translation of Martin Luther's 1545 German Bible (Biblia Deudsch / Letzte Hand) — all 76 books including the Apocrypha, 3,671 translated marginal study notes, and 2,335 cross-references.</dc:description>",
        "    <dc:rights>English translation under MIT License, Copyright (c) 2026 Kaiotei. 1545 German source (LUT.1545.LH): Public Domain.</dc:rights>",
        "    <dc:source>Zefania XML LUT.1545.LH / CrossWire GerLut1545lh, verified against Wittenberg 1545 print scans</dc:source>",
        f'    <meta property="dcterms:modified">{modified}</meta>',
        "  </metadata>",
        "  <manifest>",
        *manifest_items,
        "  </manifest>",
        '  <spine toc="ncx">',
        *spine_items,
        "  </spine>",
        "  <guide>",
        '    <reference type="title-page" title="Title Page" href="title.xhtml"/>',
        '    <reference type="toc" title="Table of Contents" href="nav.xhtml"/>',
        f'    <reference type="text" title="Start Reading" href="{esc(first_book_href)}"/>',
        "  </guide>",
        "</package>",
        "",
    ])


def build_container_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""


def build_epub(out_path: Path) -> dict[str, int]:
    books_meta = kit.load_json(kit.BOOKS_PATH)
    totals = books_meta["totals"]
    ordered_books = order_books(books_meta["books"])
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    agg = {"books": 0, "chapters": 0, "verses": 0, "notes": 0, "xrefs": 0}

    with zipfile.ZipFile(out_path, "w") as zf:
        # Entry 0 MUST be 'mimetype', uncompressed (ZIP_STORED).
        mime_info = zipfile.ZipInfo("mimetype")
        mime_info.compress_type = zipfile.ZIP_STORED
        zf.writestr(mime_info, b"application/epub+zip")

        zf.writestr("META-INF/container.xml", build_container_xml().encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/styles.css", build_css().encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/title.xhtml", build_title_xhtml(totals).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", build_nav_xhtml(ordered_books).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/toc.ncx", build_toc_ncx(ordered_books).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", build_content_opf(ordered_books, modified).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)

        for b in ordered_books:
            xhtml, counts = build_book_xhtml(b)
            zf.writestr(f"OEBPS/books/{b['folder']}.xhtml", xhtml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            agg["books"] += 1
            for k in ("chapters", "verses", "notes", "xrefs"):
                agg[k] += counts[k]

    return agg


def main(argv: list[str] | None = None) -> int:
    kit.configure_stdio()
    p = argparse.ArgumentParser(description="Build EPUB 3 edition of Luther 1545 English.")
    p.add_argument("--out", default=str(kit.COMPILED_DIR / "Luther_1545_English.epub"), help="Output EPUB path.")
    args = p.parse_args(argv)

    out_path = Path(args.out)
    stats = build_epub(out_path)
    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(
        f"Built {out_path} ({size_mb:.2f} MB) — "
        f"{stats['books']} books, {stats['chapters']} chapters, "
        f"{stats['verses']} verses, {stats['notes']} notes, {stats['xrefs']} xrefs"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
