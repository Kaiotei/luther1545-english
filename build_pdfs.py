#!/usr/bin/env python3
"""Build book-grade reader PDFs for the Luther 1545 (Letzte Hand) English translation.

Requires: reportlab (core kit scripts remain standard-library only).

Outputs:
  compiled/Luther_1545_English.pdf     Complete 76-book Study Bible (with NOTEs & XREFs)
  compiled/Luther_1545_Notes_Only.pdf  Standalone companion of all 3,671 Luther margin notes
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    HRFlowable,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

import check
import kit_common as kit

PAGE_W, PAGE_H = 6.0 * inch, 9.0 * inch
MARGIN_L = 0.68 * inch
MARGIN_R = 0.62 * inch
MARGIN_T = 0.72 * inch
MARGIN_B = 0.66 * inch
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R

CRIMSON = colors.HexColor("#7A1F2B")
INK = colors.HexColor("#1E242B")
MUTED = colors.HexColor("#5C6470")
RULE = colors.HexColor("#C9BFA9")
NOTE_BG = colors.HexColor("#F7F3EB")
GOLD = colors.HexColor("#9C7424")


class OutlineMark(Flowable):
    """Zero-height flowable that registers a PDF bookmark and updates the running header."""

    def __init__(self, title: str, key: str, level: int = 0, header_text: str | None = None, show_in_outline: bool = True) -> None:
        super().__init__()
        self.width = 0
        self.height = 0
        self.title = title
        self.key = key
        self.level = level
        self.header_text = header_text
        self.show_in_outline = show_in_outline

    def draw(self) -> None:
        if self.header_text is not None:
            self.canv._running_book = self.header_text  # type: ignore[attr-defined]
        if self.show_in_outline:
            self.canv.bookmarkPage(self.key)
            self.canv.addOutlineEntry(self.title, self.key, level=self.level, closed=(self.level == 0))


class BibleDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str, doc_title: str, doc_subtitle: str, **kwargs: Any) -> None:
        super().__init__(
            filename,
            pagesize=(PAGE_W, PAGE_H),
            leftMargin=MARGIN_L,
            rightMargin=MARGIN_R,
            topMargin=MARGIN_T,
            bottomMargin=MARGIN_B,
            title=doc_title,
            author="Kaiotei / 1333 Covenant (from Martin Luther 1545)",
            subject=doc_subtitle,
            pageCompression=1,
            **kwargs,
        )
        self.doc_title = doc_title
        frame_front = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="front", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        frame_body = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="body", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="front", frames=[frame_front], onPage=self._draw_front),
            PageTemplate(id="body", frames=[frame_body], onPageEnd=self._draw_body),
        ])

    def _draw_front(self, canvas, doc) -> None:
        canvas.saveState()
        # Subtle outer double-rule frame on cover page only
        if doc.page == 1:
            canvas.setStrokeColor(RULE)
            canvas.setLineWidth(1.0)
            canvas.rect(0.45 * inch, 0.45 * inch, PAGE_W - 0.90 * inch, PAGE_H - 0.90 * inch)
            canvas.setStrokeColor(CRIMSON)
            canvas.setLineWidth(0.6)
            canvas.rect(0.51 * inch, 0.51 * inch, PAGE_W - 1.02 * inch, PAGE_H - 1.02 * inch)
        canvas.restoreState()

    def _draw_body(self, canvas, doc) -> None:
        canvas.saveState()
        running = getattr(canvas, "_running_book", "")
        # Top running header
        header_y = PAGE_H - 0.50 * inch
        canvas.setFont("Times-Italic", 7.8)
        canvas.setFillColor(MUTED)
        canvas.drawString(MARGIN_L, header_y, self.doc_title)
        if running:
            canvas.setFont("Times-Bold", 7.8)
            canvas.setFillColor(CRIMSON)
            canvas.drawRightString(PAGE_W - MARGIN_R, header_y, running)
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.4)
        canvas.line(MARGIN_L, header_y - 4, PAGE_W - MARGIN_R, header_y - 4)
        # Bottom centered page number
        canvas.setFont("Times-Roman", 8.2)
        canvas.setFillColor(MUTED)
        canvas.drawCentredString(PAGE_W / 2.0, 0.36 * inch, str(doc.page))
        canvas.restoreState()


def make_styles() -> dict[str, ParagraphStyle]:
    return {
        "eyebrow": ParagraphStyle("eyebrow", fontName="Helvetica-Bold", fontSize=7.8, leading=11, alignment=TA_CENTER, textColor=CRIMSON, spaceAfter=8),
        "title": ParagraphStyle("title", fontName="Times-Bold", fontSize=24, leading=28, alignment=TA_CENTER, textColor=INK, spaceAfter=8),
        "subtitle": ParagraphStyle("subtitle", fontName="Times-Italic", fontSize=11.5, leading=15, alignment=TA_CENTER, textColor=MUTED, spaceAfter=18),
        "credit": ParagraphStyle("credit", fontName="Times-Roman", fontSize=9.2, leading=13, alignment=TA_CENTER, textColor=INK, spaceAfter=6),
        "disclaimer": ParagraphStyle("disclaimer", fontName="Times-Italic", fontSize=8.2, leading=11.8, alignment=TA_CENTER, textColor=MUTED, spaceBefore=14, spaceAfter=10, leftIndent=12, rightIndent=12),
        "motto": ParagraphStyle("motto", fontName="Times-BoldItalic", fontSize=10.5, leading=14, alignment=TA_CENTER, textColor=CRIMSON, spaceBefore=10),
        "toc_h": ParagraphStyle("toc_h", fontName="Times-Bold", fontSize=15, leading=19, alignment=TA_CENTER, textColor=INK, spaceAfter=10),
        "toc_sec": ParagraphStyle("toc_sec", fontName="Helvetica-Bold", fontSize=7.5, leading=10, textColor=CRIMSON, spaceBefore=8, spaceAfter=3),
        "toc_item": ParagraphStyle("toc_item", fontName="Times-Roman", fontSize=7.8, leading=10.4, textColor=INK),
        "sec_kicker": ParagraphStyle("sec_kicker", fontName="Helvetica-Bold", fontSize=9.0, leading=12, alignment=TA_CENTER, textColor=CRIMSON, spaceAfter=10),
        "sec_title": ParagraphStyle("sec_title", fontName="Times-Bold", fontSize=22, leading=26, alignment=TA_CENTER, textColor=INK, spaceAfter=10),
        "sec_desc": ParagraphStyle("sec_desc", fontName="Times-Italic", fontSize=9.8, leading=13.8, alignment=TA_CENTER, textColor=MUTED, leftIndent=20, rightIndent=20),
        "book_title": ParagraphStyle("book_title", fontName="Times-Bold", fontSize=16.5, leading=20, textColor=INK, spaceBefore=2, spaceAfter=2, keepWithNext=True),
        "book_meta": ParagraphStyle("book_meta", fontName="Times-Italic", fontSize=8.8, leading=11.5, textColor=MUTED, spaceAfter=4, keepWithNext=True),
        "chapter": ParagraphStyle("chapter", fontName="Helvetica-Bold", fontSize=8.6, leading=11, textColor=CRIMSON, spaceBefore=11, spaceAfter=4, keepWithNext=True),
        "verse": ParagraphStyle("verse", fontName="Times-Roman", fontSize=9.0, leading=12.2, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=1.8),
        "note": ParagraphStyle("note", fontName="Times-Roman", fontSize=8.0, leading=10.8, alignment=TA_LEFT, textColor=INK, leftIndent=12, rightIndent=6, spaceBefore=1.0, spaceAfter=2.2, backColor=NOTE_BG, borderPadding=3),
        "xref": ParagraphStyle("xref", fontName="Times-Italic", fontSize=7.3, leading=9.5, textColor=MUTED, leftIndent=12, spaceAfter=2.0),
        "intro_h": ParagraphStyle("intro_h", fontName="Times-Bold", fontSize=14, leading=18, textColor=INK, spaceBefore=4, spaceAfter=8),
        "intro_p": ParagraphStyle("intro_p", fontName="Times-Roman", fontSize=9.3, leading=13.2, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=7),
        "note_only_ref": ParagraphStyle("note_only_ref", fontName="Times-Roman", fontSize=8.5, leading=11.6, alignment=TA_LEFT, textColor=INK, spaceAfter=4.0, leftIndent=0),
    }


def esc(text: str) -> str:
    return xml_escape(text)


def section_intro(sec_key: str, title: str, desc: str, styles: dict[str, ParagraphStyle]) -> list[Flowable]:
    return [
        PageBreak(),
        OutlineMark(title, f"sec_{sec_key}", level=0, header_text=title, show_in_outline=True),
        Spacer(1, 2.2 * inch),
        Paragraph("TESTAMENT / DIVISION", styles["sec_kicker"]),
        HRFlowable(width="30%", thickness=0.8, color=GOLD, spaceBefore=0, spaceAfter=12, hAlign="CENTER"),
        Paragraph(esc(title), styles["sec_title"]),
        HRFlowable(width="30%", thickness=0.8, color=GOLD, spaceBefore=8, spaceAfter=16, hAlign="CENTER"),
        Paragraph(esc(desc), styles["sec_desc"]),
    ]


def build_bible_pdf(out_path: Path, books: list[dict[str, Any]]) -> None:
    styles = make_styles()
    doc = BibleDocTemplate(
        str(out_path),
        doc_title="Luther 1545 (Letzte Hand) — English",
        doc_subtitle="Direct English Translation of Martin Luther's 1545 German Bible — 1333 Covenant",
    )
    story: list[Flowable] = []

    # Cover / Title Page
    story.extend([
        Spacer(1, 1.35 * inch),
        Paragraph("1333 COVENANT  ·  LETZTE HAND EDITION", styles["eyebrow"]),
        HRFlowable(width="28%", thickness=1.0, color=GOLD, spaceBefore=2, spaceAfter=18, hAlign="CENTER"),
        Paragraph("Martin Luther’s<br/>1545 Bible", styles["title"]),
        Spacer(1, 4),
        Paragraph("A Direct Modern-English Translation<br/>of the <i>Biblia Deudsch</i> (Letzte Hand)", styles["subtitle"]),
        HRFlowable(width="42%", thickness=0.6, color=RULE, spaceBefore=0, spaceAfter=18, hAlign="CENTER"),
        Paragraph(
            "<b>76 Books</b> &nbsp;·&nbsp; 39 Old Testament &nbsp;·&nbsp; 27 New Testament &nbsp;·&nbsp; 10 Apocrypha<br/>"
            "1,338 Chapters &nbsp;·&nbsp; 35,764 Verses<br/>"
            "3,671 Translated Marginal Study Notes &nbsp;·&nbsp; 2,335 Cross-References",
            styles["credit"],
        ),
        Spacer(1, 1.15 * inch),
        Paragraph(
            "Published with <b><a href='https://1333covenant.com' color='#7A1F2B'>1333 Covenant</a></b> (https://1333covenant.com)<br/>"
            "Source: Public Domain Zefania XML <i>LUT.1545.LH</i> / <i>GerLut1545lh</i>, verified against Hans Lufft 1545 scans<br/>"
            "English translation &amp; kit: MIT License — Copyright © 2026 Kaiotei",
            styles["credit"],
        ),
        Paragraph(
            "This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds "
            "to run independent audits, as well as religious leaders and organizations, as to keep improving to an "
            "acceptable end result at some point in the future.",
            styles["disclaimer"],
        ),
        Paragraph("Soli Deo gloria.", styles["motto"]),
    ])

    # Compact Table of Contents
    story.append(PageBreak())
    story.append(Paragraph("Contents", styles["toc_h"]))
    story.append(HRFlowable(width="25%", thickness=0.8, color=GOLD, spaceBefore=0, spaceAfter=10, hAlign="CENTER"))

    grouped = {
        "Old Testament (39 Books)": [b for b in books if b["section"] == "Old Testament"],
        "New Testament (27 Books)": [b for b in books if b["section"] == "New Testament"],
        "Apocrypha (10 Books)": [b for b in books if b["section"] == "Apocrypha"],
    }
    for sec_label, b_list in grouped.items():
        story.append(Paragraph(esc(sec_label.upper()), styles["toc_sec"]))
        # 3-column compact grid
        cols = 3
        rows = []
        for i in range(0, len(b_list), cols):
            row = []
            for j in range(cols):
                idx = i + j
                if idx < len(b_list):
                    b = b_list[idx]
                    cell_txt = f"<b>{esc(b['english'])}</b> <font color='#5C6470'>({b['chapters']} ch.)</font>"
                    row.append(Paragraph(cell_txt, styles["toc_item"]))
                else:
                    row.append(Paragraph("", styles["toc_item"]))
            rows.append(row)
        tbl = Table(rows, colWidths=[CONTENT_W / 3.0] * 3)
        tbl.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 1),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 1.3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.3),
        ]))
        story.append(tbl)

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "<b>Reading Guide:</b> Translated directly from Luther’s 1545 Early New High German without consulting "
        "any English Bible. <b>LORD</b> renders Luther’s divine name (<i>HERR/HERRN/HERRE</i>), while "
        "<b>Lord</b>/<b>lord</b> renders <i>HErr/Herr</i>. Verse numbering follows Luther’s 1545 German text "
        "(e.g., Psalm superscriptions counted as verse 1; no Comma Johanneum at 1 John 5:7–8). "
        "Shaded boxes preserve Luther’s original marginal study notes.",
        ParagraphStyle("rg", fontName="Times-Roman", fontSize=8.0, leading=11.0, textColor=MUTED, leftIndent=6, rightIndent=6, backColor=NOTE_BG, borderPadding=6),
    ))

    # Switch to body page template with running headers & page numbers
    story.append(NextPageTemplate("body"))

    sec_descs = {
        "Old Testament": "Genesis through Malachi — 39 canonical books translated directly from Martin Luther’s 1545 Letzte Hand German text.",
        "New Testament": "Matthew through Revelation — 27 books following Luther’s printed 1545 text (without the Comma Johanneum at 1 John 5:7–8).",
        "Apocrypha": "The 10 Apocryphal books printed by Luther as useful and good to read, though not held equal to canonical Scripture.",
    }
    current_sec = None
    for b in books:
        if b["section"] != current_sec:
            current_sec = b["section"]
            story.extend(section_intro(current_sec.replace(" ", "_"), current_sec, sec_descs[current_sec], styles))

        b_key = f"book_{b['number']:02d}"
        story.append(PageBreak())
        story.append(OutlineMark(b["english"], b_key, level=1, header_text=b["english"], show_in_outline=True))
        story.append(Paragraph(esc(b["english"]), styles["book_title"]))
        story.append(Paragraph(
            f"Luther 1545: {esc(b['german'])} &nbsp;·&nbsp; {b['chapters']} {'chapter' if b['chapters'] == 1 else 'chapters'} &nbsp;·&nbsp; {b['verses']:,} verses",
            styles["book_meta"],
        ))
        story.append(HRFlowable(width="100%", thickness=0.9, color=CRIMSON, spaceBefore=1, spaceAfter=6))

        for ch in b["chapter_numbers"]:
            if b["chapters"] > 1:
                story.append(Paragraph(f"Chapter {ch}", styles["chapter"]))
            ch_path = kit.output_chapter_path(b, ch)
            _, blocks = check.parse_chapter(ch_path.read_text(encoding="utf-8").lstrip("\ufeff"))
            for blk in blocks:
                v_markup = f"<font color='#7A1F2B'><b>{blk.chapter}:{blk.verse}</b></font> {esc(blk.text)}"
                story.append(Paragraph(v_markup, styles["verse"]))
                for nt in blk.notes:
                    n_markup = f"<font color='#7A1F2B'><b><i>Luther’s Note:</i></b></font> {esc(nt)}"
                    story.append(Paragraph(n_markup, styles["note"]))
                for xr in blk.xrefs:
                    xr_clean = xr.removeprefix("XREF:").strip()
                    x_markup = f"Cross-ref: {esc(xr_clean)}"
                    story.append(Paragraph(x_markup, styles["xref"]))

    doc.build(story)


def build_notes_pdf(out_path: Path, books: list[dict[str, Any]]) -> None:
    styles = make_styles()
    doc = BibleDocTemplate(
        str(out_path),
        doc_title="Luther’s 1545 Marginal Study Notes",
        doc_subtitle="All 3,671 Translated Marginal Glosses from Martin Luther's 1545 Bible — 1333 Covenant",
    )
    story: list[Flowable] = []

    # Collect all notes per book
    book_notes: list[tuple[dict[str, Any], list[tuple[int, int, str]]]] = []
    total_notes = 0
    for b in books:
        items: list[tuple[int, int, str]] = []
        for ch in b["chapter_numbers"]:
            ch_path = kit.output_chapter_path(b, ch)
            _, blocks = check.parse_chapter(ch_path.read_text(encoding="utf-8").lstrip("\ufeff"))
            for blk in blocks:
                for nt in blk.notes:
                    items.append((blk.chapter, blk.verse, nt))
        if items:
            book_notes.append((b, items))
            total_notes += len(items)

    # Cover / Title Page
    story.extend([
        Spacer(1, 1.35 * inch),
        Paragraph("1333 COVENANT  ·  COMPANION VOLUME", styles["eyebrow"]),
        HRFlowable(width="28%", thickness=1.0, color=GOLD, spaceBefore=2, spaceAfter=18, hAlign="CENTER"),
        Paragraph("Martin Luther’s<br/>1545 Marginal<br/>Study Notes", styles["title"]),
        Spacer(1, 4),
        Paragraph("Complete Direct English Translation<br/>of All Marginal Glosses from the <i>Letzte Hand</i> Bible", styles["subtitle"]),
        HRFlowable(width="42%", thickness=0.6, color=RULE, spaceBefore=0, spaceAfter=18, hAlign="CENTER"),
        Paragraph(
            f"<b>{total_notes:,} Study Notes</b> across <b>{len(book_notes)} Books</b><br/>"
            "Old Testament &nbsp;·&nbsp; New Testament &nbsp;·&nbsp; Apocrypha",
            styles["credit"],
        ),
        Spacer(1, 1.0 * inch),
        Paragraph(
            "Published with <b><a href='https://1333covenant.com' color='#7A1F2B'>1333 Covenant</a></b> (https://1333covenant.com)<br/>"
            "Companion to <i>Luther_1545_English.pdf</i> &nbsp;·&nbsp; MIT License — Copyright © 2026 Kaiotei",
            styles["credit"],
        ),
        Paragraph(
            "This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds "
            "to run independent audits, as well as religious leaders and organizations, as to keep improving to an "
            "acceptable end result at some point in the future.",
            styles["disclaimer"],
        ),
        Paragraph("Soli Deo gloria.", styles["motto"]),
    ])

    # Brief Introduction + Top Annotated Books
    story.append(PageBreak())
    story.append(Paragraph("About These Marginal Notes", styles["intro_h"]))
    story.append(HRFlowable(width="100%", thickness=0.7, color=RULE, spaceBefore=0, spaceAfter=10))
    story.append(Paragraph(
        "The Hans Lufft 1545 Wittenberg folio printed thousands of concise marginal glosses beside Martin Luther’s "
        "German text — theological clarifications, Hebrew and Greek word explanations, historical identifications, "
        "pastoral counsel, and occasional sharp Reformation polemics. This standalone companion gathers all "
        f"<b>{total_notes:,} translated study notes</b> extracted from the complete 76-book translation.",
        styles["intro_p"],
    ))
    story.append(Paragraph(
        "References follow Luther’s <b>1545 German versification</b> (for example, Psalm titles are counted as verse 1). "
        "Four books in the bundled electronic source carry zero marginal notes: <i>Judith, Tobit, Baruch,</i> and "
        "<i>Prayer of Manasseh</i>. Verified OCR slips in the underlying XML — such as <i>Amos 5:13</i> "
        "(<i>Man thar</i>), <i>Amos 5:26</i> (<i>das sie vns</i>), and <i>Job 1:1</i> (<i>Iobab</i>) — were corrected "
        "against high-resolution scans of the 1545 Wittenberg print (<i>bibliagermanica10000vari</i> on Archive.org).",
        styles["intro_p"],
    ))

    top10 = sorted(book_notes, key=lambda x: len(x[1]), reverse=True)[:10]
    story.append(Paragraph("Most-Annotated Books", ParagraphStyle("sh", fontName="Helvetica-Bold", fontSize=8.0, leading=11, textColor=CRIMSON, spaceBefore=10, spaceAfter=4)))
    t_rows = [[Paragraph("<b>Book</b>", styles["toc_item"]), Paragraph("<b>Notes</b>", styles["toc_item"]),
               Paragraph("<b>Book</b>", styles["toc_item"]), Paragraph("<b>Notes</b>", styles["toc_item"])]]
    for i in range(5):
        b1, l1 = top10[i]
        b2, l2 = top10[i + 5]
        t_rows.append([
            Paragraph(esc(b1["english"]), styles["toc_item"]), Paragraph(f"{len(l1)}", styles["toc_item"]),
            Paragraph(esc(b2["english"]), styles["toc_item"]), Paragraph(f"{len(l2)}", styles["toc_item"]),
        ])
    t = Table(t_rows, colWidths=[CONTENT_W * 0.34, CONTENT_W * 0.16, CONTENT_W * 0.34, CONTENT_W * 0.16])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, CRIMSON),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t)

    # Compact Index of All 72 Annotated Books
    story.append(Paragraph("Index of Annotated Books (72 Books)", ParagraphStyle("sh2", fontName="Helvetica-Bold", fontSize=8.0, leading=11, textColor=CRIMSON, spaceBefore=16, spaceAfter=4)))
    idx_rows = []
    cols = 3
    for i in range(0, len(book_notes), cols):
        r = []
        for j in range(cols):
            k = i + j
            if k < len(book_notes):
                bk, its = book_notes[k]
                r.append(Paragraph(f"<b>{esc(bk['english'])}</b> <font color='#5C6470'>({len(its)})</font>", styles["toc_item"]))
            else:
                r.append(Paragraph("", styles["toc_item"]))
        idx_rows.append(r)
    itbl = Table(idx_rows, colWidths=[CONTENT_W / 3.0] * 3)
    itbl.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 1),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 1.4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4),
    ]))
    story.append(itbl)

    story.append(NextPageTemplate("body"))

    current_sec = None
    for b, items in book_notes:
        if b["section"] != current_sec:
            current_sec = b["section"]
            sec_cnt = sum(len(its) for bk, its in book_notes if bk["section"] == current_sec)
            story.extend(section_intro(
                f"notes_{current_sec.replace(' ', '_')}",
                f"{current_sec} Notes",
                f"{sec_cnt:,} marginal study notes from Luther’s 1545 {current_sec}.",
                styles,
            ))

        story.append(PageBreak())
        story.append(OutlineMark(f"{b['english']} ({len(items)})", f"nb_{b['number']:02d}", level=1, header_text=b["english"], show_in_outline=True))
        story.append(Paragraph(esc(b["english"]), styles["book_title"]))
        story.append(Paragraph(
            f"Luther 1545: {esc(b['german'])} &nbsp;·&nbsp; {len(items)} marginal {'note' if len(items) == 1 else 'notes'}",
            styles["book_meta"],
        ))
        story.append(HRFlowable(width="100%", thickness=0.9, color=CRIMSON, spaceBefore=1, spaceAfter=6))

        for ch, v, nt in items:
            ref_txt = f"<font color='#7A1F2B'><b>{esc(b['english'])} {ch}:{v}</b></font> &nbsp;{esc(nt)}"
            story.append(Paragraph(ref_txt, styles["note_only_ref"]))

    doc.build(story)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build Luther 1545 English reader PDFs.")
    ap.add_argument("--only", choices=["bible", "notes", "all"], default="all")
    args = ap.parse_args()

    out_dir = kit.ROOT / "compiled"
    out_dir.mkdir(parents=True, exist_ok=True)
    books = kit.load_books()

    if args.only in ("bible", "all"):
        bible_pdf = out_dir / "Luther_1545_English.pdf"
        print(f"Building {bible_pdf} ...")
        build_bible_pdf(bible_pdf, books)
        print(f"  Wrote {bible_pdf.name}: {bible_pdf.stat().st_size:,} bytes ({bible_pdf.stat().st_size / (1024*1024):.2f} MB)")

    if args.only in ("notes", "all"):
        notes_pdf = out_dir / "Luther_1545_Notes_Only.pdf"
        print(f"Building {notes_pdf} ...")
        build_notes_pdf(notes_pdf, books)
        print(f"  Wrote {notes_pdf.name}: {notes_pdf.stat().st_size:,} bytes ({notes_pdf.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
