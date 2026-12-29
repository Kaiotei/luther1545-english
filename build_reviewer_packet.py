#!/usr/bin/env python3
"""Generate the scholarly Reviewer Packet in Markdown and print-ready PDF.

Reads live 1545 German (source/) and English (output/) files for four showcase
chapters (Genesis 1, Psalm 23, Isaiah 53, Romans 3).

Outputs:
  docs/REVIEWER_PACKET.md
  compiled/Luther_1545_Reviewer_Packet.pdf  (requires reportlab)
"""

from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

import check
import kit_common as kit

SAMPLES = [
    ("01_Genesis", 1, "Genesis 1", "1 Mose 1", "n22–n23", "https://archive.org/details/bibliagermanica10000vari/page/n22/mode/2up"),
    ("19_Psalms", 23, "Psalm 23", "Der 23. Psalm", "n604", "https://archive.org/details/bibliagermanica10000vari/page/n604/mode/2up"),
    ("23_Isaiah", 53, "Isaiah 53", "Jesaia 53", "n774–n775", "https://archive.org/details/bibliagermanica10000vari/page/n774/mode/2up"),
    ("45_Romans", 3, "Romans 3", "Römer 3", "n1384–n1387", "https://archive.org/details/bibliagermanica10000vari/page/n1384/mode/2up"),
]

CRIMSON = colors.HexColor("#7A1F2B")
INK = colors.HexColor("#1E242B")
MUTED = colors.HexColor("#5C6470")
RULE = colors.HexColor("#C9BFA9")
NOTE_BG = colors.HexColor("#F7F3EB")
GOLD = colors.HexColor("#9C7424")


def clean_xref(raw: str) -> str:
    return re.sub(r"^XREF:\s*", "", raw.strip(), flags=re.IGNORECASE).strip()


def esc(text: str) -> str:
    return xml_escape(text)


def load_sample(folder: str, ch: int):
    src_path = kit.SOURCE_DIR / folder / f"ch{ch:03d}.txt"
    out_path = kit.OUTPUT_DIR / folder / f"ch{ch:03d}.txt"
    _, src_blocks = check.parse_chapter(src_path.read_text(encoding="utf-8"))
    _, out_blocks = check.parse_chapter(out_path.read_text(encoding="utf-8"))
    rows = []
    for sb, ob in zip(src_blocks, out_blocks):
        notes = [
            (ob.notes[i] if i < len(ob.notes) else "", sb.notes[i] if i < len(sb.notes) else "")
            for i in range(max(len(ob.notes), len(sb.notes)))
        ]
        xrefs = [clean_xref(x) for x in ob.xrefs if clean_xref(x)]
        rows.append((ob.verse, sb.text, ob.text, notes, xrefs))
    return rows


def build_markdown(md_path: Path) -> None:
    lines = [
        "# Luther 1545 (*Letzte Hand*) English Translation — Reviewer Packet (`v1.0.0`)",
        "",
        "**Complete 76-Book First Draft Open for Scholarly & Community Review**",
        "",
        "| Field | Details |",
        "| :--- | :--- |",
        "| **Project / Translator** | Kyle Steinkopf (Kaiotei) · **[1333 Covenant](https://1333covenant.com)** |",
        "| **Contact (Email)** | **`kyle@1333covenant.com`** *(no GitHub account required)* |",
        "| **Repository & Snapshot** | [`Kaiotei/luther1545-english`](https://github.com/Kaiotei/luther1545-english) · Tag **`v1.0.0`** |",
        "| **Live Bilingual Reader** | https://1333covenant.com/bible/luther1545/ |",
        "| **Source Text** | Zefania XML `LUT.1545.LH` / CrossWire `GerLut1545lh` (Public Domain) + Hans Lufft 1545 Wittenberg scans ([`bibliagermanica10000vari`](https://archive.org/details/bibliagermanica10000vari)) |",
        "| **License** | MIT License (English translation, tooling, docs); 1545 German source is Public Domain |",
        "",
        "---",
        "",
        "## 1. One-Page Summary",
        "",
        "This packet introduces **`v1.0.0`**, a **complete 76-book first draft** of Martin Luther's final self-revised Bible (**1545 *Biblia Deudsch / Letzte Hand***) rendered directly into modern English without consulting or conforming to any existing English Bible (`USER_LAW.txt`).",
        "",
        "- **Scope:** `76` books (`39` Old Testament, `27` New Testament, `10` Apocrypha), `1,338` chapters, `35,764` verses, `3,671` translated Luther marginal study notes, and `2,335` preserved cross-references.",
        "- **How It Was Made:** Initial chapter-by-chapter drafting used **Claude, Kilo Code, and Grok chat** under strict governance rules (`USER_LAW.txt` > `MASTER_INSTRUCTION.txt` > `GLOSSARY.txt` > `ORTHOGRAPHY.txt`). Multi-pass auditing, bulk-edit regression sweeps, and 1545 print-scan checks used **Gemini / Antigravity** and custom read-only Python tooling (`.agents/skills/luther1545-accuracy-audit/`).",
        "- **Honest QA Scope:** **`0` automated failures** across all `1,338` chapters (`check.py --all`), **`33/33`** kit tests + **`4/4`** audit-pipeline tests passing, and **`41` of `1,338` chapters** audited line-by-line against the German and Wittenberg 1545 scans. **Independent human review by Germanists, theologians, pastors, and bilingual readers is the essential next step.**",
        "",
        "### Intentional Conventions (Please Don't Flag as Typos)",
        "- **No English Bible harmonization:** Literal wording from Luther's 1545 German is retained even when unfamiliar (e.g., *Romans 3:28* `\"that a human become righteous\"` keeps the German subjunctive *werde*; *1 John 5:7–8* omits the *Comma Johanneum*).",
        "- **Divine name:** `HERR / HERRN / HERRE` → **`LORD`**, while `HErr / Herr` → **`Lord` / `lord`**.",
        "- **Theological terms:** `allein/alleine` → **`alone`**, `rechtfertigen` → **`justify`**, `gerecht werden` → **`become righteous`**, `Busse` → **`repentance`** (never *penance*), `Gemeine` → **`congregation`** (*church* only for `Kirche`), `Mensch(en)` → **`human(s)`** (*son of man* preserved).",
        "- **Proper names & places:** `Dauid`, `Jsaias`, `Elias`, `Mose` (printed `Mose`), **`Jhesus` / `Christ`** (oblique Latin endings `Jhesu`/`Jhesum`/`Christi`/`Christum`/`Christo` normalized in `v1.0.0`). Printed German place names **`Egypten`** (`90` chapters) and **`Moren` / `Morenland`** (`3` chapters) are currently retained pending reviewer consensus.",
        "",
        "### What Kind of Review We Need Most",
        "1. **Early New High German (ENHG) accuracy (`T1`/`T2`):** False friends, dropped clauses, misread idioms, or tense slips (apocopated weak preterites).",
        "2. **Luther's marginal notes (`NOTE`):** Accuracy of translated German and Latin study notes, especially theological terms.",
        "3. **1545 Wittenberg print-scan verification (`P1`/`P2`):** Checking suspicious XML words directly on Archive.org JPEG scans (`n{N}_w1800.jpg`, never OCR alone).",
        "4. **Convention feedback:** Input on retaining vs. anglicizing `Egypten`/`Morenland` and `Dauid`/`Jsaias`/`Jhesus` for eventual publication.",
        "",
        "### How to Send Feedback (No GitHub Required)",
        "Email **`kyle@1333covenant.com`** with subject `Luther 1545 Review — [Book Chapter]`, using this 3-line template (even a single verse helps):",
        "",
        "```text",
        "Reference: Romans 3:28 (or Genesis 1:2 NOTE#1)",
        "Issue / Proposed Fix: [describe the issue and suggested English]",
        "Source / Scan Note (optional): [1545 German wording or Archive.org n{N} page]",
        "```",
        "",
        "Prefer GitHub? Open an issue at **https://github.com/Kaiotei/luther1545-english/issues**.",
        "",
        "> **Disclaimer:** This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future. *Soli Deo gloria.*",
        "",
    ]

    for folder, ch, title_en, title_de, leaf_span, scan_url in SAMPLES:
        rows = load_sample(folder, ch)
        lines.extend([
            "---",
            "",
            f"## Sample: {title_en} (*{title_de}*) — 1545 Scan [{leaf_span}]({scan_url})",
            "",
            "| V | 1545 German (`source/`) | Modern English (`output/`) |",
            "| ---: | :--- | :--- |",
        ])
        for v, de, en, notes, xrefs in rows:
            de_cell = de.replace("|", "\\|")
            en_cell = en.replace("|", "\\|")
            lines.append(f"| **{v}** | {de_cell} | {en_cell} |")
            for en_n, de_n in notes:
                de_n_cell = de_n.replace("|", "\\|")
                en_n_cell = en_n.replace("|", "\\|")
                lines.append(
                    f"| | *NOTE (DE): {de_n_cell}* | **NOTE (EN):** {en_n_cell} |"
                )
            if xrefs:
                lines.append(f"| | | *XREF: {'; '.join(xrefs)}* |")
        lines.append("")

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def build_pdf(pdf_path: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=0.55 * 72,
        rightMargin=0.55 * 72,
        topMargin=0.58 * 72,
        bottomMargin=0.55 * 72,
        title="Luther 1545 (Letzte Hand) English — Reviewer Packet v1.0.0",
        author="Kyle Steinkopf (Kaiotei) / 1333 Covenant",
    )
    W = letter[0] - 1.10 * 72

    s_kicker = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=8.0, leading=10, textColor=CRIMSON, spaceAfter=4)
    s_title = ParagraphStyle("t", fontName="Times-Bold", fontSize=20, leading=24, textColor=INK, spaceAfter=4)
    s_sub = ParagraphStyle("s", fontName="Times-Italic", fontSize=11, leading=14, textColor=MUTED, spaceAfter=10)
    s_h2 = ParagraphStyle("h2", fontName="Times-Bold", fontSize=12.5, leading=16, textColor=CRIMSON, spaceBefore=10, spaceAfter=4)
    s_p = ParagraphStyle("p", fontName="Times-Roman", fontSize=9.2, leading=12.8, textColor=INK, spaceAfter=5)
    s_li = ParagraphStyle("li", fontName="Times-Roman", fontSize=8.9, leading=12.2, textColor=INK, leftIndent=12, spaceAfter=3)
    s_cell_de = ParagraphStyle("cd", fontName="Times-Roman", fontSize=7.8, leading=10.2, textColor=INK)
    s_cell_en = ParagraphStyle("ce", fontName="Times-Roman", fontSize=7.8, leading=10.2, textColor=INK)
    s_cell_v = ParagraphStyle("cv", fontName="Helvetica-Bold", fontSize=7.4, leading=9.5, textColor=CRIMSON, alignment=TA_CENTER)
    s_th = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=7.6, leading=9.5, textColor=colors.white)
    s_note_de = ParagraphStyle("nd", fontName="Times-Italic", fontSize=7.0, leading=9.0, textColor=MUTED)
    s_note_en = ParagraphStyle("ne", fontName="Times-Roman", fontSize=7.1, leading=9.2, textColor=INK)
    s_box = ParagraphStyle("box", fontName="Courier", fontSize=8.0, leading=10.8, textColor=INK, backColor=NOTE_BG, borderPadding=6, spaceBefore=4, spaceAfter=6)
    s_disc = ParagraphStyle("d", fontName="Times-Italic", fontSize=8.3, leading=11.4, textColor=MUTED, spaceBefore=8, spaceAfter=4)

    story = [
        Paragraph("1333 COVENANT · SCHOLARLY &amp; COMMUNITY REVIEWER PACKET · v1.0.0", s_kicker),
        Paragraph("Martin Luther’s 1545 Bible (<i>Letzte Hand</i>) in English", s_title),
        Paragraph("Complete 76-Book First Draft — Side-by-Side 1545 German &amp; Modern English Sample Packet", s_sub),
        HRFlowable(width="100%", thickness=1.0, color=GOLD, spaceBefore=0, spaceAfter=8),
        Paragraph(
            "<b>Translator / Contact:</b> Kyle Steinkopf (Kaiotei) · <b>kyle@1333covenant.com</b> · https://1333covenant.com<br/>"
            "<b>Live Bilingual Reader:</b> https://1333covenant.com/bible/luther1545/<br/>"
            "<b>Repository &amp; Release v1.0.0:</b> https://github.com/Kaiotei/luther1545-english/releases/tag/v1.0.0<br/>"
            "<b>License:</b> MIT License (English translation, scripts, docs); 1545 German source (LUT.1545.LH): Public Domain",
            s_p,
        ),
        Paragraph("1. Project Summary &amp; Honest QA Scope", s_h2),
        Paragraph(
            "This is a <b>complete 76-book first draft</b> (39 Old Testament, 27 New Testament, 10 Apocrypha; 1,338 chapters; "
            "35,764 verses; 3,671 translated Luther marginal study notes; 2,335 cross-references) translated directly from Martin Luther’s "
            "1545 Early New High German Bible without conforming to any existing English Bible. Initial drafting used Claude, Kilo Code, "
            "and Grok chat; multi-pass auditing and Archive.org Wittenberg print-scan verification used Gemini / Antigravity and custom Python checks.",
            s_p,
        ),
        Paragraph(
            "<b>Current Verification Status:</b> 0 automated failures across all 1,338 chapters (<code>check.py --all</code>), "
            "33/33 kit unit tests and 4/4 audit-pipeline tests passing, and <b>41 of 1,338 chapters audited line-by-line</b> against "
            "the German and 1545 print scans. Independent human review is the essential next stage.",
            s_p,
        ),
        Paragraph("2. Intentional Conventions", s_h2),
        Paragraph("• <b>Literal German syntax:</b> E.g., Romans 3:28 keeps the subjunctive <i>“that a human become righteous”</i> (for <i>werde</i>); 1 John 5:7–8 omits the <i>Comma Johanneum</i>.", s_li),
        Paragraph("• <b>Divine name &amp; Lutheran terms:</b> <i>HERR</i> → <b>LORD</b>, <i>HErr/Herr</i> → <b>Lord/lord</b>; <i>allein</i> → <b>alone</b>; <i>rechtfertigen</i> → <b>justify</b>; <i>Busse</i> → <b>repentance</b>; <i>Gemeine</i> → <b>congregation</b>; <i>Mensch(en)</i> → <b>human(s)</b>.", s_li),
        Paragraph("• <b>Proper names &amp; places:</b> <i>Dauid, Jsaias, Elias, Mose</i> kept as printed; oblique Latin endings on <i>Jhesus</i> and <i>Christ</i> are normalized in v1.0.0. German place names <b><i>Egypten</i></b> (90 chapters) and <b><i>Moren/Morenland</i></b> (3 chapters) are intentionally retained pending reviewer consensus.", s_li),
        Paragraph("3. What Kind of Review We Need Most", s_h2),
        Paragraph("• <b>ENHG accuracy (T1/T2):</b> False friends, dropped clauses, misread idioms, or mixed weak-preterite tenses.", s_li),
        Paragraph("• <b>Luther’s notes:</b> Accuracy of translated German and Latin marginal study notes.", s_li),
        Paragraph("• <b>1545 print-scan checks (P1/P2):</b> Checking suspicious XML readings directly on Archive.org JPEG images (<i>bibliagermanica10000vari</i>), never OCR alone.", s_li),
        Paragraph("• <b>Editorial conventions:</b> Feedback on retaining vs. anglicizing <i>Egypten/Morenland</i> and printed names.", s_li),
        Paragraph("4. How to Submit Feedback (No GitHub Required)", s_h2),
        Paragraph("Email <b>kyle@1333covenant.com</b> with subject <i>Luther 1545 Review — [Book Chapter]</i> (even one verse helps):", s_p),
        Paragraph(
            "Reference: Romans 3:28 (or Genesis 1:2 NOTE#1)<br/>"
            "Issue / Proposed Fix: [describe the issue and suggested English]<br/>"
            "Source / Scan Note (optional): [1545 German wording or Archive.org n{N} page]",
            s_box,
        ),
        Paragraph(
            "“This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent "
            "audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future.” "
            "<b>Soli Deo gloria.</b>",
            s_disc,
        ),
    ]

    for folder, ch, title_en, title_de, leaf_span, scan_url in SAMPLES:
        rows = load_sample(folder, ch)
        story.append(PageBreak())
        story.append(Paragraph(f"SAMPLE CHAPTER · 1545 SCAN {leaf_span}", s_kicker))
        story.append(Paragraph(f"{title_en} (<i>{esc(title_de)}</i>)", ParagraphStyle("sh", fontName="Times-Bold", fontSize=16, leading=19, textColor=INK, spaceAfter=2)))
        story.append(Paragraph(f"Scan facsimile: {esc(scan_url)}", ParagraphStyle("su", fontName="Times-Italic", fontSize=8.0, leading=10, textColor=MUTED, spaceAfter=6)))

        tdata = [[
            Paragraph("V", s_th),
            Paragraph("1545 German (Biblia Deudsch)", s_th),
            Paragraph("Modern English (Direct Translation)", s_th),
        ]]
        for v, de, en, notes, xrefs in rows:
            tdata.append([
                Paragraph(str(v), s_cell_v),
                Paragraph(esc(de), s_cell_de),
                Paragraph(esc(en), s_cell_en),
            ])
            for en_n, de_n in notes:
                tdata.append([
                    Paragraph("", s_cell_v),
                    Paragraph(f"NOTE (DE): {esc(de_n)}", s_note_de),
                    Paragraph(f"<b>NOTE:</b> {esc(en_n)}", s_note_en),
                ])
            if xrefs:
                tdata.append([
                    Paragraph("", s_cell_v),
                    Paragraph("", s_note_de),
                    Paragraph(f"<i>XREF: {esc('; '.join(xrefs))}</i>", s_note_de),
                ])

        tbl = Table(tdata, colWidths=[0.34 * 72, (W - 0.34 * 72) / 2, (W - 0.34 * 72) / 2], repeatRows=1)
        style_cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), CRIMSON),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 2.8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, RULE),
        ]
        for idx in range(1, len(tdata)):
            if idx % 2 == 0:
                style_cmds.append(("BACKGROUND", (0, idx), (-1, idx), NOTE_BG))
        tbl.setStyle(TableStyle(style_cmds))
        story.append(tbl)

    doc.build(story)


def main() -> int:
    kit.configure_stdio()
    md_path = kit.ROOT / "docs" / "REVIEWER_PACKET.md"
    pdf_path = kit.COMPILED_DIR / "Luther_1545_Reviewer_Packet.pdf"
    build_markdown(md_path)
    build_pdf(pdf_path)
    print(f"Built {md_path} ({md_path.stat().st_size / 1024:.1f} KB)")
    print(f"Built {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
